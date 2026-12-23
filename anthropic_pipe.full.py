"""
title: Anthropic API Integration
id: anthropic_new
author: Podden (https://github.com/Podden/)
github: https://github.com/Podden/openwebui_anthropic_api_manifold_pipe
original_author: Balaxxe (Updated by nbellochi)
version: 0.12.0
license: MIT
requirements: pydantic>=2.0.0, anthropic~=2.7, pillow-heif>=0.18.0
environment_variables:
    - ANTHROPIC_API_KEY (required)

Supports:
- Uses Anthropic Python SDK
- File API with Skills and Code Execution
- Fetch Claude Models from API Endpoint
- Tool Call Loop (call multiple Tools in the same response)
- web_search Tool
- web_fetch Tool (URL content retrieval)
- citations for web_search
- Streaming responses
- Prompt caching (server-side) compatible with Openwebui Memory and RAG System
- Prompt Caching of System Prompts, Messages- and Tools Array (controllable via Valve)
- Comprehensive error
- Image processing
- Web_Search Toggle Action
- Fine Grained Tool Streaming
- Extended Thinking Toggle Action
- Code Execution Tool
- Compaction
- Vision
- Tool Search (BM25/Regex)
- Native PDF Upload (visual PDF analysis with charts/images)
- Agent Skills (pptx, xlsx, docx, pdf and custom skills)
- Fast Mode for Fable 5.2 and Opus 5.5 / 5
- Message threads for tool loops (beta, optional)
- Programmatic Tool Calling (tools callable from code execution)
- Server-side fallback on safety refusals

Changelog (older versions: README.md in the repository):
v0.12.0 (OpenWebUI 0.14.3; 0.13 keeps working)
- Claude Opus 5.6 and Sonnet 5.6: model data, prices, advisor pairs and refusal fallbacks. Both reject a request whose system prompt, tools or older messages changed since a thinking block was signed; the pipe tells the API to drop such blocks instead. Neither accepts a forced tool: with the Web Search button on, Claude decides itself whether to search. With thinking off they run at effort low.
- New valve NEWEST_MODELS (off by default): adds one entry each for the newest Opus, Sonnet, Haiku and Fable. Icon, filters, access and position are set once and stay when a new model comes out. Behaviour and price change with the model behind the entry.
- New toggle filter "Anthropic Effort": pick the effort level from the chat input. It turns thinking on.
- THINKING_DISPLAY has a new option "titles": short titles of the thinking steps as status line.
- Chats with an attached file keep their prompt cache from the second message on. OpenWebUI 0.14 removes its file list from the text it reports, so the pipe moved the list and the cached prefix changed.
- Open Terminal: commands may run as long as their own `wait` allows (300 s by default) instead of being cut after TOOL_CALL_TIMEOUT. Background commands on OpenWebUI 0.14 are reported once, not twice. ask_user, delegate_task and run_program have no pipe timeout.
- Tools: OpenWebUI 0.14's new builtin tools are known to tool search, wrong arguments to a builtin return OpenWebUI's error text, and a tool the admin switched off for a model can no longer be reached through the fallback.
- The Web Search button forces a search again when thinking is off (Opus 5, Sonnet 5, Haiku 5.5). With thinking on, and on models that reject a forced tool (Opus 5.5 / 5.6, Sonnet 5.5 / 5.6, Fable and Mythos 5.1 / 5.2), Claude decides itself.
- Files API mode (toggle or USE_FILES_API) uploads every attached file, not only those with "Use Full Document", and keeps the upload in its message on later turns. No more 400 when OpenWebUI adds its skills list; a failed upload shows a notification. With the USE_FILES_API valve the file's text no longer goes out as well: Claude reads the file in its container.
- Attached files are only read if the user may read them, by OpenWebUI's own rule (owner, admin, or shared with the user). Until now a file id from the client was enough. A refused file is left out and the user is told.
- Security: a code execution container is only reused by the user and API key it was started for, for 29 days. The marker in the chat is signed with WEBUI_SECRET_KEY; before, a cloned chat led into the container of the original author. Running chats start one new container; without WEBUI_SECRET_KEY every turn does.
- Several tool calls one after the other in one code execution script work. Before, the same request was repeated until MAX_TOOL_CALLS.
- Later turns keep a script whose calls finished one after the other, with its results. OpenWebUI dropped it from the history.
- After an update or restart the pipe loads the model data with the first message. Before, programmatic tool calling stayed off until somebody opened the model list.
- Fixed a 400 ("tool_use ids were found without tool_result blocks") when Claude called a tool from code execution while a web search ran in the same answer.
- Sonnet 5.5 and Haiku 5.5 sometimes put all tool arguments under one extra `params` key. The pipe unwraps them, so the call no longer fails and costs another round.
- Audio and video attachments reach Claude as their stored transcript, or as a clear note if there is none.
- The pipe waits about 1, 2 and 4 seconds between its own retries when Anthropic is overloaded or the connection fails; before, they followed each other without a pause.
- An unknown stop reason ends the answer and keeps its text. A retry after a broken stream keeps the text of earlier rounds.
- Files Claude makes in code execution show as file cards and images on the answer, in addition to the link in the code block (#62, reported by @ryudwig).
- A tool call without a result, or a result without its call (stopped or edited turn, history of another model), no longer blocks the chat with a 400 (#57, reported by @bmc0923).
- LEGACY_CHAT_MIGRATION is skipped on OpenWebUI below 0.12.2: version 0.11.0 replaces the whole chat when the pipe writes it back.

v0.11.7
- New valve MODEL_FILTER: narrows the model list the pipe shows in OpenWebUI. Comma-separated ids or patterns (* ? [), case-insensitive; a leading ! hides matches, e.g. `!claude-*-4-*, !claude-opus-5` keeps every model except the 4.x generation and Opus 5. Applies to ENABLED_MODELS too; empty shows all models as before. A hidden model is gone from OpenWebUI as a whole: an old chat on it continues with another model without a notice (OpenWebUI 0.14.3), and the API answers "Model not found", until it is listed again.

v0.11.6
- Files OpenWebUI puts into the prompt whole are cached: those chosen with "Use Full Document" as before, and now also those under OpenWebUI's full-text threshold (Admin > Documents > Full Text Threshold), recognised from the sources OpenWebUI reports. They were re-sent uncached on every turn.
- With "Always use full context" (Admin > Documents) on, each attached file goes as its stored text in one cached block instead of all its chunks uncached on every turn. PDFs stay text there: native upload is still the "Use Full Document" click, so a long book does not hit the API's 100-page limit for native PDFs.
- A file keeps the form of its first turn (native PDF or text) for the whole chat. Switching USE_PDF_NATIVE_UPLOAD mid-chat sent a "Use Full Document" PDF twice, as document and as text.

"""

import re
import os
import base64
import traceback
import inspect
import hashlib
import hmac
import fnmatch
from datetime import datetime
from types import SimpleNamespace
from collections.abc import Awaitable
import asyncio
import contextvars
import html
import json
import logging
import random
import time
from dataclasses import dataclass, field
from urllib.parse import quote, unquote
from typing import Any, Callable, List, Union, Dict, Optional, Tuple
from pydantic import BaseModel, Field, field_validator
from anthropic import (
    APIStatusError,
    AsyncAnthropic,
    RateLimitError,
    APIConnectionError,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    PermissionDeniedError,
    NotFoundError,
    OverloadedError,
    UnprocessableEntityError,
)

from typing import Literal
from fastapi import Request

logger = logging.getLogger(__name__)
# The SDK dumps every request body (messages, system prompt, metadata) at DEBUG;
# under GLOBAL_LOG_LEVEL=DEBUG that puts chat content into the server log.
logging.getLogger("anthropic").setLevel(logging.INFO)

# =============================================================================
# COMPILED REGEX PATTERNS
# Pre-compiled patterns for performance - avoids re-compiling on every call
# =============================================================================

# NOTE: Thinking blocks must NEVER be removed from assistant messages!
# Per Anthropic API docs:
# - During tool use loops: thinking blocks MUST be preserved unmodified in assistant content
# - Multi-turn: thinking blocks from prior turns CAN be omitted (API filters them),
#   but preserving them is preferred
# - The entire sequence of consecutive thinking blocks must match the original model output
# - signature field is critical and must be preserved exactly
# - Interleaved thinking (Claude 4): thinking blocks can appear BETWEEN tool calls
# Previously PATTERN_THINKING_BLOCK was defined here but never used - removed as dead code.

# Patterns to extract memories injected by the OpenWebUI Memory System into the
# system prompt. Both forms are volatile: OpenWebUI re-retrieves and re-ranks the
# memories per request, so leaving them in `system` reports back from the API as
# cache_miss_reason=system_changed on every single turn. They are relocated to the
# last user message instead, which sits behind the cached prefix.
#
# Legacy form: everything after "\nUser Context:\n" to end of string.
PATTERN_USER_CONTEXT = re.compile(r"\nUser Context:\n(.*)$", flags=re.DOTALL)
# Current form (utils/memory.py): a <memory_context> element, appended or
# prepended to the system message depending on OpenWebUI version.
PATTERN_MEMORY_CONTEXT = re.compile(
    r"<memory_context>(.*?)</memory_context>", flags=re.DOTALL
)

# Header the relocated memories are prefixed with when they are appended to the
# last user message. Single source of truth: the injector writes it and
# _cache_last_stable_message recognises it to keep the breakpoint off a message
# carrying volatile content. If the two ever drift apart, the memories land
# inside the cached prefix and every turn pays a rewrite of the whole history.
MEMORY_CONTEXT_APPENDIX_HEADER = (
    "\n\n---\n**IMPORTANT:** The following is NOT part of the user's message, "
    "but context from a memory system to help answer the user's questions:\n\n"
)

PATTERN_EMPTY_CONTEXT = re.compile(r"<context>\s*</context>", flags=re.DOTALL)

# Pattern to find remaining source tags (for checking if all were removed)
PATTERN_SOURCE_TAGS = re.compile(r"<source[^>]*>.*?</source>", flags=re.DOTALL)

# RAG template fallback, for requests without the metadata signal (see
# _split_rag_into_trailing_block). OpenWebUI's default template opened with
# "### Task:" up to 0.13.4; 0.13.5 opens with the sentence below, which itself
# mentions <context> once before the real one.
PATTERN_RAG_MESSAGE = re.compile(
    r"(?:### Task:|Answer the user's message using the sources inside <context>).*?<context>.*?</context>",
    re.DOTALL,
)

# Pattern to strip OpenWebUI <details type="tool_calls"> blocks from conversation history.
# These are UI-rendering artifacts that cause Claude 4.6 models to pattern-match and
# generate fake tool call HTML instead of making actual API tool_use calls.
# NOTE: negative lookahead excludes our persisted server-tool carrier blocks
# (which also use type="tool_calls" so OpenWebUI's Svelte parser groups them
# with adjacent <details type="reasoning"> / <details type="code_interpreter">).
# Those carriers are identified by data-payload-b64 and processed separately.
PATTERN_TOOL_CALLS_DETAILS = re.compile(
    r'\n?<details type="tool_calls"(?![^>]*data-payload-b64=)[^>]*>.*?</details>\n?',
    flags=re.DOTALL,
)

# Pattern to MATCH (not strip) <details type="tool_calls"> blocks for structured
# reconstruction into tool_use/tool_result Claude API blocks on replay.
# Group 1 captures the attributes string (id, name, arguments, result, done, error).
# Attribute values are html.escape()'d JSON — no raw '"' inside — so a simple
# `(\w+)="([^"]*)"` attribute parser is safe.
# Negative lookahead mirrors PATTERN_TOOL_CALLS_DETAILS so server-tool carriers
# don't get pulled into the client-side tool_use reconstruction path.
PATTERN_TOOL_CALLS_BLOCK = re.compile(
    r'\n?<details type="tool_calls"(?![^>]*data-payload-b64=)([^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)
PATTERN_TOOL_CALLS_ATTRS = re.compile(r'(\w+)="([^"]*)"')

# Pattern to MATCH <details type="reasoning"> blocks for reconstruction into
# structured Claude API ``thinking`` blocks on replay. Group 1 captures the
# attribute string (for signature extraction), group 2 captures the body
# (between </summary> and </details>) where each line is prefixed with "> ".
# The signature is stored as ``data-signature="..."`` (html.escape'd) and
# must be html.unescape'd before being sent back to the API byte-exact.
PATTERN_REASONING_BLOCK = re.compile(
    r'\n?<details type="reasoning"([^>]*)>\s*<summary>[^<]*</summary>\s*(.*?)\s*</details>\n?',
    flags=re.DOTALL,
)
# Matches a quoted-line body: strips the leading "> " prefix per line.
PATTERN_REASONING_QUOTED_LINE = re.compile(r'^>\s?', flags=re.MULTILINE)

# Patterns to MATCH persisted server-tool carrier blocks for round-trip
# reconstruction into structured Claude API blocks.
#
# CARRIER FORMAT: <details type="tool_calls" data-block-kind="server_tool_use|server_tool_result" data-payload-b64="...">
#
# type="tool_calls" is critical: OpenWebUI's Svelte parser
# (GROUPABLE_DETAIL_TYPES = {'tool_calls','reasoning','code_interpreter'})
# only merges consecutive <details> into the single "Exploring/Explored"
# bubble when all siblings use one of those three types. Using a custom type
# like "server_tool_use" placed BETWEEN reasoning and code_interpreter blocks
# breaks the group and renders as three separate collapsibles.
#
# data-block-kind disambiguates server-tool carriers from regular OpenWebUI
# tool_calls UI blocks (which we still want to strip via
# PATTERN_TOOL_CALLS_DETAILS above).
#
# The opaque block payload (id, name, input for server_tool_use;
# tool_use_id + content array for *_tool_result) is stored as a base64-encoded
# JSON blob in ``data-payload-b64`` for byte-exact round-trip — preserving
# thinking-block ordering (otherwise: 400 "thinking blocks cannot be modified")
# and prompt-cache prefix stability.
PATTERN_SERVER_TOOL_USE_BLOCK = re.compile(
    r'\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_use"[^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)
PATTERN_SERVER_TOOL_RESULT_BLOCK = re.compile(
    r'\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_result"[^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)
# Generic data-* attribute extractor for server-tool block attrs.
PATTERN_DATA_ATTR = re.compile(r'data-([\w-]+)="([^"]*)"')

# Invisible carrier for content blocks the user hid via HIDE_BLOCKS. A markdown
# link reference definition renders as nothing at all (the tokenizer folds it
# into the link table and emits no token), while still round-tripping the
# base64 API payload through OpenWebUI storage. Anchored to line starts because
# that is the only position where markdown treats it as a definition.
PATTERN_HIDDEN_BLOCK = re.compile(
    r"^[ ]{0,3}\[anthropic-hidden[^\]]*\]:[ ]*#([A-Za-z0-9+/=]+)[ ]*$\n?",
    flags=re.MULTILINE,
)

# Which block concepts the *current* request's user hid via UserValves.HIDE_BLOCKS.
# A ContextVar rather than an attribute on the Pipe instance: OpenWebUI keeps one
# Pipe object for all users, so an attribute would leak one user's preference into
# a concurrently streaming request. Formatters are reached through a long call
# chain that has no request context, and threading one through every block
# formatter for a display preference is not worth the churn.
HIDDEN_BLOCKS: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    "anthropic_pipe_hidden_blocks", default=frozenset()
)

# Tools that must never carry `defer_loading`, split by who owns them.
#
# Anthropic server tools are executed inside the API and are addressed by
# `type`, not by a schema we send; deferring them is meaningless. The two
# tool_search tools are worse than meaningless -- deferring the tool that
# resolves deferred tools is circular. OpenWebUI's own builtins are listed so a
# default install never pays a tool_search round trip for them.
#
# Kept as a module constant so the UserValves default and the multiselect
# options below cannot drift apart.
ANTHROPIC_SERVER_TOOL_NAMES = [
    "web_search",
    "web_fetch",
    "code_execution",
    "bash_code_execution",
    "text_editor_code_execution",
    "tool_search_tool_regex",
    "tool_search_tool_bm25",
    "advisor",
    "mcp_toolset",
    "memory",
    "bash",
    "str_replace_based_edit_tool",
    "computer",
]

# Seeds the TOOL_SEARCH_EXCLUDE_TOOLS default and its options. Builtins newer
# than this list are recognised at runtime by their tool_id (request/tools.py);
# `python helpers/owui_builtin_tool_names.py` prints the checkout's set, and
# test_builtin_tool_names fails when this list falls behind it.
OPENWEBUI_BUILTIN_TOOL_NAMES = [
    "add_memory", "ask_user", "calculate_timestamp", "create_automation",
    "create_calendar_event", "create_tasks", "create_tool", "delegate_task",
    "delete_automation", "delete_calendar_event", "delete_memory",
    "edit_image", "execute_code", "fetch_url", "generate_image",
    "generate_video", "get_current_timestamp", "grep_chat_files",
    "grep_knowledge_files", "grep_skill_files",
    "list_automations", "list_chat_files", "list_knowledge",
    "list_knowledge_bases", "list_memories", "list_memory_paths",
    "notify", "query_chat_files", "query_knowledge_bases",
    "query_knowledge_files", "read_memory_path", "render_visualization",
    "replace_memory_content", "replace_note_content", "search_calendar_events",
    "search_channel_messages", "search_channels", "search_chats",
    "search_knowledge_bases", "search_knowledge_files", "search_memories",
    "search_notes", "search_users", "search_web", "send_message", "timer",
    "toggle_automation",
    "update_automation", "update_calendar_event", "update_memory",
    "update_task", "view_channel_message", "view_channel_thread",
    "view_chat", "view_file", "view_knowledge_file", "view_note",
    "view_skill", "read_skill_file", "create_skill", "update_skill_files",
    "write_note",
    # OpenWebUI 0.14
    "list_calendars", "manage_artifact", "manage_automation",
    "manage_calendar_event", "manage_canvas", "manage_model", "manage_note",
    "manage_task", "manage_tool", "run_program", "search_artifacts",
    "search_canvases", "search_tasks", "write_todos",
    # Open Terminal / kb tools
    "kb_exec",
    "display_file", "get_process_status", "glob_search", "grep_search",
    "kill_process", "list_files", "list_processes", "read_file",
    "replace_file_content", "run_command", "send_process_input",
    "write_file", "match_files", "search_files", "read_user_terminal",
    "send_user_terminal_input",
]

# About 5,000 characters of definition each: tool search may defer them unless the user adds them here.
OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES = frozenset({"manage_artifact", "manage_canvas"})

DEFAULT_TOOL_SEARCH_EXCLUDE_TOOLS = ANTHROPIC_SERVER_TOOL_NAMES + [
    n for n in OPENWEBUI_BUILTIN_TOOL_NAMES if n not in OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES
]

# Listed since v0.11.4 or later. A TOOL_SEARCH_EXCLUDE_TOOLS value a user saved before
# cannot contain them, so they stay loaded whatever the stored list says.
# ponytail: removing one of these from the valve does not defer it; names added
# in later versions go here too, a version-stamped valve if opt-out is needed.
OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4 = frozenset({
    "create_tool", "generate_video", "grep_skill_files", "render_visualization",
    "search_users", "send_message", "match_files", "search_files",
    "read_user_terminal", "send_user_terminal_input",
    "list_calendars", "manage_automation", "manage_calendar_event",
    "manage_model", "manage_note", "manage_task", "manage_tool", "run_program",
    "search_artifacts", "search_canvases", "search_tasks", "write_todos",
})

# OpenWebUI >= 0.12 Tool Search (open_webui/utils/tool_search.py): its
# search tool, its `call_tool` dispatcher (0.12.3+) and the `<available_tools>`
# manifest it appends to the system prompt. Replaced by Claude's native tool
# search while ENABLE_TOOL_SEARCH is on, see request/tools.py.
OWUI_SEARCH_TOOL_NAME = "search_tools"
OWUI_CALL_TOOL_NAME = "call_tool"
OWUI_TOOL_MANIFEST_RE = re.compile(r"\n?<available_tools>\n.*?</available_tools>", re.DOTALL)

# OpenWebUI builtin tools and the Anthropic tool that replaces each one. When
# the replacement goes out, the OpenWebUI tool is dropped from the request and
# a call to it (e.g. copied from another model's turns in the same chat) gets
# a pointer to the replacement instead of a dead end.
OWUI_NATIVE_REPLACEMENTS = {
    "search_web": "web_search",
    "fetch_url": "web_fetch",
    "execute_code": "code_execution",
}


def owui_builtin_allowed(metadata: Optional[dict], category: str) -> bool:
    """False when the OpenWebUI model switches this builtin category off.

    Same two switches OpenWebUI checks in get_builtin_tools: Builtin Tools
    (meta.builtinTools) and Capabilities (meta.capabilities), both default on.
    """
    meta = (((metadata or {}).get("model") or {}).get("info") or {}).get("meta") or {}
    return (meta.get("builtinTools") or {}).get(category, True) is not False and (
        meta.get("capabilities") or {}
    ).get(category, True) is not False


def drop_replaced_owui_tools(tools: List[dict]) -> List[dict]:
    """Remove OpenWebUI tools whose Anthropic replacement is in the list.

    A tool search tool left with no deferred tool to search goes too.
    """
    names = {t.get("name") for t in tools}
    dropped = {o for o, n in OWUI_NATIVE_REPLACEMENTS.items() if o in names and n in names}
    if not dropped:
        return tools
    logging.getLogger(__name__).info(f"Dropped {sorted(dropped)}: replaced by Anthropic tools")
    kept = [t for t in tools if t.get("name") not in dropped]
    if not any(t.get("defer_loading") for t in kept):
        kept = [t for t in kept if not str(t.get("type", "")).startswith("tool_search_tool_")]
    return kept


def unavailable_tool_message(name: str, offered: set) -> str:
    """Error text for a call to a tool this request did not offer, naming what to use instead."""
    native = OWUI_NATIVE_REPLACEMENTS.get(name)
    if native and native in offered:
        return f"Tool '{name}' does not exist in this chat. Use the '{native}' tool instead."
    if name == OWUI_CALL_TOOL_NAME:
        return "Tool 'call_tool' does not exist in this chat. Call tools directly by their name."
    return f"Tool '{name}' is not available. It may require server context or is not configured."


def normalize_tool_name_list(value: Any) -> set[str]:
    """Flatten a tool-name valve into a set of bare names.

    Accepts what the valve actually contains rather than what its type says.
    OpenWebUI renders a `List[str]` without a multiselect hint as a single
    comma-joined text field, and versions of this pipe before 0.9.28 shipped the
    default as one multi-line blob string inside a one-element list -- so stored
    values in the wild are any of: a proper list, a comma-separated string, or a
    list holding one comma-separated string. Membership tests against the raw
    value silently fail on the last two, which is how every excluded tool ended
    up deferred anyway.
    """
    if value is None:
        return set()
    items = value if isinstance(value, (list, tuple, set)) else [value]
    return {
        name.strip()
        for item in items
        for name in str(item).split(",")
        if name.strip()
    }

# True while serving an OpenWebUI sub-agent run (request.state.internal). The
# response is then not read by a human but pasted verbatim into the PARENT
# agent's context, so every decoration is pure token cost there: collapsibles
# carry markup a human never sees, and the invisible base64 carriers exist only
# to rebuild API blocks on a later turn -- which cannot happen, because a
# sub-agent run is a single request (its iteration cap is the in-request tool
# loop, not a multi-turn conversation). Same ContextVar reasoning as
# HIDDEN_BLOCKS: one Pipe object serves concurrent requests.
SLIM_OUTPUT: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "anthropic_pipe_slim_output", default=False
)

# Human-in-the-loop tool approval (OpenWebUI 0.11.1+). OpenWebUI enforces its own
# approval gate inside `utils/middleware.py`, which only covers ITS tool loop --
# a manifold that runs its own loop bypasses the gate entirely. We re-implement
# it at the single point where a tool coroutine is actually awaited.
#
# Holds `(mode, event_call)` for the current request: `mode` is
# `__metadata__["params"]["tool_approval_mode"]` ("full" = run freely, "ask" =
# confirm each call), `event_call` is OpenWebUI's blocking `__event_call__`.
# Same ContextVar reasoning as HIDDEN_BLOCKS: one Pipe object serves concurrent
# requests, so this must not live on `self`.
TOOL_APPROVAL: contextvars.ContextVar[tuple] = contextvars.ContextVar(
    "anthropic_pipe_tool_approval", default=("full", None)
)
# Called with the tool_use id when a client tool starts running (after approval).
# Item mode stamps `started_at` on the call: OpenWebUI's Stop handler reads it to
# tell "outcome unknown" from "not executed", its analytics show the duration.
TOOL_STARTED: contextvars.ContextVar[Optional[Callable[[str], None]]] = contextvars.ContextVar(
    "anthropic_pipe_tool_started", default=None
)

# Pattern to strip OpenWebUI <details type="code_interpreter"> blocks from conversation history.
PATTERN_CODE_INTERPRETER_DETAILS = re.compile(
    r'\n?<details type="code_interpreter"[^>]*>.*?</details>\n?',
    flags=re.DOTALL,
)

# Pattern to strip debug-only cache trace blocks from assistant replay.
# These blocks are written to OpenWebUI message content for post-mortem analysis,
# but they were never part of Anthropic's assistant response and must not be sent
# back on the next turn (otherwise the trace feature breaks the very cache it
# diagnoses).
PATTERN_CACHE_TRACE_DETAILS = re.compile(
    r'\n*<details type="cache-trace"[^>]*>.*?</details>\n*',
    flags=re.DOTALL,
)

# Pattern to extract compaction blocks from assistant messages for API reconstruction.
PATTERN_COMPACTION_DETAILS = re.compile(
    r'<details type="compaction"[^>]*>\s*<summary>[^<]*</summary>\s*(.*?)\s*</details>',
    flags=re.DOTALL,
)

# Pattern to detect base64 image data URIs embedded in a client tool's raw
# result string (e.g. a file-reading tool returning a PNG/JPEG). Used to
# convert them into real Anthropic image blocks instead of raw base64 TEXT.
PATTERN_TOOL_RESULT_DATA_IMAGE = re.compile(
    r"data:image/(?P<mime>jpeg|png|gif|webp);base64,(?P<data>[A-Za-z0-9+/]+=*)"
)

# Patterns used to reduce a task request to plain prose. Task requests
# (title/tag/follow-up generation, and OpenWebUI's memory background review)
# are one-shot: nothing is replayed, so every collapsible, carrier and inline
# marker in the transcript is pure noise that the task model has to pay for and
# reason around. The memory reviewer is the worst case — it truncates each
# message to 1600 characters, so a cache-diagnostics dump can crowd out the
# actual conversation it is supposed to review.
# The cache-diagnostics block (ENABLE_CACHE_DIAGNOSTICS) the pipe appends to a
# turn's text; never part of what the model said.
PATTERN_CACHE_DIAGNOSTICS_BLOCK = re.compile(
    r'\n?<details type="cache-diagnostics">.*?</details>\n?', flags=re.DOTALL
)
PATTERN_ANY_DETAILS = re.compile(r"\n?<details[^>]*>.*?</details>\n?", flags=re.DOTALL)
PATTERN_INLINE_METADATA_MARKER = re.compile(r"[ ]?\[\]\(anthropic:[^)]*\)[ ]?")
# Removing a marker or carrier leaves the line it sat on whitespace-only, which
# the blank-line collapse below would otherwise treat as content.
PATTERN_TRAILING_SPACES = re.compile(r"[ \t]+$", flags=re.MULTILINE)
PATTERN_EXCESS_BLANK_LINES = re.compile(r"\n{3,}")

# Note: Some patterns are compiled dynamically at runtime because they depend
# on user-provided data (filenames). See:
#   - _remove_specific_sources_from_rag_message() - dynamic filename pattern

# =============================================================================
# IMPORTS
# =============================================================================

# =============================================================================
# SECRET VALVE ENCRYPTION
# =============================================================================
# OpenWebUI can encrypt valves at rest itself since 0.10.0, but only when
# ENABLE_VALVE_ENCRYPTION is set -- it defaults to False (see
# open_webui/env.py and open_webui/utils/valves.py). On a default install of any
# version the API key therefore sits in the functions table in plaintext, which
# is what this covers.
#
# The key derivation below matches OpenWebUI's own (_fernet in utils/valves.py)
# on purpose, so both layers behave identically where they overlap. With their
# flag on, the value ends up encrypted twice, which is harmless. Every step here
# is a no-op for values that are not encrypted, so existing plaintext valves
# keep working and nothing has to be migrated.
try:
    from cryptography.fernet import Fernet, InvalidToken

    VALVE_ENCRYPTION_AVAILABLE = True
except ImportError:
    Fernet = None
    InvalidToken = Exception
    VALVE_ENCRYPTION_AVAILABLE = False

from pydantic_core import core_schema

ENCRYPTED_VALVE_PREFIX = "encrypted:"

try:
    from open_webui.env import VERSION as OPENWEBUI_VERSION
except Exception:
    OPENWEBUI_VERSION = "unknown"


def _owui_version_below(target: tuple) -> bool:
    """True when the running OpenWebUI is older than `target`; False if unknown."""
    try:
        parts = tuple(int(p) for p in str(OPENWEBUI_VERSION).split("-")[0].split(".")[:3])
    except ValueError:
        return False
    return parts < target


# OpenWebUI < 0.10 defaults function_calling to the prompt-based mode, which
# bypasses the pipe's own tool loop. Since 0.10 an unset value means native.
try:
    from open_webui.models.models import Models, ModelForm

    MODELS_AVAILABLE = True
except ImportError:
    Models = None
    ModelForm = None
    MODELS_AVAILABLE = False

# Whether OpenWebUI encrypts valves at rest itself. Checked instead of comparing
# version numbers: the constant only exists from 0.10.0, and it reflects the
# actual ENABLE_VALVE_ENCRYPTION setting rather than what the release could do.
# Missing (older releases) or False means the key would land in the DB in
# plaintext, so the pipe encrypts it itself.
try:
    from open_webui.env import ENABLE_VALVE_ENCRYPTION as OPENWEBUI_ENCRYPTS_VALVES
except Exception:
    OPENWEBUI_ENCRYPTS_VALVES = False


def _valve_encryption_key() -> Optional[bytes]:
    """Fernet key from WEBUI_SECRET_KEY, derived the same way OpenWebUI does it.

    Returns None when encryption is unavailable or no secret is configured; the
    callers then pass values through unchanged rather than failing.
    """
    if not VALVE_ENCRYPTION_AVAILABLE:
        return None
    secret = os.environ.get("WEBUI_SECRET_KEY", "").strip()
    if not secret:
        return None
    # A 44-char secret may already be a valid Fernet key; use it directly.
    if len(secret) == 44:
        try:
            Fernet(secret.encode())
            return secret.encode()
        except Exception:
            pass
    return base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())


def encrypt_valve_secret(value: str) -> str:
    """Encrypt a valve value. Idempotent, and a no-op without a secret key.

    Skipped when OpenWebUI encrypts valves itself -- doing it twice with the
    same cipher and the same key buys nothing and only adds a way to fail.

    Idempotency is load-bearing: OpenWebUI re-validates the whole Valves model
    every time an admin saves the valve page, so an already-encrypted value is
    handed back in. Encrypting it again each save would nest the ciphertext.
    """
    if not value or value.startswith(ENCRYPTED_VALVE_PREFIX):
        return value
    if OPENWEBUI_ENCRYPTS_VALVES:
        return value
    key = _valve_encryption_key()
    if not key:
        return value
    try:
        return ENCRYPTED_VALVE_PREFIX + Fernet(key).encrypt(value.encode()).decode()
    except Exception as e:
        logger.warning(f"Could not encrypt valve value, storing as-is: {e}")
        return value


def decrypt_valve_secret(value: Any) -> str:
    """Return the plaintext behind a valve value.

    Values without the marker prefix are returned unchanged, which covers
    plaintext valves from installs that predate this, defaults, and setups
    without WEBUI_SECRET_KEY.

    Deliberately not gated on OPENWEBUI_ENCRYPTS_VALVES: a key encrypted while
    that flag was off must stay readable after an admin turns it on.
    """
    text = str(value or "")
    if not text.startswith(ENCRYPTED_VALVE_PREFIX):
        return text
    token = text[len(ENCRYPTED_VALVE_PREFIX) :]
    key = _valve_encryption_key()
    if not key:
        raise ValueError(
            "Stored API key is encrypted but WEBUI_SECRET_KEY is not available. "
            "Restore the original secret key, or re-enter the API key in the valves."
        )
    try:
        return Fernet(key).decrypt(token.encode()).decode()
    except InvalidToken as e:
        raise ValueError(
            "Stored API key could not be decrypted -- WEBUI_SECRET_KEY appears to "
            "have changed. Re-enter the API key in the valves."
        ) from e


class EncryptedStr(str):
    """Valve field type that keeps its value encrypted at rest.

    OpenWebUI persists `Valves(**form_data).model_dump()`, so the value the
    validator returns is what reaches the database.
    """

    @classmethod
    def _validate(cls, value: Any) -> "EncryptedStr":
        return cls(encrypt_valve_secret(str(value or "")))

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        return core_schema.no_info_after_validator_function(
            cls._validate, core_schema.str_schema()
        )


# Appended to the system prompt by OpenWebUI when the Code Interpreter button is
# on (pyodide engine); removed again when Anthropic code execution replaces it.
try:
    from open_webui.config import CODE_INTERPRETER_PYODIDE_PROMPT
except ImportError:
    CODE_INTERPRETER_PYODIDE_PROMPT = ""

# Import process_tool_result for Rich UI (HTMLResponse, embeds, files)
try:
    from open_webui.utils.middleware import process_tool_result

    PROCESS_TOOL_RESULT_AVAILABLE = True
except ImportError:
    process_tool_result = None
    PROCESS_TOOL_RESULT_AVAILABLE = False

# Import OpenWebUI Files and Storage for PDF native upload
try:
    from open_webui.models.files import Files
    from open_webui.storage.provider import Storage
    from pathlib import Path

    FILES_AVAILABLE = True
except ImportError:
    Files = None
    Storage = None
    Path = None
    FILES_AVAILABLE = False

# Import OpenWebUI Chats for persisting usage to chat_message table (0.9.0+ analytics)
try:
    from open_webui.models.chats import Chats

    CHATS_AVAILABLE = True
except ImportError:
    Chats = None
    CHATS_AVAILABLE = False

# Import Pillow for downscaling images embedded in client tool results.
# Optional: degrade gracefully (send original image / skip resize) if absent.
try:
    from PIL import Image as PILImage

    PIL_AVAILABLE = True
except Exception:
    PILImage = None
    PIL_AVAILABLE = False

@dataclass
class PipeRenderStrategy:
    """Per-request rendering strategy toggles (no shared state across users)."""

    stream_reasoning_live: bool = True
    stream_code_execution_live: bool = False
    stream_tool_results_live: bool = False


# BEGIN GENERATED SECTION: anthropic_pipe.response.state
from dataclasses import dataclass, field


@dataclass
class TextState:
    chunk: str = ""
    chunk_count: int = 0
    current_search_query: str = ""
    citation_counter: int = 0
    pending_citation_markers: list[int] = field(default_factory=list)

    def reset_for_iteration(self) -> None:
        self.chunk = ""
        self.chunk_count = 0
        self.current_search_query = ""
        self.citation_counter = 0
        self.pending_citation_markers = []

    def reset_for_retry(self) -> None:
        self.reset_for_iteration()


@dataclass
class ThinkingState:
    is_active: bool = False
    message: str = ""
    signature: str = ""
    start_time: Optional[float] = None
    stream_start_idx: int = -1
    last_block: str = ""

    def reset_for_retry(self) -> None:
        self.is_active = False
        self.message = ""
        self.signature = ""
        self.start_time = None
        self.stream_start_idx = -1
        self.last_block = ""


@dataclass
class CompactionState:
    content: str = ""
    last_block: str = ""


@dataclass
class ToolUseState:
    current_block_type: Optional[str] = None
    tools_buffer: str = ""
    input_buffer: str = ""
    tool_id_at_start: str = ""
    tool_name_at_start: str = ""
    running_tasks: list[Any] = field(default_factory=list)
    progress_blocks: dict[str, str] = field(default_factory=dict)
    api_passthrough: bool = False
    # tool_use ids called from code execution (programmatic tool calling):
    # their tool_result may carry text only.
    programmatic_ids: set[str] = field(default_factory=set)
    # Tool calls the caller has to execute itself: tools that arrived in
    # body.tools with no callable attached. Kept in OpenAI shape so a
    # non-streaming response can hand them back as `tool_calls` instead of
    # dumping the arguments into the message text.
    passthrough_calls: list[dict[str, Any]] = field(default_factory=list)
    # Text as it stood before the first passthrough call appended its arguments.
    # None means no passthrough call happened in this turn.
    text_before_passthrough: Optional[str] = None

    def reset_for_iteration(self) -> None:
        self.running_tasks = []
        self.progress_blocks = {}
        self.api_passthrough = False
        self.programmatic_ids = set()
        # `passthrough_calls` deliberately survives: it is the turn's result,
        # not per-iteration bookkeeping, and is read after the loop ends.

    def cancel_running(self) -> None:
        for task in self.running_tasks:
            if not task.done():
                task.cancel()

    def reset_for_retry(self, passthrough_mark: int = 0) -> None:
        self.cancel_running()
        self.reset_for_iteration()
        self.tools_buffer = ""
        self.input_buffer = ""
        del self.passthrough_calls[passthrough_mark:]
        if not self.passthrough_calls:
            self.text_before_passthrough = None


@dataclass
class ServerToolState:
    active_name: Optional[str] = None
    active_id: Optional[str] = None
    input_buffer: str = ""
    use_carriers: dict[str, dict[str, Any]] = field(default_factory=dict)

    text_editor_file_content: str = ""
    text_editor_file_path: str = ""
    text_editor_command: str = ""
    bash_command: str = ""
    code_execution_code: str = ""

    in_code_execution: bool = False
    is_web_filtering: bool = False
    has_user_tools: bool = False
    had_web_tools: bool = False
    tool_calls_info: list[dict[str, Any]] = field(default_factory=list)
    stream_start_idx: int = -1
    last_block: str = ""
    current_code: str = ""
    current_lang: str = "python"
    start_time: float = 0.0
    last_code_language: str = "bash"
    last_code_content: str = ""
    has_explicit_code_execution: bool = False

    def end_code_execution(self) -> None:
        self.in_code_execution = False
        self.is_web_filtering = False
        self.has_user_tools = False
        self.had_web_tools = False
        self.tool_calls_info = []
        self.stream_start_idx = -1

    def reset_for_retry(self) -> None:
        self.active_name = None
        self.active_id = None
        self.input_buffer = ""
        self.text_editor_file_content = ""
        self.text_editor_file_path = ""
        self.text_editor_command = ""
        self.bash_command = ""
        self.code_execution_code = ""
        self.current_code = ""
        self.last_block = ""
        self.last_code_content = ""
        self.end_code_execution()


@dataclass
class StreamState:

    text: TextState = field(default_factory=TextState)
    thinking: ThinkingState = field(default_factory=ThinkingState)
    compaction: CompactionState = field(default_factory=CompactionState)
    tool_use: ToolUseState = field(default_factory=ToolUseState)
    server_tool: ServerToolState = field(default_factory=ServerToolState)

    def reset_current_block(self) -> None:
        self.tool_use.current_block_type = None
# END GENERATED SECTION: anthropic_pipe.response.state

# OpenWebUI writes every `replace` and `message` event into the database, and
# each write rewrites the whole chat row (full history JSON). Re-rendering a
# block on every thinking / tool-input / compaction delta therefore wrote a long
# chat hundreds of times per turn (#59). Progress re-renders go out as
# `chat:message` and text deltas as `chat:message:delta` instead -- same UI
# effect, never persisted -- and the persisted `replace` follows at most once
# per interval and at every block end.
REPLACE_PERSIST_INTERVAL = 5.0
# Events that write the message content or end it. With output items OpenWebUI
# builds the content and signals completion itself; these would overwrite it.
CONTENT_EVENT_TYPES = ("message", "replace", "chat:message", "chat:message:delta", "chat:completion")
# OpenWebUI's frontend only appends deltas: a page reloaded mid-stream starts
# from the stored copy, a reconnected socket keeps its local copy, and both miss
# the deltas in between. Every UI_RESYNC_INTERVAL a delta goes out as the full
# content (`chat:message`) instead, so such a client is whole again within it.
UI_RESYNC_INTERVAL = 2.0


@dataclass
class PipeRequestContext:
    """Request-scoped helpers and stream state — the single object handlers receive.

    Handlers take ``(event, ctx)`` and reach everything through here instead of
    accepting a pile of keyword arguments and returning dicts the caller has to
    unpack back into locals. Mutable per-block state lives on ``state``; the
    request-scoped dependencies below are populated by ``pipe()`` once auth and
    tool resolution are done.
    """

    pipe: Any
    event_emitter: Callable[[Dict[str, Any]], Awaitable[None]]
    render_strategy: PipeRenderStrategy = field(default_factory=PipeRenderStrategy)
    final_message: list[str] = field(default_factory=list)
    state: StreamState = field(default_factory=StreamState)
    # Correlation id for one `pipe()` invocation. Logged on every lifecycle line
    # so interleaved runs — retries, concurrent turns, two runs writing into the
    # same OpenWebUI message — can be told apart in the container log.
    run_id: str = field(default_factory=lambda: os.urandom(4).hex())

    # Populated by pipe() after auth/tool setup; handlers read them via ctx.
    # `status` is a StatusEmitter, typed loosely because its class is compiled
    # into a generated section further down this file.
    status: Any = None
    user: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tools: Optional[Dict[str, Any]] = None
    builtin_tools: Dict[str, Any] = field(default_factory=dict)
    api_tool_names: List[str] = field(default_factory=list)
    offered_tool_names: set = field(default_factory=set)
    # tool_id -> message of computers that turned out to be offline in this run.
    offline_machines: Dict[str, str] = field(default_factory=dict)
    api_key: str = ""

    # Persistence throttle for progress re-renders (see REPLACE_PERSIST_INTERVAL)
    # and the last full-content UI event (see UI_RESYNC_INTERVAL).
    persisted_at: float = 0.0
    persist_pending: bool = False
    shown_at: float = 0.0

    # Output items of this call (ItemStream) when the pipe streams them to
    # OpenWebUI >= 0.12.2. Then content no longer goes out as text events: the
    # accumulated text is only kept for the non-UI consumers of text().
    items: Any = None

    async def emit_event(self, event: dict) -> None:
        """Forward an event to the pipe's event emitter."""
        if self.items is not None and event.get("type") in CONTENT_EVENT_TYPES:
            return
        await self.pipe.emit_event(event, self.event_emitter)

    async def note(self, text: str) -> None:
        """Pipe-authored text that belongs to the answer (limits, errors, the metadata marker)."""
        if self.items is not None:
            self.items.note(text)
            self.final_message.append(text)
            return
        await self.emit_delta(text)

    async def emit_delta(self, content: str) -> None:
        """Emit a streaming content delta and append it to the accumulated message.

        Shown as an unpersisted ``chat:message:delta``, or as the full content
        once UI_RESYNC_INTERVAL has passed; the stored copy catches up through a
        ``replace`` once REPLACE_PERSIST_INTERVAL has passed and at every block end.
        """
        self.final_message.append(content)
        if self.items is not None:
            return
        now = time.monotonic()
        if now - self.persisted_at >= REPLACE_PERSIST_INTERVAL:
            await self.emit_replace(self.text())
            return
        if now - self.shown_at >= UI_RESYNC_INTERVAL:
            await self.emit_event({"type": "chat:message", "data": {"content": self.text()}})
            self.shown_at = now
        else:
            await self.emit_event({"type": "chat:message:delta", "data": {"content": content}})
        self.persist_pending = True

    async def emit_block(self, block: str) -> None:
        """Emit a rendered block, guaranteeing it starts on its own line.

        Separating a block from preceding prose is the block's job, not the text
        handler's. Text content_blocks are arbitrary fragments — Anthropic splits
        them mid-table, mid-list and mid-bold around citations — so a newline added
        when a text block *ends* lands inside markdown constructs and breaks them.
        Same rule as `_append_block_to_text`, applied on the streaming delta path.
        """
        if (
            block
            and self.final_message
            and not self.text().endswith(("\n", "\r"))
            and not block.startswith(("\n", "\r"))
        ):
            block = "\n" + block
        await self.emit_delta(block)

    async def emit_replace(self, content: str, *, progress: bool = False) -> None:
        """Emit a full-content replace event and reset the accumulated message to it.

        ``progress=True`` marks an intermediate re-render (one per stream delta):
        it reaches the UI as an unpersisted ``chat:message`` unless the last
        stored ``replace`` is older than REPLACE_PERSIST_INTERVAL.
        """
        if self.items is not None:
            self.final_message[:] = [content]
            return
        now = time.monotonic()
        if progress and now - self.persisted_at < REPLACE_PERSIST_INTERVAL:
            await self.emit_event({"type": "chat:message", "data": {"content": content}})
            self.persist_pending = True
        else:
            await self.emit_event({"type": "replace", "data": {"content": content}})
            self.persisted_at = now
            self.persist_pending = False
        self.shown_at = now
        self.final_message.clear()
        self.final_message.append(content)

    async def flush_replace(self) -> None:
        """Store the current content if a progress re-render was only shown, not stored."""
        if self.persist_pending and self.items is None:
            await self.emit_replace(self.text())

    async def update_content_block(
        self, old_block: str, new_block: str, *, progress: bool = False
    ) -> None:
        """Replace old_block in accumulated content with new_block, preserving surrounding text."""
        if not old_block and not new_block:
            # Slim (sub-agent) output formats every collapsible to "". Without
            # this the fall-through below would append nothing and still emit a
            # full replace per block lifecycle event.
            return
        if old_block:
            text = self.text()
            idx = text.find(old_block)
            if idx != -1:
                text = text[:idx] + new_block + text[idx + len(old_block):]
                await self.emit_replace(text, progress=progress)
                return
        # First emit or old block not found — append and replace with full text
        text = self.pipe._append_block_to_text(self.text(), new_block)
        await self.emit_replace(text, progress=progress)

    def text(self) -> str:
        """Return the accumulated message content as a single string."""
        return "".join(self.final_message)


# Generated sections are filled in place by helpers/build_anthropic_pipe.py.
# Their ORDER here is the order in the compiled artifact, and it is load-bearing:
# the build strips `from __future__ import annotations`, so a name must already
# exist when a later section annotates against it. Handlers and registry sit
# below PipeRequestContext because they annotate `ctx: PipeRequestContext`.

# BEGIN GENERATED SECTION: anthropic_pipe.request_payload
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
# END GENERATED SECTION: anthropic_pipe.request_payload

# BEGIN GENERATED SECTION: anthropic_pipe.response.handlers
class BaseHandler:

    block_types: tuple[str, ...] = ()

    async def on_start(self, event: Any, ctx: Any) -> bool:
        return False

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        return False

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        return False


class TextBlockHandler(BaseHandler):

    block_types = ("text",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_text_block_start(getattr(event, "content_block", None), ctx)
        return True

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        delta = getattr(event, "delta", None)
        delta_type = getattr(delta, "type", None)
        if delta_type == "text_delta":
            await handle_text_delta(delta, ctx)
            return True
        if delta_type == "citations_delta":
            await handle_citations_delta(event, ctx)
            return True
        return False

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        await handle_text_block_stop(ctx)
        return True


class ThinkingBlockHandler(BaseHandler):

    block_types = ("thinking", "redacted_thinking")

    async def on_start(self, event: Any, ctx: Any) -> bool:
        block_type = getattr(getattr(event, "content_block", None), "type", None)
        if block_type == "redacted_thinking":
            await handle_redacted_thinking_block_start(ctx)
        else:
            await handle_thinking_block_start(ctx)
        return True

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        delta = getattr(event, "delta", None)
        delta_type = getattr(delta, "type", None)
        if delta_type == "thinking_delta":
            await handle_thinking_delta(delta, ctx)
            return True
        if delta_type == "signature_delta":
            handle_signature_delta(delta, ctx)
            return True
        return False

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        block_type = getattr(block, "type", None) or ctx.state.tool_use.current_block_type
        await handle_thinking_block_stop(block_type, ctx)
        return True


class CompactionBlockHandler(BaseHandler):

    block_types = ("compaction",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_compaction_block_start(ctx)
        return True

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        delta = getattr(event, "delta", None)
        if getattr(delta, "type", None) != "compaction_delta":
            return False
        await handle_compaction_delta(delta, ctx)
        return True

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        await handle_compaction_block_stop(ctx)
        return True


class ClientToolUseBlockHandler(BaseHandler):

    block_types = ("tool_use",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_tool_use_block_start(getattr(event, "content_block", None), ctx)
        return True

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        delta = getattr(event, "delta", None)
        if getattr(delta, "type", None) != "input_json_delta":
            return False
        await handle_client_tool_input_delta(getattr(delta, "partial_json", ""), ctx)
        return True

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        await handle_tool_use_block_stop(ctx)
        return True


class ServerToolUseBlockHandler(BaseHandler):

    block_types = ("server_tool_use",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_server_tool_use_block_start(getattr(event, "content_block", None), ctx)
        return True

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        delta = getattr(event, "delta", None)
        if getattr(delta, "type", None) != "input_json_delta":
            return False
        await handle_server_tool_input_delta(getattr(delta, "partial_json", ""), ctx)
        return True

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        await handle_server_tool_use_block_stop(ctx)
        return True


class WebSearchResultBlockHandler(BaseHandler):

    block_types = ("web_search_tool_result",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        await handle_web_tool_result_block_start("web_search_tool_result", block, ctx)
        return True


class WebFetchResultBlockHandler(BaseHandler):

    block_types = ("web_fetch_tool_result",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        await handle_web_tool_result_block_start("web_fetch_tool_result", block, ctx)
        return True


class CodeExecutionResultBlockHandler(BaseHandler):

    block_types = (
        "code_execution_tool_result",
        "bash_code_execution_tool_result",
        "text_editor_code_execution_tool_result",
    )

    async def on_start(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        await handle_code_execution_result_block_start(
            getattr(block, "type", ""), block, ctx
        )
        return True


class ToolSearchResultBlockHandler(BaseHandler):

    block_types = ("tool_search_tool_result",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_tool_search_result_block_start(getattr(event, "content_block", None), ctx)
        return True


class AdvisorResultBlockHandler(BaseHandler):

    block_types = ("advisor_tool_result",)

    async def on_start(self, event: Any, ctx: Any) -> bool:
        await handle_advisor_result_block_start(getattr(event, "content_block", None), ctx)
        return True


def default_handlers() -> list[Any]:
    return [
        TextBlockHandler(),
        ThinkingBlockHandler(),
        CompactionBlockHandler(),
        ClientToolUseBlockHandler(),
        ServerToolUseBlockHandler(),
        WebSearchResultBlockHandler(),
        WebFetchResultBlockHandler(),
        CodeExecutionResultBlockHandler(),
        ToolSearchResultBlockHandler(),
        AdvisorResultBlockHandler(),
    ]
# END GENERATED SECTION: anthropic_pipe.response.handlers

# BEGIN GENERATED SECTION: anthropic_pipe.response.registry
class NoopHandler:

    block_types: tuple[str, ...] = ()

    async def on_start(self, event: Any, ctx: Any) -> bool:
        return False

    async def on_delta(self, event: Any, ctx: Any) -> bool:
        return False

    async def on_stop(self, event: Any, ctx: Any) -> bool:
        return False


class HandlerRegistry:

    def __init__(self, handlers: list[Any] | None = None) -> None:
        self._handlers: dict[str, Any] = {}
        self._noop = NoopHandler()
        for handler in handlers or []:
            self.register(handler)

    def register(self, handler: Any) -> None:
        for block_type in handler.block_types:
            if block_type in self._handlers:
                raise ValueError(f"Duplicate content block handler for {block_type!r}")
            self._handlers[block_type] = handler

    def for_block_type(self, block_type: str | None) -> Any:
        if not block_type:
            return self._noop
        return self._handlers.get(block_type, self._noop)

    async def handle_start(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        block_type = getattr(block, "type", None)
        ctx.state.tool_use.current_block_type = block_type
        if ctx.items is not None:
            ctx.items.on_start(event)
        return await self.for_block_type(block_type).on_start(event, ctx)

    async def handle_delta(self, event: Any, ctx: Any) -> bool:
        if ctx.items is not None:
            ctx.items.on_delta(event)
        return await self.for_block_type(ctx.state.tool_use.current_block_type).on_delta(event, ctx)

    async def handle_stop(self, event: Any, ctx: Any) -> bool:
        block = getattr(event, "content_block", None)
        block_type = getattr(block, "type", None) or ctx.state.tool_use.current_block_type
        handled = await self.for_block_type(block_type).on_stop(event, ctx)
        if ctx.items is not None:
            ctx.items.on_stop(event, ctx.pipe._api_block(block) if block is not None else None)
        # A block's last progress re-render may only have been shown; store it.
        await ctx.flush_replace()
        ctx.state.reset_current_block()
        return handled
# END GENERATED SECTION: anthropic_pipe.response.registry

# BEGIN GENERATED SECTION: anthropic_pipe.response.status_events
class StatusEmitter:
    def __init__(self, emit_event: Callable[[dict[str, Any]], Awaitable[None]]):
        self._emit_event = emit_event
        self._last_payload: dict[str, Any] | None = None
        self._sources: dict[str, Any] | None = None

    async def emit(
        self,
        description: str,
        *,
        done: bool = False,
        hidden: bool | None = None,
        force: bool = False,
        **fields: Any,
    ) -> None:
        data: dict[str, Any] = {"description": description, "done": done}
        if hidden is not None:
            data["hidden"] = hidden
        data.update(fields)

        if not force and data == self._last_payload:
            return

        await self._emit_event({"type": "status", "data": data})
        self._last_payload = data

    # -- phases ------------------------------------------------------------
    # One method per thing that can actually be happening, so call sites read as
    # intent and the wording stays consistent across handlers.

    async def waiting(self) -> None:
        await self.emit("Waiting for response...", hidden=False, force=True)

    async def thinking(self, title: str = "") -> None:
        await self.emit(f"💭 {title}" if title else "💭 Thinking...")

    async def responding(self) -> None:
        await self.emit("Responding...")

    async def searching_web(self, query: str = "") -> None:
        await self.emit(f"🔍 Searching: {query}" if query else "🔍 Searching the web...")

    async def web_search_done(self, urls: list[str], query: str = "") -> None:
        if not urls:
            return
        self._sources = {"action": "web_search", "urls": urls, "query": query, "count": len(urls)}
        await self.emit("Searched {{count}} sites", **self._sources)

    async def fetching_url(self, url: str = "") -> None:
        await self.emit(f"🌐 Fetching {url}" if url else "🌐 Fetching URL...")

    async def running_code(self) -> None:
        await self.emit("🐍 Running code...")

    async def running_command(self) -> None:
        await self.emit("💻 Running bash command...")

    async def editing_file(self) -> None:
        await self.emit("📝 Editing file...")

    async def consulting_advisor(self) -> None:
        await self.emit("🧑‍⚖️ Consulting advisor...")

    async def searching_tools(self, query: str = "") -> None:
        await self.emit(f"🔍 Searching tools: {query}" if query else "🔍 Searching tools...")

    async def running_tool(self, tool_name: str) -> None:
        await self.emit(f"🔧 Running {tool_name}..." if tool_name else "🔧 Running tool...")

    async def compacting(self) -> None:
        await self.emit("📦 Compacting conversation context...")

    async def activity(self, description: str) -> None:
        await self.emit(description, done=False)

    async def complete(self, description: str) -> None:
        await self.emit(description, done=True, force=True)

    async def complete_quietly(self, history: list | None = None) -> None:
        lasting = [e for e in history or [] if isinstance(e, dict) and not e.get("hidden")
                   and (e.get("done") or e.get("action") == "web_search")]
        last = lasting[-1] if lasting else (
            {"description": "Searched {{count}} sites", **self._sources} if self._sources else None)
        if last:
            fields = {k: v for k, v in last.items() if k not in ("description", "done", "hidden")}
            await self.emit(last.get("description", ""), done=True, force=True, **fields)
        else:
            await self.emit("", done=True, hidden=True, force=True)

    async def notification(self, content: str, *, type: str = "warning") -> None:
        await self._emit_event(
            {"type": "notification", "data": {"type": type, "content": content}}
        )
# END GENERATED SECTION: anthropic_pipe.response.status_events

# BEGIN GENERATED SECTION: anthropic_pipe.response.text_block
async def handle_text_block_start(content_block: Any, ctx: Any) -> None:
    await ctx.status.responding()
    ctx.state.text.chunk += getattr(content_block, "text", "") or ""


async def handle_text_delta(delta: Any, ctx: Any) -> None:
    text = ctx.state.text
    text.chunk += getattr(delta, "text", "")
    text.chunk_count += 1


async def handle_citations_delta(event: Any, ctx: Any) -> None:
    text = ctx.state.text
    if text.pending_citation_markers:
        text.chunk += "".join(f"[{n}]" for n in text.pending_citation_markers)
        text.pending_citation_markers = []
    text.citation_counter += 1
    text.pending_citation_markers.append(text.citation_counter)
    await ctx.pipe.handle_citation(event, ctx.event_emitter, text.citation_counter)


async def handle_text_block_stop(ctx: Any) -> None:
    text = ctx.state.text
    if text.pending_citation_markers:
        text.chunk += "".join(f"[{n}]" for n in text.pending_citation_markers)
        text.pending_citation_markers = []
    if text.chunk:
        # Flushed verbatim. A text content_block is NOT a paragraph boundary: on a
        # cited answer Anthropic splits the prose around every citation, and those
        # splits land mid-table-row ("| "), mid-bullet ("- ") and mid-bold ("**").
        # Appending a separator newline here therefore breaks the markdown it was
        # meant to protect. Blocks that need their own line prepend it themselves
        # (ctx.emit_block / _append_block_to_text).
        await ctx.emit_delta(text.chunk)
        text.chunk = ""
        text.chunk_count = 0
# END GENERATED SECTION: anthropic_pipe.response.text_block

# BEGIN GENERATED SECTION: anthropic_pipe.response.thinking_block
async def handle_thinking_block_start(ctx: Any) -> None:
    await ctx.status.thinking()
    thinking = ctx.state.thinking
    thinking.is_active = True
    thinking.start_time = time.time()
    thinking.message = ""
    thinking.signature = ""
    thinking.stream_start_idx = len(ctx.final_message)


async def handle_redacted_thinking_block_start(ctx: Any) -> None:
    await ctx.status.thinking()
    ctx.state.thinking.is_active = True


async def handle_thinking_delta(delta: Any, ctx: Any) -> None:
    thinking = ctx.state.thinking
    thinking_text = getattr(delta, "thinking", "")
    thinking.message += thinking_text
    if thinking_text:
        formatted = ctx.pipe._format_thinking_block(thinking.message, duration=None)
        await ctx.update_content_block(thinking.last_block, formatted, progress=True)
        thinking.last_block = formatted
        # THINKING_DISPLAY "titles": each non-empty delta is one finished title.
        title = thinking_text.strip()
        if title and getattr((ctx.user or {}).get("valves"), "THINKING_DISPLAY", None) == "titles":
            await ctx.status.thinking(title)


def handle_signature_delta(delta: Any, ctx: Any) -> None:
    ctx.state.thinking.signature += getattr(delta, "signature", "") or ""


async def handle_thinking_block_stop(content_type: str, ctx: Any) -> None:
    thinking = ctx.state.thinking
    if not thinking.is_active or content_type not in ("thinking", "redacted_thinking"):
        return

    if content_type == "thinking" and (thinking.message or thinking.signature):
        duration = time.time() - (thinking.start_time or time.time())
        formatted = ctx.pipe._format_thinking_block(
            thinking.message, duration, signature=thinking.signature
        )
        await ctx.update_content_block(thinking.last_block, formatted)
        thinking.last_block = ""
        logger.debug(
            "Finalized thinking block (%d chars, %.1fs, sig=%dc)",
            len(thinking.message),
            duration,
            len(thinking.signature),
        )
    elif content_type == "redacted_thinking":
        logger.debug("Redacted thinking block completed (preserved by SDK)")

    thinking.is_active = False
    thinking.message = ""
    thinking.signature = ""
    thinking.stream_start_idx = -1
# END GENERATED SECTION: anthropic_pipe.response.thinking_block

# BEGIN GENERATED SECTION: anthropic_pipe.response.compaction_block
async def handle_compaction_block_start(ctx: Any) -> None:
    ctx.state.compaction.content = ""
    ctx.state.compaction.last_block = ""
    await ctx.status.compacting()
    logger.info("Compaction block started")


async def handle_compaction_delta(delta: Any, ctx: Any) -> None:
    compaction = ctx.state.compaction
    compaction.content += getattr(delta, "content", "")
    formatted = ctx.pipe._format_compaction_block(compaction.content)
    await ctx.update_content_block(compaction.last_block, formatted, progress=True)
    compaction.last_block = formatted


async def handle_compaction_block_stop(ctx: Any) -> None:
    content = ctx.state.compaction.content
    logger.info("Compaction summary complete: %d chars", len(content))
    await ctx.status.activity(f"📦 Context compacted ({len(content)} chars summary)")
# END GENERATED SECTION: anthropic_pipe.response.compaction_block

# BEGIN GENERATED SECTION: anthropic_pipe.response.client_tool
# These wait for the user, a sub-agent or other tools and end by themselves, so
# TOOL_CALL_TIMEOUT does not apply to them.
OWUI_WAITING_TOOL_IDS = frozenset({"builtin:ask_user", "builtin:delegate_task", "builtin:run_program"})
UPLOADED_FILE_PATH_RE = re.compile(r"/api/v1/files/.*|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", re.DOTALL)


def _machine_wait_limit(name: str, args: Any, tool: Any) -> float:
    tool_id = str((tool or {}).get("tool_id") or "")
    if name not in ("run_command", "get_process_status") or not tool_id.startswith(("machine:", "terminal:")):
        return 0
    try:
        wait = float(args["wait"])
    except (KeyError, TypeError, ValueError):
        wait = 300
    return min(max(wait, 0), 300) + 15


class MachineOffline(Exception):

    pass  # the build strips docstrings


async def _run_tool(tool: dict, args: dict, offline: dict) -> Any:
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
    return {
        name: {**tool, "callable": lambda _tool=tool, **args: _run_tool(_tool, args, offline)}
        for name, tool in tools.items()
        if isinstance(tool, dict) and tool.get("callable")
    }


def _prepare_tool_call(name: str, tool: dict, args: Any) -> tuple[dict, dict, str | None]:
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
    if offered and OWUI_CALL_TOOL_NAME not in offered:
        return f"{message} {unavailable_tool_message(OWUI_CALL_TOOL_NAME, offered)}"
    return message


def _is_replaced(name: str, offered: set | None) -> bool:
    native = OWUI_NATIVE_REPLACEMENTS.get(name)
    return bool(offered and native in offered and name not in offered)


def _resolve_owui_call_tool(
    tool_input: Any, tools: dict, offered: set | None = None
) -> tuple[str, dict, str | None]:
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
    if isinstance(tool_input, dict) and "calls" in tool_input:
        return tool_input["calls"] if set(tool_input) == {"calls"} and isinstance(tool_input["calls"], list) else []
    return None


class OwuiToolBatch(list):

    def combined(self, texts: list) -> str:
        return json.dumps(
            {"results": [{"tool_name": e["tool_name"], "status": e["status"], "output": t}
                         for e, t in zip(self, texts)]},
            ensure_ascii=False,
        )


async def _run_owui_call_tool_batch(
    entries: list, tools: dict, offered: set | None = None, offline: dict | None = None
) -> Any:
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
                return json.dumps({"error": unavailable_tool_message(tn, offered)}, ensure_ascii=False)

            task = asyncio.create_task(
                pipe._await_tool_task_result(tool_call_data, error_result())
            )
            running_tool_tasks.append(task)
    except Exception as e:
        logger.error("Failed to start tool execution: %s", e)

    tool_use.tools_buffer = ""
# END GENERATED SECTION: anthropic_pipe.response.client_tool

# BEGIN GENERATED SECTION: anthropic_pipe.response.server_tool
TEXT_EXTENSIONS = {
    ".md", ".txt", ".csv", ".json", ".xml", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".log", ".rst", ".html", ".htm", ".css",
}
EXT_TO_LANG = {
    ".py": "python", ".js": "javascript", ".ts": "typescript", ".sh": "bash",
    ".sql": "sql", ".r": "r", ".rb": "ruby", ".java": "java", ".c": "c",
    ".cpp": "cpp", ".go": "go", ".rs": "rust",
}
SERVER_TOOLS_TO_PERSIST = (
    "web_search", "web_fetch", "code_execution", "bash_code_execution",
    "text_editor_code_execution", "tool_search_tool_regex", "tool_search_tool_bm25",
    "advisor",
)


async def _finalize_open_code_block(ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    if not server_tool.current_code:
        return
    duration = time.time() - server_tool.start_time if server_tool.start_time else None
    block = ctx.pipe._format_code_execution_block(
        server_tool.current_code,
        server_tool.current_lang,
        done=True,
        duration=duration,
    )
    await ctx.update_content_block(server_tool.last_block, block)
    server_tool.last_block = ""


async def handle_server_tool_use_block_start(content_block: Any, ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    tool_name = getattr(content_block, "name", "")
    server_tool.active_name = tool_name
    server_tool.active_id = getattr(content_block, "id", "")
    server_tool.input_buffer = ""

    logger.debug(
        "Server tool started: %s (ID: %s)", server_tool.active_name, server_tool.active_id
    )
    server_tool.start_time = None

    if tool_name in ("web_search", "web_fetch"):
        # Deliberately silent here: the query/url arrives a few deltas later, and the
        # status history keeps every line, so announcing a generic "Searching the
        # web..." now would leave a placeholder line stranded above the real one.
        if server_tool.in_code_execution:
            server_tool.had_web_tools = True

    elif tool_name == "code_execution":
        await ctx.status.running_code()
        await _finalize_open_code_block(ctx)

        server_tool.in_code_execution = True
        # Assume the dynamic web-filtering pass until a client tool_use proves the
        # model is calling our tools programmatically instead.
        server_tool.is_web_filtering = True
        server_tool.has_user_tools = False
        server_tool.had_web_tools = False
        server_tool.tool_calls_info = []
        server_tool.stream_start_idx = len(ctx.final_message)
        server_tool.current_code = ""
        server_tool.current_lang = "python"
        server_tool.start_time = time.time()

    elif tool_name in ("bash_code_execution", "text_editor_code_execution"):
        if tool_name == "bash_code_execution":
            await ctx.status.running_command()
        else:
            await ctx.status.editing_file()
        await _finalize_open_code_block(ctx)

        server_tool.current_code = ""
        server_tool.current_lang = "bash" if tool_name == "bash_code_execution" else "python"
        server_tool.start_time = time.time()

    elif tool_name == "advisor":
        await ctx.status.consulting_advisor()


async def _stream_code_preview(ctx: Any, code: str, lang: str) -> None:
    server_tool = ctx.state.server_tool
    server_tool.current_code = code
    server_tool.current_lang = lang
    block = ctx.pipe._format_code_execution_block(code, lang)
    await ctx.update_content_block(server_tool.last_block, block, progress=True)
    server_tool.last_block = block


def _shows_code_preview(server_tool: Any) -> bool:
    return not server_tool.is_web_filtering or not server_tool.had_web_tools


async def handle_server_tool_input_delta(partial: str, ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    server_tool.input_buffer += partial
    tool_name = server_tool.active_name

    # The buffer is only parseable once the JSON is complete; every earlier delta
    # raises and is skipped.
    try:
        parsed = json.loads(server_tool.input_buffer)
    except (json.JSONDecodeError, ValueError):
        return

    if tool_name == "web_search":
        query = parsed.get("query")
        if query:
            # Announced here rather than at block start: this is the first moment the
            # status can say what is actually being searched for. emit()'s dedup
            # absorbs the repeats as the remaining deltas re-parse the same JSON.
            await ctx.status.searching_web(query)
            if query != ctx.state.text.current_search_query:
                logger.debug("Web search query complete (%dc)", len(query))
                ctx.state.text.current_search_query = query

    elif tool_name == "web_fetch":
        if parsed.get("url"):
            await ctx.status.fetching_url(parsed["url"])

    elif tool_name == "code_execution":
        if "code" in parsed:
            server_tool.code_execution_code = parsed["code"]
            if _shows_code_preview(server_tool):
                await _stream_code_preview(
                    ctx, parsed["code"], parsed.get("language", "python")
                )

    elif tool_name == "bash_code_execution":
        if "command" in parsed:
            server_tool.bash_command = parsed["command"]
            logger.debug("Bash execution command (%dc)", len(server_tool.bash_command))
            if _shows_code_preview(server_tool):
                await _stream_code_preview(ctx, parsed["command"], "bash")

    elif tool_name == "text_editor_code_execution":
        if "command" in parsed:
            server_tool.text_editor_command = parsed["command"]
        if "path" in parsed:
            server_tool.text_editor_file_path = parsed["path"]
        if "file_text" in parsed:
            server_tool.text_editor_file_content = parsed["file_text"]
            if server_tool.text_editor_command == "create" and server_tool.text_editor_file_content:
                file_ext = (
                    os.path.splitext(server_tool.text_editor_file_path)[1].lower()
                    if server_tool.text_editor_file_path
                    else ""
                )
                # Plain-text files render as prose further down, not as a code block.
                if file_ext not in TEXT_EXTENSIONS:
                    await _stream_code_preview(
                        ctx,
                        server_tool.text_editor_file_content,
                        EXT_TO_LANG.get(file_ext, "python"),
                    )

    elif tool_name in ("tool_search_tool_regex", "tool_search_tool_bm25"):
        if "query" in parsed:
            logger.debug("Tool search query (%dc)", len(str(parsed["query"])))
            await ctx.status.searching_tools(parsed["query"])


def _capture_last_code(server_tool: Any) -> None:
    tool_name = server_tool.active_name
    language = ""
    content = ""

    if tool_name == "bash_code_execution" and server_tool.bash_command:
        language = "bash"
        content = server_tool.bash_command
    elif (
        tool_name == "text_editor_code_execution"
        and server_tool.text_editor_command == "create"
        and server_tool.text_editor_file_content
    ):
        file_ext = (
            os.path.splitext(server_tool.text_editor_file_path)[1].lower()
            if server_tool.text_editor_file_path
            else ""
        )
        content = server_tool.text_editor_file_content
        # The sentinel makes the result renderer show prose rather than a code block.
        language = (
            "__inline_text__" if file_ext in TEXT_EXTENSIONS else EXT_TO_LANG.get(file_ext, "python")
        )
    elif tool_name == "code_execution" and server_tool.code_execution_code:
        language = "python"
        content = server_tool.code_execution_code

    if content:
        server_tool.last_code_language = language
        server_tool.last_code_content = content


async def handle_server_tool_use_block_stop(ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    logger.debug("Server tool block stopped: %s", server_tool.active_name)

    _capture_last_code(server_tool)

    if server_tool.active_name in SERVER_TOOLS_TO_PERSIST and server_tool.active_id:
        try:
            tool_input = json.loads(server_tool.input_buffer) if server_tool.input_buffer else {}
        except (json.JSONDecodeError, ValueError):
            tool_input = {}
        # A server tool called after a client tool_use in the same response runs
        # only after the client round trip: its result opens the NEXT assistant
        # message. Replay needs to know, or it moves the call there too.
        after_client = bool(ctx.state.tool_use.progress_blocks)
        persisted_block = ctx.pipe._format_server_tool_use_block(
            tool_name=server_tool.active_name,
            tool_use_id=server_tool.active_id,
            tool_input=tool_input,
            after_client=after_client,
        )
        await ctx.emit_block(persisted_block)
        # The matching *_tool_result block pops this to merge its output into the
        # same collapsible instead of emitting a second one next to it.
        server_tool.use_carriers[server_tool.active_id] = {
            "block": persisted_block,
            "tool_name": server_tool.active_name,
            "tool_input": tool_input,
            "after_client": after_client,
        }

    server_tool.active_name = None
    server_tool.active_id = None
    server_tool.input_buffer = ""
    server_tool.text_editor_file_content = ""
    server_tool.text_editor_file_path = ""
    server_tool.text_editor_command = ""
    server_tool.bash_command = ""
    server_tool.code_execution_code = ""
# END GENERATED SECTION: anthropic_pipe.response.server_tool

# BEGIN GENERATED SECTION: anthropic_pipe.response.code_execution_results
def _suppressed_as_web_filtering(server_tool: Any) -> bool:
    return server_tool.is_web_filtering and server_tool.had_web_tools


async def _download_links_for(files_output: Any, ctx: Any) -> list[str]:
    links: list[str] = []
    cards: list[dict] = []
    for file_obj in files_output or []:
        file_id = (
            file_obj.get("file_id")
            if isinstance(file_obj, dict)
            else getattr(file_obj, "file_id", None)
        )
        if not file_id:
            continue
        saved = await ctx.pipe._save_output_file(
            file_id=file_id,
            api_key=ctx.api_key,
            user_id=ctx.user.get("id", "unknown"),
        )
        if saved is None:
            links.append(f"⚠️ Failed to download file {file_id}")
            continue
        cards.append(saved)
        base_url = os.environ.get("WEBUI_URL", "")
        links.append(f"[📥 {saved['name']}]({base_url}/api/v1/files/{saved['id']}/content)")
    if cards:
        await ctx.emit_event({"type": "files", "data": {"files": cards}})
    return links


async def _handle_bash_result(content_block: Any, ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    logger.debug("Processing bash_code_execution_tool_result")
    await ctx.pipe._persist_server_tool_result(
        content_block,
        "bash_code_execution_tool_result",
        ctx.emit_delta,
        summary_text="🖥️ bash result",
    )
    result_block = getattr(content_block, "content", None)
    if not result_block:
        return

    if getattr(result_block, "type", "") == "bash_code_execution_tool_result_error":
        error_code = getattr(result_block, "error_code", "unknown")
        logger.warning("bash_code_execution error: %s", error_code)
        await ctx.emit_block(f"⚠️ Code execution error: {error_code}")
        server_tool.last_code_content = ""
        return

    stdout = getattr(result_block, "stdout", "")
    stderr = getattr(result_block, "stderr", "")
    return_code = getattr(result_block, "return_code", None)
    download_links = await _download_links_for(getattr(result_block, "content", []), ctx)

    if not (stdout or stderr or return_code is not None or download_links):
        return

    if _suppressed_as_web_filtering(server_tool):
        logger.debug("Suppressed bash code execution block (web filtering)")
    else:
        duration = time.time() - server_tool.start_time if server_tool.start_time else None
        block = ctx.pipe._format_code_execution_block(
            server_tool.last_code_content,
            "bash",
            done=True,
            duration=duration,
            stdout=stdout,
            stderr=stderr,
            return_code=return_code,
            download_links=download_links,
        )
        await ctx.update_content_block(server_tool.last_block, block)
        server_tool.last_block = ""
    server_tool.last_code_content = ""


async def _handle_text_editor_result(content_block: Any, ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    logger.debug("Processing text_editor_code_execution_tool_result")
    await ctx.pipe._persist_server_tool_result(
        content_block,
        "text_editor_code_execution_tool_result",
        ctx.emit_delta,
        summary_text="✏️ text_editor result",
    )
    result_block = getattr(content_block, "content", None)
    if not result_block:
        return

    result_type = getattr(result_block, "type", "")
    logger.debug("Text editor result type: %s", result_type)

    if result_type == "text_editor_code_execution_tool_result_error":
        error_code = getattr(result_block, "error_code", "unknown")
        logger.warning("text_editor_code_execution error: %s", error_code)
        await ctx.emit_block(f"⚠️ Text editor error: {error_code}")
        server_tool.last_code_content = ""
        return

    if _suppressed_as_web_filtering(server_tool):
        logger.debug("Suppressed text editor block (web filtering)")
        server_tool.last_code_content = ""
    elif result_type == "text_editor_code_execution_create_result":
        if server_tool.last_code_content and server_tool.last_code_language == "__inline_text__":
            # Plain-text files read better as prose than inside a code block.
            await ctx.emit_delta(f"\n\n{server_tool.last_code_content}\n\n")
            server_tool.last_code_content = ""
            server_tool.last_code_language = ""
        elif server_tool.last_code_content:
            duration = time.time() - server_tool.start_time if server_tool.start_time else None
            block = ctx.pipe._format_code_execution_block(
                server_tool.last_code_content,
                server_tool.last_code_language or "python",
                done=True,
                duration=duration,
            )
            await ctx.update_content_block(server_tool.last_block, block)
            server_tool.last_block = ""
            server_tool.last_code_content = ""
    elif result_type == "text_editor_code_execution_view_result":
        content = getattr(result_block, "content", "")
        if content:
            await ctx.emit_delta(
                f"\n<details>\n<summary>📄 File Content</summary>\n\n```\n{content}\n```\n</details>\n"
            )


async def _handle_generic_code_result(content_block: Any, ctx: Any) -> None:
    server_tool = ctx.state.server_tool
    logger.debug("Processing code_execution_tool_result")
    await ctx.pipe._persist_server_tool_result(
        content_block,
        "code_execution_tool_result",
        ctx.emit_delta,
        summary_text="🐍 code_execution result",
    )
    result_block = getattr(content_block, "content", None)
    stdout = ""
    stderr = ""
    return_code = None
    download_links: list[str] = []

    if result_block:
        as_dict = isinstance(result_block, dict)
        result_block_type = (
            result_block.get("type", "") if as_dict else getattr(result_block, "type", "")
        )
        if result_block_type == "code_execution_tool_result_error":
            error_code = (
                result_block.get("error_code", "unknown") if as_dict
                else getattr(result_block, "error_code", "unknown")
            )
            logger.warning("code_execution error: %s", error_code)
            await ctx.emit_block(f"⚠️ Code execution error: {error_code}")
            server_tool.last_code_content = ""
            server_tool.in_code_execution = False
            server_tool.is_web_filtering = False
            return

        if as_dict:
            stdout = result_block.get("stdout", "")
            stderr = result_block.get("stderr", "")
            return_code = result_block.get("return_code", None)
            files_output = result_block.get("content", []) or []
        else:
            stdout = getattr(result_block, "stdout", "")
            stderr = getattr(result_block, "stderr", "")
            return_code = getattr(result_block, "return_code", None)
            files_output = getattr(result_block, "content", []) or []

        if files_output:
            logger.debug("Found %d generic code_execution file outputs", len(files_output))
        download_links = await _download_links_for(files_output, ctx)

    has_output = (
        stdout or stderr or return_code is not None
        or server_tool.tool_calls_info or download_links
    )
    if _suppressed_as_web_filtering(server_tool):
        logger.debug("Suppressed code_execution_tool_result (web filtering)")
        server_tool.last_code_content = ""
    elif has_output:
        duration = time.time() - server_tool.start_time if server_tool.start_time else None
        block = ctx.pipe._format_code_execution_block(
            server_tool.last_code_content or server_tool.current_code,
            "python",
            done=True,
            duration=duration,
            stdout=stdout,
            stderr=stderr,
            return_code=return_code,
            tool_calls_info=server_tool.tool_calls_info,
            download_links=download_links,
        )
        await ctx.update_content_block(server_tool.last_block, block)
        server_tool.last_block = ""
        server_tool.last_code_content = ""

    server_tool.end_code_execution()


_RESULT_HANDLERS = {
    "bash_code_execution_tool_result": _handle_bash_result,
    "text_editor_code_execution_tool_result": _handle_text_editor_result,
    "code_execution_tool_result": _handle_generic_code_result,
}


async def handle_code_execution_result_block_start(
    content_type: str, content_block: Any, ctx: Any
) -> None:
    handler = _RESULT_HANDLERS.get(content_type)
    if handler:
        await handler(content_block, ctx)
# END GENERATED SECTION: anthropic_pipe.response.code_execution_results

# BEGIN GENERATED SECTION: anthropic_pipe.response.web_tool_results
async def handle_web_tool_result_block_start(
    content_type: str,
    content_block: Any,
    ctx: Any,
) -> None:
    pipe = ctx.pipe
    server_tool_use_carriers = ctx.state.server_tool.use_carriers
    update_content_block = ctx.update_content_block
    if content_type == "web_search_tool_result":
        logger.debug(" Processing web search result event")
        content_items = getattr(content_block, "content", None)
        tool_use_id = getattr(content_block, "tool_use_id", "") or ""
        error_code = None
        if content_items and not isinstance(content_items, list):
            content_inner_type = getattr(content_items, "type", "")
            if content_inner_type == "web_search_tool_result_error":
                error_code = getattr(content_items, "error_code", "unknown")
        if error_code:
            error_msg = f"⚠️ Web search error: {error_code}"
            logger.warning("web_search error: %s", error_code)
            err_payload = {"type": "web_search_tool_result_error", "error_code": error_code}
            carrier_info = server_tool_use_carriers.pop(tool_use_id, None) if tool_use_id else None
            if carrier_info:
                merged = pipe._format_server_tool_use_block(
                    tool_name=carrier_info["tool_name"],
                    tool_use_id=tool_use_id,
                    tool_input=carrier_info["tool_input"],
                    after_client=carrier_info.get("after_client", False),
                    result_payload=err_payload,
                    result_block_type="web_search_tool_result",
                    result_summary=error_msg,
                    result_display_body=f"**{error_msg}** `{error_code}`",
                )
                await update_content_block(carrier_info["block"], merged)
        elif content_items and isinstance(content_items, list) and len(content_items) > 0:
            first_result = content_items[0] if content_items else None
            result_title = getattr(first_result, "title", "") if first_result else ""
            result_count = len(content_items)
            if result_title and result_count > 0:
                status_desc = f"Found {result_count} results - {result_title}"
                if result_count > 1:
                    status_desc += f" +{result_count-1} more"
            else:
                status_desc = "Web Search Complete"

            if tool_use_id:
                serialized_items = []
                display_lines = []
                for item in content_items:
                    if hasattr(item, "model_dump"):
                        item_d = item.model_dump(exclude_none=True)
                    elif isinstance(item, dict):
                        item_d = item
                    else:
                        continue
                    serialized_items.append(item_d)
                    title = item_d.get("title") or ""
                    url = item_d.get("url") or ""
                    if url:
                        display_lines.append(f"- [{html.escape(title or url)}]({url})")
                display_body = "\n".join(display_lines[:10])
                if status_desc:
                    display_body = f"**{status_desc}**\n\n{display_body}" if display_body else f"**{status_desc}**"
                # Hand the result urls to OpenWebUI's native web_search renderer so
                # the status line becomes a clickable source list instead of prose.
                await ctx.status.web_search_done(
                    [d.get("url") for d in serialized_items if d.get("url")],
                    query=ctx.state.text.current_search_query,
                )
                carrier_info = server_tool_use_carriers.pop(tool_use_id, None)
                if carrier_info:
                    merged = pipe._format_server_tool_use_block(
                        tool_name=carrier_info["tool_name"],
                        tool_use_id=tool_use_id,
                        tool_input=carrier_info["tool_input"],
                        after_client=carrier_info.get("after_client", False),
                        result_payload=serialized_items,
                        result_block_type="web_search_tool_result",
                        result_summary=status_desc,
                        result_display_body=display_body,
                    )
                    await update_content_block(carrier_info["block"], merged)
        return

    if content_type == "web_fetch_tool_result":
        logger.debug("Processing web_fetch_tool_result")
        result_content = getattr(content_block, "content", None)
        tool_use_id = getattr(content_block, "tool_use_id", "") or ""
        error_code = None
        if result_content:
            content_type_inner = getattr(result_content, "type", "")
            if content_type_inner == "web_fetch_tool_error":
                error_code = getattr(result_content, "error_code", "unknown")
        if error_code:
            if tool_use_id:
                err_payload = {"type": "web_fetch_tool_error", "error_code": error_code}
                carrier_info = server_tool_use_carriers.pop(tool_use_id, None)
                if carrier_info:
                    merged = pipe._format_server_tool_use_block(
                        tool_name=carrier_info["tool_name"],
                        tool_use_id=tool_use_id,
                        tool_input=carrier_info["tool_input"],
                        after_client=carrier_info.get("after_client", False),
                        result_payload=err_payload,
                        result_block_type="web_fetch_tool_result",
                        result_summary=f"🌐 Fetch failed: {error_code}",
                        result_display_body=f"**🌐 Fetch failed:** `{error_code}`",
                    )
                    await update_content_block(carrier_info["block"], merged)
        elif tool_use_id and result_content is not None:
            if hasattr(result_content, "model_dump"):
                serialized = result_content.model_dump(exclude_none=True)
            elif isinstance(result_content, dict):
                serialized = result_content
            else:
                serialized = None
            if serialized is not None:
                fetch_url = serialized.get("url") or "" if isinstance(serialized, dict) else ""
                display_body = f"**🌐 URL fetched:** {fetch_url}" if fetch_url else "**🌐 URL fetched**"
                carrier_info = server_tool_use_carriers.pop(tool_use_id, None)
                if carrier_info:
                    merged = pipe._format_server_tool_use_block(
                        tool_name=carrier_info["tool_name"],
                        tool_use_id=tool_use_id,
                        tool_input=carrier_info["tool_input"],
                        after_client=carrier_info.get("after_client", False),
                        result_payload=serialized,
                        result_block_type="web_fetch_tool_result",
                        result_summary=f"🌐 URL fetched: {fetch_url}" if fetch_url else "🌐 URL fetched",
                        result_display_body=display_body,
                    )
                    await update_content_block(carrier_info["block"], merged)
# END GENERATED SECTION: anthropic_pipe.response.web_tool_results

# BEGIN GENERATED SECTION: anthropic_pipe.response.internal_tool_results
def _serialize_content_payload(content: Any) -> Any:
    if content is not None:
        if hasattr(content, "model_dump"):
            try:
                return content.model_dump(exclude_none=True, mode="json")
            except Exception:
                try:
                    return content.model_dump(exclude_none=True)
                except Exception:
                    return None
        if isinstance(content, dict):
            return content
    return None


def _extract_advisor_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, list):
        return "".join(_extract_advisor_text(part) for part in content)
    text = getattr(content, "text", None)
    if text is None and isinstance(content, dict):
        text = content.get("text")
    return (text or "").strip()



async def handle_advisor_result_block_start(content_block: Any, ctx: Any) -> None:
    pipe = ctx.pipe
    server_tool_use_carriers = ctx.state.server_tool.use_carriers
    update_content_block = ctx.update_content_block
    emit_delta = ctx.emit_delta
    logger.debug(" Processing advisor result event")
    tool_use_id = getattr(content_block, "tool_use_id", "") or ""
    content = getattr(content_block, "content", None)
    inner_type = (
        getattr(content, "type", "")
        if content is not None and hasattr(content, "type")
        else (content.get("type", "") if isinstance(content, dict) else "")
    )
    serialized_content = _serialize_content_payload(content) or {}

    if inner_type == "advisor_tool_result_error":
        error_code = (
            getattr(content, "error_code", "unknown")
            if hasattr(content, "error_code")
            else (content.get("error_code", "unknown") if isinstance(content, dict) else "unknown")
        )
        status_desc = f"🧑‍⚖️ Advisor error: {error_code}"
        display_body = f"**{status_desc}** `{html.escape(error_code)}`"
        logger.warning("advisor error: %s", error_code)
    elif inner_type == "advisor_redacted_result":
        status_desc = "🧑‍⚖️ Advisor: (redacted)"
        display_body = (
            "**🧑‍⚖️ Advisor consulted** _(encrypted output; "
            "content is decrypted server-side on the next turn)_"
        )
    else:
        advice_text = _extract_advisor_text(content)
        logger.info(
            "advisor result: inner_type=%s text_len=%d", inner_type, len(advice_text)
        )
        preview = advice_text.strip().splitlines()[0] if advice_text.strip() else ""
        status_desc = f"🧑‍⚖️ Advisor: {preview[:80]}" if preview else "🧑‍⚖️ Advisor consulted"
        display_body = advice_text.strip() if advice_text.strip() else "**🧑‍⚖️ Advisor consulted** _(empty response)_"

    if tool_use_id:
        carrier_info = server_tool_use_carriers.pop(tool_use_id, None)
        if carrier_info:
            merged = pipe._format_server_tool_use_block(
                tool_name=carrier_info["tool_name"],
                tool_use_id=tool_use_id,
                tool_input=carrier_info["tool_input"],
                after_client=carrier_info.get("after_client", False),
                result_payload=serialized_content,
                result_block_type="advisor_tool_result",
                result_summary=status_desc,
                result_display_body=display_body,
            )
            await update_content_block(carrier_info["block"], merged)
        else:
            standalone = pipe._format_server_tool_result_block(
                block_type="advisor_tool_result",
                tool_use_id=tool_use_id,
                content_payload=serialized_content,
                display_body=display_body,
                summary_text=status_desc,
            )
            await ctx.emit_block(standalone)


async def handle_tool_search_result_block_start(content_block: Any, ctx: Any) -> None:
    pipe = ctx.pipe
    server_tool_use_carriers = ctx.state.server_tool.use_carriers
    update_content_block = ctx.update_content_block
    emit_delta = ctx.emit_delta
    logger.debug(" Processing tool search result event")
    tool_use_id = getattr(content_block, "tool_use_id", "") or ""
    content_obj = getattr(content_block, "content", None)
    tool_references = []
    if content_obj:
        if hasattr(content_obj, "tool_references"):
            tool_references = getattr(content_obj, "tool_references", []) or []
        elif isinstance(content_obj, dict):
            tool_references = content_obj.get("tool_references", []) or []
    tool_names = []
    for ref in tool_references:
        if hasattr(ref, "tool_name"):
            tool_names.append(getattr(ref, "tool_name", "unknown"))
        elif isinstance(ref, dict):
            tool_names.append(ref.get("tool_name", "unknown"))

    if tool_names:
        status_desc = (
            f"🧰 Found {len(tool_names)} tool(s): "
            f"{', '.join(tool_names[:5])}"
            + (f" +{len(tool_names)-5} more" if len(tool_names) > 5 else "")
        )
    else:
        status_desc = "🧰 Tool search: no matching tools"
    display_body = status_desc

    serialized_content = _serialize_content_payload(content_obj)
    if serialized_content is None:
        serialized_content = {
            "tool_references": [
                {"type": "tool_reference", "tool_name": name}
                for name in tool_names
            ],
        }

    if tool_use_id:
        carrier_info = server_tool_use_carriers.pop(tool_use_id, None)
        if carrier_info:
            merged = pipe._format_server_tool_use_block(
                tool_name=carrier_info["tool_name"],
                tool_use_id=tool_use_id,
                tool_input=carrier_info["tool_input"],
                after_client=carrier_info.get("after_client", False),
                result_payload=serialized_content,
                result_block_type="tool_search_tool_result",
                result_summary=status_desc,
                result_display_body=display_body,
            )
            await update_content_block(carrier_info["block"], merged)
        else:
            standalone = pipe._format_server_tool_result_block(
                block_type="tool_search_tool_result",
                tool_use_id=tool_use_id,
                content_payload=serialized_content,
                display_body=display_body,
                summary_text=status_desc,
            )
            await ctx.emit_block(standalone)
# END GENERATED SECTION: anthropic_pipe.response.internal_tool_results

# BEGIN GENERATED SECTION: anthropic_pipe.shared.pricing
class ModelPricing:
    # Rate card in USD per million tokens, keyed by base (suffix-stripped) id.
    # Source: platform.claude.com/docs/en/about-claude/pricing (verified
    # 2026-10-08). The API does not expose pricing anywhere (/v1/models carries
    # capabilities and limits only), so this table is the only source and the
    # MODEL_PRICING_OVERRIDES valve is how admins patch it between releases.
    #
    # Only `input` and `output` are mandatory. The cache rates default to
    # Anthropic's standard multipliers on the input price and are spelled out
    # only where a model deviates. `fast_input` / `fast_output` are the
    # fast-mode rates for the models that offer it.
    #
    # Models priced by prompt length add `long_context_threshold` plus
    # `long_input` / `long_output` (cache rates again derive from
    # `long_input`). A call whose full prompt -- uncached input, cache writes
    # and cache reads -- exceeds the threshold bills ALL its tokens, output
    # included, at the long rates.
    RATES = {
        # Cache reads on Fable/Mythos 5.2 and 5.1 are 0.025x instead of 0.1x.
        "claude-fable-5-2": {
            "input": 8.0,
            "output": 40.0,
            "cache_read": 0.20,
            "fast_input": 16.0,
            "fast_output": 80.0,
        },
        "claude-mythos-5-2": {
            "input": 8.0,
            "output": 40.0,
            "cache_read": 0.20,
            "fast_input": 16.0,
            "fast_output": 80.0,
        },
        "claude-fable-5-1": {"input": 10.0, "output": 50.0, "cache_read": 0.25},
        "claude-mythos-5-1": {"input": 10.0, "output": 50.0, "cache_read": 0.25},
        "claude-fable-5": {"input": 10.0, "output": 50.0},
        "claude-mythos-5": {"input": 10.0, "output": 50.0},
        # Cache reads on Opus/Sonnet 5.6 and 5.5 are 0.05x instead of 0.1x.
        "claude-opus-5-6": {"input": 4.0, "output": 20.0, "cache_read": 0.20},
        "claude-sonnet-5-6": {"input": 2.0, "output": 10.0, "cache_read": 0.10},
        "claude-opus-5-5": {
            "input": 4.0,
            "output": 20.0,
            "cache_read": 0.20,
            "fast_input": 8.0,
            "fast_output": 40.0,
        },
        "claude-sonnet-5-5": {"input": 2.0, "output": 10.0, "cache_read": 0.10},
        "claude-haiku-5-5": {
            "input": 0.10,
            "output": 0.50,
            "long_context_threshold": 100_000,
            "long_input": 0.50,
            "long_output": 2.50,
        },
        "claude-opus-5": {"input": 5.0, "output": 25.0, "fast_input": 10.0, "fast_output": 50.0},
        "claude-opus-4-8": {"input": 5.0, "output": 25.0, "fast_input": 10.0, "fast_output": 50.0},
        "claude-opus-4-7": {"input": 5.0, "output": 25.0},
        "claude-opus-4-6": {"input": 5.0, "output": 25.0},
        "claude-opus-4-5": {"input": 5.0, "output": 25.0},
        "claude-sonnet-5": {"input": 2.0, "output": 10.0},
        "claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
        "claude-sonnet-4-5": {"input": 3.0, "output": 15.0},
        "claude-haiku-4-5": {"input": 1.0, "output": 5.0},
        # Retired on the Claude API but still served by Bedrock / Google Cloud
        # proxies. Haiku 3.5 is listed under both id orderings Anthropic used.
        "claude-opus-4-1": {"input": 15.0, "output": 75.0},
        "claude-opus-4": {"input": 15.0, "output": 75.0},
        "claude-sonnet-4": {"input": 3.0, "output": 15.0},
        "claude-haiku-3-5": {"input": 0.8, "output": 4.0},
        "claude-3-5-haiku": {"input": 0.8, "output": 4.0},
    }

    # Multipliers relative to the base input price.
    CACHE_WRITE_5M_MULTIPLIER = 1.25
    CACHE_WRITE_1H_MULTIPLIER = 2.0
    CACHE_READ_MULTIPLIER = 0.1
    # `inference_geo: "us"` applies to every token category.
    US_RESIDENCY_MULTIPLIER = 1.1
    # Web search is billed per request on top of tokens ($10 per 1,000).
    # Web fetch and code execution alongside web tools are free.
    WEB_SEARCH_REQUEST_USD = 0.01

    RATE_KEYS = (
        "input",
        "output",
        "cache_write_5m",
        "cache_write_1h",
        "cache_read",
        "fast_input",
        "fast_output",
        "long_context_threshold",
        "long_input",
        "long_output",
        "long_cache_write_5m",
        "long_cache_write_1h",
        "long_cache_read",
    )

    # Token categories of one API call, as recorded in `_call_log`.
    TOKEN_KEYS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")

    def __init__(self, overrides_json: str = ""):
        self._overrides = self._parse_overrides(overrides_json)

    @classmethod
    def _parse_overrides(cls, raw: str) -> dict:
        raw = (raw or "").strip()
        if not raw:
            return {}
        try:
            overrides = json.loads(raw)
            if not isinstance(overrides, dict):
                raise ValueError("top level must be an object keyed by model id")
            parsed: dict = {}
            for model_id, patch in overrides.items():
                if not isinstance(patch, dict):
                    raise ValueError(f"{model_id!r}: expected an object of rates")
                parsed[model_id] = {
                    k: float(v) for k, v in patch.items() if k in cls.RATE_KEYS and v is not None
                }
            return parsed
        except (ValueError, TypeError) as e:
            logger.warning(f"Ignoring MODEL_PRICING_OVERRIDES: {e}")
            return {}

    @staticmethod
    def _normalize(model_name: str) -> str:
        # Endpoints without aliases hand out dated ids ("claude-opus-5-20260301").
        # Same rule as Pipe._normalize_model_name; duplicated because this class
        # is a module-level section compiled above `class Pipe`.
        return re.sub(r"-\d{8}$", "", model_name)

    def rates_for(self, model_name: str) -> Optional[dict]:
        normalized = self._normalize(model_name)
        base = self.RATES.get(model_name) or self.RATES.get(normalized)
        rates: dict = dict(base) if base else {}
        patch = self._overrides.get(model_name) or self._overrides.get(normalized)
        if patch:
            rates.update(patch)

        if "input" not in rates or "output" not in rates:
            return None
        self._derive_cache_rates(rates, "")
        if rates.get("long_context_threshold") and "long_input" in rates and "long_output" in rates:
            self._derive_cache_rates(rates, "long_")
        else:
            for key in [k for k in rates if k.startswith("long_")]:
                del rates[key]
        return rates

    @classmethod
    def _derive_cache_rates(cls, rates: dict, prefix: str) -> None:
        base = rates[f"{prefix}input"]
        rates.setdefault(f"{prefix}cache_write_5m", base * cls.CACHE_WRITE_5M_MULTIPLIER)
        rates.setdefault(f"{prefix}cache_write_1h", base * cls.CACHE_WRITE_1H_MULTIPLIER)
        rates.setdefault(f"{prefix}cache_read", base * cls.CACHE_READ_MULTIPLIER)

    @staticmethod
    def record_call(
        total_usage: dict,
        *,
        input_tokens: int,
        output_tokens: int,
        cache_write_5m: int,
        cache_write_1h: int,
        cache_read: int,
    ) -> None:
        total_usage.setdefault("_call_log", []).append(
            {
                "prompt": input_tokens + cache_write_5m + cache_write_1h + cache_read,
                "input": input_tokens,
                "output": output_tokens,
                "cache_write_5m": cache_write_5m,
                "cache_write_1h": cache_write_1h,
                "cache_read": cache_read,
            }
        )

    @staticmethod
    def update_call_output(total_usage: dict, output_tokens: int) -> None:
        call_log = total_usage.get("_call_log")
        if call_log:
            call_log[-1]["output"] = output_tokens

    @staticmethod
    def record_billing_modifiers(usage: Any, total_usage: dict) -> None:
        if not usage:
            return
        if getattr(usage, "speed", None) == "fast":
            call_log = total_usage.get("_call_log")
            if call_log:
                call_log[-1]["fast"] = True
        if getattr(usage, "inference_geo", None) == "us":
            total_usage["_geo_us"] = 1

    def _call_rates(self, rates: dict, *, fast: bool, long: bool) -> dict:
        prefix = "long_" if long else ""
        call_rates = {key: rates[f"{prefix}{key}"] for key in self.TOKEN_KEYS}
        if fast and "fast_input" in rates and "fast_output" in rates:
            input_scale = rates["fast_input"] / rates["input"] if rates["input"] else 1.0
            output_scale = rates["fast_output"] / rates["output"] if rates["output"] else 1.0
            call_rates = {
                key: rate * (output_scale if key == "output" else input_scale)
                for key, rate in call_rates.items()
            }
        return call_rates

    def breakdown(self, model_name: str, total_usage: dict) -> Optional[dict]:
        rates = self.rates_for(model_name)
        if not rates:
            return None

        # Cache writes split by TTL when the API reported the breakdown; the
        # undifferentiated counter is the fallback for endpoints that do not.
        write_5m = total_usage.get("_cache_write_5m", 0)
        write_1h = total_usage.get("_cache_write_1h", 0)
        if not write_5m and not write_1h:
            write_5m = total_usage.get("cache_creation_input_tokens", 0)

        tokens = {
            "input": total_usage.get("input_tokens", 0),
            "output": total_usage.get("output_tokens", 0),
            "cache_write_5m": write_5m,
            "cache_write_1h": write_1h,
            "cache_read": total_usage.get("cache_read_input_tokens", 0),
        }

        # The aggregates stay the source of truth for the totals; the call log
        # only identifies the calls billed at a non-standard rate (fast, or
        # over the prompt-length threshold). Whatever it does not claim is
        # billed at the standard rates.
        token_components = dict.fromkeys(self.TOKEN_KEYS, 0.0)
        claimed = dict.fromkeys(self.TOKEN_KEYS, 0)
        threshold = rates.get("long_context_threshold")
        for call in total_usage.get("_call_log", ()):
            fast = bool(call.get("fast"))
            long = bool(threshold) and call.get("prompt", 0) > threshold
            if not fast and not long:
                continue
            call_rates = self._call_rates(rates, fast=fast, long=long)
            for key in self.TOKEN_KEYS:
                token_components[key] += call.get(key, 0) * call_rates[key]
                claimed[key] += call.get(key, 0)
        standard = self._call_rates(rates, fast=False, long=False)
        for key in self.TOKEN_KEYS:
            token_components[key] += max(tokens[key] - claimed[key], 0) * standard[key]

        geo = self.US_RESIDENCY_MULTIPLIER if total_usage.get("_geo_us") else 1.0
        components = {
            name: amount * geo / 1_000_000 for name, amount in token_components.items()
        }
        components["web_search"] = (
            total_usage.get("_web_search_requests", 0) * self.WEB_SEARCH_REQUEST_USD
        )
        rounded = {name: round(amount, 6) for name, amount in components.items()}
        return {name: amount for name, amount in rounded.items() if amount}

    def estimate(self, model_name: str, total_usage: dict) -> Optional[float]:
        components = self.breakdown(model_name, total_usage)
        if components is None:
            return None
        return round(sum(components.values()), 6)

    @staticmethod
    def format_usd(cost: float) -> str:
        if cost >= 1:
            return f"${cost:.2f}"
        if cost >= 0.01:
            return f"${cost:.3f}"
        return f"${cost:.4f}"
# END GENERATED SECTION: anthropic_pipe.shared.pricing

# BEGIN GENERATED SECTION: anthropic_pipe.shared.output_items
ANTHROPIC_KEY = "__anthropic__"
DETAIL_TYPE = "anthropic.block"
DETAIL_FORMAT = "anthropic-messages-v1"
REASONING_BLOCKS = ("thinking", "redacted_thinking")
CALL_BLOCKS = ("tool_use", "server_tool_use", "mcp_tool_use")
SUMMARY_LIMIT = 8000
# A page that (re)loads mid-stream gets OpenWebUI's snapshot and then the deltas, with a
# few characters lost at the seam until the turn ends. The full text of the growing part
# goes out this often to close that gap (frontend and backend replace the part text).
TEXT_RESYNC_SECONDS = 2.0
_DATA_IMAGE = re.compile(r"data:image/[a-z]+;base64,[A-Za-z0-9+/]+=*")


def _new_id(prefix: str) -> str:
    return f"{prefix}_{os.urandom(8).hex()}"


def _clone(value: Any) -> Any:
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def without_file_refs(value: Any) -> Any:
    if isinstance(value, list):
        return [without_file_refs(v) for v in value if not _is_file_ref(v)]
    if isinstance(value, dict):
        return {k: None if _is_file_ref(v) else without_file_refs(v) for k, v in value.items()}
    return value


def _is_file_ref(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    source = value.get("source")
    return value.get("type") == "container_upload" or (isinstance(source, dict) and source.get("type") == "file")


def _is_result_block(block: Any) -> bool:
    return isinstance(block, dict) and str(block.get("type") or "").endswith("tool_result")


def _is_call_block(block: Any) -> bool:
    return isinstance(block, dict) and (block.get("type") in (*CALL_BLOCKS, "compaction") or _is_result_block(block))


def result_summary(block: dict) -> str:
    btype = block.get("type", "")
    content = block.get("content")
    if isinstance(content, dict) and str(content.get("type", "")).endswith("_error"):
        return f"Error: {content.get('error_code', 'unknown')}"
    if btype == "web_search_tool_result" and isinstance(content, list):
        lines = [f"- {r.get('title') or r.get('url')} ({r.get('url')})" for r in content if isinstance(r, dict)]
        return "\n".join(lines) or "No results"
    if btype == "web_fetch_tool_result" and isinstance(content, dict):
        doc = content.get("content")
        title = doc.get("title") if isinstance(doc, dict) else None
        return f"{title or 'Fetched'}: {content.get('url', '')}"
    if isinstance(content, dict) and ("stdout" in content or "stderr" in content):
        text = "\n".join(p for p in (content.get("stdout"), content.get("stderr")) if p)
        # A script that searched the web itself: the API returns its output encrypted.
        empty = "output encrypted by Anthropic" if content.get("encrypted_stdout") else "no output"
        return (text or f"({empty}, exit code {content.get('return_code')})")[:SUMMARY_LIMIT]
    if btype == "tool_search_tool_result" and isinstance(content, dict):
        names = [r.get("tool_name", "") for r in content.get("tool_references") or [] if isinstance(r, dict)]
        return ", ".join(names) or "No tools found"
    if isinstance(content, str):
        return content[:SUMMARY_LIMIT]
    if isinstance(content, list):
        texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        if texts:
            return "\n".join(texts)[:SUMMARY_LIMIT]
    if content is None:
        return ""
    return json.dumps(content, ensure_ascii=False, default=str)[:SUMMARY_LIMIT]


def display_text(text: str) -> str:
    return _DATA_IMAGE.sub("[image]", text or "")


OWUI_CALL_METADATA = ("__labels__", "__approval__")


def split_owui_call_metadata(tool_input: Any) -> tuple[Any, Optional[dict], Optional[bool]]:
    if not isinstance(tool_input, dict) or not any(k in tool_input for k in OWUI_CALL_METADATA):
        return tool_input, None, None
    arguments = {k: v for k, v in tool_input.items() if k not in OWUI_CALL_METADATA}
    labels = tool_input.get("__labels__")
    if isinstance(labels, dict) and all(
        isinstance(labels.get(k), str) and 0 < len(labels[k].strip()) <= 120 for k in ("running", "completed")
    ):
        labels = {k: labels[k].strip() for k in ("running", "completed")}
    else:
        labels = None
    required = None
    if "__approval__" in tool_input:
        approval = tool_input["__approval__"]
        valid = isinstance(approval, dict) and set(approval) == {"required"} and type(approval["required"]) is bool
        required = approval["required"] if valid else True
    return arguments, labels, required


class _StoredBlock:

    def __init__(self, block: dict) -> None:
        self.index = "stored"
        self.content_block = self
        self.type, self.id, self.name = block.get("type"), block.get("id"), block.get("name")


class ItemStream:

    def __init__(self) -> None:
        self.queue: asyncio.Queue = asyncio.Queue()
        self.items: list[dict] = []
        self._blocks: dict[Any, tuple] = {}
        self._message: Optional[int] = None
        self._calls: dict[str, dict] = {}
        self._client_called = False
        self._response = 0
        self._client_responses: set = set()
        self._last_finished: Optional[str] = None
        self._attempt: tuple = (0, {}, {}, None)
        self.usage: dict = {}

    # -- events ------------------------------------------------------------
    def _emit(self, event: dict) -> None:
        self.queue.put_nowait(_clone(event))

    def _add(self, item: dict) -> int:
        if item["type"] != "function_call_output" and self._after_output(len(self.items)):
            for call in self._calls.values():
                if "output_idx" not in call:
                    call["output_idx"] = self._append(self._open_output(call))
        return self._append(item)

    def _after_output(self, idx: int) -> bool:
        return idx > 0 and self.items[idx - 1].get("type") == "function_call_output"

    def _open_output(self, call: dict) -> dict:
        return {"id": _new_id("fco"), "type": "function_call_output", "call_id": self.items[call["idx"]]["call_id"],
                "status": "in_progress", "output": [{"type": "input_text", "text": ""}]}

    def _append(self, item: dict) -> int:
        idx = len(self.items)
        self.items.append(item)
        self._emit({"type": "response.output_item.added", "output_index": idx, "item": item})
        return idx

    def _done(self, idx: int) -> None:
        self._emit({"type": "response.output_item.done", "output_index": idx, "item": self.items[idx]})

    def _close_message(self) -> None:
        if self._message is None:
            return
        self.items[self._message]["status"] = "completed"
        self._done(self._message)
        self._message = None

    def _open_message(self) -> int:
        if self._message is None:
            self._message = self._add(
                {"id": _new_id("msg"), "type": "message", "role": "assistant", "status": "in_progress", "content": []}
            )
        return self._message

    # -- stream projection ---------------------------------------------------
    def begin_response(self) -> None:
        self._close_message()
        self._client_called = False
        self._response += 1
        self._blocks.clear()
        # What rollback() restores if this attempt fails and is retried.
        self._attempt = (
            len(self.items),
            {cid: dict(call) for cid, call in self._calls.items()},
            {idx: _clone(self.items[idx]) for call in self._calls.values()
             for idx in (call["idx"], call.get("output_idx")) if idx is not None},
            self._last_finished,
        )

    def rollback(self) -> None:
        mark, calls, before, self._last_finished = self._attempt
        for idx in range(mark, len(self.items)):
            self.items[idx] = {"id": self.items[idx].get("id") or _new_id("msg"), "type": "message",
                               "role": "assistant", "status": "completed", "content": []}
            self._done(idx)
        for idx, item in before.items():
            if self.items[idx] != item:
                self.items[idx] = item
                self._done(idx)
        # The emptied items end the output group too: use them for the open calls.
        if self._after_output(mark):
            waiting = [call for call in calls.values() if "output_idx" not in call]
            for idx, call in zip(range(mark, len(self.items)), waiting):
                self.items[idx] = self._open_output(call)
                call["output_idx"] = idx
                self._done(idx)
        self._calls = calls
        self._message = None
        self._blocks.clear()
        self._client_called = False

    def end_response(self) -> None:
        self._close_message()

    def on_start(self, event: Any) -> None:
        block = getattr(event, "content_block", None)
        index = getattr(event, "index", None)
        btype = getattr(block, "type", "") or ""
        if btype in REASONING_BLOCKS:
            self._close_message()
            idx = self._add({"id": _new_id("rs"), "type": "reasoning", "status": "in_progress",
                             "content": [], "summary": []})
            self._blocks[index] = ("reasoning", idx, time.time())
        elif btype == "text":
            idx = self._open_message()
            parts = self.items[idx]["content"]
            parts.append({"type": "output_text", "text": "", "annotations": []})
            self._blocks[index] = ("text", idx, len(parts) - 1, time.monotonic())
        elif btype in CALL_BLOCKS:
            self._close_message()
            call_id = getattr(block, "id", "") or _new_id("call")
            name = getattr(block, "name", "") or btype
            idx = self._add({"id": _new_id("fc"), "type": "function_call", "call_id": call_id, "name": name,
                             "arguments": "", "status": "in_progress"})
            client = btype == "tool_use"
            # A server tool the model calls after a client tool in the same
            # response runs only after the client round trip: its result opens
            # the next assistant message (see rebuild_run).
            self._calls[call_id] = {"idx": idx, "client": client, "response": self._response,
                                    "after_client": not client and self._client_called}
            self._client_called = self._client_called or client
            if client:
                self._client_responses.add(self._response)
            self._blocks[index] = ("call", idx, call_id)
        else:
            self._close_message()
            self._blocks[index] = ("other", None, btype)

    def on_delta(self, event: Any) -> None:
        entry = self._blocks.get(getattr(event, "index", None))
        delta = getattr(event, "delta", None)
        if entry is None or delta is None:
            return
        kind, idx = entry[0], entry[1]
        dtype = getattr(delta, "type", "")
        if kind == "reasoning" and dtype == "thinking_delta":
            text = getattr(delta, "thinking", "") or ""
            parts = self.items[idx]["content"]
            if not parts:
                parts.append({"type": "reasoning_text", "text": ""})
            parts[0]["text"] += text
            self._emit({"type": "response.reasoning_text.delta", "item_id": self.items[idx]["id"],
                        "output_index": idx, "content_index": 0, "delta": text})
        elif kind == "text" and dtype == "text_delta":
            text = getattr(delta, "text", "") or ""
            part = self.items[idx]["content"][entry[2]]
            part["text"] += text
            self._emit({"type": "response.output_text.delta", "item_id": self.items[idx]["id"],
                        "output_index": idx, "content_index": entry[2], "delta": text})
            now = time.monotonic()
            if now - entry[3] >= TEXT_RESYNC_SECONDS:
                self._blocks[getattr(event, "index", None)] = (*entry[:3], now)
                self._emit({"type": "response.output_text.done", "item_id": self.items[idx]["id"],
                            "output_index": idx, "content_index": entry[2], "text": part["text"]})
        elif kind == "call" and dtype == "input_json_delta":
            text = getattr(delta, "partial_json", "") or ""
            self.items[idx]["arguments"] += text
            self._emit({"type": "response.function_call_arguments.delta", "item_id": self.items[idx]["id"],
                        "output_index": idx, "delta": text})

    def on_stop(self, event: Any, api_block: Optional[dict]) -> None:
        entry = self._blocks.pop(getattr(event, "index", None), None)
        if entry is None:
            return
        kind = entry[0]
        if kind == "reasoning":
            item = self.items[entry[1]]
            text = (api_block or {}).get("thinking", "") or ""
            item.update(
                status="completed",
                duration=max(1, round(time.time() - entry[2])),
                content=[{"type": "reasoning_text", "text": text}] if text else [],
                reasoning_details=[{"type": DETAIL_TYPE, "format": DETAIL_FORMAT, "block": api_block}] if api_block else [],
            )
            self._done(entry[1])
        elif kind == "text":
            # The finished block is authoritative; deltas only showed it growing.
            if api_block is not None:
                self.items[entry[1]]["content"][entry[2]]["text"] = api_block.get("text", "")
        elif kind == "call":
            call = self._calls.get(entry[2])
            if call is None:
                return
            call["use"] = api_block
            item = self.items[entry[1]]
            if api_block is not None:
                # call_labels / dispatched already set the tool's own arguments
                if "display_labels" not in item and "api_name" not in call:
                    item["arguments"] = json.dumps(api_block.get("input", {}), ensure_ascii=False)
                # The tool loop's next request needs the exact call before its result exists.
                payload = {"v": 1, "use": api_block, **({"after_client": True} if call["after_client"] else {})}
                item["provider_function"] = {"name": call.get("api_name", item["name"]),
                                             "arguments": {ANTHROPIC_KEY: payload}}
            self._done(entry[1])  # still in_progress: waits for its result
        elif kind == "other" and api_block is not None:
            use_id = api_block.get("tool_use_id")
            if use_id and use_id in self._calls:
                self._finish_call(use_id, api_block, result_summary(api_block))
            else:
                self._inline(api_block)

    def add_block(self, block: dict) -> None:
        event = _StoredBlock(block)
        self.on_start(event)
        self.on_stop(event, block)

    def call_labels(self, call_id: str, labels: dict, arguments: Any) -> None:
        call = self._calls.get(call_id)
        if call is None:
            return
        item = self.items[call["idx"]]
        item["display_labels"] = labels
        item["arguments"] = json.dumps(arguments if isinstance(arguments, dict) else {}, ensure_ascii=False)
        self._done(call["idx"])

    def dispatched(self, call_id: str, name: str, arguments: Any) -> None:
        call = self._calls.get(call_id)
        if call is None:
            return
        item = self.items[call["idx"]]
        call.setdefault("api_name", item["name"])
        item.update(name=name, hidden=False,
                    arguments=json.dumps(arguments if isinstance(arguments, dict) else {}, ensure_ascii=False))
        if "provider_function" in item:
            item["provider_function"]["name"] = call["api_name"]
        self._done(call["idx"])

    def started(self, call_id: str) -> None:
        call = self._calls.get(call_id)
        if call is not None and "started_at" not in self.items[call["idx"]]:
            self.items[call["idx"]]["started_at"] = time.time()
            self._done(call["idx"])

    # -- tool results ------------------------------------------------------
    def tool_result(self, call_id: str, result_block: dict, text: str,
                    files: Optional[list] = None, embeds: Optional[list] = None) -> None:
        if call_id in self._calls:
            self._finish_call(call_id, result_block, display_text(text), files=files, embeds=embeds)

    def batch_result(self, call_id: str, result_block: dict, shown: list) -> None:
        if call_id not in self._calls or not shown:
            return
        members = []
        for entry in shown[1:]:
            member_id = _new_id("call")
            item = {"id": _new_id("fc"), "type": "function_call", "call_id": member_id, "name": entry["name"],
                    "arguments": json.dumps(entry["arguments"], ensure_ascii=False), "status": entry["status"],
                    "hidden": False, "started_at": entry["started_at"], "ended_at": entry["ended_at"],
                    "duration": round(entry["ended_at"] - entry["started_at"], 3),
                    "provider_function": {"name": entry["name"],
                                          "arguments": {ANTHROPIC_KEY: {"v": 1, "batch_of": call_id}}}}
            if entry.get("labels"):
                item["display_labels"] = entry["labels"]
            self._done(self._add(item))
            members.append((member_id, entry))
        first = shown[0]
        if first.get("labels"):
            self.items[self._calls[call_id]["idx"]]["display_labels"] = first["labels"]
        # The tool message shows the first entry; the API result keeps the combined content.
        self._finish_call(call_id, dict(result_block), display_text(first["text"]), status=first["status"],
                          files=first.get("files"), embeds=first.get("embeds"))
        for member_id, entry in members:
            self._done(self._add({"id": _new_id("fco"), "type": "function_call_output", "call_id": member_id,
                                  "status": "completed",
                                  "output": [{"type": "input_text", "text": display_text(entry["text"])}],
                                  **({"files": entry["files"]} if entry.get("files") else {}),
                                  **({"embeds": entry["embeds"]} if entry.get("embeds") else {})}))

    def _finish_call(self, call_id: str, result: Optional[dict], text: str, status: str = "completed",
                     files: Optional[list] = None, embeds: Optional[list] = None) -> None:
        call = self._calls.pop(call_id)
        item = self.items[call["idx"]]
        # A server call made before a client call in the same response can get
        # its result only in the next response, after the client round: that
        # result opens the next assistant message as well.
        if (result is not None and not call["client"] and call["response"] != self._response
                and call["response"] in self._client_responses):
            call["after_client"] = True
        payload: dict = {"v": 1}
        if result is not None:
            result = dict(result)
            # The tool message carries the text already; store it once.
            if result.get("content") == text and isinstance(text, str):
                result.pop("content")
            payload["use"] = call.get("use")
            payload["result"] = result
        elif call["client"]:
            payload["use"] = call.get("use")
        # A server call that never got its result is left out of the replay:
        # the API rejects a server_tool_use without one.
        if call.get("after_client"):
            payload["after_client"] = True
        if "output_idx" in call:
            if result is not None and not call["client"] and self._last_finished:
                payload["after"] = self._last_finished
        elif result is not None:
            self._last_finished = call_id
        item["status"] = status
        if "started_at" in item:
            item["ended_at"] = time.time()
            item["duration"] = round(item["ended_at"] - item["started_at"], 3)
        item["provider_function"] = {"name": call.get("api_name", item["name"]), "arguments": {ANTHROPIC_KEY: payload}}
        self._done(call["idx"])
        output = {"id": _new_id("fco"), "type": "function_call_output", "call_id": call_id,
                  "status": "completed", "output": [{"type": "input_text", "text": text}],
                  **({"files": files} if files else {}), **({"embeds": embeds} if embeds else {})}
        out = call.get("output_idx")
        if out is None:
            out = self._add(output)
        else:
            self.items[out] = {**output, "id": self.items[out]["id"]}
        self._done(out)

    def _inline(self, block: dict) -> None:
        name = block.get("type", "block")
        label = "Context compacted" if name == "compaction" else name
        call_id = _new_id("inl")
        idx = self._add({"id": _new_id("fc"), "type": "function_call", "call_id": call_id, "name": name,
                         "arguments": "{}", "status": "completed",
                         "provider_function": {"name": name, "arguments": {ANTHROPIC_KEY: {"v": 1, "use": block}}}})
        self._done(idx)
        out = self._add({"id": _new_id("fco"), "type": "function_call_output", "call_id": call_id,
                         "status": "completed", "output": [{"type": "input_text", "text": label}]})
        self._done(out)

    def open_client_calls(self) -> list[str]:
        return [cid for cid, c in self._calls.items() if c["client"]]

    # -- text outside content blocks ---------------------------------------
    def note(self, text: str) -> None:
        if not text:
            return
        idx = self._open_message()
        parts = self.items[idx]["content"]
        parts.append({"type": "output_text", "text": text, "annotations": []})
        self._emit({"type": "response.output_text.delta", "item_id": self.items[idx]["id"],
                    "output_index": idx, "content_index": len(parts) - 1, "delta": text})

    def finish(self, reason: str = "") -> None:
        self._close_message()
        text = f"Not completed{': ' + reason if reason else ''}"
        for call_id, call in list(self._calls.items()):
            result = {"type": "tool_result", "tool_use_id": call_id, "content": text, "is_error": True}
            self._finish_call(call_id, result if call["client"] else None, text, status="failed")
        self._blocks.clear()

    def completed(self, usage: Optional[dict] = None) -> None:
        self._emit({"type": "response.completed",
                    "response": {"id": _new_id("resp"), "output": [], "usage": usage or {}}})


def owui_messages(items: list[dict]) -> list[dict]:
    messages: list[dict] = []
    content: list[str] = []
    calls: list[dict] = []
    details: list[dict] = []
    outputs: list[dict] = []

    def flush() -> None:
        if content or calls or details:
            msg: dict = {"role": "assistant", "content": "\n".join(content)}
            if calls:
                msg["tool_calls"] = list(calls)
            if details:
                msg["reasoning_details"] = list(details)
            messages.append(msg)
        content.clear()
        calls.clear()
        details.clear()

    def flush_outputs() -> None:
        if outputs:
            flush()
            messages.extend(outputs)
            outputs.clear()

    for item in items:
        itype = item.get("type")
        if itype != "function_call_output":
            flush_outputs()
        if itype == "message":
            text = "".join(p.get("text", "") for p in item.get("content") or [] if p.get("type") == "output_text")
            if text:
                content.append(text)
        elif itype == "function_call":
            fn = item.get("provider_function") or item
            args = fn.get("arguments", "{}")
            calls.append({"id": item.get("call_id", ""), "type": "function",
                          "function": {"name": fn.get("name", ""),
                                       "arguments": args if isinstance(args, str) else json.dumps(args)}})
        elif itype == "function_call_output":
            text = "".join(p.get("text", "") for p in item.get("output") or [] if p.get("type") == "input_text")
            outputs.append({"role": "tool", "tool_call_id": item.get("call_id", ""), "content": text})
        elif itype == "reasoning":
            details.extend(d for d in item.get("reasoning_details") or [] if isinstance(d, dict))
    flush_outputs()
    flush()
    return messages


def _loads(arguments: Any) -> Any:
    if isinstance(arguments, dict):
        return arguments
    try:
        return json.loads(arguments or "{}")
    except (TypeError, ValueError):
        return {}


def _tool_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return ""


def _api_name(value: Any, fallback: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_-]", "_", str(value or "")) or fallback


def pair_tool_results(messages: list[dict]) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    waiting: list[tuple[str, str]] = []  # (id in the history, id sent) of the last assistant turn

    def answer_missing() -> list[dict]:
        blocks = [{"type": "tool_result", "tool_use_id": sent, "is_error": True,
                   "content": "No result: the tool call was interrupted."} for _, sent in waiting]
        waiting.clear()
        return blocks

    for i, msg in enumerate(messages):
        content = msg.get("content")
        blocks = content if isinstance(content, list) else []
        if msg.get("role") == "assistant":
            if waiting:
                out.append({"role": "user", "content": answer_missing()})
            for block in blocks:
                if block.get("type") != "tool_use":
                    continue
                old = block.get("id") or ""
                base = new = _api_name(old, "call")
                n = 1
                while new in seen:
                    n += 1
                    new = f"{base}_{n}"
                seen.add(new)
                block["id"] = new
                block["name"] = _api_name(block.get("name"), "unknown_tool")
                waiting.append((old, new))
        elif msg.get("role") == "user":
            kept = []
            for block in blocks:
                if block.get("type") == "tool_result":
                    match = next((w for w in waiting if w[0] == (block.get("tool_use_id") or "")), None)
                    if match is None:
                        logger.warning("Dropped a tool result without a call: %s", block.get("tool_use_id"))
                        continue
                    waiting.remove(match)
                    block["tool_use_id"] = match[1]
                kept.append(block)
            more = i + 1 < len(messages) and any(
                b.get("type") == "tool_result" for b in messages[i + 1].get("content") or [] if isinstance(b, dict))
            if waiting and not (more and messages[i + 1].get("role") == "user"):
                if isinstance(content, str):
                    kept = [{"type": "text", "text": content}] if content.strip() else []
                at = sum(b.get("type") == "tool_result" for b in kept)
                msg = {**msg, "content": kept[:at] + answer_missing() + kept[at:]}
            elif len(kept) != len(blocks):
                if not kept:
                    continue
                msg = {**msg, "content": kept}
        out.append(msg)
    if waiting:
        out.append({"role": "user", "content": answer_missing()})
    return out


def is_item_run_start(message: dict) -> bool:
    return message.get("role") == "assistant" and bool(message.get("tool_calls") or message.get("reasoning_details"))


def group_item_runs(messages: list[dict]) -> list[dict]:
    grouped: list[dict] = []
    run: Optional[list] = None
    for msg in messages:
        role = msg.get("role")
        if run is not None and role in ("assistant", "tool"):
            run.append(msg)
            continue
        run = None
        if is_item_run_start(msg):
            run = [msg]
            grouped.append({"role": "__item_run__", "messages": run})
        else:
            grouped.append(msg)
    return grouped


def open_calls_last(content: list[dict]) -> list[dict]:
    finished = {b.get("tool_use_id") for b in content}
    hosts = {(b.get("caller") or {}).get("tool_id") for b in content if b.get("type") == "tool_use"} - finished - {None}
    if not hosts:
        return content
    # Server calls the code made itself stay behind the call that runs it.
    nested = {b["id"] for b in content if b.get("id") and (b.get("caller") or {}).get("tool_id") in hosts}

    def rank(block: dict) -> int:
        if block.get("type") == "tool_use":
            return 2
        is_open = block.get("type") == "server_tool_use" and block.get("id") not in finished
        return int(is_open or block.get("id", block.get("tool_use_id")) in nested)

    return sorted(content, key=rank)


def rebuild_run(messages: list[dict]) -> list[dict]:
    out: list[dict] = []
    current: Optional[list] = None
    results: list[dict] = []
    carry: list[dict] = []
    payloads: dict[str, Optional[dict]] = {}
    dropped: set[str] = set()
    kept: set = set()
    unanswered = {m["tool_call_id"] for m in messages if m.get("role") == "tool" and m.get("tool_call_id")}
    late: dict[str, list] = {}  # results that arrived after another call's (ItemStream._open_output)

    def close() -> None:
        nonlocal current, results
        if current:
            out.append({"role": "assistant", "content": open_calls_last(current)})
        if results:
            out.append({"role": "user", "content": results})
        current, results = None, []

    for msg in messages:
        role = msg.get("role")
        if role == "assistant":
            if results:
                close()
            if current is None:
                current, carry = list(carry), []
            for detail in msg.get("reasoning_details") or []:
                if isinstance(detail, dict) and detail.get("format") == DETAIL_FORMAT and isinstance(detail.get("block"), dict):
                    if detail["block"].get("type") in REASONING_BLOCKS:
                        current.append(detail["block"])
            text = msg.get("content")
            if isinstance(text, str) and text.strip():
                current.append({"type": "text", "text": text})
            for call in msg.get("tool_calls") or []:
                fn = call.get("function") or {}
                args = _loads(fn.get("arguments"))
                payload = args.get(ANTHROPIC_KEY) if isinstance(args, dict) else None
                if isinstance(payload, dict):
                    use = payload.get("use")
                    result = without_file_refs(payload.get("result"))
                    if not _is_call_block(use) or (result and not _is_result_block(result)):
                        use = None
                    elif _is_result_block(use):
                        use = without_file_refs(use)
                    host = (use.get("caller") or {}).get("tool_id") if isinstance(use, dict) else None
                    if not use or (host and host not in kept):
                        # A server call that never got its result is left out (the
                        # API rejects it unpaired), and so are the calls its code made.
                        dropped.add(call.get("id", ""))
                        continue
                    if result and payload.get("after") in unanswered:
                        late.setdefault(payload["after"], []).append(result)
                        result = None
                    payloads[call.get("id", "")] = {**payload, "use": use, "result": result}
                    kept.add(use.get("id"))
                    current.append(use)
                else:
                    payloads[call.get("id", "")] = None
                    current.append({"type": "tool_use", "id": call.get("id", ""), "name": fn.get("name", ""),
                                    "input": args if isinstance(args, dict) else {}})
        elif role == "tool":
            call_id = msg.get("tool_call_id", "")
            unanswered.discard(call_id)
            if call_id in dropped:
                continue
            payload = payloads.get(call_id)
            use = (payload or {}).get("use") or {}
            if payload is None or use.get("type") == "tool_use":
                result = dict((payload or {}).get("result") or {"type": "tool_result", "tool_use_id": call_id})
                if "content" not in result:
                    result["content"] = _tool_text(msg.get("content"))
                results.append(result)
            elif payload.get("result") and use:
                if payload.get("after_client"):
                    carry.append(payload["result"])
                elif current is not None:
                    current.append(payload["result"])
            # After a client call's result comes the next response, so the next assistant message.
            client = payload is None or use.get("type") == "tool_use" or payload.get("after_client")
            (carry if client or current is None else current).extend(late.pop(call_id, []))
    close()
    if carry:
        out.append({"role": "assistant", "content": carry})
    return _clone(out)
# END GENERATED SECTION: anthropic_pipe.shared.output_items

# BEGIN GENERATED SECTION: anthropic_pipe.shared.threads
MESSAGE_THREADS_BETA = "message-threads-2026-08-12"


def _without_cache_control(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _without_cache_control(v) for k, v in value.items() if k != "cache_control"}
    if isinstance(value, list):
        return [_without_cache_control(v) for v in value]
    return value


def _fingerprint(messages: list) -> list[str]:
    return [
        json.dumps(_without_cache_control(m), sort_keys=True, default=str, ensure_ascii=False)
        for m in messages
    ]


class MessageThread:
    def __init__(self) -> None:
        self.enabled = True
        self.threaded = False  # was the request built last sent with `thread`?
        self._previous_id: Optional[str] = None
        self._stored: list[str] = []  # fingerprints of the messages the API holds
        self._pending: list[str] = []

    @staticmethod
    def supports(payload: dict) -> bool:
        return "context_management" not in payload and "context_management" not in (
            payload.get("extra_body") or {}
        )

    def request(self, payload: dict) -> dict:
        self.threaded = False
        if not self.enabled or not self.supports(payload):
            return payload
        messages = payload.get("messages") or []
        fingerprints = _fingerprint(messages)
        stored = len(self._stored)
        continues = (
            self._previous_id is not None
            and len(messages) > stored
            and fingerprints[:stored] == self._stored
            # the message right after the stored ones is the previous response
            and messages[stored].get("role") == "assistant"
        )
        if continues:
            request = {k: v for k, v in payload.items() if k not in ("system", "tools")}
            request["messages"] = self._cached_tail(messages, stored + 1)
            thread = {"type": "continue", "previous_message_id": self._previous_id}
        else:
            request = dict(payload)
            thread = {"type": "create"}
        betas = list(payload.get("betas") or [])
        if MESSAGE_THREADS_BETA not in betas:
            betas.append(MESSAGE_THREADS_BETA)
        request["betas"] = betas
        # extra_body rather than a keyword: `thread` only exists from SDK 2.2.
        request["extra_body"] = {**(payload.get("extra_body") or {}), "thread": thread}
        self._pending = fingerprints
        self.threaded = True
        return request

    @staticmethod
    def _cached_tail(messages: list, start: int) -> list:
        new = messages[start:]
        marker = next(
            (
                b["cache_control"]
                for m in reversed(messages)
                if isinstance(m.get("content"), list)
                for b in m["content"]
                if isinstance(b, dict) and b.get("cache_control")
            ),
            None,
        )
        has_marker = any(
            isinstance(b, dict) and b.get("cache_control")
            for m in new
            if isinstance(m.get("content"), list)
            for b in m["content"]
        )
        if marker is None or has_marker or not new or not isinstance(new[-1].get("content"), list):
            return new
        # Calls made from code execution: neither the call nor its result takes a marker
        # (400 "called by code execution cannot have cache_control").
        from_code = {
            b.get("id")
            for m in messages
            if isinstance(m.get("content"), list)
            for b in m["content"]
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("caller")
        }
        content = list(new[-1]["content"])
        for i in range(len(content) - 1, -1, -1):
            block = content[i]
            if (
                isinstance(block, dict)
                and block.get("type") not in ("thinking", "redacted_thinking")
                and not block.get("caller")
                and block.get("tool_use_id") not in from_code
            ):
                content[i] = {**block, "cache_control": dict(marker)}
                return [*new[:-1], {**new[-1], "content": content}]
        return new

    def responded(self, message: Any) -> None:
        if not self.threaded:
            return
        usage = getattr(message, "usage", None)
        fallback = any(
            getattr(i, "type", None) == "fallback_message"
            for i in (getattr(usage, "iterations", None) or [])
        )
        stop_reason = getattr(message, "stop_reason", None)
        message_id = getattr(message, "id", None)
        # Not stored by the API: a fallback model's answer, a refusal, a cut-off stream.
        if fallback or not message_id or stop_reason in (None, "refusal", "max_tokens"):
            self._previous_id = None
            self._stored = []
            return
        self._previous_id = message_id
        self._stored = self._pending

    def disable(self) -> None:
        self.enabled = False
        self.threaded = False
        self._previous_id = None
        self._stored = []
# END GENERATED SECTION: anthropic_pipe.shared.threads

class Pipe:
    API_VERSION = "2026-10-21"  # also the default of anthropic SDK 2.x
    _DEFAULT_API_BASE = "https://api.anthropic.com"

    # Capability overrides for fields NOT available from the /v1/models API.
    # The API now provides: max_tokens, max_input_tokens, capabilities (thinking, effort, vision, etc.)
    # These overrides only contain flags that must be derived from model identity.
    # Static max-output-token fallbacks, used ONLY when the /v1/models API does not
    # report max_tokens (custom/Azure endpoints, ENABLED_MODELS manual ids). The
    # live API value always wins for direct Anthropic. Keyed by base (suffix-stripped) id.
    MODEL_MAX_TOKENS_FALLBACK = {
        "claude-opus-5-6": 128000,
        "claude-sonnet-5-6": 128000,
        "claude-opus-5-5": 128000,
        "claude-sonnet-5-5": 128000,
        "claude-opus-5": 128000,
        "claude-opus-4-8": 128000,
        "claude-opus-4-7": 128000,
        "claude-opus-4-6": 128000,
        "claude-opus-4-5": 64000,
        "claude-sonnet-5": 128000,
        "claude-sonnet-4-6": 128000,
        "claude-fable-5": 128000,
        "claude-mythos-5": 128000,
        "claude-fable-5-1": 128000,
        "claude-mythos-5-1": 128000,
        "claude-fable-5-2": 128000,
        "claude-mythos-5-2": 128000,
        "claude-haiku-5-5": 128000,
        "claude-haiku-4-5": 64000,
    }

    # Static context-window fallbacks for the 1M-context models, used ONLY when
    # /v1/models does not report max_input_tokens (custom/Azure endpoints,
    # ENABLED_MODELS manual ids). The live API value always wins; the generic
    # default stays 200k.
    # The 1M window is generally available on the current models and billed at
    # the 200k rate, so no beta header gates it any more. Values mirror
    # max_input_tokens as reported by /v1/models (verified 2026-08-10); Haiku 4.5
    # and Opus 4.5 are the 200k exceptions and stay on the generic default.
    MODEL_CONTEXT_LENGTH_FALLBACK = {
        "claude-opus-5-6": 1000000,
        "claude-sonnet-5-6": 1000000,
        "claude-opus-5-5": 1000000,
        "claude-sonnet-5-5": 1000000,
        "claude-opus-5": 1000000,
        "claude-sonnet-5": 1000000,
        "claude-fable-5": 1000000,
        "claude-mythos-5": 1000000,
        "claude-fable-5-1": 1000000,
        "claude-mythos-5-1": 1000000,
        "claude-fable-5-2": 1000000,
        "claude-mythos-5-2": 1000000,
        "claude-opus-4-8": 1000000,
        "claude-opus-4-7": 1000000,
        "claude-opus-4-6": 1000000,
        "claude-sonnet-4-6": 1000000,
        "claude-haiku-5-5": 1000000,
    }

    # Identity-keyed capability fixups, applied on top of whatever /v1/models
    # reports (and on top of the static defaults when it reports nothing).
    #
    # `supports_adaptive_thinking` is listed here even though the API does
    # advertise it: get_model_info's static fallback has to default it to False,
    # and endpoints that serve no capability metadata (Azure and other proxies,
    # or ids named manually via ENABLED_MODELS) never overwrite that. The pipe
    # then sends explicit `budget_tokens` thinking to a model that wants
    # `thinking:{"type":"adaptive"}` -- which the API rejects. Pinning it per identity makes those endpoints
    # behave like the direct one.
    #
    # `prefix_check_enforced`: the model always answers a changed prefix in
    # front of replayed thinking with a 400, on every account. The payload then
    # carries block_binding drop_block from the start (request/payload.py).
    #
    # `thinking_always_on`: thinking cannot be disabled, and the thinking toggle
    # maps "off" to effort low. `thinking_cannot_be_off` (Fable/Mythos 5 and
    # 5.1) is the same API behaviour without that mapping: chats on them have
    # always followed EFFORT, only background tasks (shared/tasks.py) use it.
    MODEL_CAPABILITY_OVERRIDES = {
        # Opus 5.6 / Sonnet 5.6 (2026-12-21). No supports_fast_mode on Opus 5.6:
        # speed "fast" exists on Google Cloud only, the Claude API returns a 400.
        "claude-opus-5-6": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            "thinking_always_on": True,
            "supports_forced_tool_choice": False,
            "prefix_check_enforced": True,
        },
        "claude-sonnet-5-6": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            "thinking_always_on": True,
            "supports_forced_tool_choice": False,
            "prefix_check_enforced": True,
        },
        # Fable 5.2 / Mythos 5.2 (2026-11-09): adaptive thinking always on,
        # no forced tool_choice, all five effort levels, fast mode GA (no beta
        # header). Mythos mirrors Fable (see the parity note below).
        "claude-fable-5-2": {
            "supports_dynamic_filtering": True,
            "supports_fast_mode": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            "thinking_always_on": True,
            "supports_forced_tool_choice": False,
            "prefix_check_enforced": True,
        },
        "claude-mythos-5-2": {
            "supports_dynamic_filtering": True,
            "supports_fast_mode": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            "thinking_always_on": True,
            "supports_forced_tool_choice": False,
            "prefix_check_enforced": True,
        },
        # Fable 5.1 / Mythos 5.1 reject tool_choice "tool" and "any" with a 400
        # (auto/none unchanged). /v1/models does not report that, so it is
        # pinned by identity; Mythos mirrors Fable (see the parity note below),
        # except that only Mythos 5.1 always enforces the prefix check.
        "claude-fable-5-1": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "supports_forced_tool_choice": False,
            "thinking_cannot_be_off": True,
        },
        "claude-mythos-5-1": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "supports_forced_tool_choice": False,
            "thinking_cannot_be_off": True,
            "prefix_check_enforced": True,
        },
         "claude-fable-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "thinking_cannot_be_off": True,
        },
         # Deliberately identical to claude-fable-5, its sibling: no account we
         # can query is entitled to Mythos, so its capabilities cannot be read
         # off /v1/models. Keep the two in lockstep rather than guessing
         # separately (locked in by a parity test).
         "claude-mythos-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "thinking_cannot_be_off": True,
        },
        # No capability fixups of their own, but they still need the structured
        # outputs pin: task requests fire on a freshly loaded Pipe whose API
        # capability cache is still empty, and Haiku 4.5 is a selectable
        # MEMORY_REVIEW_MODEL. Both report structured_outputs support and
        # no adaptive thinking (verified 2026-08-10).
        "claude-haiku-4-5": {
            "supports_structured_outputs": True,
        },
        "claude-opus-4-5": {
            "supports_structured_outputs": True,
        },
        "claude-opus-5-5": {
            "supports_dynamic_filtering": True,
            "supports_fast_mode": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            # Adaptive thinking is always on: thinking:{"type":"disabled"} and
            # {"type":"enabled"} both 400. Effort is the only control.
            "thinking_always_on": True,
            # tool_choice "tool" / "any" 400 on this model; only auto / none.
            "supports_forced_tool_choice": False,
        },
        "claude-opus-5": {
            "supports_dynamic_filtering": True,
            "supports_fast_mode": True,
            # Fast mode still a research preview here (GA only on Opus 5.5).
            "fast_mode_beta": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            # Opus 5 runs with thinking ON unless thinking:{"type":"disabled"}
            # is sent explicitly. Disabling is rejected at effort xhigh/max.
            "thinking_on_by_default": True,
        },
        "claude-sonnet-5-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            "thinking_on_by_default": True,
            # thinking:{"type":"disabled"} 400s; the lowest setting is
            # between_tools (no up-front thinking, effort low..high only).
            "thinking_off_type": "between_tools",
            # tool_choice "tool" / "any" 400 on this model; only auto / none.
            "supports_forced_tool_choice": False,
        },
        "claude-sonnet-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "thinking_on_by_default": True,
        },
        "claude-haiku-5-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_thinking": True,
            "supports_adaptive_thinking": True,
            "supports_effort": True,
            "supports_effort_xhigh": True,
            "supports_effort_max": True,
            "supports_structured_outputs": True,
            # Thinks unless thinking:{"type":"disabled"} is sent; disabling is
            # rejected at effort xhigh/max (same rule as Opus 5).
            "thinking_on_by_default": True,
            # No server-side fallback: "default" stays declined and a pinned
            # fallback model 400s.
            "supports_refusal_fallback": False,
        },
        "claude-opus-4-8": {
            "supports_dynamic_filtering": True,
            # Fast mode deprecated 2026-10-30, removed 2026-11-30: speed:"fast"
            # then returns an error. Not offered any more; use Opus 5.5.
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
        "claude-opus-4-7": {
            "supports_dynamic_filtering": True,
            # Fast mode removed for Opus 4.7 (2026-07-24): speed:"fast" now
            # returns an error instead of falling back to standard speed.
            # Use Opus 5.5 or Opus 5 for fast mode.
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
        "claude-opus-4-6": {
            "supports_dynamic_filtering": True,
            # Fast mode removed for Opus 4.6 (2026-06-29): speed:"fast" is now a
            # silent no-op billed at standard rate. Don't send it. Use Opus 4.8.
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
        "claude-sonnet-4-6": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
    }

    # Cached model capabilities from API (populated by get_anthropic_models)
    _api_capabilities_cache: Dict[str, dict] = {}
    _api_capabilities_cache_ts: float = 0.0
    # Fingerprint of the connection settings the cached model list was fetched
    # with. A changed key, base URL, workspace or allow-list must invalidate the
    # cache immediately -- otherwise pointing the pipe at a different endpoint
    # keeps serving the previous endpoint's models until the TTL expires.
    _api_capabilities_cache_sig: str = ""
    # A failed load at the start of a request is not repeated with every message.
    _capabilities_failed_ts: float = 0.0
    CAPABILITIES_RETRY_SECONDS = 600
    CAPABILITIES_TIMEOUT_SECONDS = 10

    TOOL_CALL_TIMEOUT = 120  # Default; overridden by valve TOOL_CALL_TIMEOUT

    # =========================================================================
    # MODEL INFO & INITIALIZATION
    # =========================================================================



    class Valves(BaseModel):
        ANTHROPIC_API_KEY: EncryptedStr = Field(
            default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", "Your API Key Here"),
            description="Anthropic API key. Defaults to the ANTHROPIC_API_KEY environment variable when set. "
            "Stored encrypted when WEBUI_SECRET_KEY is set.",
        )
        ANTHROPIC_BASE_URL: str = Field(
            default="https://api.anthropic.com",
            description="Custom base URL for the Anthropic API (e.g. a proxy, Azure, or an "
            "aws-external-anthropic 'Claude on AWS' endpoint).",
        )
        ENABLED_MODELS: str = Field(
            default="",
            description="Comma-separated model ids to expose (e.g. 'claude-opus-4-8,claude-sonnet-5'). "
            "Bypasses /v1/models auto-discovery — required for endpoints without it (Azure, some proxies). "
            "Empty = auto-discover from the API.",
        )
        MODEL_FILTER: str = Field(
            default="",
            description="Comma-separated model ids that appear in the model list. Entries with `*`, `?` or `[` are "
            "patterns (e.g. `claude-opus-*`); `!` hides matches (e.g. `!claude-*-4-*`). Only `!` entries = all "
            "models except those. Applies to ENABLED_MODELS too. OpenWebUI no longer knows hidden models: an old chat "
            "on one continues with another model without a notice. Empty = all.",
        )
        NEWEST_MODELS: bool = Field(
            default=False,
            description="Adds one entry per model family to the model list, e.g. 'Claude Opus (newest)', that always "
            "runs the newest Opus / Sonnet / Haiku / Fable model, so icon, access and list position are set up once. "
            "Behaviour and price can change whenever Anthropic releases a model. MODEL_FILTER `*-newest` shows only "
            "these entries.",
        )
        ANTHROPIC_WORKSPACE_ID: str = Field(
            default="",
            description="AWS 'Claude on AWS' workspace id. When set, sent as the 'anthropic-workspace-id' "
            "header on every request. Required when ANTHROPIC_BASE_URL points at an aws-external-anthropic endpoint.",
        )
        LEGACY_CHAT_MIGRATION: Literal["off", "dry-run", "on"] = Field(
            default="dry-run",
            description="One-time upgrade of chats written before pipe 0.11 to OpenWebUI output items. "
            "dry-run: count what would change, on: convert, off: skip. Each runs once; the report "
            "(`anthropic_pipe_legacy_migration_*.json` in OpenWebUI's data dir) is the marker, delete it to "
            "run again. A turn is converted when the model gets the same messages afterwards; turns that "
            "carried the cache-diagnostics block or adjacent text blocks miss the prompt cache once.",
        )
        ENABLE_FAST_MODE: bool = Field(
            default=False,
            description="Enable Fast Mode (Fable 5.2, Opus 5.5 / 5). Up to 2.5x faster output at higher costs",
        )
        ENABLE_MESSAGE_THREADS: bool = Field(
            default=False,
            description="Message threads (beta): inside a tool loop, send only the new tool results instead of the whole conversation on every request. Smaller requests and a faster first token in long tool loops. Anthropic keeps the conversation in memory for up to 1 hour (not eligible for zero data retention). Not used together with compaction; falls back to full requests on any thread error.",
        )
        REFUSAL_FALLBACK: Literal[
            "off",
            "default",
            "claude-opus-5-5",
            "claude-opus-5",
            "claude-opus-4-8",
            "claude-sonnet-5-5",
            "claude-sonnet-5",
            "claude-haiku-4-5",
        ] = Field(
            default="off",
            description=(
                "Retry server-side on another model when the safety classifier refuses a "
                "request, instead of returning the refusal. 'default' lets Anthropic pick the "
                "recommended model per refusal category; picking a model pins that one. "
                "Claude API only — ignored on Bedrock / Vertex / Foundry endpoints and "
                "for Haiku 5.5, which has no server-side fallback. A pinned model that Anthropic "
                "does not permit for the chat model counts as 'default'."
            ),
        )
        ENABLE_INTERLEAVED_THINKING: bool = Field(
            default=True,
            description="Claude can generate thinking blocks between tool calls instead of only at the end.",
        )
        WEB_SEARCH: bool = Field(
            default=True,
            description=(
                "Anthropic web search replaces OpenWebUI's search_web / fetch_url. "
                "A model whose Web Search builtin tool is switched off cannot search, even with this on. "
                "The Web Search button forces a search for that message while thinking is off; with thinking on, or on models that reject a forced tool (e.g. Opus 5.6, Sonnet 5.6), Claude decides itself."
            ),
        )
        CODE_EXECUTION: bool = Field(
            default=True,
            description=(
                "The Code Interpreter button turns on Anthropic code execution instead of OpenWebUI's execute_code. "
                "A model whose Code Interpreter builtin tool is switched off gets neither."
            ),
        )
        WEB_FETCH: bool = Field(
            default=True,
            description="Allows Claude to fetch and analyze content from URLs.",
        )
        MAX_TOOL_CALLS: int = Field(
            default=15,
            ge=1,
            le=9999,
            description="Maximum number of tool execution loops allowed per request.",
        )
        MAX_RETRIES: int = Field(
            default=3,
            ge=0,
            le=50,
            json_schema_extra={"input": {"type": "range"}},
            description="Maximum number of retries for failed requests (due to rate limiting, transient errors or connection issues)",
        )
        CACHE_CONTROL: Literal[
            "cache disabled",
            "cache tools array only",
            "cache tools array and system prompt",
            "cache tools array, system prompt and messages",
        ] = Field(
            default="cache tools array, system prompt and messages",
            description="Cache control scope for prompts",
        )
        CACHE_TTL: Literal["5 minutes", "1 hour"] = Field(
            default="5 minutes",
            description="How long should a cache be kept? 1 hour has increased costs",
        )
        CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT: Literal["same as CACHE_TTL", "5 minutes", "1 hour"] = Field(
            default="same as CACHE_TTL",
            description=(
                "Separate cache lifetime for the tools array and system prompt. These "
                "rarely change between turns, so a 1 hour TTL usually pays off there even "
                "when messages stay at 5 minutes. Cache writes cost 1.25x at 5 minutes and "
                "2x at 1 hour, so 1 hour needs ~3 reads to break even instead of 2."
            ),
        )
        MEMORY_REVIEW_MODEL: Literal[
            "claude-haiku-4-5",
            "claude-haiku-5-5",
            "claude-sonnet-5",
            "claude-sonnet-5-5",
            "claude-sonnet-5-6",
            "claude-opus-4-8",
            "claude-opus-5",
            "claude-opus-5-5",
            "claude-opus-5-6",
            "same as chat model",
        ] = Field(
            default="claude-haiku-5-5",
            description=(
                "Model used for OpenWebUI's background memory review "
                "(ENABLE_MEMORY_BACKGROUND_REVIEW). OpenWebUI runs that review on the "
                "chat model, which means Opus prices for a bookkeeping job. The task is "
                "'read a transcript, emit a small JSON patch' — Haiku handles it. "
                "Set 'same as chat model' to keep OpenWebUI's own behaviour."
            ),
        )
        WEB_SEARCH_USER_CITY: str = Field(
            default="",
            description="User's city for web search.",
        )
        WEB_SEARCH_USER_REGION: str = Field(
            default="",
            description="User's region/state for web search",
        )
        WEB_SEARCH_USER_COUNTRY: str = Field(
            default="",
            description="User's country code for web search",
        )
        WEB_SEARCH_USER_TIMEZONE: str = Field(
            default="",
            description="User's timezone for web search.",
        )
        ENABLE_PROGRAMMATIC_TOOL_CALLING: bool = Field(
            default=False,
            description="Claude can call tools from within code execution, more latency but more efficient on long running tasks with many tool calls.",
        )
        ENABLE_BASH_TOOL: bool = Field(
            default=False,
            description="EXPERIMENTAL: Enable Claude's native bash tool (bash_20250124) in OpenTerminal",
        )
        BASH_TOOL_TIMEOUT: int = Field(
            default=120,
            ge=5,
            le=900,
            description="Max seconds to wait for an Open Terminal bash command to finish before returning the partial output. Open Terminal's run_command is async — the pipe polls get_process_status until completion or this timeout. In a saved chat on OpenWebUI 0.14+ at most 300: a command still running then goes to the background, and OpenWebUI starts a new reply with its result.",
        )
        ENABLE_TEXT_EDITOR_TOOL: bool = Field(
            default=False,
            description="EXPERIMENTAL: Use Claude's native text editor tool (text_editor_20250728 / str_replace_based_edit_tool) in OpenTerminal",
        )
        TEXT_EDITOR_MAX_CHARACTERS: int = Field(
            default=10000,
            ge=1000,
            le=200000,
            description="Max characters returned by text_editor `view` command before truncation (Anthropic-side truncation via `max_characters`).",
        )
        DATA_RESIDENCY: Literal["global", "us"] = Field(
            default="global",
            description='Data residency for API requests. "us" has 1.1x the Token Cost.',
        )
        REQUEST_TIMEOUT: int = Field(
            default=300,
            ge=30,
            le=9999,
            description="Request timeout in seconds for Anthropic API calls.",
        )
        TOOL_CALL_TIMEOUT: int = Field(
            default=30,
            ge=10,
            le=9999,
            description="Timeout in seconds for individual tool call execution. Does not apply to OpenWebUI's ask_user, delegate_task and run_program, which end by themselves. Open Terminal's run_command and get_process_status get at least their own wait (300 seconds if none is given) plus 15 seconds.",
        )
        ENABLE_CACHE_DIAGNOSTICS: bool = Field(
            default=False,
            description="Enable Cache Diagnostics. For debugging and development only"
        )
        MODEL_CACHE_TTL_MINUTES: int = Field(
            default=1440,
            ge=0,
            le=43200,
            description="How long the discovered model list and its capabilities are "
            "cached, in minutes (default 1440 = 24h). Set to 0 to re-fetch on every "
            "model list render — useful right after Anthropic ships a new model. "
            "Changing the API key, base URL, workspace or ENABLED_MODELS always "
            "refreshes immediately, regardless of this setting.",
        )
        MODEL_PRICING_OVERRIDES: str = Field(
            default="",
            description="JSON patch for the built-in price table used by the SHOW_COST estimate, in USD per "
            "million tokens, keyed by model id. Keys: input, output, cache_write_5m, cache_write_1h, "
            "cache_read, fast_input, fast_output; omitted cache rates derive from `input` at Anthropic's "
            "standard multipliers (1.25x / 2x / 0.1x). Prompt-length pricing (Haiku 5.5): "
            "long_context_threshold plus long_input / long_output (`long_cache_*` optional), applied to every "
            "API call whose prompt exceeds the threshold. Example: "
            '{"claude-sonnet-5": {"input": 3, "output": 15}, "my-proxy-model": {"input": 1, "output": 5}}. '
            "Anthropic does not publish prices through the API, so this is how to track price changes "
            "or a negotiated rate without waiting for a pipe release.",
        )

    class UserValves(BaseModel):
        ANTHROPIC_API_KEY: EncryptedStr = Field(
            default="",
            description="Overrides the admin-configured API key. "
            "Stored encrypted when WEBUI_SECRET_KEY is set.",
        )
        ENABLE_THINKING: bool = Field(
            default=False,
            description="Enable Extended Thinking",
        )
        THINKING_BUDGET_TOKENS: int = Field(
            default=8192,
            ge=1024,
            le=64000,
            # Slider on OpenWebUI >= 0.12.5; older versions show a number box.
            json_schema_extra={"input": {"type": "range", "step": 1024}},
            description="Thinking budget tokens. Only used by models without adaptive thinking (Haiku 4.5, Opus 4.5); newer models follow EFFORT.",
        )
        THINKING_DISPLAY: Literal["summarized", "omitted", "updates", "titles"] = Field(
            default="omitted",
            description="'summarized' returns summarized thinking, 'omitted' hides thinking in favor of faster time-to-first-text, 'updates' (beta) hides reasoning but shows the short progress updates Fable 5 / 5.1, Opus 5.5 / 5.6 and Sonnet 5.5 / 5.6 write before each tool call, 'titles' (beta) shows a short title per thinking step in the status line while Claude thinks (not for HIPAA-enabled organizations). On Opus 5.6 and Sonnet 5.6 a summary only arrives once the thinking is over; 'titles' is the live view there.",
        )
        EFFORT: Literal["low", "medium", "high", "xhigh", "max"] = Field(
            default="high",
            description="Effort level for this user's requests. Also controllable via OpenWebUI's reasoning_effort parameter. Models that always think (Opus 5.5 / 5.6, Sonnet 5.6, Fable 5.2) run at 'low' while thinking is off.",
        )
        USE_PDF_NATIVE_UPLOAD: bool = Field(
            default=True,
            description="Upload PDFs as native base64 documents instead of RAG text extraction. Only applies to 'Use Full Document' mode.",
        )
        HIDE_BLOCKS: List[str] = Field(
            default=[],
            json_schema_extra={
                "input": {
                    "type": "multiselect",
                    "options": [
                        "web_search",
                        "web_fetch",
                        "tool_search",
                        "advisor",
                        "code_execution",
                        "compaction",
                    ],
                }
            },
            description=(
                "Content block types to hide from your chat. A hidden block's "
                "collapsible is not rendered at all — its progress is reported by "
                "the status line instead. The block is still replayed to the API, "
                "so hiding it does not change the model's view of the conversation."
            ),
        )

        @field_validator("HIDE_BLOCKS", mode="before")
        @classmethod
        def _coerce_hide_blocks(cls, v):
            """Accept the pre-v0.9.25 comma-separated string form.

            HIDE_BLOCKS used to be a `str`. Existing users have one stored, and
            OpenWebUI validates the whole UserValves model on every save — so
            without this, a saved `""` makes *every* valve update fail with a
            400 until the user manually clears the field.
            """
            if isinstance(v, str):
                return [part.strip() for part in v.split(",") if part.strip()]
            return v
        SHOW_TOKEN_COUNT: Literal["Off", "On", "With Cache"] = Field(
            default="Off",
            description="Show context window progress after each response. 'With Cache' also shows cache read/write tokens.",
        )
        SHOW_COST: bool = Field(
            default=True,
            description="Report the estimated USD cost of the turn as `cost_usd` plus a per-component "
            "`cost_breakdown_usd` (input, output, cache writes/reads, web search) in the message usage "
            "(visible in the message info tooltip and persisted for analytics) and, when SHOW_TOKEN_COUNT "
            "is on, in the status line. Based on Anthropic list prices for the model, including cache "
            "writes/reads, fast mode, US data residency and web searches; negotiated or third-party-proxy "
            "rates are not known to the pipe unless the admin sets MODEL_PRICING_OVERRIDES.",
        )
        WEB_SEARCH_MAX_USES: int = Field(
            default=5,
            ge=1,
            le=20,
            json_schema_extra={"input": {"type": "range"}},
            description="Maximum number of web searches",
        )
        WEB_FETCH_MAX_USES: int = Field(
            default=5,
            ge=1,
            le=20,
            json_schema_extra={"input": {"type": "range"}},
            description="Maximum number of web fetch requests per conversation turn",
        )
        WEB_SEARCH_USER_CITY: str = Field(
            default="",
            description="User's city for web search.",
        )
        WEB_SEARCH_USER_REGION: str = Field(
            default="",
            description="User's region/state for web search",
        )
        WEB_SEARCH_USER_COUNTRY: str = Field(
            default="",
            description="User's country code for web search",
        )
        WEB_SEARCH_USER_TIMEZONE: str = Field(
            default="",
            description="User's timezone for web search.",
        )
        ENABLE_DYNAMIC_FILTERING: bool = Field(
            default=False,
            description="Use dynamic filtering for web search/fetch. Trades speed (~60s vs ~7s) for context efficiency.",
        )
        ENABLE_TOOL_SEARCH: bool = Field(
            default=True,
            description="Enables a tool to search for tools before use. Trades latency for token efficiency. Wins over OpenWebUI's own Tool Search (Admin > Interface): the tools OpenWebUI holds back go out with Claude's native deferred loading and its search_tools / call_tool are dropped. Off: OpenWebUI's Tool Search runs unchanged if it is on, otherwise no tool search at all.",
        )
        TOOL_SEARCH_TYPE: Literal["regex", "bm25"] = Field(
            default="bm25",
            description="Type of tool search: 'regex' for pattern matching or 'bm25' for natural language search.",
        )
        TOOL_SEARCH_MAX_DESCRIPTION_LENGTH: int = Field(
            default=100,
            ge=10,
            le=10000,
            description="Tools with longer JSON definitions characters will be deferred.",
        )
        TOOL_SEARCH_EXCLUDE_TOOLS: List[str] = Field(
            default=list(DEFAULT_TOOL_SEARCH_EXCLUDE_TOOLS),
            json_schema_extra={
                "input": {
                    "type": "multiselect",
                    "options": ANTHROPIC_SERVER_TOOL_NAMES + OPENWEBUI_BUILTIN_TOOL_NAMES,
                }
            },
            description="Excluded Tools are always loaded. Anthropic tools and OpenWebUI-native tools (builtin + Open Terminal) are excluded by default.",
        )
        # Advisor tool (advisor-tool-2026-03-01) — per-user
        ENABLE_ADVISOR_TOOL: bool = Field(
            default=False,
            description="Enable the Advisor tool. A faster executor model consults a stronger advisor model mid-generation for strategic guidance.",
        )
        ADVISOR_MODEL: Literal[
            "claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8", "claude-opus-5", "claude-opus-5-5", "claude-opus-5-6",
            "claude-sonnet-4-6", "claude-sonnet-5", "claude-sonnet-5-5", "claude-sonnet-5-6", "claude-haiku-5-5",
            "claude-fable-5", "claude-mythos-5", "claude-fable-5-1", "claude-mythos-5-1",
            "claude-fable-5-2", "claude-mythos-5-2",
        ] = Field(
            default="claude-opus-5",
            description="Advisor model ID. The advisor must be at least as capable as the chat model; an invalid pair falls back to the strongest valid advisor. Fable 5.2 can advise every model.",
        )
        ADVISOR_MAX_USES: int = Field(
            default=0,
            ge=0,
            le=100,
            json_schema_extra={"input": {"type": "range"}},
            description="Max advisor calls per request (0 = unlimited).",
        )
        ADVISOR_CACHING: Literal["off", "5m", "1h"] = Field(
            default="off",
            description="Enable prompt caching for the advisor's own transcript across calls within a conversation.",
        )
        # Files API and Skills Settings
        USE_FILES_API: bool = Field(
            default=False,
            description="Upload every attached file to Anthropic's Files API for code execution access. Claude then reads it there: its text is no longer sent. Overrides native PDF upload. Required for Anthropic API Skills to access attached files; can also be forced by the Files API Toggle or Companion Filter metadata.",
        )
        SKILLS: List[str] = Field(
            default=[],
            description="Anthropic API Skills to use (e.g., 'pptx', 'xlsx', 'docx', 'pdf' or custom skill IDs). These are not OpenWebUI Skills. Skills require Anthropic code_execution; attached files require USE_FILES_API or the Files API Toggle / Companion Filter.",
        )
        ENABLE_COMPACTION: bool = Field(
            default=False,
            description="Enable automatic context compaction. When input tokens exceed the trigger threshold, the API summarizes older conversation context to save tokens. If OpenWebUI's own Context Compaction (Admin > Interface) is enabled, it runs first and wins: the pipe detects its summary and does not compact a second time. Turn one of the two off; both at once is wasted work.",
        )
        COMPACTION_TRIGGER_TOKENS: int = Field(
            default=50000,
            ge=50000,
            le=1000000,
            description="Token count that triggers compaction. Must be at least 50,000.",
        )
        COMPACTION_INSTRUCTIONS: str = Field(
            default="",
            description="Custom summarization instructions for compaction. Replaces the default prompt entirely when set.",
        )
        TOOL_RESULT_MAX_TOKENS: int = Field(
            default=50000,
            ge=0,
            description="Backstop against runaway non-image client tool results: text tool output "
            "estimated over this many tokens (len//4) is truncated with a note. 0 disables the guard. "
            "Image blocks (converted from data:image;base64 tool output) are exempt. "
            "OpenWebUI 0.14 cuts tool results at 100,000 characters before this (TOOL_OUTPUT_MAX_CHARS).",
        )

    def __init__(self):
        """Initialize pipe identity, valves, and per-instance caches."""
        self.type = "manifold"
        self.id = "anthropic"
        self.valves = self.Valves()
        self.logger = logger
        self._validated_skills_cache: Dict[str, Dict[str, Optional[Dict[str, Any]]]] = (
            {}
        )
        # Per-chat_id cache of last request's messages[] signature list,
        # used by _log_message_hash_diff to identify byte-drift between turns
        # that invalidates the Anthropic prompt cache.
        self._cache_diff_state: Dict[str, List[Tuple[str, str, str]]] = {}
        # Per-chat_id cache of the last Anthropic response id. Used by the cache
        # diagnostics beta (`cache-diagnosis-2026-04-07`) to pass
        # `diagnostics.previous_message_id` on the next turn so the API can
        # report where the prompt-cache prefix diverged.
        self._cache_diagnostics_state: Dict[str, str] = {}

    # COMPILED PIPE METHOD GROUPS INSERTION POINT
    # BEGIN GENERATED SECTION: anthropic_pipe.pipe_method_groups
    def _cache_control_marker(self, scope: str = "messages") -> dict:
        """Return the cache_control dict for one breakpoint scope.

        `tools_system` may run a longer TTL than `messages`: the tools array and
        system prompt are stable across turns, so a 1h entry pays for its doubled
        write cost, while messages change every turn and would just re-pay it.

        The API requires longer TTLs to sit *before* shorter ones in the prompt
        (render order is tools -> system -> messages), so tools/system may be
        longer than messages but never shorter. A configuration that inverts that
        is clamped to the messages TTL rather than sent and silently mis-billed.
        """
        setting = self.valves.CACHE_TTL
        if scope == "tools_system":
            override = getattr(self.valves, "CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT", "same as CACHE_TTL")
            if override != "same as CACHE_TTL":
                if override == "5 minutes" and self.valves.CACHE_TTL == "1 hour":
                    logger.warning(
                        "CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT=5 minutes with CACHE_TTL=1 hour is not a "
                        "valid ordering (longer TTLs must come first); using 1 hour for "
                        "tools/system instead."
                    )
                else:
                    setting = override

        marker = {"type": "ephemeral"}
        if setting == "1 hour":
            marker["ttl"] = "1h"
        return marker

    @staticmethod
    def _dump_sdk_obj(obj: Any) -> Any:
        """Recursively convert an Anthropic SDK object (or plain dict/list) to a
        plain Python structure suitable for JSON serialisation."""
        if obj is None:
            return None
        if hasattr(obj, "model_dump"):
            try:
                return obj.model_dump(exclude_none=True)
            except TypeError:
                return obj.model_dump()
        if isinstance(obj, dict):
            return {k: Pipe._dump_sdk_obj(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [Pipe._dump_sdk_obj(v) for v in obj]
        if isinstance(obj, (str, int, float, bool)):
            return obj
        return str(obj)

    @staticmethod
    def _canonicalize_block(node):
        """Rewrite a content block with a deterministic key order.

        Anthropic hashes the serialized bytes of the prompt prefix, so two dicts
        with identical content but different key order are two different
        prefixes. That is exactly what happened: live blocks are dumped from SDK
        objects in the SDK's field order (``citations, text, type``), while
        replayed blocks are literal dicts written in reading order
        (``type, text, citations``). Same content, different bytes, guaranteed
        cache miss on the first turn after any tool use -- and invisible to any
        content-level comparison, which is why the pipe's own diff logger keeps
        a separate insertion-order hash to catch it.

        Normalising at one choke point beats matching orders at every
        construction site: whatever built the block, the wire format is the same.
        ``type`` leads because it is the discriminator and makes payload dumps
        readable; the rest is alphabetical. Key ORDER is all that changes, never
        keys or values, so the request itself is unaffected -- JSON objects are
        order-insensitive to the API's parser.

        Except a tool call's ``input``: the model generated that JSON, and the
        API renders it back into the prompt in the order it receives. The tool
        loop appends the live order without passing through here, so sorting it
        on replay made the next turn's prefix differ from the loop's for every
        call with two or more arguments (measured: ``messages_changed``).
        """
        def _walk(n):
            if isinstance(n, dict):
                items = sorted(n.items(), key=lambda kv: (kv[0] != "type", kv[0]))
                return {k: (v if k == "input" else _walk(v)) for k, v in items}
            if isinstance(n, list):
                return [_walk(v) for v in n]
            return n

        return _walk(node)

    # Keys whose string values describe structure, not content; everything else
    # inside messages/system/metadata is redacted before it reaches a log line.
    _LOG_STRUCTURAL_KEYS = frozenset({
        "type", "role", "id", "tool_use_id", "name", "media_type", "file_id",
        "ttl", "container_id",
    })
    # Per-process salt: digests stay comparable across turns of one process
    # but cannot be reversed by hashing guesses (names, "yes", short replies).
    _LOG_SALT = os.urandom(16)

    @classmethod
    def _log_redact(cls, value) -> str:
        """Length + salted digest of a value, for logs that must not carry content."""
        s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
        digest = hashlib.sha1(cls._LOG_SALT + s.encode("utf-8", "replace")).hexdigest()[:8]
        return f"‹{len(s)}c#{digest}›"

    def _strip_payload(self, payload: dict) -> dict:
        """Return a copy of the outgoing Anthropic payload that is safe for
        debug logging: no conversation content, no personal data.

          1. ``tools`` is replaced with a small summary (count + names +
             indices carrying cache_control).
          2. Inside ``messages``, ``system`` and ``metadata`` every string is
             replaced by ``‹Nc#hash›`` (length + salted digest), except the
             structural keys in ``_LOG_STRUCTURAL_KEYS`` (type, role, ids, …).

        Key order, block layout, ``cache_control``, numbers and the remaining
        top-level fields stay untouched, and equal strings give equal digests
        within one process, so two consecutive dumps still locate
        cache-invalidating drift without revealing what changed.
        """
        def _walk(node, key=None):
            """Recursively redact content strings, keeping structural ones."""
            if isinstance(node, dict):
                return {k: _walk(v, k) for k, v in node.items()}
            if isinstance(node, list):
                return [_walk(v, key) for v in node]
            if isinstance(node, str) and key not in self._LOG_STRUCTURAL_KEYS:
                return self._log_redact(node)
            return node

        stripped: dict = {}
        for k, v in payload.items():
            if k == "tools":
                import hashlib as _hl
                import json as _json
                tools = v or []
                # Serialize each tool the way it goes over the wire so two dumps
                # reveal both size (which segment owns the cache_creation tokens)
                # and byte drift (a schema that re-orders or re-renders per turn).
                _blobs = [
                    _json.dumps(t, sort_keys=False, separators=(",", ":"), default=str)
                    for t in tools if isinstance(t, dict)
                ]
                stripped["tools"] = {
                    "__tools_count__": len(tools),
                    "__tools_bytes__": sum(len(b) for b in _blobs),
                    "__tools_sha__": _hl.sha1("".join(_blobs).encode("utf-8", "replace")).hexdigest()[:10],
                    "names": [
                        (t.get("name") or t.get("type") or "?")
                        for t in tools if isinstance(t, dict)
                    ],
                    "per_tool": [
                        f"{len(b)}c#{_hl.sha1(b.encode('utf-8', 'replace')).hexdigest()[:8]}"
                        for b in _blobs
                    ],
                    "cache_control_idx": [
                        i for i, t in enumerate(tools)
                        if isinstance(t, dict) and "cache_control" in t
                    ],
                    "deferred": [
                        t.get("name") for t in tools
                        if isinstance(t, dict) and t.get("defer_loading")
                    ],
                }
            elif k in ("messages", "system", "metadata"):
                stripped[k] = _walk(v)
            else:
                stripped[k] = v
        return stripped

    def _log_message_hash_diff(self, chat_id: Optional[str], payload: dict) -> None:
        """Compare the current outgoing payload.messages[] against the previous
        request for the same chat_id. Log first divergence index + per-message
        hash table so we can pinpoint which assistant/user message mutated
        between turns and broke the Anthropic prompt cache prefix.

        Uses hashlib.sha1 on ``json.dumps(sort_keys=True, separators=(",", ":"))``
        of each message (minus cache_control markers, which legitimately move).
        """
        if not chat_id:
            return
        try:
            msgs = payload.get("messages", []) or []

            def _strip_cache_control(obj):
                """Recursively remove all ``cache_control`` keys from a dict/list structure."""
                if isinstance(obj, dict):
                    return {
                        k: _strip_cache_control(v)
                        for k, v in obj.items()
                        if k != "cache_control"
                    }
                if isinstance(obj, list):
                    return [_strip_cache_control(v) for v in obj]
                return obj

            def _preview(m: dict, limit: int = 6000) -> str:
                """Block layout of a message with every content string redacted,
                so PREV/NOW lines show which block drifted, never what it says."""
                redacted = json.dumps(self._strip_payload({"messages": [m]})["messages"][0],
                                      ensure_ascii=False, separators=(",", ":"), default=str)
                return redacted if len(redacted) <= limit else f"{redacted[:limit]}...(truncated {len(redacted)}c)"

            def _hash_msg(m: dict) -> tuple[str, str, str]:
                """Return (insertion_order_hash, sorted_hash, preview). The SDK sends
                dicts in Python insertion order, so insertion_order_hash is
                what the API actually sees for cache purposes. sorted_hash
                tells us whether the *content* matches regardless of order.

                ``cache_control`` markers are stripped from both hashes because
                they are placement hints that legitimately move between turns;
                treating them as message drift creates false positives.
                """
                import hashlib
                stripped = _strip_cache_control(m)
                try:
                    # Through the same canonicaliser as the wire payload: the API
                    # ignores block key order (measured), only tool `input` order counts.
                    canon_ins = json.dumps(self._canonicalize_block(stripped), sort_keys=False, separators=(",", ":"), ensure_ascii=False,
                                           default=lambda o: repr(o))
                except Exception:
                    canon_ins = repr(stripped)
                try:
                    canon_sorted = json.dumps(stripped, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                              default=lambda o: repr(o))
                except Exception:
                    canon_sorted = repr(stripped)
                ins_h = hashlib.sha1(canon_ins.encode("utf-8")).hexdigest()[:10]
                sort_h = hashlib.sha1(canon_sorted.encode("utf-8")).hexdigest()[:10]
                return (ins_h, sort_h, _preview(stripped))

            def _summarize(m: dict) -> str:
                """Build a short human-readable summary of a message's role and content blocks."""
                role = m.get("role", "?")
                content = m.get("content", "")
                if isinstance(content, str):
                    return f"{role}:text({len(content)}c)"
                if isinstance(content, list):
                    parts = []
                    for b in content:
                        if not isinstance(b, dict):
                            parts.append(type(b).__name__)
                            continue
                        bt = b.get("type", "?")
                        if bt == "text":
                            parts.append(f"text({len(b.get('text', ''))}c)")
                        elif bt == "tool_use":
                            parts.append(f"tool_use({b.get('name', '?')})")
                        elif bt == "tool_result":
                            c = b.get("content", "")
                            clen = len(c) if isinstance(c, str) else len(c) if isinstance(c, list) else 0
                            parts.append(f"tool_result({clen})")
                        else:
                            parts.append(bt)
                    return f"{role}:[{','.join(parts)}]"
                return f"{role}:?"

            hash_pairs = [_hash_msg(m) for m in msgs]
            ins_hashes = [h[0] for h in hash_pairs]
            sort_hashes = [h[1] for h in hash_pairs]
            previews = [h[2] for h in hash_pairs]
            summaries = [_summarize(m) for m in msgs]

            def _breakpoint_index(messages: list):
                """Where the messages cache_control marker sits: (msg, block).

                Everything up to and including that BLOCK forms the prefix the
                next turn tries to read back. The block half matters: volatile
                context is normalised into trailing blocks, so the breakpoint now
                usually sits inside the very message whose tail is expected to
                differ. Judging at message granularity would report every single
                healthy turn as a break.
                """
                for idx in range(len(messages) - 1, -1, -1):
                    content = messages[idx].get("content", [])
                    if not isinstance(content, list):
                        continue
                    for bidx in range(len(content) - 1, -1, -1):
                        block = content[bidx]
                        if isinstance(block, dict) and "cache_control" in block:
                            return (idx, bidx)
                return None

            def _prefix_hash(messages: list, bp) -> Optional[str]:
                """Hash of the breakpoint message truncated at the breakpoint block.

                Lets the next turn tell "the tail of this message changed"
                (harmless, expected) from "the cached part changed" (a real break)
                without needing a per-block hash table.
                """
                if bp is None:
                    return None
                midx, bidx = bp
                if midx >= len(messages):
                    return None
                content = messages[midx].get("content", [])
                if not isinstance(content, list):
                    return None
                return _hash_msg({"role": messages[midx].get("role"),
                                  "content": content[: bidx + 1]})[0]

            bp = _breakpoint_index(msgs)
            bp_idx = bp[0] if bp else None
            prev_state = self._cache_diff_state.get(chat_id) or {}
            prev_pairs = prev_state.get("msgs", [])
            prev_bp_pair = prev_state.get("bp_pair")
            prev_bp = prev_state.get("bp")
            prev_bp_prefix = prev_state.get("bp_prefix")
            prev_ins = [p[0] for p in prev_pairs]
            prev_sort = [p[1] for p in prev_pairs]
            prev_previews = [p[2] if len(p) > 2 else "(previous preview unavailable)" for p in prev_pairs]

            if prev_pairs:
                overlap = min(len(prev_pairs), len(hash_pairs))
                # Check insertion-order (what the API actually sees)
                ins_first_diff = None
                for i in range(overlap):
                    if prev_ins[i] != ins_hashes[i]:
                        ins_first_diff = i
                        break
                # Check sorted/content (what we'd naively consider "the same")
                sort_first_diff = None
                for i in range(overlap):
                    if prev_sort[i] != sort_hashes[i]:
                        sort_first_diff = i
                        break

                # Only divergence at or before the *previous* breakpoint can cost
                # a cache read -- that is the prefix this turn tries to reuse.
                # Anything after it is replay noise (the memory/RAG appendix on
                # the last message is expected to differ) and must not be logged
                # as a break, or the real breaks drown in false positives.
                first_diff = ins_first_diff if ins_first_diff is not None else sort_first_diff
                if first_diff is None or prev_bp is None:
                    harmful = False
                elif first_diff < prev_bp:
                    # Divergence strictly before the breakpoint message: the
                    # cached prefix definitely changed.
                    harmful = True
                elif first_diff > prev_bp:
                    harmful = False
                else:
                    # Same message as the breakpoint. Only the part up to the
                    # breakpoint BLOCK was cached, and its tail is expected to
                    # differ -- that is where the memory/RAG appendix lives.
                    now_prefix = _prefix_hash(msgs, prev_bp_pair)
                    harmful = (
                        prev_bp_prefix is not None
                        and now_prefix is not None
                        and now_prefix != prev_bp_prefix
                    )
                _log = logger.warning if harmful else logger.info
                scope = f"prev_bp=msg[{prev_bp}]" if prev_bp is not None else "prev_bp=none"

                if ins_first_diff is None and sort_first_diff is None:
                    logger.info(
                        f"🧊 CACHE-DIFF chat={chat_id}: prefix FULLY STABLE (ins+sort) over {overlap} msgs "
                        f"(prev={len(prev_pairs)}, now={len(hash_pairs)}, appended={len(hash_pairs) - overlap}) ✓"
                    )
                elif not harmful:
                    logger.info(
                        f"🧊 CACHE-DIFF chat={chat_id}: divergence at msg[{first_diff}] is BEHIND the cached "
                        f"prefix ({scope}) — harmless, expected for per-request context on the last message ✓"
                    )
                elif ins_first_diff is not None and sort_first_diff is None:
                    # CRITICAL: content equal but KEY ORDER diverged → API cache miss!
                    logger.warning(
                        f"🔥🔑 CACHE-DIFF chat={chat_id}: KEY-ORDER drift at msg[{ins_first_diff}] "
                        f"(content identical, but dict insertion order differs → API sees different bytes)"
                    )
                elif ins_first_diff == sort_first_diff:
                    logger.warning(
                        f"🔥 CACHE-DIFF chat={chat_id}: prefix DIVERGES at msg[{ins_first_diff}] "
                        f"(content+order both differ, overlap={overlap}, prev={len(prev_pairs)}, now={len(hash_pairs)})"
                    )
                else:
                    logger.warning(
                        f"🔥 CACHE-DIFF chat={chat_id}: ins_diff@{ins_first_diff}, sort_diff@{sort_first_diff} "
                        f"(overlap={overlap})"
                    )

                if ins_first_diff is not None and harmful:
                    lo = max(0, ins_first_diff - 1)
                    hi = min(max(len(prev_pairs), len(hash_pairs)), ins_first_diff + 3)
                    for i in range(lo, hi):
                        pi = prev_ins[i] if i < len(prev_ins) else "----------"
                        ps = prev_sort[i] if i < len(prev_sort) else "----------"
                        ni = ins_hashes[i] if i < len(ins_hashes) else "----------"
                        ns = sort_hashes[i] if i < len(sort_hashes) else "----------"
                        sm = summaries[i] if i < len(summaries) else "(absent)"
                        marker = "  " if pi == ni and ps == ns else "**"
                        logger.warning(
                            f"  {marker} msg[{i}]: ins prev={pi} now={ni} | sort prev={ps} now={ns} {sm}"
                        )
                    # Block layout with redacted strings: shows which block drifted
                    if ins_first_diff < len(prev_previews):
                        logger.warning(
                            f"  ** msg[{ins_first_diff}] PREV-INS-ORDER: "
                            f"{prev_previews[ins_first_diff]}"
                        )
                    if ins_first_diff < len(previews):
                        logger.warning(
                            f"  ** msg[{ins_first_diff}] NOW-INS-ORDER: "
                            f"{previews[ins_first_diff]}"
                        )

            self._cache_diff_state[chat_id] = {
                "msgs": hash_pairs,
                "bp": bp_idx,
                "bp_pair": bp,
                "bp_prefix": _prefix_hash(msgs, bp),
            }
            # Bound memory: keep only last ~20 chats
            if len(self._cache_diff_state) > 20:
                # drop oldest inserted (FIFO)
                oldest = next(iter(self._cache_diff_state))
                if oldest != chat_id:
                    self._cache_diff_state.pop(oldest, None)
        except Exception as e:
            logger.debug(f"_log_message_hash_diff failed: {e}")

    # From which tool-loop iteration on the in-turn breakpoint is worth its write.
    #
    # That breakpoint sits on the newest message, i.e. BEHIND the volatile
    # blocks, so its entry covers them. Within a turn that is fine and useful --
    # the payload is built once and only extended, so the appendix does not move
    # and the next iteration reads it. Across turns the entry is dead, because
    # the appendix vanishes from that message.
    #
    # So it pays off only while more iterations follow, and the write of the
    # LAST iteration is always wasted. Measured on a real conversation, the
    # wasted writes were 551, 571 and 8721 tokens -- the last one being a turn
    # with thinking plus three tool calls. Since most loops stop after one tool
    # round, waiting until the loop has proven itself deep avoids the common
    # waste and keeps the benefit where loops actually get long.
    TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION = 4

    def _apply_cache_control(
        self, payload: dict, is_tool_loop: bool = False, iteration: int = 1
    ) -> None:
        """Apply cache_control breakpoints to the payload right before sending to the API.

        Called once before the initial request and once before each tool loop iteration.
        Strips all existing cache_control markers first, then applies fresh ones
        based on the current payload state and valve configuration.

        ``iteration`` is the 1-based tool-loop iteration. It gates the in-turn
        breakpoint (see TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION); a caller that
        omits it gets the conservative behaviour of never placing one.

        Anthropic rules:
        - Max 4 breakpoints, hierarchy: tools → system → messages
        - Cache prefixes are cumulative (hash depends on all prior blocks)
        - Never add cache_control to thinking/redacted_thinking blocks (API rejects extra fields)
        - 20-block lookback window from each explicit breakpoint
        - Minimum cacheable: 1024-4096 tokens depending on model
        - Tool_result blocks CAN have cache_control (unless programmatic calling)
        """
        cache_level = self.valves.CACHE_CONTROL
        if cache_level == "cache disabled":
            return

        # --- Step 1: Strip all existing cache_control from entire payload ---
        for tool in payload.get("tools", []):
            tool.pop("cache_control", None)
        for block in payload.get("system", []):
            block.pop("cache_control", None)
        for msg in payload.get("messages", []):
            content = msg.get("content", [])
            if isinstance(content, list):
                for block in content:
                    if isinstance(block, dict):
                        block.pop("cache_control", None)

        # --- Step 2: Cache tools (breakpoint 1) ---
        # Always cache tools at every non-disabled level — tools rarely change
        # and having a separate breakpoint ensures cache hits even when system/messages change.
        # Tools and system share one marker; messages get their own further down,
        # so the two can run different TTLs.
        cache_marker = self._cache_control_marker("tools_system")

        tools = payload.get("tools", [])
        if tools:
            # Find last non-deferred tool for the breakpoint
            placed = False
            for i in range(len(tools) - 1, -1, -1):
                if not tools[i].get("defer_loading", False):
                    tools[i]["cache_control"] = cache_marker
                    placed = True
                    break
            if not placed:
                # All deferred — cache the last one anyway
                tools[-1]["cache_control"] = cache_marker

        if cache_level == "cache tools array only":
            return

        # --- Step 3: Cache system prompt (breakpoint 2) ---
        system = payload.get("system", [])
        if system:
            # Find last text block with content
            for i in range(len(system) - 1, -1, -1):
                block = system[i]
                if block.get("type") == "text" and block.get("text", "").strip():
                    block["cache_control"] = cache_marker
                    break

        if cache_level == "cache tools array and system prompt":
            return

        # --- Step 4: Cache messages (breakpoint 3) ---
        # "cache tools array, system prompt and messages"
        messages = payload.get("messages", [])
        if not messages:
            return

        if is_tool_loop:
            # Two different jobs during a tool loop, and conflating them is what
            # made a whole history get rewritten every turn.
            volatile_msg, volatile_at = None, None
            for msg in reversed(messages):
                idx = self._first_volatile_block_index(msg)
                if idx is not None:
                    volatile_msg, volatile_at = msg, idx
                    break

            if volatile_msg is None:
                # Nothing volatile in this conversation (no memories, no RAG), so
                # the newest message replays byte-identically next turn. One
                # breakpoint serves both jobs.
                place_in_turn = True
            else:
                # Job 1, always: anchor a breakpoint that ends right BEFORE the
                # volatile blocks. That is the furthest point still reproducible
                # once the appendix is gone, so it is the only entry the next
                # turn can read.
                if volatile_at > 0:
                    self._place_cache_on_last_cacheable_block(
                        volatile_msg.get("content", [])[:volatile_at]
                    )
                # Job 2, conditionally: the in-turn breakpoint below sits on the
                # newest message, so its entry also covers the volatile blocks
                # and the tool results. Inside the turn that is correct and
                # useful -- the payload is only extended, so the appendix does
                # not move and the next iteration reads it. It is worthless
                # across turns though, so it is only worth its 1.25x write while
                # further iterations are still coming.
                #
                # Budget note: tools and system claim one breakpoint each of
                # Anthropic's four, so messages may spend two. Overshooting is a
                # 400, not a degraded cache.
                place_in_turn = (
                    iteration >= self.TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION
                    and self._count_message_breakpoints(messages) < 2
                )

            # EXCEPTION: Programmatic tool calling — API rejects cache_control on
            # tool_result blocks routed through code_execution.
            if not place_in_turn:
                pass
            elif self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
                # With programmatic calling, cache the last assistant message block instead
                # (thinking blocks excluded — find last text or tool_use block)
                for msg in reversed(messages):
                    if msg.get("role") == "assistant":
                        self._place_cache_on_last_cacheable_block(msg.get("content", []))
                        break
            else:
                # Standard tool loop: cache the last user message block (tool_result)
                for msg in reversed(messages):
                    if msg.get("role") == "user":
                        content = msg.get("content", [])
                        if content:
                            # tool_result blocks are cacheable
                            content[-1]["cache_control"] = self._cache_control_marker()
                        break
        else:
            # Initial request: cache the last stable user message
            self._cache_last_stable_message(messages)

    def _place_cache_on_last_cacheable_block(self, content_blocks: list) -> None:
        """Add cache_control to the last block that isn't thinking/redacted_thinking
        or a tool_use called by code execution (API rejects cache_control on those)."""
        if not content_blocks:
            return
        for i in range(len(content_blocks) - 1, -1, -1):
            block = content_blocks[i]
            if isinstance(block, dict):
                btype = block.get("type")
                if btype in ("thinking", "redacted_thinking"):
                    continue
                # tool_use blocks called by code_execution cannot have cache_control
                if btype == "tool_use" and block.get("caller"):
                    continue
                block["cache_control"] = self._cache_control_marker()
                return

    @staticmethod
    def _message_carries_volatile_context(msg: dict) -> bool:
        """True when a message carries per-request context that never repeats.

        Two sources, same problem. OpenWebUI re-retrieves both on every request
        against the current question:
          * RAG chunks, injected into the last user message as <context> or as a
            "### Task:" template wrapping <source> elements.
          * Memories, which this pipe relocates out of the system prompt onto the
            last user message (see MEMORY_CONTEXT_APPENDIX_HEADER).

        Only the *last* message ever receives them, so on the next turn the very
        same message is replayed without them and the prefix diverges right there.
        Caching such a message poisons the whole history: the API then reports
        messages_changed and re-writes everything from that index onward, turn
        after turn. Cache the message before it instead.
        """
        return Pipe._first_volatile_block_index(msg) is not None

    @staticmethod
    def _count_message_breakpoints(messages: list) -> int:
        """How many cache_control markers the messages array already carries."""
        total = 0
        for msg in messages:
            content = msg.get("content", [])
            if not isinstance(content, list):
                continue
            total += sum(
                1 for b in content if isinstance(b, dict) and "cache_control" in b
            )
        return total

    @staticmethod
    def _first_volatile_block_index(msg: dict) -> Optional[int]:
        """Index of the first block carrying per-request context, or None.

        Both sources are normalised into trailing blocks of their own before this
        runs (see _split_rag_into_trailing_block and the memory appendix), so the
        returned index marks where the stable part of the message ends.
        """
        content = msg.get("content", [])
        if not isinstance(content, list):
            return None
        for i, block in enumerate(content):
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            text = block.get("text", "")
            if (
                "<context>" in text
                or "<source id=" in text
                or MEMORY_CONTEXT_APPENDIX_HEADER in text
            ):
                return i
        return None

    def _cache_last_stable_message(self, messages: list) -> None:
        """Place the messages breakpoint on the newest message that will replay
        byte-identically next turn, skipping volatile per-request context and
        thinking/redacted_thinking blocks.
        """
        if not messages:
            return

        # The message the user just wrote is the one that can carry volatile
        # context. It is the last message up to OpenWebUI 0.12; 0.13 appends
        # hidden tool results (an assistant tool_use plus a user message of
        # tool_result blocks) after it, so look back past those.
        at = len(messages) - 1
        for i in range(len(messages) - 1, -1, -1):
            msg = messages[i]
            content = msg.get("content")
            if msg.get("role") == "user" and not (
                isinstance(content, list)
                and content
                and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)
            ):
                if self._first_volatile_block_index(msg) is not None:
                    at = i
                break

        last = messages[at]
        volatile_at = self._first_volatile_block_index(last)

        if volatile_at is None:
            self._place_cache_on_last_cacheable_block(last.get("content", []))
            return

        if volatile_at > 0:
            # The stable head of this very message can still be cached: volatile
            # context is normalised into trailing blocks, so a breakpoint on the
            # last block before them ends the prefix exactly where the message
            # stops being reproducible. This is what lets the FIRST request of a
            # conversation cache at all -- it used to fall through to the
            # len < 2 guard below and cache nothing but the tools.
            content = last.get("content", [])
            self._place_cache_on_last_cacheable_block(content[:volatile_at])
            return

        if at < 1:
            # The whole message is volatile and there is nothing before it.
            # Placing the breakpoint anyway would write an entry that cannot be
            # read back next turn; tools and system keep their own breakpoints.
            return

        self._place_cache_on_last_cacheable_block(messages[at - 1].get("content", []))

    def _convert_messages_to_claude_format(
        self, raw_messages, rag_metadata: Optional[dict] = None
    ) -> tuple[list[dict], list[dict], list[str]]:
        """Convert a raw OpenWebUI message list into Claude system/processed messages plus extracted marker metadata."""
        processed_messages: list[Dict[str, Any]] = []
        extracted_memories = None
        previous_marker_metadata: list[str] = []
        system_messages = []
        if raw_messages is None or len(raw_messages) == 0:
            return system_messages, processed_messages, previous_marker_metadata

        # Turns OpenWebUI rebuilt from the pipe's output items (tool calls,
        # thinking) come back as assistant/tool runs; rebuild them in one go.
        raw_messages = group_item_runs(raw_messages)

        # The message the user just wrote. Up to OpenWebUI 0.12 it is the last
        # one; 0.13 appends hidden tool results (skill list, memories, attached
        # knowledge) after it, so it is the last *user* message instead.
        current_user_i = max(
            (i for i, m in enumerate(raw_messages) if m.get("role") == "user"), default=-1
        )
        if any(m.get("role") == "assistant" for m in raw_messages[current_user_i + 1 :]):
            current_user_i = -1  # already answered (continue a response): nothing volatile to place

        for i, msg in enumerate(raw_messages):
            role = msg.get("role")
            raw_content = msg.get("content")

            if role == "__item_run__":
                for pmsg in rebuild_run(msg["messages"]):
                    if pmsg["role"] == "assistant":
                        extracted_metadata = self._clean_item_run_text(pmsg)
                        if extracted_metadata:
                            previous_marker_metadata.extend(extracted_metadata)
                        if not pmsg["content"]:
                            continue
                    processed_messages.append(pmsg)
                continue

            # OpenAI-style tool result messages (role: "tool") are not valid for
            # Anthropic's API.  Convert them to role: "user" + type: "tool_result"
            # blocks.  Batch consecutive tool messages into a single user message
            # so the API always sees alternating user/assistant turns.
            if role == "tool":
                tool_use_id = msg.get("tool_call_id", "")
                content_str = (
                    raw_content
                    if isinstance(raw_content, str)
                    else (raw_content[0].get("text", "") if isinstance(raw_content, list) and raw_content else "")
                )
                tool_result_block: dict = {
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": content_str,
                }
                # Merge into the preceding user message if it already holds
                # tool_result blocks (i.e. a previous role: "tool" message was
                # already converted), otherwise open a new user message.
                if (
                    processed_messages
                    and processed_messages[-1].get("role") == "user"
                    and isinstance(processed_messages[-1].get("content"), list)
                    and processed_messages[-1]["content"]
                    and isinstance(processed_messages[-1]["content"][0], dict)
                    and processed_messages[-1]["content"][0].get("type") == "tool_result"
                ):
                    processed_messages[-1]["content"].append(tool_result_block)
                else:
                    processed_messages.append({"role": "user", "content": [tool_result_block]})
                logger.debug(f"Converted role=tool → tool_result block (id={tool_use_id!r})")
                continue

            # Historical assistant turns may carry tool calls serialized as
            # <details type="tool_calls"> HTML (OpenWebUI stores flat strings
            # only). Parse them back into structured tool_use/tool_result
            # blocks so Claude sees its own prior tool usage and doesn't
            # re-execute tools on follow-up turns.
            if (
                role == "assistant"
                and isinstance(raw_content, str)
                and '<details type="tool_calls"' in raw_content
            ):
                parsed_msgs = self._parse_assistant_tool_calls_string(raw_content)
                if parsed_msgs:
                    for pmsg in parsed_msgs:
                        if pmsg["role"] == "assistant":
                            extracted_metadata = self._extract_metadata_marker_from_message(pmsg)
                            if extracted_metadata:
                                previous_marker_metadata.extend(extracted_metadata)
                        processed_messages.append(pmsg)
                    continue

            claude_message = self._convert_content_to_claude_format(raw_content, role=role)
            if not claude_message:
                continue
            if role == "system":
                for block in claude_message:
                    text = block["text"]

                    # Driven by what actually arrived, not by the user's memory
                    # toggle: OpenWebUI injects based on the request's
                    # `features.memory` and an admin ConfigVar, so the toggle can
                    # read "off" while memories are in the prompt. Missing that
                    # case costs a full prefix rewrite every turn. The helper
                    # short-circuits on a substring scan when nothing is there.
                    cleaned_text, extracted_memories = (
                        self._extract_and_remove_memories(text)
                    )

                    if extracted_memories:
                        logger.debug(
                            f"✓ Extracted User Context: {len(extracted_memories)}c, "
                            f"system prompt now {len(cleaned_text)}c"
                        )

                    # Update block with cleaned text
                    block["text"] = cleaned_text

                    # Only add non-empty blocks to system (cache_control will be added later to last block only)
                    if block["text"].strip():
                        system_messages.append(block)
            else:
                # Wrap as dict so _extract_metadata_marker_from_message can check role
                # and modify content blocks in-place to strip markers
                wrapped_msg = {"role": role, "content": claude_message}
                extracted_metadata = self._extract_metadata_marker_from_message(
                    wrapped_msg
                )
                if extracted_metadata:
                    previous_marker_metadata.extend(extracted_metadata)

                processed_messages.append(wrapped_msg)

                if i == current_user_i:
                    # Volatile context has to end up in trailing blocks of its
                    # own, so the cache breakpoint can sit right before it. RAG
                    # first, then memories -- RAG arrives merged into the prose
                    # by OpenWebUI, memories are appended by us.
                    self._split_rag_into_trailing_block(processed_messages[-1], rag_metadata)

                    if extracted_memories:
                        processed_messages[-1]["content"].append(
                            {
                                "type": "text",
                                "text": f"{MEMORY_CONTEXT_APPENDIX_HEADER}{extracted_memories}",
                            }
                        )

        # Client-side compaction trim: drop messages before the last compaction
        # block. The API would ignore them anyway but this saves bandwidth and
        # avoids sending stale context over the wire.
        last_compaction_idx = -1
        for idx, msg in enumerate(processed_messages):
            if msg.get("role") == "assistant":
                for block in msg.get("content", []):
                    if isinstance(block, dict) and block.get("type") == "compaction":
                        last_compaction_idx = idx
                        break
        if last_compaction_idx > 0:
            dropped = len(processed_messages[:last_compaction_idx])
            processed_messages = processed_messages[last_compaction_idx:]
            logger.info(
                f"Compaction trim: dropped {dropped} messages before compaction boundary"
            )

        return system_messages, pair_tool_results(processed_messages), previous_marker_metadata

    def _clean_item_run_text(self, message: dict) -> list[str]:
        """Strip what only the end of a turn adds to its text: diagnostics block, metadata marker.

        Nothing else is touched: the tool loop sent these blocks unchanged
        mid-turn, and the replay has to match them byte for byte.
        """
        for block in message["content"]:
            if block.get("type") == "text":
                block["text"] = PATTERN_CACHE_DIAGNOSTICS_BLOCK.sub("", block["text"])
        extracted = self._extract_metadata_marker_from_message(message)
        message["content"] = [
            b for b in message["content"] if b.get("type") != "text" or b.get("text", "").strip()
        ]
        return extracted or []

    @staticmethod
    def _media_text(kind: str, transcript: str = "") -> str:
        """What Claude gets instead of an audio or video part (OpenWebUI 0.14 Audio/Video Input)."""
        media = "audio" if kind == "input_audio" else "video"
        if transcript:
            return f"[Transcript of the attached {media} file]\n{transcript}"
        return (
            f"[The user attached {media}, which Claude cannot read, and there is no transcript. Tell them to switch off "
            f"'{media.capitalize()} Input' in this model's capabilities, so Open WebUI transcribes the file, "
            "and to upload it again.]"
        )

    async def _replace_media_parts(
        self, messages: List[dict], metadata: Optional[dict], user: Optional[dict], files: Any, status: Any
    ) -> None:
        """Replace audio and video parts with their stored transcript, or with a note that Claude cannot read them.

        OpenWebUI 0.14 adds them for models with the Audio/Video Input capability
        and then leaves the file out of the normal file context. The parts carry
        no file id; metadata["media_file_ids"] lists the ids in the same order.
        """
        parts = [
            (message, index, item["type"])
            for message in messages
            if isinstance(message.get("content"), list)
            for index, item in enumerate(message["content"])
            if isinstance(item, dict) and item.get("type") in ("input_audio", "video_url")
        ]
        if not parts:
            return
        ids = (metadata or {}).get("media_file_ids") or []
        if len(ids) != len(parts) or not FILES_AVAILABLE:
            ids = [None] * len(parts)  # one could not be loaded: which id belongs to which part is unknown
        # Sent as text of its own already (request/files.py).
        full_text_ids = await self._full_text_file_ids(files, metadata, user) if any(ids) else set()
        last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
        unread = False
        for (message, index, kind), file_id in zip(parts, ids):
            if file_id in full_text_ids:
                media = "audio" if kind == "input_audio" else "video"
                text = f"[Attached {media} file: its transcript is in this conversation as a source.]"
            else:
                transcript = ""
                try:
                    file = await self._load_file(file_id, user) if file_id else None
                    if file:
                        transcript = str((file.data or {}).get("content") or "").strip()
                except Exception as e:
                    logger.warning(f"Transcript of file {file_id} not loaded: {e}")
                text = self._media_text(kind, transcript)
                unread = unread or (not transcript and message is last_user)
            message["content"] = [
                {"type": "text", "text": text} if i == index else item for i, item in enumerate(message["content"])
            ]
        if unread:
            await status.notification(
                "Claude cannot read audio or video. Switch off Audio Input and Video Input for this model, "
                "so Open WebUI transcribes the file, and upload it again."
            )

    def _convert_content_to_claude_format(
        self, content: Union[str, List[dict], None], role: str = "user"
    ) -> List[dict]:
        """
        Process content from OpenWebUI format to Claude API format.
        Handles text, images, PDFs, tool_calls, and tool_results according to
        Anthropic API documentation.
        Filters out empty text blocks to prevent API errors.
        """
        if content is None:
            return []

        if isinstance(content, str):
            if role == "assistant":
                return self._legacy_assistant_blocks(content)

            # Only return non-empty text blocks
            if content.strip():
                return [{"type": "text", "text": content}]
            else:
                return []

        processed_content = []
        for item in content:
            if item.get("type") == "text":
                text_content = item.get("text", "")
                # Only add non-empty text blocks (Anthropic API requirement)
                if text_content.strip():
                    processed_content.append({"type": "text", "text": text_content})

            elif item.get("type") == "image_url":
                image_url = item.get("image_url", {}).get("url", "")

                if image_url.startswith("data:image"):
                    # Handle base64 encoded image data
                    try:
                        header, encoded = image_url.split(",", 1)
                        mime_type = header.split(":")[1].split(";")[0]

                        # Resolve the real format from the bytes and transcode if
                        # needed. OpenWebUI's mime label is not trustworthy --
                        # see _resolve_image_for_anthropic.
                        try:
                            raw_bytes = base64.b64decode(encoded)
                        except Exception as decode_ex:
                            logger.debug(f" Image base64 decode failed: {decode_ex}")
                            processed_content.append(
                                {
                                    "type": "text",
                                    "text": "[Image data could not be decoded - invalid base64 format]",
                                }
                            )
                            continue

                        mime_type, encoded, image_error = self._resolve_image_for_anthropic(
                            mime_type, encoded, raw_bytes
                        )
                        if image_error:
                            processed_content.append({"type": "text", "text": image_error})
                            continue

                        # Check image size - API has 32MB request limit, but be conservative
                        MAX_IMAGE_SIZE = 25 * 1024 * 1024  # 25 MB (conservative)
                        try:
                            decoded_bytes = base64.b64decode(encoded)
                            if len(decoded_bytes) > MAX_IMAGE_SIZE:
                                logger.debug(
                                    f" Image too large: {len(decoded_bytes)} bytes"
                                )
                                processed_content.append(
                                    {
                                        "type": "text",
                                        "text": f"[Image too large for Anthropic API. Max size: 25MB, received: {len(decoded_bytes)//1024//1024}MB]",
                                    }
                                )
                                continue
                        except Exception as decode_ex:
                            logger.debug(f" Image base64 decode failed: {decode_ex}")
                            processed_content.append(
                                {
                                    "type": "text",
                                    "text": "[Image data could not be decoded - invalid base64 format]",
                                }
                            )
                            continue

                        processed_content.append(
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": mime_type,
                                    "data": encoded,
                                },
                            }
                        )

                    except ValueError as e:
                        logger.debug(f"Error parsing image data URL: {e}")
                        processed_content.append(
                            {
                                "type": "text",
                                "text": "[Error processing image - invalid data URL format]",
                            }
                        )
                    except Exception as e:
                        logger.debug(f"Unexpected error processing image: {e}")
                        processed_content.append(
                            {
                                "type": "text",
                                "text": "[Unexpected error processing image]",
                            }
                        )
                else:
                    # For image URLs (not base64), Claude API supports URL references
                    if image_url.startswith(("http://", "https://")):
                        processed_content.append(
                            {
                                "type": "image",
                                "source": {"type": "url", "url": image_url},
                            }
                        )
                    else:
                        processed_content.append(
                            {
                                "type": "text",
                                "text": f"[Invalid image URL format: {image_url}. Only HTTP/HTTPS URLs are supported]",
                            }
                        )

            elif item.get("type") == "tool_calls":
                converted_calls = self._process_tool_calls(item)
                processed_content.extend(converted_calls)

            elif item.get("type") == "tool_results":
                converted_results = self._process_tool_results(item)
                processed_content.extend(converted_results)

            elif item.get("type") in ("input_audio", "video_url"):
                # Normally replaced before (_replace_media_parts).
                processed_content.append({"type": "text", "text": self._media_text(item["type"])})

            else:
                logger.debug(
                    f" Unknown content type: {item.get('type')}, converting to text"
                )
                processed_content.append(
                    {
                        "type": "text",
                        "text": f"[Unsupported content type: {item.get('type')}]",
                    }
                )

        return processed_content

    def _process_tool_calls(self, tool_calls_item):
        """Convert OpenWebUI tool_calls format to Claude tool_use format."""
        claude_tool_uses = []
        if "tool_calls" in tool_calls_item:
            for tool_call in tool_calls_item["tool_calls"]:
                if tool_call.get("type") == "function" and "function" in tool_call:
                    function_def = tool_call["function"]
                    claude_tool_uses.append({
                        "type": "tool_use",
                        "id": tool_call.get("id", ""),
                        "name": function_def.get("name", ""),
                        "input": function_def.get("arguments", {}),
                    })
        return claude_tool_uses

    def _process_tool_results(self, tool_results_item):
        """Convert OpenWebUI tool_results format to Claude tool_result format."""
        claude_tool_results = []
        if "results" in tool_results_item:
            for result_item in tool_results_item["results"]:
                if "call" in result_item and "result" in result_item:
                    tool_call = result_item["call"]
                    tool_use_id = tool_call.get("id", "")
                    if tool_use_id:
                        claude_tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": self._convert_tool_result_content(str(result_item["result"])),
                        })
        return claude_tool_results

    # What the Anthropic API accepts as an image block.
    ANTHROPIC_IMAGE_TYPES = ("image/jpeg", "image/png", "image/gif", "image/webp")

    # ISO-BMFF brands identifying a HEIF-family still image. iPhone photos use
    # heic/heix; mif1/msf1 appear on images written by other encoders.
    _HEIF_BRANDS = frozenset({
        b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"hevm", b"hevs",
        b"mif1", b"msf1",
    })
    _AVIF_BRANDS = frozenset({b"avif", b"avis"})

    @classmethod
    def _sniff_image_media_type(cls, raw: bytes) -> Optional[str]:
        """Identify an image from its leading bytes, ignoring any declared type.

        Necessary because OpenWebUI's label is wrong in two different ways
        (both in MessageInput.svelte):

          * Its HEIC branch tests `file.type === 'image/heic'` exactly, so
            `image/heif`, the `*-sequence` variants, and the very common case of
            an empty `file.type` skip conversion entirely.
          * When conversion DOES run, the resulting JPEG is re-wrapped with
            `new File([blob], name, { type: file.type })` -- the ORIGINAL type.
            So a successfully converted image still arrives labelled HEIC.

        The bytes are the only reliable source.
        """
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            return "image/webp"
        # ISO-BMFF: size, then "ftyp", then the brand.
        if raw[4:8] == b"ftyp":
            brand = raw[8:12]
            if brand in cls._AVIF_BRANDS:
                return "image/avif"
            if brand in cls._HEIF_BRANDS:
                return "image/heic"
        return None

    @staticmethod
    def _transcode_image_to_jpeg(raw: bytes, media_type: str) -> Optional[bytes]:
        """Re-encode an image the API rejects into JPEG, or None if impossible.

        AVIF needs nothing extra (Pillow 11.3+ decodes it). HEIF does: Pillow
        ships no HEIF decoder for licensing reasons, so it needs pillow-heif,
        declared in the pipe's requirements header.
        """
        try:
            import io

            from PIL import Image

            if media_type == "image/heic":
                try:
                    import pillow_heif

                    pillow_heif.register_heif_opener()
                except ImportError:
                    logger.warning(
                        "HEIC image received but pillow-heif is not installed; "
                        "re-import the pipe so OpenWebUI installs its requirements"
                    )
                    return None

            img = Image.open(io.BytesIO(raw))
            # JPEG has no alpha channel, and a palette or 16-bit source has to be
            # reduced before saving.
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=90, optimize=True)
            return buf.getvalue()
        except Exception as e:
            logger.warning(f"Image transcode to JPEG failed ({media_type}): {e}")
            return None

    @classmethod
    def _resolve_image_for_anthropic(
        cls, declared_type: str, encoded: str, raw: bytes
    ) -> tuple[str, str, Optional[str]]:
        """Return (media_type, base64_data, error_text).

        ``error_text`` is None on success; otherwise it is the placeholder to
        show in place of the image.
        """
        sniffed = cls._sniff_image_media_type(raw)

        # Trust the bytes. This alone repairs the mislabelled-JPEG case, which
        # needs no transcoding at all.
        effective = sniffed or declared_type
        if effective in cls.ANTHROPIC_IMAGE_TYPES:
            if sniffed and sniffed != declared_type:
                logger.debug(
                    f"Image declared as {declared_type} is actually {sniffed}; "
                    f"correcting media_type"
                )
            return effective, encoded, None

        if effective in ("image/heic", "image/avif"):
            jpeg = cls._transcode_image_to_jpeg(raw, effective)
            if jpeg is not None:
                logger.debug(
                    f"Transcoded {effective} -> image/jpeg "
                    f"({len(raw)} -> {len(jpeg)} bytes)"
                )
                return "image/jpeg", base64.b64encode(jpeg).decode("ascii"), None
            label = "HEIC/HEIF" if effective == "image/heic" else "AVIF"
            return effective, encoded, (
                f"[{label} image could not be converted on the server. "
                f"Anthropic accepts JPEG, PNG, GIF and WebP.]"
            )

        logger.debug(f" Unsupported image mime type: {effective}")
        return effective, encoded, (
            f"[Image type {effective} not supported. "
            f"Supported formats: JPEG, PNG, GIF, WebP]"
        )

    @staticmethod
    def _split_rag_into_trailing_block(msg: dict, rag_metadata: Optional[dict] = None) -> bool:
        """Move OpenWebUI's RAG template out of the prose into its own trailing
        text block. Returns True when something was moved.

        OpenWebUI merges the retrieved context straight INTO the existing text
        block and PREPENDS it (`utils/misc.py::update_message_content` with
        append=False), so prose and volatile context share one block. That makes
        the volatile part unexcludable: a cache breakpoint marks the end of a
        prefix, so there is no way to cache the question without also caching
        chunks that will be different -- or gone -- next turn. The pipe could
        only retreat a whole message, giving up the current question and the
        preceding assistant answer as well.

        Splitting it out makes the rule uniform with relocated memories: every
        volatile block trails the stable content, and the breakpoint goes on the
        last stable block.

        The text is moved VERBATIM, so what the model reads is unchanged except
        for its position: the context now follows the question instead of
        preceding it. That is the deliberate trade -- Anthropic's "documents
        early" advice is a soft quality heuristic aimed at stable documents,
        while a re-retrieved chunk set inside the cached prefix costs a full
        prefix rewrite on every single turn. Stable documents (native PDF
        upload) are untouched by this and keep their leading position.
        """
        content = msg.get("content")
        if not isinstance(content, list):
            return False

        # Which text is the template comes from OpenWebUI itself, not from its
        # wording (admins edit it; 0.13.5 dropped the "### Task:" heading):
        # `sources` lists what was retrieved and `base_user_prompt` is the first
        # text item before the rendered template was put in front of every text
        # item. Whatever precedes that suffix is the template. The pattern is
        # the fallback for requests without both fields.
        # OpenWebUI 0.14 leaves its <attached_files> block out of base_user_prompt
        # and, with images attached, sends it as a text item of its own. It comes
        # back in front of the prompt every turn, so it is not template either.
        md = rag_metadata or {}
        base = md.get("base_user_prompt")
        rag_prefix = None
        if md.get("sources") and isinstance(base, str) and base:
            first = next(
                (b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"),
                "",
            )
            prefix = first[: -len(base)] if first.endswith(base) else first
            if prefix.endswith("\n</attached_files>\n\n") and "<attached_files>\n" in prefix:
                prefix = prefix[: prefix.rindex("<attached_files>\n")]
            if prefix != first and "<source" in prefix:
                rag_prefix = prefix

        extracted: list[str] = []
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            text = block.get("text", "")
            if rag_prefix is not None:
                if not text.startswith(rag_prefix):
                    continue
                if rag_prefix.strip() not in extracted:
                    extracted.append(rag_prefix.strip())
                # Unstripped: the next turn replays exactly this text.
                block["text"] = text[len(rag_prefix):]
                continue
            match = PATTERN_RAG_MESSAGE.search(text)
            if not match:
                continue
            extracted.append(match.group(0))
            # Strip, so a leftover newline cannot itself become cache drift.
            block["text"] = (text[: match.start()] + text[match.end():]).strip()

        if not extracted:
            return False

        # A message that was nothing but RAG would leave an empty text block,
        # which the API rejects.
        msg["content"] = [
            b for b in content
            if not (isinstance(b, dict) and b.get("type") == "text" and not b.get("text", "").strip())
        ]
        msg["content"].append({"type": "text", "text": "\n\n".join(extracted)})
        logger.debug(
            f"📋 RAG: moved {len(extracted)} block(s) into a trailing content block "
            f"(found via {'metadata' if rag_prefix is not None else 'template pattern'})"
        )
        return True

    @staticmethod
    def _canonical_tool_result_text(text: str) -> str:
        """The one text form a tool result has, live in the tool loop and on replay.

        The `<details result="...">` attribute stores JSON compacted and plain
        text JSON-quoted (see `_format_tool_result_block`). If the live loop sent
        the tool's raw string instead, every later turn would replay different
        bytes and lose the prompt cache from the first tool result on. Valid JSON
        is compacted, a JSON string literal is unwrapped, anything else is kept.
        """
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return text
        if isinstance(parsed, str):
            return parsed
        return json.dumps(parsed, ensure_ascii=False)

    def _convert_tool_result_content(self, result_str, user=None):
        """
        Convert a raw client-tool result string into Anthropic tool_result content.

        Detects `data:image/<fmt>;base64,...` data URIs (as produced by e.g. a
        file-reading tool returning a PNG/JPEG) and converts them into real
        Anthropic image blocks instead of sending the raw base64 as TEXT - the
        same image costs ~1.5k tokens as an image block vs. ~170k tokens as
        text, and Claude can actually see it. Mixed text+image output is split
        into ordered text/image blocks; non-image output is returned unchanged
        (as a plain string) except for a token-count backstop
        (UserValves.TOOL_RESULT_MAX_TOKENS) that truncates runaway tool text.

        Returns either a plain string (old behavior: no image, no truncation)
        or a list of Anthropic content blocks (text/image).
        """
        if not isinstance(result_str, str) or not result_str:
            return result_str

        matches = list(PATTERN_TOOL_RESULT_DATA_IMAGE.finditer(result_str))
        if not matches:
            return self._truncate_tool_result_text(result_str, user)

        blocks = []
        last_end = 0
        for match in matches:
            prefix = result_str[last_end:match.start()]
            if prefix.strip():
                blocks.append({"type": "text", "text": self._truncate_tool_result_text(prefix, user)})
            blocks.append(
                self._build_tool_result_image_block(match.group("mime"), match.group("data"), user)
            )
            last_end = match.end()

        suffix = result_str[last_end:]
        if suffix.strip():
            blocks.append({"type": "text", "text": self._truncate_tool_result_text(suffix, user)})

        return blocks if blocks else result_str

    def _tool_result_file_images(self, files, user=None) -> list:
        """Image blocks for the data-URI images among process_tool_result's files.

        OpenWebUI moves data-URI images out of a tool result into its files and
        leaves a placeholder in the text ("[image]" on 0.12+, "... Image file
        read successfully." for a bare data URI), so the model never saw them.
        The files still go to the chat as before.
        """
        blocks = []
        for file in files or []:
            url = file.get("url") if isinstance(file, dict) and file.get("type") == "image" else None
            match = PATTERN_TOOL_RESULT_DATA_IMAGE.fullmatch(url) if isinstance(url, str) else None
            if match:
                blocks.append(self._build_tool_result_image_block(match.group("mime"), match.group("data"), user))
        return blocks

    def _truncate_tool_result_text(self, text: str, user=None) -> str:
        """
        Backstop against a runaway non-image tool result blowing the context
        window. Truncates to UserValves.TOOL_RESULT_MAX_TOKENS (estimated as
        len//4 chars). 0 disables the guard. Image blocks are exempt - they
        are already cheap after conversion.
        """
        if not text:
            return text
        max_tokens = 50000
        try:
            user_valves = user.get("valves") if isinstance(user, dict) else None
            if user_valves is not None:
                max_tokens = getattr(user_valves, "TOOL_RESULT_MAX_TOKENS", 50000)
        except Exception:
            pass
        if not max_tokens or max_tokens <= 0:
            return text
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return text
        logger.debug(f" Tool result text truncated: {len(text)}c > {max_chars}c limit")
        return text[:max_chars] + "\n[tool result truncated: exceeded TOOL_RESULT_MAX_TOKENS]"

    def _get_tool_result_image_max_dims(self, user=None) -> tuple[int, int]:
        """
        Read the user's OpenWebUI image-compression max dimensions from
        __user__["settings"]["ui"] (keys "imageCompression" bool and
        "imageCompressionSize" {"width":.., "height":..}). Falls back to a
        1568px long-edge cap (Anthropic's own recommended max before it
        downscales anyway) when compression is off or dims aren't set.
        """
        default_dim = 1568
        try:
            ui_settings = (user or {}).get("settings", {}).get("ui", {}) or {}
            if ui_settings.get("imageCompression"):
                size = ui_settings.get("imageCompressionSize") or {}
                width = size.get("width")
                height = size.get("height")
                width = int(width) if width not in (None, "") else None
                height = int(height) if height not in (None, "") else None
                if width and height:
                    return width, height
        except Exception as e:
            logger.debug(f" Failed to read imageCompressionSize, using default: {e}")
        return default_dim, default_dim

    def _build_tool_result_image_block(self, mime_type: str, encoded: str, user=None) -> dict:
        """
        Decode a base64 image payload extracted from a tool result into an
        Anthropic image content block, downscaling it per
        _get_tool_result_image_max_dims() to keep token cost low. Falls back
        to the original image (if under the 25MB cap) or a text placeholder
        on any decode/resize failure - mirrors the size-cap approach used for
        image_url content blocks above.
        """
        media_type = f"image/{mime_type}"
        MAX_IMAGE_SIZE = 25 * 1024 * 1024  # 25 MB (conservative, matches the image_url path)

        try:
            decoded_bytes = base64.b64decode(encoded)
        except Exception as decode_ex:
            logger.debug(f" Tool result image base64 decode failed: {decode_ex}")
            return {"type": "text", "text": "[Image data could not be decoded - invalid base64 format]"}

        final_bytes = decoded_bytes
        final_media_type = media_type

        if PIL_AVAILABLE:
            try:
                import io

                max_w, max_h = self._get_tool_result_image_max_dims(user)
                with PILImage.open(io.BytesIO(decoded_bytes)) as img:
                    img.load()
                    width, height = img.size
                    if width > max_w or height > max_h:
                        scale = min(max_w / width, max_h / height)
                        new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
                        if img.mode == "P":
                            img = img.convert("RGBA")
                        resized = img.resize(new_size, PILImage.LANCZOS)
                        buf = io.BytesIO()
                        resized.save(buf, format="PNG")
                        final_bytes = buf.getvalue()
                        final_media_type = "image/png"
            except Exception as resize_ex:
                logger.debug(f" Tool result image resize failed, sending original: {resize_ex}")
                final_bytes = decoded_bytes
                final_media_type = media_type

        if len(final_bytes) > MAX_IMAGE_SIZE:
            logger.debug(f" Tool result image too large: {len(final_bytes)} bytes")
            return {
                "type": "text",
                "text": f"[Image too large for Anthropic API. Max size: 25MB, received: {len(final_bytes)//1024//1024}MB]",
            }

        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": final_media_type,
                "data": base64.b64encode(final_bytes).decode("ascii"),
            },
        }

    def _legacy_assistant_blocks(self, content: str) -> List[dict]:
        """Blocks of an assistant turn stored as one string with <details> HTML (pipe < 0.11)."""
        # NOTE: Do NOT remove thinking blocks from assistant messages!
        # Per Anthropic docs: thinking blocks MUST be preserved unmodified during tool use loops.
        # The entire sequence of consecutive thinking blocks must match the original model output.
        # For multi-turn: prior turn thinking CAN be omitted (API auto-filters), but preserving is preferred.
        # With interleaved thinking (Claude 4), thinking blocks can appear BETWEEN tool calls too.
        # Thinking blocks come back as serialized text (with <details type="reasoning">...) from OpenWebUI,
        # and the API requires them to remain unchanged.

        # Strip OpenWebUI UI-rendering artifacts from conversation history.
        # <details type="tool_calls"> and <details type="code_interpreter"> are display-only
        # HTML that OpenWebUI stores in message content. If sent to Claude 4.6 models,
        # they pattern-match these and generate fake tool call HTML as text output
        # instead of making actual API tool_use calls.
        content = PATTERN_TOOL_CALLS_DETAILS.sub("", content)
        content = PATTERN_CODE_INTERPRETER_DETAILS.sub("", content)
        content = PATTERN_CACHE_TRACE_DETAILS.sub("", content)

        # Reconstruct ALL replayable <details> blocks (reasoning,
        # server_tool_use, *_tool_result, compaction) into their
        # API-native forms, in original document order. Positional
        # fidelity is critical: the Anthropic API requires the exact
        # sequence of thinking + server_tool_use + tool_result blocks
        # to match the original assistant turn byte-exact, otherwise
        # subsequent requests 400 with "thinking blocks cannot be
        # modified" and the prompt cache prefix is invalidated.
        all_matches: list[tuple[int, str, re.Match]] = []
        for m in PATTERN_REASONING_BLOCK.finditer(content):
            all_matches.append((m.start(), "reasoning", m))
        for m in PATTERN_SERVER_TOOL_USE_BLOCK.finditer(content):
            all_matches.append((m.start(), "server_tool_use", m))
        for m in PATTERN_SERVER_TOOL_RESULT_BLOCK.finditer(content):
            all_matches.append((m.start(), "server_tool_result", m))
        for m in PATTERN_COMPACTION_DETAILS.finditer(content):
            all_matches.append((m.start(), "compaction", m))
        for m in PATTERN_HIDDEN_BLOCK.finditer(content):
            all_matches.append((m.start(), "hidden", m))

        if all_matches:
            # Pre-scan the standalone *_tool_result carriers, keyed by
            # tool_use_id. The API requires a server_tool_use to be
            # followed directly by its result; the stored HTML does not
            # guarantee that order once several server tools run in
            # quick succession (their carriers interleave with text and
            # with each other), and replaying document order then 400s
            # the next request with "tool use found without a
            # corresponding tool_result block".
            standalone_results: dict[str, dict] = {}
            for _, kind, match in all_matches:
                if kind != "server_tool_result":
                    continue
                attrs = dict(PATTERN_DATA_ATTR.findall(match.group(1)))
                payload_b64 = attrs.get("payload-b64", "")
                decoded = (
                    self._decode_block_payload(payload_b64) if payload_b64 else None
                )
                if (
                    isinstance(decoded, dict)
                    and decoded.get("type", "").endswith("_tool_result")
                    and decoded.get("tool_use_id")
                ):
                    standalone_results[decoded["tool_use_id"]] = decoded
            consumed_results: set[str] = set()
            all_matches.sort(key=lambda t: t[0])
            blocks: list[dict] = []
            last_end = 0
            for _, kind, match in all_matches:
                text_before = content[last_end:match.start()]
                if text_before.strip():
                    blocks.append({"type": "text", "text": text_before})
                if kind == "reasoning":
                    attrs_str = match.group(1)
                    sig_match = re.search(
                        r'data-signature="([^"]*)"', attrs_str
                    )
                    if sig_match:
                        signature = html.unescape(sig_match.group(1))
                        body = match.group(2)
                        thinking_text = html.unescape(
                            PATTERN_REASONING_QUOTED_LINE.sub("", body)
                        ).strip()
                        blocks.append({
                            "type": "thinking",
                            "thinking": thinking_text,
                            "signature": signature,
                        })
                    # else: unsignatured reasoning → drop
                elif kind == "server_tool_use":
                    attrs_str = match.group(1)
                    attrs = dict(PATTERN_DATA_ATTR.findall(attrs_str))
                    payload_b64 = attrs.get("payload-b64", "")
                    decoded = self._decode_block_payload(payload_b64) if payload_b64 else None
                    if isinstance(decoded, dict) and decoded.get("type") == "server_tool_use":
                        blocks.append(decoded)
                        # If this carrier also embeds the matching
                        # *_tool_result payload (merged display mode),
                        # emit it right after so the API sees the
                        # full tool_use + tool_result pair at the
                        # original position.
                        # data-result-kind carries the block type (e.g. "web_search_tool_result")
                        # and data-result-payload-b64 carries the encoded payload. The decoded
                        # payload already has "type": "...", so result_kind is just sanity-check.
                        result_b64 = attrs.get("result-payload-b64", "")
                        result_decoded = (
                            self._decode_block_payload(result_b64) if result_b64 else None
                        )
                        if (
                            isinstance(result_decoded, dict)
                            and result_decoded.get("type", "").endswith("_tool_result")
                        ):
                            blocks.append(result_decoded)
                            if result_decoded.get("tool_use_id"):
                                consumed_results.add(result_decoded["tool_use_id"])
                        else:
                            # No embedded result — pull the standalone
                            # carrier forward so the pair stays adjacent.
                            tool_use_id = decoded.get("id", "")
                            if tool_use_id in standalone_results:
                                blocks.append(standalone_results[tool_use_id])
                                consumed_results.add(tool_use_id)
                            else:
                                logger.warning(
                                    "server_tool_use id=%r has no result carrier; "
                                    "replaying it unpaired will 400 the request",
                                    tool_use_id,
                                )
                    # else: legacy/missing payload → drop
                elif kind == "server_tool_result":
                    attrs_str = match.group(1)
                    attrs = dict(PATTERN_DATA_ATTR.findall(attrs_str))
                    payload_b64 = attrs.get("payload-b64", "")
                    decoded = self._decode_block_payload(payload_b64) if payload_b64 else None
                    if isinstance(decoded, dict) and decoded.get("type", "").endswith("_tool_result"):
                        # Skip what was already pulled forward next to
                        # its server_tool_use above.
                        if decoded.get("tool_use_id") not in consumed_results:
                            blocks.append(decoded)
                    # else: legacy/missing payload → drop
                elif kind == "hidden":
                    # One carrier may hold several blocks (a merged
                    # server_tool_use + its *_tool_result), replayed in
                    # the order they were emitted.
                    decoded = self._decode_block_payload(match.group(1))
                    if isinstance(decoded, list):
                        blocks.extend(
                            b for b in decoded if isinstance(b, dict) and b.get("type")
                        )
                    # else: corrupt payload → drop
                elif kind == "compaction":
                    blocks.append({
                        "type": "compaction",
                        "content": match.group(1).strip(),
                    })
                last_end = match.end()
            after = content[last_end:]
            if after.strip():
                blocks.append({"type": "text", "text": after})
            return blocks

        if content.strip():
            return [{"type": "text", "text": content}]
        return []

    def _parse_assistant_tool_calls_string(self, content: str) -> list[dict]:
        """Reconstruct structured Claude messages from an OpenWebUI assistant
        string that contains ``<details type="tool_calls">`` HTML blocks.

        OpenWebUI stores the entire assistant turn (including tool calls and
        results) as a single flat text string. To replay the conversation via
        the Claude API we must parse that HTML back into structured
        ``tool_use`` / ``tool_result`` blocks and emit the correct
        assistant→user→assistant sequence.

        Returns a list of ``{"role": ..., "content": [...]}`` dicts. Each
        consecutive run of ``tool_calls`` becomes one assistant message with
        multiple ``tool_use`` blocks followed by a single user message carrying
        all matching ``tool_result`` blocks. Any content between tool-call runs
        (text, thinking, server tools) terminates the current turn and starts
        a new assistant message.
        """
        segments: list[tuple[str, str]] = []
        last_end = 0
        for m in PATTERN_TOOL_CALLS_BLOCK.finditer(content):
            segments.append(("text", content[last_end:m.start()]))
            segments.append(("tool_call", m.group(1)))
            last_end = m.end()
        segments.append(("text", content[last_end:]))

        messages: list[dict] = []
        current_assistant: list[dict] = []
        pending_results: list[dict] = []

        def flush() -> None:
            """Emit the accumulated assistant/tool_result messages and reset the buffers."""
            if current_assistant:
                messages.append({"role": "assistant", "content": list(current_assistant)})
                current_assistant.clear()
            if pending_results:
                messages.append({"role": "user", "content": list(pending_results)})
                pending_results.clear()

        for kind, data in segments:
            if kind == "text":
                # Emptiness is checked BEFORE the flush, not after. Consecutive
                # tool-call blocks are separated by an empty segment (the pattern
                # eats the newline on both sides), and flushing on that split a
                # single multi-tool assistant turn into one message per tool --
                # a valid but different structure than the live turn, so the
                # prefix diverged there.
                if not data.strip():
                    continue
                # Reuse the existing converter for text (handles compaction
                # extraction and code_interpreter stripping). It will also no-op
                # on the already-extracted tool_calls HTML.
                blocks = self._convert_content_to_claude_format(data, role="assistant")
                if not blocks:
                    continue
                # Anything after a finished client tool round -- prose, thinking,
                # a server tool -- was produced by the NEXT response, which the
                # API only starts once the round's tool_results are in. Closing
                # the round on prose alone folded A / [web search, thinking] / B
                # into one assistant message, and the API rejected A for having
                # blocks after it instead of its tool_result (#58). The one
                # exception: a server tool called in the SAME response as the
                # client tool_use (marked after-client, see below).
                if pending_results:
                    # A server tool the model called right after the client
                    # tool_use belongs to that same assistant message; only its
                    # result opens the next one (see server_tool.py, after_client).
                    after_client_ids = {
                        html.unescape(a.get("tool-use-id", ""))
                        for a in (
                            dict(PATTERN_DATA_ATTR.findall(m.group(1)))
                            for m in PATTERN_SERVER_TOOL_USE_BLOCK.finditer(data)
                        )
                        if a.get("after-client") == "true"
                    }
                    while (
                        blocks
                        and blocks[0].get("type") == "server_tool_use"
                        and blocks[0].get("id") in after_client_ids
                    ):
                        current_assistant.append(blocks.pop(0))
                    flush()
                current_assistant.extend(blocks)
            else:  # tool_call
                attrs = dict(PATTERN_TOOL_CALLS_ATTRS.findall(data))
                tc_id = html.unescape(attrs.get("id", "") or "")
                tc_name = html.unescape(attrs.get("name", "") or "")
                if not tc_id or not tc_name:
                    logger.warning(
                        "Skipping malformed <details type='tool_calls'> "
                        "block (missing id/name) during history reconstruction"
                    )
                    continue
                tc_args_raw = html.unescape(attrs.get("arguments", "") or "")
                tc_result_raw = self._canonical_tool_result_text(html.unescape(attrs.get("result", "") or ""))
                tc_done = (attrs.get("done", "true") or "true") == "true"
                tc_error = (attrs.get("error", "false") or "false") == "true"
                try:
                    tc_input = json.loads(tc_args_raw) if tc_args_raw else {}
                    if not isinstance(tc_input, dict):
                        tc_input = {}
                except (json.JSONDecodeError, ValueError):
                    logger.warning(
                        f"Failed to parse tool_use arguments for "
                        f"{tc_name!r} ({len(tc_args_raw)}c)"
                    )
                    tc_input = {}
                current_assistant.append({
                    "type": "tool_use",
                    "id": tc_id,
                    "name": tc_name,
                    "input": tc_input,
                })
                if tc_done:
                    # Route through the same converter as live tool results:
                    # embedded data:image URIs become real image blocks instead
                    # of raw base64 text (~1.5k vs ~170k tokens per image), and
                    # the TOOL_RESULT_MAX_TOKENS backstop applies on replay too.
                    result_content = (
                        self._convert_tool_result_content(tc_result_raw)
                        if tc_result_raw
                        else "(no result)"
                    )
                    result_block: dict = {
                        "type": "tool_result",
                        "tool_use_id": tc_id,
                        "content": result_content,
                    }
                    if tc_error:
                        result_block["is_error"] = True
                else:
                    # Interrupted / aborted tool call — synthesize an error
                    # result so the assistant/user chain stays valid.
                    result_block = {
                        "type": "tool_result",
                        "tool_use_id": tc_id,
                        "content": "tool execution was interrupted",
                        "is_error": True,
                    }
                pending_results.append(result_block)

        flush()
        return messages

    # -- one-time migration to output items -----------------------------------
    def _legacy_items(self, text: str) -> Optional[list]:
        """Output items for one stored assistant turn; None when it holds no <details> to convert."""
        if not isinstance(text, str) or "<details" not in text:
            return None
        messages = []
        if '<details type="tool_calls"' in text:
            messages = self._parse_assistant_tool_calls_string(text)
        if not messages:
            messages = [{"role": "assistant", "content": self._legacy_assistant_blocks(text)}]
        items = ItemStream()
        for message in messages:
            if message["role"] == "assistant":
                items.begin_response()
                for block in message["content"]:
                    items.add_block(block)
                items.end_response()
            else:
                for block in message["content"]:
                    if block.get("type") == "tool_result":
                        items.tool_result(block.get("tool_use_id", ""), block, _tool_text(block.get("content")))
        items.finish()
        return items.items if any(i.get("type") != "message" for i in items.items) else None

    @staticmethod
    def _legacy_comparable(messages: list) -> list:
        """Messages without what output items cannot carry: the cache-diagnostics
        block (legacy replay sent it to the model) and the seam between adjacent
        text blocks (items join them). A difference there costs one cache miss."""
        out = []
        for message in messages:
            blocks: list = []
            for block in message["content"]:
                block = {k: v for k, v in block.items() if k != "cache_control"}
                if block.get("type") == "text":
                    block["text"] = PATTERN_CACHE_DIAGNOSTICS_BLOCK.sub("", block["text"])
                    if blocks and blocks[-1].get("type") == "text":
                        blocks[-1]["text"] += block["text"]
                        continue
                blocks.append(block)
            out.append([b for b in blocks if b.get("type") != "text" or b["text"].strip()])
        return out

    def _migrate_legacy_message(self, message: dict, convert: Callable) -> tuple[str, Optional[list]]:
        """(outcome, items) for one stored message.

        ``convert`` is OpenWebUI's convert_output_to_messages: the check runs the
        same path the next turn will. "converted" replays byte-identical, so the
        chat keeps its prompt cache; "reflowed" differs only in what output items
        cannot carry (one cache miss when the chat continues); "mismatch" stays legacy.
        """
        if message.get("role") != "assistant":
            return "skip", None
        output = message.get("output") if isinstance(message.get("output"), list) else []
        if any(isinstance(i, dict) and i.get("type") != "message" for i in output):
            return "skip", None  # already output items
        replayed = (convert(output) if output else None) or [{"role": "assistant", "content": message.get("content") or ""}]
        if len(replayed) != 1 or not isinstance(replayed[0].get("content"), str):
            return "skip", None
        items = self._legacy_items(replayed[0]["content"])
        if items is None:
            return "skip", None

        def frame(middle: list) -> list:
            return [{"role": "user", "content": "."}, *middle, {"role": "user", "content": "."}]

        before = self._convert_messages_to_claude_format(frame(replayed))
        after = self._convert_messages_to_claude_format(frame(convert(items)))
        if before[1:] == after[1:]:
            return "converted", items
        if before[2] == after[2] and self._legacy_comparable(before[1]) == self._legacy_comparable(after[1]):
            return "reflowed", items
        return "mismatch", None

    async def _migrate_legacy_chats(self, prefix: str, apply: bool) -> dict:
        """Give every legacy assistant turn of this pipe's models output items (one write per chat)."""
        from open_webui.models.chat_messages import ChatMessages
        from open_webui.models.chats import Chats
        from open_webui.utils.misc import convert_output_to_messages

        def convert(output: list) -> list:
            return convert_output_to_messages(output, raw=True, reasoning_format=None, flatten_tool_images=True)

        stats: dict = {"chats": 0, "skip": 0, "converted": 0, "reflowed": 0, "mismatch": 0, "written": 0, "failed": 0, "mismatches": []}
        chat_ids: set = set()
        # Messages sent through a workspace model carry its id, not the pipe model's.
        # Without them the migration still covers the pipe's own model ids, as before.
        workspace: set = set()
        try:
            from open_webui.models.models import Models

            workspace = {m.id for m in await Models.get_all_models() if str(m.base_model_id or "").startswith(prefix + ".")}
        except Exception as e:
            logger.warning(f"Legacy migration: workspace models not listed, pipe models only: {e}")

        def ours(model_id) -> bool:
            return str(model_id).startswith(prefix + ".") or str(model_id) in workspace

        # OpenWebUI 0.12.4 renamed get_unique_counts_by_model; both return {model_id: count}.
        count_by_model = getattr(ChatMessages, "get_unique_counts_by_model", None) or ChatMessages.get_message_count_by_model
        for model_id in await count_by_model():
            if not ours(model_id):
                continue
            skip = 0
            while page := await ChatMessages.get_chat_ids_by_model_id(model_id, skip=skip, limit=200):
                chat_ids.update(page)
                skip += len(page)
        for chat_id in sorted(chat_ids):
            stats["chats"] += 1
            try:
                messages = await Chats.get_messages_map_by_chat_id(chat_id) or {}
                chat = await Chats.get_chat_by_id(chat_id)
                stored = (((chat.chat if chat else None) or {}).get("history") or {}).get("messages") or {}
                changed = {}
                for mid, message in messages.items():
                    if not ours(message.get("model", "")):
                        continue
                    outcome, items = self._migrate_legacy_message(message, convert)
                    stats[outcome] += 1
                    if outcome == "mismatch" and len(stats["mismatches"]) < 50:
                        stats["mismatches"].append(f"{chat_id}/{mid}")
                    if items and isinstance(stored.get(mid), dict):
                        changed[mid] = {**stored[mid], "output": items}
                if changed and apply:
                    if await Chats.update_chat_by_id(chat_id, {"history": {"messages": changed}}, touch=False):
                        stats["written"] += 1
                    else:
                        stats["failed"] += 1
            except Exception:
                stats["failed"] += 1
                logger.exception(f"Legacy migration: chat {chat_id} failed")
            await asyncio.sleep(0)
        return stats

    def _start_legacy_migration(self, model: str) -> None:
        """LEGACY_CHAT_MIGRATION: run once per process and mode, in the background."""
        mode = getattr(self.valves, "LEGACY_CHAT_MIGRATION", "off")
        if mode == "off" or "." not in (model or "") or getattr(self, "_legacy_migration_mode", None) == mode:
            return
        self._legacy_migration_mode = mode
        if _owui_version_below((0, 12, 2)):
            # Before 0.12.0 update_chat_by_id replaces the whole chat JSON instead of
            # merging it, and below 0.12.2 the pipe does not write output items yet.
            logger.warning(
                f"Legacy chat migration skipped: it needs OpenWebUI 0.12.2 or newer, this is {OPENWEBUI_VERSION}"
            )
            return
        self._legacy_migration_task = asyncio.create_task(
            self._run_legacy_migration(model.split(".", 1)[0], apply=mode == "on")
        )

    async def _run_legacy_migration(self, prefix: str, apply: bool) -> None:
        # ponytail: no cross-worker lock. With several uvicorn workers each runs
        # it once; a turn converted twice is just written twice, both valid.
        try:
            from open_webui.env import DATA_DIR
        except ImportError:
            return  # not inside OpenWebUI (tests, API-only use)

        # One file per mode, written after every finished run: each mode runs once
        # per installation, not on every restart. Delete the file to run it again.
        done_file = os.path.join(str(DATA_DIR), f"anthropic_pipe_legacy_migration_{prefix}.json")
        report = done_file if apply else done_file.replace(".json", ".dryrun.json")
        if os.path.exists(done_file) or os.path.exists(report):
            return
        started = time.time()
        try:
            stats = await self._migrate_legacy_chats(prefix, apply)
        except Exception:
            logger.exception("Legacy chat migration failed")
            return
        stats["seconds"] = round(time.time() - started, 1)
        stats["applied"] = apply
        logger.info(f"Legacy chat migration ({'applied' if apply else 'dry run'}): "
                    f"{ {k: v for k, v in stats.items() if k != 'mismatches'} }")
        if stats["failed"]:
            logger.warning(f"Legacy chat migration: {stats['failed']} chat(s) failed; delete {report} to retry")
        with open(report, "w", encoding="utf-8") as fh:
            json.dump({**stats, "at": int(time.time())}, fh, indent=1)

    def _convert_tools_to_claude_format(
        self,
        __tools__,
        body: Dict[str, Any],
        actual_model_name: str,
        __user__: Dict[str, Any],
        __metadata__: dict[str, Any],
    ) -> tuple[List[dict], set]:
        """
        Convert OpenWebUI tools format to Claude API format.

        Extracts tool specs from TWO sources:
        1. body.tools - Built-in tools (OpenAI format specs only, no callables)
        2. __tools__ - User tools (specs + callables for execution)

        Args:
            __tools__: Dict of user tools with callables from OpenWebUI
            body: Request body containing body.tools (built-in tool specs)
            actual_model_name: Model name for capability checking
            __user__: User dict for valve overrides
            __metadata__: Metadata dict for checking enforcement flags
        Returns:
            tuple: (Tools in Claude API format, set of API-provided tool names without callables)
        """
        claude_tools = []
        tool_names_seen = set()  # Track unique tool names
        api_tool_names = set()  # Track tools from body.tools (no callable, API passthrough)
        forced_tool_name = None
        requested_tool_choice = body.get("tool_choice")
        if isinstance(requested_tool_choice, dict):
            if requested_tool_choice.get("type") == "function":
                forced_tool_name = (requested_tool_choice.get("function") or {}).get("name")
            elif requested_tool_choice.get("type") == "tool":
                forced_tool_name = requested_tool_choice.get("name")

        # Names reserved for Anthropic server-side tools (skip if found in body.tools)
        anthropic_server_tool_names = {"web_search", "web_fetch"}

        # OpenWebUI >= 0.12 Tool Search: OWUI holds large tools back from
        # body.tools, adds its own `search_tools` + `call_tool` and lists the
        # held-back names in a system-prompt manifest. With Claude's native tool
        # search on, the held-back tools are sent with `defer_loading` instead and
        # OWUI's two tools are dropped (the manifest is stripped in pipe()). With
        # it off, OWUI's mechanism runs as is: the held-back tools stay out and
        # `call_tool` is resolved in response/client_tool.py.
        native_tool_search = self._native_tool_search_active(actual_model_name, __user__)
        owui_deferred = set((__metadata__ or {}).get("deferred_tools") or [])
        owui_held_back: set[str] = set()
        if owui_deferred and native_tool_search:
            anthropic_server_tool_names = anthropic_server_tool_names | {
                OWUI_SEARCH_TOOL_NAME,
                OWUI_CALL_TOOL_NAME,
            }
        elif owui_deferred:
            owui_held_back = owui_deferred

        # Open Terminal bridge activation: if native bash / text_editor tools
        # are enabled AND the required Open Terminal callables are present,
        # route Claude's native tool calls through them and hide the raw
        # callables from the regular tool list (Claude only sees the native
        # bash / str_replace_based_edit_tool definitions).
        has_run_command = bool(__tools__ and "run_command" in __tools__ and __tools__["run_command"].get("callable"))
        has_write_file = bool(__tools__ and "write_file" in __tools__ and __tools__["write_file"].get("callable"))
        has_replace_file = bool(__tools__ and "replace_file_content" in __tools__ and __tools__["replace_file_content"].get("callable"))
        # Only bridge when Open Terminal is actually active for this request.
        # `machine_id` (OpenWebUI >= 0.13.5; `terminal_id` before) is the
        # canonical signal, set from the request body when a terminal session
        # is attached; the callables can linger in __tools__ without an active
        # terminal, so gating on presence alone is unreliable. Neither id →
        # native tools are not injected and the request falls back to
        # code_execution (see request_payload.py).
        terminal_active = bool(__metadata__ and (__metadata__.get("machine_id") or __metadata__.get("terminal_id")))
        bash_active = self.valves.ENABLE_BASH_TOOL and has_run_command and terminal_active
        text_editor_active = (
            self.valves.ENABLE_TEXT_EDITOR_TOOL
            and has_write_file
            and has_replace_file
            and terminal_active
        )
        terminal_hidden_names: set[str] = set()
        # OpenWebUI's run_program does the same job as Claude's programmatic tool
        # calling, but reaches neither the Anthropic tools nor bash: only one goes out.
        if ((__tools__ or {}).get("run_program") or {}).get("tool_id") == "builtin:run_program" and (
            self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING
            and self.get_model_info(actual_model_name).get("supports_programmatic_calling", False)
        ):
            anthropic_server_tool_names = anthropic_server_tool_names | {"run_program"}
        if bash_active:
            terminal_hidden_names.add("run_command")
        if text_editor_active:
            terminal_hidden_names.update({"write_file", "replace_file_content"})
        if terminal_hidden_names:
            logger.debug(
                f"Open Terminal bridge active: hiding {sorted(terminal_hidden_names)} "
                f"(bash={bash_active}, text_editor={text_editor_active})"
            )

        # Extract built-in tools from body.tools (OpenAI format)
        # User tools are collected separately and appended name-sorted. OpenWebUI
        # builds both `body["tools"]` and `__tools__` from a dict whose insertion
        # order follows `tool_ids` — and that order shifts on its own (toggling a
        # tool appends it to the end of `selectedToolIds`, a page reload resets it
        # to the model's own order, MCP servers return whatever order they like).
        # Same tool set, different order, whole prompt cache gone. Sorting makes
        # the tools array depend on the set, not on how the user got there.
        body_user_tools: List[dict] = []
        user_tools: List[dict] = []

        body_tools = body.get("tools", [])
        if body_tools:
            logger.debug(f"Found {len(body_tools)} built-in tools in body.tools")
            for tool_entry in body_tools:
                if tool_entry.get("type") == "function":
                    func = tool_entry.get("function", {})
                    name = func.get("name")
                    # Private helpers (`_get_client`, ...) can sit in a tool's
                    # stored specs; they are not callable tools.
                    if not name or name in tool_names_seen or name.startswith("_"):
                        continue

                    # Skip tools that will be handled by Anthropic server-side tools
                    if name in anthropic_server_tool_names:
                        logger.info(f"Skipping body tool '{name}' — handled by Anthropic server tool")
                        continue

                    # Skip Open Terminal callables that are being bridged to
                    # native bash / text_editor tools.
                    if name in terminal_hidden_names:
                        logger.info(f"Skipping body tool '{name}' — bridged to native Claude tool")
                        continue

                    # Convert OpenAI format to Claude format
                    claude_tool = {
                        "name": name,
                        "description": func.get("description", f"Tool: {name}"),
                        "input_schema": func.get(
                            "parameters", {"type": "object", "properties": {}}
                        ),
                    }
                    body_user_tools.append(claude_tool)
                    tool_names_seen.add(name)
                    # Track as API-provided tool (no callable — for passthrough).
                    # OWUI's `call_tool` has no callable either but is resolved here.
                    if name != OWUI_CALL_TOOL_NAME and not (
                        __tools__ and name in __tools__ and __tools__[name].get("callable")
                    ):
                        api_tool_names.add(name)

            claude_tools.extend(sorted(body_user_tools, key=lambda t: t["name"]))

        # Log user tools from __tools__
        if __tools__ and logger.isEnabledFor(logging.DEBUG):
            # Only attempt serialization if DEBUG is enabled
            try:
                logger.debug(
                    f"Converting {len(__tools__)} user tools: {json.dumps(__tools__, indent=2)}"
                )
            except (TypeError, ValueError):
                # Log tool names only if full serialization fails
                tool_names = list(__tools__.keys())[:10]
                logger.debug(
                    f"Converting {len(__tools__)} user tools (names): {tool_names}{'...' if len(__tools__) > 10 else ''}"
                )
        elif not __tools__:
            logger.debug("No user tools to convert")

        # Add web search tool if enabled OR if metadata enforces it (even if valve is disabled)
        web_search_enabled = self.valves.WEB_SEARCH or __metadata__.get(
            "web_search_enforced", False
        )
        # The model's Web Search builtin switch covers search and fetch, as in OpenWebUI.
        web_allowed = owui_builtin_allowed(__metadata__, "web_search")
        if web_search_enabled and not web_allowed:
            logger.info("Web search skipped: the model's Web Search builtin tool is switched off")
            web_search_enabled = False
        if web_search_enabled and not self.get_model_info(actual_model_name).get(
            "supports_web_search_tool", True
        ):
            logger.warning(f"Web search skipped: /v1/models reports no web search tool for {actual_model_name}")
            web_search_enabled = False
        if web_search_enabled:
            # Get user location values with fallback to global valves
            city = (
                __user__["valves"].WEB_SEARCH_USER_CITY
                or self.valves.WEB_SEARCH_USER_CITY
            )
            region = (
                __user__["valves"].WEB_SEARCH_USER_REGION
                or self.valves.WEB_SEARCH_USER_REGION
            )
            country = (
                __user__["valves"].WEB_SEARCH_USER_COUNTRY
                or self.valves.WEB_SEARCH_USER_COUNTRY
            )
            timezone = (
                __user__["valves"].WEB_SEARCH_USER_TIMEZONE
                or self.valves.WEB_SEARCH_USER_TIMEZONE
            )

            # Build web search tool config
            # web_search_20260209 has dynamic filtering (code execution post-processes results)
            # web_search_20250305 works on all models without dynamic filtering
            model_info_ws = self.get_model_info(actual_model_name)
            use_dynamic = __user__["valves"].ENABLE_DYNAMIC_FILTERING
            if use_dynamic and model_info_ws.get("supports_dynamic_filtering", False):
                web_search_type = "web_search_20260209"
            else:
                web_search_type = "web_search_20250305"
            web_search_tool = {
                "type": web_search_type,
                "name": "web_search",
            }
            # max_uses is only supported on web_search_20250305 (non-dynamic filtering)
            # Dynamic filtering versions (20260209) don't document max_uses support
            if web_search_type == "web_search_20250305":
                web_search_tool["max_uses"] = __user__["valves"].WEB_SEARCH_MAX_USES

            # Only add user_location if at least one field has a value.
            # Only include non-empty fields to avoid Anthropic API validation errors
            # (e.g. country must be ISO 3166-1 alpha-2, can't be empty string)
            if city or region or country or timezone:
                loc: dict = {"type": "approximate"}
                if city:
                    loc["city"] = city
                if region:
                    loc["region"] = region
                if country:
                    loc["country"] = country
                if timezone:
                    loc["timezone"] = timezone
                web_search_tool["user_location"] = loc

            claude_tools.append(web_search_tool)
            tool_names_seen.add("web_search")
            logger.debug(f"Added web_search tool: {web_search_type}")

        # Add web_fetch tool if enabled
        # web_fetch_20260209 has dynamic filtering (requires code execution)
        # web_fetch_20250910 works on all models without dynamic filtering
        model_info = self.get_model_info(actual_model_name)
        if self.valves.WEB_FETCH and web_allowed:
            use_dynamic_fetch = __user__["valves"].ENABLE_DYNAMIC_FILTERING
            if use_dynamic_fetch and model_info.get("supports_dynamic_filtering", False):
                web_fetch_type = "web_fetch_20260209"
            else:
                web_fetch_type = "web_fetch_20250910"
            web_fetch_tool = {
                "type": web_fetch_type,
                "name": "web_fetch",
            }
            # max_uses is only supported on web_fetch_20250910 (non-dynamic filtering)
            # Dynamic filtering versions (20260209) don't document max_uses support
            if web_fetch_type == "web_fetch_20250910":
                web_fetch_tool["max_uses"] = __user__["valves"].WEB_FETCH_MAX_USES
            claude_tools.append(web_fetch_tool)
            tool_names_seen.add("web_fetch")
            logger.debug(f"Added web_fetch tool: {web_fetch_type}")

        # Add advisor tool if enabled (beta). Executor↔advisor pair validation
        # The advisor must be at least as capable as the executor.
        # If the pair is invalid, downgrade the advisor to the next compatible model.
        # Normalize first so a dated id ("claude-opus-5-5-20260215" from
        # Azure/custom proxies) still hits the executor->advisor lookup below,
        # matching get_model_info's handling of the same ids.
        normalized_model_name = self._normalize_model_name(actual_model_name)
        if __user__["valves"].ENABLE_ADVISOR_TOOL:
            executor_model = normalized_model_name
            advisor_model = __user__["valves"].ADVISOR_MODEL

            # Valid advisor models per executor, from the model compatibility
            # table of the advisor tool docs (2026-12-23). allowed[0] is the
            # fallback when the configured advisor is not valid for the
            # executor, so each list starts with the strongest advisor every
            # account can call (Mythos needs a verified organization, Opus 5.6
            # 30-day data retention).
            fable_52 = ["claude-fable-5-2", "claude-mythos-5-2"]
            fable_51 = fable_52 + ["claude-fable-5-1", "claude-mythos-5-1"]
            opus_5 = ["claude-opus-5-5", "claude-opus-5"] + fable_51 + ["claude-fable-5", "claude-mythos-5", "claude-opus-5-6"]
            opus_47 = opus_5 + ["claude-opus-4-8", "claude-opus-4-7", "claude-sonnet-5-5", "claude-sonnet-5-6"]
            sonnet_5 = opus_47 + ["claude-sonnet-5", "claude-haiku-5-5"]
            valid_advisors = {
                "claude-fable-5-2": fable_52,
                "claude-mythos-5-2": fable_52,
                "claude-fable-5-1": fable_51,
                "claude-mythos-5-1": fable_51,
                "claude-fable-5": opus_5,
                "claude-mythos-5": opus_5,
                "claude-opus-5-6": opus_5,
                "claude-opus-5-5": opus_5,
                "claude-opus-5": opus_5,
                "claude-opus-4-8": opus_47,
                "claude-opus-4-7": opus_47,
                "claude-opus-4-6": sonnet_5 + ["claude-opus-4-6"],
                "claude-sonnet-5-6": opus_5 + ["claude-sonnet-5-6"],
                "claude-sonnet-5-5": opus_5 + ["claude-sonnet-5-5", "claude-sonnet-5-6"],
                "claude-sonnet-5": sonnet_5,
                "claude-sonnet-4-6": sonnet_5 + ["claude-opus-4-6", "claude-sonnet-4-6"],
                "claude-haiku-5-5": sonnet_5,
                "claude-haiku-4-5": sonnet_5 + ["claude-opus-4-6", "claude-sonnet-4-6"],
            }
            allowed_advisors = valid_advisors.get(executor_model, ["claude-opus-5"])

            adjusted_advisor_model = advisor_model
            if advisor_model not in allowed_advisors:
                adjusted_advisor_model = allowed_advisors[0]
                logger.warning(
                    f"Advisor '{advisor_model}' invalid for executor '{executor_model}'. "
                    f"Downgrading to '{adjusted_advisor_model}'"
                )

            advisor_tool: dict = {
                "type": "advisor_20260301",
                "name": "advisor",
                "model": adjusted_advisor_model,
            }
            if __user__["valves"].ADVISOR_MAX_USES > 0:
                advisor_tool["max_uses"] = __user__["valves"].ADVISOR_MAX_USES
            if __user__["valves"].ADVISOR_CACHING != "off":
                advisor_tool["caching"] = {
                    "type": "ephemeral",
                    "ttl": __user__["valves"].ADVISOR_CACHING,
                }
            claude_tools.append(advisor_tool)
            tool_names_seen.add("advisor")
            logger.debug(
                f"Added advisor tool: model={adjusted_advisor_model} "
                f"max_uses={__user__['valves'].ADVISOR_MAX_USES or 'unlimited'} "
                f"caching={__user__['valves'].ADVISOR_CACHING}"
            )

        # Inject native bash tool (bridged to Open Terminal's run_command)
        if bash_active:
            claude_tools.append({"type": "bash_20250124", "name": "bash"})
            tool_names_seen.add("bash")
            logger.debug("Added native bash tool (bridged to run_command)")

        # Inject native text editor tool (bridged to write_file + replace_file_content)
        if text_editor_active:
            claude_tools.append({
                "type": "text_editor_20250728",
                "name": "str_replace_based_edit_tool",
                "max_characters": self.valves.TEXT_EDITOR_MAX_CHARACTERS,
            })
            tool_names_seen.add("str_replace_based_edit_tool")
            logger.debug(
                f"Added native text_editor tool (bridged to write_file+replace_file_content, "
                f"max_characters={self.valves.TEXT_EDITOR_MAX_CHARACTERS})"
            )

        # Process user tools from __tools__ (these have callables for execution)
        if __tools__ and len(__tools__) > 0:
            for tool_name, tool_data in __tools__.items():
                if not isinstance(tool_data, dict) or "spec" not in tool_data:
                    logger.debug(f"Skipping invalid tool: {tool_name} - missing spec")
                    continue

                spec = tool_data["spec"]

                # Extract basic tool info
                name = spec.get("name", tool_name)

                # Skip if tool name already exists
                if name in tool_names_seen:
                    continue

                if name in anthropic_server_tool_names:
                    continue

                # OpenWebUI's Tool Search held it back; Claude finds it via search_tools.
                if name in owui_held_back:
                    continue

                # Skip if toolname starts with _ or __
                if name.startswith("_"):
                    logger.debug(f"Skipping private tool: {name}")
                    continue

                # Skip Open Terminal callables that are bridged to native
                # Claude bash / text_editor tools — they must not appear as
                # regular user tools or Claude will see duplicates.
                if name in terminal_hidden_names:
                    logger.debug(f"Skipping bridged Open Terminal tool: {name}")
                    continue

                description = spec.get("description", f"Tool: {name}")
                parameters = spec.get("parameters", {})

                # Convert OpenWebUI parameters to Claude input_schema format
                # OpenWebUI parameters are typically already in JSON Schema format
                input_schema = {
                    "type": "object",
                    "properties": parameters.get("properties", {}),
                }

                # Add required fields if they exist
                if "required" in parameters:
                    input_schema["required"] = parameters["required"]

                # Create Claude tool format
                claude_tool = {
                    "name": name,
                    "description": description,
                    "input_schema": input_schema,
                }

                user_tools.append(claude_tool)
                tool_names_seen.add(name)

            claude_tools.extend(sorted(user_tools, key=lambda t: t["name"]))

        user_excludes = normalize_tool_name_list(
            __user__["valves"].TOOL_SEARCH_EXCLUDE_TOOLS
        )
        # OpenWebUI marks its own tools in __tools__: tool_id "builtin:<name>",
        # Open Terminal "machine:<id>" (0.13.5+) or "terminal:<id>". Those this
        # pipe does not list, or listed only after a user may have saved the
        # valve, are excluded like the rest. Older names stay under the valve,
        # which is how a user opts one into deferral.
        user_excludes |= {
            name
            for name, tool in (__tools__ or {}).items()
            if (name not in OPENWEBUI_BUILTIN_TOOL_NAMES or name in OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4)
            and isinstance(tool, dict)
            and str(tool.get("tool_id") or "").startswith(("builtin:", "machine:", "terminal:"))
        }

        for claude_tool in claude_tools:
            # Check if tool should be deferred for tool search
            if (
                native_tool_search
                and claude_tool.get("name") in owui_deferred
                and claude_tool["name"] != forced_tool_name
            ):
                claude_tool["defer_loading"] = True
            elif native_tool_search:
                # Skip deferring if tool is in exclusion list, or if the caller
                # executes the tool itself. A passthrough tool is one the client
                # sent in body.tools and will run on its own; making the model
                # search for it first buys nothing and costs an extra round trip
                # before it can answer (#35).
                name = claude_tool["name"]
                if (
                    name not in api_tool_names
                    and name != forced_tool_name
                    and name not in user_excludes
                ):
                    # Calculate tool definition size (JSON representation)
                    tool_json = json.dumps(claude_tool)
                    tool_len = len(tool_json)
                    if len(tool_json) > __user__["valves"].TOOL_SEARCH_MAX_DESCRIPTION_LENGTH:
                        claude_tool["defer_loading"] = True
                    else:
                        logger.debug(f"Tool '{name}' will be loaded normally")

            # Add allowed_callers for programmatic tool calling (only if model supports it)
            # When enabled, tools can be called from code execution
            # With code_execution_20260120 explicitly in the tools list, we can safely
            # add allowed_callers even alongside dynamic filtering tools (20260209) —
            # the explicit code_execution_20260120 supersedes auto-injection.
            if self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
                model_info = self.get_model_info(actual_model_name)
                if model_info.get("supports_programmatic_calling", False):
                    # Only add to user-defined tools (not server tools like web_search, web_fetch, memory)
                    if "type" not in claude_tool:  # Server tools have a "type" field
                        claude_tool["allowed_callers"] = ["code_execution_20260120"]

            # Enable fine-grained tool streaming for user-defined tools
            # Streams tool input JSON without buffering, reducing latency for large inputs
            # GA on all models, no beta header required
            if "type" not in claude_tool:  # Only user-defined tools (not server tools)
                claude_tool["eager_input_streaming"] = True

        if any(tool.get("defer_loading", False) for tool in claude_tools):
            if __user__["valves"].TOOL_SEARCH_TYPE == "regex":
                tool_search_tool = {
                    "type": "tool_search_tool_regex_20251119",
                    "name": "tool_search_tool_regex",
                }
            else:  # bm25 (default)
                tool_search_tool = {
                    "type": "tool_search_tool_bm25_20251119",
                    "name": "tool_search_tool_bm25",
                }
            claude_tools.insert(0, tool_search_tool)

        logger.debug(f"Total tools converted: {len(claude_tools)}")
        for t in claude_tools:
            flags = []
            if t.get("defer_loading"):
                flags.append("DEFERRED")
            if t.get("allowed_callers"):
                flags.append(f"callers={t['allowed_callers']}")
            if t.get("type"):
                flags.append(f"type={t['type']}")
            if t.get("eager_input_streaming"):
                flags.append("eager_stream")
            logger.debug(f"  🔧 Tool: {t.get('name')} [{', '.join(flags) or 'normal'}]")

        return claude_tools, api_tool_names

    def _native_tool_search_active(self, actual_model_name: str, __user__: Dict[str, Any]) -> bool:
        """Claude's own tool search (defer_loading) applies to this request.

        Off under programmatic tool calling: deferred tools loaded via tool
        search may bypass allowed_callers enforcement.
        """
        if not __user__["valves"].ENABLE_TOOL_SEARCH:
            return False
        if self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
            return not self.get_model_info(actual_model_name).get("supports_programmatic_calling", False)
        return True

    async def _may_read_file(self, record: Any, user: Optional[dict]) -> bool:
        """OpenWebUI's own rule for reading a file: owner, admin, or shared with the user.

        File ids come from the client, and OpenWebUI checks them only where it
        reads a file itself (retrieval/utils.py), not before the pipe. Without
        its check, or without a known user, only the owner may read.
        """
        user_id = (user or {}).get("id")
        if not user_id:
            return False
        if record.user_id == user_id:
            return True
        try:
            from open_webui.utils.access_control.files import has_access_to_file

            return user.get("role") == "admin" or bool(
                await has_access_to_file(record.id, "read", self._owui_user(user))
            )
        except Exception as e:
            logger.warning(f"Access to file {record.id} could not be checked, only its owner may read it: {e}")
            return False

    async def _load_file(self, file_id: str, user: Optional[dict]) -> Any:
        """The file's record, or None if it does not exist or ``user`` may not read it."""
        record = await Files.get_file_by_id(file_id)
        if record and not await self._may_read_file(record, user):
            logger.warning(f"File {file_id} refused: the user may not read it")
            return None
        return record

    async def _drop_unreadable_files(
        self,
        files: Optional[List[Dict[str, Any]]],
        markers: List[str],
        user: Optional[dict],
        status: Any,
        told: set,
    ) -> tuple[List[Dict[str, Any]], List[str]]:
        """``files`` and ``markers`` without the files ``user`` may not read, telling the user once per file.

        Only for the message: every place that reads a file checks again (_load_file).
        """

        async def readable(file_id: Any, name: str) -> bool:
            """False for an existing file the user may not read."""
            if not FILES_AVAILABLE or not isinstance(file_id, str) or not file_id:
                return True
            if file_id in told:
                return False
            try:
                record = await Files.get_file_by_id(file_id)
            except Exception:
                return True  # nothing can be read then either
            if not record or await self._may_read_file(record, user):
                return True
            told.add(file_id)
            logger.warning(f"File {file_id} refused: the user may not read it")
            await status.notification(
                f"{name or 'A file'} was not sent to Claude: you do not have access to it.", type="warning"
            )
            return False

        kept_files = [
            f for f in files or [] if f.get("type") != "file" or await readable(f.get("id"), f.get("name", ""))
        ]
        kept_markers = []
        for entry in markers:
            parts = entry.split(":", 2)
            if len(parts) == 3 and parts[1] in ("pdf", "fctx", "upload"):
                file_id, _, name = unquote(parts[2]).partition(":")
                if not await readable(file_id, name):
                    continue
            kept_markers.append(entry)
        return kept_files, kept_markers

    async def _get_pdf_base64_from_file_id(
        self, file_id: str, user: Optional[dict] = None
    ) -> Optional[tuple[str, str]]:
        """
        Read a PDF file from storage and return base64 encoded data.

        Args:
            file_id: The OpenWebUI file ID
            user: The requesting user (``__user__``), who must be allowed to read it

        Returns:
            tuple[str, str]: (base64_data, filename) or None if not available
        """
        if not FILES_AVAILABLE:
            logger.warning("Files/Storage modules not available for PDF native upload")
            return None

        try:
            file = await self._load_file(file_id, user)
            if not file:
                logger.warning(f"File not found: {file_id}")
                return None

            # Check if it's a PDF
            content_type = file.meta.get("content_type", "")
            filename = file.meta.get("name", file.filename)

            if content_type != "application/pdf" and not filename.lower().endswith(
                ".pdf"
            ):
                logger.debug(f"File {file_id} is not a PDF: {content_type}")
                return None

            # Get file path from storage
            file_path = Storage.get_file(file.path)
            file_path = Path(file_path)

            if not file_path.is_file():
                logger.warning(f"PDF file not found on disk: {file_id}")
                return None

            # Request size limit: 128 MB on the first-party Claude API since
            # 2026-10-28, 20-32 MB on proxies and partner platforms. base64 adds
            # a third and the rest of the conversation shares the request.
            # ponytail: per-file cap only; several large PDFs in one chat can
            # still add up past the limit (API answers 413).
            if self.valves.ANTHROPIC_BASE_URL.rstrip("/") == self._DEFAULT_API_BASE:
                max_pdf_size = 64 * 1024 * 1024
            else:
                max_pdf_size = 25 * 1024 * 1024
            pdf_size = file_path.stat().st_size
            if pdf_size > max_pdf_size:
                logger.warning(f"PDF too large for native upload: {pdf_size} bytes")
                return None

            with open(file_path, "rb") as pdf_file:
                pdf_data = pdf_file.read()
                encoded_data = base64.b64encode(pdf_data).decode("utf-8")

            logger.debug(
                f"Successfully encoded PDF: {file_id} ({len(pdf_data)} bytes)"
            )
            return (encoded_data, filename)

        except Exception as e:
            logger.error(f"Error reading PDF file {file_id}: {e}")
            return None

    @staticmethod
    def _collect_file_ids(value: Any) -> List[str]:
        """Recursively collect file/id-like identifiers from a nested dict/list structure."""
        ids: List[str] = []
        if isinstance(value, dict):
            for key in ("id", "file_id"):
                file_id_value = value.get(key)
                if isinstance(file_id_value, str) and file_id_value:
                    ids.append(file_id_value)
            for key in ("file", "meta", "metadata"):
                nested = value.get(key)
                if nested is not None:
                    ids.extend(Pipe._collect_file_ids(nested))
        elif isinstance(value, list):
            for item in value:
                ids.extend(Pipe._collect_file_ids(item))
        return ids

    @staticmethod
    def _written_user_messages(processed_messages: List[Dict[str, Any]]) -> List[tuple[int, int]]:
        """(index among the user-role messages, position in the list) of every message the user wrote.

        OpenWebUI 0.13 puts hidden tool results (skill list, memories, attached
        knowledge) after the question; they arrive as a user message of
        tool_result blocks and are left out here. The index still counts them,
        so anchors stored by earlier versions keep pointing at the same message.
        """
        written: List[tuple[int, int]] = []
        index = -1
        for position, m in enumerate(processed_messages):
            if m.get("role") != "user":
                continue
            index += 1
            content = m.get("content")
            only_tool_results = (
                isinstance(content, list)
                and bool(content)
                and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)
            )
            if not only_tool_results:
                written.append((index, position))
        return written

    @classmethod
    def _resolve_full_context_anchors(
        cls,
        marker_kind: str,
        accept,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        include=None,
        legacy_idx: Optional[Dict[str, int]] = None,
    ) -> tuple[Dict[str, int], Dict[str, str]]:
        """Decide which user message each full-context file belongs to.

        Shared by the native-PDF path and the plain-text path: both must pin a
        file to the message it was attached to, because a block that moves to
        the newest message every turn rewrites the cache prefix every turn.

        Anchor priority per file:
          1) a marker persisted by an earlier pipe turn,
          2) ownership in OpenWebUI's raw ``message.files``,
          3) ``legacy_idx``, the index older versions stored for Files API
             uploads; it could name a tool result, then the message before it,
          4) the latest user message, for genuinely new uploads.

        Files known only from prior markers are re-included, because OpenWebUI
        does not reliably re-send full-context files in ``__files__`` on
        follow-up turns; dropping them would make the block vanish mid-history.

        ``accept`` filters by filename (PDF vs. everything else). ``include``
        picks the files of ``__files__`` that qualify at all (default: those
        the user attached with ``context == "full"``). Returns
        ``(file_id -> anchor_msg_idx, file_id -> filename)``, both ordered by
        (anchor, file_id) so the rendered block order cannot drift between turns
        just because the underlying dicts were populated from different sources.
        """
        prior_msg_idx: Dict[str, int] = {}
        prior_filename: Dict[str, str] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) < 3 or parts[1] != marker_kind:
                continue
            try:
                msg_idx = int(parts[0])
            except ValueError:
                continue
            decoded = unquote(parts[2])
            file_id_part, _, fname_part = decoded.partition(":")
            if file_id_part:
                prior_msg_idx[file_id_part] = msg_idx
                if fname_part:
                    prior_filename[file_id_part] = fname_part

        # The latest message the user wrote: a file does not belong to a tool result.
        written_msg_idx = [index for index, _ in cls._written_user_messages(processed_messages)]
        latest_user_msg_idx = written_msg_idx[-1] if written_msg_idx else 0

        raw_file_msg_idx: Dict[str, int] = {}
        if raw_messages:
            raw_user_msg_idx = -1
            for raw_msg in raw_messages:
                if not isinstance(raw_msg, dict) or raw_msg.get("role") != "user":
                    continue
                raw_user_msg_idx += 1
                for file_id in cls._collect_file_ids(raw_msg.get("files")):
                    # raw_messages keep tool results apart (role "tool")
                    if raw_user_msg_idx < len(written_msg_idx):
                        raw_file_msg_idx.setdefault(file_id, written_msg_idx[raw_user_msg_idx])
        for file_id, stored_idx in (legacy_idx or {}).items():
            before = [i for i in written_msg_idx if i <= stored_idx]
            raw_file_msg_idx.setdefault(file_id, before[-1] if before else latest_user_msg_idx)

        anchor: Dict[str, int] = {}
        filename: Dict[str, str] = {}

        for file in __files__ or []:
            if file.get("type") != "file" or not (
                include(file) if include else file.get("context") == "full"
            ):
                continue
            file_id = file.get("id")
            if not file_id:
                continue
            file_name = file.get("name", "")
            if not accept(file_name):
                continue
            anchor[file_id] = prior_msg_idx.get(
                file_id, raw_file_msg_idx.get(file_id, latest_user_msg_idx)
            )
            filename[file_id] = file_name

        for file_id, msg_idx in prior_msg_idx.items():
            if file_id in anchor:
                continue
            anchor[file_id] = msg_idx
            if file_id in prior_filename:
                filename[file_id] = prior_filename[file_id]

        ordered = sorted(anchor.items(), key=lambda kv: (kv[1], kv[0]))
        return (
            {fid: idx for fid, idx in ordered},
            {fid: filename[fid] for fid, _ in ordered if fid in filename},
        )

    async def _get_file_text_from_file_id(self, file_id: str, user: Optional[dict] = None) -> Optional[str]:
        """Return the plain text OpenWebUI extracted for a file, or None.

        This is the same content OpenWebUI itself injects into its ``<context>``
        template for a full-context file, so reading it here changes what the
        model sees only in position, not in substance -- and it keeps working on
        later turns, when the file is gone from ``__files__``.
        """
        if not FILES_AVAILABLE:
            return None
        try:
            file = await self._load_file(file_id, user)
        except Exception as e:
            logger.warning(f"Full-context text: could not load file {file_id}: {e}")
            return None
        if not file:
            return None
        data = getattr(file, "data", None)
        content = data.get("content") if isinstance(data, dict) else None
        if isinstance(content, str) and content.strip():
            return content.strip()
        return None

    @staticmethod
    async def _owui_always_full_context() -> bool:
        """OpenWebUI's admin switch "Always use full context" (rag.full_context)."""
        try:
            from open_webui.models.config import Config

            return bool(await Config.get("rag.full_context"))
        except Exception:
            return False

    async def _full_text_file_ids(
        self, __files__: Optional[List[Dict[str, Any]]], __metadata__: Optional[dict], user: Optional[dict] = None
    ) -> set:
        """Files whose whole extracted text OpenWebUI puts into the prompt.

        Either the user chose Full Context, the admin switch "Always use full
        context" is on, or the text is under OpenWebUI's full-text threshold
        (rag.full_context_char_threshold). The threshold is not recomputed here:
        ``__metadata__["sources"]`` holds what OpenWebUI actually injected, and a
        whole-file source is one document equal to the file's stored text, where
        retrieval yields chunks.

        The admin switch leaves ``context`` unset in the frontend (the toggle is
        hidden) and sends every chunk of a large file, so the stored text is the
        same content in one cacheable block. It never makes a PDF native: that
        stays the user's click, as in the UI.
        """
        always = await self._owui_always_full_context()
        ids = {
            f["id"]
            for f in __files__ or []
            if f.get("type") == "file"
            and f.get("id")
            and (f.get("context") == "full" or (always and not f.get("collection_name") and not f.get("docs")))
        }
        for source in (__metadata__ or {}).get("sources") or []:
            if not isinstance(source, dict):
                continue
            item = source.get("source") or {}
            file_id = item.get("id")
            docs = source.get("document") or []
            if item.get("type") != "file" or not file_id or file_id in ids or len(docs) != 1:
                continue
            text = await self._get_file_text_from_file_id(file_id, user)
            if text and isinstance(docs[0], str) and docs[0].strip() == text:
                ids.add(file_id)
        return ids

    @staticmethod
    def _native_pdf_ids(
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        """PDFs sent to Claude as native documents this turn: file_id -> filename.

        Those attached with "Use Full Document" (``context == "full"``). A file
        keeps the form its first marker gave it (``pdf`` or ``fctx``), so
        switching USE_PDF_NATIVE_UPLOAD mid-chat neither sends it twice nor
        rewrites the cached prefix.
        """
        prior: Dict[str, tuple] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) < 3 or parts[1] not in ("pdf", "fctx"):
                continue
            file_id, _, name = unquote(parts[2]).partition(":")
            if file_id:
                prior.setdefault(file_id, (parts[1], name))

        native = {fid: name for fid, (kind, name) in prior.items() if kind == "pdf"}
        for f in __files__ or []:
            file_id = f.get("id")
            name = f.get("name", "")
            if (
                f.get("type") == "file"
                and file_id
                and file_id not in prior
                and f.get("context") == "full"
                and name.lower().endswith(".pdf")
                and not f.get("collection_name")
                and not f.get("docs")
            ):
                native[file_id] = name
        return native

    async def _get_full_context_texts(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        exclude_pdfs: bool = True,
        full_text_ids: Optional[set] = None,
        native_pdf_ids: Optional[set] = None,
        user: Optional[dict] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str], List[str]]:
        """Turn non-native full-context uploads into anchored, cacheable text blocks.

        A file uploaded with Full Context arrives inside OpenWebUI's
        ``### Task: ... <context><source>...`` template, merged into the last
        user message. The cache-control pass has to treat that template as
        volatile -- for retrieved RAG chunks it genuinely is, they are re-ranked
        against every new question -- so the breakpoint lands *before* it and the
        file is re-sent uncached on every single turn. For a 2 MB EPUB that is
        the whole book, every turn.

        A full-context file is not volatile, though: it is the entire file, the
        same bytes each turn. So it gets the same treatment PDFs already get --
        anchored to the user message it was attached to, placed ahead of the
        prose, and cut out of the RAG template by the caller. From there the
        existing breakpoint covers it and the book is written to cache once.

        Returns ``(anchor_msg_idx -> blocks, markers, filenames)``; the filenames
        are what the caller must strip from the RAG template.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        filenames: List[str] = []

        if not FILES_AVAILABLE:
            return blocks_by_user_msg, markers, filenames

        include = None
        if full_text_ids is not None:
            # Whole files OpenWebUI injects: chosen by the user or under its
            # full-text threshold. Native PDFs are sent as documents instead.
            include = lambda f: f.get("id") in full_text_ids and f.get("id") not in (native_pdf_ids or ())
        anchors, names = self._resolve_full_context_anchors(
            "fctx",
            lambda name: not (exclude_pdfs and name.lower().endswith(".pdf")),
            __files__,
            previous_marker_metadata,
            processed_messages,
            raw_messages,
            include=include,
        )

        for file_id, anchor_msg_idx in anchors.items():
            content = await self._get_file_text_from_file_id(file_id, user)
            if not content:
                continue
            title = names.get(file_id) or file_id
            blocks_by_user_msg.setdefault(anchor_msg_idx, []).append(
                {
                    "type": "text",
                    "text": f'<source name="{title}">\n{content}\n</source>',
                }
            )
            filenames.append(title)
            markers.append(
                self._create_metadata_marker(
                    "fctx", f"{file_id}:{title}", messagenum=anchor_msg_idx
                )
            )

        if filenames:
            logger.debug(
                f"📎 Full-context text: anchored {len(filenames)} file(s) as cacheable blocks"
            )
        return blocks_by_user_msg, markers, filenames

    async def _get_full_context_pdfs(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        native_pdf_ids: Optional[set] = None,
        user: Optional[dict] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str]]:
        """
        Extract PDFs from __files__ that should be uploaded as native documents.

        Each PDF is anchored to the user-message it was first attached to so that
        the byte-prefix of the conversation stays cache-stable across turns. New
        PDFs are anchored to the most recent user message; PDFs that were already
        anchored on previous turns are restored at the same anchor index by
        re-loading the base64 from disk.

        Args:
            __files__: List of file objects from OpenWebUI (current turn).
            previous_marker_metadata: Marker entries extracted from the prior
                assistant message. Each entry is "msg_idx:id:url_encoded_value".
            processed_messages: Full message list — used to count user messages
                and decide where to anchor new PDFs.
            raw_messages: Original OpenWebUI messages. Historical user messages
                can carry a `files` list, which is the most reliable source for
                restoring the original PDF attachment turn when OpenWebUI keeps
                passing old full-context files in `__files__`.

        Returns:
            tuple:
              - dict[int, list[dict]] mapping user_msg_index → list of document
                blocks to prepend to that message's content.
              - list of metadata markers (already formatted strings) that should
                be appended to the next assistant text response.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []

        if not FILES_AVAILABLE:
            return blocks_by_user_msg, markers

        pdf_anchor, pdf_filename = self._resolve_full_context_anchors(
            "pdf",
            lambda name: name.lower().endswith(".pdf"),
            __files__,
            previous_marker_metadata,
            processed_messages,
            raw_messages,
            include=None if native_pdf_ids is None else (lambda f: f.get("id") in native_pdf_ids),
        )

        for file_id, anchor_msg_idx in pdf_anchor.items():
            # Re-load base64 every turn (Anthropic native PDF blocks have no
            # file-id reuse; the bytes must be present for the cache prefix to
            # remain stable)
            result = await self._get_pdf_base64_from_file_id(file_id, user)
            if not result:
                continue
            encoded_data, filename = result
            title = pdf_filename.get(file_id) or filename

            blocks_by_user_msg.setdefault(anchor_msg_idx, []).append(
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": encoded_data,
                    },
                    "title": title,
                }
            )
            markers.append(
                self._create_metadata_marker(
                    "pdf", f"{file_id}:{title}", messagenum=anchor_msg_idx
                )
            )

        return blocks_by_user_msg, markers

    async def _save_output_file(
        self,
        file_id: str,
        api_key: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Copy a file Claude made from the Files API to OpenWebUI; its entry for a message's file list."""
        try:
            import hashlib
            import io
            import uuid

            client = self._build_anthropic_client(api_key)

            # Get file metadata first
            file_meta = await client.beta.files.retrieve_metadata(file_id=file_id)
            filename = getattr(file_meta, "filename", file_id) or file_id

            # Download file content (async binary response — .read() is a coroutine)
            response = await client.beta.files.download(file_id=file_id)
            content = await response.read()

            # Save to OpenWebUI storage. upload_file(file: BinaryIO, filename, tags)
            # returns a (contents, file_path) tuple; tags is required.
            owui_file_id = str(uuid.uuid4())
            storage_filename = f"code_exec_{owui_file_id}_{filename}"
            _, file_path = Storage.upload_file(io.BytesIO(content), storage_filename, {})

            mime = getattr(file_meta, "mime_type", None) or "application/octet-stream"
            # OpenWebUI's preview shows the stored text of text files.
            is_text = mime.startswith("text/") or mime == "application/json"
            data = {"content": content.decode("utf-8", "replace").replace("\x00", "")} if is_text else {}

            # Create OpenWebUI file record
            file_hash = hashlib.sha256(content).hexdigest()
            await Files.insert_new_file(
                user_id=user_id,
                form_data=type("FileForm", (), {
                    "model_dump": lambda self_: {
                        "id": owui_file_id,
                        "hash": file_hash,
                        "filename": filename,
                        "path": file_path,
                        "data": data,
                        "meta": {
                            "content_type": mime,
                            "size": len(content),
                            "source": "anthropic_code_execution",
                            "anthropic_file_id": file_id,
                        },
                    }
                })(),
            )

            is_image = mime.startswith("image/")
            return {
                "type": "image" if is_image else "file",
                "id": owui_file_id,
                "url": f"/api/v1/files/{owui_file_id}/content" if is_image else owui_file_id,
                "name": filename,
                "size": len(content),
                "content_type": mime,
            }

        except Exception as e:
            logger.error(f"Failed to download file {file_id}: {e}")
            return None

    @staticmethod
    def _insert_file_blocks(
        processed_messages: List[Dict[str, Any]], blocks_by_user_msg: Dict[int, List[Dict[str, Any]]]
    ) -> None:
        """Put each block list at the start of its user message, after any tool results (the API wants those first)."""
        user_messages = [m for m in processed_messages if m["role"] == "user"]
        for index, blocks in blocks_by_user_msg.items():
            if index >= len(user_messages):
                continue
            msg = user_messages[index]
            content = msg["content"]
            if isinstance(content, str):
                content = [{"type": "text", "text": content}]
            at = 0
            while at < len(content) and content[at].get("type") == "tool_result":
                at += 1
            msg["content"] = content[:at] + blocks + content[at:]

    def _effective_api_key(self, user: Optional[dict]) -> str:
        """The key this user's requests go out with: their own, else the admin's (may be encrypted)."""
        own = getattr((user or {}).get("valves"), "ANTHROPIC_API_KEY", "") or ""
        return own.strip() or self.valves.ANTHROPIC_API_KEY

    def _api_key_scope(self, api_key: str) -> str:
        """Short one-way fingerprint of key, endpoint and workspace.

        Anthropic's files and containers exist only in the key's workspace.
        """
        import hashlib

        parts = (
            decrypt_valve_secret(api_key).strip(),
            self.valves.ANTHROPIC_BASE_URL.strip().rstrip("/") or self._DEFAULT_API_BASE,
            (self.valves.ANTHROPIC_WORKSPACE_ID or "").strip(),
        )
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]

    async def _process_files_api_data(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        processed_messages: List[Dict[str, Any]],
        previous_marker_metadata: Optional[List[str]] = None,
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        user: Optional[dict] = None,
        container_since: Optional[int] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str], Dict[str, str]]:
        """Upload the attached files to Anthropic's Files API for code execution.

        Every attached file counts, with or without Use Full Document; images
        go through vision and knowledge collections stay with OpenWebUI. The
        OpenWebUI file's metadata caches one Anthropic file id per key scope;
        an ``anthropic_file_id`` of older versions does not say which key it
        belongs to, so such a file is uploaded once more. A marker
        pins each file to the message it was attached to, like the PDFs and
        texts above.

        A new container only mounts the uploads of the newest message (measured
        2026-12-23), so a file the current container lacks is also put there.
        That copy stays in its message on later turns, with a marker of its own:
        taking it out again would rewrite the cached prefix and invalidate the
        thinking signed behind it. Chats in which Claude never runs code gain
        one small block per file and turn.

        ``container_since``: how many messages the request had that created the
        container this one reuses (the number in the first marker of that
        container); None if there is no usable container.

        Returns ``(anchor_msg_idx -> container_upload blocks, markers,
        file_id -> filename)``. A file that is not in the last one was not
        uploaded; the user has been told.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        uploaded: Dict[str, str] = {}
        status = StatusEmitter(__event_emitter__)

        api_key = self._effective_api_key(user)
        scope = self._api_key_scope(api_key)

        async def failed(name: str, reason: str) -> None:
            """Tell the user that a file did not reach Claude's container."""
            # An HTTP library may quote a header it rejects.
            reason = reason.replace(decrypt_valve_secret(api_key).strip() or "\0", "[API key]")
            logger.error(f"Files API upload of {name} failed: {reason}")
            await status.notification(f"{name} could not be uploaded to Anthropic: {reason[:200]}", type="warning")

        import io

        records: Dict[str, Any] = {}
        legacy_idx: Dict[str, int] = {}
        for file in __files__ or []:
            file_id = file.get("id")
            # A plain upload may name its own collection, file-<id>.
            if (
                file.get("type") != "file"
                or not file_id
                or file.get("docs")
                or file.get("collection_name") not in (None, "", f"file-{file_id}")
            ):
                continue
            record = await self._load_file(file_id, user)
            meta = (record.meta if record else None) or {}
            content_type = file.get("content_type") or meta.get("content_type") or ""
            if content_type.startswith("image/"):
                continue
            records[file_id] = record
            if isinstance(meta.get("anthropic_file_msg_idx"), int):
                legacy_idx[file_id] = meta["anthropic_file_msg_idx"]

        anchors, names = self._resolve_full_context_anchors(
            "upload",
            lambda name: True,
            __files__,
            previous_marker_metadata or [],
            processed_messages,
            raw_messages,
            include=lambda f: f.get("id") in records,
            legacy_idx=legacy_idx,
        )
        client = self._build_anthropic_client(api_key)

        pinned: Dict[str, set] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) == 3 and parts[1] == "upload" and parts[0].isdigit():
                pinned.setdefault(unquote(parts[2]).partition(":")[0], set()).add(int(parts[0]))
        written = self._written_user_messages(processed_messages)
        newest = written[-1][0] if written else 0
        # The container holds what the message it was created for, or a later one, brought along.
        mounted_from = None
        if container_since is not None:
            mounted_from = max((index for index, position in written if position < container_since), default=0)

        for file_id in sorted(anchors):
            record = records[file_id] if file_id in records else await self._load_file(file_id, user)
            name = names.get(file_id) or getattr(record, "filename", None) or file_id
            if not record:
                await failed(name, "the file no longer exists or you do not have access to it.")
                continue
            cached = (record.meta or {}).get("anthropic_file_ids")
            cached = cached if isinstance(cached, dict) else {}
            anthropic_file_id = cached.get(scope)
            if not anthropic_file_id:
                try:
                    file_path = Storage.get_file(record.path)
                    if not file_path or not Path(file_path).is_file():
                        await failed(name, "the file is missing in Open WebUI's storage.")
                        continue
                    with open(file_path, "rb") as f:
                        file_content = f.read()
                    await status.activity(f"☁️ Uploading {name}...")
                    upload_result = await client.beta.files.upload(file=(name, io.BytesIO(file_content)))
                    anthropic_file_id = upload_result.id
                    await Files.update_file_metadata_by_id(
                        file_id, {"anthropic_file_ids": {**cached, scope: anthropic_file_id}}
                    )
                    logger.info(f"☁️ Uploaded {file_id} → {anthropic_file_id}")
                    await status.complete(f"☁️ Uploaded {name}")
                except Exception as e:
                    await failed(name, str(e))
                    continue

            known = pinned.get(file_id, set())
            places = known or {anchors[file_id]}
            if mounted_from is None or max(places) < mounted_from:
                places = places | {newest}
            for msg_idx in sorted(places):
                blocks_by_user_msg.setdefault(msg_idx, []).append(
                    {"type": "container_upload", "file_id": anthropic_file_id}
                )
                if msg_idx not in known:
                    markers.append(self._create_metadata_marker("upload", f"{file_id}:{name}", messagenum=msg_idx))
            uploaded[file_id] = name

        return blocks_by_user_msg, markers, uploaded

    async def _validate_and_get_skills(
        self,
        skill_names: List[str],
        api_key: str,
        __event_emitter__: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Validate user-specified skill names against the Anthropic List Skills API.

        Skills can be specified as:
        - Anthropic skills: Short names like "pptx", "xlsx", "docx", "pdf"
        - Custom skills: Full IDs like "skill_01AbCdEfGhIjKlMnOpQrStUv"

        Validation results are cached per API key to avoid repeated API calls.

        Args:
            skill_names: List of skill names/IDs from user's SKILLS valve
            api_key: Anthropic API key
            __event_emitter__: Optional event emitter for status updates

        Returns:
            List of validated skill configurations for the container parameter
        """
        if not skill_names:
            return []

        status = StatusEmitter(__event_emitter__) if __event_emitter__ else None

        async def emit_status(description: str, *, done: bool = False, hidden: bool | None = None) -> None:
            """Emit a status update via StatusEmitter."""
            if status:
                await status.emit(description, done=done, hidden=hidden)

        async def emit_notification(content: str, *, type: str = "warning") -> None:
            """Emit a notification via StatusEmitter."""
            if status:
                await status.notification(content, type=type)

        # Initialize cache for this API key if needed
        if api_key not in self._validated_skills_cache:
            self._validated_skills_cache[api_key] = {}

        cache = self._validated_skills_cache[api_key]

        # Check which skills need validation
        skills_to_validate = [s for s in skill_names if s not in cache]

        # If we have skills to validate, fetch from API
        if skills_to_validate:
            logger.debug(
                f"🔧 Validating {len(skills_to_validate)} skills via API: {skills_to_validate}"
            )

            await emit_status("🔧 Validating Skills...", hidden=True)

            try:
                client = self._build_anthropic_client(api_key)

                # Fetch all available skills
                available_skills = {}

                def index_skill(info: dict[str, Any]) -> None:
                    """Index a skill under its id/display_title and common format aliases (xlsx/pptx/docx/pdf)."""
                    skill_id = info.get("id", "")
                    display_title = info.get("display_title", "") or skill_id
                    for key in (skill_id, skill_id.lower(), display_title.lower()):
                        if key:
                            available_skills[key] = info
                    haystack = f"{skill_id} {display_title}".lower()
                    if "xlsx" in haystack or "excel" in haystack or "spreadsheet" in haystack:
                        available_skills.setdefault("xlsx", info)
                    if "pptx" in haystack or "powerpoint" in haystack or "presentation" in haystack:
                        available_skills.setdefault("pptx", info)
                    if "docx" in haystack or "word" in haystack or "document" in haystack:
                        available_skills.setdefault("docx", info)
                    if "pdf" in haystack:
                        available_skills.setdefault("pdf", info)

                # Fetch Anthropic skills
                try:
                    anthropic_skills = await client.beta.skills.list(
                        source="anthropic", betas=["skills-2025-10-02"]
                    )
                    for skill in anthropic_skills.data:
                        # Store by both id and display_title for flexible matching
                        info = {
                            "id": skill.id,
                            "type": "anthropic",
                            "source": "anthropic",
                            "display_title": getattr(skill, "display_title", skill.id),
                            "latest_version": getattr(
                                skill, "latest_version", "latest"
                            ),
                        }
                        index_skill(info)
                except Exception as e:
                    logger.warning(f"Failed to fetch Anthropic skills: {e}")

                # Fetch custom skills
                try:
                    custom_skills = await client.beta.skills.list(
                        source="custom", betas=["skills-2025-10-02"]
                    )
                    for skill in custom_skills.data:
                        info = {
                            "id": skill.id,
                            "type": "custom",
                            "source": "custom",
                            "display_title": getattr(skill, "display_title", skill.id),
                            "latest_version": getattr(
                                skill, "latest_version", "latest"
                            ),
                        }
                        index_skill(info)
                except Exception as e:
                    logger.warning(f"Failed to fetch custom skills: {e}")

                logger.debug(f"🔧 Found {len(available_skills)} available skills")

                # Validate each skill
                for skill_name in skills_to_validate:
                    skill_lower = skill_name.lower().strip()

                    # Try exact match first
                    if skill_name in available_skills:
                        cache[skill_name] = available_skills[skill_name]
                        logger.debug(f"✓ Validated skill '{skill_name}' (exact match)")
                    # Try lowercase match
                    elif skill_lower in available_skills:
                        cache[skill_name] = available_skills[skill_lower]
                        logger.debug(
                            f"✓ Validated skill '{skill_name}' (case-insensitive match)"
                        )
                    else:
                        # Mark as invalid
                        cache[skill_name] = None
                        logger.warning(
                            f"✗ Invalid skill '{skill_name}' - not found in available skills"
                        )

            except Exception as e:
                logger.error(f"Failed to validate skills: {e}")
                # Mark all as failed validation
                for skill_name in skills_to_validate:
                    cache[skill_name] = None

        # Build the validated skills list
        validated_skills = []
        invalid_skills = []

        for skill_name in skill_names:
            skill_info = cache.get(skill_name)
            if skill_info:
                requested_short_id = skill_name.lower().strip()
                skill_id = (
                    requested_short_id
                    if skill_info.get("type") == "anthropic"
                    and requested_short_id in {"pptx", "xlsx", "docx", "pdf"}
                    else skill_info["id"]
                )
                validated_skills.append(
                    {
                        "type": skill_info["type"],
                        "skill_id": skill_id,
                        "version": "latest",
                    }
                )
            else:
                invalid_skills.append(skill_name)

        if invalid_skills:
            await emit_notification(
                f"⚠️ Invalid Anthropic API Skills ignored: {', '.join(invalid_skills)}. "
                "These are Anthropic API Skills, not OpenWebUI Skills."
            )

        logger.debug(f"🔧 Returning {len(validated_skills)} validated skills")
        return validated_skills

    def _remove_sources_from_rag(
        self, rag_content: str, filenames_to_remove: List[str]
    ) -> str:
        """
        Remove specific <source> tags from RAG content by filename.

        Args:
            rag_content: RAG message with <context> and <source> tags
            filenames_to_remove: List of filenames to remove from RAG sources

        Returns:
            str: RAG content with specified sources removed, or empty string if all sources removed
        """
        if not filenames_to_remove:
            return rag_content

        # Remove each source tag that matches the filenames
        modified = rag_content
        for filename in filenames_to_remove:
            # Match source tags with this filename in the name attribute
            # Need to escape the filename for regex but match it exactly
            pattern = re.compile(
                rf'<source[^>]*name="{re.escape(filename)}"[^>]*>.*?</source>\s*',
                re.DOTALL,
            )
            modified = pattern.sub("", modified)

        # Check if all sources were removed (only <context></context> or empty context remains)
        if PATTERN_EMPTY_CONTEXT.search(modified) or not PATTERN_SOURCE_TAGS.search(
            modified
        ):
            # All sources removed - remove entire RAG template
            logger.debug(f"📋 RAG: All sources removed, clearing entire RAG message")
            return ""

        logger.debug(
            f"📋 RAG: Removed {len(filenames_to_remove)} source(s) from RAG content"
        )
        return modified

    def _remove_specific_sources_from_rag_message(
        self,
        processed_messages: List[Dict[str, Any]],
        filenames_to_remove: List[str],
    ) -> None:
        """
        Remove specific sources from RAG messages by filename.
        Only removes the sources matching the given filenames, keeps other sources.
        If all sources are removed, the entire RAG template is removed.

        Args:
            processed_messages: List of messages to process
            filenames_to_remove: List of filenames whose sources should be removed from RAG
        """
        if not filenames_to_remove:
            return

        # Find the last user message with RAG content
        for i in range(len(processed_messages) - 1, -1, -1):
            msg = processed_messages[i]
            if msg.get("role") != "user":
                continue

            content = msg.get("content")
            if not isinstance(content, list):
                continue

            modified = False
            new_content: List[Dict[str, Any]] = []

            for block in content:
                if block.get("type") != "text":
                    new_content.append(block)
                    continue

                text = block.get("text", "")
                match = PATTERN_RAG_MESSAGE.search(text)
                if match:
                    start, end = match.span()
                elif "<source id=" in text and block is content[-1]:
                    # The trailing block _split_rag_into_trailing_block cut off
                    # via the metadata signal, from a template the pattern does
                    # not know: the whole block is the template.
                    start, end = 0, len(text)
                else:
                    new_content.append(block)
                    continue

                # Found RAG content - extract and modify it
                rag_content = text[start:end]
                modified_rag = self._remove_sources_from_rag(
                    rag_content, filenames_to_remove
                )

                if not modified_rag:
                    # All sources removed - remove entire RAG block
                    new_text = text[:start] + text[end:]
                    logger.debug(
                        f"📋 RAG: Removed entire RAG block (all sources matched)"
                    )
                else:
                    # Some sources remain - update with modified RAG
                    new_text = text[:start] + modified_rag + text[end:]
                    logger.debug(
                        f"📋 RAG: Kept partial RAG content (some sources remain)"
                    )

                # Strip whitespace to prevent cache invalidation from leftover newlines
                new_text = new_text.strip()
                if new_text:
                    new_block = dict(block)
                    new_block["text"] = new_text
                    new_content.append(new_block)

                modified = True

            if modified:
                processed_messages[i]["content"] = new_content
                return  # Only process the first matching user message

    def _extract_and_remove_memories(self, text: str) -> tuple[str, Optional[str]]:
        """
        Extract memories injected by the OpenWebUI Memory System out of the system
        prompt and remove them from it.

        Two injection formats are recognised, because OpenWebUI changed shape:
          * ``<memory_context>...</memory_context>`` (current, utils/memory.py) —
            can sit anywhere in the system message.
          * ``\nUser Context:\n...`` (legacy) — runs to the end of the string.

        Both are re-retrieved and re-ranked per request, so they are never stable
        across turns. Leaving them in ``system`` costs a full prefix rewrite every
        turn (the API reports it as cache_miss_reason=system_changed); the caller
        relocates the return value to the last user message instead.

        Returns:
            tuple[str, Optional[str]]: (cleaned_text, extracted_context)
            - cleaned_text: Original text with all memory blocks removed (stripped)
            - extracted_context: The extracted memories with label, or None if none found
        """
        # Fast path: two substring scans are far cheaper than two regex scans,
        # and presence of the marker is the ground truth. Deliberately *not*
        # gated on a config flag — OpenWebUI decides to inject based on the
        # request's `features.memory` plus an admin-level ConfigVar, neither of
        # which the pipe can observe reliably. A gate that disagrees with what
        # actually arrived is what broke the cache in the first place.
        if "<memory_context>" not in text and "User Context:" not in text:
            return text.strip(), None

        extracted_parts: list[str] = []

        # <memory_context> may appear anywhere; strip every occurrence.
        def _take_memory_context(match) -> str:
            content = match.group(1).strip()
            if content:
                extracted_parts.append(content)
            return ""

        cleaned_text = PATTERN_MEMORY_CONTEXT.sub(_take_memory_context, text)

        # Legacy tail form.
        match = PATTERN_USER_CONTEXT.search(cleaned_text)
        if match:
            context_content = match.group(1).strip()
            if context_content:
                extracted_parts.append(f"User Context:\n{context_content}")
            # Remove "\nUser Context:\n" and everything after it
            cleaned_text = cleaned_text[: match.start()]

        extracted_context = "\n\n".join(extracted_parts) if extracted_parts else None
        return cleaned_text.strip(), extracted_context

    # Counted from the container's creation. The API's expires_at must not be used
    # here: it is a rolling value about an hour after the last use, and a container
    # comes back under its id, with its files, long after that (measured 2026-12-23).
    # The real limit is 30 days after creation (docs, "Container reuse"); one day is
    # the margin, because a request with a dead id may get no error: Claude then
    # just has no shell and no files.
    CONTAINER_LIFETIME_SECONDS = 29 * 24 * 3600

    def _container_signature(self, user: Optional[dict], container: str) -> str:
        """Ties ``valid_until:container_id`` to the user and the API key; "" when that is impossible.

        Containers belong to the API key's workspace, so the API lets every
        user of the pipe into them, and the marker sits in the chat text: a
        cloned or edited chat can name somebody else's container.
        """
        secret = os.environ.get("WEBUI_SECRET_KEY", "").strip()
        user_id = str((user or {}).get("id") or "")
        if not (secret and user_id):
            return ""
        try:
            scope = self._api_key_scope(self._effective_api_key(user))
        except ValueError:  # the stored key cannot be decrypted
            return ""
        message = "\0".join(("anthropic-container", user_id, scope, container))
        return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()

    def _container_marker_value(self, user: Optional[dict], container_id: str) -> str:
        """``signature:valid_until:container_id`` for a new container, "" when it cannot be signed."""
        container = f"{int(time.time()) + self.CONTAINER_LIFETIME_SECONDS}:{container_id}"
        signature = self._container_signature(user, container)
        return f"{signature}:{container}" if signature else ""

    def _own_container_id(self, user: Optional[dict], marker_value: str) -> Optional[str]:
        """The container id of a marker written for this user and key, else None (also when it is too old)."""
        signature, _, container = marker_value.partition(":")
        expected = self._container_signature(user, container)
        if not expected or not hmac.compare_digest(signature.encode(), expected.encode()):
            return None
        valid_until, _, container_id = container.partition(":")
        return container_id if int(valid_until) > time.time() else None

    def _create_metadata_marker(self, id: str, value: str, messagenum: int = 0) -> str:
        """Build a URL-encoded inline metadata marker string for embedding in assistant text."""
        # URL-encode to handle special characters
        encoded_value = quote(value, safe="")
        return f" [](anthropic:{messagenum}:{id}:{encoded_value}) "

    def _extract_metadata_marker_from_message(self, message) -> List[str]:
        """
        Extract Anthropic metadata from the LAST assistant message in conversation.
        """
        metadata: List[str] = []
        if not isinstance(message, dict):
            return metadata
        if message.get("role") == "assistant":
            text = None
            content = message.get("content")
            if isinstance(content, list):
                # Join all text blocks for searching, but also update blocks in-place
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        block_text = block.get("text", "")
                        matches = self.METADATA_PATTERN.findall(block_text)
                        for match in matches:
                            metadata.append(match)
                        # Remove all metadata markers from this block
                        cleaned_text = self.METADATA_PATTERN.sub("", block_text)
                        block["text"] = cleaned_text
            elif isinstance(content, str):
                matches = self.METADATA_PATTERN.findall(content)
                for match in matches:
                    metadata.append(match)
                # Remove all metadata markers from the string
                message["content"] = self.METADATA_PATTERN.sub("", content)
        return metadata

    @staticmethod
    def _encode_block_payload(payload: Any) -> str:
        """Base64-encode a server-tool block payload (JSON) for byte-exact
        round-trip through OpenWebUI storage."""
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return base64.b64encode(raw.encode("utf-8")).decode("ascii")

    @staticmethod
    def _decode_block_payload(payload_b64: str) -> Optional[Any]:
        """Decode a base64-encoded JSON payload. Returns None on failure."""
        try:
            block = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
            return without_file_refs(block) if _is_result_block(block) else block
        except Exception:
            return None

    @staticmethod
    def _block_visibility_key(name: str) -> str:
        """Map a tool name or *_tool_result block type onto its visibility key.

        A single logical block reaches the formatters under several names
        (`tool_search_tool_bm25` for the call, `tool_search_tool_result` for the
        result), but the user hides *one* concept. Normalising here keeps the
        HIDE_BLOCKS valve spelled in concepts rather than wire names.
        """
        key = name[: -len("_tool_result")] if name.endswith("_tool_result") else name
        if key.startswith("tool_search"):
            return "tool_search"
        # bash_code_execution / text_editor_code_execution are variants of the
        # same user-facing concept; hiding "code_execution" must cover all three.
        if key.endswith("code_execution"):
            return "code_execution"
        return key

    def _is_block_hidden(self, name: str) -> bool:
        """True when HIDE_BLOCKS opts this block concept out of visible rendering.

        Read from the request-scoped HIDDEN_BLOCKS ContextVar, which pipe() fills
        from the requesting user's UserValves — hiding a collapsible is a personal
        display preference, not an admin-wide one.
        """
        if SLIM_OUTPUT.get():
            return True
        hidden = HIDDEN_BLOCKS.get()
        if not hidden:
            return False
        return self._block_visibility_key(name) in hidden

    @staticmethod
    def _parse_hidden_blocks(raw: Any) -> frozenset:
        """Normalize the HIDE_BLOCKS valve into a set of block concept keys.

        The valve is a multiselect (``list[str]``) since v0.9.25. Values saved
        under the previous comma-separated ``str`` form are still accepted so an
        upgrade does not silently drop a user's preference.
        """
        if isinstance(raw, str):
            raw = raw.split(",")
        if not raw:
            return frozenset()
        return frozenset(str(part).strip() for part in raw if str(part).strip())

    def _format_hidden_block(self, payloads: list, label_id: str = "") -> str:
        """Render API blocks as an invisible, replay-stable markdown carrier.

        A markdown *link reference definition* is consumed by the tokenizer into
        the link table and produces no token at all, so OpenWebUI renders exactly
        nothing — unlike an HTML comment (shown as escaped text) or an empty
        `[](...)` link (an empty paragraph taking vertical space). The payload
        rides in the destination, which may not contain spaces; base64 satisfies
        that. Read back by ``PATTERN_HIDDEN_BLOCK`` on replay.

        The leading BLANK line is load-bearing, and a single newline is not
        enough: with only one, markdown absorbs the definition into the
        preceding paragraph as a lazy continuation line and renders the whole
        payload as visible text. Verified against marked 9.1.6 with OpenWebUI's
        `breaks: true` — "prose\\n[def]" leaks, "prose\\n\\n[def]" yields no token.
        """
        if SLIM_OUTPUT.get():
            # Nothing will ever replay this run, and the parent agent pays for
            # every byte of it. Drop the carrier entirely.
            return ""
        suffix = f"-{re.sub(r'[^A-Za-z0-9_]', '', label_id)}" if label_id else ""
        return f"\n\n[anthropic-hidden{suffix}]: #{self._encode_block_payload(payloads)}\n"

    @staticmethod
    def _stringify_terminal_result(result: Any) -> str:
        """Normalize Open Terminal callable results to a plain string.

        ``execute_tool_server`` returns a ``(data, headers)`` tuple where
        ``headers`` is a ``CIMultiDictProxy`` (not JSON-serializable). The
        OpenWebUI middleware unpacks ``[0]`` before dumping; we do the same
        here, then JSON-encode the data half.
        """
        if isinstance(result, tuple) and result:
            result = result[0]
        if isinstance(result, str):
            return result
        try:
            return json.dumps(result, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            return str(result)

    async def _emit_terminal_event(
        self,
        emitter: Optional[Callable],
        event_type: str,
        path: str = "",
    ) -> None:
        """Emit a ``terminal:*`` UI event so Open Terminal refreshes the panel.

        Mirrors OpenWebUI's ``terminal_event_handler``: run_command → empty
        data, file ops → ``{"path": ...}``. Best-effort — event emission must
        never break tool execution, so failures are swallowed.
        """
        if not emitter:
            return
        data = {"path": path} if path else {}
        try:
            await emitter({"type": f"terminal:{event_type}", "data": data})
        except Exception:
            logger.debug("terminal:%s event emit failed", event_type, exc_info=True)

    async def _dispatch_bash_tool(
        self,
        tool_input: dict,
        __tools__: dict,
        emitter: Optional[Callable] = None,
    ) -> str:
        """Bridge native bash tool calls to Open Terminal's run_command callable.

        Open Terminal's `run_command` returns a process descriptor. While its
        status is "running" (after `wait` seconds, up to 300), the rest of the
        output has to be polled via ``get_process_status``. This wrapper hides
        that from the model: it polls until the process completes (or times
        out) and returns one result string. In a saved chat on OpenWebUI 0.14+
        a running command is left to OpenWebUI, see ``_run_terminal_command``.

        - {command: "..."}  → run_command + poll until done.
        - {restart: true}   → no native restart endpoint exists; reset CWD via `cd ~`.
        """
        try:
            run_cmd = __tools__.get("run_command", {}).get("callable")
            if not run_cmd:
                return "Error: run_command callable is not available."
            if tool_input.get("restart"):
                # Without `wait`, Open Terminal before 0.19.2 returns "running" at once, and
                # OpenWebUI 0.14 answers that with a new, paid reply when the command exits.
                try:
                    await run_cmd(command="cd ~", wait=10)
                except TypeError:
                    await run_cmd(command="cd ~")
                await self._emit_terminal_event(emitter, "run_command")
                return "Bash session reset (working dir → $HOME)."
            command = tool_input.get("command", "")
            if not command:
                return "Error: missing required parameter `command`."

            result = await self._run_terminal_command(__tools__, command)
            await self._emit_terminal_event(emitter, "run_command")
            return result
        except MachineOffline as e:
            return f"Error: {e}"
        except Exception as e:
            logger.exception("bash dispatch failed")
            return f"Error executing bash command: {e}"

    async def _run_terminal_command(self, __tools__: dict, command: str) -> str:
        """Run a shell command via Open Terminal and wait for its result.

        ``run_command`` and ``get_process_status`` accept a server-side
        long-poll ``wait`` (≤300s) that returns early when the process exits.
        Without it, ``run_command`` waits 300 s since Open Terminal 0.19.2 and
        returned at once before.
        Prefer that; fall back to sleep-polling for older terminal builds.
        Path/query parameter names must match the OpenAPI spec exactly
        (``process_id``, not ``id``) — OpenWebUI's tool wrapper silently drops
        unknown parameters, which turns into 404 "Process not found"."""
        run_cmd = __tools__.get("run_command", {}).get("callable")
        if not run_cmd:
            return "Error: run_command callable is not available."
        timeout_s = max(5, int(self.valves.BASH_TOOL_TIMEOUT))
        deadline = time.monotonic() + timeout_s
        try:
            raw = await run_cmd(command=command, wait=min(timeout_s, 300))
        except TypeError:
            raw = await run_cmd(command=command)
        data = self._parse_terminal_payload(raw)

        # Synchronous path: server returned a final status (no id, or already done).
        if not isinstance(data, dict) or "id" not in data:
            return self._stringify_terminal_result(raw)
        status = data.get("status")
        if status and status != "running":
            return self._format_bash_process_result(data)
        if data.get("note"):
            # OpenWebUI 0.14 in a saved chat watches the command itself and starts a
            # new reply with its result. Polling on would deliver the output twice.
            return self._format_bash_process_result(data)

        process_id = data["id"]
        poll_cb = __tools__.get("get_process_status", {}).get("callable")
        if not poll_cb:
            # No polling tool available — surface the async descriptor as-is.
            return self._stringify_terminal_result(raw)

        delay = 0.25  # exponential backoff: 0.25 → 0.5 → 1 → 2 (cap)
        offset = 0
        collected: list = list(data.get("output") or [])
        last_status: dict = data
        use_wait = True
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                last_status["status"] = last_status.get("status") or "timeout"
                last_status["timed_out_after_s"] = timeout_s
                break
            try:
                if use_wait:
                    poll_raw = await poll_cb(
                        process_id=process_id, offset=offset, wait=min(remaining, 25)
                    )
                else:
                    await asyncio.sleep(delay)
                    delay = min(delay * 2, 2.0)
                    poll_raw = await poll_cb(process_id=process_id, offset=offset)
            except TypeError:
                # Older terminal builds may not accept `wait` / `offset`
                if use_wait:
                    use_wait = False
                    continue
                poll_raw = await poll_cb(process_id=process_id)
            poll_data = self._parse_terminal_payload(poll_raw)
            if not isinstance(poll_data, dict):
                last_status = {"id": process_id, "status": "unknown"}
                break
            if "status" not in poll_data and "output" not in poll_data:
                # Error payload (e.g. {"detail": "Process not found"}) — stop
                # instead of hammering the endpoint until the deadline.
                collected.append(json.dumps(poll_data))
                last_status = {"id": process_id, "status": "error"}
                break
            last_status = poll_data
            new_chunk = poll_data.get("output") or []
            if isinstance(new_chunk, list):
                collected.extend(new_chunk)
                offset = poll_data.get("next_offset", offset + len(new_chunk))
            if poll_data.get("status") and poll_data["status"] != "running":
                break

        last_status["output"] = collected
        return self._format_bash_process_result(last_status)

    async def _await_tool_approval(self, tool_call_data: dict) -> tuple[bool, Any]:
        """Ask the user to allow this tool call when approval mode is 'ask'.

        OpenWebUI 0.11.1 added human-in-the-loop tool approval, but it is enforced
        inside `utils/middleware.py` — i.e. only around OpenWebUI's OWN tool loop.
        A manifold that runs its own loop (this one) would execute tools
        unchallenged while the UI claims approval is on, so the gate is
        reproduced here at the single point where a tool coroutine is awaited.

        Returns ``(approved, denial_payload)``. The denial payload is fed back to
        Claude as this call's tool result, so a refusal reads as a normal
        (negative) result and the tool loop continues instead of stalling.
        """
        mode, event_call = TOOL_APPROVAL.get()
        if mode not in ("ask", "auto") or event_call is None:
            return True, None
        # "auto" (OpenWebUI 0.13): the model reviews its own call through the
        # `__approval__` argument OpenWebUI adds to the tool schema. Only an
        # explicit "no approval needed" runs unasked; with an external review
        # engine there is no such argument and the pipe asks every time.
        if mode == "auto" and tool_call_data.get("approval_required") is False:
            return True, None

        name = tool_call_data.get("name", "tool")
        # shown_input: the arguments without a stray `params` wrapper (client_tool.py)
        shown = tool_call_data.get("shown_input", tool_call_data.get("input"))
        try:
            args = json.dumps(shown or {}, ensure_ascii=False, indent=2)
        except (TypeError, ValueError):
            args = str(shown)
        if len(args) > 2000:
            args = args[:2000] + "\n… (truncated)"

        try:
            answer = await event_call(
                {
                    "type": "confirmation",
                    "data": {
                        "title": f"Run tool: {name}?",
                        "message": f"The model wants to call `{name}` with:\n\n```json\n{args}\n```",
                        # OpenWebUI >= 0.12 shows its native Tool Permissions
                        # dialog (incl. "always allow") when tool_call is set.
                        "tool_call": {
                            "id": tool_call_data.get("id"),
                            "name": name,
                            "arguments": shown or {},
                        },
                    },
                }
            )
        except Exception as e:
            # A broken approval channel must not silently turn into free
            # execution — that is the exact failure the gate exists to prevent.
            logger.warning("Tool approval prompt failed for '%s': %s", name, e)
            answer = False

        # Only a literal True approves: a timeout or closed tab comes back as a
        # truthy {"error": ...} / {"status": "cancelled"} dict.
        if answer is True:
            logger.info("Tool '%s' approved by user", name)
            return True, None

        logger.info("Tool '%s' denied by user", name)
        return False, json.dumps(
            {"error": f"The user denied permission to run '{name}'."},
            ensure_ascii=False,
        )

    async def _await_tool_task_result(
        self,
        tool_call_data: dict,
        awaitable: Awaitable[Any],
        timeout_s: Optional[float] = None,
        ask: bool = True,
    ) -> tuple[dict, Any, Optional[Exception]]:
        """Await a tool coroutine and keep its tool_use metadata attached.

        ``timeout_s`` overrides the generic TOOL_CALL_TIMEOUT valve — the Open
        Terminal bash/text_editor bridges poll internally up to
        BASH_TOOL_TIMEOUT and must not be killed early by the generic limit.
        ``ask=False`` skips the approval prompt (nothing runs)."""
        name, args, tool = tool_call_data.get("resolved") or ("", {}, {})
        tool_id = tool.get("tool_id")
        if timeout_s is None and tool_id in OWUI_WAITING_TOOL_IDS:
            timeout_s = float("inf")
        if timeout_s is None:
            timeout_s = getattr(self.valves, "TOOL_CALL_TIMEOUT", self.TOOL_CALL_TIMEOUT)
            timeout_s = max(timeout_s, _machine_wait_limit(name, args, tool))

        approved, denial = True, None
        if ask and tool_id != "builtin:ask_user":  # a question needs no permission, as in OpenWebUI
            approved, denial = await self._await_tool_approval(tool_call_data)
        if not approved:
            if hasattr(awaitable, "close"):
                awaitable.close()  # never started; release it without a warning
            return tool_call_data, denial, None

        on_start = TOOL_STARTED.get()
        if on_start is not None:
            on_start(tool_call_data.get("id", ""))
        try:
            result = await asyncio.wait_for(awaitable, timeout=max(1, float(timeout_s)))
            return tool_call_data, result, None
        except asyncio.TimeoutError:
            return tool_call_data, None, TimeoutError(
                f"tool call timed out after {timeout_s}s"
            )
        except Exception as e:
            return tool_call_data, None, e

    @staticmethod
    def _owui_user(user: Any) -> Any:
        """``__user__`` as OpenWebUI's UserModel, which its helpers expect; the dict itself if that fails."""
        try:
            from open_webui.models.users import UserModel

            return UserModel(**{k: v for k, v in user.items() if k != "valves"})
        except Exception:
            return user

    async def _finish_tool_result(
        self,
        request: Any,
        metadata: Optional[dict],
        user: Any,
        emitter: Optional[Callable],
        resolved: tuple,
        raw: Any,
    ) -> tuple[Any, list, list, list]:
        """What OpenWebUI's own tool loop does with a tool's return value.

        ``resolved`` is ``(name, args, tool entry)`` of the tool that ran.
        Returns ``(result, files, embeds, image blocks)``; the result is a
        string unless OpenWebUI's process_tool_result is unavailable or failed.
        """
        name, args, tool = resolved
        tool_type = (tool or {}).get("type") or "pipe"
        result, images, on_machine_event = raw, [], None
        if tool_type == "terminal" and isinstance(raw, tuple):
            try:  # OpenWebUI 0.13.5+
                from open_webui.utils.middleware import build_machine_file_tool_result, machine_event_handler

                result = build_machine_file_tool_result(name, args, raw, tool, metadata) or raw
                on_machine_event = machine_event_handler
            except ImportError:
                pass
        elif tool_type == "mcp" and isinstance(raw, list):
            # process_tool_result turns these into file links, which Claude cannot open.
            images = [
                self._build_tool_result_image_block(item["mimeType"].split("/", 1)[1], item["data"], user)
                for item in raw
                if isinstance(item, dict)
                and item.get("type") == "image"
                and item.get("mimeType") in self.ANTHROPIC_IMAGE_TYPES
                and item.get("data")
            ]
        if not (PROCESS_TOOL_RESULT_AVAILABLE and request):
            return (raw[0] if isinstance(raw, tuple) and raw else raw), [], [], images
        try:
            result, files, embeds = await process_tool_result(
                request, name, result, tool_type, metadata=metadata, user=self._owui_user(user)
            )
        except Exception as e:
            logger.warning(f"process_tool_result failed for '{name}': {e}")
            return (raw[0] if isinstance(raw, tuple) and raw else raw), [], [], images
        images.extend(self._tool_result_file_images(files, user))
        if on_machine_event:
            try:
                await on_machine_event(name, args, result, emitter)
            except Exception:
                logger.debug("machine event for '%s' failed", name, exc_info=True)
        return result, files or [], embeds or [], images

    @staticmethod
    def _parse_terminal_payload(raw: Any) -> Any:
        """Normalize an Open Terminal callable result into a Python object.

        ``execute_tool_server`` returns ``(data, headers)``. ``data`` is usually
        already a dict, but some callables stringify their JSON. Handle both."""
        if isinstance(raw, tuple) and raw:
            raw = raw[0]
        if isinstance(raw, str):
            try:
                return json.loads(raw)
            except (TypeError, ValueError):
                return raw
        return raw

    @staticmethod
    def _format_bash_process_result(data: dict) -> str:
        """Render a completed Open Terminal process descriptor as a readable
        text payload for Claude. Concatenates ``output`` lines (which may be
        ``{stream: stdout|stderr, data: "..."}`` objects or plain strings) and
        appends exit metadata."""
        chunks_out: list[str] = []
        chunks_err: list[str] = []
        for entry in data.get("output") or []:
            if isinstance(entry, dict):
                stream = entry.get("stream") or entry.get("type") or "stdout"
                text = entry.get("data") or entry.get("text") or ""
                (chunks_err if stream == "stderr" else chunks_out).append(str(text))
            else:
                chunks_out.append(str(entry))
        stdout = "".join(chunks_out).rstrip()
        stderr = "".join(chunks_err).rstrip()

        parts: list[str] = []
        if stdout:
            parts.append(stdout)
        if stderr:
            parts.append(f"[stderr]\n{stderr}")

        meta_bits: list[str] = []
        status = data.get("status")
        # Open Terminal reports success as "done"; older builds may use "completed".
        if status and status not in ("done", "completed"):
            meta_bits.append(f"status={status}")
        exit_code = data.get("exit_code")
        if exit_code not in (None, 0):
            meta_bits.append(f"exit_code={exit_code}")
        if data.get("truncated"):
            meta_bits.append("truncated=true")
        if "timed_out_after_s" in data:
            meta_bits.append(f"timed_out_after_s={data['timed_out_after_s']}")
        if data.get("note"):
            meta_bits.append(f"process_id={data.get('id')}")
            if data.get("log_path"):
                meta_bits.append(f"log_path={data['log_path']}")
        if meta_bits:
            parts.append("[" + " ".join(meta_bits) + "]")
        if data.get("note"):
            parts.append(str(data["note"]))

        if not parts:
            return "(no output)"
        return "\n".join(parts)

    async def _dispatch_text_editor_tool(
        self,
        tool_input: dict,
        __tools__: dict,
        emitter: Optional[Callable] = None,
    ) -> str:
        """Bridge native text_editor (str_replace_based_edit_tool) calls to
        Open Terminal's write_file / replace_file_content + run_command fallback
        for view/insert operations.
        """
        try:
            command = tool_input.get("command", "")
            path = tool_input.get("path", "")
            run_cmd = __tools__.get("run_command", {}).get("callable")

            if command == "view":
                # Prefer run_command with sed/cat -n; directory listings use ls.
                if not run_cmd:
                    return "Error: run_command callable required for `view`."
                view_range = tool_input.get("view_range")
                # Escape path minimally for shell
                safe_path = path.replace("'", "'\\''")
                if view_range and isinstance(view_range, list) and len(view_range) == 2:
                    start, end = view_range
                    if end == -1:
                        shell = f"sed -n '{int(start)},$p' '{safe_path}' | nl -ba -s': ' -w1"
                    else:
                        shell = f"sed -n '{int(start)},{int(end)}p' '{safe_path}' | nl -ba -s': ' -v{int(start)} -w1"
                else:
                    # Detect directory vs file, fall back to ls for dirs
                    shell = (
                        f"if [ -d '{safe_path}' ]; then ls -la '{safe_path}'; "
                        f"else cat -n '{safe_path}'; fi"
                    )
                text = await self._run_terminal_command(__tools__, shell)
                # view is read-only → open the file preview in the panel.
                await self._emit_terminal_event(emitter, "display_file", path)
                max_chars = self.valves.TEXT_EDITOR_MAX_CHARACTERS
                if len(text) > max_chars:
                    text = text[:max_chars] + f"\n…[truncated to {max_chars} chars]"
                return text

            elif command == "str_replace":
                replace_cb = __tools__.get("replace_file_content", {}).get("callable")
                if not replace_cb:
                    return "Error: replace_file_content callable is not available."
                old_str = tool_input.get("old_str", "")
                new_str = tool_input.get("new_str", "")
                result = await replace_cb(path=path, old_str=old_str, new_str=new_str)
                await self._emit_terminal_event(emitter, "replace_file_content", path)
                return self._stringify_terminal_result(result)

            elif command == "create":
                write_cb = __tools__.get("write_file", {}).get("callable")
                if not write_cb:
                    return "Error: write_file callable is not available."
                file_text = tool_input.get("file_text", "")
                result = await write_cb(path=path, content=file_text)
                await self._emit_terminal_event(emitter, "write_file", path)
                return self._stringify_terminal_result(result)

            elif command == "insert":
                # Implement via run_command: read → splice → write back.
                if not run_cmd:
                    return "Error: run_command callable required for `insert`."
                insert_line = int(tool_input.get("insert_line", 0))
                insert_text = tool_input.get("insert_text", "")
                payload = json.dumps({
                    "path": path,
                    "line": insert_line,
                    "text": insert_text,
                }, ensure_ascii=False)
                # Embed the JSON inside a python3 heredoc; parse with json.loads
                # so newlines/quotes in payload are safe.
                shell = (
                    "python3 <<'PYEOF'\n"
                    "import json\n"
                    f"d=json.loads({json.dumps(payload)})\n"
                    "p=d['path']; ln=d['line']; t=d['text']\n"
                    "with open(p,'r',encoding='utf-8') as f: lines=f.readlines()\n"
                    "ins=t if t.endswith('\\n') else t+'\\n'\n"
                    "lines.insert(ln, ins)\n"
                    "with open(p,'w',encoding='utf-8') as f: f.writelines(lines)\n"
                    "print(f'Inserted {len(ins.splitlines())} line(s) at position {ln} in {p}')\n"
                    "PYEOF"
                )
                result_text = await self._run_terminal_command(__tools__, shell)
                # insert mutates the file → treat as a content replacement refresh.
                await self._emit_terminal_event(emitter, "replace_file_content", path)
                return result_text

            else:
                return f"Error: unsupported text_editor command '{command}'."
        except MachineOffline as e:
            return f"Error: {e}"
        except Exception as e:
            logger.exception("text_editor dispatch failed")
            return f"Error in text_editor.{tool_input.get('command', '?')}: {e}"

    def _format_server_tool_use_block(
        self,
        tool_name: str,
        tool_use_id: str,
        tool_input: Any,
        display_body: str = "",
        *,
        result_payload: Optional[Any] = None,
        result_block_type: str = "",
        result_summary: str = "",
        result_display_body: str = "",
        after_client: bool = False,
    ) -> str:
        """Persist a server_tool_use block (web_search, web_fetch, code_execution…)
        as collapsible <details> HTML carrying the opaque payload in a
        ``data-payload-b64`` attribute. Needed so the block can be
        reconstructed byte-exact on the next turn's API replay — otherwise
        thinking-block positions shift and the API rejects the assistant
        message with "thinking blocks cannot be modified".

        If ``result_payload`` + ``result_block_type`` are provided, the carrier
        ALSO embeds the matching *_tool_result payload via ``data-result-payload-b64``
        and ``data-result-block-type``. This lets a single visible collapsible
        represent BOTH the tool call and its result (API replay still emits
        two separate blocks in their original order).
        """
        payload = {
            "type": "server_tool_use",
            "id": tool_use_id,
            "name": tool_name,
            "input": tool_input if isinstance(tool_input, (dict, list)) else {},
        }
        payload_b64 = self._encode_block_payload(payload)
        icon = {
            "web_search": "🔍",
            "web_fetch": "🌐",
            "tool_search_tool_regex": "🧰",
            "tool_search_tool_bm25": "🧰",
            "advisor": "🧑‍⚖️",
        }.get(tool_name, "🔧")
        hint = ""
        if isinstance(tool_input, dict):
            hint = tool_input.get("query") or tool_input.get("url") or ""
            if not hint:
                # tool_search_tool_regex uses "patterns" (list),
                # tool_search_tool_bm25 uses "queries" (list).
                for list_key in ("patterns", "queries"):
                    val = tool_input.get(list_key)
                    if isinstance(val, list) and val:
                        hint = ", ".join(str(v) for v in val[:3])
                        break
        default_summary = f"{icon} {tool_name}"
        if hint:
            default_summary += f": {str(hint)[:120]}"

        result_attrs = ""
        result_payload_dict = (
            {
                "type": result_block_type,
                "tool_use_id": tool_use_id,
                "content": result_payload,
            }
            if result_payload is not None and result_block_type
            else None
        )

        if self._is_block_hidden(tool_name):
            # Hidden: the whole <details> goes, not just its body. The status
            # emitter carries the user-facing information for this turn; the
            # carrier below only has to survive replay.
            blocks = [payload] + ([result_payload_dict] if result_payload_dict else [])
            return self._format_hidden_block(blocks, tool_use_id)

        if result_payload_dict is not None:
            result_payload_b64 = self._encode_block_payload(result_payload_dict)
            # NOTE: attribute key MUST NOT contain "type=" as a substring.
            # marked's attribute tokenizer `(\w+)="(.*?)"` greedily picks up
            # `type="..."` anywhere in the tag and overwrites the primary
            # `type="tool_calls"`. Using `data-result-kind` instead of
            # `data-result-block-type` avoids that collision.
            result_attrs = (
                f' data-result-kind="{html.escape(result_block_type)}"'
                f' data-result-payload-b64="{result_payload_b64}"'
            )
            summary_text = result_summary or default_summary
            body_src = result_display_body or display_body
        else:
            summary_text = default_summary
            body_src = display_body

        # NOTE: type="tool_calls" (not "server_tool_use") is intentional —
        # OpenWebUI's Svelte parser only groups consecutive <details> into a
        # single "Exploring/Explored" bubble when each one carries
        # type ∈ {tool_calls, reasoning, code_interpreter}. A custom type
        # between reasoning and code_interpreter would break the group.
        # data-block-kind disambiguates our carriers from regular OpenWebUI
        # tool_calls UI artifacts (which we still strip on replay).
        #
        # CRITICAL: empty body MUST NOT produce a blank line between
        # <summary> and </details>. Markdown tokenizer treats `\n\n` as
        # block break and splits the adjacent <details> out of the group.
        body_part = f"{body_src}\n" if body_src else ""
        after_client_attr = ' data-after-client="true"' if after_client else ""
        return (
            f'<details type="tool_calls" done="true"'
            f' data-block-kind="server_tool_use"'
            f' data-tool-name="{html.escape(tool_name)}"'
            f' data-tool-use-id="{html.escape(tool_use_id)}"'
            f' data-payload-b64="{payload_b64}"'
            f'{after_client_attr}'
            f'{result_attrs}>\n'
            f'<summary>{html.escape(summary_text)}</summary>\n'
            f"{body_part}"
            f"</details>\n"
        )

    def _format_server_tool_result_block(
        self,
        block_type: str,
        tool_use_id: str,
        content_payload: Any,
        display_body: str = "",
        summary_text: str = "",
    ) -> str:
        """Persist a *_tool_result block (web_search/web_fetch/code_execution
        results) as collapsible <details> HTML with opaque payload in
        ``data-payload-b64``. See _format_server_tool_use_block for rationale.
        """
        payload = {
            "type": block_type,
            "tool_use_id": tool_use_id,
            "content": content_payload,
        }
        if self._is_block_hidden(block_type):
            return self._format_hidden_block([payload], tool_use_id)
        payload_b64 = self._encode_block_payload(payload)
        summary = summary_text or block_type
        # NOTE: type="tool_calls" — see _format_server_tool_use_block.
        # Empty body avoids `\n\n` which breaks markdown grouping.
        body_part = f"{display_body}\n" if display_body else ""
        return (
            f'<details type="tool_calls" done="true"'
            f' data-block-kind="server_tool_result"'
            f' data-block-type="{html.escape(block_type)}"'
            f' data-tool-use-id="{html.escape(tool_use_id)}"'
            f' data-payload-b64="{payload_b64}">\n'
            f"<summary>{html.escape(summary)}</summary>\n"
            f"{body_part}"
            f"</details>\n"
        )

    def _serialize_tool_result_content(self, result_block: Any) -> Optional[Any]:
        """Best-effort serialization of a Claude server-tool result payload
        into a JSON-serializable form. Returns None if nothing to persist."""
        if result_block is None:
            return None
        if hasattr(result_block, "model_dump"):
            try:
                return result_block.model_dump(exclude_none=True, mode="json")
            except Exception:
                try:
                    return result_block.model_dump(exclude_none=True)
                except Exception:
                    return None
        if isinstance(result_block, (dict, list, str, int, float, bool)):
            return result_block
        return None

    async def _persist_server_tool_result(
        self,
        content_block: Any,
        block_type: str,
        emit_message_delta,
        summary_text: str = "",
    ) -> None:
        """Emit a hidden <details type="server_tool_result"> carrying the full
        API payload, so the next turn can reconstruct the exact assistant
        block sequence. Required alongside the visible display block
        (<details type="code_interpreter">) which is stripped on replay."""
        tool_use_id = getattr(content_block, "tool_use_id", "") or ""
        if not tool_use_id:
            return
        result_block = getattr(content_block, "content", None)
        serialized = self._serialize_tool_result_content(result_block)
        if serialized is None:
            serialized = {}
        persisted = self._format_server_tool_result_block(
            block_type=block_type,
            tool_use_id=tool_use_id,
            content_payload=serialized,
            display_body="",
            summary_text=summary_text or block_type,
        )
        await emit_message_delta(persisted)

    def _format_compaction_block(self, summary: str) -> str:
        """Format a compaction block as a collapsible <details> for display/storage."""
        if self._is_block_hidden("compaction"):
            return self._format_hidden_block([{"type": "compaction", "content": summary}])
        return (
            '<details type="compaction">\n'
            "<summary>📦 Context Summary</summary>\n\n"
            f"{summary}\n\n"
            "</details>\n\n"
        )

    @staticmethod
    def _append_block_to_text(text: str, block: str) -> str:
        """Append a rendered block with a safe markdown/html separator."""
        if not text:
            return block
        if not block:
            return text
        if text.endswith(("\n", "\r")) or block.startswith(("\n", "\r")):
            return text + block
        return f"{text}\n{block}"

    def _format_thinking_block(
        self, content: str, duration: Optional[float] = None,
        signature: Optional[str] = None,
    ) -> str:
        """Format a thinking block with OpenWebUI native <details type='reasoning'> format.

        This produces the same format that OpenWebUI's built-in pipes use,
        enabling proper spinner, localized text, and collapsible behavior.

        ``signature`` (when provided) is persisted as an HTML attribute so the
        block can be reconstructed as a valid Claude API ``thinking`` block on
        subsequent turns. The signature is an opaque server-issued token that
        must be sent back byte-exact; without it, the API rejects replayed
        thinking blocks with a 400 error.
        """
        if SLIM_OUTPUT.get():
            # A sub-agent's reasoning is not part of its answer. The parent only
            # needs the conclusion, and the signature is worthless here because
            # the block is never replayed.
            return ""

        # Escape content and add > prefix per line (OpenWebUI quota block style)
        escaped_lines = "\n".join(
            f"> {html.escape(line)}" if not line.startswith(">") else html.escape(line)
            for line in content.splitlines()
        )

        sig_attr = f' data-signature="{html.escape(signature)}"' if signature else ""

        if duration is not None:
            duration_int = int(duration)
            return (
                f'<details type="reasoning" done="true" duration="{duration_int}"{sig_attr}>\n'
                f"<summary>Thought for {duration_int} seconds</summary>\n"
                f"{escaped_lines}\n"
                f"</details>\n"
            )
        else:
            return (
                f'<details type="reasoning" done="false"{sig_attr}>\n'
                f"<summary>Thinking…</summary>\n"
                f"{escaped_lines}\n"
                f"</details>\n"
            )

    def _format_tool_result_block(
        self,
        tool_call_id: str,
        tool_name: str,
        tool_input: dict,
        tool_output: str,
        is_error: bool = False,
        done: bool = True,
        embeds: list = None,
        files: list = None,
    ) -> str:
        """Format a tool result block with OpenWebUI native <details type='tool_calls'> format.

        This produces the same format that OpenWebUI's built-in pipes use,
        enabling proper spinner, localized text, and collapsible behavior.

        Args:
            done: If True, shows "Tool Executed". If False, shows "Executing..." with spinner.
            embeds: List of embed content (HTML strings, URLs) from process_tool_result.
            files: List of file dicts from process_tool_result.
        """
        if SLIM_OUTPUT.get():
            # The tool ran; only its effect on the answer matters to the parent
            # agent. Arguments, raw result, embeds and file chips are markup a
            # human would expand -- nobody will.
            return ""

        # Escape arguments for HTML attribute
        escaped_args = (
            html.escape(json.dumps(tool_input, ensure_ascii=False))
            if tool_input
            else ""
        )

        done_str = "true" if done else "false"
        summary = "Tool Executed" if done else "Executing..."
        error_attr = ' error="true"' if is_error and done else ""

        if done:
            # Escape result for HTML attribute
            try:
                if isinstance(tool_output, str):
                    try:
                        parsed = json.loads(tool_output)
                        escaped_result = html.escape(
                            json.dumps(parsed, ensure_ascii=False)
                        )
                    except (json.JSONDecodeError, ValueError):
                        escaped_result = html.escape(
                            json.dumps(tool_output, ensure_ascii=False)
                        )
                else:
                    escaped_result = html.escape(
                        json.dumps(tool_output, ensure_ascii=False)
                    )
            except Exception:
                escaped_result = html.escape(
                    json.dumps(str(tool_output), ensure_ascii=False)
                )

            escaped_embeds = (
                html.escape(json.dumps(embeds, ensure_ascii=False))
                if embeds
                else ""
            )

            return (
                f'<details type="tool_calls" done="{done_str}" id="{html.escape(tool_call_id)}" name="{html.escape(tool_name)}" '
                f'arguments="{escaped_args}" result="{escaped_result}" '
                f'files="{html.escape(json.dumps(files)) if files else ""}" '
                f'embeds="{escaped_embeds}"{error_attr}>\n'
                f"<summary>{summary}</summary>\n"
                f"</details>\n"
            )
        else:
            # In-progress tool call - no result yet
            return (
                f'<details type="tool_calls" done="{done_str}" id="{html.escape(tool_call_id)}" name="{html.escape(tool_name)}" '
                f'arguments="{escaped_args}">\n'
                f"<summary>{summary}</summary>\n"
                f"</details>\n"
            )

    def _format_code_execution_block(
        self,
        code: str,
        language: str = "python",
        done: bool = False,
        duration: float = None,
        stdout: str = "",
        stderr: str = "",
        return_code: int = None,
        download_links: list = None,
        tool_calls_info: list = None,
    ) -> str:
        """Format code execution as <details type="code_interpreter"> matching OpenWebUI native format.

        Uses the same HTML structure as OpenWebUI's built-in code_interpreter,
        giving us spinner, Analyzing.../Analyzed transitions, and output display for free.
        """
        if self._is_block_hidden("code_execution"):
            # Reached directly by the code-execution handlers rather than through
            # the server-tool formatters, so it needs its own guard. Covers both
            # SLIM_OUTPUT (sub-agent runs) and an explicit HIDE_BLOCKS opt-out —
            # without this, hiding "code_execution" silently did nothing.
            return ""

        done_str = "true" if done else "false"
        summary = "Analyzed" if done else "Analyzing…"

        # Build display content (code block inside details body)
        display = f"```{language}\n{code}\n```" if code else ""

        # Build output JSON for the output attribute
        # CodeBlock.svelte expects {stdout, stderr, result} keys
        output_data = {}
        if stdout:
            output_data["stdout"] = stdout
        if stderr:
            output_data["stderr"] = stderr
        # Build a result summary for tool calls and other info
        result_parts = []
        if return_code is not None and return_code != 0:
            result_parts.append(f"Exit code: {return_code}")
        if tool_calls_info:
            for tc in tool_calls_info:
                name = tc.get("name", "?")
                res = tc.get("result", "")[:200]
                error = " ❌" if tc.get("is_error") else ""
                result_parts.append(f"🔧 {name}: {res}{error}")
        if download_links:
            result_parts.append("Files: " + ", ".join(download_links))
        if result_parts:
            output_data["result"] = "\n".join(result_parts)

        # Build attributes
        attrs = f'type="code_interpreter" done="{done_str}"'
        if duration is not None and done:
            attrs += f' duration="{duration:.1f}"'
        if output_data:
            output_json = json.dumps(output_data, ensure_ascii=False)
            attrs += f' output="{html.escape(output_json)}"'

        return f"<details {attrs}>\n<summary>{summary}</summary>\n{display}\n</details>\n"

    @staticmethod
    def _try_parse_partial_json(buffer: str):
        """Try to parse partial JSON by attempting various closing strategies.

        During input_json_delta streaming, the input JSON arrives incrementally.
        This attempts to close the partial JSON to extract a parseable value
        for live UI updates. Returns parsed dict/list/value on success, None on failure.
        """
        if not buffer or not buffer.strip():
            return None
        # Try as-is first (might already be complete)
        for suffix in ("", "}", '"}', '"}}', "]}"):
            try:
                return json.loads(buffer + suffix)
            except (json.JSONDecodeError, ValueError):
                continue
        return None

    # "Newest" entries (NEWEST_MODELS): alias id -> family.
    NEWEST_ALIASES = {
        f"claude-{family}-newest": family for family in ("opus", "sonnet", "haiku", "fable")
    }

    @staticmethod
    def _newest_of(family: str, model_ids) -> Optional[str]:
        """The id with the highest version in ``family`` (then the latest date), or None."""
        # claude-opus-5, claude-opus-5-6, claude-opus-4-5-20251101, claude-opus-4-20250514
        pattern = re.compile(rf"claude-{family}-(\d{{1,2}})(?:-(\d{{1,2}}))?(?:-(\d{{8}}))?")
        found = [(match, i) for i in model_ids if (match := pattern.fullmatch(i))]
        if not found:
            return None
        return max(found, key=lambda e: (int(e[0][1]), int(e[0][2] or 0), e[0][3] or ""))[1]

    async def _ensure_model_capabilities(self) -> None:
        """Load the model list if no capabilities are known yet.

        The cache is empty after the function is updated or OpenWebUI restarts.
        Until somebody opened the model list, chats ran on the conservative
        defaults: other tools than before, so also another prompt cache.
        """
        if self._api_capabilities_cache or (getattr(self.valves, "ENABLED_MODELS", "") or "").strip():
            return
        if time.time() - Pipe._capabilities_failed_ts < self.CAPABILITIES_RETRY_SECONDS:
            return
        try:
            await asyncio.wait_for(self._discover_anthropic_models(), self.CAPABILITIES_TIMEOUT_SECONDS)
        except asyncio.TimeoutError:
            logger.warning("Model list did not load in time; using the built-in model data")
        if not self._api_capabilities_cache:
            Pipe._capabilities_failed_ts = time.time()

    async def _resolve_newest_model(self, body: dict) -> dict:
        """``body`` with a "newest" alias replaced by the real model id; the API does not know the alias."""
        requested = str(body.get("model") or "")
        alias = requested.split("/")[-1]
        family = self.NEWEST_ALIASES.get(alias)
        if not family:
            return body
        ids = [m["id"].removeprefix("anthropic/") for m in await self._discover_anthropic_models()]
        real = self._newest_of(family, ids) or self._newest_of(family, self.MODEL_CAPABILITY_OVERRIDES)
        logger.info(f"Model {alias} resolved to {real}")
        return {**body, "model": requested.removesuffix(alias) + real}

    @classmethod
    def _parse_api_capabilities(cls, model) -> dict:
        """Parse capabilities from an Anthropic API ModelInfo object into our internal format."""
        caps = getattr(model, "capabilities", None)
        _sup = lambda obj, attr="supported": getattr(obj, attr, False) if obj else False

        thinking = getattr(caps, "thinking", None) if caps else None
        thinking_types = getattr(thinking, "types", None) if thinking else None
        effort = getattr(caps, "effort", None) if caps else None
        ctx_mgmt = getattr(caps, "context_management", None) if caps else None
        server_tools = getattr(caps, "server_tools", None) if caps else None

        max_tokens = getattr(model, "max_tokens", 0) or 0
        max_input = getattr(model, "max_input_tokens", 0) or 0

        info = {
            "max_tokens": max_tokens if max_tokens > 0 else 4096,
            "context_length": max_input if max_input > 0 else 200000,
            "supports_thinking": _sup(thinking),
            "supports_adaptive_thinking": _sup(getattr(thinking_types, "adaptive", None)) if thinking_types else False,
            "supports_effort": _sup(effort),
            "supports_effort_max": _sup(getattr(effort, "max", None)) if effort else False,
            "supports_effort_xhigh": _sup(getattr(effort, "xhigh", None)) if effort else False,
            "supports_vision": _sup(getattr(caps, "image_input", None)) if caps else True,
            "supports_programmatic_calling": _sup(getattr(caps, "code_execution", None)) if caps else False,
            "supports_compaction": _sup(getattr(ctx_mgmt, "compact_20260112", None)) if ctx_mgmt else False,
            "supports_structured_outputs": _sup(getattr(caps, "structured_outputs", None)) if caps else False,
            # Server tools default to available: endpoints that predate the
            # field (proxies, older API versions) keep sending the tools.
            "supports_web_search_tool": _sup(getattr(server_tools, "web_search", None)) if server_tools else True,
            "supports_code_execution_tool": _sup(getattr(server_tools, "code_execution", None)) if server_tools else True,
            # All Claude 4+ models support memory
            "supports_memory": True,
            # Defaults for fields not in API — overridden by MODEL_CAPABILITY_OVERRIDES
            "supports_dynamic_filtering": False,
            "supports_fast_mode": False,
            "thinking_on_by_default": False,
            # tool_choice "tool"/"any"; pinned False by identity where the API 400s
            "supports_forced_tool_choice": True,
            # server-side refusal fallback; pinned False by identity (Haiku 5.5)
            "supports_refusal_fallback": True,
        }
        # How a thinking-on-by-default model turns thinking off: "disabled"
        # where the API accepts it, else "between_tools" (no up-front
        # thinking). Only read when thinking_on_by_default is pinned below.
        if (
            thinking_types
            and _sup(getattr(thinking_types, "between_tools", None))
            and not _sup(getattr(thinking_types, "disabled", None))
        ):
            info["thinking_off_type"] = "between_tools"

        # Apply model-specific overrides for fields not available from API
        model_id = model.id if hasattr(model, "id") else ""
        overrides = cls.MODEL_CAPABILITY_OVERRIDES.get(model_id, {})
        info.update(overrides)

        return info

    @staticmethod
    def _normalize_model_name(model_name: str) -> str:
        """
        Strip a trailing -YYYYMMDD date suffix from a model id.

        Endpoints that don't serve dated aliases (Azure/custom proxies) may hand
        us a dated id like "claude-opus-4-6-20251022". This is the single source
        of truth for that normalization; both capability lookups and any literal
        model-id comparisons must go through it so dated and undated ids behave
        identically.
        """
        return re.sub(r"-\d{8}$", "", model_name)

    @classmethod
    def get_model_info(cls, model_name: str) -> dict:
        """
        Get model capabilities by name. Reads from API cache first,
        falls back to safe defaults for unknown models.
        """
        if model_name in cls._api_capabilities_cache:
            return cls._api_capabilities_cache[model_name]

        # Endpoints that don't serve dated aliases (Azure/custom proxies) may hand
        # us a dated id like "claude-opus-4-6-20251022". Strip the -YYYYMMDD suffix
        # and retry both the API cache and the capability overrides with the base id.
        normalized = cls._normalize_model_name(model_name)
        if normalized != model_name and normalized in cls._api_capabilities_cache:
            return cls._api_capabilities_cache[normalized]

        # Return conservative defaults for unknown models, then apply identity
        # overrides for beta features whose API capability metadata can lag.
        info = {
            # 64000 rather than a timid 4096: every current Claude sustains at
            # least that much output (Haiku 4.5 and Opus 4.5 are the floor), and
            # proxies that rename models — litellm/Bedrock ids like
            # "us.anthropic.claude-sonnet-5-v1:0" — miss the table above and land
            # here. A too-small ceiling truncates answers with stop_reason
            # "max_tokens", which reads like a context problem and is not one.
            "max_tokens": cls.MODEL_MAX_TOKENS_FALLBACK.get(model_name)
            or cls.MODEL_MAX_TOKENS_FALLBACK.get(normalized, 64000),
            "context_length": cls.MODEL_CONTEXT_LENGTH_FALLBACK.get(model_name)
            or cls.MODEL_CONTEXT_LENGTH_FALLBACK.get(normalized, 200000),
            "supports_thinking": True,
            "supports_memory": False,
            "supports_vision": True,
            "supports_effort": False,
            "supports_programmatic_calling": False,
            "supports_compaction": False,
            "supports_structured_outputs": False,
            "supports_dynamic_filtering": False,
            "supports_adaptive_thinking": False,
            "supports_effort_max": False,
            "supports_effort_xhigh": False,
            "supports_fast_mode": False,
            "thinking_on_by_default": False,
            "supports_forced_tool_choice": True,
            "supports_refusal_fallback": True,
        }
        overrides = cls.MODEL_CAPABILITY_OVERRIDES.get(model_name)
        if overrides is None:
            overrides = cls.MODEL_CAPABILITY_OVERRIDES.get(normalized, {})
        info.update(overrides)
        return info

    def _model_pricing(self) -> "ModelPricing":
        """Rate card for this pipe, with the admin's MODEL_PRICING_OVERRIDES applied."""
        return ModelPricing(getattr(self.valves, "MODEL_PRICING_OVERRIDES", "") or "")

    def _model_cache_signature(self) -> str:
        """Fingerprint of the settings the model list depends on.

        The API key is hashed rather than stored so the signature can be logged
        safely. Any change here means the cached list came from a different
        endpoint or allow-list and must not be reused.

        Uses the stored (possibly encrypted) key rather than decrypting it: the
        stored value is stable between saves, and a spurious change would only
        cost one extra model fetch -- decrypting here could raise on a rotated
        WEBUI_SECRET_KEY and take the model list down with it.
        """
        parts = [
            (self.valves.ANTHROPIC_API_KEY or "").strip(),
            (self.valves.ANTHROPIC_BASE_URL or "").strip(),
            (getattr(self.valves, "ANTHROPIC_WORKSPACE_ID", "") or "").strip(),
            (getattr(self.valves, "ENABLED_MODELS", "") or "").strip(),
        ]
        return hashlib.sha1("\x1f".join(parts).encode("utf-8")).hexdigest()

    def _model_filter_allows(self, model_id: str) -> bool:
        """True when MODEL_FILTER lets the bare model id into the model list.

        Entries are fnmatch globs, case-insensitive on every OS (fnmatchcase on
        lowercased strings; plain fnmatch ignores case on Windows only). An
        entry without wildcards matches the exact id. ``!`` entries exclude
        after the includes; only excludes start from all models.
        """
        entries = [
            e.strip().lower()
            for e in (getattr(self.valves, "MODEL_FILTER", "") or "").split(",")
            if e.strip()
        ]
        includes = [e for e in entries if not e.startswith("!")]
        excludes = [e[1:].strip() for e in entries if e.startswith("!")]
        model_id = model_id.lower()
        if includes and not any(fnmatch.fnmatchcase(model_id, p) for p in includes):
            return False
        return not any(fnmatch.fnmatchcase(model_id, p) for p in excludes if p)

    async def get_anthropic_models(self) -> List[dict]:
        """OpenWebUI model dicts, narrowed by the MODEL_FILTER valve.

        Only the listing is filtered: the capability cache keeps every model, so a
        filter change needs no refetch and pipe() never consults the filter.
        OpenWebUI itself rejects requests for ids missing from this list.
        """
        models = await self._discover_anthropic_models()
        if getattr(self.valves, "NEWEST_MODELS", False):
            ids = [m["id"].removeprefix("anthropic/") for m in models]
            models = models + [
                self._build_openwebui_model_entry(
                    alias, self.get_model_info(real), f"Claude {family.capitalize()} (newest)"
                )
                for alias, family in self.NEWEST_ALIASES.items()
                if (real := self._newest_of(family, ids))
            ]
        return [m for m in models if self._model_filter_allows(m["id"].removeprefix("anthropic/"))]

    async def _discover_anthropic_models(self) -> List[dict]:
        """
        Fetches the current list of Anthropic models using the official Anthropic Python SDK.
        Parses capabilities from the API response and caches them.
        Returns OpenWebUI model dicts.
        """
        # Explicit allow-list bypass: endpoints without a /v1/models route (Azure,
        # some proxies) can't be auto-discovered. When ENABLED_MODELS is set, build
        # entries directly from the listed ids plus their capability overrides.
        enabled_raw = getattr(self.valves, "ENABLED_MODELS", "") or ""
        if enabled_raw.strip():
            enabled_list = [m.strip() for m in enabled_raw.split(",") if m.strip()]
            return [
                self._build_openwebui_model_entry(name, self.get_model_info(name))
                for name in enabled_list
            ]

        # Return cached result if still fresh AND fetched with the same
        # connection settings. A TTL of 0 disables caching entirely.
        cache_sig = self._model_cache_signature()
        ttl = int(getattr(self.valves, "MODEL_CACHE_TTL_MINUTES", 1440)) * 60
        cache_valid = (
            self._api_capabilities_cache
            and cache_sig == self._api_capabilities_cache_sig
            and ttl > 0
            and time.time() - self._api_capabilities_cache_ts < ttl
        )
        if cache_valid:
            models = []
            for name, info in self._api_capabilities_cache.items():
                models.append(self._build_openwebui_model_entry(
                        name, info, info.get("_display_name", "")
                    ))
            return models

        from anthropic import AsyncAnthropic

        models = []
        new_cache: Dict[str, dict] = {}
        try:
            api_key = self.valves.ANTHROPIC_API_KEY
            client = self._build_anthropic_client(api_key)
            async for m in client.models.list():
                name = m.id
                display_name = getattr(m, "display_name", name)

                # Parse capabilities directly from API response
                info = self._parse_api_capabilities(m)
                info["_display_name"] = display_name
                new_cache[name] = info

                entry = self._build_openwebui_model_entry(name, info, display_name)
                models.append(entry)

            # Endpoint served no models (some proxies answer 200 with an empty
            # list) — fall back to the static override-derived list.
            if not models:
                logger.warning("Model listing returned no models; using static fallback")
                return self._static_fallback_models()

            # Update class-level cache
            Pipe._api_capabilities_cache = new_cache
            Pipe._api_capabilities_cache_ts = time.time()
            Pipe._api_capabilities_cache_sig = cache_sig
            logger.info(f"Cached capabilities for {len(new_cache)} models from API")
            return models
        except Exception as e:
            logging.warning(
                f"Could not fetch models from SDK/API: {e}"
            )
            # If we have stale cache from the same endpoint, use it. A cache from
            # different connection settings would advertise the wrong endpoint's
            # models, which is worse than showing none.
            if (
                self._api_capabilities_cache
                and self._api_capabilities_cache_sig == cache_sig
            ):
                logging.info("Using stale capability cache as fallback")
                for name, info in self._api_capabilities_cache.items():
                    models.append(self._build_openwebui_model_entry(
                        name, info, info.get("_display_name", "")
                    ))
                return models
            # No cache available — return empty (API key likely invalid)
            return models

    @staticmethod
    def _build_openwebui_model_entry(
        name: str, info: dict, display_name: str = ""
    ) -> dict:
        """Build an OpenWebUI model dict from a model name and its capability info."""
        return {
            "id": f"anthropic/{name}",
            "name": display_name or name,
            "context_length": info["context_length"],
            "supports_vision": info["supports_vision"],
            "supports_thinking": info["supports_thinking"],
            "is_hybrid_model": info["supports_thinking"],
            "max_output_tokens": info["max_tokens"],
            "info": {
                "meta": {
                    "capabilities": {
                        "status_updates": True
                    }
                }
            },
        }

    def _build_anthropic_client(
        self,
        api_key: str,
        default_headers: Optional[dict] = None,
        timeout: Optional[float] = None,
    ):
        """Central Anthropic async client factory.

        All client creation routes through here so ANTHROPIC_BASE_URL and the
        ANTHROPIC_WORKSPACE_ID header (required by the AWS 'Claude on AWS'
        aws-external-anthropic endpoints) stay consistent across every request
        path (model listing, tasks, file downloads, main pipe loop).

        Resolves ``AsyncAnthropic`` from module scope on purpose: a function-local
        ``from anthropic import AsyncAnthropic`` shadows the module global and makes
        the class unpatchable, which silently sends every mocked test to the live API.
        """
        # Single decryption point: every request path (model listing, tasks,
        # file downloads, the main loop) builds its client here, and the key may
        # arrive either from a valve or via the x-api-key header built in
        # create_request_payload. Plaintext keys pass through untouched.
        api_key = decrypt_valve_secret(api_key)
        base_url = self.valves.ANTHROPIC_BASE_URL.strip() or None
        # SDK 2.x sends api_key as "Authorization: Bearer" only. Proxies and
        # gateways behind a custom ANTHROPIC_BASE_URL often still read
        # "x-api-key", so those endpoints get the key in both headers (the Claude
        # API accepts the pair, verified 2026-10-23). A caller's own x-api-key
        # entry may still be encrypted, hence dropped in favour of api_key.
        headers = {
            k: v
            for k, v in (default_headers or {}).items()
            if k.lower() != "x-api-key"
        }
        if base_url and base_url.rstrip("/") != self._DEFAULT_API_BASE:
            headers["x-api-key"] = api_key
        ws_id = (getattr(self.valves, "ANTHROPIC_WORKSPACE_ID", "") or "").strip()
        if ws_id:
            headers.setdefault("anthropic-workspace-id", ws_id)

        kwargs: Dict[str, Any] = {"api_key": api_key}
        if base_url:
            kwargs["base_url"] = base_url
        if headers:
            kwargs["default_headers"] = headers
        if timeout is not None:
            kwargs["timeout"] = timeout
        return AsyncAnthropic(**kwargs)

    def _static_fallback_models(self) -> List[dict]:
        """Model list used when live discovery fails or returns nothing.

        Derives entries from MODEL_CAPABILITY_OVERRIDES so custom/proxy endpoints
        without a /v1/models route still surface the known Claude models.
        """
        return [
            self._build_openwebui_model_entry(name, self.get_model_info(name))
            for name in self.MODEL_CAPABILITY_OVERRIDES
        ]

    async def pipes(self) -> List[dict]:
        """OpenWebUI entry point returning the list of available Anthropic models."""
        return await self.get_anthropic_models()

    # OpenWebUI's background memory review arrives as a task whose name is not in
    # the TASKS enum — functions.py forwards metadata.task verbatim.
    MEMORY_REVIEW_TASK = "memory_review"

    # Upper bound on max_tokens for the non-streaming task request.
    #
    # The SDK refuses a non-streaming call outright -- before any network I/O --
    # when max_tokens implies a response that could take over 10 minutes:
    # `3600 * max_tokens / 128000 > 600`, i.e. anything above ~21.3k. It also
    # keeps a stricter per-model table (8192 for the Opus 4 generation).
    # Handing it the model's full output limit therefore raised ValueError for
    # every current model -- 64k on Haiku 4.5, 128k on the rest -- and the
    # blanket except returned "", so EVERY task silently produced nothing.
    #
    # 8192 clears both thresholds and is still far more than a title, a tag
    # list or a memory-operations array will ever need.
    TASK_MAX_TOKENS_CAP = 8192

    # Added to max_tokens for models that think by default. Thinking counts
    # against it, and OpenWebUI allows 1000 tokens for a title and 4 for an emoji.
    TASK_THINKING_HEADROOM = 2048

    # Response schemas for the task requests whose prompt asks for raw JSON.
    #
    # OpenWebUI parses these answers with json.loads and drops the whole task
    # when it fails, so every one of its prompts spends several lines begging
    # for "no markdown fences, no preamble". Structured outputs make that a
    # guarantee instead of a plea: the model cannot emit anything but a
    # conforming object.
    #
    # Keys are the task names OpenWebUI passes in metadata.task. Deliberately
    # absent: emoji_generation and moa_response_generation (their prompts ask
    # for prose, not JSON) and function_calling (the pipe uses native tools).
    #
    # `additionalProperties: false` everywhere -- OpenWebUI reads exactly one
    # key out of each of these and extra keys are pure token cost.
    TASK_RESPONSE_SCHEMAS = {
        "title_generation": {
            "type": "object",
            "properties": {"title": {"type": "string"}},
            "required": ["title"],
            "additionalProperties": False,
        },
        "tags_generation": {
            "type": "object",
            "properties": {"tags": {"type": "array", "items": {"type": "string"}}},
            "required": ["tags"],
            "additionalProperties": False,
        },
        "follow_up_generation": {
            "type": "object",
            "properties": {"follow_ups": {"type": "array", "items": {"type": "string"}}},
            "required": ["follow_ups"],
            "additionalProperties": False,
        },
        "query_generation": {
            "type": "object",
            "properties": {"queries": {"type": "array", "items": {"type": "string"}}},
            "required": ["queries"],
            "additionalProperties": False,
        },
        "image_prompt_generation": {
            "type": "object",
            "properties": {"prompt": {"type": "string"}},
            "required": ["prompt"],
            "additionalProperties": False,
        },
        "autocomplete_generation": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
            "additionalProperties": False,
        },
        MEMORY_REVIEW_TASK: {
            "type": "object",
            "properties": {
                "operations": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "enum": ["add", "replace", "move", "remove"],
                            },
                            "id": {"type": "string"},
                            "type": {"type": "string", "enum": ["user", "context"]},
                            "path": {"type": "string"},
                            "content": {"type": "string"},
                        },
                        # One flat object rather than a per-action union: the
                        # required field set differs per action, and structured
                        # outputs does not accept anyOf/oneOf. OpenWebUI
                        # validates the per-action requirements itself
                        # (validate_memory_operations), so pinning the action
                        # vocabulary and the field names is the useful part --
                        # it is what stops the model from inventing the
                        # "score"/"importance"/"stability" keys the prompt
                        # explicitly warns against.
                        "required": ["action"],
                        "additionalProperties": False,
                    },
                }
            },
            "required": ["operations"],
            "additionalProperties": False,
        },
    }

    async def _run_task_model_request(
        self,
        body: dict[str, Any],
        task: Optional[str] = None,
    ) -> str:
        """
        Handle task model requests (title generation, tags, follow-ups etc.) by making a
        non-streaming request to Anthropic API and returning only the text response.

        Task models should return plain text without any JSON formatting or status updates
        mixed into the response.
        """
        try:
            # Extract model and messages from body
            actual_model_name = self._resolve_task_model(body, task)
            messages = body.get("messages", [])
            model_info = self.get_model_info(actual_model_name)

            max_tokens = body.get("max_tokens") or model_info.get("max_tokens", 4096)
            always_thinks = model_info.get("thinking_always_on") or model_info.get("thinking_cannot_be_off")
            can_turn_off = model_info.get("thinking_on_by_default")
            if always_thinks or can_turn_off:
                max_tokens += self.TASK_THINKING_HEADROOM

            # Build simple payload for task request (non-streaming)
            task_payload = {
                "model": actual_model_name,
                # The model's real output limit, but capped: a non-streaming
                # request may not ask for more than TASK_MAX_TOKENS_CAP.
                "max_tokens": min(max_tokens, self.TASK_MAX_TOKENS_CAP),
                "messages": self._process_messages_for_task(messages),
                "stream": False,
            }

            # Tasks are bookkeeping: no thinking where the model allows that,
            # the lowest effort (below) where it always thinks.
            if can_turn_off:
                task_payload["thinking"] = {"type": model_info.get("thinking_off_type", "disabled")}

            # Pin the response shape for the JSON-answering tasks, so a stray
            # markdown fence or a polite preamble can no longer cost OpenWebUI
            # the entire task.
            response_schema = (
                self.TASK_RESPONSE_SCHEMAS.get(task) if isinstance(task, str) else None
            )
            if response_schema is None:
                # Callers that bring their own schema, e.g. OpenWebUI's
                # "structured_outputs" tool search engine (task "decisions").
                response_format = body.get("response_format")
                if isinstance(response_format, dict) and response_format.get("type") == "json_schema":
                    response_schema = (response_format.get("json_schema") or {}).get("schema")
            output_config: dict[str, Any] = {}
            if always_thinks and model_info.get("supports_effort"):
                output_config["effort"] = "low"
            if response_schema and model_info.get("supports_structured_outputs"):
                output_config["format"] = {"type": "json_schema", "schema": response_schema}
                logger.debug(f"Structured output enabled for task {task}")
            if output_config:
                task_payload["output_config"] = output_config

            # Some task callers rely on their system prompt: OpenWebUI's memory
            # background review (metadata.task == "memory_review") instructs the
            # model to answer with valid JSON only, and drops the whole turn when
            # the answer is prose. Forward it instead of silently discarding it.
            task_system = self._extract_task_system(messages)
            if task_system:
                task_payload["system"] = task_system

            if logger.isEnabledFor(logging.DEBUG):
                try:
                    logger.debug(
                        "[PAYLOAD] task %s",
                        json.dumps(
                            self._strip_payload(task_payload),
                            ensure_ascii=False,
                            separators=(",", ":"),
                            default=str,
                        ),
                    )
                except Exception as _pl_err:
                    logger.debug(f"[PAYLOAD] task strip/log failed: {_pl_err}")

            # Make synchronous request to Anthropic API
            # For task requests, we don't have __user__ context, so use default key
            api_key = self.valves.ANTHROPIC_API_KEY
            client = self._build_anthropic_client(api_key)

            # Self-healing fallbacks. `supports_structured_outputs` can be wrong
            # in the optimistic direction on a proxy endpoint that serves an
            # Anthropic model id without implementing output_config. Losing the
            # schema costs a markdown fence; losing the request costs the whole
            # task. The first fallback drops only the schema, the last one
            # every optional field.
            attempts = [task_payload]
            if "format" in output_config:
                plain = {k: v for k, v in task_payload.items() if k != "output_config"}
                if "effort" in output_config:
                    plain["output_config"] = {"effort": output_config["effort"]}
                attempts.append(plain)
            if "thinking" in attempts[-1] or "output_config" in attempts[-1]:
                attempts.append(
                    {k: v for k, v in task_payload.items() if k not in ("thinking", "output_config")}
                )
            while True:
                task_payload = attempts.pop(0)
                try:
                    response = await client.messages.create(**task_payload)
                except Exception as task_err:
                    if not attempts:
                        raise
                    logger.warning(f"Task {task} rejected, retrying with fewer options: {task_err}")
                    continue
                # HTTP 200, but the JSON is cut off or missing: discard and resend.
                if response.stop_reason == "schema_enforcement_failed" and attempts:
                    logger.warning(f"Task {task}: schema_enforcement_failed, retrying without the schema")
                    continue
                break
            if response.stop_reason == "max_tokens":
                logger.warning(
                    f"Task {task}: answer cut off at max_tokens={task_payload['max_tokens']}"
                )

            # Extract text from response
            text_parts = []
            for content_block in response.content:
                if content_block.type == "text":
                    text_parts.append(content_block.text)

            # With a schema only the last text block is the answer: an earlier
            # one can hold unfinished JSON (Opus / Sonnet 5.6 migration guides).
            if "format" in task_payload.get("output_config", {}):
                text_parts = text_parts[-1:]

            # Join without adding line breaks - preserve original formatting
            result = "".join(text_parts).strip()

            logger.debug(f"Task response: {len(result)}c")

            return result

        except Exception as e:
            # Warning, not debug: returning "" makes OpenWebUI drop the task
            # silently, so at debug level a total task outage left no trace at
            # default log settings. That is how the max_tokens ValueError above
            # went unnoticed.
            logger.warning(f"Task model error ({task}): {e}")
            return ""

    def _process_messages_for_task(self, messages: List[dict]) -> List[dict]:
        """
        Process messages for task requests - convert to simple Anthropic format.
        Task requests don't need complex content processing, but they do need the
        UI artefacts stripped (see _sanitize_task_text).
        """
        processed = []
        for msg in messages:
            role = msg.get("role")
            if role == "system":
                continue  # Hoisted into the payload's top-level `system` field

            content = msg.get("content", "")
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                # Extract text from content blocks
                text = " ".join(
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                )
            else:
                continue

            text = self._sanitize_task_text(text)
            # A message whose entire content was a collapsible sanitises to "".
            # The API rejects empty text blocks, so drop it rather than send it.
            if not text:
                continue

            # Dropping a message can leave two same-role messages adjacent, which
            # the API rejects. Merge instead of emitting an invalid sequence.
            if processed and processed[-1]["role"] == role:
                processed[-1]["content"] = f"{processed[-1]['content']}\n\n{text}"
            else:
                processed.append({"role": role, "content": text})

        return processed

    def _resolve_task_model(self, body: dict, task: Optional[str]) -> str:
        """Pick the model for a task request, honouring MEMORY_REVIEW_MODEL.

        OpenWebUI runs the background memory review on whatever model the chat
        uses, so an Opus conversation pays Opus rates to maintain its own memory
        bookkeeping. Every other task keeps the requested model.
        """
        requested = body["model"].split("/")[-1]
        if task != self.MEMORY_REVIEW_TASK:
            return requested

        override = getattr(self.valves, "MEMORY_REVIEW_MODEL", "same as chat model")
        if not override or override == "same as chat model":
            return requested

        logger.debug(f"Memory review routed to {override} instead of {requested}")
        return override

    @classmethod
    def _sanitize_task_text(cls, text: str) -> str:
        """Reduce persisted chat content to the prose a task model actually needs.

        OpenWebUI hands task requests the stored message content, which carries
        every collapsible this pipe ever wrote — tool calls, reasoning, cache
        diagnostics, code interpreter output — plus the invisible carriers and
        inline metadata markers used for replay. None of it round-trips: task
        requests are one-shot. Stripping it cuts the bill and stops the task model
        from reasoning about its own UI artefacts. It matters most for the memory
        review, which truncates each message to 1600 characters and would
        otherwise spend that budget on a token-usage dump.
        """
        if not text or ("<" not in text and "[" not in text):
            return text

        cleaned = PATTERN_ANY_DETAILS.sub("\n", text)
        cleaned = PATTERN_HIDDEN_BLOCK.sub("", cleaned)
        cleaned = PATTERN_INLINE_METADATA_MARKER.sub(" ", cleaned)
        cleaned = PATTERN_TRAILING_SPACES.sub("", cleaned)
        return PATTERN_EXCESS_BLANK_LINES.sub("\n\n", cleaned).strip()

    @classmethod
    def _extract_task_system(cls, messages: List[dict]) -> str:
        """Collect the system messages of a task request into a single string.

        Returned as plain text rather than a block list: task requests are
        one-shot and never cached, so there is nothing to attach cache_control to.
        """
        parts = []
        for msg in messages:
            if msg.get("role") != "system":
                continue
            content = msg.get("content", "")
            if isinstance(content, str):
                text = content
            elif isinstance(content, list):
                text = " ".join(
                    block.get("text", "")
                    for block in content
                    if isinstance(block, dict) and block.get("type") == "text"
                )
            else:
                continue
            if text.strip():
                parts.append(text.strip())

        return "\n\n".join(parts)

    _REFUSAL_LABELS = {
        "cyber": "cybersecurity policy",
        "cryptanalysis": "cryptanalysis policy",
        "bio": "biological safety policy",
        "frontier_llm": "frontier AI development policy",
        "reasoning_extraction": "reasoning extraction policy",
        "general_harms": "general harms policy",
    }
    _SCHEMA_FAILED_NOTE = (
        "\n\n⚠️ Claude could not finish this answer in the required format "
        "(schema_enforcement_failed), so it was discarded. Please try again."
    )
    # Organization switches for URLs: the first also covers the web_fetch tool.
    _URL_BLOCKED_CODES = ("organization_url_fetch_disabled", "organization_media_urls_disabled")
    _URL_BLOCKED_MESSAGE = (
        "Image and document URLs are blocked for this Anthropic organization. "
        "Upload the file to the chat instead of linking it."
    )

    @classmethod
    def _refusal_message(cls, stop_details: Any) -> str:
        """The note for stop_reason "refusal", with the policy and Anthropic's explanation."""
        category = getattr(stop_details, "category", None)
        explanation = getattr(stop_details, "explanation", None)
        logger.info(f"🚫 Refusal: category={category!r} explanation={len(explanation or '')}c")
        message = f"⚠️ Request declined by Claude ({cls._REFUSAL_LABELS.get(category, 'content policy')})."
        return f"{message}\n\n_{explanation}_" if explanation else message

    @staticmethod
    def _without_thinking(messages: list) -> list:
        """The messages without thinking blocks; one that held nothing else is dropped."""
        kept = []
        for message in messages:
            content = message.get("content")
            if isinstance(content, list):
                content = [b for b in content if b.get("type") not in ("thinking", "redacted_thinking")]
                if not content:
                    continue
                message = {**message, "content": content}
            kept.append(message)
        return kept

    def _handle_message_start_usage(
        self,
        event: Any,
        *,
        include_usage: bool,
        total_usage: Optional[dict[str, int]],
        stream_output_tokens: int,
    ) -> int:
        """Handle message_start usage accounting and return updated stream output tokens."""

        message = getattr(event, "message", None)
        if not message:
            return stream_output_tokens

        request_id = getattr(message, "id", None)
        logger.debug(f" Message started with ID: {request_id}")

        # thinking-binding-controls beta: replayed thinking blocks the API
        # dropped. prefix_binding_mismatch means our request prefix changed
        # since the block was produced (the model answers without that
        # reasoning and the cache restarts at the edit) - worth a warning.
        transformations = getattr(message, "input_transformations", None) or []
        if transformations:
            reasons: dict[str, int] = {}
            for entry in transformations:
                reason = getattr(entry, "reason", None)
                if reason is None and isinstance(entry, dict):
                    reason = entry.get("reason")
                reasons[str(reason)] = reasons.get(str(reason), 0) + 1
            level = logging.WARNING if "prefix_binding_mismatch" in reasons else logging.INFO
            logger.log(level, f"API dropped {len(transformations)} replayed thinking block(s): {reasons}")

        if not include_usage or total_usage is None:
            return stream_output_tokens

        usage = getattr(message, "usage", {})
        if not usage:
            return stream_output_tokens

        input_tokens = getattr(usage, "input_tokens", 0)
        current_output_tokens = getattr(usage, "output_tokens", 0)

        total_usage["input_tokens"] += input_tokens
        diff = current_output_tokens - stream_output_tokens
        total_usage["output_tokens"] += diff
        stream_output_tokens = current_output_tokens

        if self.valves.CACHE_CONTROL != "cache disabled":
            cache_creation_input_tokens = getattr(usage, "cache_creation_input_tokens", 0) or 0
            cache_read_input_tokens = getattr(usage, "cache_read_input_tokens", 0) or 0
            # Accumulated, because every call is billed for its own cache traffic:
            # a write costs 1.25x (5m) or 2x (1h) and a read 0.1x, each time it
            # happens. Reporting only the last call's numbers hid the writes
            # entirely on any multi-call turn -- exactly the turns that cost the
            # most. Multi-call happens on client tool loops, `pause_turn`
            # continuations (server tools such as web_search) and retries.
            total_usage["cache_creation_input_tokens"] += cache_creation_input_tokens
            total_usage["cache_read_input_tokens"] += cache_read_input_tokens
            # 5m and 1h writes are billed at 1.25x and 2x respectively, so the
            # cost estimate needs the split. The API reports it in
            # `cache_creation`; without it, attribute the whole write to the
            # configured TTL (loses precision only when the tools/system TTL
            # differs from the messages TTL).
            breakdown = getattr(usage, "cache_creation", None)
            write_5m = getattr(breakdown, "ephemeral_5m_input_tokens", None) if breakdown else None
            write_1h = getattr(breakdown, "ephemeral_1h_input_tokens", None) if breakdown else None
            if write_5m is None and write_1h is None:
                if self.valves.CACHE_TTL == "1 hour":
                    write_1h = cache_creation_input_tokens
                else:
                    write_5m = cache_creation_input_tokens
            total_usage["_cache_write_5m"] = total_usage.get("_cache_write_5m", 0) + (write_5m or 0)
            total_usage["_cache_write_1h"] = total_usage.get("_cache_write_1h", 0) + (write_1h or 0)
            logger.debug(
                f" Usage stats: input={input_tokens}, output={current_output_tokens}, "
                f"cache_creation={cache_creation_input_tokens}, cache_read={cache_read_input_tokens}"
            )
        else:
            cache_creation_input_tokens = 0
            cache_read_input_tokens = 0
            write_5m = write_1h = 0
            logger.debug(f" Usage stats: input={input_tokens}, output={current_output_tokens}")

        total_usage["_calls"] = total_usage.get("_calls", 0) + 1
        ModelPricing.record_call(
            total_usage,
            input_tokens=input_tokens or 0,
            output_tokens=current_output_tokens or 0,
            cache_write_5m=write_5m or 0,
            cache_write_1h=write_1h or 0,
            cache_read=cache_read_input_tokens,
        )
        ModelPricing.record_billing_modifiers(usage, total_usage)

        # Two different questions, deliberately kept apart:
        #
        # "What did this turn cost?" -> cumulative. Every call is billed
        #   separately, so the usage dict sums input, output and cache traffic.
        # "How full is the context window?" -> point in time. Never a sum: call
        #   N's input already CONTAINS calls 1..N-1's outputs, so adding the
        #   running output total on top counts every intermediate answer twice
        #   and the error grows with each tool iteration.
        #
        # `_ctx_*` are private (stripped before the usage dict is handed to
        # OpenWebUI) and describe the last call only.
        total_usage["_ctx_input"] = (
            input_tokens + cache_creation_input_tokens + cache_read_input_tokens
        )
        total_usage["_ctx_output"] = current_output_tokens
        # OpenWebUI's contract (utils/response.py normalize_usage):
        # total_tokens == input_tokens + output_tokens, with cache traffic kept
        # in its own two fields. Adding the cache counters here double-counted
        # them against every other provider on the analytics page.
        total_usage["total_tokens"] = (
            total_usage.get("input_tokens", 0) + total_usage.get("output_tokens", 0)
        )
        logger.debug(f" Accumulated usage: {total_usage}")

        return stream_output_tokens

    @staticmethod
    def _public_usage(total_usage: dict[str, int]) -> dict[str, int]:
        """Project the internal usage tally onto OpenWebUI's usage schema.

        OpenWebUI reads token counts through two different field pairs, and it
        asks a different question with each. Filling both lets one usage dict
        answer both correctly instead of forcing a compromise:

        `input_tokens`/`output_tokens`/`total_tokens` -- cumulative over the
            whole turn, input counted UNCACHED-ONLY. This is OpenWebUI's own
            convention (`utils/anthropic.py` derives `input_tokens` as
            `prompt_tokens - cache_creation - cache_read`) and matches how the
            Anthropic API reports `input_tokens` natively. Cost and the
            analytics page read these, and cache traffic stays in its own two
            fields so nothing is counted twice.
        `prompt_tokens`/`completion_tokens` -- the LAST call only, with input
            counted in FULL (uncached + cache writes + cache reads). This is
            the real occupancy of the context window, which is what the
            auto-compaction reader needs. Cumulative sums would understate it
            badly under caching (most input arrives as cache reads), so
            compaction would fire far too late or never.

        `cache_n` is deliberately NOT set: the compaction reader adds it on top
        of `prompt_tokens`, which already includes the cached tokens here.
        """

        public = {k: v for k, v in total_usage.items() if not k.startswith("_")}
        public["prompt_tokens"] = total_usage.get("_ctx_input", 0)
        public["completion_tokens"] = total_usage.get("_ctx_output", 0)
        return public

    @staticmethod
    async def _wait_before_retry(attempt: int) -> None:
        """About 1, 2, 4, 8 s, then 10 s; the random part keeps parallel chats from retrying together."""
        await asyncio.sleep(min(2 ** (attempt - 1), 10) * random.uniform(0.8, 1.2))

    async def _handle_stream_exception(
        self,
        exc: Exception,
        *,
        retry_attempts: int,
        request_ctx: PipeRequestContext,
    ) -> tuple[bool, int, str]:
        """Central stream exception policy.

        Returns: (should_retry, updated_retry_attempts, response_suffix)
        """

        max_retries = self.valves.MAX_RETRIES
        status = StatusEmitter(request_ctx.emit_event)

        non_retry_map: dict[type[Exception], str] = {
            RateLimitError: f"\n\n⚠️ Rate limit exceeded - maximum retries ({max_retries}) reached. Please try again later.",
            AuthenticationError: f"\n\nError: API key issues. Reason: {getattr(exc, 'message', str(exc))}",
            PermissionDeniedError: f"\n\nError: Permission denied. Reason: {getattr(exc, 'message', str(exc))}",
            NotFoundError: f"\n\nError: Resource not found. Reason: {getattr(exc, 'message', str(exc))}",
            BadRequestError: f"\n\nError: Invalid request format. Reason: {getattr(exc, 'message', str(exc))}",
            UnprocessableEntityError: f"\n\nError: Unprocessable entity. Reason: {getattr(exc, 'message', str(exc))}",
        }

        if getattr(exc, "error_code", None) in self._URL_BLOCKED_CODES:
            await self.handle_errors(exc, request_ctx.event_emitter)
            return (False, retry_attempts, f"\n\nError: {self._URL_BLOCKED_MESSAGE}")

        for error_type, suffix in non_retry_map.items():
            if isinstance(exc, error_type):
                await self.handle_errors(exc, request_ctx.event_emitter)
                return (False, retry_attempts, suffix)

        retryable_with_status: list[tuple[type[Exception], str, str]] = [
            (OverloadedError, "⏳ API overloaded, retrying...", "🔧 API overloaded"),
            (InternalServerError, "⏳ Server error, retrying...", "🔧 Server error"),
            (APIConnectionError, "🌐 Connection error, retrying...", "🌐 Network connection failed"),
        ]

        for error_type, status_label, fail_label in retryable_with_status:
            if isinstance(exc, error_type):
                retry_attempts += 1
                if retry_attempts <= max_retries:
                    await status.activity(f"{status_label} ({retry_attempts}/{max_retries})")
                    await self._wait_before_retry(retry_attempts)
                    return (True, retry_attempts, "")

                await self.handle_errors(exc, request_ctx.event_emitter)
                if isinstance(exc, APIConnectionError):
                    return (
                        False,
                        retry_attempts,
                        f"\n\n{fail_label} after {max_retries} attempts. Please check your connection.",
                    )
                return (
                    False,
                    retry_attempts,
                    f"\n\n{fail_label} - maximum retries ({max_retries}) reached. Please try again later.",
                )

        if isinstance(exc, APIStatusError):
            error_body = getattr(exc, "body", None) or {}
            error_info = error_body.get("error", {}) if isinstance(error_body, dict) else {}
            is_overloaded = error_info.get("type") == "overloaded_error"

            if is_overloaded and retry_attempts < max_retries:
                retry_attempts += 1
                await status.activity(
                    f"⏳ API overloaded (streaming), retrying... ({retry_attempts}/{max_retries})"
                )
                await self._wait_before_retry(retry_attempts)
                return (True, retry_attempts, "")

            await self.handle_errors(exc, request_ctx.event_emitter)
            if is_overloaded:
                return (
                    False,
                    retry_attempts,
                    f"\n\n🔧 API overloaded (streaming) - maximum retries ({max_retries}) reached. Please try again later.",
                )
            return (
                False,
                retry_attempts,
                f"\n\nError: Anthropic API error. Reason: {getattr(exc, 'message', str(exc))}",
            )

        await self.handle_errors(exc, request_ctx.event_emitter)
        return (
            False,
            retry_attempts,
            f"\n\nError: {type(exc).__name__} occurred. Reason: {exc}",
        )

    async def _apply_sdk_stop_reason_fallback(
        self,
        *,
        sdk_final_message: Any,
        conversation_ended: bool,
        has_pending_tool_calls: bool,
        tool_calls: list[dict[str, Any]],
        tool_loop_iteration: int,
        payload_for_stream: dict[str, Any],
        stream_event_counts: dict[str, int],
        request_ctx: PipeRequestContext,
    ) -> tuple[bool, bool, list[dict[str, Any]]]:
        """Apply fallback stop-reason logic when message_delta was missing."""

        if not sdk_final_message or conversation_ended or has_pending_tool_calls:
            return conversation_ended, has_pending_tool_calls, tool_calls

        status = StatusEmitter(request_ctx.emit_event)

        sdk_stop = getattr(sdk_final_message, "stop_reason", None)
        sdk_content = getattr(sdk_final_message, "content", [])

        if sdk_stop:
            logger.info(f"📍 Fallback stop_reason from SDK message: {sdk_stop}")
            if sdk_stop == "end_turn":
                conversation_ended = True
            elif sdk_stop == "tool_use":
                has_pending_tool_calls = True
                if not tool_calls:
                    for block in sdk_content:
                        if getattr(block, "type", None) == "tool_use":
                            logger.warning(
                                f"📍 Rebuilding tool_call from SDK: {getattr(block, 'name', '?')}"
                            )
                            tool_calls.append(
                                {
                                    "type": "tool_result",
                                    "tool_use_id": getattr(block, "id", ""),
                                    "content": "Error: tool call was not processed during streaming",
                                    "is_error": True,
                                }
                            )
            elif sdk_stop == "pause_turn":
                has_pending_tool_calls = True
                await status.activity("⏳ Long-running turn paused, continuing...")
            elif sdk_stop == "compaction":
                has_pending_tool_calls = True
            elif sdk_stop in (
                "max_tokens",
                "refusal",
                "stop_sequence",
                "model_context_window_exceeded",
            ):
                conversation_ended = True
                if sdk_stop == "max_tokens":
                    # Same wording as the streaming path: this is the per-call
                    # output ceiling, not the context window.
                    _cap = payload_for_stream.get("max_tokens")
                    await request_ctx.note(
                        "\n\n⚠️ Response cut off: the model hit its output limit"
                        + (f" (max_tokens = {_cap:,})" if _cap else "")
                        + ". This is not the context window — raise max_tokens for this model."
                    )
                elif sdk_stop == "model_context_window_exceeded":
                    await request_ctx.note("\n\n⚠️ Context window exceeded.")
                elif sdk_stop == "refusal":
                    _stop_details = getattr(sdk_final_message, "stop_details", None)
                    _ref_msg = self._refusal_message(_stop_details)
                    if request_ctx.items is not None:
                        await request_ctx.note("\n\n" + _ref_msg)
                    else:
                        await request_ctx.emit_block(_ref_msg)
            else:
                # Any other reason ends the turn too; only a missing one is a
                # truncated stream that the main loop sends again.
                conversation_ended = True
                request_ctx.state.tool_use.cancel_running()
                if sdk_stop == "schema_enforcement_failed":
                    await request_ctx.note(self._SCHEMA_FAILED_NOTE)
                else:
                    logger.warning(f"Unknown stop_reason '{sdk_stop}', ending the turn")
        elif not sdk_content:
            logger.warning(
                f"⚠️ Empty API response (no stop_reason, no content). "
                f"Container: {payload_for_stream.get('container', 'NONE')}. "
                f"Events: {stream_event_counts}. Treating as end_turn."
            )
            conversation_ended = True
            if tool_loop_iteration > 1:
                await request_ctx.note(
                    "\n\n⚠️ Code execution continuation returned empty response. "
                    "The container may have timed out."
                )
        else:
            # stop_reason is None but content exists (e.g. thinking + server_tool blocks
            # without any text). This typically happens when the API is overloaded and
            # returns a truncated stream after 200 OK. Anthropic warns:
            # "When receiving a streaming response via SSE, it's possible that an error
            # can occur after returning a 200 response."
            # We leave conversation_ended=False here so the main loop's safety-break
            # section can detect this and trigger an auto-retry.
            block_types = [getattr(b, "type", "?") for b in sdk_content]
            has_text = any(
                getattr(b, "type", None) == "text"
                and len(getattr(b, "text", "") or "") > 0
                for b in sdk_content
            )
            logger.warning(
                f"⚠️ Truncated stream: no stop_reason but content present. "
                f"Blocks: {block_types}. has_text={has_text}. "
                f"Container: {payload_for_stream.get('container', 'NONE')}. "
                f"Events: {stream_event_counts}."
            )
            # Don't set conversation_ended — let the safety-break handle retry logic

        return conversation_ended, has_pending_tool_calls, tool_calls

    async def handle_errors(
        self,
        exception,
        __event_emitter__: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ):
        """Map an exception to a user-facing message and emit error/status events."""
        # Determine specific error message based on exception type
        if getattr(exception, "error_code", None) in self._URL_BLOCKED_CODES:
            error_msg = str(exception)
            user_msg = f"🌐 {self._URL_BLOCKED_MESSAGE}"
        elif isinstance(exception, RateLimitError):
            error_msg = "Rate limit exceeded. Please wait before making more requests."
            user_msg = "⚠️ Rate limit reached. Please try again in a moment."
        elif isinstance(exception, AuthenticationError):
            error_msg = "Authentication failed. Please check your API key."
            user_msg = (
                "🔑 Invalid API key. Please verify your Anthropic API key is correct."
            )
        elif isinstance(exception, PermissionDeniedError):
            error_msg = (
                "Permission denied. Your API key may not have access to this resource."
            )
            user_msg = "🚫 Access denied. Your API key doesn't have permission for this request."
        elif isinstance(exception, NotFoundError):
            error_msg = (
                "Resource not found. The requested model or endpoint may not exist."
            )
            user_msg = "❓ Resource not found. Please check if the model is available."
        elif isinstance(exception, BadRequestError):
            error_msg = f"Bad request: {str(exception)}"
            user_msg = (
                "📝 Invalid request format. Please check your input and try again."
            )
        elif isinstance(exception, UnprocessableEntityError):
            error_msg = f"Unprocessable entity: {str(exception)}"
            user_msg = "📄 Request format issue. Please check your message structure and try again."
        elif isinstance(exception, InternalServerError):
            error_msg = "Anthropic server error. Please try again later."
            user_msg = (
                "🔧 Server temporarily unavailable. Please try again in a few moments."
            )
        elif isinstance(exception, APIConnectionError):
            error_msg = (
                "Network connection error. Please check your internet connection."
            )
            user_msg = "🌐 Connection error. Please check your network and try again."
        elif isinstance(exception, APIStatusError):
            status_code = getattr(exception, "status_code", "Unknown")
            error_msg = f"API Error ({status_code}): {str(exception)}"
            user_msg = (
                f"⚡ API Error ({status_code}). Please try again or contact support."
            )
        else:
            error_msg = f"Unexpected error: {str(exception)}"
            user_msg = "💥 An unexpected error occurred. Please try again."

        logger.error(f"Exception: {error_msg}")
        # Add request ID if available for debugging
        if isinstance(exception, APIStatusError) and hasattr(exception, "response"):
            try:
                request_id = exception.response.headers.get("request-id")
                if request_id:
                    logger.info(f"Request ID: %s", request_id)
            except Exception:
                pass  # Ignore if we can't get request ID

        await self.emit_event(
            {
                "type": "notification",
                "data": {
                    "type": "error",
                    "content": user_msg,
                },
            },
            __event_emitter__,
        )

        tb = traceback.format_exc()

        await self.emit_event(
            {
                "type": "source",
                "data": {
                    "source": {"name": "Anthropic Error", "url": None},
                    "document": [tb],
                    "metadata": [
                        {
                            "source": "anthropic api",
                            "type": "error",
                            "date_accessed": datetime.utcnow().isoformat(),
                        }
                    ],
                },
            },
            __event_emitter__,
        )
        await self.emit_event(
            {
                "type": "status",
                "data": {
                    "description": "❌ Response with Errors",
                    "done": True,
                },
            },
            __event_emitter__,
        )

    async def handle_citation(self, event, __event_emitter__, citation_counter=None):
        """
        Handle web search citation events from Anthropic API and emit appropriate source events to OpenWebUI.

        Args:
            event: The citation event from Anthropic (content_block_delta with citations_delta)
            __event_emitter__: OpenWebUI event emitter function
            citation_counter: Optional citation number for inline citations
        """
        try:
            logger.debug(
                f" Processing citation event type: {getattr(event, 'type', 'unknown')}"
            )

            # Extract citation from delta within content_block_delta event
            delta = getattr(event, "delta", None)
            citation = None

            if delta and hasattr(delta, "citation"):
                citation = delta.citation
            elif hasattr(event, "citation"):
                # Fallback: direct citation in event
                citation = event.citation

            if not citation:
                logger.debug(f"No citation data found in event")
                return

            logger.debug(f" Citation data found: {getattr(citation, 'type', None) or (citation.get('type') if isinstance(citation, dict) else '?')}")

            # Only handle web search result citations
            citation_type = getattr(citation, "type", "")
            if citation_type != "web_search_result_location":
                logger.debug(f" Skipping non-web-search citation type: {citation_type}")
                return

            # Extract web search citation information
            url = getattr(citation, "url", "")
            title = getattr(citation, "title", "Unknown Source")
            cited_text = getattr(citation, "cited_text", "")

            # CRITICAL: metadata.source is used by OpenWebUI as the grouping ID
            # Must be unique for each citation to prevent Citation merging
            metadata = {
                "source": f"{url}#{citation_counter}",
                "date_accessed": datetime.now().isoformat(),
                "name": f"[{citation_counter}]",
            }

            source_data = {
                "source": {
                    "name": title,
                    "url": url,
                    "id": f"{citation_counter}",  # Unique source ID
                },
                "document": [cited_text],
                "metadata": [metadata],
            }

            # Emit the source event
            await self.emit_event(
                {"type": "source", "data": source_data}, __event_emitter__
            )

        except Exception as e:
            logger.error(f"Error handling citation: {str(e)}")
            await self.handle_errors(e, __event_emitter__)

    async def emit_event(
        self,
        event: Dict[str, Any],
        __event_emitter__: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ) -> None:
        """
        Safely emit an event, handling None __event_emitter__ (e.g., in Channel contexts).

        In OpenWebUI Channels, when models are mentioned, __event_emitter__ is None
        because the channel context doesn't provide a socket connection for status updates.
        This helper prevents 'NoneType' object is not callable errors.
        """
        if __event_emitter__ is None:
            return
        try:
            await __event_emitter__(event)
        except Exception as e:
            logger.warning(f"Event emitter failed: {e}")

    def _convert_sdk_message_to_api_blocks(self, message) -> list:
        """Convert SDK accumulated BetaMessage content to API-compatible block dicts.

        Mirrors the SDK's own tool runner behavior: keeps ALL content blocks
        (including server_tool_use, *_tool_result, compaction) to preserve
        thinking block positions and compaction boundaries. Skips structural
        meta-events (context_cleared).

        Strict key sanitization is applied ONLY to thinking/redacted_thinking
        blocks (to prevent cache_control from being sent). All other blocks
        are passed through with minimal processing.
        """
        blocks = []
        for block in message.content:
            block_dict = self._api_block(block)
            if block_dict is not None:
                blocks.append(block_dict)
        return open_calls_last(blocks)

    def _api_block(self, block) -> Optional[dict]:
        """One SDK content block as the API takes it back, or None for meta-events.

        Shared by the tool loop and the output items, so a block reads the same
        whether it is replayed mid-turn or from OpenWebUI on the next turn.
        """
        block_dict = block.model_dump(exclude_none=True)
        block_type = block_dict.get("type", "")

        # Skip structural meta-events (not real content blocks)
        if block_type in self._SKIP_BLOCK_TYPES:
            return None

        # Compaction: preserve as {type: "compaction"} so the API
        # recognises the boundary and drops all prior content blocks.
        if block_type == "compaction":
            content = block_dict.get("content", "")
            return {"type": "compaction", "content": content} if content else None

        # Thinking/redacted_thinking: strict key sanitization
        sanitize_keys = self._SANITIZE_BLOCK_KEYS.get(block_type)
        if sanitize_keys is not None:
            return {k: v for k, v in block_dict.items() if k in sanitize_keys}

        # Text blocks: strip citations (response-only presentation data)
        if block_type == "text":
            block_dict.pop("citations", None)
            return block_dict

        # Strip a "direct" caller from every block: the API rejects it on
        # tool_use, and replay rebuilds *_tool_result blocks without it, so
        # keeping it here breaks the cache prefix on the next turn. A
        # programmatic caller stays (needed for code_execution routing).
        caller = block_dict.get("caller")
        if isinstance(caller, dict) and caller.get("type") == "direct":
            block_dict.pop("caller", None)

        # All other blocks (tool_use, server_tool_use, *_tool_result, etc.):
        # pass through as-is to preserve thinking block positions
        return block_dict

    async def pipe(
        self,
        body: dict[str, Any],
        __user__: Dict[str, Any],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        __metadata__: dict[str, Any] = {},
        __tools__: Optional[Dict[str, Dict[str, Any]]] = None,
        __files__: Optional[Dict[str, Any]] = None,
        __task__: Optional[dict[str, Any]] = None,
        __task_body__: Optional[dict[str, Any]] = None,
        __request__: Optional[Any] = None,
        __event_call__: Optional[Callable[[Dict[str, Any]], Awaitable[Any]]] = None,
    ):
        """OpenWebUI entry point.

        In a chat on OpenWebUI >= 0.12.2 the answer streams as output items:
        pipe() returns their event generator, and OpenWebUI renders and stores
        the message from it (shared/output_items.py). Task models, API clients,
        channels, sub-agents and older OpenWebUI get text as before.
        """
        args = dict(
            body=body, __user__=__user__, __event_emitter__=__event_emitter__, __metadata__=__metadata__,
            __tools__=__tools__, __files__=__files__, __task__=__task__, __task_body__=__task_body__,
            __request__=__request__, __event_call__=__event_call__,
        )
        self._start_legacy_migration(str(body.get("model") or ""))
        args["__owui_model__"] = body.get("model")
        await self._ensure_model_capabilities()
        body = args["body"] = await self._resolve_newest_model(body)
        if not self._streams_items(body, __event_emitter__, __metadata__, __task__, __request__):
            logger.debug("pipe(): text mode")
            return await self._pipe_run(**args)
        logger.debug("pipe(): output item mode")
        items = ItemStream()
        return self._item_events(items, self._pipe_run(**args, __items__=items))

    @staticmethod
    def _streams_items(body: dict, event_emitter: Any, metadata: Optional[dict], task: Any, request: Any) -> bool:
        """Whether OpenWebUI will consume output item events from this call.

        Its middleware applies them only when it built an event emitter, i.e. for
        a chat_id + message_id; without one the stream goes to the client raw.
        body["tools"] does not matter: OpenWebUI fills it in every chat with
        tools (native function calling), and it only runs function_call items
        that have no output, which the item stream never leaves behind.
        """
        metadata = metadata or {}
        chat_id = str(metadata.get("chat_id") or "")
        internal = request is not None and getattr(getattr(request, "state", None), "internal", False) is True
        return bool(
            body.get("stream", True)
            and event_emitter is not None
            and not task
            and chat_id
            and metadata.get("message_id")
            and not chat_id.startswith("channel:")
            and not internal
            and not _owui_version_below((0, 12, 2))
        )

    @staticmethod
    def _tool_limit_note(used: int, limit: int) -> str:
        """What Claude is told in a tool result when few tool calls are left, else ""."""
        remaining = limit - used
        if remaining == 1:
            return (
                f"[Tool call limit: {used}/{limit} used, 1 left. The turn ends after the next tool call. "
                "Answer in text now instead of calling more tools, and suggest that the user continues if needed.]"
            )
        if 1 < remaining <= 5:
            return f"[Tool call limit: {used}/{limit} used, {remaining} left. Plan the remaining tool calls carefully.]"
        return ""

    @staticmethod
    async def _unfold_message_start(stream: Any):
        """The stream's events, with blocks that came inside message_start as events of their own.

        When a running code execution script makes its next tool call, the API
        sends that tool_use complete in message_start, with the stop reason
        set and without any content_block event.
        """
        pending_stop = None
        async for event in stream:
            event_type = getattr(event, "type", None)
            if event_type == "message_stop" and pending_stop:
                yield pending_stop
                pending_stop = None
            yield event
            if event_type == "message_delta" and getattr(getattr(event, "delta", None), "stop_reason", None):
                pending_stop = None
            if event_type != "message_start":
                continue
            message = getattr(event, "message", None)
            blocks = list(getattr(message, "content", None) or [])
            for index, block in enumerate(blocks):
                yield SimpleNamespace(type="content_block_start", index=index, content_block=block)
                block_type = getattr(block, "type", None)
                delta = None
                if block_type == "text":
                    delta = SimpleNamespace(type="text_delta", text=block.text)
                elif block_type == "thinking":
                    delta = SimpleNamespace(type="thinking_delta", thinking=block.thinking)
                elif block_type == "server_tool_use":
                    delta = SimpleNamespace(type="input_json_delta", partial_json=json.dumps(getattr(block, "input", None) or {}))
                if delta is not None:  # a tool_use start already carries its input
                    yield SimpleNamespace(type="content_block_delta", index=index, delta=delta)
                yield SimpleNamespace(type="content_block_stop", index=index, content_block=block)
            if blocks and getattr(message, "stop_reason", None):
                pending_stop = SimpleNamespace(type="message_delta", usage=None, delta=SimpleNamespace(
                    stop_reason=message.stop_reason, container=getattr(message, "container", None),
                    stop_details=getattr(message, "stop_details", None)))
        if pending_stop:
            yield pending_stop

    async def _item_events(self, items: Any, run: Any):
        """Yield the item events while the pipe runs; stopping the stream cancels the run."""
        task = asyncio.ensure_future(run)
        try:
            while not (task.done() and items.queue.empty()):
                getter = asyncio.ensure_future(items.queue.get())
                done, _ = await asyncio.wait({getter, task}, return_when=asyncio.FIRST_COMPLETED)
                if getter in done:
                    yield getter.result()
                else:
                    getter.cancel()
            failed = ""
            try:
                result = task.result()
            except Exception as e:
                # Calls left in_progress count as pending for OpenWebUI's
                # "continue", which would run them itself: close them first.
                self.logger.exception("Pipe run failed while streaming items")
                result, failed = None, "error"
                items.note(f"\n\nError: {e}")
            # An early return (missing API key, ...) streamed nothing: show its text.
            if not items.items and isinstance(result, str) and result.strip():
                items.note(result)
            items.finish(failed)
            items.completed(items.usage)
            while not items.queue.empty():
                yield items.queue.get_nowait()
        finally:
            if not task.done():
                task.cancel()

    async def _pipe_run(
        self,
        body: dict[str, Any],
        __user__: Dict[str, Any],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        __metadata__: dict[str, Any] = {},
        __tools__: Optional[Dict[str, Dict[str, Any]]] = None,
        __files__: Optional[Dict[str, Any]] = None,
        __task__: Optional[dict[str, Any]] = None,
        __task_body__: Optional[dict[str, Any]] = None,
        __request__: Optional[Any] = None,
        __event_call__: Optional[Callable[[Dict[str, Any]], Awaitable[Any]]] = None,
        __items__: Any = None,
        __owui_model__: Optional[str] = None,
    ):
        """
        OpenWebUI Claude streaming pipe with integrated streaming logic.

        ``__owui_model__`` is the id OpenWebUI knows; it differs from
        ``body["model"]`` when a "newest" entry was resolved.
        """
        __owui_model__ = __owui_model__ or body.get("model")
        # =========================================================================
        # PHASE 1: RESPONSE ACCUMULATION STATE
        # =========================================================================
        request_ctx = PipeRequestContext(pipe=self, event_emitter=__event_emitter__)
        request_ctx.items = __items__
        TOOL_STARTED.set(__items__.started if __items__ is not None else None)
        final_message = request_ctx.final_message
        emit_event_local = request_ctx.emit_event
        emit_message_delta = request_ctx.emit_delta
        emit_message_replace = request_ctx.emit_replace
        update_content_block = request_ctx.update_content_block
        final_text = request_ctx.text
        status = StatusEmitter(emit_event_local)
        request_ctx.status = status
        request_ctx.metadata = __metadata__ or {}
        request_ctx.user = __user__ or {}
        request_ctx.tools = __tools__
        # Content-block dispatch. Handlers own one block family each and read
        # everything off request_ctx; families not migrated yet return False and
        # fall through to the inline chain below.
        handler_registry = HandlerRegistry(default_handlers())
        # Bound here, not only inside the try below: the finalisation phase reads
        # it from outside the try block.
        is_internal = False

        # Run marker. Every later lifecycle line carries the same `run=`, so a log
        # window can be split into invocations without guessing from timestamps —
        # the thing that made the doubled cache-diagnostics block hard to pin down.
        run_id = request_ctx.run_id
        logger.info(
            "[RUN %s] pipe() start chat_id=%s message_id=%s session_id=%s",
            run_id,
            (__metadata__ or {}).get("chat_id"),
            (__metadata__ or {}).get("message_id"),
            (__metadata__ or {}).get("session_id"),
        )


        try:
            # =========================================================================
            # PHASE 2: VALIDATION & SETUP
            # =========================================================================

            # Debug: Log all Valves and UserValves settings
            if logger.isEnabledFor(logging.DEBUG):
                # Environment first: most bug reports come down to an OpenWebUI
                # version whose behaviour differs from the one under test.
                logger.debug(f"OpenWebUI version: {OPENWEBUI_VERSION}")
                logger.debug(f"Valves: {self.valves.model_dump(exclude={'ANTHROPIC_API_KEY'})}")
                user_valves = __user__.get("valves")
                if user_valves and hasattr(user_valves, "model_dump"):
                    logger.debug(f"UserValves: {user_valves.model_dump(exclude={'ANTHROPIC_API_KEY'})}")

            # Get API key - check UserValves first, then fall back to admin valve
            user_valves = __user__.get("valves")
            user_api_key = getattr(user_valves, "ANTHROPIC_API_KEY", "") if user_valves else ""
            api_key = user_api_key.strip() if user_api_key and user_api_key.strip() else self.valves.ANTHROPIC_API_KEY
            # Compare against the plaintext: an encrypted valve never equals the
            # placeholder, so an unconfigured pipe would otherwise sail past this
            # check and fail later with a 401.
            resolved_api_key = decrypt_valve_secret(api_key).strip()
            if not resolved_api_key or resolved_api_key == "Your API Key Here":
                error_msg = "Error: No API key configured. Set it in admin Valves or your personal UserValves."
                logger.error(f"{error_msg}")
                await status.complete("No API Key Set!")
                return error_msg

            # Publish this user's block visibility preference for the formatters,
            # which are too deep in the call chain to be handed a request context.
            HIDDEN_BLOCKS.set(
                self._parse_hidden_blocks(getattr(user_valves, "HIDE_BLOCKS", None))
            )

            # Human-in-the-loop tool approval (OpenWebUI 0.11.1+). The mode is a
            # per-conversation chat param; automations, channel replies and
            # temporary chats never carry "ask". Without an __event_call__ there
            # is no channel to ask on, so the gate stays open — matching
            # OpenWebUI, which also only prompts in a saved conversation.
            TOOL_APPROVAL.set(
                (
                    (__metadata__ or {}).get("params", {}).get("tool_approval_mode", "full"),
                    __event_call__,
                )
            )

            # OpenWebUI marks sub-agent runs with request.state.internal; it is
            # the same flag OpenWebUI itself uses to skip chat persistence and to
            # refuse nested delegation. Such a run has no human reader -- its
            # text is handed straight to the parent agent -- so strip the whole
            # presentation layer and emit plain prose.
            is_internal = bool(
                __request__ is not None
                and getattr(getattr(__request__, "state", None), "internal", False) is True
            )
            SLIM_OUTPUT.set(is_internal)
            if is_internal:
                logger.debug("Internal (sub-agent) run: emitting slim prose output")

            # STEP 1: Detect if task model (generate title, tags, follow-ups etc.), handle it separately
            if __task__:
                return await self._run_task_model_request(body, task=__task__)

            # STEP 2: Await tools if needed
            if inspect.isawaitable(__tools__):
                __tools__ = await __tools__

            # STEP 2.5: OpenWebUI's builtin tools arrive in __tools__, already
            # narrowed to what the admin allows for the model.
            builtin_tools = {}

            # Merge external tools from metadata (Open Terminal, external tool servers)
            # These have callables for execution but are not in __tools__ or builtin_tools
            metadata_tools = __metadata__.get("tools", {}) if __metadata__ else {}
            if metadata_tools:
                for t_name, t_data in metadata_tools.items():
                    if t_name not in builtin_tools and (not __tools__ or t_name not in __tools__):
                        if isinstance(t_data, dict) and t_data.get("callable"):
                            builtin_tools[t_name] = t_data
                if builtin_tools:
                    logger.debug(
                        f"After metadata merge, builtin_tools: {list(builtin_tools.keys())}"
                    )

            # STEP 3: OpenWebUI < 0.10 only — an unset function_calling meant the
            # prompt-based mode there, which bypasses this pipe's tool loop. From
            # 0.10 on unset means native, and an explicit "legacy" is the admin's call.
            if __tools__ and MODELS_AVAILABLE and _owui_version_below((0, 10, 0)):
                openwebui_model_id = (__metadata__ or {}).get("model_id") or __owui_model__
                try:
                    model = Models.get_model_by_id(openwebui_model_id) if openwebui_model_id else None
                    if inspect.isawaitable(model):  # sync before OpenWebUI 0.9
                        model = await model
                    params = dict(model.params or {}) if model else {}
                    if model and params.get("function_calling") != "native":
                        params["function_calling"] = "native"
                        form_data = model.model_dump()
                        form_data["params"] = params
                        updated = Models.update_model_by_id(openwebui_model_id, ModelForm(**form_data))
                        if inspect.isawaitable(updated):
                            await updated
                        await emit_event_local({
                            "type": "notification",
                            "data": {
                                "type": "info",
                                "content": f"Enabling native function calling for model: {openwebui_model_id}. Please re-run your query.",
                            },
                        })
                except Exception as e:
                    logger.warning(f"Could not auto-enable native function calling: {e}")

            # Tell middleware to skip reasoning tag detection — the pipe renders
            # its own <details type="reasoning"> blocks which must not be re-parsed.
            if __metadata__ is not None:
                __metadata__.setdefault("params", {})["reasoning_tags"] = False

            # OpenWebUI Tool Search manifest: with Claude's tool search on, its
            # tools go out with native `defer_loading` instead (request/tools.py),
            # so the manifest's "call search_tools" instruction would point at a
            # missing tool. With it off, OWUI's search runs and needs the manifest.
            if (
                __metadata__
                and __metadata__.get("deferred_tools")
                and self._native_tool_search_active(body["model"].split("/")[-1], __user__)
            ):
                for msg in body.get("messages", []):
                    if msg.get("role") == "system" and isinstance(msg.get("content"), str):
                        msg["content"] = OWUI_TOOL_MANIFEST_RE.sub("", msg["content"])

            # OpenWebUI's Web Search / Code Interpreter buttons, read here so the
            # Companion Filter is optional: with the valve on, the button means
            # the Anthropic tool. OpenWebUI's own tools then drop out in
            # _create_payload, and the pyodide note it appended for its
            # execute_code goes too (constant text, so the cached prefix holds).
            features = (__metadata__ or {}).get("features") or {}
            if features.get("web_search") and self.valves.WEB_SEARCH and __metadata__ is not None:
                __metadata__["web_search_enforced"] = True
            if (
                features.get("code_interpreter")
                and self.valves.CODE_EXECUTION
                and CODE_INTERPRETER_PYODIDE_PROMPT
                and owui_builtin_allowed(__metadata__, "code_interpreter")
            ):
                for msg in body.get("messages", []):
                    if msg.get("role") == "system" and isinstance(msg.get("content"), str):
                        # OpenWebUI appends it as "\n" + prompt (utils/misc.py update_message_content).
                        msg["content"] = (
                            msg["content"]
                            .replace("\n" + CODE_INTERPRETER_PYODIDE_PROMPT, "")
                            .replace(CODE_INTERPRETER_PYODIDE_PROMPT, "")
                        )

            payload, headers, new_marker_metadata, api_tool_names = await self._create_payload(
                body, __metadata__, __user__, __tools__, __event_emitter__, __files__
            )

            # =========================================================================
            # PHASE 3: STREAMING STATE INITIALIZATION
            # =========================================================================
            api_key = headers.get("x-api-key", self.valves.ANTHROPIC_API_KEY)
            # Use UserValves API key if available (override header-level key too)
            if user_api_key and user_api_key.strip():
                api_key = user_api_key.strip()
                logger.debug("Using user-provided API key from UserValves")
            request_timeout = self.valves.REQUEST_TIMEOUT
            # Tool resolution and auth are settled — hand them to the handlers.
            request_ctx.api_key = api_key
            request_ctx.builtin_tools = builtin_tools
            request_ctx.api_tool_names = api_tool_names
            request_ctx.offered_tool_names = {t.get("name") for t in payload.get("tools") or []}
            client = self._build_anthropic_client(api_key, default_headers=headers, timeout=request_timeout)
            payload_for_stream = {k: v for k, v in payload.items() if k != "stream"}
            include_usage = (
                __user__["valves"].SHOW_TOKEN_COUNT != "Off"
                or body.get("stream_options", {}).get("include_usage", False)
            )
            total_usage: Optional[dict[str, int]] = None
            if include_usage:
                total_usage = {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "_ctx_input": 0, "_ctx_output": 0}
                if self.valves.CACHE_CONTROL != "cache disabled":
                    total_usage["cache_creation_input_tokens"] = 0
                    total_usage["cache_read_input_tokens"] = 0
            # Per-turn capture of Anthropic cache diagnostics (beta cache-diagnosis-2026-04-07).
            # First entry that has a non-null cache_miss_reason wins for display.
            cache_diagnostics_records: list[dict[str, Any]] = []
            cache_diagnostics_chat_id: Optional[str] = (
                __metadata__.get("chat_id") if __metadata__ else None
            )

            # Stream configuration from valves
            max_function_calls = self.valves.MAX_TOOL_CALLS

            # Thinking state lives on request_ctx.state.thinking, owned by
            # ThinkingBlockHandler. Compaction likewise on .state.compaction.

            # SDK-accumulated message: captured after each stream completes
            # Replaces manual api_assistant_blocks/thinking_blocks accumulation
            sdk_final_message = None

            # Tool execution state is owned by ClientToolUseBlockHandler and lives on
            # request_ctx.state.tool_use. The alias keeps the still-inline tool-result
            # processing below on the same object the handler mutates.
            # Note: tool_use_blocks and current_tool_caller removed - SDK preserves these in accumulated message
            tool_use_state = request_ctx.state.tool_use
            has_pending_tool_calls = False
            tool_calls = []

            # Server-tool state (web_search, code_execution, text_editor) is owned by
            # ServerToolUseBlockHandler and the code-execution result handlers, and
            # lives on request_ctx.state.server_tool. The alias keeps the still-inline
            # sites below (programmatic tool-call capture, final flush) on the same
            # object those handlers mutate.
            server_tool_state = request_ctx.state.server_tool

            # Dynamic filtering detection:
            # If code_execution was NOT explicitly added to tools (no code_execution_20250825 or
            # code_execution_20260120 in payload), then any code_execution in the stream is from
            # dynamic filtering auto-injection → suppress UI.
            # If code_execution WAS explicitly added, code_exec blocks could be real code → show UI.
            payload_tools = payload.get("tools", [])
            has_explicit_code_execution = any(
                t.get("name") == "code_execution" for t in payload_tools
            )
            server_tool_state.has_explicit_code_execution = has_explicit_code_execution

            # Text/citation state is owned by TextBlockHandler and lives on
            # request_ctx.state.text. The alias keeps the still-inline call sites below
            # (metadata markers, tool-result flush, stop-reason messages) on the very
            # same object the handler mutates.
            text_state = request_ctx.state.text

            # Loop control state
            conversation_ended = False
            retry_attempts = 0
            current_function_calls = 0

            await status.waiting()

            # =========================================================================
            # PHASE 4: MAIN STREAMING LOOP
            # Continues until conversation ends or max tool calls reached
            # =========================================================================
            tool_loop_iteration = 0
            # Where this turn starts in the request; with output items the tool
            # loop rebuilds everything after it from the items (see below).
            items_base = len(payload_for_stream["messages"])
            message_thread = MessageThread()
            if not getattr(self.valves, "ENABLE_MESSAGE_THREADS", False):
                message_thread.disable()

            # What the turn holds when an API attempt starts; discard_attempt
            # goes back to it, so earlier tool-loop iterations keep their text.
            attempt_text = ""
            attempt_passthrough = 0

            async def discard_attempt() -> None:
                """Undo everything the current API attempt streamed, before it is sent again."""
                nonlocal has_pending_tool_calls, tool_calls, sdk_final_message
                if final_text() != attempt_text:
                    await emit_message_replace(attempt_text)
                final_message[:] = [attempt_text] if attempt_text else []
                text_state.reset_for_retry()
                request_ctx.state.thinking.reset_for_retry()
                server_tool_state.reset_for_retry()
                tool_use_state.reset_for_retry(attempt_passthrough)
                request_ctx.state.reset_current_block()
                has_pending_tool_calls, tool_calls, sdk_final_message = False, [], None
                if request_ctx.items is not None:
                    request_ctx.items.rollback()

            while (
                current_function_calls < max_function_calls
                and not conversation_ended
                and retry_attempts <= self.valves.MAX_RETRIES
            ):
                tool_loop_iteration += 1
                attempt_text = final_text()
                attempt_passthrough = len(tool_use_state.passthrough_calls)
                # Reset per-iteration state
                stream_output_tokens = 0
                stream_web_search_requests = 0

                try:
                    stream_event_counts = {}  # Track event types for diagnostics#
                    # Apply cache breakpoints right before sending to API
                    self._apply_cache_control(
                        payload_for_stream,
                        is_tool_loop=(tool_loop_iteration > 1),
                        iteration=tool_loop_iteration,
                    )
                    # Log message-hash diff vs previous request on same chat_id
                    # to pinpoint byte-drift that breaks the prompt cache prefix.
                    _diff_chat_id = __metadata__.get("chat_id") if __metadata__ else None
                    self._log_message_hash_diff(_diff_chat_id, payload_for_stream)
                    # Dump the full (stripped) outgoing payload so we can audit
                    # cache_control placement, tool list, message order and byte
                    # drift across turns without logging megabytes of base64.
                    if logger.isEnabledFor(logging.DEBUG):
                        try:
                            logger.debug(
                                "[PAYLOAD run=%s] iter=%d retry=%d %s",
                                run_id,
                                tool_loop_iteration,
                                retry_attempts,
                                json.dumps(
                                    self._strip_payload(payload_for_stream),
                                    ensure_ascii=False,
                                    separators=(",", ":"),
                                    default=str,
                                ),
                            )
                        except Exception as _pl_err:
                            logger.debug(f"[PAYLOAD] strip/log failed: {_pl_err}")
                    # Fast mode has its own rate limit; fail a fast request
                    # immediately instead of letting the SDK back off, so the
                    # 429 handler below can fall back to standard speed.
                    _stream_client = (
                        client.with_options(max_retries=0)
                        if payload_for_stream.get("speed") == "fast"
                        else client
                    )
                    if request_ctx.items is not None:
                        request_ctx.items.begin_response()
                    _request = message_thread.request(payload_for_stream)
                    if message_thread.threaded:
                        logger.debug(
                            "[THREAD run=%s] iter=%d %s, %d of %d message(s) sent",
                            run_id,
                            tool_loop_iteration,
                            _request["extra_body"]["thread"]["type"],
                            len(_request["messages"]),
                            len(payload_for_stream["messages"]),
                        )
                    async with _stream_client.beta.messages.stream(
                        **_request
                    ) as stream:
                        async for event in self._unfold_message_start(stream):
                            event_type = getattr(event, "type", None)
                            stream_event_counts[event_type] = stream_event_counts.get(event_type, 0) + 1
                            logger.debug(f"Received stream event: {event_type} | counts: {stream_event_counts}")
                            if event_type == "message_start":
                                # Note: Container ID is not in message_start for streaming;
                                # it arrives in message_delta.
                                stream_output_tokens = self._handle_message_start_usage(
                                    event,
                                    include_usage=include_usage,
                                    total_usage=total_usage if include_usage else None,
                                    stream_output_tokens=stream_output_tokens,
                                )
                                if getattr(self.valves, "ENABLE_CACHE_DIAGNOSTICS", False):
                                    msg = getattr(event, "message", None)
                                    msg_id = getattr(msg, "id", None) if msg else None
                                    # Capture HTTP request-id from response headers for
                                    # matching against the Anthropic Console / dashboard.
                                    http_request_id = None
                                    try:
                                        http_request_id = stream.response.headers.get("request-id")
                                    except Exception:
                                        pass
                                    # `diagnostics` is attached to the response Message when
                                    # the cache-diagnosis beta is active. SDK exposes it as
                                    # an attribute; fall back to dict-style for resilience.
                                    diag_obj = getattr(msg, "diagnostics", None) if msg else None
                                    if diag_obj is None and isinstance(msg, dict):
                                        diag_obj = msg.get("diagnostics")
                                    diag_dump = self._dump_sdk_obj(diag_obj) if diag_obj else None
                                    # Capture per-call usage (input/output/cache tokens).
                                    usage_obj = getattr(msg, "usage", None) if msg else None
                                    usage_dump = self._dump_sdk_obj(usage_obj) if usage_obj else None
                                    if msg_id or diag_dump or http_request_id or usage_dump:
                                        cache_diagnostics_records.append(
                                            {"message_id": msg_id, "request_id": http_request_id, "usage": usage_dump, "diagnostics": diag_dump}
                                        )
                                        logger.info(
                                            f"[CACHE-DIAG run={run_id}] record #{len(cache_diagnostics_records)} "
                                            f"iter={tool_loop_iteration} retry={retry_attempts} "
                                            f"chat_id={cache_diagnostics_chat_id} "
                                            f"message_id={msg_id} request_id={http_request_id} "
                                            f"usage={usage_dump} diagnostics={diag_dump}"
                                        )

                            # ---------------------------------------------------------
                            # EVENT: content_block_start
                            # Routed to the handler owning this block type; see
                            # stream/handlers.py for the block-type -> handler map.
                            # ---------------------------------------------------------
                            elif event_type == "content_block_start":
                                content_block = getattr(event, "content_block", None)
                                content_type = getattr(content_block, "type", None)
                                if not content_block:
                                    continue
                                # No status is emitted here: each handler announces
                                # its own phase on start. Emitting a generic one for
                                # every block put a meaningless "Responding..." into
                                # the (persistent, user-visible) status history after
                                # every single tool result.
                                await handler_registry.handle_start(event, request_ctx)

                            # ---------------------------------------------------------
                            # EVENT: content_block_delta
                            # Routed by the block type recorded at content_block_start.
                            # ---------------------------------------------------------
                            elif event_type == "content_block_delta":
                                await handler_registry.handle_delta(event, request_ctx)

                            # ---------------------------------------------------------
                            # EVENT: content_block_stop
                            # Routed by the block's own type, falling back to the type
                            # recorded at start for raw SDK events that omit it.
                            # ---------------------------------------------------------
                            elif event_type == "content_block_stop":
                                await handler_registry.handle_stop(event, request_ctx)

                            # ---------------------------------------------------------
                            # EVENT: message_delta
                            # Updates output token counts, handles stop_reason
                            # Flushes buffered chunks
                            # ---------------------------------------------------------
                            elif event_type == "message_delta":
                                if include_usage:
                                    usage = getattr(event, "usage", None)
                                    if usage:
                                        current_output_tokens = getattr(
                                            usage, "output_tokens", 0
                                        )
                                        diff = (
                                            current_output_tokens - stream_output_tokens
                                        )
                                        total_usage["output_tokens"] += diff
                                        stream_output_tokens = current_output_tokens
                                        # Cost total, and this call's own output for
                                        # the context gauge — see
                                        # _handle_message_start_usage for why the two
                                        # must not be mixed.
                                        total_usage["_ctx_output"] = current_output_tokens
                                        # OpenWebUI contract: input + output only,
                                        # cache traffic stays in its own fields.
                                        total_usage["total_tokens"] = (
                                            total_usage.get("input_tokens", 0)
                                            + total_usage.get("output_tokens", 0)
                                        )
                                        # Web searches are billed per request
                                        # ($10/1k). Like output_tokens, the
                                        # count is cumulative within one API
                                        # call, so accumulate the delta.
                                        server_tool_use = getattr(usage, "server_tool_use", None)
                                        current_searches = (
                                            getattr(server_tool_use, "web_search_requests", 0) or 0
                                        ) if server_tool_use else 0
                                        total_usage["_web_search_requests"] = (
                                            total_usage.get("_web_search_requests", 0)
                                            + (current_searches - stream_web_search_requests)
                                        )
                                        stream_web_search_requests = current_searches
                                        ModelPricing.record_billing_modifiers(usage, total_usage)
                                        ModelPricing.update_call_output(total_usage, current_output_tokens)
                                delta = getattr(event, "delta", None)
                                code_execution_container_id = getattr(delta, "container", None)
                                if code_execution_container_id:
                                    delta_container_id = getattr(code_execution_container_id, "id", None) if hasattr(code_execution_container_id, "id") else (code_execution_container_id.get("id") if isinstance(code_execution_container_id, dict) else str(code_execution_container_id))
                                    if delta_container_id:
                                        current_container_id = payload_for_stream.get("container")
                                        if isinstance(current_container_id, dict):  # with skills
                                            current_container_id = current_container_id.get("id")
                                        _marker_value = self._container_marker_value(__user__, delta_container_id)
                                        if current_container_id != delta_container_id and _marker_value:
                                            _container_marker = self._create_metadata_marker(
                                                "container_id",
                                                _marker_value,
                                                messagenum=len(
                                                    payload_for_stream.get("messages", [])
                                                ),
                                            )
                                            if request_ctx.items is not None:
                                                # Mid-turn text would land in the tool loop's
                                                # request; the end-of-turn marker carries it.
                                                if not isinstance(new_marker_metadata, list):
                                                    new_marker_metadata = list(new_marker_metadata or [])
                                                new_marker_metadata.append(_container_marker)
                                            else:
                                                text_state.chunk += _container_marker
                                            logger.debug(
                                                f"📦 Container ID from message_delta: {delta_container_id}"
                                            )
                                        payload_for_stream["container"] = delta_container_id

                                stop_reason = getattr(delta, "stop_reason", None)
                                if stop_reason:
                                    logger.debug(f"📍 stop_reason received: {stop_reason}")
                                if stop_reason == "tool_use":
                                    # Emit any remaining text chunk before tool results
                                    if text_state.chunk:
                                        if not text_state.chunk.endswith("\n"):
                                            text_state.chunk += "\n"
                                        await emit_message_delta(text_state.chunk)
                                        text_state.chunk = ""
                                        text_state.chunk_count = 0

                                    # API tool passthrough — skip tool loop, return directly
                                    if tool_use_state.api_passthrough and not tool_use_state.running_tasks:
                                        logger.info(
                                            "🔄 API tool passthrough complete — skipping tool loop"
                                        )
                                        conversation_ended = True
                                        break

                                    # Wait for all running tool tasks to complete
                                    if tool_use_state.running_tasks:
                                        logger.debug(
                                            f"⏳ Waiting for %d tool tasks to complete...",
                                            len(tool_use_state.running_tasks),
                                        )

                                        try:
                                            completed_results = 0

                                            # Build tool_result messages and emit to UI as each task completes.
                                            for completed_task in asyncio.as_completed(
                                                tool_use_state.running_tasks
                                            ):
                                                (
                                                    tool_call_data,
                                                    tool_result,
                                                    task_error,
                                                ) = await completed_task
                                                completed_results += 1
                                                tool_use_id = tool_call_data.get(
                                                    "id", ""
                                                )
                                                tool_name = tool_call_data.get(
                                                    "name", ""
                                                )
                                                tool_input = tool_call_data.get(
                                                    "input", {}
                                                )

                                                if task_error is not None:
                                                    tool_result = f"Error executing tool '{tool_name}': {task_error}"

                                                # Process tool result through OpenWebUI's handler
                                                # for Rich UI (HTMLResponse, embeds, files)
                                                tool_result_embeds = []
                                                tool_result_files = []
                                                tool_result_images = []
                                                # Batched call_tool (OpenWebUI 0.13.1+): every entry
                                                # through process_tool_result, so each keeps its embeds.
                                                batch_shown = None
                                                if isinstance(tool_result, OwuiToolBatch):
                                                    batch_shown = []
                                                    for entry in tool_result:
                                                        text, files, embeds, images = await self._finish_tool_result(
                                                            __request__, __metadata__, __user__, __event_emitter__,
                                                            (entry["tool_name"], entry["arguments"], entry["tool"]),
                                                            entry["output"],
                                                        )
                                                        tool_result_images.extend(images)
                                                        if not isinstance(text, str):
                                                            try:
                                                                text = json.dumps(text, ensure_ascii=False)
                                                            except (TypeError, ValueError):
                                                                text = str(text)
                                                        batch_shown.append({
                                                            "name": entry["tool_name"], "arguments": entry["arguments"],
                                                            "labels": entry["labels"], "status": entry["status"],
                                                            "text": text, "files": files or [], "embeds": embeds or [],
                                                            "started_at": entry["started_at"], "ended_at": entry["ended_at"],
                                                        })
                                                    tool_result = tool_result.combined([s["text"] for s in batch_shown])
                                                    tool_result_files = [f for s in batch_shown for f in s["files"]]
                                                    tool_result_embeds = [e for s in batch_shown for e in s["embeds"]]
                                                else:
                                                    (
                                                        tool_result,
                                                        tool_result_files,
                                                        tool_result_embeds,
                                                        tool_result_images,
                                                    ) = await self._finish_tool_result(
                                                        __request__, __metadata__, __user__, __event_emitter__,
                                                        tool_call_data.get("resolved") or (tool_name, tool_input, None),
                                                        tool_result,
                                                    )

                                                # Emit files event if tool produced files
                                                if tool_result_files and __event_emitter__:
                                                    await __event_emitter__(
                                                        {
                                                            "type": "files",
                                                            "data": {"files": tool_result_files},
                                                        }
                                                    )

                                                # OpenWebUI renders Tool Rich UI inline only when
                                                # embeds are attached to the matching tool_calls
                                                # details block. Message-level `embeds` events render
                                                # above the response text, so we deliberately avoid
                                                # emitting them here and persist the embed with the
                                                # completed tool block below.

                                                # Determine if error
                                                is_error = isinstance(
                                                    tool_result, str
                                                ) and (
                                                    tool_result.startswith("Error:")
                                                    or tool_result.startswith("Error executing tool")
                                                )

                                                # Build result block for API
                                                # Ensure result is valid JSON string (not Python repr with single quotes)
                                                if isinstance(tool_result, str):
                                                    result_str = tool_result
                                                else:
                                                    try:
                                                        result_str = json.dumps(tool_result, ensure_ascii=False)
                                                    except (TypeError, ValueError):
                                                        result_str = str(tool_result)
                                                # Same bytes the next turn replays from the stored block.
                                                result_str = self._canonical_tool_result_text(result_str)
                                                shown_result = result_str
                                                # The note on the remaining calls is part of the iteration's
                                                # last result, so every later request replays it unchanged. As
                                                # a message of its own it would be gone on the next request
                                                # (changed prefix), and next to an open server tool call the
                                                # API accepts nothing but tool_result blocks.
                                                if (
                                                    completed_results == len(tool_use_state.running_tasks)
                                                    and tool_use_id not in tool_use_state.programmatic_ids
                                                ):
                                                    limit_note = self._tool_limit_note(
                                                        current_function_calls + completed_results, max_function_calls
                                                    )
                                                    if limit_note:
                                                        result_str = f"{result_str}\n\n{limit_note}" if result_str else limit_note
                                                # Convert any embedded data:image;base64 URI (e.g. a
                                                # read_file tool returning a PNG) into a real Anthropic
                                                # image block instead of raw base64 TEXT, and apply the
                                                # TOOL_RESULT_MAX_TOKENS backstop to non-image output.
                                                result_content = self._convert_tool_result_content(result_str, __user__)
                                                # A call from code execution takes text only (the API returns 400).
                                                if tool_result_images and tool_use_id not in tool_use_state.programmatic_ids:
                                                    if isinstance(result_content, str):
                                                        result_content = [{"type": "text", "text": result_content}] if result_content else []
                                                    result_content = [*result_content, *tool_result_images]
                                                result_block = {
                                                    "type": "tool_result",
                                                    "tool_use_id": tool_use_id,
                                                    "content": result_content,
                                                }
                                                if is_error:
                                                    result_block["is_error"] = True
                                                tool_calls.append(result_block)
                                                if request_ctx.items is not None and batch_shown:
                                                    request_ctx.items.batch_result(tool_use_id, result_block, batch_shown)
                                                elif request_ctx.items is not None:
                                                    request_ctx.items.tool_result(
                                                        tool_use_id, result_block, shown_result,
                                                        files=tool_result_files, embeds=tool_result_embeds,
                                                    )

                                                if server_tool_state.in_code_execution:
                                                    # Accumulate for unified code execution display
                                                    server_tool_state.tool_calls_info.append({
                                                        "name": tool_name,
                                                        "input": tool_input,
                                                        "result": result_str,
                                                        "is_error": is_error,
                                                    })
                                                else:
                                                    # Replace the in-progress block with completed version.
                                                    # Tool Rich UI HTML belongs to the tool_calls block:
                                                    # OpenWebUI renders message.embeds above the text, but
                                                    # tool-call embeds inline at the tool call indicator.
                                                    completed = self._format_tool_result_block(
                                                        tool_use_id, tool_name, tool_input,
                                                        result_str, is_error=is_error, done=True,
                                                        files=tool_result_files,
                                                        embeds=tool_result_embeds,
                                                    )
                                                    old_block = tool_use_state.progress_blocks.pop(tool_use_id, None)
                                                    if old_block:
                                                        text = final_text()
                                                        text = text.replace(old_block, completed, 1)
                                                        final_message.clear()
                                                        final_message.append(text)
                                                        await request_ctx.emit_event({"type": "replace", "data": {"content": text}})
                                                    else:
                                                        # Fallback: append if placeholder not found
                                                        text = self._append_block_to_text(final_text(), completed)
                                                        final_message.clear()
                                                        final_message.append(text)
                                                        await emit_message_replace(text)

                                            logger.debug(
                                                f"✅ All %d tool tasks completed",
                                                completed_results,
                                            )
                                        except Exception as ex:
                                            logger.error(
                                                f"❌ Tool execution failed: %s", ex
                                            )
                                            for task in tool_use_state.running_tasks:
                                                if not task.done():
                                                    task.cancel()

                                            # Create error results and update in-progress blocks
                                            for tool_use_id, old_block in list(tool_use_state.progress_blocks.items()):
                                                error_result = f"Error executing tool: {str(ex)}"
                                                tool_calls.append(
                                                    {
                                                        "type": "tool_result",
                                                        "tool_use_id": tool_use_id,
                                                        "content": error_result,
                                                        "is_error": True,
                                                    }
                                                )
                                                if request_ctx.items is not None:
                                                    request_ctx.items.tool_result(tool_use_id, tool_calls[-1], error_result)
                                                completed = self._format_tool_result_block(
                                                    tool_use_id,
                                                    "unknown",
                                                    {},
                                                    error_result,
                                                    is_error=True,
                                                    done=True,
                                                )
                                                if old_block:
                                                    text = final_text()
                                                    text = text.replace(old_block, completed, 1)
                                                    final_message.clear()
                                                    final_message.append(text)
                                                    await request_ctx.emit_event({"type": "replace", "data": {"content": text}})

                                            tool_use_state.progress_blocks = {}

                                    logger.debug(
                                        f" Tool use detected, collected {len(tool_calls)} tool results"
                                    )

                                    # Reset for next iteration
                                    tool_use_state.reset_for_iteration()
                                    has_pending_tool_calls = True
                                elif stop_reason == "max_tokens":
                                    # OUTPUT ceiling for this one call, not the
                                    # context window -- the old wording said
                                    # "maximum token limit" and sent people
                                    # hunting through their context for a
                                    # problem that was never there. Name the
                                    # limit so it diagnoses itself.
                                    _cap = payload_for_stream.get("max_tokens")
                                    _cut_note = (
                                        "\n\n⚠️ Response cut off: the model hit its output limit"
                                        + (f" (max_tokens = {_cap:,})" if _cap else "")
                                        + ". This is not the context window — raise max_tokens for this model."
                                    )
                                    if request_ctx.items is not None:
                                        await request_ctx.note(_cut_note)
                                    else:
                                        text_state.chunk += _cut_note
                                    # Without this the loop falls through to the
                                    # truncated-stream retry below and replays
                                    # the whole request MAX_RETRIES times, each
                                    # one truncating at the same ceiling and each
                                    # one billed. The turn is over; say so.
                                    conversation_ended = True
                                elif stop_reason == "end_turn":
                                    conversation_ended = True
                                elif stop_reason == "pause_turn":
                                    # API paused a long-running turn — auto-continue
                                    has_pending_tool_calls = True  # reuses tool loop mechanism
                                    # tool_calls stays empty → PHASE 5 detects pause_turn
                                    await status.activity("⏳ Long-running turn paused, continuing...")
                                elif stop_reason == "refusal":
                                    # Extract stop_details from the live SDK snapshot.
                                    # Available after the message_delta event updates it.
                                    _snap = getattr(stream, "current_message_snapshot", None)
                                    _stop_details = getattr(_snap, "stop_details", None) if _snap else None
                                    _ref_msg = self._refusal_message(_stop_details)
                                    if request_ctx.items is not None:
                                        await request_ctx.note(_ref_msg)
                                    else:
                                        text_state.chunk += _ref_msg
                                    conversation_ended = True
                                elif stop_reason == "stop_sequence":
                                    if request_ctx.items is not None:
                                        await request_ctx.note("Claude stopped generating based on stop sequence.")
                                    else:
                                        text_state.chunk += "Claude stopped generating based on stop sequence."
                                    conversation_ended = True
                                elif stop_reason == "model_context_window_exceeded":
                                    if request_ctx.items is not None:
                                        await request_ctx.note("Claude has reached the maximum context window for this model.")
                                    else:
                                        text_state.chunk += "Claude has reached the maximum context window for this model."
                                    conversation_ended = True
                                elif stop_reason == "compaction":
                                    # Compaction triggered — response contains only the compaction block.
                                    # We need to continue the conversation with the compacted context.
                                    # Reuse tool loop mechanism to auto-continue.
                                    has_pending_tool_calls = True
                                    logger.info("Compaction stop_reason — will auto-continue")
                                elif stop_reason == "schema_enforcement_failed":
                                    # The API's advice: discard the answer, run none of its tool calls.
                                    logger.warning("stop_reason schema_enforcement_failed: answer discarded")
                                    await discard_attempt()
                                    await request_ctx.note(self._SCHEMA_FAILED_NOTE)
                                    conversation_ended = True
                                elif stop_reason:
                                    # Only a missing stop_reason is a truncated stream worth resending.
                                    logger.warning(f"Unknown stop_reason '{stop_reason}', ending the turn")
                                    tool_use_state.cancel_running()
                                    conversation_ended = True

                            # ---------------------------------------------------------
                            # EVENT: message_stop
                            # Stream complete for this turn
                            # ---------------------------------------------------------
                            elif event_type == "message_stop":
                                pass  # No deferred blocks to flush

                            # ---------------------------------------------------------
                            # EVENT: message_error
                            # Handle stream-level errors
                            # ---------------------------------------------------------
                            elif event_type == "message_error":
                                error = getattr(event, "error", None)
                                if error:
                                    # Handle stream errors through handle_errors method
                                    error_details = f"Stream Error: {getattr(error, 'message', str(error))}"
                                    if hasattr(error, "type"):
                                        error_details = f"Stream Error ({error.type}): {getattr(error, 'message', str(error))}"

                                    # Create a mock exception for consistent error handling
                                    stream_error = Exception(error_details)
                                    await self.handle_errors(
                                        stream_error, __event_emitter__
                                    )
                                    return (
                                        final_text()
                                        + f"\n\nAn error occurred: {error_details}"
                                    )

                            if text_state.chunk_count > 1:
                                if text_state.chunk:
                                    await emit_message_delta(text_state.chunk)
                                    text_state.chunk = ""
                                    text_state.chunk_count = 0

                        # Capture SDK accumulated message after stream is fully consumed
                        # This replaces manual api_assistant_blocks/thinking_blocks accumulation
                        sdk_final_message = stream.current_message_snapshot
                    message_thread.responded(sdk_final_message)
                    if request_ctx.items is not None:
                        request_ctx.items.end_response()
                    # Log stream event diagnostics
                    logger.debug(f"📊 Stream events: {stream_event_counts}")

                    # Cache diagnostics: the `cache_miss_reason` inside `diagnostics`
                    # is pending/null on the `message_start` event during streaming and
                    # is only fully populated on the final accumulated message. Refresh
                    # the record captured at message_start so the rendered details block
                    # and logs show the authoritative miss reason and final usage.
                    if (
                        getattr(self.valves, "ENABLE_CACHE_DIAGNOSTICS", False)
                        and cache_diagnostics_records
                    ):
                        try:
                            _fmsg = sdk_final_message
                            _final_diag = getattr(_fmsg, "diagnostics", None) if _fmsg else None
                            if _final_diag is None and isinstance(_fmsg, dict):
                                _final_diag = _fmsg.get("diagnostics")
                            _final_diag_dump = self._dump_sdk_obj(_final_diag) if _final_diag else None
                            _final_usage = getattr(_fmsg, "usage", None) if _fmsg else None
                            _final_usage_dump = self._dump_sdk_obj(_final_usage) if _final_usage else None
                            _rec = cache_diagnostics_records[-1]
                            if _final_diag_dump:
                                _rec["diagnostics"] = _final_diag_dump
                            if _final_usage_dump:
                                _rec["usage"] = _final_usage_dump
                            logger.info(
                                f"[CACHE-DIAG run={run_id}] final-message refresh "
                                f"chat_id={cache_diagnostics_chat_id} "
                                f"message_id={_rec.get('message_id')} "
                                f"diagnostics={_final_diag_dump}"
                            )
                        except Exception as _e:
                            logger.debug(f"[CACHE-DIAG] final-message refresh failed: {_e}")

                    conversation_ended, has_pending_tool_calls, tool_calls = await self._apply_sdk_stop_reason_fallback(
                        sdk_final_message=sdk_final_message,
                        conversation_ended=conversation_ended,
                        has_pending_tool_calls=has_pending_tool_calls,
                        tool_calls=tool_calls,
                        tool_loop_iteration=tool_loop_iteration,
                        payload_for_stream=payload_for_stream,
                        stream_event_counts=stream_event_counts,
                        request_ctx=request_ctx,
                    )

                    if text_state.chunk:
                        await emit_message_delta(text_state.chunk)
                        text_state.chunk = ""
                        text_state.chunk_count = 0

                    # ---------------------------------------------------------
                    # PHASE 5: TOOL EXECUTION LOOP
                    # After stream ends, if tools were called:
                    # 1. Check max tool call limit
                    # 2. Build assistant message with thinking + text + tool_use blocks
                    # 3. Execute tools and collect results
                    # 4. Add tool_result blocks as user message
                    # 5. Loop back to API for continuation
                    # ---------------------------------------------------------
                    if has_pending_tool_calls and tool_calls:
                        # Log tool call details
                        tool_names = [tc.get("name", tc.get("tool_use_id", "?")) for tc in tool_calls]
                        sdk_block_types = [getattr(b, "type", "?") for b in sdk_final_message.content] if sdk_final_message else []
                        logger.info(
                            f"🔧 Tool loop iter {tool_loop_iteration} complete | "
                            f"{len(tool_calls)} tool results: {tool_names} | "
                            f"SDK blocks: {sdk_block_types}"
                        )
                        # Check if we've reached the max tool call limit
                        # Count actual tool results (not loop iterations) for accurate tracking
                        num_tool_results = sum(1 for tc in tool_calls if tc.get("type") == "tool_result")
                        current_function_calls += num_tool_results
                        if current_function_calls >= max_function_calls:
                            await status.complete(
                                f"⚠️ Maximum tool call limit ({max_function_calls}) reached. Stopping tool execution."
                            )
                            await emit_event_local(
                                {
                                    "type": "notification",
                                    "data": {
                                        "type": "warning",
                                        "content": f"Tool call limit ({max_function_calls}) reached. Increase MAX_TOOL_CALLS in valves if needed.",
                                    },
                                }
                            )
                            await request_ctx.note(
                                f"\n\n⚠️ **Tool call limit reached** ({current_function_calls}/{max_function_calls}). Some tool results may not have been processed. You can increase the limit in the model's valve settings."
                            )
                            break

                        # Tools were already executed during stream (in message_delta)
                        # tool_calls now contains tool_result blocks ready for API
                        # UI output was already emitted during message_delta

                        # Build assistant message from SDK accumulated message
                        # SDK correctly handles: signature accumulation, block ordering,
                        # caller field preservation, input JSON assembly
                        if sdk_final_message:
                            assistant_content = self._convert_sdk_message_to_api_blocks(sdk_final_message)
                            logger.debug(
                                f"Built assistant_content from SDK message: "
                                f"{[b.get('type') for b in assistant_content]}"
                            )
                        else:
                            # Fallback: build from final_message text
                            assistant_content = []
                            final_message_snapshot = final_text()
                            if final_message_snapshot.strip():
                                assistant_content.append({"type": "text", "text": final_message_snapshot})
                            logger.warning("No SDK message available, using text fallback")

                        if assistant_content:
                            # Log detailed block analysis for debugging
                            for i, block in enumerate(assistant_content):
                                btype = block.get("type", "?")
                                if btype == "thinking":
                                    logger.debug(
                                        f"  assistant_content[{i}]: thinking "
                                        f"({len(block.get('thinking', ''))}c, "
                                        f"sig={len(block.get('signature', ''))}c)"
                                    )
                                elif btype == "redacted_thinking":
                                    logger.debug(
                                        f"  assistant_content[{i}]: redacted_thinking "
                                        f"(data={len(block.get('data', ''))}c)"
                                    )
                                elif btype == "tool_use":
                                    logger.debug(
                                        f"  assistant_content[{i}]: tool_use "
                                        f"name={block.get('name')}, id={block.get('id')}"
                                    )
                                elif btype == "text":
                                    logger.debug(
                                        f"  assistant_content[{i}]: text ({len(block.get('text', ''))}c)"
                                    )
                                else:
                                    logger.debug(f"  assistant_content[{i}]: {btype}")

                            payload_for_stream["messages"].append(
                                {"role": "assistant", "content": assistant_content}
                            )

                        # Safety: ensure every tool_use in assistant has a tool_result
                        tool_use_ids_in_assistant = {
                            b.get("id") for b in assistant_content
                            if b.get("type") == "tool_use"
                        }
                        tool_result_ids = {
                            b.get("tool_use_id") for b in tool_calls
                            if b.get("type") == "tool_result"
                        }
                        missing_ids = tool_use_ids_in_assistant - tool_result_ids
                        for missing_id in missing_ids:
                            logger.warning(f"⚠️ Missing tool_result for tool_use {missing_id}, adding error result")
                            tool_calls.append({
                                "type": "tool_result",
                                "tool_use_id": missing_id,
                                "content": "Error: tool execution failed - no result was produced",
                                "is_error": True,
                            })

                        # Add user message with tool results (tool_calls already contains tool_result blocks)
                        user_content = tool_calls.copy()
                        if user_content:
                            # Optimization: Move cache_control to the end for multi-step tool loops
                            # This ensures we cache the tool results for the next iteration
                            # IMPORTANT: Skip when programmatic tool calling is active - Anthropic rejects
                            payload_for_stream["messages"].append(
                                {"role": "user", "content": user_content}
                            )
                            # Debug log tool results with content sizes
                            if logger.isEnabledFor(logging.DEBUG):
                                for b in user_content:
                                    if b.get("type") == "tool_result":
                                        _content = b.get("content", "")
                                        _clen = len(_content) if isinstance(_content, str) else len(json.dumps(_content, default=str))
                                        logger.debug(
                                            f"📤 tool_result: id={b.get('tool_use_id', '?')[:25]} | "
                                            f"is_error={b.get('is_error', False)} | "
                                            f"content_size={_clen}c"
                                        )

                        # Ensure we added at least one message, otherwise break the loop
                        if request_ctx.items is not None:
                            for missing_id in request_ctx.items.open_client_calls():
                                missing = "Error: tool execution failed - no result was produced"
                                request_ctx.items.tool_result(
                                    missing_id,
                                    {"type": "tool_result", "tool_use_id": missing_id, "content": missing, "is_error": True},
                                    missing,
                                )
                            # The next request takes this turn from the output items, the
                            # way the next turn's replay will: both send the same bytes,
                            # so the cache prefix written now still matches then.
                            payload_for_stream["messages"][items_base:] = rebuild_run(
                                owui_messages(request_ctx.items.items)
                            )

                        if not assistant_content and not user_content:
                            logger.debug(
                                f"🔧 No valid content to add, ending conversation"
                            )
                            break

                        # Check if we're approaching the limit BEFORE next iteration
                        # (current_function_calls already updated above with actual tool result count)
                        remaining = max_function_calls - current_function_calls
                        if remaining <= 0:
                            # Hard limit reached - this shouldn't happen as we check above, but safety first
                            break
                        elif remaining == 1:
                            # Only 1 call left (Claude reads it in the last tool result)
                            await status.activity(
                                f"⚠️ Final tool call available ({current_function_calls}/{max_function_calls} used)"
                            )
                            await asyncio.sleep(0.05)
                        elif remaining <= 5:
                            # Approaching limit
                            await status.activity(
                                f"⚠️ {remaining} tool call(s) remaining ({current_function_calls}/{max_function_calls} used)"
                            )
                            await asyncio.sleep(0.05)

                        has_pending_tool_calls = False
                        tool_calls = []
                        sdk_final_message = None  # Reset for next iteration
                        current_tool_choice = payload_for_stream.get("tool_choice")
                        if (
                            isinstance(current_tool_choice, dict)
                            and current_tool_choice.get("type") in {"tool", "any"}
                        ):
                            payload_for_stream.pop("tool_choice", None)
                            logger.debug("Cleared forced tool_choice after tool loop iteration")
                        text_state.reset_for_iteration()
                        continue

                    # pause_turn continuation: API paused a long-running turn,
                    # send the response back as-is to let Claude continue
                    elif has_pending_tool_calls and not tool_calls:
                        logger.info(
                            f"⏸️ pause_turn continuation (iter {tool_loop_iteration})"
                        )
                        if sdk_final_message:
                            assistant_content = self._convert_sdk_message_to_api_blocks(sdk_final_message)
                            if assistant_content:
                                payload_for_stream["messages"].append(
                                    {"role": "assistant", "content": assistant_content}
                                )
                        if request_ctx.items is not None:
                            payload_for_stream["messages"][items_base:] = rebuild_run(
                                owui_messages(request_ctx.items.items)
                            )
                        has_pending_tool_calls = False
                        sdk_final_message = None
                        # The forced web search ran before the pause; do not force another one.
                        if (payload_for_stream.get("tool_choice") or {}).get("type") in ("tool", "any"):
                            payload_for_stream.pop("tool_choice")
                        text_state.reset_for_iteration()
                        continue

                    # SAFETY / TRUNCATED STREAM RETRY:
                    # If we reach here, the stream completed but no tool loop
                    # continuation was triggered and conversation_ended is False.
                    # This typically means a truncated stream (200 OK but no stop_reason).
                    # Auto-retry with the same payload instead of silently breaking.
                    if not conversation_ended:
                        retry_attempts += 1
                        if retry_attempts <= self.valves.MAX_RETRIES:
                            # Determine what happened for logging
                            sdk_block_types = (
                                [getattr(b, "type", "?") for b in getattr(sdk_final_message, "content", [])]
                                if sdk_final_message else []
                            )
                            # The attempt's text is dropped below but the diagnostics
                            # records are not — the retried call adds a second
                            # record for the same turn. Log both counts so a
                            # doubled diagnostics block can be attributed to the
                            # retry rather than guessed at.
                            logger.warning(
                                f"⚠️ [RUN {run_id}] Truncated stream (no stop_reason, no tool handling). "
                                f"SDK blocks: {sdk_block_types}. "
                                f"iter={tool_loop_iteration} "
                                f"diag_records={len(cache_diagnostics_records)} "
                                f"discarding {len(final_text()) - len(attempt_text)} char(s) of accumulated text. "
                                f"Auto-retrying ({retry_attempts}/{self.valves.MAX_RETRIES})..."
                            )
                            await status.activity(
                                f"⚠️ Stream abgebrochen, Retry ({retry_attempts}/{self.valves.MAX_RETRIES})..."
                            )
                            # payload_for_stream stays unchanged → same messages, same tools
                            # Cache from previous messages is preserved server-side
                            await discard_attempt()
                            continue
                        else:
                            logger.error(
                                f"❌ Truncated stream: max retries ({self.valves.MAX_RETRIES}) exhausted. "
                                f"Returning error to user."
                            )
                            await request_ctx.note(
                                "\n\n⚠️ Die Anthropic API hat den Stream mehrfach abgebrochen "
                                f"({self.valves.MAX_RETRIES} Versuche). Bitte versuche es erneut."
                            )
                    break

                # ---------------------------------------------------------
                # PHASE 6: ERROR HANDLING
                # Catches and handles Anthropic API errors with retry logic:
                # - RateLimitError (429): Retryable, backoff
                # - AuthenticationError (401): API key issues
                # - InternalServerError (500, 529): Retryable
                # - APIConnectionError: Network issues, retryable
                # ---------------------------------------------------------
                except Exception as e:
                    # A threaded request the API rejects (thread expired, a fixed
                    # field changed by one of the retries below, a feature threads
                    # do not support) is sent again in full, without a thread; a
                    # genuine request error then surfaces on that attempt.
                    # ponytail: any 400/404 switches threads off for the rest of
                    # the turn instead of matching the thread_* error codes; costs
                    # one extra unbilled request when the error was not about the thread.
                    if message_thread.threaded and isinstance(e, (BadRequestError, NotFoundError)):
                        logger.warning(f"[THREAD] threaded request rejected, sending the full conversation: {e}")
                        message_thread.disable()
                        await discard_attempt()
                        continue
                    # Replayed thinking blocks are bound to the prefix they were
                    # produced with, and OpenWebUI edits that prefix (tool toggles,
                    # system prompt). Models with prefix_check_enforced carry
                    # drop_block from the start; the others can answer with a 400
                    # (accounts created after 2026-08-31). Retry once: the stale
                    # reasoning is lost, the turn goes through. With thinking off
                    # block_binding is a 400 itself, so the blocks come out here.
                    # ponytail: retried per turn, not remembered per chat; one
                    # fast unbilled 400 per affected turn.
                    if isinstance(e, BadRequestError) and "bound to a different conversation" in str(e):
                        _thinking_cfg = payload_for_stream.get("thinking")
                        # No field sent, but the model thought: adaptive is its default.
                        if _thinking_cfg is None and self.get_model_info(payload_for_stream["model"]).get(
                            "supports_adaptive_thinking"
                        ):
                            _thinking_cfg = {"type": "adaptive"}
                        if (_thinking_cfg or {}).get("type") in ("adaptive", "enabled"):
                            if "block_binding" not in _thinking_cfg:
                                logger.warning(
                                    "[THINKING-BINDING] prompt prefix changed since earlier thinking "
                                    "blocks were produced; retrying with prefix_mismatch_behavior=drop_block"
                                )
                                payload_for_stream["thinking"] = {
                                    **_thinking_cfg,
                                    "block_binding": {"prefix_mismatch_behavior": "drop_block"},
                                }
                                _betas = list(payload_for_stream.get("betas") or [])
                                if "thinking-binding-controls-2026-08-01" not in _betas:
                                    _betas.append("thinking-binding-controls-2026-08-01")
                                payload_for_stream["betas"] = _betas
                                await discard_attempt()
                                continue
                        else:
                            _messages = payload_for_stream["messages"]
                            _history = self._without_thinking(_messages[:items_base])
                            _kept = _history + self._without_thinking(_messages[items_base:])
                            if _kept != _messages:
                                logger.warning(
                                    "[THINKING-BINDING] prompt prefix changed and thinking is off; "
                                    "retrying without the replayed thinking blocks"
                                )
                                payload_for_stream["messages"] = _kept
                                items_base = len(_history)
                                await discard_attempt()
                                continue
                    # An org admin can switch web fetch off in the Claude Console;
                    # every request that still carries the tool then 400s ("web
                    # fetch is not enabled"). Drop the tool and answer without it.
                    # ponytail: retried per turn, not remembered; one unbilled 400
                    # per turn while the WEB_FETCH valve stays on.
                    _err = str(e).lower()
                    _tools = payload_for_stream.get("tools") or []
                    if (
                        isinstance(e, BadRequestError)
                        and (
                            getattr(e, "error_code", None) == "organization_url_fetch_disabled"
                            or ("not enabled" in _err and ("web fetch" in _err or "web_fetch" in _err))
                        )
                        and any(t.get("name") == "web_fetch" for t in _tools)
                    ):
                        logger.warning(f"[WEB-FETCH] disabled for this organization, retrying without it: {e}")
                        payload_for_stream["tools"] = [t for t in _tools if t.get("name") != "web_fetch"]
                        if not payload_for_stream["tools"]:
                            payload_for_stream.pop("tools")
                            payload_for_stream.pop("tool_choice", None)
                        await status.notification(
                            "Fetching URLs is turned off for this Anthropic organization - answering "
                            "without web fetch. An organization admin can allow it in the Claude Console; "
                            "with the WEB_FETCH valve off the pipe no longer asks for it.",
                            type="warning",
                        )
                        await discard_attempt()
                        continue
                    # Fast mode rate-limited (or not enabled for the org, limit 0):
                    # retry at standard speed as the fast-mode docs recommend. The
                    # rest of this turn's tool loop stays on standard speed; the
                    # prompt cache misses once because speeds share no prefix.
                    if isinstance(e, RateLimitError) and payload_for_stream.get("speed") == "fast":
                        logger.warning(f"[FAST-MODE] 429 on fast request, falling back to standard speed: {e}")
                        payload_for_stream.pop("speed", None)
                        payload_for_stream["betas"] = [
                            b for b in (payload_for_stream.get("betas") or [])
                            if b != "fast-mode-2026-02-01"
                        ]
                        await status.notification(
                            "Fast mode rate-limited or not enabled for this organization - "
                            "falling back to standard speed.",
                            type="warning",
                        )
                        await discard_attempt()
                        continue
                    # Finalize any open live code_exec block before handling error, so it
                    # does not stay stuck mid-render behind the error message.
                    await _finalize_open_code_block(request_ctx)
                    server_tool_state.current_code = ""
                    should_retry, retry_attempts, response_suffix = await self._handle_stream_exception(
                        e,
                        retry_attempts=retry_attempts,
                        request_ctx=request_ctx,
                    )
                    if should_retry:
                        await discard_attempt()
                        continue
                    if response_suffix:
                        if request_ctx.items is not None:
                            await request_ctx.note(response_suffix)
                        return final_text() + response_suffix
                    return final_text()
        except asyncio.CancelledError:
            # OpenWebUI stop button cancels the pipe task (task.cancel() ->
            # CancelledError raised inside `async for event in stream`).
            # CancelledError is a BaseException, so the `except Exception` paths
            # never finalize the UI.  Mark the status done and emit the completion
            # event so the frontend stops showing the generating indicator and the
            # status does not stay stuck active, then re-raise so OpenWebUI emits
            # chat:tasks:cancel and tears the task down.  The cancellation has
            # already been delivered, so awaiting the emits here is safe.
            try:
                await status.emit("⏹️ Request Cancelled", done=True, hidden=False, force=True)
                consolidated = final_text()
                if consolidated:
                    await emit_event_local(
                        {"type": "replace", "data": {"content": consolidated}}
                    )
                await emit_event_local(
                    {
                        "type": "chat:completion",
                        "data": {
                            "choices": [
                                {"finish_reason": "stop", "delta": {"content": ""}}
                            ],
                            "done": True,
                        },
                    }
                )
            except Exception as _cancel_cleanup_err:
                logger.debug(f"Cancel cleanup emit failed: {_cancel_cleanup_err}")
            raise
        except Exception as e:
            await self.handle_errors(e, __event_emitter__)
            return final_text()

        # ---------------------------------------------------------
        # PHASE 7: FINALIZATION
        # After successful completion:
        # - Build final status with token count display
        # - Emit completion status event
        # - Emit chat:completion event with usage stats
        # - Return final message text
        # ---------------------------------------------------------

        final_status = "✅ Response Complete"
        if total_usage and __owui_model__ != body.get("model"):
            total_usage["model"] = body["model"].split("/")[-1]  # what a "newest" entry ran
        # ============ Cost Estimate ============
        # Stored as public keys so they travel with the usage dict: OpenWebUI
        # renders every key of `message.usage` in the message info tooltip and
        # persists the dict for the analytics page. Absent (not 0) for models
        # with no known rate card.
        if include_usage and total_usage and getattr(__user__["valves"], "SHOW_COST", True):
            cost_breakdown = self._model_pricing().breakdown(body["model"].split("/")[-1], total_usage)
            if cost_breakdown is not None:
                total_usage["cost_usd"] = round(sum(cost_breakdown.values()), 6)
                total_usage["cost_breakdown_usd"] = cost_breakdown

        # ============ Token Count Display ============
        show_token_setting = __user__["valves"].SHOW_TOKEN_COUNT
        # Without the token display there is nothing to say: no final line, as
        # with OpenWebUI's own connections.
        shows_usage = bool(include_usage and show_token_setting != "Off" and total_usage and not is_internal)
        if shows_usage:
            def format_num(n: int) -> str:
                """Format a token count as a short human-readable string (e.g. 1.2K, 3.4M)."""
                if n >= 1_000_000:
                    return f"{n/1_000_000:.1f}M"
                if n >= 1_000:
                    return f"{n/1_000:.1f}K"
                return str(n)

            # Context window gauge: a point-in-time reading of the LAST call
            # (its full input plus its own output). Summing across tool-loop
            # calls would double-count, since each call's input already carries
            # the previous calls' answers.
            context_used = (
                total_usage.get("_ctx_input", 0) + total_usage.get("_ctx_output", 0)
            )
            model_info = self.get_model_info(body["model"].split("/")[-1])
            context_window = model_info.get("context_length", 200_000)
            context_label = f"{context_window // 1000}k" if context_window < 1_000_000 else f"{context_window / 1_000_000:.0f}M"
            percentage = min((context_used / context_window) * 100, 100)
            filled = int(percentage / 10)
            bar = "█" * filled + "░" * (10 - filled)

            final_status += (
                f" [{bar}] {format_num(context_used)}/{context_label} ({percentage:.1f}%)"
            )
            # Only worth showing when it explains why the cost figures below are
            # larger than the context gauge.
            calls = total_usage.get("_calls", 1)
            if calls > 1:
                final_status += f" · {calls} calls"

            # Cache status display (only in "With Cache" mode). These are billed
            # totals for the whole turn, so they can exceed the context gauge.
            if (
                show_token_setting == "With Cache"
                and self.valves.CACHE_CONTROL != "cache disabled"
            ):
                ttl_label = "1hr" if self.valves.CACHE_TTL == "1 hour" else "5min"
                cache_write = total_usage.get("cache_creation_input_tokens", 0)
                cache_read = total_usage.get("cache_read_input_tokens", 0)
                fresh_input = total_usage.get("input_tokens", 0)
                billed_input = cache_write + cache_read + fresh_input
                final_status += (
                    f" | 📝 {format_num(cache_write)} ({ttl_label})"
                    f" | 📖 {format_num(cache_read)}"
                )
                # The one number that answers "is caching actually working for
                # me": the share of billed input served from cache at 0.1x.
                if billed_input:
                    final_status += f" | ⚡ {cache_read / billed_input * 100:.0f}% cached"

            # Estimated list-price cost of the whole turn (all calls). Silently
            # absent for models with no known rate card rather than showing $0.
            if "cost_usd" in total_usage:
                final_status += f" | 💵 ≈{ModelPricing.format_usd(total_usage['cost_usd'])}"

        # Consolidate: emit a final replace with the complete message so OpenWebUI
        # has the authoritative content (replaces any partial delta/replace state).
        # Cache diagnostics: persist last response id for next turn and render a
        # collapsible details block if the API reported any miss reasons.
        # `not is_internal`: a sub-agent's text is pasted into the PARENT agent's
        # context, where a diagnostics collapsible is a kilobyte of markup no one
        # will ever expand. Measured on a real run: the injected sub-agent result
        # carried a full cache-diagnostics block into the parent.
        if (
            getattr(self.valves, "ENABLE_CACHE_DIAGNOSTICS", False)
            and cache_diagnostics_records
            and not is_internal
        ):
            try:
                last_id = next(
                    (rec.get("message_id") for rec in reversed(cache_diagnostics_records) if rec.get("message_id")),
                    None,
                )
                if cache_diagnostics_chat_id and last_id:
                    self._cache_diagnostics_state[cache_diagnostics_chat_id] = last_id
                # Persist the response id as a metadata marker on the saved
                # assistant message so the next turn can re-inject it as
                # `diagnostics.previous_message_id`. This survives pipe restarts
                # and multi-worker setups where the in-memory
                # `_cache_diagnostics_state` dict is not shared. The marker is an
                # invisible markdown link, stripped from future prompts by
                # `_extract_metadata_marker_from_message`.
                if last_id:
                    try:
                        if not isinstance(new_marker_metadata, list):
                            new_marker_metadata = list(new_marker_metadata or [])
                        new_marker_metadata.append(
                            self._create_metadata_marker("cachediag", last_id)
                        )
                    except Exception as _e:
                        logger.debug(f"[CACHE-DIAG] could not persist id marker: {_e}")
                # Pick the first non-empty diagnostics record for display.
                # Also show per-call usage even when no diagnostics object is present.
                visible = next(
                    (rec for rec in cache_diagnostics_records if rec.get("diagnostics")),
                    cache_diagnostics_records[0] if cache_diagnostics_records else None,
                )
                if visible:
                    import json as _json
                    # Build display dict: IDs first (for easy copy-paste into Console), then
                    # per-call usage array (one entry per API call in this turn), then diagnostics.
                    all_request_ids = [
                        rec["request_id"] for rec in cache_diagnostics_records if rec.get("request_id")
                    ]
                    all_message_ids = [
                        rec["message_id"] for rec in cache_diagnostics_records if rec.get("message_id")
                    ]
                    all_usages = [
                        rec["usage"] for rec in cache_diagnostics_records if rec.get("usage")
                    ]
                    display_obj = {}
                    if all_request_ids:
                        display_obj["request_ids"] = all_request_ids if len(all_request_ids) > 1 else all_request_ids[0]
                    if all_message_ids:
                        display_obj["message_ids"] = all_message_ids if len(all_message_ids) > 1 else all_message_ids[0]
                    if all_usages:
                        display_obj["usage"] = all_usages if len(all_usages) > 1 else all_usages[0]
                    if visible.get("diagnostics"):
                        display_obj["diagnostics"] = visible["diagnostics"]
                    body_json = _json.dumps(display_obj, indent=2, ensure_ascii=False, default=str)
                    reason = ""
                    try:
                        reason = (
                            (visible.get("diagnostics") or {})
                            .get("cache_miss_reason", {})
                            .get("type", "")
                        )
                    except Exception:
                        reason = ""
                    summary = f"Cache Diagnostics{(' — ' + reason) if reason else ''}"
                    diag_block = (
                        f'\n\n<details type="cache-diagnostics">\n'
                        f'<summary>{summary}</summary>\n\n'
                        f'```json\n{body_json}\n```\n'
                        f'</details>\n'
                    )
                    # One block per message is the invariant. If the accumulated
                    # text already carries one, this run is finalising a second
                    # time (or a previous run's content survived into ours) —
                    # the exact situation that produced two blocks with different
                    # request ids in chat 8e36a4d0. Log it loudly instead of
                    # silently appending a duplicate.
                    _already = final_text().count('<details type="cache-diagnostics">')
                    logger.info(
                        "[CACHE-DIAG run=%s] emit block: records=%d request_ids=%s "
                        "already_present=%d accumulated=%d char(s) fragments=%d",
                        run_id,
                        len(cache_diagnostics_records),
                        all_request_ids,
                        _already,
                        len(final_text()),
                        len(final_message),
                    )
                    if _already:
                        logger.warning(
                            "[CACHE-DIAG run=%s] DUPLICATE: %d block(s) already in the "
                            "accumulated text before emitting request_ids=%s — "
                            "finalisation ran more than once for this message",
                            run_id,
                            _already,
                            all_request_ids,
                        )
                    await request_ctx.note(diag_block)
            except Exception as e:
                logger.warning(f"[CACHE-DIAG] failed to emit diagnostics block: {e}")

        # Persist request-side metadata (e.g. native PDF attachment anchors) in
        # the saved assistant message. The marker is an empty markdown link and
        # is stripped from future prompts by _extract_metadata_marker_from_message.
        if new_marker_metadata and not is_internal:
            marker_text = "".join(new_marker_metadata) if isinstance(new_marker_metadata, list) else str(new_marker_metadata)
            if marker_text and request_ctx.items is not None:
                await request_ctx.note(marker_text)
            elif marker_text:
                final_message.append(marker_text)
                logger.debug("Persisted %d metadata marker char(s)", len(marker_text))

        consolidated = final_text()
        # The authoritative content this run hands to OpenWebUI. Comparing the
        # block count here against what ends up persisted in the DB separates a
        # pipe-side duplication from anything OpenWebUI does downstream
        # (normalizer, delta/replace ordering, frontend merge).
        logger.info(
            "[RUN %s] final replace: %d char(s), %d diagnostics block(s), %d fragment(s)",
            run_id,
            len(consolidated),
            consolidated.count('<details type="cache-diagnostics">'),
            len(final_message),
        )
        if consolidated:
            await emit_event_local(
                {"type": "replace", "data": {"content": consolidated}}
            )

        if shows_usage:
            await status.complete(final_status)
        else:
            # OpenWebUI stores every status event before the emitter returns.
            history = None
            if __metadata__ and __metadata__.get("chat_id") and __metadata__.get("message_id"):
                try:
                    from open_webui.models.chats import Chats

                    stored = await Chats.get_message_by_id_and_message_id(
                        __metadata__["chat_id"], __metadata__["message_id"]
                    )
                    history = (stored or {}).get("statusHistory")
                except Exception as e:
                    logger.debug(f"statusHistory lookup failed: {e}")
            await status.complete_quietly(history)

        # Emit chat:completion done event so frontend knows streaming finished
        # (triggers TTS finish, usage display, etc.)
        done_data: dict = {"choices": [{"finish_reason": "stop", "delta": {"content": ""}}], "done": True}
        if include_usage and total_usage:
            done_data["usage"] = self._public_usage(total_usage)
        await emit_event_local({"type": "chat:completion", "data": done_data})

        # Persist usage to chat_message.usage column for the 0.9.0+ analytics page.
        # chat:completion events are NOT persisted by the socket event emitter
        # (only status|message|replace|embeds|files|source are), so without this
        # direct DB write the analytics tab never sees our token counts.
        if request_ctx.items is not None:
            # Goes out with response.completed; OpenWebUI stores it with the message.
            request_ctx.items.usage = self._public_usage(total_usage) if include_usage and total_usage else {}
        elif include_usage and total_usage and CHATS_AVAILABLE and __metadata__:
            chat_id = __metadata__.get("chat_id")
            message_id = __metadata__.get("message_id")
            if chat_id and message_id and not str(chat_id).startswith("local:"):
                try:
                    await Chats.upsert_message_to_chat_by_id_and_message_id(
                        chat_id, message_id, {"usage": self._public_usage(total_usage)}
                    )
                except Exception as e:
                    logger.warning(f"Failed to persist usage to chat_message: {e}")

        # Non-streaming callers that passed their own `tools` in the request body
        # expect an OpenAI completion object with a real `tool_calls` array --
        # that is the contract generate_chat_completion consumers read (sub-agent
        # tools among them). Returning a string put the arguments in
        # message.content with finish_reason "stop", so those callers saw a tool
        # call as prose and gave up. OpenWebUI passes a dict return straight
        # through (functions.py), so shaping it here is enough.
        #
        # Deliberately narrow: only a non-streaming request that actually
        # produced passthrough calls takes this path. Everything else keeps
        # returning text, streaming included -- a streaming client has no way to
        # consume this object.
        passthrough_calls = request_ctx.state.tool_use.passthrough_calls
        if passthrough_calls and not body.get("stream", True):
            logger.info(
                "Returning %d passthrough tool_call(s) as an OpenAI completion object",
                len(passthrough_calls),
            )
            completion: dict[str, Any] = {
                "id": f"chatcmpl-{run_id}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": __owui_model__ or "",
                "choices": [
                    {
                        "index": 0,
                        "message": {
                            "role": "assistant",
                            # Any prose Claude emitted before the call is kept,
                            # but stripped of rendered collapsibles: a tool_search
                            # round or a thinking block leaves <details> markup in
                            # the text, and this response goes to an API client or
                            # a parent agent, not to the chat renderer.
                            "content": self._sanitize_task_text(
                                request_ctx.state.tool_use.text_before_passthrough or ""
                            ),
                            "tool_calls": passthrough_calls,
                        },
                        "finish_reason": "tool_calls",
                    }
                ],
            }
            if include_usage and total_usage:
                completion["usage"] = self._public_usage(total_usage)
            # `output` is not decoration. OpenWebUI's non-streaming handler gates
            # the whole finalisation block -- chat:completion event, the
            # upsert into chat_message, title generation, outlet filters -- on
            # `content or response_output` (middleware.non_streaming_chat_response_handler).
            # A pure tool call has no prose, so content is legitimately "" and
            # every one of those steps would be skipped: the turn would vanish
            # from a saved chat instead of merely looking odd. Providing the
            # output envelope ourselves keeps persistence on the same path
            # OpenWebUI would have built for us.
            completion["output"] = [
                {
                    "type": "message",
                    "id": f"msg-{run_id}",
                    "status": "completed",
                    "role": "assistant",
                    "content": [
                        {
                            "type": "output_text",
                            "text": completion["choices"][0]["message"]["content"],
                        }
                    ],
                }
            ]
            return completion

        return final_text()

    # END GENERATED SECTION: anthropic_pipe.pipe_method_groups




    # =========================================================================
    # PDF & FILE HANDLING
    # =========================================================================



    # =========================================================================
    # RAG (RETRIEVAL-AUGMENTED GENERATION) HANDLING
    # =========================================================================




    # =========================================================================
    # FILES API (UPLOAD, DOWNLOAD, DEDUPLICATION)
    # =========================================================================



    # =========================================================================
    # CACHE CONTROL
    # =========================================================================














    # =========================================================================
    # PAYLOAD BUILDING & MESSAGE/TOOL CONVERSION
    # =========================================================================

    async def _create_payload(
        self,
        body: Dict,
        __metadata__: dict[str, Any],
        __user__: Dict[str, Any],
        __tools__: Optional[Dict[str, Dict[str, Any]]],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        __files__: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[dict, dict, List[str]]:
        """Build the Anthropic request payload and headers from the incoming request."""
        return await create_request_payload(
            self, body, __metadata__, __user__, __tools__, __event_emitter__, __files__
        )










    # =========================================================================
    # MAIN ENTRY POINT
    # =========================================================================


    # =========================================================================
    # TASK MODEL (TITLE, TAGS, FOLLOW-UPS)
    # =========================================================================



    # =========================================================================
    # ERROR HANDLING
    # =========================================================================


    # =========================================================================
    # TEXT PROCESSING & MEMORY EXTRACTION
    # =========================================================================


    # =========================================================================
    # CITATIONS & EVENT EMISSION
    # =========================================================================



    # =========================================================================
    # SDK MESSAGE CONVERSION HELPER
    # Converts SDK BetaMessage content blocks to API-compatible dicts
    # =========================================================================
    # CRITICAL: All blocks must be preserved to maintain thinking block positions.
    # The SDK (and Anthropic's tool runner) keeps ALL blocks as-is when sending
    # assistant content back during tool loops. Stripping server_tool_use or
    # *_tool_result shifts thinking block indices, causing:
    #   "thinking blocks cannot be modified"
    # Only strip truly structural meta-events (context_cleared).
    # Compaction blocks MUST be preserved — the API uses them to drop prior context.
    #
    # Thinking + redacted_thinking get strict key sanitization to prevent
    # cache_control or other extra fields from causing API errors.

    # Block types that must be strictly sanitized (extra keys cause API errors)
    _SANITIZE_BLOCK_KEYS = {
        "thinking": {"type", "thinking", "signature"},  # signature MUST be preserved exactly
        "redacted_thinking": {"type", "data"},           # opaque data, pass through unchanged
    }

    # Block types to skip entirely (structural meta-events)
    _SKIP_BLOCK_TYPES = frozenset({"context_cleared"})


    # =========================================================================
    # IMMEDIATE BLOCK FORMATTING HELPERS
    # These format individual blocks immediately when they finish streaming
    # =========================================================================



    # =========================================================================
    # SKILLS VALIDATION AND CONTAINER BUILDING
    # =========================================================================


    # =========================================================================
    # METADATA PERSISTENCE SYSTEM
    # Stores metadata in empty markdown links that OpenWebUI doesn't render
    #
    # NEW COMPACT FORMAT for message-level file tracking:
    # [](anthropic:m=1:fid1,fid2|3:fid3;p=1:pid1|2:pid2;c=container_xyz;u=file.csv:aid1,doc.pdf:aid2)
    #
    # Keys:
    #   m = Files API: msg_idx:file_id,file_id|msg_idx:file_id
    #   p = Native PDFs: msg_idx:openwebui_id,openwebui_id|msg_idx:openwebui_id
    #   c = Container ID (single, reused across conversation)
    #   u = Uploaded file mapping: filename:anthropic_id,filename:anthropic_id
    #
    # CRITICAL: Only the LAST assistant message persists between requests.
    # We must accumulate ALL state in EVERY response.
    # =========================================================================

    METADATA_PATTERN = re.compile(r"\[\]\(anthropic:([^)]+)\)")
