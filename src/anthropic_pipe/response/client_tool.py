"""Client-side Anthropic ``tool_use`` content-block handlers."""
from __future__ import annotations

import asyncio
import json
import logging
import re
import time
from typing import Any, Awaitable, Callable

logger = logging.getLogger(__name__)


# These wait for the user, a sub-agent or other tools and end by themselves, so
# TOOL_CALL_TIMEOUT does not apply to them.
OWUI_WAITING_TOOL_IDS = frozenset({"builtin:ask_user", "builtin:delegate_task", "builtin:run_program"})
UPLOADED_FILE_PATH_RE = re.compile(r"/api/v1/files/.*|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", re.DOTALL)


def _machine_wait_limit(name: str, args: Any, tool: Any) -> float:
    """Seconds a machine call may block by its own ``wait``, plus a margin; 0 for every other tool.

    Since Open Terminal 0.19.2 run_command waits 300 s, the most it accepts,
    unless the call says otherwise. Cut off earlier, the command runs on but
    nobody delivers its result.
    """
    tool_id = str((tool or {}).get("tool_id") or "")
    if name not in ("run_command", "get_process_status") or not tool_id.startswith(("machine:", "terminal:")):
        return 0
    try:
        wait = float(args["wait"])
    except (KeyError, TypeError, ValueError):
        wait = 300
    return min(max(wait, 0), 300) + 15


class MachineOffline(Exception):
    """The computer behind a machine or external tool is not connected (OpenWebUI 0.14 tether)."""

    pass  # the build strips docstrings


async def _run_tool(tool: dict, args: dict, offline: dict) -> Any:
    """Call a tool; once its computer turned out to be offline, the later calls of this reply fail at once.

    ``offline`` maps tool_id -> message and lives as long as the pipe() run.
    OpenWebUI ends its own tool loop in that case (``execution_error``).
    """
    tool_id = tool.get("tool_id")
    if tool_id in offline:
        raise MachineOffline(offline[tool_id])
    result = await tool["callable"](**args)
    if tool.get("type") in ("terminal", "external") and isinstance(result, tuple) and len(result) == 2:
        body, headers = result
        if headers is None and isinstance(body, dict) and body.get("code") == "tether_unavailable":
            offline[tool_id] = (
                f"The computer is offline ({body.get('error')}). "
                "Do not call its tools again in this reply; answer without them."
            )
            raise MachineOffline(offline[tool_id])
    return result


def _guard_tools(tools: dict, offline: dict) -> dict:
    """The tools with callables that go through ``_run_tool``, for the bash and text editor bridges."""
    return {
        name: {**tool, "callable": lambda _tool=tool, **args: _run_tool(_tool, args, offline)}
        for name, tool in tools.items()
        if isinstance(tool, dict) and tool.get("callable")
    }


def _prepare_tool_call(name: str, tool: dict, args: Any) -> tuple[dict, dict, str | None]:
    """(tool, args, error): the same checks as OpenWebUI's execute_tool_call before it runs a tool."""
    args = args if isinstance(args, dict) else {}
    if (
        name == "display_file"
        and tool.get("type") == "terminal"
        and UPLOADED_FILE_PATH_RE.fullmatch(str(args.get("path", "")))
    ):
        # An uploaded file is not on the machine; OpenWebUI attaches its own display_file for those.
        if not tool.get("file_tool"):
            return tool, args, "Error: Uploaded file display is not available."
        tool = tool["file_tool"]
    args, error = _filter_tool_args(tool, args)
    return tool, args, error


def _unwrap_params(tool_entry: Any, args: Any) -> Any:
    """The real arguments when the model put all of them under a single ``params`` key.

    Seen from Sonnet 5.5 with OpenWebUI's Tool Search, whose texts teach the
    ``params`` key of a call_tool entry, and as ``{"params": "{}"}`` for tools
    without arguments. The value is an object or its JSON string.
    A tool that declares ``params`` itself keeps it; call_tool (0.13.0 and older
    declare it) needs ``tool_name`` next to it. Returns ``args`` itself when
    there is nothing to unwrap.
    """
    entry = tool_entry if isinstance(tool_entry, dict) else {}
    # __labels__ / __approval__ may sit next to the wrapper.
    if not isinstance(args, dict) or [k for k in args if not k.startswith("__")] != ["params"]:
        return args
    properties = ((entry.get("spec") or {}).get("parameters") or {}).get("properties")
    if not isinstance(properties, dict):
        return args
    if "params" in properties and entry.get("tool_id") != f"builtin:{OWUI_CALL_TOOL_NAME}":
        return args
    inner = args["params"]
    if isinstance(inner, str):
        try:
            inner = json.loads(inner)
        except ValueError:
            return args
    if not isinstance(inner, dict):
        return args
    return {**inner, **{k: v for k, v in args.items() if k != "params"}}


def _filter_tool_args(tool_entry: Any, args: dict) -> tuple[dict, str | None]:
    """(args, error): drop arguments the tool's own schema does not declare.

    Mirrors what OpenWebUI does before invoking a tool in its native
    function-calling loop (``utils/middleware.py``: it intersects the call's
    parameters with ``spec.parameters.properties``). Without it a single
    undeclared key makes the callable raise ``TypeError: got an unexpected
    keyword argument`` and the tool fails outright.

    OpenWebUI's builtin tools answer an undeclared argument with an
    error (0.14.1): dropping it would report success for something the tool
    never did. MCP tools get their arguments as they are.
    """
    if not isinstance(args, dict) or not args:
        return args if isinstance(args, dict) else {}, None
    if isinstance(tool_entry, dict) and tool_entry.get("type") == "mcp":
        return args, None
    spec = (tool_entry or {}).get("spec") if isinstance(tool_entry, dict) else None
    if not isinstance(spec, dict):
        return args, None
    params = spec.get("parameters")
    if not isinstance(params, dict) or not isinstance(params.get("properties"), dict):
        # No usable schema — passing the args through unchanged is the safer
        # guess than dropping everything.
        return args, None
    allowed = params["properties"].keys()
    kept = {k: v for k, v in args.items() if k in allowed}
    dropped = [k for k in args if k not in allowed]
    unknown = [k for k in dropped if not k.startswith("__")]
    if unknown and tool_entry.get("type") == "builtin":
        return kept, (
            f"Error: {spec.get('name', '?')} does not take {', '.join(unknown)}. "
            f"Its arguments are: {', '.join(allowed) or 'none'}."
        )
    if dropped:
        logger.warning(
            "Tool '%s': dropped undeclared argument(s) %s not in its schema",
            spec.get("name", "?"),
            dropped,
        )
    return kept, None


def _call_tool_error(message: str, offered: set | None) -> str:
    """A call_tool error; when this request did not offer call_tool (it came from the chat history), say so."""
    if offered and OWUI_CALL_TOOL_NAME not in offered:
        return f"{message} {unavailable_tool_message(OWUI_CALL_TOOL_NAME, offered)}"
    return message


def _is_replaced(name: str, offered: set | None) -> bool:
    """An OpenWebUI tool this request replaced with its Anthropic tool."""
    native = OWUI_NATIVE_REPLACEMENTS.get(name)
    return bool(offered and native in offered and name not in offered)


def _resolve_owui_call_tool(
    tool_input: Any, tools: dict, offered: set | None = None
) -> tuple[str, dict, str | None]:
    """Unwrap OpenWebUI's ``call_tool`` dispatcher into the tool it names.

    Same checks and messages as ``open_webui.utils.tool_search.resolve_tool_call``,
    which only runs in OpenWebUI's own tool loop, not in ours. ``params`` may
    also come as an object: the pipe does not send the dispatcher as strict.
    ``offered``: the tool names of this request, for errors that point the
    model at a replacement. Returns ``(tool_name, args, error)``.
    """
    try:
        if not isinstance(tool_input, dict) or set(tool_input) != {"tool_name", "params"}:
            raise ValueError("call_tool requires tool_name and params.")
        name, params = tool_input["tool_name"], tool_input["params"]
        if name == OWUI_CALL_TOOL_NAME:
            # Some models wrap a call in a second call_tool; unwrap that one layer.
            inner = json.loads(params) if isinstance(params, str) and params.strip() else params
            if isinstance(inner, dict) and set(inner) == {"tool_name", "params"}:
                name, params = inner["tool_name"], inner["params"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("tool_name must be a non-empty string.")
        if name in {OWUI_SEARCH_TOOL_NAME, OWUI_CALL_TOOL_NAME}:
            raise ValueError("call_tool cannot invoke search_tools or itself.")
        if _is_replaced(name, offered):
            raise ValueError(unavailable_tool_message(name, offered))
        if name not in tools:
            raise ValueError(f'Tool "{name}" is not available. Search for an available tool.')
        if isinstance(params, str):
            params = json.loads(params) if params.strip() else {}
        if not isinstance(params, dict):
            raise ValueError("params must decode to a JSON object.")
    except (TypeError, ValueError) as error:
        return OWUI_CALL_TOOL_NAME, {}, _call_tool_error(f"Error: {error}", offered)
    return name, _unwrap_params(tools[name], params), None


def _owui_call_tool_batch(tool_input: Any) -> list | None:
    """The entries of a batched ``call_tool`` (OpenWebUI 0.13.1+), or None for the single-call form.

    OpenWebUI's dispatcher spec became ``{"calls": [{tool_name, params}, ...]}``;
    0.13.0 and older send ``{tool_name, params}``. A batch of one is unwrapped by
    the caller so it runs exactly like a single call (embeds included).
    """
    if isinstance(tool_input, dict) and "calls" in tool_input:
        return tool_input["calls"] if set(tool_input) == {"calls"} and isinstance(tool_input["calls"], list) else []
    return None


class OwuiToolBatch(list):
    """Raw per-entry results of a batched ``call_tool``, for the tool loop to finish.

    Each entry: ``tool_name``, ``tool`` (its OpenWebUI entry), ``arguments``,
    ``labels``, ``status``, ``output`` (the tool's raw return value, e.g. an
    HTMLResponse or a tool server's (data, headers)), ``started_at``,
    ``ended_at``. The loop runs OpenWebUI's process_tool_result per entry, so
    every call keeps its own embeds and files, as in OpenWebUI's own loop.
    """

    def combined(self, texts: list) -> str:
        """The one tool_result the API gets, shaped like OpenWebUI's replay of a batch."""
        return json.dumps(
            {"results": [{"tool_name": e["tool_name"], "status": e["status"], "output": t}
                         for e, t in zip(self, texts)]},
            ensure_ascii=False,
        )


async def _run_owui_call_tool_batch(
    entries: list, tools: dict, offered: set | None = None, offline: dict | None = None
) -> Any:
    """Run a batch one call after another; an OwuiToolBatch, or the validation error text."""
    if not entries:
        return _call_tool_error("Error: call_tool requires a non-empty calls array.", offered)
    if any(not isinstance(e, dict) or set(e) != {"tool_name", "params"} for e in entries):
        return _call_tool_error("Error: Each call requires tool_name and params.", offered)
    batch = OwuiToolBatch()
    offline = {} if offline is None else offline
    for entry in entries:
        name, params, error = _resolve_owui_call_tool(entry, tools, offered)
        tool = tools.get(name) or {}
        params, labels, _approval = split_owui_call_metadata(params)
        if not error and tool.get("callable"):
            tool, params, error = _prepare_tool_call(name, tool, params)
        result = {"tool_name": name if not error else entry["tool_name"],
                  "tool": tool,
                  "arguments": params if isinstance(params, dict) else {},
                  "labels": labels if tool.get("display_labels") else None,
                  "started_at": time.time()}
        if error or not tool.get("callable"):
            result.update(status="failed", output=error or f'Error: Tool "{name}" cannot run here.')
        else:
            try:
                result.update(status="completed", output=await _run_tool(tool, params, offline))
            except Exception as e:  # one failed call must not drop the others' results
                result.update(status="failed", output=f"Error: {e}")
        result["ended_at"] = time.time()
        batch.append(result)
    return batch


async def handle_tool_use_block_start(content_block: Any, ctx: Any) -> None:
    """Handle a ``tool_use`` content_block_start; emits an in-progress tool-call block to OpenWebUI (unless inside code execution)."""
    tool_use = ctx.state.tool_use
    server_tool = ctx.state.server_tool
    tool_name = getattr(content_block, "name", "unknown")
    logger.debug("🔧 Tool use block started: %s", tool_name)

    # A client tool firing inside code execution means the model is calling our
    # tools programmatically, not doing the dynamic web filtering pass.
    if server_tool.in_code_execution and server_tool.is_web_filtering:
        server_tool.is_web_filtering = False
        server_tool.has_user_tools = True

    caller = getattr(content_block, "caller", None)
    caller_type = caller.get("type") if isinstance(caller, dict) else getattr(caller, "type", None)
    if caller_type and caller_type != "direct":
        tool_use.programmatic_ids.add(getattr(content_block, "id", ""))

    initial_input = getattr(content_block, "input", None) or {}
    tool_use.tool_name_at_start = tool_name
    tool_use.tool_id_at_start = getattr(content_block, "id", "")
    tool_use.input_buffer = ""
    if initial_input:
        logger.debug(
            "🔧 Tool input pre-populated at start: %d key(s)",
            len(initial_input),
        )
        tool_use.tools_buffer = json.dumps(
            {
                "type": content_block.type,
                "id": content_block.id,
                "name": content_block.name,
                "input": initial_input,
            },
            ensure_ascii=False,
        )
    else:
        tool_use.tools_buffer = (
            "{"
            f'"type": "{content_block.type}", '
            f'"id": "{content_block.id}", '
            f'"name": "{content_block.name}", '
            f'"input": '
        )

    if not server_tool.in_code_execution:
        # Inside code execution the call is the model's own plumbing and already
        # shown in the code block; announcing it would just churn the status line.
        await ctx.status.running_tool(tool_name)
        in_progress_block = ctx.pipe._format_tool_result_block(
            tool_use.tool_id_at_start, tool_name, initial_input or {}, "", done=False
        )
        tool_use.progress_blocks[tool_use.tool_id_at_start] = in_progress_block
        text = ctx.pipe._append_block_to_text(ctx.text(), in_progress_block)
        await ctx.emit_replace(text)


async def handle_client_tool_input_delta(partial: str, ctx: Any) -> None:
    """Handle an ``input_json_delta`` content_block_delta for a client tool_use; re-renders the partial tool-call block to OpenWebUI as JSON completes."""
    tool_use = ctx.state.tool_use
    tool_use.tools_buffer += partial
    tool_use.input_buffer += partial

    if ctx.state.server_tool.in_code_execution:
        return
    if tool_use.tool_id_at_start not in tool_use.progress_blocks:
        return

    parsed_input = ctx.pipe._try_parse_partial_json(tool_use.input_buffer)
    if parsed_input is None:
        return
    old_block = tool_use.progress_blocks[tool_use.tool_id_at_start]
    new_block = ctx.pipe._format_tool_result_block(
        tool_use.tool_id_at_start, tool_use.tool_name_at_start, parsed_input, "", done=False
    )
    text = ctx.text().replace(old_block, new_block, 1)
    tool_use.progress_blocks[tool_use.tool_id_at_start] = new_block
    await ctx.emit_replace(text, progress=True)


async def handle_tool_use_block_stop(ctx: Any) -> None:
    """Handle a ``tool_use`` content_block_stop; parses the completed tool call and dispatches it as a background task (bash/text-editor bridge, user/builtin tool, API passthrough, or error result)."""
    tool_use = ctx.state.tool_use
    pipe = ctx.pipe
    tools = ctx.tools
    builtin_tools = ctx.builtin_tools
    api_tool_names = ctx.api_tool_names
    offered = getattr(ctx, "offered_tool_names", None) or set()
    offline = getattr(ctx, "offline_machines", None)
    if offline is None:
        offline = {}
    running_tool_tasks = tool_use.running_tasks
    emit_delta = ctx.emit_delta
    emit_event = ctx.event_emitter
    tools_buffer = tool_use.tools_buffer

    if not tools_buffer:
        return

    try:
        json.loads(tools_buffer)
        logger.debug(" tools_buffer already valid JSON (%dc)", len(tools_buffer))
    except json.JSONDecodeError:
        if tools_buffer.rstrip().endswith('"input":') or tools_buffer.rstrip().endswith(
            '"input": '
        ):
            tools_buffer += " {}"
            logger.debug(" Added empty input object")
        tools_buffer += "}"
        logger.debug(" Closed tools_buffer in content_block_stop")

    logger.debug("Parsed tool call (%dc)", len(tools_buffer))

    try:
        tool_call_data = json.loads(tools_buffer)
        tool_name = tool_call_data.get("name", "")
        tool_input = tool_call_data.get("input", {})

        # OpenWebUI Tool Search dispatcher, sent only while Claude's own tool
        # search is off (request/tools.py): run the tool it names. The result
        # still answers the call_tool tool_use (tool_call_data is unchanged).
        call_tool_error = None
        call_tool_batch = None
        if tools and (tools.get(tool_name) or {}).get("tool_id") == f"builtin:{OWUI_CALL_TOOL_NAME}":
            unwrapped = _unwrap_params(tools[tool_name], tool_input)
            if unwrapped is not tool_input:
                tool_input = tool_call_data["shown_input"] = unwrapped
            call_tool_batch = _owui_call_tool_batch(tool_input)
            if call_tool_batch is not None and len(call_tool_batch) == 1:
                tool_input, call_tool_batch = call_tool_batch[0], None
            if call_tool_batch and getattr(ctx, "items", None) is not None:
                # The item shows the first entry; the others get their own items with the result.
                first, first_params, first_error = _resolve_owui_call_tool(call_tool_batch[0], tools, offered)
                if not first_error:
                    first_params, _labels, _approval = split_owui_call_metadata(first_params)
                    ctx.items.dispatched(tool_call_data.get("id"), first, first_params)
            if call_tool_batch is None:
                tool_name, tool_input, call_tool_error = _resolve_owui_call_tool(tool_input, tools, offered)
                if not call_tool_error and getattr(ctx, "items", None) is not None:
                    ctx.items.dispatched(tool_call_data.get("id"), tool_name, tool_input)

        tool = tools.get(tool_name) if tools else None
        if not (tool and tool.get("callable")):
            tool = builtin_tools.get(tool_name) or tool

        # The approval prompt shows the unwrapped arguments; tool_call_data["input"]
        # stays as the model sent it, because the replay is built from it.
        wrapped = False
        if tool and tool.get("callable") and tool_call_data.get("name") == tool_name:
            unwrapped = _unwrap_params(tool, tool_input)
            wrapped = unwrapped is not tool_input
            tool_input = unwrapped

        # OpenWebUI 0.13 adds `__labels__` (Tool Call Labels) and `__approval__`
        # (Auto tool permissions) to tool schemas and marks the tools it did
        # that to. Both are meant for OpenWebUI, not for the tool: take them
        # out of the arguments, show the labels, keep the approval verdict.
        if isinstance(tool, dict) and (tool.get("display_labels") or tool.get("approval_review")):
            tool_input, labels, approval_required = split_owui_call_metadata(tool_input)
            if tool_call_data.get("name") == tool_name:
                tool_call_data["input"] = split_owui_call_metadata(tool_call_data.get("input"))[0]
            if tool.get("approval_review"):
                tool_call_data["approval_required"] = approval_required is not False
            if labels and tool.get("display_labels") and getattr(ctx, "items", None) is not None:
                ctx.items.call_labels(tool_call_data.get("id"), labels, tool_input)

        if wrapped:
            tool_call_data["shown_input"] = tool_input

        if call_tool_batch is not None:
            # The calls run one after another under one limit.
            batch_calls = [_resolve_owui_call_tool(entry, tools, offered)[:2] for entry in call_tool_batch]
            machine_wait = sum(_machine_wait_limit(name, args, tools.get(name)) for name, args in batch_calls)
            batch_timeout = None
            if any((tools.get(name) or {}).get("tool_id") in OWUI_WAITING_TOOL_IDS for name, _args in batch_calls):
                batch_timeout = float("inf")
            elif machine_wait:
                batch_timeout = pipe.valves.TOOL_CALL_TIMEOUT + machine_wait
            task = asyncio.create_task(
                pipe._await_tool_task_result(
                    tool_call_data,
                    _run_owui_call_tool_batch(call_tool_batch, tools, offered, offline),
                    timeout_s=batch_timeout,
                )
            )
            running_tool_tasks.append(task)
        elif call_tool_error or _is_replaced(tool_name, offered):
            # A replaced OpenWebUI tool (search_web with web_search on) does not
            # run even though OpenWebUI still passes its callable: point the
            # model at the Anthropic tool instead.
            if not call_tool_error:
                logger.info("Tool '%s' replaced by '%s': returning a pointer", tool_name, OWUI_NATIVE_REPLACEMENTS[tool_name])
                call_tool_error = json.dumps({"error": unavailable_tool_message(tool_name, offered)}, ensure_ascii=False)

            async def call_tool_error_result(message=call_tool_error):
                """Return the dispatcher's validation error as the tool result."""
                return message

            task = asyncio.create_task(
                pipe._await_tool_task_result(tool_call_data, call_tool_error_result())
            )
            running_tool_tasks.append(task)
        elif (
            tool_name == "bash"
            and pipe.valves.ENABLE_BASH_TOOL
            and tools
            and "run_command" in tools
        ):
            args = tool_input if isinstance(tool_input, dict) else {}
            tool_call_data["resolved"] = (tool_name, args, {"type": "terminal"})
            task = asyncio.create_task(
                pipe._await_tool_task_result(
                    tool_call_data,
                    pipe._dispatch_bash_tool(args, _guard_tools(tools, offline), emit_event),
                    timeout_s=pipe.valves.BASH_TOOL_TIMEOUT + 15,
                )
            )
            running_tool_tasks.append(task)
            logger.debug("🚀 Started bash bridge → run_command (task #%d)", len(running_tool_tasks))
        elif (
            tool_name == "str_replace_based_edit_tool"
            and pipe.valves.ENABLE_TEXT_EDITOR_TOOL
            and tools
            and "write_file" in tools
            and "replace_file_content" in tools
        ):
            args = tool_input if isinstance(tool_input, dict) else {}
            tool_call_data["resolved"] = (tool_name, args, {"type": "terminal"})
            task = asyncio.create_task(
                pipe._await_tool_task_result(
                    tool_call_data,
                    pipe._dispatch_text_editor_tool(args, _guard_tools(tools, offline), emit_event),
                    timeout_s=pipe.valves.BASH_TOOL_TIMEOUT + 15,
                )
            )
            running_tool_tasks.append(task)
            logger.debug(
                "🚀 Started text_editor bridge (cmd=%s, task #%d)",
                args.get("command", "?"),
                len(running_tool_tasks),
            )
        elif tool and tool.get("callable"):
            tool, args, args_error = _prepare_tool_call(tool_name, tool, tool_input)
            if args_error:

                async def args_error_result(message=args_error):
                    """Return the argument error as the tool result; the tool does not run."""
                    return message

                awaitable = args_error_result()
            else:
                # What really runs, for the timeout, the approval and the result processing.
                tool_call_data["resolved"] = (tool_name, args, tool)
                awaitable = _run_tool(tool, args, offline)
            task = asyncio.create_task(
                pipe._await_tool_task_result(tool_call_data, awaitable, ask=not args_error)
            )
            running_tool_tasks.append(task)
            logger.debug(
                "🚀 Started immediate execution for tool '%s' (task #%d)",
                tool_name,
                len(running_tool_tasks),
            )
        elif tool_name in api_tool_names:
            logger.info(
                "🔄 API tool passthrough for '%s': returning tool input as response",
                tool_name,
            )
            # Record the call in OpenAI shape. A non-streaming caller gets these
            # back as a real `tool_calls` array (see the finalization phase);
            # the text emit below stays for streaming clients, which have no
            # other channel for it.
            # Snapshot the prose Claude wrote before the first passthrough call,
            # taken before the emit below appends the argument JSON to it. That
            # emit is what made the arguments show up as message text; the
            # non-streaming response uses this clean prefix as its content.
            if tool_use.text_before_passthrough is None:
                tool_use.text_before_passthrough = ctx.text()
            tool_use.passthrough_calls.append(
                {
                    "id": tool_call_data.get("id") or tool_use.tool_id_at_start,
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "arguments": json.dumps(
                            tool_input if isinstance(tool_input, dict) else {},
                            ensure_ascii=False,
                        ),
                    },
                }
            )
            await emit_delta(json.dumps(tool_input, ensure_ascii=False))
            tool_use.api_passthrough = True
        else:
            logger.warning("Tool '%s' not found in __tools__ or builtin_tools", tool_name)

            async def error_result(tn=tool_name):
                """Build the JSON error payload returned when a requested tool is not available."""
                return json.dumps({"error": unavailable_tool_message(tn, offered)}, ensure_ascii=False)

            task = asyncio.create_task(
                pipe._await_tool_task_result(tool_call_data, error_result())
            )
            running_tool_tasks.append(task)
    except Exception as e:
        logger.error("Failed to start tool execution: %s", e)

    tool_use.tools_buffer = ""
