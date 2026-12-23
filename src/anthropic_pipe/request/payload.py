"""Request payload creation for the Anthropic OpenWebUI pipe.
This module is compiled into ``anthropic_pipe.py`` for OpenWebUI upload.
Keep request-shaping logic here so cache/debug work does not require
reading the full streaming pipe.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Awaitable, Callable, Dict, List, Optional
from urllib.parse import unquote

logger = logging.getLogger(__name__)

# Fallback models the API permits per requested model (docs: refusals-and-fallback/
# reference/fallback-models, 2026-12-23). Any other pin is a 400.
PERMITTED_REFUSAL_FALLBACKS = {
    "claude-fable-5-2": ("claude-fable-5-1", "claude-opus-5", "claude-opus-4-8"),
    "claude-fable-5-1": ("claude-opus-5", "claude-opus-4-8"),
    "claude-fable-5": ("claude-opus-5", "claude-opus-4-8"),
    "claude-opus-5-6": ("claude-opus-5-5", "claude-opus-5", "claude-opus-4-8"),
    "claude-opus-5-5": ("claude-opus-5", "claude-opus-4-8"),
    "claude-opus-5": ("claude-opus-4-8",),
    "claude-sonnet-5-6": ("claude-sonnet-5-5", "claude-sonnet-5"),
    "claude-sonnet-5-5": ("claude-sonnet-5",),
}


async def create_request_payload(
    pipe,
    body: Dict,
    __metadata__: dict[str, Any],
    __user__: Dict[str, Any],
    __tools__: Optional[Dict[str, Dict[str, Any]]],
    __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
    __files__: Optional[List[Dict[str, Any]]] = None,
) -> tuple[dict, dict, List[str], List[str]]:
    """Build the Anthropic API request payload, headers, and marker/tool metadata for one turn."""

    status = StatusEmitter(__event_emitter__)

    ## General payload creation
    actual_model_name = body["model"].split("/")[-1]
    model_info = pipe.get_model_info(actual_model_name)
    max_tokens_limit = model_info["max_tokens"]
    requested_max_tokens = body.get("max_tokens", max_tokens_limit)
    max_tokens = min(requested_max_tokens, max_tokens_limit)
    payload: dict[str, Any] = {
        "model": actual_model_name,
        "max_tokens": max_tokens,
        "stream": body.get("stream", True),
        "metadata": body.get("metadata", {}),
    }
    # temperature / top_p / top_k from OpenWebUI's model params are dropped on
    # purpose: API version 2026-10-21 answers them with a 400 on every model,
    # and anthropic SDK 2.x no longer accepts them as arguments.

    # Add data residency if set to US (1.1x token cost)
    if pipe.valves.DATA_RESIDENCY == "us":
        payload["inference_geo"] = "us"

    # Add Fast Mode if enabled and model supports it (Opus 5.5 / Opus 5).
    # Two ways in: the admin valve turns it on for every request, the toggle
    # filter turns it on for a single message. Fast mode is a per-request
    # trade (latency against depth), so the per-message switch is the one
    # people actually want -- OR them rather than letting the valve win.
    fast_requested = pipe.valves.ENABLE_FAST_MODE or (__metadata__ or {}).get(
        "anthropic_fast", False
    )
    if fast_requested and model_info.get("supports_fast_mode", False):
        payload["speed"] = "fast"
        logger.debug("Fast Mode enabled for this request")
        
    # Handle "Effort" parameter (maps from OpenWebUI's reasoning_effort or user valves)
    # Effort works differently based on model capabilities
    effort_config = None
    effective_effort = None

    if model_info["supports_effort"]:
        # Clamp an effort value to what the current model supports.
        #   xhigh -> high if the model doesn't advertise xhigh (Opus 4.7 only)
        #   max   -> high if the model doesn't advertise max   (Opus 4.7/4.6, Sonnet 4.6)
        def _clamp_effort(value: str) -> str:
            """Downgrade an effort value the current model does not support to 'high'."""
            if value == "xhigh" and not model_info.get("supports_effort_xhigh"):
                return "high"
            if value == "max" and not model_info.get("supports_effort_max"):
                return "high"
            return value

        body_effort = body.get("reasoning_effort")
        if body_effort in ("low", "medium", "high", "xhigh", "max"):
            effective_effort = _clamp_effort(body_effort)
        else:
            effective_effort = _clamp_effort(__user__["valves"].EFFORT)

        effort_config = {"effort": effective_effort}
        logger.debug(f"Effort level set to: {effective_effort}")

    # Handle Thinking
    enable_thinking = __user__["valves"].ENABLE_THINKING or __metadata__.get(
        "anthropic_thinking", False
    )
    if not enable_thinking and model_info.get("thinking_always_on"):
        # Opus 5.5 400s on thinking:{"type":"disabled"}; effort is the only
        # knob, so "thinking off" becomes the cheapest effort instead.
        if effort_config is not None:
            logger.debug(
                f"Thinking can't be disabled on {actual_model_name}: "
                f"effort '{effective_effort}' -> 'low'"
            )
            effective_effort = "low"
            effort_config = {"effort": "low"}
        enable_thinking = True
    if enable_thinking and model_info["supports_thinking"]:
        # Opus 4.6 (supports adaptive thinking) uses effort as the control
        if model_info["supports_adaptive_thinking"]:
            thinking_config = {"type": "adaptive"}
        else:
            user_budget = __user__["valves"].THINKING_BUDGET_TOKENS
            max_tokens = min(
                body.get("max_tokens", model_info["max_tokens"]),
                model_info["max_tokens"],
            )
            context_limit = model_info.get("context_length", 200000)

            # For Claude 4 models with interleaved thinking+tools, allow up to context window
            if model_info.get("supports_thinking") and model_info.get(
                "supports_programmatic_calling"
            ):
                thinking_budget = min(user_budget, context_limit)
            else:
                # budget_tokens must be < max_tokens
                thinking_budget = (
                    min(user_budget, max_tokens - 1) if max_tokens > 1 else 1
                )
            thinking_config = {
                "type": "enabled",
                "budget_tokens": thinking_budget,
            }
            logger.debug(
                f"Using manual thinking with budget_tokens: {thinking_budget}, effort: {effective_effort}"
            )

        thinking_display = __user__["valves"].THINKING_DISPLAY
        if thinking_display in ("omitted", "summarized", "updates", "titles"):
            thinking_config["display"] = thinking_display

        # Replayed thinking blocks are bound to the request prefix (system,
        # tools, earlier messages). OpenWebUI owns that prefix and changes it
        # (tool toggles, RAG context, its own compaction), so models that
        # always enforce the check get drop_block up front; otherwise an
        # affected chat pays a failed request on every turn. On the others
        # (Fable 5.1, Opus 5.5, ...) block_binding is deliberately NOT sent: on
        # accounts created before 2026-08-31 it opts the request in to the
        # check, and blocks the model could still read get dropped
        # (live-verified 2026-09-22). Newer accounts get a 400 instead, which
        # the orchestrator retries once with drop_block.
        if model_info.get("prefix_check_enforced") and thinking_config["type"] == "adaptive":
            thinking_config["block_binding"] = {"prefix_mismatch_behavior": "drop_block"}

        payload["thinking"] = thinking_config
    elif model_info.get("prefix_check_enforced"):
        # Mythos 5.1 with the toggle off: it thinks anyway, adaptive is its default.
        payload["thinking"] = {
            "type": "adaptive",
            "block_binding": {"prefix_mismatch_behavior": "drop_block"},
        }
    elif model_info.get("thinking_on_by_default"):
        # Opus 5 / Sonnet 5 think unless told otherwise, so simply omitting the
        # `thinking` field no longer honours the toggle — send the explicit
        # disable. Sonnet 5.5 400s on "disabled"; its lowest setting is
        # "between_tools". Both are rejected at effort xhigh/max with a 400, so
        # the toggle also caps effort at high.
        off_type = model_info.get("thinking_off_type", "disabled")
        payload["thinking"] = {"type": off_type}
        if effective_effort in ("xhigh", "max"):
            logger.info(
                f"Thinking off on {actual_model_name}: effort "
                f"'{effective_effort}' is incompatible with thinking:{off_type}, "
                "clamping to 'high'"
            )
            effective_effort = "high"
            effort_config = {"effort": "high"}

    raw_messages = body.get("messages", []) or []
    refused_files: set = set()
    __files__, _ = await pipe._drop_unreadable_files(__files__, [], __user__, status, refused_files)
    await pipe._replace_media_parts(raw_messages, __metadata__, __user__, __files__, status)

    system_messages, processed_messages, previous_marker_metadata = (
        pipe._convert_messages_to_claude_format(raw_messages, __metadata__)
    )
    _, previous_marker_metadata = await pipe._drop_unreadable_files(
        [], previous_marker_metadata, __user__, status, refused_files
    )
    new_marker_metadata: List[str] = []

    # Extract container_id from previous metadata markers for multi-turn container reuse
    previous_container_id = None
    container_since = None  # messages in the request that created it
    for metadata_entry in previous_marker_metadata:
        # Format: "N:container_id:ENCODED_VALUE"
        parts = metadata_entry.split(":", 2)
        if len(parts) >= 3 and parts[1] == "container_id":
            own_container_id = pipe._own_container_id(__user__, unquote(parts[2]))
            if own_container_id:
                if own_container_id != previous_container_id:
                    container_since = int(parts[0])
                previous_container_id = own_container_id
                logger.debug(f"📦 Restored container_id from marker: {previous_container_id}")
            else:
                logger.info("📦 Ignored a container marker that is unsigned, too old or not this user's")

    # Track if Files API uploaded any files (for auto-enabling code execution)
    has_files_api_uploads = False
    user_valves_for_features = __user__["valves"]
    requested_skills = [
        s.strip()
        for s in (getattr(user_valves_for_features, "SKILLS", []) or [])
        if s and s.strip()
    ]
    use_files_api = bool(getattr(user_valves_for_features, "USE_FILES_API", False)) or bool(
        __metadata__.get("enforce_files_api")
    )
    has_full_files_attached = any(
        file.get("type") == "file" and file.get("context", "full") == "full"
        for file in (__files__ or [])
    )

    if requested_skills and has_full_files_attached and not use_files_api:
        await status.activity("Skills require Files API for attached files")
        await status.notification(
            "Anthropic API Skills cannot access attached files through OpenWebUI RAG or native PDF upload. "
            "Enable USE_FILES_API, use the Files API Toggle, or attach the Companion Filter so files are routed to Anthropic Files API."
        )

    if __files__ and use_files_api and not FILES_AVAILABLE:
        await status.complete("Files API unavailable")
        await status.notification(
            "Anthropic Files API mode was requested, but OpenWebUI Files/Storage support is unavailable in this runtime. "
            "Enable OpenWebUI Files support or disable Files API mode for this request."
        )

    # Files API mode: every attached file goes to Claude's container, and only
    # there -- its text is cut from OpenWebUI's sources. Whatever is not uploaded
    # (failed, or sent as PDF or text on an earlier turn) takes the paths below.
    other_files, other_markers = __files__, previous_marker_metadata
    if use_files_api and FILES_AVAILABLE and (
        __files__ or any(e.split(":", 2)[1:2] == ["upload"] for e in previous_marker_metadata)
    ):
        upload_blocks, new_marker_metadata, uploaded = await pipe._process_files_api_data(
            __files__, __event_emitter__, processed_messages, previous_marker_metadata, raw_messages,
            user=__user__, container_since=container_since,
        )
        if uploaded:
            has_files_api_uploads = True
            pipe._insert_file_blocks(processed_messages, upload_blocks)
            pipe._remove_specific_sources_from_rag_message(processed_messages, list(uploaded.values()))
            other_files = [f for f in __files__ or [] if f.get("id") not in uploaded]
            other_markers = [
                e for e in previous_marker_metadata
                if unquote(e.split(":", 2)[-1]).partition(":")[0] not in uploaded
            ]

    # Native-PDF anchors persisted on earlier turns. OpenWebUI drops full-context
    # files from __files__ on follow-up turns (it only sends a file in __files__
    # the turn it was attached). Without restoring the document block from these
    # markers, the native PDF vanishes from the cache prefix on every later turn,
    # which both hides the PDF from the model and forces a full cache rebuild.
    has_prior_pdf_markers = any(
        len(e.split(":", 2)) >= 3 and e.split(":", 2)[1] == "pdf"
        for e in (other_markers or [])
    )

    native_pdf_ids: set = set()

    if __user__["valves"].USE_PDF_NATIVE_UPLOAD and (other_files or has_prior_pdf_markers):
        # Native PDF upload (base64 document blocks) — only PDFs.
        # Each PDF is anchored to the user-message it was first attached
        # to (tracked via metadata markers); never to msg[0]. This keeps
        # the byte-prefix of the conversation cache-stable across turns.
        # This branch also runs on follow-up turns with an empty __files__
        # as long as a prior PDF marker exists, so the document block is
        # restored at its original anchor instead of disappearing.
        native_pdfs = pipe._native_pdf_ids(other_files, other_markers)
        native_pdf_ids = set(native_pdfs)
        native_pdf_filenames = list(dict.fromkeys(n for n in native_pdfs.values() if n))
        pdf_blocks_by_user_msg, pdf_markers = (
            await pipe._get_full_context_pdfs(
                other_files, other_markers, processed_messages, raw_messages,
                native_pdf_ids=native_pdf_ids, user=__user__,
            )
        )
        new_marker_metadata.extend(pdf_markers)
        if pdf_blocks_by_user_msg:
            pipe._insert_file_blocks(processed_messages, pdf_blocks_by_user_msg)

        # Remove RAG sources for native-PDF files on every turn, even
        # when the PDF block itself was restored from prior metadata.
        # Otherwise OpenWebUI can re-inject the same PDF as <context>
        # on the latest user message after the PDF is already attached
        # natively.
        if native_pdf_filenames:
            logger.debug(
                f"📋 RAG: Removing {len(native_pdf_filenames)} native PDF source(s) from RAG"
            )
            pipe._remove_specific_sources_from_rag_message(
                processed_messages, native_pdf_filenames
            )

    # Full-context uploads that neither the Files API nor native PDF upload
    # claimed (EPUB, DOCX, TXT, MD — and PDFs too when native upload is off).
    # OpenWebUI merges them into its <context> RAG template on the last user
    # message, where the cache-control pass must treat them as volatile and the
    # breakpoint lands in front of them: the whole file is re-sent uncached on
    # every turn. Anchor them like PDFs instead and cut them out of the
    # template, so the existing breakpoint covers them.
    (
        full_ctx_blocks_by_user_msg,
        full_ctx_markers,
        full_ctx_filenames,
    ) = await pipe._get_full_context_texts(
        other_files,
        other_markers,
        processed_messages,
        raw_messages,
        exclude_pdfs=False,
        full_text_ids=await pipe._full_text_file_ids(other_files, __metadata__, __user__),
        native_pdf_ids=native_pdf_ids,
        user=__user__,
    )
    if full_ctx_blocks_by_user_msg:
        pipe._insert_file_blocks(processed_messages, full_ctx_blocks_by_user_msg)
        new_marker_metadata.extend(full_ctx_markers)
    if full_ctx_filenames:
        logger.debug(
            f"📋 RAG: Removing {len(full_ctx_filenames)} full-context source(s) from RAG"
        )
        pipe._remove_specific_sources_from_rag_message(
            processed_messages, full_ctx_filenames
        )

    ## Tools Handling
    # Correct Order for Caching: Tools, System, Messages
    tools_list, api_tool_names = pipe._convert_tools_to_claude_format(
        __tools__, body, actual_model_name, __user__, __metadata__
    )

    # Code execution on request: the Code Execution toggle / Companion Filter
    # flag, or (CODE_EXECUTION valve) OpenWebUI's Code Interpreter button. The
    # model's Code Interpreter builtin switch can turn these off; the automatic
    # cases below (Files API, programmatic calling) need the tool and stay.
    activate_code_execution = bool(
        __metadata__.get("activate_code_execution_tool", False)
        or (pipe.valves.CODE_EXECUTION and (__metadata__.get("features") or {}).get("code_interpreter"))
    ) and owui_builtin_allowed(__metadata__, "code_interpreter")

    # Auto-enable code execution when Files API uploaded files (container_upload needs it)
    if has_files_api_uploads:
        activate_code_execution = True

    # Auto-enable code execution when programmatic tool calling is active
    # (programmatic calling requires code execution to orchestrate tool calls)
    if (
        pipe.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING
        and model_info.get("supports_programmatic_calling", False)
        and tools_list  # Only when there are tools to call programmatically
    ):
        activate_code_execution = True

    # Check if any dynamic filtering web tools (20260209) are in tools_list.
    # These tools cause the API to AUTO-INJECT code_execution internally.
    # We must NOT add code_execution_20250825 manually when these are present —
    # doing so triggers: "Auto-injecting tools would conflict with existing tool names"
    # However, code_execution_20260120 (programmatic) CAN coexist because we provide
    # it explicitly and the API won't auto-inject a second code_execution.
    has_dynamic_filtering_tools = any(
        t.get("type", "").endswith("_20260209") for t in tools_list
    )
    has_code_execution = any(
        t.get("name") == "code_execution" for t in tools_list
    )

    # Open Terminal bridge is mutually exclusive with the code_execution sandbox:
    # when Claude's native bash / text_editor tools are wired to the real
    # terminal session, don't also hand it Anthropic's ephemeral server sandbox
    # for the same operations. No terminal → these tools are absent and
    # code_execution is injected as usual.
    has_native_terminal_tools = any(
        t.get("name") in ("bash", "str_replace_based_edit_tool") for t in tools_list
    )

    # Determine which code_execution version to add
    use_programmatic_code_exec = (
        pipe.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING
        and model_info.get("supports_programmatic_calling", False)
    )

    if activate_code_execution and not model_info.get("supports_code_execution_tool", True):
        logger.warning(f"Code execution skipped: /v1/models reports no code execution tool for {actual_model_name}")
    elif activate_code_execution and not has_code_execution and not has_native_terminal_tools:
        if use_programmatic_code_exec:
            # Always add code_execution_20260120 for programmatic calling,
            # even alongside dynamic filtering tools (it supersedes the auto-injected one)
            code_exec_type = "code_execution_20260120"
            tools_list.insert(0, {"type": code_exec_type, "name": "code_execution"})
            has_code_execution = True
        elif not has_dynamic_filtering_tools:
            # Only add code_execution_20250825 if no dynamic filtering
            # (dynamic filtering auto-injects its own code_execution)
            code_exec_type = "code_execution_20250825"
            tools_list.insert(0, {"type": code_exec_type, "name": "code_execution"})
            has_code_execution = True
        # else: dynamic filtering tools present, no programmatic → let API auto-inject

    # Anthropic's tool replaces OpenWebUI's: offering both lets the model pick
    # the one that cannot do what the native one does (citations, cache).
    tools_list = drop_replaced_owui_tools(tools_list)

    if requested_skills and not has_code_execution:
        await status.activity("Skills require Anthropic code_execution")
        await status.notification(
            "Anthropic API Skills require Anthropic code_execution. Enable the Code Execution Toggle, "
            "or attach the Companion Filter so OpenWebUI code_interpreter requests set activate_code_execution_tool."
        )

    # Create Headers - check UserValves API key first
    api_key = pipe._effective_api_key(__user__)

    headers = {
        "x-api-key": api_key,
        "anthropic-version": pipe.API_VERSION,
        "content-type": "application/json",
    }

    beta_headers: list[str] = []

    if has_code_execution and activate_code_execution:
        beta_headers.append("files-api-2025-04-14")
    if (
        pipe.valves.ENABLE_INTERLEAVED_THINKING
        and model_info["supports_thinking"]
        and not model_info["supports_adaptive_thinking"]
    ):
        beta_headers.append("interleaved-thinking-2025-05-14")

    # Add Files API beta header when files were uploaded but code_execution
    # wasn't otherwise activated (standalone file upload scenario)
    if has_files_api_uploads and "files-api-2025-04-14" not in beta_headers:
        beta_headers.append("files-api-2025-04-14")

    # Skills Integration. Anthropic expects an object container:
    # {"skills": [...]}, optionally with {"id": previous_container_id} for reuse.
    if requested_skills and has_code_execution:
        if "skills-2025-10-02" not in beta_headers:
            beta_headers.append("skills-2025-10-02")
        if "files-api-2025-04-14" not in beta_headers:
            beta_headers.append("files-api-2025-04-14")

        # Validate skills (cached to avoid API calls on every turn)
        validated_skills = await pipe._validate_and_get_skills(
            requested_skills,
            api_key,
            __event_emitter__,
        )
        if validated_skills:
            container: dict[str, Any] = {"skills": validated_skills}
            if previous_container_id:
                container["id"] = previous_container_id
            payload["container"] = container
            logger.debug(f"🔧 Added {len(validated_skills)} skills")
        else:
            await status.notification(
                f"No valid Anthropic API Skills found from requested list: {', '.join(requested_skills)}. Skills ignored."
            )
    elif previous_container_id:
        # Reuse container from previous turn for code execution state continuity
        payload["container"] = previous_container_id
        logger.info(f"📦 Reusing container from previous turn: {previous_container_id}")

    # Add advisor tool beta
    if __user__["valves"].ENABLE_ADVISOR_TOOL:
        beta_headers.append("advisor-tool-2026-03-01")

    # OpenWebUI's own Context Compaction (admin setting, runs before any filter
    # or pipe) has already summarized this chat when its marker sits in the
    # system prompt. Two summarizers on one conversation is waste: OpenWebUI
    # wins for that request and the API-side compaction stays off.
    owui_compacted = any(
        isinstance(_b, dict) and "[CONVERSATION SUMMARY]" in str(_b.get("text", ""))
        for _b in (system_messages or [])
    )
    if owui_compacted and __user__["valves"].ENABLE_COMPACTION:
        logger.info("OpenWebUI context compaction detected - skipping API-side compaction for this request")

    # Add compaction if enabled and model supports it. New beta support may need
    # MODEL_CAPABILITY_OVERRIDES because API capability metadata can lag.
    if (
        __user__["valves"].ENABLE_COMPACTION
        and not owui_compacted
        and model_info.get("supports_compaction", False)
    ):
        if "context-management-2025-06-27" not in beta_headers:
            beta_headers.append("context-management-2025-06-27")
        beta_headers.append("compact-2026-01-12")

        compact_edit: dict[str, Any] = {
            "type": "compact_20260112",
            "trigger": {
                "type": "input_tokens",
                "value": __user__["valves"].COMPACTION_TRIGGER_TOKENS,
            },
        }
        if __user__["valves"].COMPACTION_INSTRUCTIONS.strip():
            compact_edit["instructions"] = __user__["valves"].COMPACTION_INSTRUCTIONS.strip()

        if "context_management" not in payload:
            payload["context_management"] = {"edits": []}
        payload["context_management"]["edits"].append(compact_edit)

    if model_info["supports_effort"] and effort_config:
        payload["output_config"] = effort_config

    # Add Fast Mode beta header whenever the request actually asks for fast
    # speed. Bind to payload["speed"] -- set above from the valve OR the
    # per-message toggle and already gated on supports_fast_mode -- so the
    # opt-in header follows the toggle, not just the admin valve. Only the
    # research-preview model (Opus 5) needs it; Opus 5.5 is GA.
    if payload.get("speed") == "fast" and model_info.get("fast_mode_beta"):
        beta_headers.append("fast-mode-2026-02-01")

    _thinking = payload.get("thinking") or {}
    if _thinking.get("display") == "updates":
        beta_headers.append("thinking-display-updates-2026-08-18")
    elif _thinking.get("display") == "titles":
        beta_headers.append("thinking-display-titles-2026-12-01")
    if "block_binding" in _thinking:
        beta_headers.append("thinking-binding-controls-2026-08-01")

    # Server-side fallback on safety refusals. Claude API only — not supported on
    # Bedrock / Vertex / Foundry or the Batches API, so it stays off whenever the
    # base URL is not Anthropic's, and for models without fallback (Haiku 5.5).
    fallback_mode = getattr(pipe.valves, "REFUSAL_FALLBACK", "off")
    if (
        fallback_mode != "off"
        and pipe.valves.ANTHROPIC_BASE_URL.rstrip("/") == pipe._DEFAULT_API_BASE
        and model_info.get("supports_refusal_fallback", True)
    ):
        beta_headers.append("server-side-fallback-2026-07-01")
        if fallback_mode != "default" and fallback_mode not in PERMITTED_REFUSAL_FALLBACKS.get(
            pipe._normalize_model_name(actual_model_name), ()
        ):
            logger.info(
                f"Refusal fallback '{fallback_mode}' is not permitted for {actual_model_name}, using 'default'"
            )
            fallback_mode = "default"
        # `fallbacks` is not a named SDK parameter yet, so pass it through
        # extra_body (same route as `diagnostics`) instead of as a kwarg the
        # installed SDK version may reject.
        _fallbacks = (
            "default" if fallback_mode == "default" else [{"model": fallback_mode}]
        )
        payload.setdefault("extra_body", {})["fallbacks"] = _fallbacks
        logger.debug(f"Server-side refusal fallback: {_fallbacks}")

    # Cache diagnostics beta — only meaningful with prompt caching active. Always
    # send `diagnostics.previous_message_id` (null on first turn) so the API can
    # report `cache_miss_reason` whenever the cache prefix diverged from last turn.
    if (
        getattr(pipe.valves, "ENABLE_CACHE_DIAGNOSTICS", False)
        and pipe.valves.CACHE_CONTROL != "cache disabled"
    ):
        # GA since 2026-09-23: the `diagnostics` object alone opts in.
        chat_id_for_diag = __metadata__.get("chat_id") if __metadata__ else None
        # Prefer the response id persisted as a `cachediag` marker on the prior
        # assistant message (survives pipe restarts / multiple workers). Fall
        # back to the in-memory state dict only if no marker is present.
        previous_message_id = None
        for _entry in previous_marker_metadata:
            _parts = _entry.split(":", 2)
            if len(_parts) >= 3 and _parts[1] == "cachediag":
                previous_message_id = unquote(_parts[2])
        if previous_message_id is None and chat_id_for_diag:
            previous_message_id = pipe._cache_diagnostics_state.get(chat_id_for_diag)
        # `diagnostics` is not a native SDK parameter — pass it via extra_body
        # so the SDK forwards it as-is in the JSON request body.
        payload.setdefault("extra_body", {})["diagnostics"] = {
            "previous_message_id": previous_message_id
        }
        logger.debug(
            f"[CACHE-DIAG] previous_message_id={previous_message_id} chat_id={chat_id_for_diag}"
        )

    # A compaction block replayed from history requires the compaction beta even
    # when API-side compaction isn't enabled for this turn — otherwise Anthropic
    # 400s with "Input tag 'compaction' does not match any of the expected tags".
    # This keeps previously-compacted chats replayable regardless of valve state.
    def _messages_have_compaction_block(msgs) -> bool:
        """Return True if any message content contains a 'compaction' type block."""
        for _m in msgs or []:
            _content = _m.get("content") if isinstance(_m, dict) else None
            if isinstance(_content, list):
                for _block in _content:
                    if isinstance(_block, dict) and _block.get("type") == "compaction":
                        return True
        return False

    if _messages_have_compaction_block(processed_messages):
        if "context-management-2025-06-27" not in beta_headers:
            beta_headers.append("context-management-2025-06-27")
        if "compact-2026-01-12" not in beta_headers:
            beta_headers.append("compact-2026-01-12")

    if beta_headers and len(beta_headers) > 0:
        headers["anthropic-beta"] = ",".join(beta_headers)
        # Add betas list to payload for beta.messages.stream
        payload["betas"] = beta_headers

    ## Tool Choice Handling
    if __metadata__.get("web_search_enforced"):
        # Check if web_search is actually in the tools list
        web_search_tool = next((t for t in tools_list if t.get("name") == "web_search"), None)
        # "Thinking off" is a missing field or an explicit "disabled".
        thinking_off = payload.get("thinking", {}).get("type", "disabled") == "disabled"
        if web_search_tool:
            if thinking_off and not model_info.get("supports_forced_tool_choice", True):
                payload["tool_choice"] = {"type": "auto"}
                logger.info(
                    f"{actual_model_name} rejects forced tool_choice - web_search added but not enforced (tool_choice=auto)"
                )
            elif thinking_off:
                # No thinking active - enforce web_search
                if web_search_tool["type"] == "web_search_20260209":
                    # Callable from code only by default; the API rejects a
                    # tool_choice for a tool without the "direct" caller.
                    web_search_tool["allowed_callers"] = ["direct", "code_execution_20260120"]
                payload["tool_choice"] = {"type": "tool", "name": "web_search"}
                logger.debug("Enforcing web_search via tool_choice")
            else:
                # Thinking is active - cannot enforce web_search, but it's still available
                payload["tool_choice"] = {"type": "auto"}
                logger.debug(
                    "Thinking active - web_search added but not enforced (tool_choice=auto)"
                )
        else:
            # No enforcement - use auto tool choice
            payload["tool_choice"] = {"type": "auto"}

    # API tool_choice passthrough
    # If no tool_choice was set by web_search enforcement, pass through from body
    if "tool_choice" not in payload and body.get("tool_choice"):
        api_tc = body["tool_choice"]
        if isinstance(api_tc, dict) and "function" in api_tc:
            # OpenAI format: {"type": "function", "function": {"name": "X"}}
            payload["tool_choice"] = {
                "type": "tool",
                "name": api_tc["function"]["name"],
            }
        elif isinstance(api_tc, str):
            # OpenAI string format: "auto", "none", "required"
            mapping = {"auto": "auto", "none": "none", "required": "any"}
            payload["tool_choice"] = {"type": mapping.get(api_tc, api_tc)}
        else:
            # Already in Anthropic format or other dict format
            payload["tool_choice"] = api_tc
        if (
            isinstance(payload["tool_choice"], dict)
            and payload["tool_choice"].get("type") in ("tool", "any")
            and not model_info.get("supports_forced_tool_choice", True)
        ):
            logger.info(
                f"{actual_model_name} rejects tool_choice {payload['tool_choice']} - degrading to auto"
            )
            payload["tool_choice"] = {"type": "auto"}
        logger.debug(f"API tool_choice passthrough: {payload['tool_choice']}")

    # Filter stale tool_search references for tools toggled OFF.
    # History `tool_search_tool_result` blocks list `tool_references` for tools
    # the search surfaced on an earlier turn.  If such a user tool is no longer
    # enabled it is absent from `tools`, and replaying the reference makes the
    # API reject the request with 400 "Tool reference 'X' not found in available
    # tools".  Drop the missing references entirely rather than re-advertising a
    # disabled tool: a stub definition would let the model call a non-functional
    # tool again.  The cache is already invalidated by the tool-set change
    # (`tools_changed`), so editing history here costs nothing extra.
    _reserved_server_tool_names = {
        "web_search",
        "web_fetch",
        "code_execution",
        "bash",
        "str_replace_based_edit_tool",
        "str_replace_editor",
        "computer",
        "tool_search_tool_regex",
        "tool_search_tool_bm25",
        "advisor",
    }
    _present_tool_names = {
        t.get("name")
        for t in tools_list
        if isinstance(t, dict) and t.get("name")
    }
    for _msg in processed_messages:
        _content = _msg.get("content") if isinstance(_msg, dict) else None
        if not isinstance(_content, list):
            continue
        for _block in _content:
            if not isinstance(_block, dict) or _block.get("type") != "tool_search_tool_result":
                continue
            _inner = _block.get("content")
            if not isinstance(_inner, dict):
                continue
            _refs = _inner.get("tool_references")
            if not isinstance(_refs, list):
                continue
            _kept = [
                _ref
                for _ref in _refs
                if isinstance(_ref, dict)
                and (
                    _ref.get("tool_name") in _present_tool_names
                    or _ref.get("tool_name") in _reserved_server_tool_names
                )
            ]
            if len(_kept) != len(_refs):
                _dropped = [
                    _ref.get("tool_name")
                    for _ref in _refs
                    if _ref not in _kept
                ]
                _inner["tool_references"] = _kept
                logger.info(
                    f"[TOOL-FILTER] Dropped stale tool_search references "
                    f"(tool no longer enabled): {_dropped}"
                )

    payload["tools"] = tools_list

    # Tool search nudge: deferred tools are stripped from the prompt prefix, so the
    # model can't see them and tends to claim it lacks the capability. Tell it to
    # search first. The deferred names are listed (Anthropic's tool search tips:
    # name what can be searched for); without them the model picked web_search over
    # a deferred get_weather the user asked for. Sorted, and a function of the tool
    # set only, so it changes exactly when the tools array does -- no extra churn.
    _deferred_names = sorted(
        _t["name"] for _t in tools_list
        if isinstance(_t, dict) and _t.get("defer_loading") and _t.get("name")
    )
    if _deferred_names:
        _tool_search_nudge = {
            "type": "text",
            "text": (
                "Some available tools are not listed directly in this request; they are "
                "loaded on demand via the tool search tool (tool_search_tool_*). Before "
                "telling the user you cannot do something or that you lack access to a tool, "
                "call the tool search tool to find a relevant tool, then use whatever it returns. "
                "Prefer a matching tool from this list over web search: "
                + ", ".join(_deferred_names)
            ),
        }
        if isinstance(system_messages, list):
            system_messages = system_messages + [_tool_search_nudge]
        elif system_messages:
            system_messages = [{"type": "text", "text": str(system_messages)}, _tool_search_nudge]
        else:
            system_messages = [_tool_search_nudge]

    # Open Terminal + Anthropic's code execution sandbox in one request: asked to
    # "run X in the terminal", the model used the sandbox (bash_code_execution),
    # which cannot see the user's machine. Static text, only in that combination.
    _tool_names = {_t.get("name") for _t in tools_list if isinstance(_t, dict)}
    _md = __metadata__ or {}
    if (_md.get("machine_id") or _md.get("terminal_id")) and "code_execution" in _tool_names:
        _terminal_hint = {
            "type": "text",
            "text": (
                "The user's terminal is reached only through the terminal tools "
                f"({', '.join(sorted(_tool_names & {'bash', 'run_command', 'str_replace_based_edit_tool', 'write_file', 'read_file'})) or 'run_command'}). "
                "code_execution is a separate, isolated sandbox without access to the user's "
                "terminal or files; use it only for calculations or analysis, never when the "
                "user refers to their terminal, machine or files there."
            ),
        }
        system_messages = (system_messages if isinstance(system_messages, list)
                           else ([{"type": "text", "text": str(system_messages)}] if system_messages else []))
        system_messages = system_messages + [_terminal_hint]

    # Processing Messages and Caching
    if system_messages and len(system_messages) > 0:
        payload["system"] = system_messages

    payload["messages"] = processed_messages

    # Last step before the payload leaves: give every content block one
    # deterministic key order. Live blocks come from SDK objects and replayed
    # blocks from literal dicts, so the same content otherwise serializes to
    # different bytes -- and the prefix cache compares bytes. Done here rather
    # than at each construction site so it cannot be forgotten, and after
    # cache_control placement so those markers are ordered too.
    payload["messages"] = pipe._canonicalize_block(payload["messages"])
    if payload.get("system") is not None:
        payload["system"] = pipe._canonicalize_block(payload["system"])

    return payload, headers, new_marker_metadata, api_tool_names
