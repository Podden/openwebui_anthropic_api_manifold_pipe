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

logging.getLogger("anthropic").setLevel(logging.INFO)

PATTERN_USER_CONTEXT = re.compile(r"\nUser Context:\n(.*)$", flags=re.DOTALL)

PATTERN_MEMORY_CONTEXT = re.compile(
    r"<memory_context>(.*?)</memory_context>", flags=re.DOTALL
)

MEMORY_CONTEXT_APPENDIX_HEADER = (
    "\n\n---\n**IMPORTANT:** The following is NOT part of the user's message, "
    "but context from a memory system to help answer the user's questions:\n\n"
)

PATTERN_EMPTY_CONTEXT = re.compile(r"<context>\s*</context>", flags=re.DOTALL)

PATTERN_SOURCE_TAGS = re.compile(r"<source[^>]*>.*?</source>", flags=re.DOTALL)

PATTERN_RAG_MESSAGE = re.compile(
    r"(?:### Task:|Answer the user's message using the sources inside <context>).*?<context>.*?</context>",
    re.DOTALL,
)

PATTERN_TOOL_CALLS_DETAILS = re.compile(
    r'\n?<details type="tool_calls"(?![^>]*data-payload-b64=)[^>]*>.*?</details>\n?',
    flags=re.DOTALL,
)

PATTERN_TOOL_CALLS_BLOCK = re.compile(
    r'\n?<details type="tool_calls"(?![^>]*data-payload-b64=)([^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)
PATTERN_TOOL_CALLS_ATTRS = re.compile(r'(\w+)="([^"]*)"')

PATTERN_REASONING_BLOCK = re.compile(
    r'\n?<details type="reasoning"([^>]*)>\s*<summary>[^<]*</summary>\s*(.*?)\s*</details>\n?',
    flags=re.DOTALL,
)

PATTERN_REASONING_QUOTED_LINE = re.compile(r'^>\s?', flags=re.MULTILINE)

PATTERN_SERVER_TOOL_USE_BLOCK = re.compile(
    r'\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_use"[^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)
PATTERN_SERVER_TOOL_RESULT_BLOCK = re.compile(
    r'\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_result"[^>]*)>.*?</details>\n?',
    flags=re.DOTALL,
)

PATTERN_DATA_ATTR = re.compile(r'data-([\w-]+)="([^"]*)"')

PATTERN_HIDDEN_BLOCK = re.compile(
    r"^[ ]{0,3}\[anthropic-hidden[^\]]*\]:[ ]*#([A-Za-z0-9+/=]+)[ ]*$\n?",
    flags=re.MULTILINE,
)

HIDDEN_BLOCKS: contextvars.ContextVar[frozenset] = contextvars.ContextVar(
    "anthropic_pipe_hidden_blocks", default=frozenset()
)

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

    "list_calendars", "manage_artifact", "manage_automation",
    "manage_calendar_event", "manage_canvas", "manage_model", "manage_note",
    "manage_task", "manage_tool", "run_program", "search_artifacts",
    "search_canvases", "search_tasks", "write_todos",

    "kb_exec",
    "display_file", "get_process_status", "glob_search", "grep_search",
    "kill_process", "list_files", "list_processes", "read_file",
    "replace_file_content", "run_command", "send_process_input",
    "write_file", "match_files", "search_files", "read_user_terminal",
    "send_user_terminal_input",
]

OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES = frozenset({"manage_artifact", "manage_canvas"})

DEFAULT_TOOL_SEARCH_EXCLUDE_TOOLS = ANTHROPIC_SERVER_TOOL_NAMES + [
    n for n in OPENWEBUI_BUILTIN_TOOL_NAMES if n not in OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES
]

OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4 = frozenset({
    "create_tool", "generate_video", "grep_skill_files", "render_visualization",
    "search_users", "send_message", "match_files", "search_files",
    "read_user_terminal", "send_user_terminal_input",
    "list_calendars", "manage_automation", "manage_calendar_event",
    "manage_model", "manage_note", "manage_task", "manage_tool", "run_program",
    "search_artifacts", "search_canvases", "search_tasks", "write_todos",
})

OWUI_SEARCH_TOOL_NAME = "search_tools"
OWUI_CALL_TOOL_NAME = "call_tool"
OWUI_TOOL_MANIFEST_RE = re.compile(r"\n?<available_tools>\n.*?</available_tools>", re.DOTALL)

OWUI_NATIVE_REPLACEMENTS = {
    "search_web": "web_search",
    "fetch_url": "web_fetch",
    "execute_code": "code_execution",
}

def owui_builtin_allowed(metadata: Optional[dict], category: str) -> bool:
    meta = (((metadata or {}).get("model") or {}).get("info") or {}).get("meta") or {}
    return (meta.get("builtinTools") or {}).get(category, True) is not False and (
        meta.get("capabilities") or {}
    ).get(category, True) is not False

def drop_replaced_owui_tools(tools: List[dict]) -> List[dict]:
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
    native = OWUI_NATIVE_REPLACEMENTS.get(name)
    if native and native in offered:
        return f"Tool '{name}' does not exist in this chat. Use the '{native}' tool instead."
    if name == OWUI_CALL_TOOL_NAME:
        return "Tool 'call_tool' does not exist in this chat. Call tools directly by their name."
    return f"Tool '{name}' is not available. It may require server context or is not configured."

def normalize_tool_name_list(value: Any) -> set[str]:
    if value is None:
        return set()
    items = value if isinstance(value, (list, tuple, set)) else [value]
    return {
        name.strip()
        for item in items
        for name in str(item).split(",")
        if name.strip()
    }

SLIM_OUTPUT: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "anthropic_pipe_slim_output", default=False
)

TOOL_APPROVAL: contextvars.ContextVar[tuple] = contextvars.ContextVar(
    "anthropic_pipe_tool_approval", default=("full", None)
)

TOOL_STARTED: contextvars.ContextVar[Optional[Callable[[str], None]]] = contextvars.ContextVar(
    "anthropic_pipe_tool_started", default=None
)

PATTERN_CODE_INTERPRETER_DETAILS = re.compile(
    r'\n?<details type="code_interpreter"[^>]*>.*?</details>\n?',
    flags=re.DOTALL,
)

PATTERN_CACHE_TRACE_DETAILS = re.compile(
    r'\n*<details type="cache-trace"[^>]*>.*?</details>\n*',
    flags=re.DOTALL,
)

PATTERN_COMPACTION_DETAILS = re.compile(
    r'<details type="compaction"[^>]*>\s*<summary>[^<]*</summary>\s*(.*?)\s*</details>',
    flags=re.DOTALL,
)

PATTERN_TOOL_RESULT_DATA_IMAGE = re.compile(
    r"data:image/(?P<mime>jpeg|png|gif|webp);base64,(?P<data>[A-Za-z0-9+/]+=*)"
)

PATTERN_CACHE_DIAGNOSTICS_BLOCK = re.compile(
    r'\n?<details type="cache-diagnostics">.*?</details>\n?', flags=re.DOTALL
)
PATTERN_ANY_DETAILS = re.compile(r"\n?<details[^>]*>.*?</details>\n?", flags=re.DOTALL)
PATTERN_INLINE_METADATA_MARKER = re.compile(r"[ ]?\[\]\(anthropic:[^)]*\)[ ]?")

PATTERN_TRAILING_SPACES = re.compile(r"[ \t]+$", flags=re.MULTILINE)
PATTERN_EXCESS_BLANK_LINES = re.compile(r"\n{3,}")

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
    try:
        parts = tuple(int(p) for p in str(OPENWEBUI_VERSION).split("-")[0].split(".")[:3])
    except ValueError:
        return False
    return parts < target

try:
    from open_webui.models.models import Models, ModelForm

    MODELS_AVAILABLE = True
except ImportError:
    Models = None
    ModelForm = None
    MODELS_AVAILABLE = False

try:
    from open_webui.env import ENABLE_VALVE_ENCRYPTION as OPENWEBUI_ENCRYPTS_VALVES
except Exception:
    OPENWEBUI_ENCRYPTS_VALVES = False

def _valve_encryption_key() -> Optional[bytes]:
    if not VALVE_ENCRYPTION_AVAILABLE:
        return None
    secret = os.environ.get("WEBUI_SECRET_KEY", "").strip()
    if not secret:
        return None

    if len(secret) == 44:
        try:
            Fernet(secret.encode())
            return secret.encode()
        except Exception:
            pass
    return base64.urlsafe_b64encode(hashlib.sha256(secret.encode()).digest())

def encrypt_valve_secret(value: str) -> str:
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

    @classmethod
    def _validate(cls, value: Any) -> "EncryptedStr":
        return cls(encrypt_valve_secret(str(value or "")))

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        return core_schema.no_info_after_validator_function(
            cls._validate, core_schema.str_schema()
        )

try:
    from open_webui.config import CODE_INTERPRETER_PYODIDE_PROMPT
except ImportError:
    CODE_INTERPRETER_PYODIDE_PROMPT = ""

try:
    from open_webui.utils.middleware import process_tool_result

    PROCESS_TOOL_RESULT_AVAILABLE = True
except ImportError:
    process_tool_result = None
    PROCESS_TOOL_RESULT_AVAILABLE = False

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

try:
    from open_webui.models.chats import Chats

    CHATS_AVAILABLE = True
except ImportError:
    Chats = None
    CHATS_AVAILABLE = False

try:
    from PIL import Image as PILImage

    PIL_AVAILABLE = True
except Exception:
    PILImage = None
    PIL_AVAILABLE = False

@dataclass
class PipeRenderStrategy:

    stream_reasoning_live: bool = True
    stream_code_execution_live: bool = False
    stream_tool_results_live: bool = False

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

    programmatic_ids: set[str] = field(default_factory=set)

    passthrough_calls: list[dict[str, Any]] = field(default_factory=list)

    text_before_passthrough: Optional[str] = None

    def reset_for_iteration(self) -> None:
        self.running_tasks = []
        self.progress_blocks = {}
        self.api_passthrough = False
        self.programmatic_ids = set()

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

REPLACE_PERSIST_INTERVAL = 5.0

CONTENT_EVENT_TYPES = ("message", "replace", "chat:message", "chat:message:delta", "chat:completion")

UI_RESYNC_INTERVAL = 2.0

@dataclass
class PipeRequestContext:

    pipe: Any
    event_emitter: Callable[[Dict[str, Any]], Awaitable[None]]
    render_strategy: PipeRenderStrategy = field(default_factory=PipeRenderStrategy)
    final_message: list[str] = field(default_factory=list)
    state: StreamState = field(default_factory=StreamState)

    run_id: str = field(default_factory=lambda: os.urandom(4).hex())

    status: Any = None
    user: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tools: Optional[Dict[str, Any]] = None
    builtin_tools: Dict[str, Any] = field(default_factory=dict)
    api_tool_names: List[str] = field(default_factory=list)
    offered_tool_names: set = field(default_factory=set)

    offline_machines: Dict[str, str] = field(default_factory=dict)
    api_key: str = ""

    persisted_at: float = 0.0
    persist_pending: bool = False
    shown_at: float = 0.0

    items: Any = None

    async def emit_event(self, event: dict) -> None:
        if self.items is not None and event.get("type") in CONTENT_EVENT_TYPES:
            return
        await self.pipe.emit_event(event, self.event_emitter)

    async def note(self, text: str) -> None:
        if self.items is not None:
            self.items.note(text)
            self.final_message.append(text)
            return
        await self.emit_delta(text)

    async def emit_delta(self, content: str) -> None:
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
        if (
            block
            and self.final_message
            and not self.text().endswith(("\n", "\r"))
            and not block.startswith(("\n", "\r"))
        ):
            block = "\n" + block
        await self.emit_delta(block)

    async def emit_replace(self, content: str, *, progress: bool = False) -> None:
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
        if self.persist_pending and self.items is None:
            await self.emit_replace(self.text())

    async def update_content_block(
        self, old_block: str, new_block: str, *, progress: bool = False
    ) -> None:
        if not old_block and not new_block:

            return
        if old_block:
            text = self.text()
            idx = text.find(old_block)
            if idx != -1:
                text = text[:idx] + new_block + text[idx + len(old_block):]
                await self.emit_replace(text, progress=progress)
                return

        text = self.pipe._append_block_to_text(self.text(), new_block)
        await self.emit_replace(text, progress=progress)

    def text(self) -> str:
        return "".join(self.final_message)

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

    if pipe.valves.DATA_RESIDENCY == "us":
        payload["inference_geo"] = "us"

    fast_requested = pipe.valves.ENABLE_FAST_MODE or (__metadata__ or {}).get(
        "anthropic_fast", False
    )
    if fast_requested and model_info.get("supports_fast_mode", False):
        payload["speed"] = "fast"
        logger.debug("Fast Mode enabled for this request")

    effort_config = None
    effective_effort = None

    if model_info["supports_effort"]:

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

    enable_thinking = __user__["valves"].ENABLE_THINKING or __metadata__.get(
        "anthropic_thinking", False
    )
    if not enable_thinking and model_info.get("thinking_always_on"):

        if effort_config is not None:
            logger.debug(
                f"Thinking can't be disabled on {actual_model_name}: "
                f"effort '{effective_effort}' -> 'low'"
            )
            effective_effort = "low"
            effort_config = {"effort": "low"}
        enable_thinking = True
    if enable_thinking and model_info["supports_thinking"]:

        if model_info["supports_adaptive_thinking"]:
            thinking_config = {"type": "adaptive"}
        else:
            user_budget = __user__["valves"].THINKING_BUDGET_TOKENS
            max_tokens = min(
                body.get("max_tokens", model_info["max_tokens"]),
                model_info["max_tokens"],
            )
            context_limit = model_info.get("context_length", 200000)

            if model_info.get("supports_thinking") and model_info.get(
                "supports_programmatic_calling"
            ):
                thinking_budget = min(user_budget, context_limit)
            else:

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

        if model_info.get("prefix_check_enforced") and thinking_config["type"] == "adaptive":
            thinking_config["block_binding"] = {"prefix_mismatch_behavior": "drop_block"}

        payload["thinking"] = thinking_config
    elif model_info.get("prefix_check_enforced"):

        payload["thinking"] = {
            "type": "adaptive",
            "block_binding": {"prefix_mismatch_behavior": "drop_block"},
        }
    elif model_info.get("thinking_on_by_default"):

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

    previous_container_id = None
    container_since = None
    for metadata_entry in previous_marker_metadata:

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

    has_prior_pdf_markers = any(
        len(e.split(":", 2)) >= 3 and e.split(":", 2)[1] == "pdf"
        for e in (other_markers or [])
    )

    native_pdf_ids: set = set()

    if __user__["valves"].USE_PDF_NATIVE_UPLOAD and (other_files or has_prior_pdf_markers):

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

        if native_pdf_filenames:
            logger.debug(
                f"📋 RAG: Removing {len(native_pdf_filenames)} native PDF source(s) from RAG"
            )
            pipe._remove_specific_sources_from_rag_message(
                processed_messages, native_pdf_filenames
            )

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

    tools_list, api_tool_names = pipe._convert_tools_to_claude_format(
        __tools__, body, actual_model_name, __user__, __metadata__
    )

    activate_code_execution = bool(
        __metadata__.get("activate_code_execution_tool", False)
        or (pipe.valves.CODE_EXECUTION and (__metadata__.get("features") or {}).get("code_interpreter"))
    ) and owui_builtin_allowed(__metadata__, "code_interpreter")

    if has_files_api_uploads:
        activate_code_execution = True

    if (
        pipe.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING
        and model_info.get("supports_programmatic_calling", False)
        and tools_list
    ):
        activate_code_execution = True

    has_dynamic_filtering_tools = any(
        t.get("type", "").endswith("_20260209") for t in tools_list
    )
    has_code_execution = any(
        t.get("name") == "code_execution" for t in tools_list
    )

    has_native_terminal_tools = any(
        t.get("name") in ("bash", "str_replace_based_edit_tool") for t in tools_list
    )

    use_programmatic_code_exec = (
        pipe.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING
        and model_info.get("supports_programmatic_calling", False)
    )

    if activate_code_execution and not model_info.get("supports_code_execution_tool", True):
        logger.warning(f"Code execution skipped: /v1/models reports no code execution tool for {actual_model_name}")
    elif activate_code_execution and not has_code_execution and not has_native_terminal_tools:
        if use_programmatic_code_exec:

            code_exec_type = "code_execution_20260120"
            tools_list.insert(0, {"type": code_exec_type, "name": "code_execution"})
            has_code_execution = True
        elif not has_dynamic_filtering_tools:

            code_exec_type = "code_execution_20250825"
            tools_list.insert(0, {"type": code_exec_type, "name": "code_execution"})
            has_code_execution = True

    tools_list = drop_replaced_owui_tools(tools_list)

    if requested_skills and not has_code_execution:
        await status.activity("Skills require Anthropic code_execution")
        await status.notification(
            "Anthropic API Skills require Anthropic code_execution. Enable the Code Execution Toggle, "
            "or attach the Companion Filter so OpenWebUI code_interpreter requests set activate_code_execution_tool."
        )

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

    if has_files_api_uploads and "files-api-2025-04-14" not in beta_headers:
        beta_headers.append("files-api-2025-04-14")

    if requested_skills and has_code_execution:
        if "skills-2025-10-02" not in beta_headers:
            beta_headers.append("skills-2025-10-02")
        if "files-api-2025-04-14" not in beta_headers:
            beta_headers.append("files-api-2025-04-14")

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

        payload["container"] = previous_container_id
        logger.info(f"📦 Reusing container from previous turn: {previous_container_id}")

    if __user__["valves"].ENABLE_ADVISOR_TOOL:
        beta_headers.append("advisor-tool-2026-03-01")

    owui_compacted = any(
        isinstance(_b, dict) and "[CONVERSATION SUMMARY]" in str(_b.get("text", ""))
        for _b in (system_messages or [])
    )
    if owui_compacted and __user__["valves"].ENABLE_COMPACTION:
        logger.info("OpenWebUI context compaction detected - skipping API-side compaction for this request")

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

    if payload.get("speed") == "fast" and model_info.get("fast_mode_beta"):
        beta_headers.append("fast-mode-2026-02-01")

    _thinking = payload.get("thinking") or {}
    if _thinking.get("display") == "updates":
        beta_headers.append("thinking-display-updates-2026-08-18")
    elif _thinking.get("display") == "titles":
        beta_headers.append("thinking-display-titles-2026-12-01")
    if "block_binding" in _thinking:
        beta_headers.append("thinking-binding-controls-2026-08-01")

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

        _fallbacks = (
            "default" if fallback_mode == "default" else [{"model": fallback_mode}]
        )
        payload.setdefault("extra_body", {})["fallbacks"] = _fallbacks
        logger.debug(f"Server-side refusal fallback: {_fallbacks}")

    if (
        getattr(pipe.valves, "ENABLE_CACHE_DIAGNOSTICS", False)
        and pipe.valves.CACHE_CONTROL != "cache disabled"
    ):

        chat_id_for_diag = __metadata__.get("chat_id") if __metadata__ else None

        previous_message_id = None
        for _entry in previous_marker_metadata:
            _parts = _entry.split(":", 2)
            if len(_parts) >= 3 and _parts[1] == "cachediag":
                previous_message_id = unquote(_parts[2])
        if previous_message_id is None and chat_id_for_diag:
            previous_message_id = pipe._cache_diagnostics_state.get(chat_id_for_diag)

        payload.setdefault("extra_body", {})["diagnostics"] = {
            "previous_message_id": previous_message_id
        }
        logger.debug(
            f"[CACHE-DIAG] previous_message_id={previous_message_id} chat_id={chat_id_for_diag}"
        )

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

        payload["betas"] = beta_headers

    if __metadata__.get("web_search_enforced"):

        web_search_tool = next((t for t in tools_list if t.get("name") == "web_search"), None)

        thinking_off = payload.get("thinking", {}).get("type", "disabled") == "disabled"
        if web_search_tool:
            if thinking_off and not model_info.get("supports_forced_tool_choice", True):
                payload["tool_choice"] = {"type": "auto"}
                logger.info(
                    f"{actual_model_name} rejects forced tool_choice - web_search added but not enforced (tool_choice=auto)"
                )
            elif thinking_off:

                if web_search_tool["type"] == "web_search_20260209":

                    web_search_tool["allowed_callers"] = ["direct", "code_execution_20260120"]
                payload["tool_choice"] = {"type": "tool", "name": "web_search"}
                logger.debug("Enforcing web_search via tool_choice")
            else:

                payload["tool_choice"] = {"type": "auto"}
                logger.debug(
                    "Thinking active - web_search added but not enforced (tool_choice=auto)"
                )
        else:

            payload["tool_choice"] = {"type": "auto"}

    if "tool_choice" not in payload and body.get("tool_choice"):
        api_tc = body["tool_choice"]
        if isinstance(api_tc, dict) and "function" in api_tc:

            payload["tool_choice"] = {
                "type": "tool",
                "name": api_tc["function"]["name"],
            }
        elif isinstance(api_tc, str):

            mapping = {"auto": "auto", "none": "none", "required": "any"}
            payload["tool_choice"] = {"type": mapping.get(api_tc, api_tc)}
        else:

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

    if system_messages and len(system_messages) > 0:
        payload["system"] = system_messages

    payload["messages"] = processed_messages

    payload["messages"] = pipe._canonicalize_block(payload["messages"])
    if payload.get("system") is not None:
        payload["system"] = pipe._canonicalize_block(payload["system"])

    return payload, headers, new_marker_metadata, api_tool_names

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

        await ctx.flush_replace()
        ctx.state.reset_current_block()
        return handled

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

        await ctx.emit_delta(text.chunk)
        text.chunk = ""
        text.chunk_count = 0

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

    pass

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

        if not tool.get("file_tool"):
            return tool, args, "Error: Uploaded file display is not available."
        tool = tool["file_tool"]
    args, error = _filter_tool_args(tool, args)
    return tool, args, error

def _unwrap_params(tool_entry: Any, args: Any) -> Any:
    entry = tool_entry if isinstance(tool_entry, dict) else {}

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
            except Exception as e:
                result.update(status="failed", output=f"Error: {e}")
        result["ended_at"] = time.time()
        batch.append(result)
    return batch

async def handle_tool_use_block_start(content_block: Any, ctx: Any) -> None:
    tool_use = ctx.state.tool_use
    server_tool = ctx.state.server_tool
    tool_name = getattr(content_block, "name", "unknown")
    logger.debug("🔧 Tool use block started: %s", tool_name)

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

        wrapped = False
        if tool and tool.get("callable") and tool_call_data.get("name") == tool_name:
            unwrapped = _unwrap_params(tool, tool_input)
            wrapped = unwrapped is not tool_input
            tool_input = unwrapped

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

        if server_tool.in_code_execution:
            server_tool.had_web_tools = True

    elif tool_name == "code_execution":
        await ctx.status.running_code()
        await _finalize_open_code_block(ctx)

        server_tool.in_code_execution = True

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

    try:
        parsed = json.loads(server_tool.input_buffer)
    except (json.JSONDecodeError, ValueError):
        return

    if tool_name == "web_search":
        query = parsed.get("query")
        if query:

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

        after_client = bool(ctx.state.tool_use.progress_blocks)
        persisted_block = ctx.pipe._format_server_tool_use_block(
            tool_name=server_tool.active_name,
            tool_use_id=server_tool.active_id,
            tool_input=tool_input,
            after_client=after_client,
        )
        await ctx.emit_block(persisted_block)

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

def _suppressed_as_web_filtering(server_tool: Any) -> bool:
    return server_tool.is_web_filtering and server_tool.had_web_tools

async def _download_links_for(files_output: Any, ctx: Any) -> list[str]:
    links: list[str] = []
    for file_obj in files_output or []:
        file_id = (
            file_obj.get("file_id")
            if isinstance(file_obj, dict)
            else getattr(file_obj, "file_id", None)
        )
        if file_id:
            links.append(
                await ctx.pipe._generate_file_download_link(
                    file_id=file_id,
                    api_key=ctx.api_key,
                    user_id=ctx.user.get("id", "unknown"),
                )
            )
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

class ModelPricing:

    RATES = {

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

        "claude-opus-4-1": {"input": 15.0, "output": 75.0},
        "claude-opus-4": {"input": 15.0, "output": 75.0},
        "claude-sonnet-4": {"input": 3.0, "output": 15.0},
        "claude-haiku-3-5": {"input": 0.8, "output": 4.0},
        "claude-3-5-haiku": {"input": 0.8, "output": 4.0},
    }

    CACHE_WRITE_5M_MULTIPLIER = 1.25
    CACHE_WRITE_1H_MULTIPLIER = 2.0
    CACHE_READ_MULTIPLIER = 0.1

    US_RESIDENCY_MULTIPLIER = 1.1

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

ANTHROPIC_KEY = "__anthropic__"
DETAIL_TYPE = "anthropic.block"
DETAIL_FORMAT = "anthropic-messages-v1"
REASONING_BLOCKS = ("thinking", "redacted_thinking")
CALL_BLOCKS = ("tool_use", "server_tool_use", "mcp_tool_use")
SUMMARY_LIMIT = 8000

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

    def begin_response(self) -> None:
        self._close_message()
        self._client_called = False
        self._response += 1
        self._blocks.clear()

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

            if api_block is not None:
                self.items[entry[1]]["content"][entry[2]]["text"] = api_block.get("text", "")
        elif kind == "call":
            call = self._calls.get(entry[2])
            if call is None:
                return
            call["use"] = api_block
            item = self.items[entry[1]]
            if api_block is not None:

                if "display_labels" not in item and "api_name" not in call:
                    item["arguments"] = json.dumps(api_block.get("input", {}), ensure_ascii=False)

                payload = {"v": 1, "use": api_block, **({"after_client": True} if call["after_client"] else {})}
                item["provider_function"] = {"name": call.get("api_name", item["name"]),
                                             "arguments": {ANTHROPIC_KEY: payload}}
            self._done(entry[1])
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

        if (result is not None and not call["client"] and call["response"] != self._response
                and call["response"] in self._client_responses):
            call["after_client"] = True
        payload: dict = {"v": 1}
        if result is not None:
            result = dict(result)

            if result.get("content") == text and isinstance(text, str):
                result.pop("content")
            payload["use"] = call.get("use")
            payload["result"] = result
        elif call["client"]:
            payload["use"] = call.get("use")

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
    late: dict[str, list] = {}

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

            client = payload is None or use.get("type") == "tool_use" or payload.get("after_client")
            (carry if client or current is None else current).extend(late.pop(call_id, []))
    close()
    if carry:
        out.append({"role": "assistant", "content": carry})
    return _clone(out)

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
        self.threaded = False
        self._previous_id: Optional[str] = None
        self._stored: list[str] = []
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

class Pipe:
    API_VERSION = "2026-10-21"
    _DEFAULT_API_BASE = "https://api.anthropic.com"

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

    MODEL_CAPABILITY_OVERRIDES = {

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

         "claude-mythos-5": {
            "supports_dynamic_filtering": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
            "thinking_cannot_be_off": True,
        },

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

            "thinking_always_on": True,

            "supports_forced_tool_choice": False,
        },
        "claude-opus-5": {
            "supports_dynamic_filtering": True,
            "supports_fast_mode": True,

            "fast_mode_beta": True,
            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,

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

            "thinking_off_type": "between_tools",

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

            "thinking_on_by_default": True,

            "supports_refusal_fallback": False,
        },
        "claude-opus-4-8": {
            "supports_dynamic_filtering": True,

            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
        "claude-opus-4-7": {
            "supports_dynamic_filtering": True,

            "supports_compaction": True,
            "supports_adaptive_thinking": True,
            "supports_structured_outputs": True,
        },
        "claude-opus-4-6": {
            "supports_dynamic_filtering": True,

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

    _api_capabilities_cache: Dict[str, dict] = {}
    _api_capabilities_cache_ts: float = 0.0

    _api_capabilities_cache_sig: str = ""

    _capabilities_failed_ts: float = 0.0
    CAPABILITIES_RETRY_SECONDS = 600
    CAPABILITIES_TIMEOUT_SECONDS = 10

    TOOL_CALL_TIMEOUT = 120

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
        self.type = "manifold"
        self.id = "anthropic"
        self.valves = self.Valves()
        self.logger = logger
        self._validated_skills_cache: Dict[str, Dict[str, Optional[Dict[str, Any]]]] = (
            {}
        )

        self._cache_diff_state: Dict[str, List[Tuple[str, str, str]]] = {}

        self._cache_diagnostics_state: Dict[str, str] = {}

    def _cache_control_marker(self, scope: str = "messages") -> dict:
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
        def _walk(n):
            if isinstance(n, dict):
                items = sorted(n.items(), key=lambda kv: (kv[0] != "type", kv[0]))
                return {k: (v if k == "input" else _walk(v)) for k, v in items}
            if isinstance(n, list):
                return [_walk(v) for v in n]
            return n

        return _walk(node)

    _LOG_STRUCTURAL_KEYS = frozenset({
        "type", "role", "id", "tool_use_id", "name", "media_type", "file_id",
        "ttl", "container_id",
    })

    _LOG_SALT = os.urandom(16)

    @classmethod
    def _log_redact(cls, value) -> str:
        s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
        digest = hashlib.sha1(cls._LOG_SALT + s.encode("utf-8", "replace")).hexdigest()[:8]
        return f"‹{len(s)}c#{digest}›"

    def _strip_payload(self, payload: dict) -> dict:
        def _walk(node, key=None):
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
        if not chat_id:
            return
        try:
            msgs = payload.get("messages", []) or []

            def _strip_cache_control(obj):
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
                redacted = json.dumps(self._strip_payload({"messages": [m]})["messages"][0],
                                      ensure_ascii=False, separators=(",", ":"), default=str)
                return redacted if len(redacted) <= limit else f"{redacted[:limit]}...(truncated {len(redacted)}c)"

            def _hash_msg(m: dict) -> tuple[str, str, str]:
                import hashlib
                stripped = _strip_cache_control(m)
                try:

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

                ins_first_diff = None
                for i in range(overlap):
                    if prev_ins[i] != ins_hashes[i]:
                        ins_first_diff = i
                        break

                sort_first_diff = None
                for i in range(overlap):
                    if prev_sort[i] != sort_hashes[i]:
                        sort_first_diff = i
                        break

                first_diff = ins_first_diff if ins_first_diff is not None else sort_first_diff
                if first_diff is None or prev_bp is None:
                    harmful = False
                elif first_diff < prev_bp:

                    harmful = True
                elif first_diff > prev_bp:
                    harmful = False
                else:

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

            if len(self._cache_diff_state) > 20:

                oldest = next(iter(self._cache_diff_state))
                if oldest != chat_id:
                    self._cache_diff_state.pop(oldest, None)
        except Exception as e:
            logger.debug(f"_log_message_hash_diff failed: {e}")

    TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION = 4

    def _apply_cache_control(
        self, payload: dict, is_tool_loop: bool = False, iteration: int = 1
    ) -> None:
        cache_level = self.valves.CACHE_CONTROL
        if cache_level == "cache disabled":
            return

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

        cache_marker = self._cache_control_marker("tools_system")

        tools = payload.get("tools", [])
        if tools:

            placed = False
            for i in range(len(tools) - 1, -1, -1):
                if not tools[i].get("defer_loading", False):
                    tools[i]["cache_control"] = cache_marker
                    placed = True
                    break
            if not placed:

                tools[-1]["cache_control"] = cache_marker

        if cache_level == "cache tools array only":
            return

        system = payload.get("system", [])
        if system:

            for i in range(len(system) - 1, -1, -1):
                block = system[i]
                if block.get("type") == "text" and block.get("text", "").strip():
                    block["cache_control"] = cache_marker
                    break

        if cache_level == "cache tools array and system prompt":
            return

        messages = payload.get("messages", [])
        if not messages:
            return

        if is_tool_loop:

            volatile_msg, volatile_at = None, None
            for msg in reversed(messages):
                idx = self._first_volatile_block_index(msg)
                if idx is not None:
                    volatile_msg, volatile_at = msg, idx
                    break

            if volatile_msg is None:

                place_in_turn = True
            else:

                if volatile_at > 0:
                    self._place_cache_on_last_cacheable_block(
                        volatile_msg.get("content", [])[:volatile_at]
                    )

                place_in_turn = (
                    iteration >= self.TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION
                    and self._count_message_breakpoints(messages) < 2
                )

            if not place_in_turn:
                pass
            elif self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:

                for msg in reversed(messages):
                    if msg.get("role") == "assistant":
                        self._place_cache_on_last_cacheable_block(msg.get("content", []))
                        break
            else:

                for msg in reversed(messages):
                    if msg.get("role") == "user":
                        content = msg.get("content", [])
                        if content:

                            content[-1]["cache_control"] = self._cache_control_marker()
                        break
        else:

            self._cache_last_stable_message(messages)

    def _place_cache_on_last_cacheable_block(self, content_blocks: list) -> None:
        if not content_blocks:
            return
        for i in range(len(content_blocks) - 1, -1, -1):
            block = content_blocks[i]
            if isinstance(block, dict):
                btype = block.get("type")
                if btype in ("thinking", "redacted_thinking"):
                    continue

                if btype == "tool_use" and block.get("caller"):
                    continue
                block["cache_control"] = self._cache_control_marker()
                return

    @staticmethod
    def _message_carries_volatile_context(msg: dict) -> bool:
        return Pipe._first_volatile_block_index(msg) is not None

    @staticmethod
    def _count_message_breakpoints(messages: list) -> int:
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
        if not messages:
            return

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

            content = last.get("content", [])
            self._place_cache_on_last_cacheable_block(content[:volatile_at])
            return

        if at < 1:

            return

        self._place_cache_on_last_cacheable_block(messages[at - 1].get("content", []))

    def _convert_messages_to_claude_format(
        self, raw_messages, rag_metadata: Optional[dict] = None
    ) -> tuple[list[dict], list[dict], list[str]]:
        processed_messages: list[Dict[str, Any]] = []
        extracted_memories = None
        previous_marker_metadata: list[str] = []
        system_messages = []
        if raw_messages is None or len(raw_messages) == 0:
            return system_messages, processed_messages, previous_marker_metadata

        raw_messages = group_item_runs(raw_messages)

        current_user_i = max(
            (i for i, m in enumerate(raw_messages) if m.get("role") == "user"), default=-1
        )
        if any(m.get("role") == "assistant" for m in raw_messages[current_user_i + 1 :]):
            current_user_i = -1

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

                    cleaned_text, extracted_memories = (
                        self._extract_and_remove_memories(text)
                    )

                    if extracted_memories:
                        logger.debug(
                            f"✓ Extracted User Context: {len(extracted_memories)}c, "
                            f"system prompt now {len(cleaned_text)}c"
                        )

                    block["text"] = cleaned_text

                    if block["text"].strip():
                        system_messages.append(block)
            else:

                wrapped_msg = {"role": role, "content": claude_message}
                extracted_metadata = self._extract_metadata_marker_from_message(
                    wrapped_msg
                )
                if extracted_metadata:
                    previous_marker_metadata.extend(extracted_metadata)

                processed_messages.append(wrapped_msg)

                if i == current_user_i:

                    self._split_rag_into_trailing_block(processed_messages[-1], rag_metadata)

                    if extracted_memories:
                        processed_messages[-1]["content"].append(
                            {
                                "type": "text",
                                "text": f"{MEMORY_CONTEXT_APPENDIX_HEADER}{extracted_memories}",
                            }
                        )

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

        return system_messages, processed_messages, previous_marker_metadata

    def _clean_item_run_text(self, message: dict) -> list[str]:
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
            ids = [None] * len(parts)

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
        if content is None:
            return []

        if isinstance(content, str):
            if role == "assistant":
                return self._legacy_assistant_blocks(content)

            if content.strip():
                return [{"type": "text", "text": content}]
            else:
                return []

        processed_content = []
        for item in content:
            if item.get("type") == "text":
                text_content = item.get("text", "")

                if text_content.strip():
                    processed_content.append({"type": "text", "text": text_content})

            elif item.get("type") == "image_url":
                image_url = item.get("image_url", {}).get("url", "")

                if image_url.startswith("data:image"):

                    try:
                        header, encoded = image_url.split(",", 1)
                        mime_type = header.split(":")[1].split(";")[0]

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

                        MAX_IMAGE_SIZE = 25 * 1024 * 1024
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

    ANTHROPIC_IMAGE_TYPES = ("image/jpeg", "image/png", "image/gif", "image/webp")

    _HEIF_BRANDS = frozenset({
        b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"hevm", b"hevs",
        b"mif1", b"msf1",
    })
    _AVIF_BRANDS = frozenset({b"avif", b"avis"})

    @classmethod
    def _sniff_image_media_type(cls, raw: bytes) -> Optional[str]:
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            return "image/webp"

        if raw[4:8] == b"ftyp":
            brand = raw[8:12]
            if brand in cls._AVIF_BRANDS:
                return "image/avif"
            if brand in cls._HEIF_BRANDS:
                return "image/heic"
        return None

    @staticmethod
    def _transcode_image_to_jpeg(raw: bytes, media_type: str) -> Optional[bytes]:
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
        sniffed = cls._sniff_image_media_type(raw)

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
        content = msg.get("content")
        if not isinstance(content, list):
            return False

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

                block["text"] = text[len(rag_prefix):]
                continue
            match = PATTERN_RAG_MESSAGE.search(text)
            if not match:
                continue
            extracted.append(match.group(0))

            block["text"] = (text[: match.start()] + text[match.end():]).strip()

        if not extracted:
            return False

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
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return text
        if isinstance(parsed, str):
            return parsed
        return json.dumps(parsed, ensure_ascii=False)

    def _convert_tool_result_content(self, result_str, user=None):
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
        blocks = []
        for file in files or []:
            url = file.get("url") if isinstance(file, dict) and file.get("type") == "image" else None
            match = PATTERN_TOOL_RESULT_DATA_IMAGE.fullmatch(url) if isinstance(url, str) else None
            if match:
                blocks.append(self._build_tool_result_image_block(match.group("mime"), match.group("data"), user))
        return blocks

    def _truncate_tool_result_text(self, text: str, user=None) -> str:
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
        media_type = f"image/{mime_type}"
        MAX_IMAGE_SIZE = 25 * 1024 * 1024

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

        content = PATTERN_TOOL_CALLS_DETAILS.sub("", content)
        content = PATTERN_CODE_INTERPRETER_DETAILS.sub("", content)
        content = PATTERN_CACHE_TRACE_DETAILS.sub("", content)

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

                elif kind == "server_tool_use":
                    attrs_str = match.group(1)
                    attrs = dict(PATTERN_DATA_ATTR.findall(attrs_str))
                    payload_b64 = attrs.get("payload-b64", "")
                    decoded = self._decode_block_payload(payload_b64) if payload_b64 else None
                    if isinstance(decoded, dict) and decoded.get("type") == "server_tool_use":
                        blocks.append(decoded)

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

                elif kind == "server_tool_result":
                    attrs_str = match.group(1)
                    attrs = dict(PATTERN_DATA_ATTR.findall(attrs_str))
                    payload_b64 = attrs.get("payload-b64", "")
                    decoded = self._decode_block_payload(payload_b64) if payload_b64 else None
                    if isinstance(decoded, dict) and decoded.get("type", "").endswith("_tool_result"):

                        if decoded.get("tool_use_id") not in consumed_results:
                            blocks.append(decoded)

                elif kind == "hidden":

                    decoded = self._decode_block_payload(match.group(1))
                    if isinstance(decoded, list):
                        blocks.extend(
                            b for b in decoded if isinstance(b, dict) and b.get("type")
                        )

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
            if current_assistant:
                messages.append({"role": "assistant", "content": list(current_assistant)})
                current_assistant.clear()
            if pending_results:
                messages.append({"role": "user", "content": list(pending_results)})
                pending_results.clear()

        for kind, data in segments:
            if kind == "text":

                if not data.strip():
                    continue

                blocks = self._convert_content_to_claude_format(data, role="assistant")
                if not blocks:
                    continue

                if pending_results:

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
            else:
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

                    result_block = {
                        "type": "tool_result",
                        "tool_use_id": tc_id,
                        "content": "tool execution was interrupted",
                        "is_error": True,
                    }
                pending_results.append(result_block)

        flush()
        return messages

    def _legacy_items(self, text: str) -> Optional[list]:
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
        if message.get("role") != "assistant":
            return "skip", None
        output = message.get("output") if isinstance(message.get("output"), list) else []
        if any(isinstance(i, dict) and i.get("type") != "message" for i in output):
            return "skip", None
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
        from open_webui.models.chat_messages import ChatMessages
        from open_webui.models.chats import Chats
        from open_webui.utils.misc import convert_output_to_messages

        def convert(output: list) -> list:
            return convert_output_to_messages(output, raw=True, reasoning_format=None, flatten_tool_images=True)

        stats: dict = {"chats": 0, "skip": 0, "converted": 0, "reflowed": 0, "mismatch": 0, "written": 0, "failed": 0, "mismatches": []}
        chat_ids: set = set()

        workspace: set = set()
        try:
            from open_webui.models.models import Models

            workspace = {m.id for m in await Models.get_all_models() if str(m.base_model_id or "").startswith(prefix + ".")}
        except Exception as e:
            logger.warning(f"Legacy migration: workspace models not listed, pipe models only: {e}")

        def ours(model_id) -> bool:
            return str(model_id).startswith(prefix + ".") or str(model_id) in workspace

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
        mode = getattr(self.valves, "LEGACY_CHAT_MIGRATION", "off")
        if mode == "off" or "." not in (model or "") or getattr(self, "_legacy_migration_mode", None) == mode:
            return
        self._legacy_migration_mode = mode
        if _owui_version_below((0, 12, 2)):

            logger.warning(
                f"Legacy chat migration skipped: it needs OpenWebUI 0.12.2 or newer, this is {OPENWEBUI_VERSION}"
            )
            return
        self._legacy_migration_task = asyncio.create_task(
            self._run_legacy_migration(model.split(".", 1)[0], apply=mode == "on")
        )

    async def _run_legacy_migration(self, prefix: str, apply: bool) -> None:

        try:
            from open_webui.env import DATA_DIR
        except ImportError:
            return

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
        claude_tools = []
        tool_names_seen = set()
        api_tool_names = set()
        forced_tool_name = None
        requested_tool_choice = body.get("tool_choice")
        if isinstance(requested_tool_choice, dict):
            if requested_tool_choice.get("type") == "function":
                forced_tool_name = (requested_tool_choice.get("function") or {}).get("name")
            elif requested_tool_choice.get("type") == "tool":
                forced_tool_name = requested_tool_choice.get("name")

        anthropic_server_tool_names = {"web_search", "web_fetch"}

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

        has_run_command = bool(__tools__ and "run_command" in __tools__ and __tools__["run_command"].get("callable"))
        has_write_file = bool(__tools__ and "write_file" in __tools__ and __tools__["write_file"].get("callable"))
        has_replace_file = bool(__tools__ and "replace_file_content" in __tools__ and __tools__["replace_file_content"].get("callable"))

        terminal_active = bool(__metadata__ and (__metadata__.get("machine_id") or __metadata__.get("terminal_id")))
        bash_active = self.valves.ENABLE_BASH_TOOL and has_run_command and terminal_active
        text_editor_active = (
            self.valves.ENABLE_TEXT_EDITOR_TOOL
            and has_write_file
            and has_replace_file
            and terminal_active
        )
        terminal_hidden_names: set[str] = set()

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

        body_user_tools: List[dict] = []
        user_tools: List[dict] = []

        body_tools = body.get("tools", [])
        if body_tools:
            logger.debug(f"Found {len(body_tools)} built-in tools in body.tools")
            for tool_entry in body_tools:
                if tool_entry.get("type") == "function":
                    func = tool_entry.get("function", {})
                    name = func.get("name")

                    if not name or name in tool_names_seen or name.startswith("_"):
                        continue

                    if name in anthropic_server_tool_names:
                        logger.info(f"Skipping body tool '{name}' — handled by Anthropic server tool")
                        continue

                    if name in terminal_hidden_names:
                        logger.info(f"Skipping body tool '{name}' — bridged to native Claude tool")
                        continue

                    claude_tool = {
                        "name": name,
                        "description": func.get("description", f"Tool: {name}"),
                        "input_schema": func.get(
                            "parameters", {"type": "object", "properties": {}}
                        ),
                    }
                    body_user_tools.append(claude_tool)
                    tool_names_seen.add(name)

                    if name != OWUI_CALL_TOOL_NAME and not (
                        __tools__ and name in __tools__ and __tools__[name].get("callable")
                    ):
                        api_tool_names.add(name)

            claude_tools.extend(sorted(body_user_tools, key=lambda t: t["name"]))

        if __tools__ and logger.isEnabledFor(logging.DEBUG):

            try:
                logger.debug(
                    f"Converting {len(__tools__)} user tools: {json.dumps(__tools__, indent=2)}"
                )
            except (TypeError, ValueError):

                tool_names = list(__tools__.keys())[:10]
                logger.debug(
                    f"Converting {len(__tools__)} user tools (names): {tool_names}{'...' if len(__tools__) > 10 else ''}"
                )
        elif not __tools__:
            logger.debug("No user tools to convert")

        web_search_enabled = self.valves.WEB_SEARCH or __metadata__.get(
            "web_search_enforced", False
        )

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

            if web_search_type == "web_search_20250305":
                web_search_tool["max_uses"] = __user__["valves"].WEB_SEARCH_MAX_USES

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

            if web_fetch_type == "web_fetch_20250910":
                web_fetch_tool["max_uses"] = __user__["valves"].WEB_FETCH_MAX_USES
            claude_tools.append(web_fetch_tool)
            tool_names_seen.add("web_fetch")
            logger.debug(f"Added web_fetch tool: {web_fetch_type}")

        normalized_model_name = self._normalize_model_name(actual_model_name)
        if __user__["valves"].ENABLE_ADVISOR_TOOL:
            executor_model = normalized_model_name
            advisor_model = __user__["valves"].ADVISOR_MODEL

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

        if bash_active:
            claude_tools.append({"type": "bash_20250124", "name": "bash"})
            tool_names_seen.add("bash")
            logger.debug("Added native bash tool (bridged to run_command)")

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

        if __tools__ and len(__tools__) > 0:
            for tool_name, tool_data in __tools__.items():
                if not isinstance(tool_data, dict) or "spec" not in tool_data:
                    logger.debug(f"Skipping invalid tool: {tool_name} - missing spec")
                    continue

                spec = tool_data["spec"]

                name = spec.get("name", tool_name)

                if name in tool_names_seen:
                    continue

                if name in anthropic_server_tool_names:
                    continue

                if name in owui_held_back:
                    continue

                if name.startswith("_"):
                    logger.debug(f"Skipping private tool: {name}")
                    continue

                if name in terminal_hidden_names:
                    logger.debug(f"Skipping bridged Open Terminal tool: {name}")
                    continue

                description = spec.get("description", f"Tool: {name}")
                parameters = spec.get("parameters", {})

                input_schema = {
                    "type": "object",
                    "properties": parameters.get("properties", {}),
                }

                if "required" in parameters:
                    input_schema["required"] = parameters["required"]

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

        user_excludes |= {
            name
            for name, tool in (__tools__ or {}).items()
            if (name not in OPENWEBUI_BUILTIN_TOOL_NAMES or name in OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4)
            and isinstance(tool, dict)
            and str(tool.get("tool_id") or "").startswith(("builtin:", "machine:", "terminal:"))
        }

        for claude_tool in claude_tools:

            if (
                native_tool_search
                and claude_tool.get("name") in owui_deferred
                and claude_tool["name"] != forced_tool_name
            ):
                claude_tool["defer_loading"] = True
            elif native_tool_search:

                name = claude_tool["name"]
                if (
                    name not in api_tool_names
                    and name != forced_tool_name
                    and name not in user_excludes
                ):

                    tool_json = json.dumps(claude_tool)
                    tool_len = len(tool_json)
                    if len(tool_json) > __user__["valves"].TOOL_SEARCH_MAX_DESCRIPTION_LENGTH:
                        claude_tool["defer_loading"] = True
                    else:
                        logger.debug(f"Tool '{name}' will be loaded normally")

            if self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
                model_info = self.get_model_info(actual_model_name)
                if model_info.get("supports_programmatic_calling", False):

                    if "type" not in claude_tool:
                        claude_tool["allowed_callers"] = ["code_execution_20260120"]

            if "type" not in claude_tool:
                claude_tool["eager_input_streaming"] = True

        if any(tool.get("defer_loading", False) for tool in claude_tools):
            if __user__["valves"].TOOL_SEARCH_TYPE == "regex":
                tool_search_tool = {
                    "type": "tool_search_tool_regex_20251119",
                    "name": "tool_search_tool_regex",
                }
            else:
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
        if not __user__["valves"].ENABLE_TOOL_SEARCH:
            return False
        if self.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
            return not self.get_model_info(actual_model_name).get("supports_programmatic_calling", False)
        return True

    async def _may_read_file(self, record: Any, user: Optional[dict]) -> bool:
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

        async def readable(file_id: Any, name: str) -> bool:
            if not FILES_AVAILABLE or not isinstance(file_id, str) or not file_id:
                return True
            if file_id in told:
                return False
            try:
                record = await Files.get_file_by_id(file_id)
            except Exception:
                return True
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
        if not FILES_AVAILABLE:
            logger.warning("Files/Storage modules not available for PDF native upload")
            return None

        try:
            file = await self._load_file(file_id, user)
            if not file:
                logger.warning(f"File not found: {file_id}")
                return None

            content_type = file.meta.get("content_type", "")
            filename = file.meta.get("name", file.filename)

            if content_type != "application/pdf" and not filename.lower().endswith(
                ".pdf"
            ):
                logger.debug(f"File {file_id} is not a PDF: {content_type}")
                return None

            file_path = Storage.get_file(file.path)
            file_path = Path(file_path)

            if not file_path.is_file():
                logger.warning(f"PDF file not found on disk: {file_id}")
                return None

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
        try:
            from open_webui.models.config import Config

            return bool(await Config.get("rag.full_context"))
        except Exception:
            return False

    async def _full_text_file_ids(
        self, __files__: Optional[List[Dict[str, Any]]], __metadata__: Optional[dict], user: Optional[dict] = None
    ) -> set:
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
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        filenames: List[str] = []

        if not FILES_AVAILABLE:
            return blocks_by_user_msg, markers, filenames

        include = None
        if full_text_ids is not None:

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

    async def _generate_file_download_link(
        self,
        file_id: str,
        api_key: str,
        user_id: str,
    ) -> str:
        try:
            import hashlib
            import io
            import uuid

            client = self._build_anthropic_client(api_key)

            file_meta = await client.beta.files.retrieve_metadata(file_id=file_id)
            filename = getattr(file_meta, "filename", file_id) or file_id

            response = await client.beta.files.download(file_id=file_id)
            content = await response.read()

            owui_file_id = str(uuid.uuid4())
            storage_filename = f"code_exec_{owui_file_id}_{filename}"
            _, file_path = Storage.upload_file(io.BytesIO(content), storage_filename, {})

            file_hash = hashlib.sha256(content).hexdigest()
            await Files.insert_new_file(
                user_id=user_id,
                form_data=type("FileForm", (), {
                    "model_dump": lambda self_: {
                        "id": owui_file_id,
                        "hash": file_hash,
                        "filename": filename,
                        "path": file_path,
                        "data": {},
                        "meta": {
                            "content_type": getattr(file_meta, "mime_type", "application/octet-stream"),
                            "size": len(content),
                            "source": "anthropic_code_execution",
                            "anthropic_file_id": file_id,
                        },
                    }
                })(),
            )

            base_url = os.environ.get("WEBUI_URL", "")
            download_url = f"{base_url}/api/v1/files/{owui_file_id}/content"
            return f"[📥 {filename}]({download_url})"

        except Exception as e:
            logger.error(f"Failed to download file {file_id}: {e}")
            return f"⚠️ Failed to download file {file_id}"

    @staticmethod
    def _insert_file_blocks(
        processed_messages: List[Dict[str, Any]], blocks_by_user_msg: Dict[int, List[Dict[str, Any]]]
    ) -> None:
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
        own = getattr((user or {}).get("valves"), "ANTHROPIC_API_KEY", "") or ""
        return own.strip() or self.valves.ANTHROPIC_API_KEY

    def _api_key_scope(self, api_key: str) -> str:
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
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        uploaded: Dict[str, str] = {}
        status = StatusEmitter(__event_emitter__)

        api_key = self._effective_api_key(user)
        scope = self._api_key_scope(api_key)

        async def failed(name: str, reason: str) -> None:

            reason = reason.replace(decrypt_valve_secret(api_key).strip() or "\0", "[API key]")
            logger.error(f"Files API upload of {name} failed: {reason}")
            await status.notification(f"{name} could not be uploaded to Anthropic: {reason[:200]}", type="warning")

        import io

        records: Dict[str, Any] = {}
        legacy_idx: Dict[str, int] = {}
        for file in __files__ or []:
            file_id = file.get("id")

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
        if not skill_names:
            return []

        status = StatusEmitter(__event_emitter__) if __event_emitter__ else None

        async def emit_status(description: str, *, done: bool = False, hidden: bool | None = None) -> None:
            if status:
                await status.emit(description, done=done, hidden=hidden)

        async def emit_notification(content: str, *, type: str = "warning") -> None:
            if status:
                await status.notification(content, type=type)

        if api_key not in self._validated_skills_cache:
            self._validated_skills_cache[api_key] = {}

        cache = self._validated_skills_cache[api_key]

        skills_to_validate = [s for s in skill_names if s not in cache]

        if skills_to_validate:
            logger.debug(
                f"🔧 Validating {len(skills_to_validate)} skills via API: {skills_to_validate}"
            )

            await emit_status("🔧 Validating Skills...", hidden=True)

            try:
                client = self._build_anthropic_client(api_key)

                available_skills = {}

                def index_skill(info: dict[str, Any]) -> None:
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

                try:
                    anthropic_skills = await client.beta.skills.list(
                        source="anthropic", betas=["skills-2025-10-02"]
                    )
                    for skill in anthropic_skills.data:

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

                for skill_name in skills_to_validate:
                    skill_lower = skill_name.lower().strip()

                    if skill_name in available_skills:
                        cache[skill_name] = available_skills[skill_name]
                        logger.debug(f"✓ Validated skill '{skill_name}' (exact match)")

                    elif skill_lower in available_skills:
                        cache[skill_name] = available_skills[skill_lower]
                        logger.debug(
                            f"✓ Validated skill '{skill_name}' (case-insensitive match)"
                        )
                    else:

                        cache[skill_name] = None
                        logger.warning(
                            f"✗ Invalid skill '{skill_name}' - not found in available skills"
                        )

            except Exception as e:
                logger.error(f"Failed to validate skills: {e}")

                for skill_name in skills_to_validate:
                    cache[skill_name] = None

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
        if not filenames_to_remove:
            return rag_content

        modified = rag_content
        for filename in filenames_to_remove:

            pattern = re.compile(
                rf'<source[^>]*name="{re.escape(filename)}"[^>]*>.*?</source>\s*',
                re.DOTALL,
            )
            modified = pattern.sub("", modified)

        if PATTERN_EMPTY_CONTEXT.search(modified) or not PATTERN_SOURCE_TAGS.search(
            modified
        ):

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
        if not filenames_to_remove:
            return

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

                    start, end = 0, len(text)
                else:
                    new_content.append(block)
                    continue

                rag_content = text[start:end]
                modified_rag = self._remove_sources_from_rag(
                    rag_content, filenames_to_remove
                )

                if not modified_rag:

                    new_text = text[:start] + text[end:]
                    logger.debug(
                        f"📋 RAG: Removed entire RAG block (all sources matched)"
                    )
                else:

                    new_text = text[:start] + modified_rag + text[end:]
                    logger.debug(
                        f"📋 RAG: Kept partial RAG content (some sources remain)"
                    )

                new_text = new_text.strip()
                if new_text:
                    new_block = dict(block)
                    new_block["text"] = new_text
                    new_content.append(new_block)

                modified = True

            if modified:
                processed_messages[i]["content"] = new_content
                return

    def _extract_and_remove_memories(self, text: str) -> tuple[str, Optional[str]]:

        if "<memory_context>" not in text and "User Context:" not in text:
            return text.strip(), None

        extracted_parts: list[str] = []

        def _take_memory_context(match) -> str:
            content = match.group(1).strip()
            if content:
                extracted_parts.append(content)
            return ""

        cleaned_text = PATTERN_MEMORY_CONTEXT.sub(_take_memory_context, text)

        match = PATTERN_USER_CONTEXT.search(cleaned_text)
        if match:
            context_content = match.group(1).strip()
            if context_content:
                extracted_parts.append(f"User Context:\n{context_content}")

            cleaned_text = cleaned_text[: match.start()]

        extracted_context = "\n\n".join(extracted_parts) if extracted_parts else None
        return cleaned_text.strip(), extracted_context

    CONTAINER_LIFETIME_SECONDS = 29 * 24 * 3600

    def _container_signature(self, user: Optional[dict], container: str) -> str:
        secret = os.environ.get("WEBUI_SECRET_KEY", "").strip()
        user_id = str((user or {}).get("id") or "")
        if not (secret and user_id):
            return ""
        try:
            scope = self._api_key_scope(self._effective_api_key(user))
        except ValueError:
            return ""
        message = "\0".join(("anthropic-container", user_id, scope, container))
        return hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()

    def _container_marker_value(self, user: Optional[dict], container_id: str) -> str:
        container = f"{int(time.time()) + self.CONTAINER_LIFETIME_SECONDS}:{container_id}"
        signature = self._container_signature(user, container)
        return f"{signature}:{container}" if signature else ""

    def _own_container_id(self, user: Optional[dict], marker_value: str) -> Optional[str]:
        signature, _, container = marker_value.partition(":")
        expected = self._container_signature(user, container)
        if not expected or not hmac.compare_digest(signature.encode(), expected.encode()):
            return None
        valid_until, _, container_id = container.partition(":")
        return container_id if int(valid_until) > time.time() else None

    def _create_metadata_marker(self, id: str, value: str, messagenum: int = 0) -> str:

        encoded_value = quote(value, safe="")
        return f" [](anthropic:{messagenum}:{id}:{encoded_value}) "

    def _extract_metadata_marker_from_message(self, message) -> List[str]:
        metadata: List[str] = []
        if not isinstance(message, dict):
            return metadata
        if message.get("role") == "assistant":
            text = None
            content = message.get("content")
            if isinstance(content, list):

                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        block_text = block.get("text", "")
                        matches = self.METADATA_PATTERN.findall(block_text)
                        for match in matches:
                            metadata.append(match)

                        cleaned_text = self.METADATA_PATTERN.sub("", block_text)
                        block["text"] = cleaned_text
            elif isinstance(content, str):
                matches = self.METADATA_PATTERN.findall(content)
                for match in matches:
                    metadata.append(match)

                message["content"] = self.METADATA_PATTERN.sub("", content)
        return metadata

    @staticmethod
    def _encode_block_payload(payload: Any) -> str:
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        return base64.b64encode(raw.encode("utf-8")).decode("ascii")

    @staticmethod
    def _decode_block_payload(payload_b64: str) -> Optional[Any]:
        try:
            block = json.loads(base64.b64decode(payload_b64).decode("utf-8"))
            return without_file_refs(block) if _is_result_block(block) else block
        except Exception:
            return None

    @staticmethod
    def _block_visibility_key(name: str) -> str:
        key = name[: -len("_tool_result")] if name.endswith("_tool_result") else name
        if key.startswith("tool_search"):
            return "tool_search"

        if key.endswith("code_execution"):
            return "code_execution"
        return key

    def _is_block_hidden(self, name: str) -> bool:
        if SLIM_OUTPUT.get():
            return True
        hidden = HIDDEN_BLOCKS.get()
        if not hidden:
            return False
        return self._block_visibility_key(name) in hidden

    @staticmethod
    def _parse_hidden_blocks(raw: Any) -> frozenset:
        if isinstance(raw, str):
            raw = raw.split(",")
        if not raw:
            return frozenset()
        return frozenset(str(part).strip() for part in raw if str(part).strip())

    def _format_hidden_block(self, payloads: list, label_id: str = "") -> str:
        if SLIM_OUTPUT.get():

            return ""
        suffix = f"-{re.sub(r'[^A-Za-z0-9_]', '', label_id)}" if label_id else ""
        return f"\n\n[anthropic-hidden{suffix}]: #{self._encode_block_payload(payloads)}\n"

    @staticmethod
    def _stringify_terminal_result(result: Any) -> str:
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
        try:
            run_cmd = __tools__.get("run_command", {}).get("callable")
            if not run_cmd:
                return "Error: run_command callable is not available."
            if tool_input.get("restart"):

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

        if not isinstance(data, dict) or "id" not in data:
            return self._stringify_terminal_result(raw)
        status = data.get("status")
        if status and status != "running":
            return self._format_bash_process_result(data)
        if data.get("note"):

            return self._format_bash_process_result(data)

        process_id = data["id"]
        poll_cb = __tools__.get("get_process_status", {}).get("callable")
        if not poll_cb:

            return self._stringify_terminal_result(raw)

        delay = 0.25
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

                if use_wait:
                    use_wait = False
                    continue
                poll_raw = await poll_cb(process_id=process_id)
            poll_data = self._parse_terminal_payload(poll_raw)
            if not isinstance(poll_data, dict):
                last_status = {"id": process_id, "status": "unknown"}
                break
            if "status" not in poll_data and "output" not in poll_data:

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
        mode, event_call = TOOL_APPROVAL.get()
        if mode not in ("ask", "auto") or event_call is None:
            return True, None

        if mode == "auto" and tool_call_data.get("approval_required") is False:
            return True, None

        name = tool_call_data.get("name", "tool")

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

                        "tool_call": {
                            "id": tool_call_data.get("id"),
                            "name": name,
                            "arguments": shown or {},
                        },
                    },
                }
            )
        except Exception as e:

            logger.warning("Tool approval prompt failed for '%s': %s", name, e)
            answer = False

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
        name, args, tool = tool_call_data.get("resolved") or ("", {}, {})
        tool_id = tool.get("tool_id")
        if timeout_s is None and tool_id in OWUI_WAITING_TOOL_IDS:
            timeout_s = float("inf")
        if timeout_s is None:
            timeout_s = getattr(self.valves, "TOOL_CALL_TIMEOUT", self.TOOL_CALL_TIMEOUT)
            timeout_s = max(timeout_s, _machine_wait_limit(name, args, tool))

        approved, denial = True, None
        if ask and tool_id != "builtin:ask_user":
            approved, denial = await self._await_tool_approval(tool_call_data)
        if not approved:
            if hasattr(awaitable, "close"):
                awaitable.close()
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
        name, args, tool = resolved
        tool_type = (tool or {}).get("type") or "pipe"
        result, images, on_machine_event = raw, [], None
        if tool_type == "terminal" and isinstance(raw, tuple):
            try:
                from open_webui.utils.middleware import build_machine_file_tool_result, machine_event_handler

                result = build_machine_file_tool_result(name, args, raw, tool, metadata) or raw
                on_machine_event = machine_event_handler
            except ImportError:
                pass
        elif tool_type == "mcp" and isinstance(raw, list):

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
        try:
            command = tool_input.get("command", "")
            path = tool_input.get("path", "")
            run_cmd = __tools__.get("run_command", {}).get("callable")

            if command == "view":

                if not run_cmd:
                    return "Error: run_command callable required for `view`."
                view_range = tool_input.get("view_range")

                safe_path = path.replace("'", "'\\''")
                if view_range and isinstance(view_range, list) and len(view_range) == 2:
                    start, end = view_range
                    if end == -1:
                        shell = f"sed -n '{int(start)},$p' '{safe_path}' | nl -ba -s': ' -w1"
                    else:
                        shell = f"sed -n '{int(start)},{int(end)}p' '{safe_path}' | nl -ba -s': ' -v{int(start)} -w1"
                else:

                    shell = (
                        f"if [ -d '{safe_path}' ]; then ls -la '{safe_path}'; "
                        f"else cat -n '{safe_path}'; fi"
                    )
                text = await self._run_terminal_command(__tools__, shell)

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

                if not run_cmd:
                    return "Error: run_command callable required for `insert`."
                insert_line = int(tool_input.get("insert_line", 0))
                insert_text = tool_input.get("insert_text", "")
                payload = json.dumps({
                    "path": path,
                    "line": insert_line,
                    "text": insert_text,
                }, ensure_ascii=False)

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

            blocks = [payload] + ([result_payload_dict] if result_payload_dict else [])
            return self._format_hidden_block(blocks, tool_use_id)

        if result_payload_dict is not None:
            result_payload_b64 = self._encode_block_payload(result_payload_dict)

            result_attrs = (
                f' data-result-kind="{html.escape(result_block_type)}"'
                f' data-result-payload-b64="{result_payload_b64}"'
            )
            summary_text = result_summary or default_summary
            body_src = result_display_body or display_body
        else:
            summary_text = default_summary
            body_src = display_body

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
        payload = {
            "type": block_type,
            "tool_use_id": tool_use_id,
            "content": content_payload,
        }
        if self._is_block_hidden(block_type):
            return self._format_hidden_block([payload], tool_use_id)
        payload_b64 = self._encode_block_payload(payload)
        summary = summary_text or block_type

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
        if SLIM_OUTPUT.get():

            return ""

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
        if SLIM_OUTPUT.get():

            return ""

        escaped_args = (
            html.escape(json.dumps(tool_input, ensure_ascii=False))
            if tool_input
            else ""
        )

        done_str = "true" if done else "false"
        summary = "Tool Executed" if done else "Executing..."
        error_attr = ' error="true"' if is_error and done else ""

        if done:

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
        if self._is_block_hidden("code_execution"):

            return ""

        done_str = "true" if done else "false"
        summary = "Analyzed" if done else "Analyzing…"

        display = f"```{language}\n{code}\n```" if code else ""

        output_data = {}
        if stdout:
            output_data["stdout"] = stdout
        if stderr:
            output_data["stderr"] = stderr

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

        attrs = f'type="code_interpreter" done="{done_str}"'
        if duration is not None and done:
            attrs += f' duration="{duration:.1f}"'
        if output_data:
            output_json = json.dumps(output_data, ensure_ascii=False)
            attrs += f' output="{html.escape(output_json)}"'

        return f"<details {attrs}>\n<summary>{summary}</summary>\n{display}\n</details>\n"

    @staticmethod
    def _try_parse_partial_json(buffer: str):
        if not buffer or not buffer.strip():
            return None

        for suffix in ("", "}", '"}', '"}}', "]}"):
            try:
                return json.loads(buffer + suffix)
            except (json.JSONDecodeError, ValueError):
                continue
        return None

    NEWEST_ALIASES = {
        f"claude-{family}-newest": family for family in ("opus", "sonnet", "haiku", "fable")
    }

    @staticmethod
    def _newest_of(family: str, model_ids) -> Optional[str]:

        pattern = re.compile(rf"claude-{family}-(\d{{1,2}})(?:-(\d{{1,2}}))?(?:-(\d{{8}}))?")
        found = [(match, i) for i in model_ids if (match := pattern.fullmatch(i))]
        if not found:
            return None
        return max(found, key=lambda e: (int(e[0][1]), int(e[0][2] or 0), e[0][3] or ""))[1]

    async def _ensure_model_capabilities(self) -> None:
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

            "supports_web_search_tool": _sup(getattr(server_tools, "web_search", None)) if server_tools else True,
            "supports_code_execution_tool": _sup(getattr(server_tools, "code_execution", None)) if server_tools else True,

            "supports_memory": True,

            "supports_dynamic_filtering": False,
            "supports_fast_mode": False,
            "thinking_on_by_default": False,

            "supports_forced_tool_choice": True,

            "supports_refusal_fallback": True,
        }

        if (
            thinking_types
            and _sup(getattr(thinking_types, "between_tools", None))
            and not _sup(getattr(thinking_types, "disabled", None))
        ):
            info["thinking_off_type"] = "between_tools"

        model_id = model.id if hasattr(model, "id") else ""
        overrides = cls.MODEL_CAPABILITY_OVERRIDES.get(model_id, {})
        info.update(overrides)

        return info

    @staticmethod
    def _normalize_model_name(model_name: str) -> str:
        return re.sub(r"-\d{8}$", "", model_name)

    @classmethod
    def get_model_info(cls, model_name: str) -> dict:
        if model_name in cls._api_capabilities_cache:
            return cls._api_capabilities_cache[model_name]

        normalized = cls._normalize_model_name(model_name)
        if normalized != model_name and normalized in cls._api_capabilities_cache:
            return cls._api_capabilities_cache[normalized]

        info = {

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
        return ModelPricing(getattr(self.valves, "MODEL_PRICING_OVERRIDES", "") or "")

    def _model_cache_signature(self) -> str:
        parts = [
            (self.valves.ANTHROPIC_API_KEY or "").strip(),
            (self.valves.ANTHROPIC_BASE_URL or "").strip(),
            (getattr(self.valves, "ANTHROPIC_WORKSPACE_ID", "") or "").strip(),
            (getattr(self.valves, "ENABLED_MODELS", "") or "").strip(),
        ]
        return hashlib.sha1("\x1f".join(parts).encode("utf-8")).hexdigest()

    def _model_filter_allows(self, model_id: str) -> bool:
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

        enabled_raw = getattr(self.valves, "ENABLED_MODELS", "") or ""
        if enabled_raw.strip():
            enabled_list = [m.strip() for m in enabled_raw.split(",") if m.strip()]
            return [
                self._build_openwebui_model_entry(name, self.get_model_info(name))
                for name in enabled_list
            ]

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

                info = self._parse_api_capabilities(m)
                info["_display_name"] = display_name
                new_cache[name] = info

                entry = self._build_openwebui_model_entry(name, info, display_name)
                models.append(entry)

            if not models:
                logger.warning("Model listing returned no models; using static fallback")
                return self._static_fallback_models()

            Pipe._api_capabilities_cache = new_cache
            Pipe._api_capabilities_cache_ts = time.time()
            Pipe._api_capabilities_cache_sig = cache_sig
            logger.info(f"Cached capabilities for {len(new_cache)} models from API")
            return models
        except Exception as e:
            logging.warning(
                f"Could not fetch models from SDK/API: {e}"
            )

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

            return models

    @staticmethod
    def _build_openwebui_model_entry(
        name: str, info: dict, display_name: str = ""
    ) -> dict:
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

        api_key = decrypt_valve_secret(api_key)
        base_url = self.valves.ANTHROPIC_BASE_URL.strip() or None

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
        return [
            self._build_openwebui_model_entry(name, self.get_model_info(name))
            for name in self.MODEL_CAPABILITY_OVERRIDES
        ]

    async def pipes(self) -> List[dict]:
        return await self.get_anthropic_models()

    MEMORY_REVIEW_TASK = "memory_review"

    TASK_MAX_TOKENS_CAP = 8192

    TASK_THINKING_HEADROOM = 2048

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
        try:

            actual_model_name = self._resolve_task_model(body, task)
            messages = body.get("messages", [])
            model_info = self.get_model_info(actual_model_name)

            max_tokens = body.get("max_tokens") or model_info.get("max_tokens", 4096)
            always_thinks = model_info.get("thinking_always_on") or model_info.get("thinking_cannot_be_off")
            can_turn_off = model_info.get("thinking_on_by_default")
            if always_thinks or can_turn_off:
                max_tokens += self.TASK_THINKING_HEADROOM

            task_payload = {
                "model": actual_model_name,

                "max_tokens": min(max_tokens, self.TASK_MAX_TOKENS_CAP),
                "messages": self._process_messages_for_task(messages),
                "stream": False,
            }

            if can_turn_off:
                task_payload["thinking"] = {"type": model_info.get("thinking_off_type", "disabled")}

            response_schema = (
                self.TASK_RESPONSE_SCHEMAS.get(task) if isinstance(task, str) else None
            )
            if response_schema is None:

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

            api_key = self.valves.ANTHROPIC_API_KEY
            client = self._build_anthropic_client(api_key)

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

                if response.stop_reason == "schema_enforcement_failed" and attempts:
                    logger.warning(f"Task {task}: schema_enforcement_failed, retrying without the schema")
                    continue
                break
            if response.stop_reason == "max_tokens":
                logger.warning(
                    f"Task {task}: answer cut off at max_tokens={task_payload['max_tokens']}"
                )

            text_parts = []
            for content_block in response.content:
                if content_block.type == "text":
                    text_parts.append(content_block.text)

            if "format" in task_payload.get("output_config", {}):
                text_parts = text_parts[-1:]

            result = "".join(text_parts).strip()

            logger.debug(f"Task response: {len(result)}c")

            return result

        except Exception as e:

            logger.warning(f"Task model error ({task}): {e}")
            return ""

    def _process_messages_for_task(self, messages: List[dict]) -> List[dict]:
        processed = []
        for msg in messages:
            role = msg.get("role")
            if role == "system":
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

            text = self._sanitize_task_text(text)

            if not text:
                continue

            if processed and processed[-1]["role"] == role:
                processed[-1]["content"] = f"{processed[-1]['content']}\n\n{text}"
            else:
                processed.append({"role": role, "content": text})

        return processed

    def _resolve_task_model(self, body: dict, task: Optional[str]) -> str:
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
        if not text or ("<" not in text and "[" not in text):
            return text

        cleaned = PATTERN_ANY_DETAILS.sub("\n", text)
        cleaned = PATTERN_HIDDEN_BLOCK.sub("", cleaned)
        cleaned = PATTERN_INLINE_METADATA_MARKER.sub(" ", cleaned)
        cleaned = PATTERN_TRAILING_SPACES.sub("", cleaned)
        return PATTERN_EXCESS_BLANK_LINES.sub("\n\n", cleaned).strip()

    @classmethod
    def _extract_task_system(cls, messages: List[dict]) -> str:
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

    _URL_BLOCKED_CODES = ("organization_url_fetch_disabled", "organization_media_urls_disabled")
    _URL_BLOCKED_MESSAGE = (
        "Image and document URLs are blocked for this Anthropic organization. "
        "Upload the file to the chat instead of linking it."
    )

    @classmethod
    def _refusal_message(cls, stop_details: Any) -> str:
        category = getattr(stop_details, "category", None)
        explanation = getattr(stop_details, "explanation", None)
        logger.info(f"🚫 Refusal: category={category!r} explanation={len(explanation or '')}c")
        message = f"⚠️ Request declined by Claude ({cls._REFUSAL_LABELS.get(category, 'content policy')})."
        return f"{message}\n\n_{explanation}_" if explanation else message

    @staticmethod
    def _without_thinking(messages: list) -> list:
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

        message = getattr(event, "message", None)
        if not message:
            return stream_output_tokens

        request_id = getattr(message, "id", None)
        logger.debug(f" Message started with ID: {request_id}")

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

            total_usage["cache_creation_input_tokens"] += cache_creation_input_tokens
            total_usage["cache_read_input_tokens"] += cache_read_input_tokens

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

        total_usage["_ctx_input"] = (
            input_tokens + cache_creation_input_tokens + cache_read_input_tokens
        )
        total_usage["_ctx_output"] = current_output_tokens

        total_usage["total_tokens"] = (
            total_usage.get("input_tokens", 0) + total_usage.get("output_tokens", 0)
        )
        logger.debug(f" Accumulated usage: {total_usage}")

        return stream_output_tokens

    @staticmethod
    def _public_usage(total_usage: dict[str, int]) -> dict[str, int]:

        public = {k: v for k, v in total_usage.items() if not k.startswith("_")}
        public["prompt_tokens"] = total_usage.get("_ctx_input", 0)
        public["completion_tokens"] = total_usage.get("_ctx_output", 0)
        return public

    @staticmethod
    async def _wait_before_retry(attempt: int) -> None:
        await asyncio.sleep(min(2 ** (attempt - 1), 10) * random.uniform(0.8, 1.2))

    async def _handle_stream_exception(
        self,
        exc: Exception,
        *,
        retry_attempts: int,
        request_ctx: PipeRequestContext,
    ) -> tuple[bool, int, str]:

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

        return conversation_ended, has_pending_tool_calls, tool_calls

    async def handle_errors(
        self,
        exception,
        __event_emitter__: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ):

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

        if isinstance(exception, APIStatusError) and hasattr(exception, "response"):
            try:
                request_id = exception.response.headers.get("request-id")
                if request_id:
                    logger.info(f"Request ID: %s", request_id)
            except Exception:
                pass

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
        try:
            logger.debug(
                f" Processing citation event type: {getattr(event, 'type', 'unknown')}"
            )

            delta = getattr(event, "delta", None)
            citation = None

            if delta and hasattr(delta, "citation"):
                citation = delta.citation
            elif hasattr(event, "citation"):

                citation = event.citation

            if not citation:
                logger.debug(f"No citation data found in event")
                return

            logger.debug(f" Citation data found: {getattr(citation, 'type', None) or (citation.get('type') if isinstance(citation, dict) else '?')}")

            citation_type = getattr(citation, "type", "")
            if citation_type != "web_search_result_location":
                logger.debug(f" Skipping non-web-search citation type: {citation_type}")
                return

            url = getattr(citation, "url", "")
            title = getattr(citation, "title", "Unknown Source")
            cited_text = getattr(citation, "cited_text", "")

            metadata = {
                "source": f"{url}#{citation_counter}",
                "date_accessed": datetime.now().isoformat(),
                "name": f"[{citation_counter}]",
            }

            source_data = {
                "source": {
                    "name": title,
                    "url": url,
                    "id": f"{citation_counter}",
                },
                "document": [cited_text],
                "metadata": [metadata],
            }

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
        if __event_emitter__ is None:
            return
        try:
            await __event_emitter__(event)
        except Exception as e:
            logger.warning(f"Event emitter failed: {e}")

    def _convert_sdk_message_to_api_blocks(self, message) -> list:
        blocks = []
        for block in message.content:
            block_dict = self._api_block(block)
            if block_dict is not None:
                blocks.append(block_dict)
        return open_calls_last(blocks)

    def _api_block(self, block) -> Optional[dict]:
        block_dict = block.model_dump(exclude_none=True)
        block_type = block_dict.get("type", "")

        if block_type in self._SKIP_BLOCK_TYPES:
            return None

        if block_type == "compaction":
            content = block_dict.get("content", "")
            return {"type": "compaction", "content": content} if content else None

        sanitize_keys = self._SANITIZE_BLOCK_KEYS.get(block_type)
        if sanitize_keys is not None:
            return {k: v for k, v in block_dict.items() if k in sanitize_keys}

        if block_type == "text":
            block_dict.pop("citations", None)
            return block_dict

        caller = block_dict.get("caller")
        if isinstance(caller, dict) and caller.get("type") == "direct":
            block_dict.pop("caller", None)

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
                if delta is not None:
                    yield SimpleNamespace(type="content_block_delta", index=index, delta=delta)
                yield SimpleNamespace(type="content_block_stop", index=index, content_block=block)
            if blocks and getattr(message, "stop_reason", None):
                pending_stop = SimpleNamespace(type="message_delta", usage=None, delta=SimpleNamespace(
                    stop_reason=message.stop_reason, container=getattr(message, "container", None),
                    stop_details=getattr(message, "stop_details", None)))
        if pending_stop:
            yield pending_stop

    async def _item_events(self, items: Any, run: Any):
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

                self.logger.exception("Pipe run failed while streaming items")
                result, failed = None, "error"
                items.note(f"\n\nError: {e}")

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
        __owui_model__ = __owui_model__ or body.get("model")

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

        handler_registry = HandlerRegistry(default_handlers())

        is_internal = False

        run_id = request_ctx.run_id
        logger.info(
            "[RUN %s] pipe() start chat_id=%s message_id=%s session_id=%s",
            run_id,
            (__metadata__ or {}).get("chat_id"),
            (__metadata__ or {}).get("message_id"),
            (__metadata__ or {}).get("session_id"),
        )

        try:

            if logger.isEnabledFor(logging.DEBUG):

                logger.debug(f"OpenWebUI version: {OPENWEBUI_VERSION}")
                logger.debug(f"Valves: {self.valves.model_dump(exclude={'ANTHROPIC_API_KEY'})}")
                user_valves = __user__.get("valves")
                if user_valves and hasattr(user_valves, "model_dump"):
                    logger.debug(f"UserValves: {user_valves.model_dump(exclude={'ANTHROPIC_API_KEY'})}")

            user_valves = __user__.get("valves")
            user_api_key = getattr(user_valves, "ANTHROPIC_API_KEY", "") if user_valves else ""
            api_key = user_api_key.strip() if user_api_key and user_api_key.strip() else self.valves.ANTHROPIC_API_KEY

            resolved_api_key = decrypt_valve_secret(api_key).strip()
            if not resolved_api_key or resolved_api_key == "Your API Key Here":
                error_msg = "Error: No API key configured. Set it in admin Valves or your personal UserValves."
                logger.error(f"{error_msg}")
                await status.complete("No API Key Set!")
                return error_msg

            HIDDEN_BLOCKS.set(
                self._parse_hidden_blocks(getattr(user_valves, "HIDE_BLOCKS", None))
            )

            TOOL_APPROVAL.set(
                (
                    (__metadata__ or {}).get("params", {}).get("tool_approval_mode", "full"),
                    __event_call__,
                )
            )

            is_internal = bool(
                __request__ is not None
                and getattr(getattr(__request__, "state", None), "internal", False) is True
            )
            SLIM_OUTPUT.set(is_internal)
            if is_internal:
                logger.debug("Internal (sub-agent) run: emitting slim prose output")

            if __task__:
                return await self._run_task_model_request(body, task=__task__)

            if inspect.isawaitable(__tools__):
                __tools__ = await __tools__

            builtin_tools = {}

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

            if __tools__ and MODELS_AVAILABLE and _owui_version_below((0, 10, 0)):
                openwebui_model_id = (__metadata__ or {}).get("model_id") or __owui_model__
                try:
                    model = Models.get_model_by_id(openwebui_model_id) if openwebui_model_id else None
                    if inspect.isawaitable(model):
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

            if __metadata__ is not None:
                __metadata__.setdefault("params", {})["reasoning_tags"] = False

            if (
                __metadata__
                and __metadata__.get("deferred_tools")
                and self._native_tool_search_active(body["model"].split("/")[-1], __user__)
            ):
                for msg in body.get("messages", []):
                    if msg.get("role") == "system" and isinstance(msg.get("content"), str):
                        msg["content"] = OWUI_TOOL_MANIFEST_RE.sub("", msg["content"])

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

                        msg["content"] = (
                            msg["content"]
                            .replace("\n" + CODE_INTERPRETER_PYODIDE_PROMPT, "")
                            .replace(CODE_INTERPRETER_PYODIDE_PROMPT, "")
                        )

            payload, headers, new_marker_metadata, api_tool_names = await self._create_payload(
                body, __metadata__, __user__, __tools__, __event_emitter__, __files__
            )

            api_key = headers.get("x-api-key", self.valves.ANTHROPIC_API_KEY)

            if user_api_key and user_api_key.strip():
                api_key = user_api_key.strip()
                logger.debug("Using user-provided API key from UserValves")
            request_timeout = self.valves.REQUEST_TIMEOUT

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

            cache_diagnostics_records: list[dict[str, Any]] = []
            cache_diagnostics_chat_id: Optional[str] = (
                __metadata__.get("chat_id") if __metadata__ else None
            )

            max_function_calls = self.valves.MAX_TOOL_CALLS

            sdk_final_message = None

            tool_use_state = request_ctx.state.tool_use
            has_pending_tool_calls = False
            tool_calls = []

            server_tool_state = request_ctx.state.server_tool

            payload_tools = payload.get("tools", [])
            has_explicit_code_execution = any(
                t.get("name") == "code_execution" for t in payload_tools
            )
            server_tool_state.has_explicit_code_execution = has_explicit_code_execution

            text_state = request_ctx.state.text

            conversation_ended = False
            retry_attempts = 0
            current_function_calls = 0

            await status.waiting()

            tool_loop_iteration = 0

            items_base = len(payload_for_stream["messages"])
            message_thread = MessageThread()
            if not getattr(self.valves, "ENABLE_MESSAGE_THREADS", False):
                message_thread.disable()

            attempt_text = ""
            attempt_passthrough = 0

            async def discard_attempt() -> None:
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

                stream_output_tokens = 0
                stream_web_search_requests = 0

                try:
                    stream_event_counts = {}

                    self._apply_cache_control(
                        payload_for_stream,
                        is_tool_loop=(tool_loop_iteration > 1),
                        iteration=tool_loop_iteration,
                    )

                    _diff_chat_id = __metadata__.get("chat_id") if __metadata__ else None
                    self._log_message_hash_diff(_diff_chat_id, payload_for_stream)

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

                                stream_output_tokens = self._handle_message_start_usage(
                                    event,
                                    include_usage=include_usage,
                                    total_usage=total_usage if include_usage else None,
                                    stream_output_tokens=stream_output_tokens,
                                )
                                if getattr(self.valves, "ENABLE_CACHE_DIAGNOSTICS", False):
                                    msg = getattr(event, "message", None)
                                    msg_id = getattr(msg, "id", None) if msg else None

                                    http_request_id = None
                                    try:
                                        http_request_id = stream.response.headers.get("request-id")
                                    except Exception:
                                        pass

                                    diag_obj = getattr(msg, "diagnostics", None) if msg else None
                                    if diag_obj is None and isinstance(msg, dict):
                                        diag_obj = msg.get("diagnostics")
                                    diag_dump = self._dump_sdk_obj(diag_obj) if diag_obj else None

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

                            elif event_type == "content_block_start":
                                content_block = getattr(event, "content_block", None)
                                content_type = getattr(content_block, "type", None)
                                if not content_block:
                                    continue

                                await handler_registry.handle_start(event, request_ctx)

                            elif event_type == "content_block_delta":
                                await handler_registry.handle_delta(event, request_ctx)

                            elif event_type == "content_block_stop":
                                await handler_registry.handle_stop(event, request_ctx)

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

                                        total_usage["_ctx_output"] = current_output_tokens

                                        total_usage["total_tokens"] = (
                                            total_usage.get("input_tokens", 0)
                                            + total_usage.get("output_tokens", 0)
                                        )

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
                                        if isinstance(current_container_id, dict):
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

                                    if text_state.chunk:
                                        if not text_state.chunk.endswith("\n"):
                                            text_state.chunk += "\n"
                                        await emit_message_delta(text_state.chunk)
                                        text_state.chunk = ""
                                        text_state.chunk_count = 0

                                    if tool_use_state.api_passthrough and not tool_use_state.running_tasks:
                                        logger.info(
                                            "🔄 API tool passthrough complete — skipping tool loop"
                                        )
                                        conversation_ended = True
                                        break

                                    if tool_use_state.running_tasks:
                                        logger.debug(
                                            f"⏳ Waiting for %d tool tasks to complete...",
                                            len(tool_use_state.running_tasks),
                                        )

                                        try:
                                            completed_results = 0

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

                                                tool_result_embeds = []
                                                tool_result_files = []
                                                tool_result_images = []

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

                                                if tool_result_files and __event_emitter__:
                                                    await __event_emitter__(
                                                        {
                                                            "type": "files",
                                                            "data": {"files": tool_result_files},
                                                        }
                                                    )

                                                is_error = isinstance(
                                                    tool_result, str
                                                ) and (
                                                    tool_result.startswith("Error:")
                                                    or tool_result.startswith("Error executing tool")
                                                )

                                                if isinstance(tool_result, str):
                                                    result_str = tool_result
                                                else:
                                                    try:
                                                        result_str = json.dumps(tool_result, ensure_ascii=False)
                                                    except (TypeError, ValueError):
                                                        result_str = str(tool_result)

                                                result_str = self._canonical_tool_result_text(result_str)
                                                shown_result = result_str

                                                if (
                                                    completed_results == len(tool_use_state.running_tasks)
                                                    and tool_use_id not in tool_use_state.programmatic_ids
                                                ):
                                                    limit_note = self._tool_limit_note(
                                                        current_function_calls + completed_results, max_function_calls
                                                    )
                                                    if limit_note:
                                                        result_str = f"{result_str}\n\n{limit_note}" if result_str else limit_note

                                                result_content = self._convert_tool_result_content(result_str, __user__)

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

                                                    server_tool_state.tool_calls_info.append({
                                                        "name": tool_name,
                                                        "input": tool_input,
                                                        "result": result_str,
                                                        "is_error": is_error,
                                                    })
                                                else:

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

                                    tool_use_state.reset_for_iteration()
                                    has_pending_tool_calls = True
                                elif stop_reason == "max_tokens":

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

                                    conversation_ended = True
                                elif stop_reason == "end_turn":
                                    conversation_ended = True
                                elif stop_reason == "pause_turn":

                                    has_pending_tool_calls = True

                                    await status.activity("⏳ Long-running turn paused, continuing...")
                                elif stop_reason == "refusal":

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

                                    has_pending_tool_calls = True
                                    logger.info("Compaction stop_reason — will auto-continue")
                                elif stop_reason == "schema_enforcement_failed":

                                    logger.warning("stop_reason schema_enforcement_failed: answer discarded")
                                    await discard_attempt()
                                    await request_ctx.note(self._SCHEMA_FAILED_NOTE)
                                    conversation_ended = True
                                elif stop_reason:

                                    logger.warning(f"Unknown stop_reason '{stop_reason}', ending the turn")
                                    tool_use_state.cancel_running()
                                    conversation_ended = True

                            elif event_type == "message_stop":
                                pass

                            elif event_type == "message_error":
                                error = getattr(event, "error", None)
                                if error:

                                    error_details = f"Stream Error: {getattr(error, 'message', str(error))}"
                                    if hasattr(error, "type"):
                                        error_details = f"Stream Error ({error.type}): {getattr(error, 'message', str(error))}"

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

                        sdk_final_message = stream.current_message_snapshot
                    message_thread.responded(sdk_final_message)
                    if request_ctx.items is not None:
                        request_ctx.items.end_response()

                    logger.debug(f"📊 Stream events: {stream_event_counts}")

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

                    if has_pending_tool_calls and tool_calls:

                        tool_names = [tc.get("name", tc.get("tool_use_id", "?")) for tc in tool_calls]
                        sdk_block_types = [getattr(b, "type", "?") for b in sdk_final_message.content] if sdk_final_message else []
                        logger.info(
                            f"🔧 Tool loop iter {tool_loop_iteration} complete | "
                            f"{len(tool_calls)} tool results: {tool_names} | "
                            f"SDK blocks: {sdk_block_types}"
                        )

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

                        if sdk_final_message:
                            assistant_content = self._convert_sdk_message_to_api_blocks(sdk_final_message)
                            logger.debug(
                                f"Built assistant_content from SDK message: "
                                f"{[b.get('type') for b in assistant_content]}"
                            )
                        else:

                            assistant_content = []
                            final_message_snapshot = final_text()
                            if final_message_snapshot.strip():
                                assistant_content.append({"type": "text", "text": final_message_snapshot})
                            logger.warning("No SDK message available, using text fallback")

                        if assistant_content:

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

                        user_content = tool_calls.copy()
                        if user_content:

                            payload_for_stream["messages"].append(
                                {"role": "user", "content": user_content}
                            )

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

                        if request_ctx.items is not None:
                            for missing_id in request_ctx.items.open_client_calls():
                                missing = "Error: tool execution failed - no result was produced"
                                request_ctx.items.tool_result(
                                    missing_id,
                                    {"type": "tool_result", "tool_use_id": missing_id, "content": missing, "is_error": True},
                                    missing,
                                )

                            payload_for_stream["messages"][items_base:] = rebuild_run(
                                owui_messages(request_ctx.items.items)
                            )

                        if not assistant_content and not user_content:
                            logger.debug(
                                f"🔧 No valid content to add, ending conversation"
                            )
                            break

                        remaining = max_function_calls - current_function_calls
                        if remaining <= 0:

                            break
                        elif remaining == 1:

                            await status.activity(
                                f"⚠️ Final tool call available ({current_function_calls}/{max_function_calls} used)"
                            )
                            await asyncio.sleep(0.05)
                        elif remaining <= 5:

                            await status.activity(
                                f"⚠️ {remaining} tool call(s) remaining ({current_function_calls}/{max_function_calls} used)"
                            )
                            await asyncio.sleep(0.05)

                        has_pending_tool_calls = False
                        tool_calls = []
                        sdk_final_message = None
                        current_tool_choice = payload_for_stream.get("tool_choice")
                        if (
                            isinstance(current_tool_choice, dict)
                            and current_tool_choice.get("type") in {"tool", "any"}
                        ):
                            payload_for_stream.pop("tool_choice", None)
                            logger.debug("Cleared forced tool_choice after tool loop iteration")
                        text_state.reset_for_iteration()
                        continue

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

                        if (payload_for_stream.get("tool_choice") or {}).get("type") in ("tool", "any"):
                            payload_for_stream.pop("tool_choice")
                        text_state.reset_for_iteration()
                        continue

                    if not conversation_ended:
                        retry_attempts += 1
                        if retry_attempts <= self.valves.MAX_RETRIES:

                            sdk_block_types = (
                                [getattr(b, "type", "?") for b in getattr(sdk_final_message, "content", [])]
                                if sdk_final_message else []
                            )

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

                except Exception as e:

                    if message_thread.threaded and isinstance(e, (BadRequestError, NotFoundError)):
                        logger.warning(f"[THREAD] threaded request rejected, sending the full conversation: {e}")
                        message_thread.disable()
                        await discard_attempt()
                        continue

                    if isinstance(e, BadRequestError) and "bound to a different conversation" in str(e):
                        _thinking_cfg = payload_for_stream.get("thinking")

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

        final_status = "✅ Response Complete"
        if total_usage and __owui_model__ != body.get("model"):
            total_usage["model"] = body["model"].split("/")[-1]

        if include_usage and total_usage and getattr(__user__["valves"], "SHOW_COST", True):
            cost_breakdown = self._model_pricing().breakdown(body["model"].split("/")[-1], total_usage)
            if cost_breakdown is not None:
                total_usage["cost_usd"] = round(sum(cost_breakdown.values()), 6)
                total_usage["cost_breakdown_usd"] = cost_breakdown

        show_token_setting = __user__["valves"].SHOW_TOKEN_COUNT

        shows_usage = bool(include_usage and show_token_setting != "Off" and total_usage and not is_internal)
        if shows_usage:
            def format_num(n: int) -> str:
                if n >= 1_000_000:
                    return f"{n/1_000_000:.1f}M"
                if n >= 1_000:
                    return f"{n/1_000:.1f}K"
                return str(n)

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

            calls = total_usage.get("_calls", 1)
            if calls > 1:
                final_status += f" · {calls} calls"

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

                if billed_input:
                    final_status += f" | ⚡ {cache_read / billed_input * 100:.0f}% cached"

            if "cost_usd" in total_usage:
                final_status += f" | 💵 ≈{ModelPricing.format_usd(total_usage['cost_usd'])}"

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

                if last_id:
                    try:
                        if not isinstance(new_marker_metadata, list):
                            new_marker_metadata = list(new_marker_metadata or [])
                        new_marker_metadata.append(
                            self._create_metadata_marker("cachediag", last_id)
                        )
                    except Exception as _e:
                        logger.debug(f"[CACHE-DIAG] could not persist id marker: {_e}")

                visible = next(
                    (rec for rec in cache_diagnostics_records if rec.get("diagnostics")),
                    cache_diagnostics_records[0] if cache_diagnostics_records else None,
                )
                if visible:
                    import json as _json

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

        if new_marker_metadata and not is_internal:
            marker_text = "".join(new_marker_metadata) if isinstance(new_marker_metadata, list) else str(new_marker_metadata)
            if marker_text and request_ctx.items is not None:
                await request_ctx.note(marker_text)
            elif marker_text:
                final_message.append(marker_text)
                logger.debug("Persisted %d metadata marker char(s)", len(marker_text))

        consolidated = final_text()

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

        done_data: dict = {"choices": [{"finish_reason": "stop", "delta": {"content": ""}}], "done": True}
        if include_usage and total_usage:
            done_data["usage"] = self._public_usage(total_usage)
        await emit_event_local({"type": "chat:completion", "data": done_data})

        if request_ctx.items is not None:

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

    async def _create_payload(
        self,
        body: Dict,
        __metadata__: dict[str, Any],
        __user__: Dict[str, Any],
        __tools__: Optional[Dict[str, Dict[str, Any]]],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        __files__: Optional[List[Dict[str, Any]]] = None,
    ) -> tuple[dict, dict, List[str]]:
        return await create_request_payload(
            self, body, __metadata__, __user__, __tools__, __event_emitter__, __files__
        )

    _SANITIZE_BLOCK_KEYS = {
        "thinking": {"type", "thinking", "signature"},
        "redacted_thinking": {"type", "data"},
    }

    _SKIP_BLOCK_TYPES = frozenset({"context_cleared"})

    METADATA_PATTERN = re.compile(r"\[\]\(anthropic:([^)]+)\)")
