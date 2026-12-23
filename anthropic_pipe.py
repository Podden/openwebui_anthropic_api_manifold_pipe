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
"""
_FX='content_block_stop'
_FW='content_block_delta'
_FV='content_block_start'
_FU='message_start'
_FT='message_stop'
_FS='date_accessed'
_FR='request-id'
_FQ='. This is not the context window — raise max_tokens for this model.'
_FP='\n\n⚠️ Response cut off: the model hit its output limit'
_FO='stop_sequence'
_FN='⏳ Long-running turn paused, continuing...'
_FM='pause_turn'
_FL='organization_url_fetch_disabled'
_FK='operations'
_FJ='follow_ups'
_FI='ANTHROPIC_WORKSPACE_ID'
_FH='supports_memory'
_FG='Error: run_command callable is not available.'
_FF='application/pdf'
_FE='supports_web_search_tool'
_FD='deferred_tools'
_FC='converted'
_FB='tool_call'
_FA='image/avif'
_F9='image/webp'
_F8='image/gif'
_F7='video_url'
_F6='<details type="tool_calls"'
_F5='<source id='
_F4='ephemeral'
_F3='tools_system'
_F2='With Cache'
_F1='HIDE_BLOCKS'
_F0='multiselect'
_E_="User's timezone for web search."
_Ez="User's country code for web search"
_Ey="User's region/state for web search"
_Ex="User's city for web search."
_Ew='cache tools array, system prompt and messages'
_Ev='cache tools array and system prompt'
_Eu='cache tools array only'
_Et='Your API Key Here'
_Es='https://api.anthropic.com'
_Er='__item_run__'
_Eq='response.output_text.delta'
_Ep='reasoning_text'
_Eo='annotations'
_En='__labels__'
_Em='container_upload'
_El='__inline_text__'
_Ek='approval_required'
_Ej='terminal:'
_Ei='builtin:run_program'
_Eh='builtin:ask_user'
_Eg='Searched {{count}} sites'
_Ef='terminal_id'
_Ee='machine_id'
_Ed='web_search_20260209'
_Ec='previous_message_id'
_Eb='cachediag'
_Ea='fast-mode-2026-02-01'
_EZ='fast_mode_beta'
_EY='compact_20260112'
_EX='application/json'
_EW='supports_code_execution_tool'
_EV='summarized'
_EU='inference_geo'
_ET='chat:message:delta'
_ES='WEBUI_SECRET_KEY'
_ER='send_user_terminal_input'
_EQ='read_user_terminal'
_EP='search_files'
_EO='match_files'
_EN='read_file'
_EM='write_todos'
_EL='search_tasks'
_EK='search_canvases'
_EJ='search_artifacts'
_EI='manage_tool'
_EH='manage_task'
_EG='manage_note'
_EF='manage_model'
_EE='manage_canvas'
_ED='manage_calendar_event'
_EC='manage_automation'
_EB='manage_artifact'
_EA='list_calendars'
_E9='send_message'
_E8='search_web'
_E7='search_users'
_E6='render_visualization'
_E5='grep_skill_files'
_E4='generate_video'
_E3='fetch_url'
_E2='execute_code'
_E1='create_tool'
_E0='message_delta'
_D_='stop_details'
_Dz='model_context_window_exceeded'
_Dy='total_tokens'
_Dx='_calls'
_Dw='schema_enforcement_failed'
_Dv='anthropic/'
_Du='ENABLED_MODELS'
_Dt='queries'
_Ds='timed_out_after_s'
_Dr='filename'
_Dq='collection_name'
_Dp='mismatch'
_Do='ascii'
_Dn='image/png'
_Dm='image/jpeg'
_Dl='base64'
_Dk='[Image data could not be decoded - invalid base64 format]'
_Dj='tool_search'
_Di='same as chat model'
_Dh='between_tools'
_Dg='after'
_Df='__approval__'
_De='_web_search_requests'
_Dd='_cache_write_1h'
_Dc='_cache_write_5m'
_Db='long_'
_Da='long_output'
_DZ='long_input'
_DY='claude-opus-4-5'
_DX='file_text'
_DW='shown_input'
_DV='results'
_DU='advisor_tool_result'
_DT='text_editor_code_execution_tool_result'
_DS='bash_code_execution_tool_result'
_DR='code_execution_tool_result'
_DQ='partial_json'
_DP='thinking_delta'
_DO='text_delta'
_DN='direct'
_DM='web_search_enforced'
_DL='thinking-binding-controls-2026-08-01'
_DK='code_execution_20260120'
_DJ='container_id'
_DI='drop_block'
_DH='prefix_mismatch_behavior'
_DG='updates'
_DF='omitted'
_DE='chat:completion'
_DD='chat:message'
_DC='capabilities'
_DB='get_process_status'
_DA='display_file'
_D9='_ctx_input'
_D8='array'
_D7='supports_vision'
_D6='note'
_D5='.pdf'
_D4='fctx'
_D3='mismatches'
_D2='false'
_D1='image/heic'
_D0='input_audio'
_C_='media_type'
_Cz='same as CACHE_TTL'
_Cy='5 minutes'
_Cx='refusal'
_Cw='reasoning_details'
_Cv='content_index'
_Cu='function_call'
_Ct='output_text'
_Cs='in_progress'
_Cr='running'
_Cq='prompt'
_Cp='_call_log'
_Co='cache_write_1h'
_Cn='cache_write_5m'
_Cm='long_context_threshold'
_Cl='return_code'
_Ck='create'
_Cj='parameters'
_Ci='spec'
_Ch='code'
_Cg='signature'
_Cf='notification'
_Ce='action'
_Cd='input_json_delta'
_Cc='allowed_callers'
_Cb='ENABLE_CACHE_DIAGNOSTICS'
_Ca='supports_refusal_fallback'
_CZ='skills-2025-10-02'
_CY='x-api-key'
_CX='code_interpreter'
_CW='thinking_off_type'
_CV='titles'
_CU='meta'
_CT='run_program'
_CS='_ctx_output'
_CR='document'
_CQ='content_type'
_CP='skip'
_CO='_tool_result'
_CN='\n\n'
_CM='range'
_CL='ANTHROPIC_API_KEY'
_CK='thinking_cannot_be_off'
_CJ='stop_reason'
_CI='tool_call_id'
_CH='api_name'
_CG='format'
_CF='item_id'
_CE='response'
_CD='index'
_CC='input_text'
_CB='file_id'
_CA='resolved'
_C9='terminal'
_C8='tool_search_tool_result'
_C7='default'
_C6='upload'
_C5='context'
_C4='disabled'
_C3='block_binding'
_C2='low'
_C1='max'
_C0='xhigh'
_B_='text_editor_code_execution'
_Bz='image'
_By='1 hour'
_Bx='client'
_Bw='cache_read_input_tokens'
_Bv='cache_creation_input_tokens'
_Bu='claude-haiku-4-5'
_Bt='query'
_Bs='hidden'
_Br='web_fetch_tool_result'
_Bq='web_search_tool_result'
_Bp='cache disabled'
_Bo='extra_body'
_Bn='context_management'
_Bm='context_length'
_Bl='adaptive'
_Bk='speed'
_Bj='tool_search_tool_bm25'
_Bi='tool_search_tool_regex'
_Bh='anthropic'
_Bg='true'
_Bf='embeds'
_Be='provider_function'
_Bd='reasoning'
_Bc='output_index'
_Bb='output_idx'
_Ba='claude-opus-4-7'
_BZ='claude-mythos-5'
_BY='claude-mythos-5-1'
_BX='claude-mythos-5-2'
_BW='model_dump'
_BV='stderr'
_BU='stdout'
_BT='tool_input'
_BS='items'
_BR='display_labels'
_BQ='labels'
_BP='warning'
_BO='tool_references'
_BN='betas'
_BM='output_config'
_BL='prefix_check_enforced'
_BK='thinking_always_on'
_BJ='high'
_BI='fast'
_BH='supports_fast_mode'
_BG='metadata'
_BF='stream'
_BE='full'
_BD='str_replace_based_edit_tool'
_BC='bash_code_execution'
_BB='additionalProperties'
_BA='tool_calls'
_B9='call'
_B8='function_call_output'
_B7='output_tokens'
_B6='fast_output'
_B5='fast_input'
_B4='claude-sonnet-4-6'
_B3='ended_at'
_B2='failed'
_B1='path'
_B0='done'
_A_='auto'
_Az='chat_id'
_Ay='input_tokens'
_Ax='container'
_Aw='thinking_on_by_default'
_Av='supports_programmatic_calling'
_Au='effort'
_At='claude-fable-5'
_As='claude-fable-5-2'
_Ar='defer_loading'
_Aq='write_file'
_Ap='replace_file_content'
_Ao='advisor'
_An='claude-opus-4-6'
_Am='claude-haiku-5-5'
_Al='title'
_Ak='command'
_Aj='caller'
_Ai='description'
_Ah='pdf'
_Ag='claude-opus-5-6'
_Af='claude-fable-5-1'
_Ae='use'
_Ad='call_id'
_Ac='started_at'
_Ab='server_tool_use'
_Aa='redacted_thinking'
_AZ='off'
_AY='file'
_AX='supports_effort_max'
_AW='supports_effort_xhigh'
_AV='message_id'
_AU='string'
_AT='object'
_AS='utf-8'
_AR='error'
_AQ='tool_id'
_AP=', '
_AO='claude-sonnet-5'
_AN='claude-sonnet-5-6'
_AM='claude-opus-5-5'
_AL='replace'
_AK='python'
_AJ='is_error'
_AI='cache_read'
_AH='files'
_AG='block'
_AF='params'
_AE='supports_forced_tool_choice'
_AD='diagnostics'
_AC='supports_effort'
_AB='claude-sonnet-5-5'
_AA='result'
_A9='idx'
_A8='completed'
_A7='run_command'
_A6='bash'
_A5='usage'
_A4='properties'
_A3='content_block'
_A2='system'
_A1='tools'
_A0='function'
_z='tool'
_y='web_fetch'
_x='source'
_w='error_code'
_v='after_client'
_u='delta'
_t='required'
_s='compaction'
_r='supports_thinking'
_q='claude-opus-4-8'
_p=','
_o='?'
_n='claude-opus-5'
_m='cache_control'
_l='url'
_k='\n'
_j='unknown'
_i='code_execution'
_h='callable'
_g='tool_use'
_f='web_search'
_e='supports_compaction'
_d='supports_dynamic_filtering'
_c='user'
_b='tool_choice'
_a='max_tokens'
_Z='message'
_Y='model'
_X='supports_structured_outputs'
_W='arguments'
_V='supports_adaptive_thinking'
_U='tool_result'
_T=':'
_S='tool_name'
_R='assistant'
_Q='thinking'
_P='status'
_O='messages'
_N='data'
_M='tool_use_id'
_L='valves'
_K='output'
_J='input'
_I='role'
_H='name'
_G='id'
_F='text'
_E='content'
_D=False
_C=True
_B='type'
_A=None
import re,os,base64,traceback,inspect,hashlib,hmac,fnmatch
from datetime import datetime
from types import SimpleNamespace
from collections.abc import Awaitable
import asyncio,contextvars,html,json,logging,random,time
from dataclasses import dataclass,field
from urllib.parse import quote,unquote
from typing import Any,Callable,List,Union,Dict,Optional,Tuple
from pydantic import BaseModel,Field,field_validator
from anthropic import APIStatusError,AsyncAnthropic,RateLimitError,APIConnectionError,AuthenticationError,BadRequestError,InternalServerError,PermissionDeniedError,NotFoundError,OverloadedError,UnprocessableEntityError
from typing import Literal
from fastapi import Request
logger=logging.getLogger(__name__)
logging.getLogger(_Bh).setLevel(logging.INFO)
PATTERN_USER_CONTEXT=re.compile('\\nUser Context:\\n(.*)$',flags=re.DOTALL)
PATTERN_MEMORY_CONTEXT=re.compile('<memory_context>(.*?)</memory_context>',flags=re.DOTALL)
MEMORY_CONTEXT_APPENDIX_HEADER="\n\n---\n**IMPORTANT:** The following is NOT part of the user's message, but context from a memory system to help answer the user's questions:\n\n"
PATTERN_EMPTY_CONTEXT=re.compile('<context>\\s*</context>',flags=re.DOTALL)
PATTERN_SOURCE_TAGS=re.compile('<source[^>]*>.*?</source>',flags=re.DOTALL)
PATTERN_RAG_MESSAGE=re.compile("(?:### Task:|Answer the user's message using the sources inside <context>).*?<context>.*?</context>",re.DOTALL)
PATTERN_TOOL_CALLS_DETAILS=re.compile('\\n?<details type="tool_calls"(?![^>]*data-payload-b64=)[^>]*>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_TOOL_CALLS_BLOCK=re.compile('\\n?<details type="tool_calls"(?![^>]*data-payload-b64=)([^>]*)>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_TOOL_CALLS_ATTRS=re.compile('(\\w+)="([^"]*)"')
PATTERN_REASONING_BLOCK=re.compile('\\n?<details type="reasoning"([^>]*)>\\s*<summary>[^<]*</summary>\\s*(.*?)\\s*</details>\\n?',flags=re.DOTALL)
PATTERN_REASONING_QUOTED_LINE=re.compile('^>\\s?',flags=re.MULTILINE)
PATTERN_SERVER_TOOL_USE_BLOCK=re.compile('\\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_use"[^>]*)>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_SERVER_TOOL_RESULT_BLOCK=re.compile('\\n?<details type="tool_calls"([^>]*?data-block-kind="server_tool_result"[^>]*)>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_DATA_ATTR=re.compile('data-([\\w-]+)="([^"]*)"')
PATTERN_HIDDEN_BLOCK=re.compile('^[ ]{0,3}\\[anthropic-hidden[^\\]]*\\]:[ ]*#([A-Za-z0-9+/=]+)[ ]*$\\n?',flags=re.MULTILINE)
HIDDEN_BLOCKS=contextvars.ContextVar('anthropic_pipe_hidden_blocks',default=frozenset())
ANTHROPIC_SERVER_TOOL_NAMES=[_f,_y,_i,_BC,_B_,_Bi,_Bj,_Ao,'mcp_toolset','memory',_A6,_BD,'computer']
OPENWEBUI_BUILTIN_TOOL_NAMES=['add_memory','ask_user','calculate_timestamp','create_automation','create_calendar_event','create_tasks',_E1,'delegate_task','delete_automation','delete_calendar_event','delete_memory','edit_image',_E2,_E3,'generate_image',_E4,'get_current_timestamp','grep_chat_files','grep_knowledge_files',_E5,'list_automations','list_chat_files','list_knowledge','list_knowledge_bases','list_memories','list_memory_paths','notify','query_chat_files','query_knowledge_bases','query_knowledge_files','read_memory_path',_E6,'replace_memory_content','replace_note_content','search_calendar_events','search_channel_messages','search_channels','search_chats','search_knowledge_bases','search_knowledge_files','search_memories','search_notes',_E7,_E8,_E9,'timer','toggle_automation','update_automation','update_calendar_event','update_memory','update_task','view_channel_message','view_channel_thread','view_chat','view_file','view_knowledge_file','view_note','view_skill','read_skill_file','create_skill','update_skill_files','write_note',_EA,_EB,_EC,_ED,_EE,_EF,_EG,_EH,_EI,_CT,_EJ,_EK,_EL,_EM,'kb_exec',_DA,_DB,'glob_search','grep_search','kill_process','list_files','list_processes',_EN,_Ap,_A7,'send_process_input',_Aq,_EO,_EP,_EQ,_ER]
OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES=frozenset({_EB,_EE})
DEFAULT_TOOL_SEARCH_EXCLUDE_TOOLS=ANTHROPIC_SERVER_TOOL_NAMES+[A for A in OPENWEBUI_BUILTIN_TOOL_NAMES if A not in OPENWEBUI_DEFERRABLE_BUILTIN_TOOL_NAMES]
OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4=frozenset({_E1,_E4,_E5,_E6,_E7,_E9,_EO,_EP,_EQ,_ER,_EA,_EC,_ED,_EF,_EG,_EH,_EI,_CT,_EJ,_EK,_EL,_EM})
OWUI_SEARCH_TOOL_NAME='search_tools'
OWUI_CALL_TOOL_NAME='call_tool'
OWUI_TOOL_MANIFEST_RE=re.compile('\\n?<available_tools>\\n.*?</available_tools>',re.DOTALL)
OWUI_NATIVE_REPLACEMENTS={_E8:_f,_E3:_y,_E2:_i}
def owui_builtin_allowed(metadata,category):A=category;B=(((metadata or{}).get(_Y)or{}).get('info')or{}).get(_CU)or{};return(B.get('builtinTools')or{}).get(A,_C)is not _D and(B.get(_DC)or{}).get(A,_C)is not _D
def drop_replaced_owui_tools(tools):
	B=tools;D={A.get(_H)for A in B};C={A for(A,B)in OWUI_NATIVE_REPLACEMENTS.items()if A in D and B in D}
	if not C:return B
	logging.getLogger(__name__).info(f"Dropped {sorted(C)}: replaced by Anthropic tools");A=[A for A in B if A.get(_H)not in C]
	if not any(A.get(_Ar)for A in A):A=[A for A in A if not str(A.get(_B,'')).startswith('tool_search_tool_')]
	return A
def unavailable_tool_message(name,offered):
	A=name;B=OWUI_NATIVE_REPLACEMENTS.get(A)
	if B and B in offered:return f"Tool '{A}' does not exist in this chat. Use the '{B}' tool instead."
	if A==OWUI_CALL_TOOL_NAME:return"Tool 'call_tool' does not exist in this chat. Call tools directly by their name."
	return f"Tool '{A}' is not available. It may require server context or is not configured."
def normalize_tool_name_list(value):
	A=value
	if A is _A:return set()
	B=A if isinstance(A,(list,tuple,set))else[A];return{A.strip()for B in B for A in str(B).split(_p)if A.strip()}
SLIM_OUTPUT=contextvars.ContextVar('anthropic_pipe_slim_output',default=_D)
TOOL_APPROVAL=contextvars.ContextVar('anthropic_pipe_tool_approval',default=(_BE,_A))
TOOL_STARTED=contextvars.ContextVar('anthropic_pipe_tool_started',default=_A)
PATTERN_CODE_INTERPRETER_DETAILS=re.compile('\\n?<details type="code_interpreter"[^>]*>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_CACHE_TRACE_DETAILS=re.compile('\\n*<details type="cache-trace"[^>]*>.*?</details>\\n*',flags=re.DOTALL)
PATTERN_COMPACTION_DETAILS=re.compile('<details type="compaction"[^>]*>\\s*<summary>[^<]*</summary>\\s*(.*?)\\s*</details>',flags=re.DOTALL)
PATTERN_TOOL_RESULT_DATA_IMAGE=re.compile('data:image/(?P<mime>jpeg|png|gif|webp);base64,(?P<data>[A-Za-z0-9+/]+=*)')
PATTERN_CACHE_DIAGNOSTICS_BLOCK=re.compile('\\n?<details type="cache-diagnostics">.*?</details>\\n?',flags=re.DOTALL)
PATTERN_ANY_DETAILS=re.compile('\\n?<details[^>]*>.*?</details>\\n?',flags=re.DOTALL)
PATTERN_INLINE_METADATA_MARKER=re.compile('[ ]?\\[\\]\\(anthropic:[^)]*\\)[ ]?')
PATTERN_TRAILING_SPACES=re.compile('[ \\t]+$',flags=re.MULTILINE)
PATTERN_EXCESS_BLANK_LINES=re.compile('\\n{3,}')
try:from cryptography.fernet import Fernet,InvalidToken;VALVE_ENCRYPTION_AVAILABLE=_C
except ImportError:Fernet=_A;InvalidToken=Exception;VALVE_ENCRYPTION_AVAILABLE=_D
from pydantic_core import core_schema
ENCRYPTED_VALVE_PREFIX='encrypted:'
try:from open_webui.env import VERSION as OPENWEBUI_VERSION
except Exception:OPENWEBUI_VERSION=_j
def _owui_version_below(target):
	try:A=tuple(int(A)for A in str(OPENWEBUI_VERSION).split('-')[0].split('.')[:3])
	except ValueError:return _D
	return A<target
try:from open_webui.models.models import Models,ModelForm;MODELS_AVAILABLE=_C
except ImportError:Models=_A;ModelForm=_A;MODELS_AVAILABLE=_D
try:from open_webui.env import ENABLE_VALVE_ENCRYPTION as OPENWEBUI_ENCRYPTS_VALVES
except Exception:OPENWEBUI_ENCRYPTS_VALVES=_D
def _valve_encryption_key():
	if not VALVE_ENCRYPTION_AVAILABLE:return
	A=os.environ.get(_ES,'').strip()
	if not A:return
	if len(A)==44:
		try:Fernet(A.encode());return A.encode()
		except Exception:0
	return base64.urlsafe_b64encode(hashlib.sha256(A.encode()).digest())
def encrypt_valve_secret(value):
	A=value
	if not A or A.startswith(ENCRYPTED_VALVE_PREFIX):return A
	if OPENWEBUI_ENCRYPTS_VALVES:return A
	B=_valve_encryption_key()
	if not B:return A
	try:return ENCRYPTED_VALVE_PREFIX+Fernet(B).encrypt(A.encode()).decode()
	except Exception as C:logger.warning(f"Could not encrypt valve value, storing as-is: {C}");return A
def decrypt_valve_secret(value):
	A=str(value or'')
	if not A.startswith(ENCRYPTED_VALVE_PREFIX):return A
	C=A[len(ENCRYPTED_VALVE_PREFIX):];B=_valve_encryption_key()
	if not B:raise ValueError('Stored API key is encrypted but WEBUI_SECRET_KEY is not available. Restore the original secret key, or re-enter the API key in the valves.')
	try:return Fernet(B).decrypt(C.encode()).decode()
	except InvalidToken as D:raise ValueError('Stored API key could not be decrypted -- WEBUI_SECRET_KEY appears to have changed. Re-enter the API key in the valves.')from D
class EncryptedStr(str):
	@classmethod
	def _validate(A,value):return A(encrypt_valve_secret(str(value or'')))
	@classmethod
	def __get_pydantic_core_schema__(A,source_type,handler):return core_schema.no_info_after_validator_function(A._validate,core_schema.str_schema())
try:from open_webui.config import CODE_INTERPRETER_PYODIDE_PROMPT
except ImportError:CODE_INTERPRETER_PYODIDE_PROMPT=''
try:from open_webui.utils.middleware import process_tool_result;PROCESS_TOOL_RESULT_AVAILABLE=_C
except ImportError:process_tool_result=_A;PROCESS_TOOL_RESULT_AVAILABLE=_D
try:from open_webui.models.files import Files;from open_webui.storage.provider import Storage;from pathlib import Path;FILES_AVAILABLE=_C
except ImportError:Files=_A;Storage=_A;Path=_A;FILES_AVAILABLE=_D
try:from open_webui.models.chats import Chats;CHATS_AVAILABLE=_C
except ImportError:Chats=_A;CHATS_AVAILABLE=_D
try:from PIL import Image as PILImage;PIL_AVAILABLE=_C
except Exception:PILImage=_A;PIL_AVAILABLE=_D
@dataclass
class PipeRenderStrategy:stream_reasoning_live:bool=_C;stream_code_execution_live:bool=_D;stream_tool_results_live:bool=_D
from dataclasses import dataclass,field
@dataclass
class TextState:
	chunk:str='';chunk_count:int=0;current_search_query:str='';citation_counter:int=0;pending_citation_markers:list[int]=field(default_factory=list)
	def reset_for_iteration(A):A.chunk='';A.chunk_count=0;A.current_search_query='';A.citation_counter=0;A.pending_citation_markers=[]
	def reset_for_retry(A):A.reset_for_iteration()
@dataclass
class ThinkingState:
	is_active:bool=_D;message:str='';signature:str='';start_time:Optional[float]=_A;stream_start_idx:int=-1;last_block:str=''
	def reset_for_retry(A):A.is_active=_D;A.message='';A.signature='';A.start_time=_A;A.stream_start_idx=-1;A.last_block=''
@dataclass
class CompactionState:content:str='';last_block:str=''
@dataclass
class ToolUseState:
	current_block_type:Optional[str]=_A;tools_buffer:str='';input_buffer:str='';tool_id_at_start:str='';tool_name_at_start:str='';running_tasks:list[Any]=field(default_factory=list);progress_blocks:dict[str,str]=field(default_factory=dict);api_passthrough:bool=_D;programmatic_ids:set[str]=field(default_factory=set);passthrough_calls:list[dict[str,Any]]=field(default_factory=list);text_before_passthrough:Optional[str]=_A
	def reset_for_iteration(A):A.running_tasks=[];A.progress_blocks={};A.api_passthrough=_D;A.programmatic_ids=set()
	def cancel_running(B):
		for A in B.running_tasks:
			if not A.done():A.cancel()
	def reset_for_retry(A,passthrough_mark=0):
		A.cancel_running();A.reset_for_iteration();A.tools_buffer='';A.input_buffer='';del A.passthrough_calls[passthrough_mark:]
		if not A.passthrough_calls:A.text_before_passthrough=_A
@dataclass
class ServerToolState:
	active_name:Optional[str]=_A;active_id:Optional[str]=_A;input_buffer:str='';use_carriers:dict[str,dict[str,Any]]=field(default_factory=dict);text_editor_file_content:str='';text_editor_file_path:str='';text_editor_command:str='';bash_command:str='';code_execution_code:str='';in_code_execution:bool=_D;is_web_filtering:bool=_D;has_user_tools:bool=_D;had_web_tools:bool=_D;tool_calls_info:list[dict[str,Any]]=field(default_factory=list);stream_start_idx:int=-1;last_block:str='';current_code:str='';current_lang:str=_AK;start_time:float=.0;last_code_language:str=_A6;last_code_content:str='';has_explicit_code_execution:bool=_D
	def end_code_execution(A):A.in_code_execution=_D;A.is_web_filtering=_D;A.has_user_tools=_D;A.had_web_tools=_D;A.tool_calls_info=[];A.stream_start_idx=-1
	def reset_for_retry(A):A.active_name=_A;A.active_id=_A;A.input_buffer='';A.text_editor_file_content='';A.text_editor_file_path='';A.text_editor_command='';A.bash_command='';A.code_execution_code='';A.current_code='';A.last_block='';A.last_code_content='';A.end_code_execution()
@dataclass
class StreamState:
	text:TextState=field(default_factory=TextState);thinking:ThinkingState=field(default_factory=ThinkingState);compaction:CompactionState=field(default_factory=CompactionState);tool_use:ToolUseState=field(default_factory=ToolUseState);server_tool:ServerToolState=field(default_factory=ServerToolState)
	def reset_current_block(A):A.tool_use.current_block_type=_A
REPLACE_PERSIST_INTERVAL=5.
CONTENT_EVENT_TYPES=_Z,_AL,_DD,_ET,_DE
UI_RESYNC_INTERVAL=2.
@dataclass
class PipeRequestContext:
	pipe:Any;event_emitter:Callable[[Dict[str,Any]],Awaitable[_A]];render_strategy:PipeRenderStrategy=field(default_factory=PipeRenderStrategy);final_message:list[str]=field(default_factory=list);state:StreamState=field(default_factory=StreamState);run_id:str=field(default_factory=lambda:os.urandom(4).hex());status:Any=_A;user:Dict[str,Any]=field(default_factory=dict);metadata:Dict[str,Any]=field(default_factory=dict);tools:Optional[Dict[str,Any]]=_A;builtin_tools:Dict[str,Any]=field(default_factory=dict);api_tool_names:List[str]=field(default_factory=list);offered_tool_names:set=field(default_factory=set);offline_machines:Dict[str,str]=field(default_factory=dict);api_key:str='';persisted_at:float=.0;persist_pending:bool=_D;shown_at:float=.0;items:Any=_A
	async def emit_event(A,event):
		B=event
		if A.items is not _A and B.get(_B)in CONTENT_EVENT_TYPES:return
		await A.pipe.emit_event(B,A.event_emitter)
	async def note(A,text):
		B=text
		if A.items is not _A:A.items.note(B);A.final_message.append(B);return
		await A.emit_delta(B)
	async def emit_delta(A,content):
		C=content;A.final_message.append(C)
		if A.items is not _A:return
		B=time.monotonic()
		if B-A.persisted_at>=REPLACE_PERSIST_INTERVAL:await A.emit_replace(A.text());return
		if B-A.shown_at>=UI_RESYNC_INTERVAL:await A.emit_event({_B:_DD,_N:{_E:A.text()}});A.shown_at=B
		else:await A.emit_event({_B:_ET,_N:{_E:C}})
		A.persist_pending=_C
	async def emit_block(B,block):
		A=block
		if A and B.final_message and not B.text().endswith((_k,'\r'))and not A.startswith((_k,'\r')):A=_k+A
		await B.emit_delta(A)
	async def emit_replace(A,content,*,progress=_D):
		B=content
		if A.items is not _A:A.final_message[:]=[B];return
		C=time.monotonic()
		if progress and C-A.persisted_at<REPLACE_PERSIST_INTERVAL:await A.emit_event({_B:_DD,_N:{_E:B}});A.persist_pending=_C
		else:await A.emit_event({_B:_AL,_N:{_E:B}});A.persisted_at=C;A.persist_pending=_D
		A.shown_at=C;A.final_message.clear();A.final_message.append(B)
	async def flush_replace(A):
		if A.persist_pending and A.items is _A:await A.emit_replace(A.text())
	async def update_content_block(B,old_block,new_block,*,progress=_D):
		F=progress;D=new_block;C=old_block
		if not C and not D:return
		if C:
			A=B.text();E=A.find(C)
			if E!=-1:A=A[:E]+D+A[E+len(C):];await B.emit_replace(A,progress=F);return
		A=B.pipe._append_block_to_text(B.text(),D);await B.emit_replace(A,progress=F)
	def text(A):return''.join(A.final_message)
PERMITTED_REFUSAL_FALLBACKS={_As:(_Af,_n,_q),_Af:(_n,_q),_At:(_n,_q),_Ag:(_AM,_n,_q),_AM:(_n,_q),_n:(_q,),_AN:(_AB,_AO),_AB:(_AO,)}
async def create_request_payload(pipe,body,__metadata__,__user__,__tools__,__event_emitter__,__files__=_A):
	y='compact-2026-01-12';x='display';e='context-management-2025-06-27';Y='files-api-2025-04-14';H=body;B=pipe;I=StatusEmitter(__event_emitter__);J=H[_Y].split('/')[-1];C=B.get_model_info(J);z=C[_a];AN=H.get(_a,z);Z=min(AN,z);A={_Y:J,_a:Z,_BF:H.get(_BF,_C),_BG:H.get(_BG,{})}
	if B.valves.DATA_RESIDENCY=='us':A[_EU]='us'
	AO=B.valves.ENABLE_FAST_MODE or(__metadata__ or{}).get('anthropic_fast',_D)
	if AO and C.get(_BH,_D):A[_Bk]=_BI;logger.debug('Fast Mode enabled for this request')
	P=_A;K=_A
	if C[_AC]:
		def A0(value):
			A=value
			if A==_C0 and not C.get(_AW):return _BJ
			if A==_C1 and not C.get(_AX):return _BJ
			return A
		A1=H.get('reasoning_effort')
		if A1 in(_C2,'medium',_BJ,_C0,_C1):K=A0(A1)
		else:K=A0(__user__[_L].EFFORT)
		P={_Au:K};logger.debug(f"Effort level set to: {K}")
	f=__user__[_L].ENABLE_THINKING or __metadata__.get('anthropic_thinking',_D)
	if not f and C.get(_BK):
		if P is not _A:logger.debug(f"Thinking can't be disabled on {J}: effort '{K}' -> 'low'");K=_C2;P={_Au:_C2}
		f=_C
	if f and C[_r]:
		if C[_V]:S={_B:_Bl}
		else:
			A2=__user__[_L].THINKING_BUDGET_TOKENS;Z=min(H.get(_a,C[_a]),C[_a]);AP=C.get(_Bm,200000)
			if C.get(_r)and C.get(_Av):g=min(A2,AP)
			else:g=min(A2,Z-1)if Z>1 else 1
			S={_B:'enabled','budget_tokens':g};logger.debug(f"Using manual thinking with budget_tokens: {g}, effort: {K}")
		A3=__user__[_L].THINKING_DISPLAY
		if A3 in(_DF,_EV,_DG,_CV):S[x]=A3
		if C.get(_BL)and S[_B]==_Bl:S[_C3]={_DH:_DI}
		A[_Q]=S
	elif C.get(_BL):A[_Q]={_B:_Bl,_C3:{_DH:_DI}}
	elif C.get(_Aw):
		A4=C.get(_CW,_C4);A[_Q]={_B:A4}
		if K in(_C0,_C1):logger.info(f"Thinking off on {J}: effort '{K}' is incompatible with thinking:{A4}, clamping to 'high'");K=_BJ;P={_Au:_BJ}
	T=H.get(_O,[])or[];A5=set();__files__,_=await B._drop_unreadable_files(__files__,[],__user__,I,A5);await B._replace_media_parts(T,__metadata__,__user__,__files__,I);E,G,L=B._convert_messages_to_claude_format(T,__metadata__);_,L=await B._drop_unreadable_files([],L,__user__,I,A5);a=[];M=_A;A6=_A
	for AQ in L:
		b=AQ.split(_T,2)
		if len(b)>=3 and b[1]==_DJ:
			h=B._own_container_id(__user__,unquote(b[2]))
			if h:
				if h!=M:A6=int(b[0])
				M=h;logger.debug(f"📦 Restored container_id from marker: {M}")
			else:logger.info("📦 Ignored a container marker that is unsigned, too old or not this user's")
	i=_D;A7=__user__[_L];U=[A.strip()for A in getattr(A7,'SKILLS',[])or[]if A and A.strip()];j=bool(getattr(A7,'USE_FILES_API',_D))or bool(__metadata__.get('enforce_files_api'));AR=any(A.get(_B)==_AY and A.get(_C5,_BE)==_BE for A in __files__ or[])
	if U and AR and not j:await I.activity('Skills require Files API for attached files');await I.notification('Anthropic API Skills cannot access attached files through OpenWebUI RAG or native PDF upload. Enable USE_FILES_API, use the Files API Toggle, or attach the Companion Filter so files are routed to Anthropic Files API.')
	if __files__ and j and not FILES_AVAILABLE:await I.complete('Files API unavailable');await I.notification('Anthropic Files API mode was requested, but OpenWebUI Files/Storage support is unavailable in this runtime. Enable OpenWebUI Files support or disable Files API mode for this request.')
	Q,V=__files__,L
	if j and FILES_AVAILABLE and(__files__ or any(A.split(_T,2)[1:2]==[_C6]for A in L)):
		AS,a,c=await B._process_files_api_data(__files__,__event_emitter__,G,L,T,user=__user__,container_since=A6)
		if c:i=_C;B._insert_file_blocks(G,AS);B._remove_specific_sources_from_rag_message(G,list(c.values()));Q=[A for A in __files__ or[]if A.get(_G)not in c];V=[A for A in L if unquote(A.split(_T,2)[-1]).partition(_T)[0]not in c]
	AT=any(len(A.split(_T,2))>=3 and A.split(_T,2)[1]==_Ah for A in V or[]);k=set()
	if __user__[_L].USE_PDF_NATIVE_UPLOAD and(Q or AT):
		A8=B._native_pdf_ids(Q,V);k=set(A8);l=list(dict.fromkeys(A for A in A8.values()if A));A9,AU=await B._get_full_context_pdfs(Q,V,G,T,native_pdf_ids=k,user=__user__);a.extend(AU)
		if A9:B._insert_file_blocks(G,A9)
		if l:logger.debug(f"📋 RAG: Removing {len(l)} native PDF source(s) from RAG");B._remove_specific_sources_from_rag_message(G,l)
	AA,AV,m=await B._get_full_context_texts(Q,V,G,T,exclude_pdfs=_D,full_text_ids=await B._full_text_file_ids(Q,__metadata__,__user__),native_pdf_ids=k,user=__user__)
	if AA:B._insert_file_blocks(G,AA);a.extend(AV)
	if m:logger.debug(f"📋 RAG: Removing {len(m)} full-context source(s) from RAG");B._remove_specific_sources_from_rag_message(G,m)
	F,AW=B._convert_tools_to_claude_format(__tools__,H,J,__user__,__metadata__);W=bool(__metadata__.get('activate_code_execution_tool',_D)or B.valves.CODE_EXECUTION and(__metadata__.get('features')or{}).get(_CX))and owui_builtin_allowed(__metadata__,_CX)
	if i:W=_C
	if B.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING and C.get(_Av,_D)and F:W=_C
	AX=any(A.get(_B,'').endswith('_20260209')for A in F);R=any(A.get(_H)==_i for A in F);AY=any(A.get(_H)in(_A6,_BD)for A in F);AZ=B.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING and C.get(_Av,_D)
	if W and not C.get(_EW,_C):logger.warning(f"Code execution skipped: /v1/models reports no code execution tool for {J}")
	elif W and not R and not AY:
		if AZ:n=_DK;F.insert(0,{_B:n,_H:_i});R=_C
		elif not AX:n='code_execution_20250825';F.insert(0,{_B:n,_H:_i});R=_C
	F=drop_replaced_owui_tools(F)
	if U and not R:await I.activity('Skills require Anthropic code_execution');await I.notification('Anthropic API Skills require Anthropic code_execution. Enable the Code Execution Toggle, or attach the Companion Filter so OpenWebUI code_interpreter requests set activate_code_execution_tool.')
	AB=B._effective_api_key(__user__);AC={_CY:AB,'anthropic-version':B.API_VERSION,'content-type':_EX};D=[]
	if R and W:D.append(Y)
	if B.valves.ENABLE_INTERLEAVED_THINKING and C[_r]and not C[_V]:D.append('interleaved-thinking-2025-05-14')
	if i and Y not in D:D.append(Y)
	if U and R:
		if _CZ not in D:D.append(_CZ)
		if Y not in D:D.append(Y)
		o=await B._validate_and_get_skills(U,AB,__event_emitter__)
		if o:
			AD={'skills':o}
			if M:AD[_G]=M
			A[_Ax]=AD;logger.debug(f"🔧 Added {len(o)} skills")
		else:await I.notification(f"No valid Anthropic API Skills found from requested list: {_AP.join(U)}. Skills ignored.")
	elif M:A[_Ax]=M;logger.info(f"📦 Reusing container from previous turn: {M}")
	if __user__[_L].ENABLE_ADVISOR_TOOL:D.append('advisor-tool-2026-03-01')
	AE=any(isinstance(A,dict)and'[CONVERSATION SUMMARY]'in str(A.get(_F,''))for A in E or[])
	if AE and __user__[_L].ENABLE_COMPACTION:logger.info('OpenWebUI context compaction detected - skipping API-side compaction for this request')
	if __user__[_L].ENABLE_COMPACTION and not AE and C.get(_e,_D):
		if e not in D:D.append(e)
		D.append(y);AF={_B:_EY,'trigger':{_B:_Ay,'value':__user__[_L].COMPACTION_TRIGGER_TOKENS}}
		if __user__[_L].COMPACTION_INSTRUCTIONS.strip():AF['instructions']=__user__[_L].COMPACTION_INSTRUCTIONS.strip()
		if _Bn not in A:A[_Bn]={'edits':[]}
		A[_Bn]['edits'].append(AF)
	if C[_AC]and P:A[_BM]=P
	if A.get(_Bk)==_BI and C.get(_EZ):D.append(_Ea)
	p=A.get(_Q)or{}
	if p.get(x)==_DG:D.append('thinking-display-updates-2026-08-18')
	elif p.get(x)==_CV:D.append('thinking-display-titles-2026-12-01')
	if _C3 in p:D.append(_DL)
	N=getattr(B.valves,'REFUSAL_FALLBACK',_AZ)
	if N!=_AZ and B.valves.ANTHROPIC_BASE_URL.rstrip('/')==B._DEFAULT_API_BASE and C.get(_Ca,_C):
		D.append('server-side-fallback-2026-07-01')
		if N!=_C7 and N not in PERMITTED_REFUSAL_FALLBACKS.get(B._normalize_model_name(J),()):logger.info(f"Refusal fallback '{N}' is not permitted for {J}, using 'default'");N=_C7
		AG=_C7 if N==_C7 else[{_Y:N}];A.setdefault(_Bo,{})['fallbacks']=AG;logger.debug(f"Server-side refusal fallback: {AG}")
	if getattr(B.valves,_Cb,_D)and B.valves.CACHE_CONTROL!=_Bp:
		q=__metadata__.get(_Az)if __metadata__ else _A;X=_A
		for Aa in L:
			r=Aa.split(_T,2)
			if len(r)>=3 and r[1]==_Eb:X=unquote(r[2])
		if X is _A and q:X=B._cache_diagnostics_state.get(q)
		A.setdefault(_Bo,{})[_AD]={_Ec:X};logger.debug(f"[CACHE-DIAG] previous_message_id={X} chat_id={q}")
	def Ab(msgs):
		for A in msgs or[]:
			B=A.get(_E)if isinstance(A,dict)else _A
			if isinstance(B,list):
				for C in B:
					if isinstance(C,dict)and C.get(_B)==_s:return _C
		return _D
	if Ab(G):
		if e not in D:D.append(e)
		if y not in D:D.append(y)
	if D and len(D)>0:AC['anthropic-beta']=_p.join(D);A[_BN]=D
	if __metadata__.get(_DM):
		s=next((A for A in F if A.get(_H)==_f),_A);AH=A.get(_Q,{}).get(_B,_C4)==_C4
		if s:
			if AH and not C.get(_AE,_C):A[_b]={_B:_A_};logger.info(f"{J} rejects forced tool_choice - web_search added but not enforced (tool_choice=auto)")
			elif AH:
				if s[_B]==_Ed:s[_Cc]=[_DN,_DK]
				A[_b]={_B:_z,_H:_f};logger.debug('Enforcing web_search via tool_choice')
			else:A[_b]={_B:_A_};logger.debug('Thinking active - web_search added but not enforced (tool_choice=auto)')
		else:A[_b]={_B:_A_}
	if _b not in A and H.get(_b):
		O=H[_b]
		if isinstance(O,dict)and _A0 in O:A[_b]={_B:_z,_H:O[_A0][_H]}
		elif isinstance(O,str):Ac={_A_:_A_,'none':'none',_t:'any'};A[_b]={_B:Ac.get(O,O)}
		else:A[_b]=O
		if isinstance(A[_b],dict)and A[_b].get(_B)in(_z,'any')and not C.get(_AE,_C):logger.info(f"{J} rejects tool_choice {A[_b]} - degrading to auto");A[_b]={_B:_A_}
		logger.debug(f"API tool_choice passthrough: {A[_b]}")
	Ad={_f,_y,_i,_A6,_BD,'str_replace_editor','computer',_Bi,_Bj,_Ao};Ae={A.get(_H)for A in F if isinstance(A,dict)and A.get(_H)}
	for AI in G:
		AJ=AI.get(_E)if isinstance(AI,dict)else _A
		if not isinstance(AJ,list):continue
		for t in AJ:
			if not isinstance(t,dict)or t.get(_B)!=_C8:continue
			u=t.get(_E)
			if not isinstance(u,dict):continue
			d=u.get(_BO)
			if not isinstance(d,list):continue
			v=[A for A in d if isinstance(A,dict)and(A.get(_S)in Ae or A.get(_S)in Ad)]
			if len(v)!=len(d):Af=[A.get(_S)for A in d if A not in v];u[_BO]=v;logger.info(f"[TOOL-FILTER] Dropped stale tool_search references (tool no longer enabled): {Af}")
	A[_A1]=F;AK=sorted(A[_H]for A in F if isinstance(A,dict)and A.get(_Ar)and A.get(_H))
	if AK:
		w={_B:_F,_F:'Some available tools are not listed directly in this request; they are loaded on demand via the tool search tool (tool_search_tool_*). Before telling the user you cannot do something or that you lack access to a tool, call the tool search tool to find a relevant tool, then use whatever it returns. Prefer a matching tool from this list over web search: '+_AP.join(AK)}
		if isinstance(E,list):E=E+[w]
		elif E:E=[{_B:_F,_F:str(E)},w]
		else:E=[w]
	AL={A.get(_H)for A in F if isinstance(A,dict)};AM=__metadata__ or{}
	if(AM.get(_Ee)or AM.get(_Ef))and _i in AL:Ag={_B:_F,_F:f"The user's terminal is reached only through the terminal tools ({_AP.join(sorted(AL&{_A6,_A7,_BD,_Aq,_EN}))or _A7}). code_execution is a separate, isolated sandbox without access to the user's terminal or files; use it only for calculations or analysis, never when the user refers to their terminal, machine or files there."};E=E if isinstance(E,list)else[{_B:_F,_F:str(E)}]if E else[];E=E+[Ag]
	if E and len(E)>0:A[_A2]=E
	A[_O]=G;A[_O]=B._canonicalize_block(A[_O])
	if A.get(_A2)is not _A:A[_A2]=B._canonicalize_block(A[_A2])
	return A,AC,a,AW
class BaseHandler:
	block_types:tuple[str,...]=()
	async def on_start(A,event,ctx):return _D
	async def on_delta(A,event,ctx):return _D
	async def on_stop(A,event,ctx):return _D
class TextBlockHandler(BaseHandler):
	block_types=_F,
	async def on_start(A,event,ctx):await handle_text_block_start(getattr(event,_A3,_A),ctx);return _C
	async def on_delta(D,event,ctx):
		A=event;B=getattr(A,_u,_A);C=getattr(B,_B,_A)
		if C==_DO:await handle_text_delta(B,ctx);return _C
		if C=='citations_delta':await handle_citations_delta(A,ctx);return _C
		return _D
	async def on_stop(A,event,ctx):await handle_text_block_stop(ctx);return _C
class ThinkingBlockHandler(BaseHandler):
	block_types=_Q,_Aa
	async def on_start(B,event,ctx):
		A=getattr(getattr(event,_A3,_A),_B,_A)
		if A==_Aa:await handle_redacted_thinking_block_start(ctx)
		else:await handle_thinking_block_start(ctx)
		return _C
	async def on_delta(C,event,ctx):
		A=getattr(event,_u,_A);B=getattr(A,_B,_A)
		if B==_DP:await handle_thinking_delta(A,ctx);return _C
		if B=='signature_delta':handle_signature_delta(A,ctx);return _C
		return _D
	async def on_stop(C,event,ctx):A=getattr(event,_A3,_A);B=getattr(A,_B,_A)or ctx.state.tool_use.current_block_type;await handle_thinking_block_stop(B,ctx);return _C
class CompactionBlockHandler(BaseHandler):
	block_types=_s,
	async def on_start(A,event,ctx):await handle_compaction_block_start(ctx);return _C
	async def on_delta(B,event,ctx):
		A=getattr(event,_u,_A)
		if getattr(A,_B,_A)!='compaction_delta':return _D
		await handle_compaction_delta(A,ctx);return _C
	async def on_stop(A,event,ctx):await handle_compaction_block_stop(ctx);return _C
class ClientToolUseBlockHandler(BaseHandler):
	block_types=_g,
	async def on_start(A,event,ctx):await handle_tool_use_block_start(getattr(event,_A3,_A),ctx);return _C
	async def on_delta(B,event,ctx):
		A=getattr(event,_u,_A)
		if getattr(A,_B,_A)!=_Cd:return _D
		await handle_client_tool_input_delta(getattr(A,_DQ,''),ctx);return _C
	async def on_stop(A,event,ctx):await handle_tool_use_block_stop(ctx);return _C
class ServerToolUseBlockHandler(BaseHandler):
	block_types=_Ab,
	async def on_start(A,event,ctx):await handle_server_tool_use_block_start(getattr(event,_A3,_A),ctx);return _C
	async def on_delta(B,event,ctx):
		A=getattr(event,_u,_A)
		if getattr(A,_B,_A)!=_Cd:return _D
		await handle_server_tool_input_delta(getattr(A,_DQ,''),ctx);return _C
	async def on_stop(A,event,ctx):await handle_server_tool_use_block_stop(ctx);return _C
class WebSearchResultBlockHandler(BaseHandler):
	block_types=_Bq,
	async def on_start(B,event,ctx):A=getattr(event,_A3,_A);await handle_web_tool_result_block_start(_Bq,A,ctx);return _C
class WebFetchResultBlockHandler(BaseHandler):
	block_types=_Br,
	async def on_start(B,event,ctx):A=getattr(event,_A3,_A);await handle_web_tool_result_block_start(_Br,A,ctx);return _C
class CodeExecutionResultBlockHandler(BaseHandler):
	block_types=_DR,_DS,_DT
	async def on_start(B,event,ctx):A=getattr(event,_A3,_A);await handle_code_execution_result_block_start(getattr(A,_B,''),A,ctx);return _C
class ToolSearchResultBlockHandler(BaseHandler):
	block_types=_C8,
	async def on_start(A,event,ctx):await handle_tool_search_result_block_start(getattr(event,_A3,_A),ctx);return _C
class AdvisorResultBlockHandler(BaseHandler):
	block_types=_DU,
	async def on_start(A,event,ctx):await handle_advisor_result_block_start(getattr(event,_A3,_A),ctx);return _C
def default_handlers():return[TextBlockHandler(),ThinkingBlockHandler(),CompactionBlockHandler(),ClientToolUseBlockHandler(),ServerToolUseBlockHandler(),WebSearchResultBlockHandler(),WebFetchResultBlockHandler(),CodeExecutionResultBlockHandler(),ToolSearchResultBlockHandler(),AdvisorResultBlockHandler()]
class NoopHandler:
	block_types:tuple[str,...]=()
	async def on_start(A,event,ctx):return _D
	async def on_delta(A,event,ctx):return _D
	async def on_stop(A,event,ctx):return _D
class HandlerRegistry:
	def __init__(A,handlers=_A):
		A._handlers={};A._noop=NoopHandler()
		for B in handlers or[]:A.register(B)
	def register(B,handler):
		C=handler
		for A in C.block_types:
			if A in B._handlers:raise ValueError(f"Duplicate content block handler for {A!r}")
			B._handlers[A]=C
	def for_block_type(A,block_type):
		B=block_type
		if not B:return A._noop
		return A._handlers.get(B,A._noop)
	async def handle_start(D,event,ctx):
		B=event;A=ctx;E=getattr(B,_A3,_A);C=getattr(E,_B,_A);A.state.tool_use.current_block_type=C
		if A.items is not _A:A.items.on_start(B)
		return await D.for_block_type(C).on_start(B,A)
	async def handle_delta(C,event,ctx):
		B=event;A=ctx
		if A.items is not _A:A.items.on_delta(B)
		return await C.for_block_type(A.state.tool_use.current_block_type).on_delta(B,A)
	async def handle_stop(D,event,ctx):
		B=event;A=ctx;C=getattr(B,_A3,_A);E=getattr(C,_B,_A)or A.state.tool_use.current_block_type;F=await D.for_block_type(E).on_stop(B,A)
		if A.items is not _A:A.items.on_stop(B,A.pipe._api_block(C)if C is not _A else _A)
		await A.flush_replace();A.state.reset_current_block();return F
class StatusEmitter:
	def __init__(A,emit_event):A._emit_event=emit_event;A._last_payload=_A;A._sources=_A
	async def emit(B,description,*,done=_D,hidden=_A,force=_D,**D):
		C=hidden;A={_Ai:description,_B0:done}
		if C is not _A:A[_Bs]=C
		A.update(D)
		if not force and A==B._last_payload:return
		await B._emit_event({_B:_P,_N:A});B._last_payload=A
	async def waiting(A):await A.emit('Waiting for response...',hidden=_D,force=_C)
	async def thinking(B,title=''):A=title;await B.emit(f"💭 {A}"if A else'💭 Thinking...')
	async def responding(A):await A.emit('Responding...')
	async def searching_web(B,query=''):A=query;await B.emit(f"🔍 Searching: {A}"if A else'🔍 Searching the web...')
	async def web_search_done(A,urls,query=''):
		B=urls
		if not B:return
		A._sources={_Ce:_f,'urls':B,_Bt:query,'count':len(B)};await A.emit(_Eg,**A._sources)
	async def fetching_url(A,url=''):await A.emit(f"🌐 Fetching {url}"if url else'🌐 Fetching URL...')
	async def running_code(A):await A.emit('🐍 Running code...')
	async def running_command(A):await A.emit('💻 Running bash command...')
	async def editing_file(A):await A.emit('📝 Editing file...')
	async def consulting_advisor(A):await A.emit('🧑\u200d⚖️ Consulting advisor...')
	async def searching_tools(B,query=''):A=query;await B.emit(f"🔍 Searching tools: {A}"if A else'🔍 Searching tools...')
	async def running_tool(B,tool_name):A=tool_name;await B.emit(f"🔧 Running {A}..."if A else'🔧 Running tool...')
	async def compacting(A):await A.emit('📦 Compacting conversation context...')
	async def activity(A,description):await A.emit(description,done=_D)
	async def complete(A,description):await A.emit(description,done=_C,force=_C)
	async def complete_quietly(A,history=_A):
		C=[A for A in history or[]if isinstance(A,dict)and not A.get(_Bs)and(A.get(_B0)or A.get(_Ce)==_f)];B=C[-1]if C else{_Ai:_Eg,**A._sources}if A._sources else _A
		if B:D={A:B for(A,B)in B.items()if A not in(_Ai,_B0,_Bs)};await A.emit(B.get(_Ai,''),done=_C,force=_C,**D)
		else:await A.emit('',done=_C,hidden=_C,force=_C)
	async def notification(A,content,*,type=_BP):await A._emit_event({_B:_Cf,_N:{_B:type,_E:content}})
async def handle_text_block_start(content_block,ctx):await ctx.status.responding();ctx.state.text.chunk+=getattr(content_block,_F,'')or''
async def handle_text_delta(delta,ctx):A=ctx.state.text;A.chunk+=getattr(delta,_F,'');A.chunk_count+=1
async def handle_citations_delta(event,ctx):
	B=ctx;A=B.state.text
	if A.pending_citation_markers:A.chunk+=''.join(f"[{A}]"for A in A.pending_citation_markers);A.pending_citation_markers=[]
	A.citation_counter+=1;A.pending_citation_markers.append(A.citation_counter);await B.pipe.handle_citation(event,B.event_emitter,A.citation_counter)
async def handle_text_block_stop(ctx):
	A=ctx.state.text
	if A.pending_citation_markers:A.chunk+=''.join(f"[{A}]"for A in A.pending_citation_markers);A.pending_citation_markers=[]
	if A.chunk:await ctx.emit_delta(A.chunk);A.chunk='';A.chunk_count=0
async def handle_thinking_block_start(ctx):B=ctx;await B.status.thinking();A=B.state.thinking;A.is_active=_C;A.start_time=time.time();A.message='';A.signature='';A.stream_start_idx=len(B.final_message)
async def handle_redacted_thinking_block_start(ctx):await ctx.status.thinking();ctx.state.thinking.is_active=_C
async def handle_thinking_delta(delta,ctx):
	A=ctx;B=A.state.thinking;C=getattr(delta,_Q,'');B.message+=C
	if C:
		D=A.pipe._format_thinking_block(B.message,duration=_A);await A.update_content_block(B.last_block,D,progress=_C);B.last_block=D;E=C.strip()
		if E and getattr((A.user or{}).get(_L),'THINKING_DISPLAY',_A)==_CV:await A.status.thinking(E)
def handle_signature_delta(delta,ctx):ctx.state.thinking.signature+=getattr(delta,_Cg,'')or''
async def handle_thinking_block_stop(content_type,ctx):
	C=ctx;B=content_type;A=C.state.thinking
	if not A.is_active or B not in(_Q,_Aa):return
	if B==_Q and(A.message or A.signature):D=time.time()-(A.start_time or time.time());E=C.pipe._format_thinking_block(A.message,D,signature=A.signature);await C.update_content_block(A.last_block,E);A.last_block='';logger.debug('Finalized thinking block (%d chars, %.1fs, sig=%dc)',len(A.message),D,len(A.signature))
	elif B==_Aa:logger.debug('Redacted thinking block completed (preserved by SDK)')
	A.is_active=_D;A.message='';A.signature='';A.stream_start_idx=-1
async def handle_compaction_block_start(ctx):A=ctx;A.state.compaction.content='';A.state.compaction.last_block='';await A.status.compacting();logger.info('Compaction block started')
async def handle_compaction_delta(delta,ctx):B=ctx;A=B.state.compaction;A.content+=getattr(delta,_E,'');C=B.pipe._format_compaction_block(A.content);await B.update_content_block(A.last_block,C,progress=_C);A.last_block=C
async def handle_compaction_block_stop(ctx):A=ctx.state.compaction.content;logger.info('Compaction summary complete: %d chars',len(A));await ctx.status.activity(f"📦 Context compacted ({len(A)} chars summary)")
OWUI_WAITING_TOOL_IDS=frozenset({_Eh,'builtin:delegate_task',_Ei})
UPLOADED_FILE_PATH_RE=re.compile('/api/v1/files/.*|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',re.DOTALL)
def _machine_wait_limit(name,args,tool):
	B=str((tool or{}).get(_AQ)or'')
	if name not in(_A7,_DB)or not B.startswith(('machine:',_Ej)):return 0
	try:A=float(args['wait'])
	except(KeyError,TypeError,ValueError):A=300
	return min(max(A,0),300)+15
class MachineOffline(Exception):0
async def _run_tool(tool,args,offline):
	D=tool;A=offline;B=D.get(_AQ)
	if B in A:raise MachineOffline(A[B])
	C=await D[_h](**args)
	if D.get(_B)in(_C9,'external')and isinstance(C,tuple)and len(C)==2:
		E,F=C
		if F is _A and isinstance(E,dict)and E.get(_Ch)=='tether_unavailable':A[B]=f"The computer is offline ({E.get(_AR)}). Do not call its tools again in this reply; answer without them.";raise MachineOffline(A[B])
	return C
def _guard_tools(tools,offline):return{B:{**A,_h:lambda _tool=A,**A:_run_tool(_tool,A,offline)}for(B,A)in tools.items()if isinstance(A,dict)and A.get(_h)}
def _prepare_tool_call(name,tool,args):
	C='file_tool';B=tool;A=args;A=A if isinstance(A,dict)else{}
	if name==_DA and B.get(_B)==_C9 and UPLOADED_FILE_PATH_RE.fullmatch(str(A.get(_B1,''))):
		if not B.get(C):return B,A,'Error: Uploaded file display is not available.'
		B=B[C]
	A,D=_filter_tool_args(B,A);return B,A,D
def _unwrap_params(tool_entry,args):
	C=tool_entry;A=args;D=C if isinstance(C,dict)else{}
	if not isinstance(A,dict)or[A for A in A if not A.startswith('__')]!=[_AF]:return A
	E=((D.get(_Ci)or{}).get(_Cj)or{}).get(_A4)
	if not isinstance(E,dict):return A
	if _AF in E and D.get(_AQ)!=f"builtin:{OWUI_CALL_TOOL_NAME}":return A
	B=A[_AF]
	if isinstance(B,str):
		try:B=json.loads(B)
		except ValueError:return A
	if not isinstance(B,dict):return A
	return{**B,**{A:B for(A,B)in A.items()if A!=_AF}}
def _filter_tool_args(tool_entry,args):
	B=tool_entry;A=args
	if not isinstance(A,dict)or not A:return A if isinstance(A,dict)else{},_A
	if isinstance(B,dict)and B.get(_B)=='mcp':return A,_A
	C=(B or{}).get(_Ci)if isinstance(B,dict)else _A
	if not isinstance(C,dict):return A,_A
	D=C.get(_Cj)
	if not isinstance(D,dict)or not isinstance(D.get(_A4),dict):return A,_A
	E=D[_A4].keys();G={A:B for(A,B)in A.items()if A in E};F=[A for A in A if A not in E];H=[A for A in F if not A.startswith('__')]
	if H and B.get(_B)=='builtin':return G,f"Error: {C.get(_H,_o)} does not take {_AP.join(H)}. Its arguments are: {_AP.join(E)or'none'}."
	if F:logger.warning("Tool '%s': dropped undeclared argument(s) %s not in its schema",C.get(_H,_o),F)
	return G,_A
def _call_tool_error(message,offered):
	B=message;A=offered
	if A and OWUI_CALL_TOOL_NAME not in A:return f"{B} {unavailable_tool_message(OWUI_CALL_TOOL_NAME,A)}"
	return B
def _is_replaced(name,offered):A=offered;B=OWUI_NATIVE_REPLACEMENTS.get(name);return bool(A and B in A and name not in A)
def _resolve_owui_call_tool(tool_input,tools,offered=_A):
	F=tools;E=offered;C=tool_input
	try:
		if not isinstance(C,dict)or set(C)!={_S,_AF}:raise ValueError('call_tool requires tool_name and params.')
		A,B=C[_S],C[_AF]
		if A==OWUI_CALL_TOOL_NAME:
			D=json.loads(B)if isinstance(B,str)and B.strip()else B
			if isinstance(D,dict)and set(D)=={_S,_AF}:A,B=D[_S],D[_AF]
		if not isinstance(A,str)or not A.strip():raise ValueError('tool_name must be a non-empty string.')
		if A in{OWUI_SEARCH_TOOL_NAME,OWUI_CALL_TOOL_NAME}:raise ValueError('call_tool cannot invoke search_tools or itself.')
		if _is_replaced(A,E):raise ValueError(unavailable_tool_message(A,E))
		if A not in F:raise ValueError(f'Tool "{A}" is not available. Search for an available tool.')
		if isinstance(B,str):B=json.loads(B)if B.strip()else{}
		if not isinstance(B,dict):raise ValueError('params must decode to a JSON object.')
	except(TypeError,ValueError)as G:return OWUI_CALL_TOOL_NAME,{},_call_tool_error(f"Error: {G}",E)
	return A,_unwrap_params(F[A],B),_A
def _owui_call_tool_batch(tool_input):
	B='calls';A=tool_input
	if isinstance(A,dict)and B in A:return A[B]if set(A)=={B}and isinstance(A[B],list)else[]
class OwuiToolBatch(list):
	def combined(A,texts):return json.dumps({_DV:[{_S:A[_S],_P:A[_P],_K:B}for(A,B)in zip(A,texts)]},ensure_ascii=_D)
async def _run_owui_call_tool_batch(entries,tools,offered=_A,offline=_A):
	I=tools;H=offered;G=entries;E=offline
	if not G:return _call_tool_error('Error: call_tool requires a non-empty calls array.',H)
	if any(not isinstance(A,dict)or set(A)!={_S,_AF}for A in G):return _call_tool_error('Error: Each call requires tool_name and params.',H)
	J=OwuiToolBatch();E={}if E is _A else E
	for K in G:
		F,A,C=_resolve_owui_call_tool(K,I,H);B=I.get(F)or{};A,L,N=split_owui_call_metadata(A)
		if not C and B.get(_h):B,A,C=_prepare_tool_call(F,B,A)
		D={_S:F if not C else K[_S],_z:B,_W:A if isinstance(A,dict)else{},_BQ:L if B.get(_BR)else _A,_Ac:time.time()}
		if C or not B.get(_h):D.update(status=_B2,output=C or f'Error: Tool "{F}" cannot run here.')
		else:
			try:D.update(status=_A8,output=await _run_tool(B,A,E))
			except Exception as M:D.update(status=_B2,output=f"Error: {M}")
		D[_B3]=time.time();J.append(D)
	return J
async def handle_tool_use_block_start(content_block,ctx):
	C=ctx;A=content_block;B=C.state.tool_use;D=C.state.server_tool;E=getattr(A,_H,_j);logger.debug('🔧 Tool use block started: %s',E)
	if D.in_code_execution and D.is_web_filtering:D.is_web_filtering=_D;D.has_user_tools=_C
	G=getattr(A,_Aj,_A);H=G.get(_B)if isinstance(G,dict)else getattr(G,_B,_A)
	if H and H!=_DN:B.programmatic_ids.add(getattr(A,_G,''))
	F=getattr(A,_J,_A)or{};B.tool_name_at_start=E;B.tool_id_at_start=getattr(A,_G,'');B.input_buffer=''
	if F:logger.debug('🔧 Tool input pre-populated at start: %d key(s)',len(F));B.tools_buffer=json.dumps({_B:A.type,_G:A.id,_H:A.name,_J:F},ensure_ascii=_D)
	else:B.tools_buffer=f'{{"type": "{A.type}", "id": "{A.id}", "name": "{A.name}", "input": '
	if not D.in_code_execution:await C.status.running_tool(E);I=C.pipe._format_tool_result_block(B.tool_id_at_start,E,F or{},'',done=_D);B.progress_blocks[B.tool_id_at_start]=I;J=C.pipe._append_block_to_text(C.text(),I);await C.emit_replace(J)
async def handle_client_tool_input_delta(partial,ctx):
	C=partial;B=ctx;A=B.state.tool_use;A.tools_buffer+=C;A.input_buffer+=C
	if B.state.server_tool.in_code_execution:return
	if A.tool_id_at_start not in A.progress_blocks:return
	D=B.pipe._try_parse_partial_json(A.input_buffer)
	if D is _A:return
	F=A.progress_blocks[A.tool_id_at_start];E=B.pipe._format_tool_result_block(A.tool_id_at_start,A.tool_name_at_start,D,'',done=_D);G=B.text().replace(F,E,1);A.progress_blocks[A.tool_id_at_start]=E;await B.emit_replace(G,progress=_C)
async def handle_tool_use_block_stop(ctx):
	a='approval_review';F=ctx;M=F.state.tool_use;G=F.pipe;D=F.tools;b=F.builtin_tools;c=F.api_tool_names;N=getattr(F,'offered_tool_names',_A)or set();O=getattr(F,'offline_machines',_A)
	if O is _A:O={}
	J=M.running_tasks;d=F.emit_delta;U=F.event_emitter;K=M.tools_buffer
	if not K:return
	try:json.loads(K);logger.debug(' tools_buffer already valid JSON (%dc)',len(K))
	except json.JSONDecodeError:
		if K.rstrip().endswith('"input":')or K.rstrip().endswith('"input": '):K+=' {}';logger.debug(' Added empty input object')
		K+='}';logger.debug(' Closed tools_buffer in content_block_stop')
	logger.debug('Parsed tool call (%dc)',len(K))
	try:
		C=json.loads(K);A=C.get(_H,'');B=C.get(_J,{});P=_A;H=_A
		if D and(D.get(A)or{}).get(_AQ)==f"builtin:{OWUI_CALL_TOOL_NAME}":
			Q=_unwrap_params(D[A],B)
			if Q is not B:B=C[_DW]=Q
			H=_owui_call_tool_batch(B)
			if H is not _A and len(H)==1:B,H=H[0],_A
			if H and getattr(F,_BS,_A)is not _A:
				e,R,f=_resolve_owui_call_tool(H[0],D,N)
				if not f:R,l,m=split_owui_call_metadata(R);F.items.dispatched(C.get(_G),e,R)
			if H is _A:
				A,B,P=_resolve_owui_call_tool(B,D,N)
				if not P and getattr(F,_BS,_A)is not _A:F.items.dispatched(C.get(_G),A,B)
		E=D.get(A)if D else _A
		if not(E and E.get(_h)):E=b.get(A)or E
		V=_D
		if E and E.get(_h)and C.get(_H)==A:Q=_unwrap_params(E,B);V=Q is not B;B=Q
		if isinstance(E,dict)and(E.get(_BR)or E.get(a)):
			B,W,g=split_owui_call_metadata(B)
			if C.get(_H)==A:C[_J]=split_owui_call_metadata(C.get(_J))[0]
			if E.get(a):C[_Ek]=g is not _D
			if W and E.get(_BR)and getattr(F,_BS,_A)is not _A:F.items.call_labels(C.get(_G),W,B)
		if V:C[_DW]=B
		if H is not _A:
			X=[_resolve_owui_call_tool(A,D,N)[:2]for A in H];Y=sum(_machine_wait_limit(A,B,D.get(A))for(A,B)in X);S=_A
			if any((D.get(A)or{}).get(_AQ)in OWUI_WAITING_TOOL_IDS for(A,B)in X):S=float('inf')
			elif Y:S=G.valves.TOOL_CALL_TIMEOUT+Y
			I=asyncio.create_task(G._await_tool_task_result(C,_run_owui_call_tool_batch(H,D,N,O),timeout_s=S));J.append(I)
		elif P or _is_replaced(A,N):
			if not P:logger.info("Tool '%s' replaced by '%s': returning a pointer",A,OWUI_NATIVE_REPLACEMENTS[A]);P=json.dumps({_AR:unavailable_tool_message(A,N)},ensure_ascii=_D)
			async def h(message=P):return message
			I=asyncio.create_task(G._await_tool_task_result(C,h()));J.append(I)
		elif A==_A6 and G.valves.ENABLE_BASH_TOOL and D and _A7 in D:L=B if isinstance(B,dict)else{};C[_CA]=A,L,{_B:_C9};I=asyncio.create_task(G._await_tool_task_result(C,G._dispatch_bash_tool(L,_guard_tools(D,O),U),timeout_s=G.valves.BASH_TOOL_TIMEOUT+15));J.append(I);logger.debug('🚀 Started bash bridge → run_command (task #%d)',len(J))
		elif A==_BD and G.valves.ENABLE_TEXT_EDITOR_TOOL and D and _Aq in D and _Ap in D:L=B if isinstance(B,dict)else{};C[_CA]=A,L,{_B:_C9};I=asyncio.create_task(G._await_tool_task_result(C,G._dispatch_text_editor_tool(L,_guard_tools(D,O),U),timeout_s=G.valves.BASH_TOOL_TIMEOUT+15));J.append(I);logger.debug('🚀 Started text_editor bridge (cmd=%s, task #%d)',L.get(_Ak,_o),len(J))
		elif E and E.get(_h):
			E,L,T=_prepare_tool_call(A,E,B)
			if T:
				async def i(message=T):return message
				Z=i()
			else:C[_CA]=A,L,E;Z=_run_tool(E,L,O)
			I=asyncio.create_task(G._await_tool_task_result(C,Z,ask=not T));J.append(I);logger.debug("🚀 Started immediate execution for tool '%s' (task #%d)",A,len(J))
		elif A in c:
			logger.info("🔄 API tool passthrough for '%s': returning tool input as response",A)
			if M.text_before_passthrough is _A:M.text_before_passthrough=F.text()
			M.passthrough_calls.append({_G:C.get(_G)or M.tool_id_at_start,_B:_A0,_A0:{_H:A,_W:json.dumps(B if isinstance(B,dict)else{},ensure_ascii=_D)}});await d(json.dumps(B,ensure_ascii=_D));M.api_passthrough=_C
		else:
			logger.warning("Tool '%s' not found in __tools__ or builtin_tools",A)
			async def j(tn=A):return json.dumps({_AR:unavailable_tool_message(tn,N)},ensure_ascii=_D)
			I=asyncio.create_task(G._await_tool_task_result(C,j()));J.append(I)
	except Exception as k:logger.error('Failed to start tool execution: %s',k)
	M.tools_buffer=''
TEXT_EXTENSIONS={'.md','.txt','.csv','.json','.xml','.yaml','.yml','.toml','.ini','.cfg','.log','.rst','.html','.htm','.css'}
EXT_TO_LANG={'.py':_AK,'.js':'javascript','.ts':'typescript','.sh':_A6,'.sql':'sql','.r':'r','.rb':'ruby','.java':'java','.c':'c','.cpp':'cpp','.go':'go','.rs':'rust'}
SERVER_TOOLS_TO_PERSIST=_f,_y,_i,_BC,_B_,_Bi,_Bj,_Ao
async def _finalize_open_code_block(ctx):
	B=ctx;A=B.state.server_tool
	if not A.current_code:return
	C=time.time()-A.start_time if A.start_time else _A;D=B.pipe._format_code_execution_block(A.current_code,A.current_lang,done=_C,duration=C);await B.update_content_block(A.last_block,D);A.last_block=''
async def handle_server_tool_use_block_start(content_block,ctx):
	D=content_block;B=ctx;A=B.state.server_tool;C=getattr(D,_H,'');A.active_name=C;A.active_id=getattr(D,_G,'');A.input_buffer='';logger.debug('Server tool started: %s (ID: %s)',A.active_name,A.active_id);A.start_time=_A
	if C in(_f,_y):
		if A.in_code_execution:A.had_web_tools=_C
	elif C==_i:await B.status.running_code();await _finalize_open_code_block(B);A.in_code_execution=_C;A.is_web_filtering=_C;A.has_user_tools=_D;A.had_web_tools=_D;A.tool_calls_info=[];A.stream_start_idx=len(B.final_message);A.current_code='';A.current_lang=_AK;A.start_time=time.time()
	elif C in(_BC,_B_):
		if C==_BC:await B.status.running_command()
		else:await B.status.editing_file()
		await _finalize_open_code_block(B);A.current_code='';A.current_lang=_A6 if C==_BC else _AK;A.start_time=time.time()
	elif C==_Ao:await B.status.consulting_advisor()
async def _stream_code_preview(ctx,code,lang):B=ctx;A=B.state.server_tool;A.current_code=code;A.current_lang=lang;C=B.pipe._format_code_execution_block(code,lang);await B.update_content_block(A.last_block,C,progress=_C);A.last_block=C
def _shows_code_preview(server_tool):A=server_tool;return not A.is_web_filtering or not A.had_web_tools
async def handle_server_tool_input_delta(partial,ctx):
	C=ctx;B=C.state.server_tool;B.input_buffer+=partial;D=B.active_name
	try:A=json.loads(B.input_buffer)
	except(json.JSONDecodeError,ValueError):return
	if D==_f:
		E=A.get(_Bt)
		if E:
			await C.status.searching_web(E)
			if E!=C.state.text.current_search_query:logger.debug('Web search query complete (%dc)',len(E));C.state.text.current_search_query=E
	elif D==_y:
		if A.get(_l):await C.status.fetching_url(A[_l])
	elif D==_i:
		if _Ch in A:
			B.code_execution_code=A[_Ch]
			if _shows_code_preview(B):await _stream_code_preview(C,A[_Ch],A.get('language',_AK))
	elif D==_BC:
		if _Ak in A:
			B.bash_command=A[_Ak];logger.debug('Bash execution command (%dc)',len(B.bash_command))
			if _shows_code_preview(B):await _stream_code_preview(C,A[_Ak],_A6)
	elif D==_B_:
		if _Ak in A:B.text_editor_command=A[_Ak]
		if _B1 in A:B.text_editor_file_path=A[_B1]
		if _DX in A:
			B.text_editor_file_content=A[_DX]
			if B.text_editor_command==_Ck and B.text_editor_file_content:
				F=os.path.splitext(B.text_editor_file_path)[1].lower()if B.text_editor_file_path else''
				if F not in TEXT_EXTENSIONS:await _stream_code_preview(C,B.text_editor_file_content,EXT_TO_LANG.get(F,_AK))
	elif D in(_Bi,_Bj):
		if _Bt in A:logger.debug('Tool search query (%dc)',len(str(A[_Bt])));await C.status.searching_tools(A[_Bt])
def _capture_last_code(server_tool):
	A=server_tool;D=A.active_name;C='';B=''
	if D==_BC and A.bash_command:C=_A6;B=A.bash_command
	elif D==_B_ and A.text_editor_command==_Ck and A.text_editor_file_content:E=os.path.splitext(A.text_editor_file_path)[1].lower()if A.text_editor_file_path else'';B=A.text_editor_file_content;C=_El if E in TEXT_EXTENSIONS else EXT_TO_LANG.get(E,_AK)
	elif D==_i and A.code_execution_code:C=_AK;B=A.code_execution_code
	if B:A.last_code_language=C;A.last_code_content=B
async def handle_server_tool_use_block_stop(ctx):
	B=ctx;A=B.state.server_tool;logger.debug('Server tool block stopped: %s',A.active_name);_capture_last_code(A)
	if A.active_name in SERVER_TOOLS_TO_PERSIST and A.active_id:
		try:C=json.loads(A.input_buffer)if A.input_buffer else{}
		except(json.JSONDecodeError,ValueError):C={}
		D=bool(B.state.tool_use.progress_blocks);E=B.pipe._format_server_tool_use_block(tool_name=A.active_name,tool_use_id=A.active_id,tool_input=C,after_client=D);await B.emit_block(E);A.use_carriers[A.active_id]={_AG:E,_S:A.active_name,_BT:C,_v:D}
	A.active_name=_A;A.active_id=_A;A.input_buffer='';A.text_editor_file_content='';A.text_editor_file_path='';A.text_editor_command='';A.bash_command='';A.code_execution_code=''
def _suppressed_as_web_filtering(server_tool):A=server_tool;return A.is_web_filtering and A.had_web_tools
async def _download_links_for(files_output,ctx):
	A=ctx;C=[];D=[]
	for E in files_output or[]:
		F=E.get(_CB)if isinstance(E,dict)else getattr(E,_CB,_A)
		if not F:continue
		B=await A.pipe._save_output_file(file_id=F,api_key=A.api_key,user_id=A.user.get(_G,_j))
		if B is _A:C.append(f"⚠️ Failed to download file {F}");continue
		D.append(B);G=os.environ.get('WEBUI_URL','');C.append(f"[📥 {B[_H]}]({G}/api/v1/files/{B[_G]}/content)")
	if D:await A.emit_event({_B:_AH,_N:{_AH:D}})
	return C
async def _handle_bash_result(content_block,ctx):
	D=content_block;B=ctx;A=B.state.server_tool;logger.debug('Processing bash_code_execution_tool_result');await B.pipe._persist_server_tool_result(D,_DS,B.emit_delta,summary_text='🖥️ bash result');C=getattr(D,_E,_A)
	if not C:return
	if getattr(C,_B,'')=='bash_code_execution_tool_result_error':E=getattr(C,_w,_j);logger.warning('bash_code_execution error: %s',E);await B.emit_block(f"⚠️ Code execution error: {E}");A.last_code_content='';return
	F=getattr(C,_BU,'');G=getattr(C,_BV,'');H=getattr(C,_Cl,_A);I=await _download_links_for(getattr(C,_E,[]),B)
	if not(F or G or H is not _A or I):return
	if _suppressed_as_web_filtering(A):logger.debug('Suppressed bash code execution block (web filtering)')
	else:J=time.time()-A.start_time if A.start_time else _A;K=B.pipe._format_code_execution_block(A.last_code_content,_A6,done=_C,duration=J,stdout=F,stderr=G,return_code=H,download_links=I);await B.update_content_block(A.last_block,K);A.last_block=''
	A.last_code_content=''
async def _handle_text_editor_result(content_block,ctx):
	E=content_block;B=ctx;A=B.state.server_tool;logger.debug('Processing text_editor_code_execution_tool_result');await B.pipe._persist_server_tool_result(E,_DT,B.emit_delta,summary_text='✏️ text_editor result');C=getattr(E,_E,_A)
	if not C:return
	D=getattr(C,_B,'');logger.debug('Text editor result type: %s',D)
	if D=='text_editor_code_execution_tool_result_error':F=getattr(C,_w,_j);logger.warning('text_editor_code_execution error: %s',F);await B.emit_block(f"⚠️ Text editor error: {F}");A.last_code_content='';return
	if _suppressed_as_web_filtering(A):logger.debug('Suppressed text editor block (web filtering)');A.last_code_content=''
	elif D=='text_editor_code_execution_create_result':
		if A.last_code_content and A.last_code_language==_El:await B.emit_delta(f"\n\n{A.last_code_content}\n\n");A.last_code_content='';A.last_code_language=''
		elif A.last_code_content:H=time.time()-A.start_time if A.start_time else _A;I=B.pipe._format_code_execution_block(A.last_code_content,A.last_code_language or _AK,done=_C,duration=H);await B.update_content_block(A.last_block,I);A.last_block='';A.last_code_content=''
	elif D=='text_editor_code_execution_view_result':
		G=getattr(C,_E,'')
		if G:await B.emit_delta(f"""
<details>
<summary>📄 File Content</summary>

```
{G}
```
</details>
""")
async def _handle_generic_code_result(content_block,ctx):
	J=content_block;C=ctx;A=C.state.server_tool;logger.debug('Processing code_execution_tool_result');await C.pipe._persist_server_tool_result(J,_DR,C.emit_delta,summary_text='🐍 code_execution result');B=getattr(J,_E,_A);D='';E='';F=_A;H=[]
	if B:
		I=isinstance(B,dict);L=B.get(_B,'')if I else getattr(B,_B,'')
		if L=='code_execution_tool_result_error':K=B.get(_w,_j)if I else getattr(B,_w,_j);logger.warning('code_execution error: %s',K);await C.emit_block(f"⚠️ Code execution error: {K}");A.last_code_content='';A.in_code_execution=_D;A.is_web_filtering=_D;return
		if I:D=B.get(_BU,'');E=B.get(_BV,'');F=B.get(_Cl,_A);G=B.get(_E,[])or[]
		else:D=getattr(B,_BU,'');E=getattr(B,_BV,'');F=getattr(B,_Cl,_A);G=getattr(B,_E,[])or[]
		if G:logger.debug('Found %d generic code_execution file outputs',len(G))
		H=await _download_links_for(G,C)
	M=D or E or F is not _A or A.tool_calls_info or H
	if _suppressed_as_web_filtering(A):logger.debug('Suppressed code_execution_tool_result (web filtering)');A.last_code_content=''
	elif M:N=time.time()-A.start_time if A.start_time else _A;O=C.pipe._format_code_execution_block(A.last_code_content or A.current_code,_AK,done=_C,duration=N,stdout=D,stderr=E,return_code=F,tool_calls_info=A.tool_calls_info,download_links=H);await C.update_content_block(A.last_block,O);A.last_block='';A.last_code_content=''
	A.end_code_execution()
_RESULT_HANDLERS={_DS:_handle_bash_result,_DT:_handle_text_editor_result,_DR:_handle_generic_code_result}
async def handle_code_execution_result_block_start(content_type,content_block,ctx):
	A=_RESULT_HANDLERS.get(content_type)
	if A:await A(content_block,ctx)
async def handle_web_tool_result_block_start(content_type,content_block,ctx):
	b='web_fetch_tool_error';a='web_search_tool_result_error';V=content_type;K=content_block;J=ctx;L=J.pipe;M=J.state.server_tool.use_carriers;N=J.update_content_block
	if V==_Bq:
		logger.debug(' Processing web search result event');D=getattr(K,_E,_A);B=getattr(K,_M,'')or'';C=_A
		if D and not isinstance(D,list):
			c=getattr(D,_B,'')
			if c==a:C=getattr(D,_w,_j)
		if C:
			W=f"⚠️ Web search error: {C}";logger.warning('web_search error: %s',C);S={_B:a,_w:C};A=M.pop(B,_A)if B else _A
			if A:F=L._format_server_tool_use_block(tool_name=A[_S],tool_use_id=B,tool_input=A[_BT],after_client=A.get(_v,_D),result_payload=S,result_block_type=_Bq,result_summary=W,result_display_body=f"**{W}** `{C}`");await N(A[_AG],F)
		elif D and isinstance(D,list)and len(D)>0:
			X=D[0]if D else _A;Y=getattr(X,_Al,'')if X else'';O=len(D)
			if Y and O>0:
				G=f"Found {O} results - {Y}"
				if O>1:G+=f" +{O-1} more"
			else:G='Web Search Complete'
			if B:
				T=[];Z=[]
				for P in D:
					if hasattr(P,_BW):Q=P.model_dump(exclude_none=_C)
					elif isinstance(P,dict):Q=P
					else:continue
					T.append(Q);d=Q.get(_Al)or'';U=Q.get(_l)or''
					if U:Z.append(f"- [{html.escape(d or U)}]({U})")
				H=_k.join(Z[:10])
				if G:H=f"**{G}**\n\n{H}"if H else f"**{G}**"
				await J.status.web_search_done([A.get(_l)for A in T if A.get(_l)],query=J.state.text.current_search_query);A=M.pop(B,_A)
				if A:F=L._format_server_tool_use_block(tool_name=A[_S],tool_use_id=B,tool_input=A[_BT],after_client=A.get(_v,_D),result_payload=T,result_block_type=_Bq,result_summary=G,result_display_body=H);await N(A[_AG],F)
		return
	if V==_Br:
		logger.debug('Processing web_fetch_tool_result');E=getattr(K,_E,_A);B=getattr(K,_M,'')or'';C=_A
		if E:
			e=getattr(E,_B,'')
			if e==b:C=getattr(E,_w,_j)
		if C:
			if B:
				S={_B:b,_w:C};A=M.pop(B,_A)
				if A:F=L._format_server_tool_use_block(tool_name=A[_S],tool_use_id=B,tool_input=A[_BT],after_client=A.get(_v,_D),result_payload=S,result_block_type=_Br,result_summary=f"🌐 Fetch failed: {C}",result_display_body=f"**🌐 Fetch failed:** `{C}`");await N(A[_AG],F)
		elif B and E is not _A:
			if hasattr(E,_BW):I=E.model_dump(exclude_none=_C)
			elif isinstance(E,dict):I=E
			else:I=_A
			if I is not _A:
				R=I.get(_l)or''if isinstance(I,dict)else'';H=f"**🌐 URL fetched:** {R}"if R else'**🌐 URL fetched**';A=M.pop(B,_A)
				if A:F=L._format_server_tool_use_block(tool_name=A[_S],tool_use_id=B,tool_input=A[_BT],after_client=A.get(_v,_D),result_payload=I,result_block_type=_Br,result_summary=f"🌐 URL fetched: {R}"if R else'🌐 URL fetched',result_display_body=H);await N(A[_AG],F)
def _serialize_content_payload(content):
	A=content
	if A is not _A:
		if hasattr(A,_BW):
			try:return A.model_dump(exclude_none=_C,mode='json')
			except Exception:
				try:return A.model_dump(exclude_none=_C)
				except Exception:return
		if isinstance(A,dict):return A
def _extract_advisor_text(content):
	A=content
	if A is _A:return''
	if isinstance(A,list):return''.join(_extract_advisor_text(A)for A in A)
	B=getattr(A,_F,_A)
	if B is _A and isinstance(A,dict):B=A.get(_F)
	return(B or'').strip()
async def handle_advisor_result_block_start(content_block,ctx):
	J=content_block;B=ctx;K=B.pipe;N=B.state.server_tool.use_carriers;O=B.update_content_block;R=B.emit_delta;logger.debug(' Processing advisor result event');F=getattr(J,_M,'')or'';A=getattr(J,_E,_A);H=getattr(A,_B,'')if A is not _A and hasattr(A,_B)else A.get(_B,'')if isinstance(A,dict)else'';L=_serialize_content_payload(A)or{}
	if H=='advisor_tool_result_error':I=getattr(A,_w,_j)if hasattr(A,_w)else A.get(_w,_j)if isinstance(A,dict)else _j;C=f"🧑‍⚖️ Advisor error: {I}";G=f"**{C}** `{html.escape(I)}`";logger.warning('advisor error: %s',I)
	elif H=='advisor_redacted_result':C='🧑\u200d⚖️ Advisor: (redacted)';G='**🧑\u200d⚖️ Advisor consulted** _(encrypted output; content is decrypted server-side on the next turn)_'
	else:D=_extract_advisor_text(A);logger.info('advisor result: inner_type=%s text_len=%d',H,len(D));M=D.strip().splitlines()[0]if D.strip()else'';C=f"🧑‍⚖️ Advisor: {M[:80]}"if M else'🧑\u200d⚖️ Advisor consulted';G=D.strip()if D.strip()else'**🧑\u200d⚖️ Advisor consulted** _(empty response)_'
	if F:
		E=N.pop(F,_A)
		if E:P=K._format_server_tool_use_block(tool_name=E[_S],tool_use_id=F,tool_input=E[_BT],after_client=E.get(_v,_D),result_payload=L,result_block_type=_DU,result_summary=C,result_display_body=G);await O(E[_AG],P)
		else:Q=K._format_server_tool_result_block(block_type=_DU,tool_use_id=F,content_payload=L,display_body=G,summary_text=C);await B.emit_block(Q)
async def handle_tool_search_result_block_start(content_block,ctx):
	J=content_block;C=ctx;K=C.pipe;M=C.state.server_tool.use_carriers;N=C.update_content_block;Q=C.emit_delta;logger.debug(' Processing tool search result event');E=getattr(J,_M,'')or'';B=getattr(J,_E,_A);I=[]
	if B:
		if hasattr(B,_BO):I=getattr(B,_BO,[])or[]
		elif isinstance(B,dict):I=B.get(_BO,[])or[]
	A=[]
	for F in I:
		if hasattr(F,_S):A.append(getattr(F,_S,_j))
		elif isinstance(F,dict):A.append(F.get(_S,_j))
	if A:G=f"🧰 Found {len(A)} tool(s): {_AP.join(A[:5])}"+(f" +{len(A)-5} more"if len(A)>5 else'')
	else:G='🧰 Tool search: no matching tools'
	L=G;H=_serialize_content_payload(B)
	if H is _A:H={_BO:[{_B:'tool_reference',_S:A}for A in A]}
	if E:
		D=M.pop(E,_A)
		if D:O=K._format_server_tool_use_block(tool_name=D[_S],tool_use_id=E,tool_input=D[_BT],after_client=D.get(_v,_D),result_payload=H,result_block_type=_C8,result_summary=G,result_display_body=L);await N(D[_AG],O)
		else:P=K._format_server_tool_result_block(block_type=_C8,tool_use_id=E,content_payload=H,display_body=L,summary_text=G);await C.emit_block(P)
class ModelPricing:
	RATES={_As:{_J:8.,_K:4e1,_AI:.2,_B5:16.,_B6:8e1},_BX:{_J:8.,_K:4e1,_AI:.2,_B5:16.,_B6:8e1},_Af:{_J:1e1,_K:5e1,_AI:.25},_BY:{_J:1e1,_K:5e1,_AI:.25},_At:{_J:1e1,_K:5e1},_BZ:{_J:1e1,_K:5e1},_Ag:{_J:4.,_K:2e1,_AI:.2},_AN:{_J:2.,_K:1e1,_AI:.1},_AM:{_J:4.,_K:2e1,_AI:.2,_B5:8.,_B6:4e1},_AB:{_J:2.,_K:1e1,_AI:.1},_Am:{_J:.1,_K:.5,_Cm:100000,_DZ:.5,_Da:2.5},_n:{_J:5.,_K:25.,_B5:1e1,_B6:5e1},_q:{_J:5.,_K:25.,_B5:1e1,_B6:5e1},_Ba:{_J:5.,_K:25.},_An:{_J:5.,_K:25.},_DY:{_J:5.,_K:25.},_AO:{_J:2.,_K:1e1},_B4:{_J:3.,_K:15.},'claude-sonnet-4-5':{_J:3.,_K:15.},_Bu:{_J:1.,_K:5.},'claude-opus-4-1':{_J:15.,_K:75.},'claude-opus-4':{_J:15.,_K:75.},'claude-sonnet-4':{_J:3.,_K:15.},'claude-haiku-3-5':{_J:.8,_K:4.},'claude-3-5-haiku':{_J:.8,_K:4.}};CACHE_WRITE_5M_MULTIPLIER=1.25;CACHE_WRITE_1H_MULTIPLIER=2.;CACHE_READ_MULTIPLIER=.1;US_RESIDENCY_MULTIPLIER=1.1;WEB_SEARCH_REQUEST_USD=.01;RATE_KEYS=_J,_K,_Cn,_Co,_AI,_B5,_B6,_Cm,_DZ,_Da,'long_cache_write_5m','long_cache_write_1h','long_cache_read';TOKEN_KEYS=_J,_K,_Cn,_Co,_AI
	def __init__(A,overrides_json=''):A._overrides=A._parse_overrides(overrides_json)
	@classmethod
	def _parse_overrides(F,raw):
		A=raw;A=(A or'').strip()
		if not A:return{}
		try:
			B=json.loads(A)
			if not isinstance(B,dict):raise ValueError('top level must be an object keyed by model id')
			C={}
			for(D,E)in B.items():
				if not isinstance(E,dict):raise ValueError(f"{D!r}: expected an object of rates")
				C[D]={A:float(B)for(A,B)in E.items()if A in F.RATE_KEYS and B is not _A}
			return C
		except(ValueError,TypeError)as G:logger.warning(f"Ignoring MODEL_PRICING_OVERRIDES: {G}");return{}
	@staticmethod
	def _normalize(model_name):return re.sub('-\\d{8}$','',model_name)
	def rates_for(B,model_name):
		C=model_name;D=B._normalize(C);E=B.RATES.get(C)or B.RATES.get(D);A=dict(E)if E else{};F=B._overrides.get(C)or B._overrides.get(D)
		if F:A.update(F)
		if _J not in A or _K not in A:return
		B._derive_cache_rates(A,'')
		if A.get(_Cm)and _DZ in A and _Da in A:B._derive_cache_rates(A,_Db)
		else:
			for G in[A for A in A if A.startswith(_Db)]:del A[G]
		return A
	@classmethod
	def _derive_cache_rates(C,rates,prefix):B=prefix;A=rates;D=A[f"{B}input"];A.setdefault(f"{B}cache_write_5m",D*C.CACHE_WRITE_5M_MULTIPLIER);A.setdefault(f"{B}cache_write_1h",D*C.CACHE_WRITE_1H_MULTIPLIER);A.setdefault(f"{B}cache_read",D*C.CACHE_READ_MULTIPLIER)
	@staticmethod
	def record_call(total_usage,*,input_tokens,output_tokens,cache_write_5m,cache_write_1h,cache_read):D=cache_read;C=cache_write_1h;B=cache_write_5m;A=input_tokens;total_usage.setdefault(_Cp,[]).append({_Cq:A+B+C+D,_J:A,_K:output_tokens,_Cn:B,_Co:C,_AI:D})
	@staticmethod
	def update_call_output(total_usage,output_tokens):
		A=total_usage.get(_Cp)
		if A:A[-1][_K]=output_tokens
	@staticmethod
	def record_billing_modifiers(usage,total_usage):
		B=total_usage;A=usage
		if not A:return
		if getattr(A,_Bk,_A)==_BI:
			C=B.get(_Cp)
			if C:C[-1][_BI]=_C
		if getattr(A,_EU,_A)=='us':B['_geo_us']=1
	def _call_rates(C,rates,*,fast,long):
		A=rates;D=_Db if long else'';B={B:A[f"{D}{B}"]for B in C.TOKEN_KEYS}
		if fast and _B5 in A and _B6 in A:E=A[_B5]/A[_J]if A[_J]else 1.;F=A[_B6]/A[_K]if A[_K]else 1.;B={A:B*(F if A==_K else E)for(A,B)in B.items()}
		return B
	def breakdown(B,model_name,total_usage):
		C=total_usage;D=B.rates_for(model_name)
		if not D:return
		F=C.get(_Dc,0);H=C.get(_Dd,0)
		if not F and not H:F=C.get(_Bv,0)
		N={_J:C.get(_Ay,0),_K:C.get(_B7,0),_Cn:F,_Co:H,_AI:C.get(_Bw,0)};G=dict.fromkeys(B.TOKEN_KEYS,.0);I=dict.fromkeys(B.TOKEN_KEYS,0);J=D.get(_Cm)
		for E in C.get(_Cp,()):
			K=bool(E.get(_BI));L=bool(J)and E.get(_Cq,0)>J
			if not K and not L:continue
			O=B._call_rates(D,fast=K,long=L)
			for A in B.TOKEN_KEYS:G[A]+=E.get(A,0)*O[A];I[A]+=E.get(A,0)
		P=B._call_rates(D,fast=_D,long=_D)
		for A in B.TOKEN_KEYS:G[A]+=max(N[A]-I[A],0)*P[A]
		Q=B.US_RESIDENCY_MULTIPLIER if C.get('_geo_us')else 1.;M={A:B*Q/1000000 for(A,B)in G.items()};M[_f]=C.get(_De,0)*B.WEB_SEARCH_REQUEST_USD;R={A:round(B,6)for(A,B)in M.items()};return{B:A for(B,A)in R.items()if A}
	def estimate(B,model_name,total_usage):
		A=B.breakdown(model_name,total_usage)
		if A is _A:return
		return round(sum(A.values()),6)
	@staticmethod
	def format_usd(cost):
		A=cost
		if A>=1:return f"${A:.2f}"
		if A>=.01:return f"${A:.3f}"
		return f"${A:.4f}"
ANTHROPIC_KEY='__anthropic__'
DETAIL_TYPE='anthropic.block'
DETAIL_FORMAT='anthropic-messages-v1'
REASONING_BLOCKS=_Q,_Aa
CALL_BLOCKS=_g,_Ab,'mcp_tool_use'
SUMMARY_LIMIT=8000
TEXT_RESYNC_SECONDS=2.
_DATA_IMAGE=re.compile('data:image/[a-z]+;base64,[A-Za-z0-9+/]+=*')
def _new_id(prefix):return f"{prefix}_{os.urandom(8).hex()}"
def _clone(value):return json.loads(json.dumps(value,ensure_ascii=_D,default=str))
def without_file_refs(value):
	A=value
	if isinstance(A,list):return[without_file_refs(A)for A in A if not _is_file_ref(A)]
	if isinstance(A,dict):return{B:_A if _is_file_ref(A)else without_file_refs(A)for(B,A)in A.items()}
	return A
def _is_file_ref(value):
	A=value
	if not isinstance(A,dict):return _D
	B=A.get(_x);return A.get(_B)==_Em or isinstance(B,dict)and B.get(_B)==_AY
def _is_result_block(block):A=block;return isinstance(A,dict)and str(A.get(_B)or'').endswith(_U)
def _is_call_block(block):A=block;return isinstance(A,dict)and(A.get(_B)in(*CALL_BLOCKS,_s)or _is_result_block(A))
def result_summary(block):
	C=block;B=C.get(_B,'');A=C.get(_E)
	if isinstance(A,dict)and str(A.get(_B,'')).endswith('_error'):return f"Error: {A.get(_w,_j)}"
	if B==_Bq and isinstance(A,list):F=[f"- {A.get(_Al)or A.get(_l)} ({A.get(_l)})"for A in A if isinstance(A,dict)];return _k.join(F)or'No results'
	if B==_Br and isinstance(A,dict):D=A.get(_E);G=D.get(_Al)if isinstance(D,dict)else _A;return f"{G or'Fetched'}: {A.get(_l,'')}"
	if isinstance(A,dict)and(_BU in A or _BV in A):H=_k.join(A for A in(A.get(_BU),A.get(_BV))if A);I='output encrypted by Anthropic'if A.get('encrypted_stdout')else'no output';return(H or f"({I}, exit code {A.get(_Cl)})")[:SUMMARY_LIMIT]
	if B==_C8 and isinstance(A,dict):J=[A.get(_S,'')for A in A.get(_BO)or[]if isinstance(A,dict)];return _AP.join(J)or'No tools found'
	if isinstance(A,str):return A[:SUMMARY_LIMIT]
	if isinstance(A,list):
		E=[A.get(_F,'')for A in A if isinstance(A,dict)and A.get(_B)==_F]
		if E:return _k.join(E)[:SUMMARY_LIMIT]
	if A is _A:return''
	return json.dumps(A,ensure_ascii=_D,default=str)[:SUMMARY_LIMIT]
def display_text(text):return _DATA_IMAGE.sub('[image]',text or'')
OWUI_CALL_METADATA=_En,_Df
def split_owui_call_metadata(tool_input):
	A=tool_input
	if not isinstance(A,dict)or not any(B in A for B in OWUI_CALL_METADATA):return A,_A,_A
	E={A:B for(A,B)in A.items()if A not in OWUI_CALL_METADATA};B=A.get(_En)
	if isinstance(B,dict)and all(isinstance(B.get(A),str)and 0<len(B[A].strip())<=120 for A in(_Cr,_A8)):B={A:B[A].strip()for A in(_Cr,_A8)}
	else:B=_A
	D=_A
	if _Df in A:C=A[_Df];F=isinstance(C,dict)and set(C)=={_t}and type(C[_t])is bool;D=C[_t]if F else _C
	return E,B,D
class _StoredBlock:
	def __init__(A,block):B=block;A.index='stored';A.content_block=A;A.type,A.id,A.name=B.get(_B),B.get(_G),B.get(_H)
class ItemStream:
	def __init__(A):A.queue=asyncio.Queue();A.items=[];A._blocks={};A._message=_A;A._calls={};A._client_called=_D;A._response=0;A._client_responses=set();A._last_finished=_A;A._attempt=0,{},{},_A;A.usage={}
	def _emit(A,event):A.queue.put_nowait(_clone(event))
	def _add(A,item):
		if item[_B]!=_B8 and A._after_output(len(A.items)):
			for B in A._calls.values():
				if _Bb not in B:B[_Bb]=A._append(A._open_output(B))
		return A._append(item)
	def _after_output(A,idx):return idx>0 and A.items[idx-1].get(_B)==_B8
	def _open_output(A,call):return{_G:_new_id('fco'),_B:_B8,_Ad:A.items[call[_A9]][_Ad],_P:_Cs,_K:[{_B:_CC,_F:''}]}
	def _append(A,item):B=len(A.items);A.items.append(item);A._emit({_B:'response.output_item.added',_Bc:B,'item':item});return B
	def _done(A,idx):A._emit({_B:'response.output_item.done',_Bc:idx,'item':A.items[idx]})
	def _close_message(A):
		if A._message is _A:return
		A.items[A._message][_P]=_A8;A._done(A._message);A._message=_A
	def _open_message(A):
		if A._message is _A:A._message=A._add({_G:_new_id('msg'),_B:_Z,_I:_R,_P:_Cs,_E:[]})
		return A._message
	def begin_response(A):A._close_message();A._client_called=_D;A._response+=1;A._blocks.clear();A._attempt=len(A.items),{A:dict(B)for(A,B)in A._calls.items()},{B:_clone(A.items[B])for C in A._calls.values()for B in(C[_A9],C.get(_Bb))if B is not _A},A._last_finished
	def rollback(A):
		C,D,G,A._last_finished=A._attempt
		for B in range(C,len(A.items)):A.items[B]={_G:A.items[B].get(_G)or _new_id('msg'),_B:_Z,_I:_R,_P:_A8,_E:[]};A._done(B)
		for(B,E)in G.items():
			if A.items[B]!=E:A.items[B]=E;A._done(B)
		if A._after_output(C):
			H=[A for A in D.values()if _Bb not in A]
			for(B,F)in zip(range(C,len(A.items)),H):A.items[B]=A._open_output(F);F[_Bb]=B;A._done(B)
		A._calls=D;A._message=_A;A._blocks.clear();A._client_called=_D
	def end_response(A):A._close_message()
	def on_start(A,event):
		H=event;F=getattr(H,_A3,_A);D=getattr(H,_CD,_A);C=getattr(F,_B,'')or''
		if C in REASONING_BLOCKS:A._close_message();B=A._add({_G:_new_id('rs'),_B:_Bd,_P:_Cs,_E:[],'summary':[]});A._blocks[D]=_Bd,B,time.time()
		elif C==_F:B=A._open_message();I=A.items[B][_E];I.append({_B:_Ct,_F:'',_Eo:[]});A._blocks[D]=_F,B,len(I)-1,time.monotonic()
		elif C in CALL_BLOCKS:
			A._close_message();G=getattr(F,_G,'')or _new_id(_B9);J=getattr(F,_H,'')or C;B=A._add({_G:_new_id('fc'),_B:_Cu,_Ad:G,_H:J,_W:'',_P:_Cs});E=C==_g;A._calls[G]={_A9:B,_Bx:E,_CE:A._response,_v:not E and A._client_called};A._client_called=A._client_called or E
			if E:A._client_responses.add(A._response)
			A._blocks[D]=_B9,B,G
		else:A._close_message();A._blocks[D]='other',_A,C
	def on_delta(A,event):
		F=event;C=A._blocks.get(getattr(F,_CD,_A));E=getattr(F,_u,_A)
		if C is _A or E is _A:return
		G,B=C[0],C[1];H=getattr(E,_B,'')
		if G==_Bd and H==_DP:
			D=getattr(E,_Q,'')or'';I=A.items[B][_E]
			if not I:I.append({_B:_Ep,_F:''})
			I[0][_F]+=D;A._emit({_B:'response.reasoning_text.delta',_CF:A.items[B][_G],_Bc:B,_Cv:0,_u:D})
		elif G==_F and H==_DO:
			D=getattr(E,_F,'')or'';J=A.items[B][_E][C[2]];J[_F]+=D;A._emit({_B:_Eq,_CF:A.items[B][_G],_Bc:B,_Cv:C[2],_u:D});K=time.monotonic()
			if K-C[3]>=TEXT_RESYNC_SECONDS:A._blocks[getattr(F,_CD,_A)]=*C[:3],K;A._emit({_B:'response.output_text.done',_CF:A.items[B][_G],_Bc:B,_Cv:C[2],_F:J[_F]})
		elif G==_B9 and H==_Cd:D=getattr(E,_DQ,'')or'';A.items[B][_W]+=D;A._emit({_B:'response.function_call_arguments.delta',_CF:A.items[B][_G],_Bc:B,_u:D})
	def on_stop(B,event,api_block):
		A=api_block;C=B._blocks.pop(getattr(event,_CD,_A),_A)
		if C is _A:return
		F=C[0]
		if F==_Bd:D=B.items[C[1]];H=(A or{}).get(_Q,'')or'';D.update(status=_A8,duration=max(1,round(time.time()-C[2])),content=[{_B:_Ep,_F:H}]if H else[],reasoning_details=[{_B:DETAIL_TYPE,_CG:DETAIL_FORMAT,_AG:A}]if A else[]);B._done(C[1])
		elif F==_F:
			if A is not _A:B.items[C[1]][_E][C[2]][_F]=A.get(_F,'')
		elif F==_B9:
			E=B._calls.get(C[2])
			if E is _A:return
			E[_Ae]=A;D=B.items[C[1]]
			if A is not _A:
				if _BR not in D and _CH not in E:D[_W]=json.dumps(A.get(_J,{}),ensure_ascii=_D)
				I={'v':1,_Ae:A,**({_v:_C}if E[_v]else{})};D[_Be]={_H:E.get(_CH,D[_H]),_W:{ANTHROPIC_KEY:I}}
			B._done(C[1])
		elif F=='other'and A is not _A:
			G=A.get(_M)
			if G and G in B._calls:B._finish_call(G,A,result_summary(A))
			else:B._inline(A)
	def add_block(A,block):B=block;C=_StoredBlock(B);A.on_start(C);A.on_stop(C,B)
	def call_labels(A,call_id,labels,arguments):
		C=arguments;B=A._calls.get(call_id)
		if B is _A:return
		D=A.items[B[_A9]];D[_BR]=labels;D[_W]=json.dumps(C if isinstance(C,dict)else{},ensure_ascii=_D);A._done(B[_A9])
	def dispatched(C,call_id,name,arguments):
		D=arguments;A=C._calls.get(call_id)
		if A is _A:return
		B=C.items[A[_A9]];A.setdefault(_CH,B[_H]);B.update(name=name,hidden=_D,arguments=json.dumps(D if isinstance(D,dict)else{},ensure_ascii=_D))
		if _Be in B:B[_Be][_H]=A[_CH]
		C._done(A[_A9])
	def started(A,call_id):
		B=A._calls.get(call_id)
		if B is not _A and _Ac not in A.items[B[_A9]]:A.items[B[_A9]][_Ac]=time.time();A._done(B[_A9])
	def tool_result(A,call_id,result_block,text,files=_A,embeds=_A):
		B=call_id
		if B in A._calls:A._finish_call(B,result_block,display_text(text),files=files,embeds=embeds)
	def batch_result(B,call_id,result_block,shown):
		F=shown;D=call_id
		if D not in B._calls or not F:return
		G=[]
		for A in F[1:]:
			E=_new_id(_B9);H={_G:_new_id('fc'),_B:_Cu,_Ad:E,_H:A[_H],_W:json.dumps(A[_W],ensure_ascii=_D),_P:A[_P],_Bs:_D,_Ac:A[_Ac],_B3:A[_B3],'duration':round(A[_B3]-A[_Ac],3),_Be:{_H:A[_H],_W:{ANTHROPIC_KEY:{'v':1,'batch_of':D}}}}
			if A.get(_BQ):H[_BR]=A[_BQ]
			B._done(B._add(H));G.append((E,A))
		C=F[0]
		if C.get(_BQ):B.items[B._calls[D][_A9]][_BR]=C[_BQ]
		B._finish_call(D,dict(result_block),display_text(C[_F]),status=C[_P],files=C.get(_AH),embeds=C.get(_Bf))
		for(E,A)in G:B._done(B._add({_G:_new_id('fco'),_B:_B8,_Ad:E,_P:_A8,_K:[{_B:_CC,_F:display_text(A[_F])}],**({_AH:A[_AH]}if A.get(_AH)else{}),**({_Bf:A[_Bf]}if A.get(_Bf)else{})}))
	def _finish_call(B,call_id,result,text,status=_A8,files=_A,embeds=_A):
		J=embeds;I=files;H=text;G=call_id;C=result;A=B._calls.pop(G);D=B.items[A[_A9]]
		if C is not _A and not A[_Bx]and A[_CE]!=B._response and A[_CE]in B._client_responses:A[_v]=_C
		E={'v':1}
		if C is not _A:
			C=dict(C)
			if C.get(_E)==H and isinstance(H,str):C.pop(_E)
			E[_Ae]=A.get(_Ae);E[_AA]=C
		elif A[_Bx]:E[_Ae]=A.get(_Ae)
		if A.get(_v):E[_v]=_C
		if _Bb in A:
			if C is not _A and not A[_Bx]and B._last_finished:E[_Dg]=B._last_finished
		elif C is not _A:B._last_finished=G
		D[_P]=status
		if _Ac in D:D[_B3]=time.time();D['duration']=round(D[_B3]-D[_Ac],3)
		D[_Be]={_H:A.get(_CH,D[_H]),_W:{ANTHROPIC_KEY:E}};B._done(A[_A9]);K={_G:_new_id('fco'),_B:_B8,_Ad:G,_P:_A8,_K:[{_B:_CC,_F:H}],**({_AH:I}if I else{}),**({_Bf:J}if J else{})};F=A.get(_Bb)
		if F is _A:F=B._add(K)
		else:B.items[F]={**K,_G:B.items[F][_G]}
		B._done(F)
	def _inline(A,block):C=block;B=C.get(_B,_AG);E='Context compacted'if B==_s else B;D=_new_id('inl');F=A._add({_G:_new_id('fc'),_B:_Cu,_Ad:D,_H:B,_W:'{}',_P:_A8,_Be:{_H:B,_W:{ANTHROPIC_KEY:{'v':1,_Ae:C}}}});A._done(F);G=A._add({_G:_new_id('fco'),_B:_B8,_Ad:D,_P:_A8,_K:[{_B:_CC,_F:E}]});A._done(G)
	def open_client_calls(A):return[A for(A,B)in A._calls.items()if B[_Bx]]
	def note(A,text):
		B=text
		if not B:return
		C=A._open_message();D=A.items[C][_E];D.append({_B:_Ct,_F:B,_Eo:[]});A._emit({_B:_Eq,_CF:A.items[C][_G],_Bc:C,_Cv:len(D)-1,_u:B})
	def finish(A,reason=''):
		B=reason;A._close_message();C=f"Not completed{': '+B if B else''}"
		for(D,E)in list(A._calls.items()):F={_B:_U,_M:D,_E:C,_AJ:_C};A._finish_call(D,F if E[_Bx]else _A,C,status=_B2)
		A._blocks.clear()
	def completed(A,usage=_A):A._emit({_B:'response.completed',_CE:{_G:_new_id('resp'),_K:[],_A5:usage or{}}})
def owui_messages(items):
	H=[];E=[];B=[];C=[];F=[]
	def J():
		if E or B or C:
			A={_I:_R,_E:_k.join(E)}
			if B:A[_BA]=list(B)
			if C:A[_Cw]=list(C)
			H.append(A)
		E.clear();B.clear();C.clear()
	def K():
		if F:J();H.extend(F);F.clear()
	for A in items:
		D=A.get(_B)
		if D!=_B8:K()
		if D==_Z:
			G=''.join(A.get(_F,'')for A in A.get(_E)or[]if A.get(_B)==_Ct)
			if G:E.append(G)
		elif D==_Cu:L=A.get(_Be)or A;I=L.get(_W,'{}');B.append({_G:A.get(_Ad,''),_B:_A0,_A0:{_H:L.get(_H,''),_W:I if isinstance(I,str)else json.dumps(I)}})
		elif D==_B8:G=''.join(A.get(_F,'')for A in A.get(_K)or[]if A.get(_B)==_CC);F.append({_I:_z,_CI:A.get(_Ad,''),_E:G})
		elif D==_Bd:C.extend(A for A in A.get(_Cw)or[]if isinstance(A,dict))
	K();J();return H
def _loads(arguments):
	A=arguments
	if isinstance(A,dict):return A
	try:return json.loads(A or'{}')
	except(TypeError,ValueError):return{}
def _tool_text(content):
	A=content
	if isinstance(A,str):return A
	if isinstance(A,list):return''.join(A.get(_F,'')for A in A if isinstance(A,dict))
	return''
def _api_name(value,fallback):return re.sub('[^a-zA-Z0-9_-]','_',str(value or''))or fallback
def pair_tool_results(messages):
	G=messages;H=[];M=set();B=[]
	def I():A=[{_B:_U,_M:A,_AJ:_C,_E:'No result: the tool call was interrupted.'}for(B,A)in B];B.clear();return A
	for(J,C)in enumerate(G):
		E=C.get(_E);K=E if isinstance(E,list)else[]
		if C.get(_I)==_R:
			if B:H.append({_I:_c,_E:I()})
			for A in K:
				if A.get(_B)!=_g:continue
				N=A.get(_G)or'';Q=F=_api_name(N,_B9);O=1
				while F in M:O+=1;F=f"{Q}_{O}"
				M.add(F);A[_G]=F;A[_H]=_api_name(A.get(_H),'unknown_tool');B.append((N,F))
		elif C.get(_I)==_c:
			D=[]
			for A in K:
				if A.get(_B)==_U:
					L=next((B for B in B if B[0]==(A.get(_M)or'')),_A)
					if L is _A:logger.warning('Dropped a tool result without a call: %s',A.get(_M));continue
					B.remove(L);A[_M]=L[1]
				D.append(A)
			R=J+1<len(G)and any(A.get(_B)==_U for A in G[J+1].get(_E)or[]if isinstance(A,dict))
			if B and not(R and G[J+1].get(_I)==_c):
				if isinstance(E,str):D=[{_B:_F,_F:E}]if E.strip()else[]
				P=sum(A.get(_B)==_U for A in D);C={**C,_E:D[:P]+I()+D[P:]}
			elif len(D)!=len(K):
				if not D:continue
				C={**C,_E:D}
		H.append(C)
	if B:H.append({_I:_c,_E:I()})
	return H
def is_item_run_start(message):A=message;return A.get(_I)==_R and bool(A.get(_BA)or A.get(_Cw))
def group_item_runs(messages):
	C=[];A=_A
	for B in messages:
		D=B.get(_I)
		if A is not _A and D in(_R,_z):A.append(B);continue
		A=_A
		if is_item_run_start(B):A=[B];C.append({_I:_Er,_O:A})
		else:C.append(B)
	return C
def open_calls_last(content):
	A=content;B={A.get(_M)for A in A};C={(A.get(_Aj)or{}).get(_AQ)for A in A if A.get(_B)==_g}-B-{_A}
	if not C:return A
	D={A[_G]for A in A if A.get(_G)and(A.get(_Aj)or{}).get(_AQ)in C}
	def E(block):
		A=block
		if A.get(_B)==_g:return 2
		C=A.get(_B)==_Ab and A.get(_G)not in B;return int(C or A.get(_G,A.get(_M))in D)
	return sorted(A,key=E)
def rebuild_run(messages):
	O=messages;K=[];C=_A;E=[];F=[];M={};P=set();Q=set();R={A[_CI]for A in O if A.get(_I)==_z and A.get(_CI)};S={}
	def T():
		nonlocal C,E
		if C:K.append({_I:_R,_E:open_calls_last(C)})
		if E:K.append({_I:_c,_E:E})
		C,E=_A,[]
	for G in O:
		U=G.get(_I)
		if U==_R:
			if E:T()
			if C is _A:C,F=list(F),[]
			for H in G.get(_Cw)or[]:
				if isinstance(H,dict)and H.get(_CG)==DETAIL_FORMAT and isinstance(H.get(_AG),dict):
					if H[_AG].get(_B)in REASONING_BLOCKS:C.append(H[_AG])
			N=G.get(_E)
			if isinstance(N,str)and N.strip():C.append({_B:_F,_F:N})
			for I in G.get(_BA)or[]:
				V=I.get(_A0)or{};L=_loads(V.get(_W));A=L.get(ANTHROPIC_KEY)if isinstance(L,dict)else _A
				if isinstance(A,dict):
					B=A.get(_Ae);D=without_file_refs(A.get(_AA))
					if not _is_call_block(B)or D and not _is_result_block(D):B=_A
					elif _is_result_block(B):B=without_file_refs(B)
					W=(B.get(_Aj)or{}).get(_AQ)if isinstance(B,dict)else _A
					if not B or W and W not in Q:P.add(I.get(_G,''));continue
					if D and A.get(_Dg)in R:S.setdefault(A[_Dg],[]).append(D);D=_A
					M[I.get(_G,'')]={**A,_Ae:B,_AA:D};Q.add(B.get(_G));C.append(B)
				else:M[I.get(_G,'')]=_A;C.append({_B:_g,_G:I.get(_G,''),_H:V.get(_H,''),_J:L if isinstance(L,dict)else{}})
		elif U==_z:
			J=G.get(_CI,'');R.discard(J)
			if J in P:continue
			A=M.get(J);B=(A or{}).get(_Ae)or{}
			if A is _A or B.get(_B)==_g:
				D=dict((A or{}).get(_AA)or{_B:_U,_M:J})
				if _E not in D:D[_E]=_tool_text(G.get(_E))
				E.append(D)
			elif A.get(_AA)and B:
				if A.get(_v):F.append(A[_AA])
				elif C is not _A:C.append(A[_AA])
			X=A is _A or B.get(_B)==_g or A.get(_v);(F if X or C is _A else C).extend(S.pop(J,[]))
	T()
	if F:K.append({_I:_R,_E:F})
	return _clone(K)
MESSAGE_THREADS_BETA='message-threads-2026-08-12'
def _without_cache_control(value):
	A=value
	if isinstance(A,dict):return{A:_without_cache_control(B)for(A,B)in A.items()if A!=_m}
	if isinstance(A,list):return[_without_cache_control(A)for A in A]
	return A
def _fingerprint(messages):return[json.dumps(_without_cache_control(A),sort_keys=_C,default=str,ensure_ascii=_D)for A in messages]
class MessageThread:
	def __init__(A):A.enabled=_C;A.threaded=_D;A._previous_id=_A;A._stored=[];A._pending=[]
	@staticmethod
	def supports(payload):A=payload;return _Bn not in A and _Bn not in(A.get(_Bo)or{})
	def request(A,payload):
		B=payload;A.threaded=_D
		if not A.enabled or not A.supports(B):return B
		D=B.get(_O)or[];G=_fingerprint(D);E=len(A._stored);I=A._previous_id is not _A and len(D)>E and G[:E]==A._stored and D[E].get(_I)==_R
		if I:C={A:B for(A,B)in B.items()if A not in(_A2,_A1)};C[_O]=A._cached_tail(D,E+1);H={_B:'continue',_Ec:A._previous_id}
		else:C=dict(B);H={_B:_Ck}
		F=list(B.get(_BN)or[])
		if MESSAGE_THREADS_BETA not in F:F.append(MESSAGE_THREADS_BETA)
		C[_BN]=F;C[_Bo]={**(B.get(_Bo)or{}),'thread':H};A._pending=G;A.threaded=_C;return C
	@staticmethod
	def _cached_tail(messages,start):
		D=messages;A=D[start:];E=next((A[_m]for B in reversed(D)if isinstance(B.get(_E),list)for A in B[_E]if isinstance(A,dict)and A.get(_m)),_A);G=any(isinstance(B,dict)and B.get(_m)for A in A if isinstance(A.get(_E),list)for B in A[_E])
		if E is _A or G or not A or not isinstance(A[-1].get(_E),list):return A
		H={A.get(_G)for B in D if isinstance(B.get(_E),list)for A in B[_E]if isinstance(A,dict)and A.get(_B)==_g and A.get(_Aj)};C=list(A[-1][_E])
		for F in range(len(C)-1,-1,-1):
			B=C[F]
			if isinstance(B,dict)and B.get(_B)not in(_Q,_Aa)and not B.get(_Aj)and B.get(_M)not in H:C[F]={**B,_m:dict(E)};return[*A[:-1],{**A[-1],_E:C}]
		return A
	def responded(A,message):
		B=message
		if not A.threaded:return
		D=getattr(B,_A5,_A);E=any(getattr(A,_B,_A)=='fallback_message'for A in getattr(D,'iterations',_A)or[]);F=getattr(B,_CJ,_A);C=getattr(B,_G,_A)
		if E or not C or F in(_A,_Cx,_a):A._previous_id=_A;A._stored=[];return
		A._previous_id=C;A._stored=A._pending
	def disable(A):A.enabled=_D;A.threaded=_D;A._previous_id=_A;A._stored=[]
class Pipe:
	API_VERSION='2026-10-21';_DEFAULT_API_BASE=_Es;MODEL_MAX_TOKENS_FALLBACK={_Ag:128000,_AN:128000,_AM:128000,_AB:128000,_n:128000,_q:128000,_Ba:128000,_An:128000,_DY:64000,_AO:128000,_B4:128000,_At:128000,_BZ:128000,_Af:128000,_BY:128000,_As:128000,_BX:128000,_Am:128000,_Bu:64000};MODEL_CONTEXT_LENGTH_FALLBACK={_Ag:1000000,_AN:1000000,_AM:1000000,_AB:1000000,_n:1000000,_AO:1000000,_At:1000000,_BZ:1000000,_Af:1000000,_BY:1000000,_As:1000000,_BX:1000000,_q:1000000,_Ba:1000000,_An:1000000,_B4:1000000,_Am:1000000};MODEL_CAPABILITY_OVERRIDES={_Ag:{_d:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_BK:_C,_AE:_D,_BL:_C},_AN:{_d:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_BK:_C,_AE:_D,_BL:_C},_As:{_d:_C,_BH:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_BK:_C,_AE:_D,_BL:_C},_BX:{_d:_C,_BH:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_BK:_C,_AE:_D,_BL:_C},_Af:{_d:_C,_e:_C,_V:_C,_X:_C,_AE:_D,_CK:_C},_BY:{_d:_C,_e:_C,_V:_C,_X:_C,_AE:_D,_CK:_C,_BL:_C},_At:{_d:_C,_e:_C,_V:_C,_X:_C,_CK:_C},_BZ:{_d:_C,_e:_C,_V:_C,_X:_C,_CK:_C},_Bu:{_X:_C},_DY:{_X:_C},_AM:{_d:_C,_BH:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_BK:_C,_AE:_D},_n:{_d:_C,_BH:_C,_EZ:_C,_e:_C,_V:_C,_X:_C,_Aw:_C},_AB:{_d:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_Aw:_C,_CW:_Dh,_AE:_D},_AO:{_d:_C,_e:_C,_V:_C,_X:_C,_Aw:_C},_Am:{_d:_C,_e:_C,_r:_C,_V:_C,_AC:_C,_AW:_C,_AX:_C,_X:_C,_Aw:_C,_Ca:_D},_q:{_d:_C,_e:_C,_V:_C,_X:_C},_Ba:{_d:_C,_e:_C,_V:_C,_X:_C},_An:{_d:_C,_e:_C,_V:_C,_X:_C},_B4:{_d:_C,_e:_C,_V:_C,_X:_C}};_api_capabilities_cache:Dict[str,dict]={};_api_capabilities_cache_ts:float=.0;_api_capabilities_cache_sig:str='';_capabilities_failed_ts:float=.0;CAPABILITIES_RETRY_SECONDS=600;CAPABILITIES_TIMEOUT_SECONDS=10;TOOL_CALL_TIMEOUT=120
	class Valves(BaseModel):ANTHROPIC_API_KEY:EncryptedStr=Field(default_factory=lambda:os.getenv(_CL,_Et),description='Anthropic API key. Defaults to the ANTHROPIC_API_KEY environment variable when set. Stored encrypted when WEBUI_SECRET_KEY is set.');ANTHROPIC_BASE_URL:str=Field(default=_Es,description="Custom base URL for the Anthropic API (e.g. a proxy, Azure, or an aws-external-anthropic 'Claude on AWS' endpoint).");ENABLED_MODELS:str=Field(default='',description="Comma-separated model ids to expose (e.g. 'claude-opus-4-8,claude-sonnet-5'). Bypasses /v1/models auto-discovery — required for endpoints without it (Azure, some proxies). Empty = auto-discover from the API.");MODEL_FILTER:str=Field(default='',description='Comma-separated model ids that appear in the model list. Entries with `*`, `?` or `[` are patterns (e.g. `claude-opus-*`); `!` hides matches (e.g. `!claude-*-4-*`). Only `!` entries = all models except those. Applies to ENABLED_MODELS too. OpenWebUI no longer knows hidden models: an old chat on one continues with another model without a notice. Empty = all.');NEWEST_MODELS:bool=Field(default=_D,description="Adds one entry per model family to the model list, e.g. 'Claude Opus (newest)', that always runs the newest Opus / Sonnet / Haiku / Fable model, so icon, access and list position are set up once. Behaviour and price can change whenever Anthropic releases a model. MODEL_FILTER `*-newest` shows only these entries.");ANTHROPIC_WORKSPACE_ID:str=Field(default='',description="AWS 'Claude on AWS' workspace id. When set, sent as the 'anthropic-workspace-id' header on every request. Required when ANTHROPIC_BASE_URL points at an aws-external-anthropic endpoint.");LEGACY_CHAT_MIGRATION:Literal[_AZ,'dry-run','on']=Field(default='dry-run',description="One-time upgrade of chats written before pipe 0.11 to OpenWebUI output items. dry-run: count what would change, on: convert, off: skip. Each runs once; the report (`anthropic_pipe_legacy_migration_*.json` in OpenWebUI's data dir) is the marker, delete it to run again. A turn is converted when the model gets the same messages afterwards; turns that carried the cache-diagnostics block or adjacent text blocks miss the prompt cache once.");ENABLE_FAST_MODE:bool=Field(default=_D,description='Enable Fast Mode (Fable 5.2, Opus 5.5 / 5). Up to 2.5x faster output at higher costs');ENABLE_MESSAGE_THREADS:bool=Field(default=_D,description='Message threads (beta): inside a tool loop, send only the new tool results instead of the whole conversation on every request. Smaller requests and a faster first token in long tool loops. Anthropic keeps the conversation in memory for up to 1 hour (not eligible for zero data retention). Not used together with compaction; falls back to full requests on any thread error.');REFUSAL_FALLBACK:Literal[_AZ,_C7,_AM,_n,_q,_AB,_AO,_Bu]=Field(default=_AZ,description="Retry server-side on another model when the safety classifier refuses a request, instead of returning the refusal. 'default' lets Anthropic pick the recommended model per refusal category; picking a model pins that one. Claude API only — ignored on Bedrock / Vertex / Foundry endpoints and for Haiku 5.5, which has no server-side fallback. A pinned model that Anthropic does not permit for the chat model counts as 'default'.");ENABLE_INTERLEAVED_THINKING:bool=Field(default=_C,description='Claude can generate thinking blocks between tool calls instead of only at the end.');WEB_SEARCH:bool=Field(default=_C,description="Anthropic web search replaces OpenWebUI's search_web / fetch_url. A model whose Web Search builtin tool is switched off cannot search, even with this on. The Web Search button forces a search for that message while thinking is off; with thinking on, or on models that reject a forced tool (e.g. Opus 5.6, Sonnet 5.6), Claude decides itself.");CODE_EXECUTION:bool=Field(default=_C,description="The Code Interpreter button turns on Anthropic code execution instead of OpenWebUI's execute_code. A model whose Code Interpreter builtin tool is switched off gets neither.");WEB_FETCH:bool=Field(default=_C,description='Allows Claude to fetch and analyze content from URLs.');MAX_TOOL_CALLS:int=Field(default=15,ge=1,le=9999,description='Maximum number of tool execution loops allowed per request.');MAX_RETRIES:int=Field(default=3,ge=0,le=50,json_schema_extra={_J:{_B:_CM}},description='Maximum number of retries for failed requests (due to rate limiting, transient errors or connection issues)');CACHE_CONTROL:Literal[_Bp,_Eu,_Ev,_Ew]=Field(default=_Ew,description='Cache control scope for prompts');CACHE_TTL:Literal[_Cy,_By]=Field(default=_Cy,description='How long should a cache be kept? 1 hour has increased costs');CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT:Literal[_Cz,_Cy,_By]=Field(default=_Cz,description='Separate cache lifetime for the tools array and system prompt. These rarely change between turns, so a 1 hour TTL usually pays off there even when messages stay at 5 minutes. Cache writes cost 1.25x at 5 minutes and 2x at 1 hour, so 1 hour needs ~3 reads to break even instead of 2.');MEMORY_REVIEW_MODEL:Literal[_Bu,_Am,_AO,_AB,_AN,_q,_n,_AM,_Ag,_Di]=Field(default=_Am,description="Model used for OpenWebUI's background memory review (ENABLE_MEMORY_BACKGROUND_REVIEW). OpenWebUI runs that review on the chat model, which means Opus prices for a bookkeeping job. The task is 'read a transcript, emit a small JSON patch' — Haiku handles it. Set 'same as chat model' to keep OpenWebUI's own behaviour.");WEB_SEARCH_USER_CITY:str=Field(default='',description=_Ex);WEB_SEARCH_USER_REGION:str=Field(default='',description=_Ey);WEB_SEARCH_USER_COUNTRY:str=Field(default='',description=_Ez);WEB_SEARCH_USER_TIMEZONE:str=Field(default='',description=_E_);ENABLE_PROGRAMMATIC_TOOL_CALLING:bool=Field(default=_D,description='Claude can call tools from within code execution, more latency but more efficient on long running tasks with many tool calls.');ENABLE_BASH_TOOL:bool=Field(default=_D,description="EXPERIMENTAL: Enable Claude's native bash tool (bash_20250124) in OpenTerminal");BASH_TOOL_TIMEOUT:int=Field(default=120,ge=5,le=900,description="Max seconds to wait for an Open Terminal bash command to finish before returning the partial output. Open Terminal's run_command is async — the pipe polls get_process_status until completion or this timeout. In a saved chat on OpenWebUI 0.14+ at most 300: a command still running then goes to the background, and OpenWebUI starts a new reply with its result.");ENABLE_TEXT_EDITOR_TOOL:bool=Field(default=_D,description="EXPERIMENTAL: Use Claude's native text editor tool (text_editor_20250728 / str_replace_based_edit_tool) in OpenTerminal");TEXT_EDITOR_MAX_CHARACTERS:int=Field(default=10000,ge=1000,le=200000,description='Max characters returned by text_editor `view` command before truncation (Anthropic-side truncation via `max_characters`).');DATA_RESIDENCY:Literal['global','us']=Field(default='global',description='Data residency for API requests. "us" has 1.1x the Token Cost.');REQUEST_TIMEOUT:int=Field(default=300,ge=30,le=9999,description='Request timeout in seconds for Anthropic API calls.');TOOL_CALL_TIMEOUT:int=Field(default=30,ge=10,le=9999,description="Timeout in seconds for individual tool call execution. Does not apply to OpenWebUI's ask_user, delegate_task and run_program, which end by themselves. Open Terminal's run_command and get_process_status get at least their own wait (300 seconds if none is given) plus 15 seconds.");ENABLE_CACHE_DIAGNOSTICS:bool=Field(default=_D,description='Enable Cache Diagnostics. For debugging and development only');MODEL_CACHE_TTL_MINUTES:int=Field(default=1440,ge=0,le=43200,description='How long the discovered model list and its capabilities are cached, in minutes (default 1440 = 24h). Set to 0 to re-fetch on every model list render — useful right after Anthropic ships a new model. Changing the API key, base URL, workspace or ENABLED_MODELS always refreshes immediately, regardless of this setting.');MODEL_PRICING_OVERRIDES:str=Field(default='',description='JSON patch for the built-in price table used by the SHOW_COST estimate, in USD per million tokens, keyed by model id. Keys: input, output, cache_write_5m, cache_write_1h, cache_read, fast_input, fast_output; omitted cache rates derive from `input` at Anthropic\'s standard multipliers (1.25x / 2x / 0.1x). Prompt-length pricing (Haiku 5.5): long_context_threshold plus long_input / long_output (`long_cache_*` optional), applied to every API call whose prompt exceeds the threshold. Example: {"claude-sonnet-5": {"input": 3, "output": 15}, "my-proxy-model": {"input": 1, "output": 5}}. Anthropic does not publish prices through the API, so this is how to track price changes or a negotiated rate without waiting for a pipe release.')
	class UserValves(BaseModel):
		ANTHROPIC_API_KEY:EncryptedStr=Field(default='',description='Overrides the admin-configured API key. Stored encrypted when WEBUI_SECRET_KEY is set.');ENABLE_THINKING:bool=Field(default=_D,description='Enable Extended Thinking');THINKING_BUDGET_TOKENS:int=Field(default=8192,ge=1024,le=64000,json_schema_extra={_J:{_B:_CM,'step':1024}},description='Thinking budget tokens. Only used by models without adaptive thinking (Haiku 4.5, Opus 4.5); newer models follow EFFORT.');THINKING_DISPLAY:Literal[_EV,_DF,_DG,_CV]=Field(default=_DF,description="'summarized' returns summarized thinking, 'omitted' hides thinking in favor of faster time-to-first-text, 'updates' (beta) hides reasoning but shows the short progress updates Fable 5 / 5.1, Opus 5.5 / 5.6 and Sonnet 5.5 / 5.6 write before each tool call, 'titles' (beta) shows a short title per thinking step in the status line while Claude thinks (not for HIPAA-enabled organizations). On Opus 5.6 and Sonnet 5.6 a summary only arrives once the thinking is over; 'titles' is the live view there.");EFFORT:Literal[_C2,'medium',_BJ,_C0,_C1]=Field(default=_BJ,description="Effort level for this user's requests. Also controllable via OpenWebUI's reasoning_effort parameter. Models that always think (Opus 5.5 / 5.6, Sonnet 5.6, Fable 5.2) run at 'low' while thinking is off.");USE_PDF_NATIVE_UPLOAD:bool=Field(default=_C,description="Upload PDFs as native base64 documents instead of RAG text extraction. Only applies to 'Use Full Document' mode.");HIDE_BLOCKS:List[str]=Field(default=[],json_schema_extra={_J:{_B:_F0,'options':[_f,_y,_Dj,_Ao,_i,_s]}},description="Content block types to hide from your chat. A hidden block's collapsible is not rendered at all — its progress is reported by the status line instead. The block is still replayed to the API, so hiding it does not change the model's view of the conversation.")
		@field_validator(_F1,mode='before')
		@classmethod
		def _coerce_hide_blocks(cls,v):
			if isinstance(v,str):return[A.strip()for A in v.split(_p)if A.strip()]
			return v
		SHOW_TOKEN_COUNT:Literal['Off','On',_F2]=Field(default='Off',description="Show context window progress after each response. 'With Cache' also shows cache read/write tokens.");SHOW_COST:bool=Field(default=_C,description='Report the estimated USD cost of the turn as `cost_usd` plus a per-component `cost_breakdown_usd` (input, output, cache writes/reads, web search) in the message usage (visible in the message info tooltip and persisted for analytics) and, when SHOW_TOKEN_COUNT is on, in the status line. Based on Anthropic list prices for the model, including cache writes/reads, fast mode, US data residency and web searches; negotiated or third-party-proxy rates are not known to the pipe unless the admin sets MODEL_PRICING_OVERRIDES.');WEB_SEARCH_MAX_USES:int=Field(default=5,ge=1,le=20,json_schema_extra={_J:{_B:_CM}},description='Maximum number of web searches');WEB_FETCH_MAX_USES:int=Field(default=5,ge=1,le=20,json_schema_extra={_J:{_B:_CM}},description='Maximum number of web fetch requests per conversation turn');WEB_SEARCH_USER_CITY:str=Field(default='',description=_Ex);WEB_SEARCH_USER_REGION:str=Field(default='',description=_Ey);WEB_SEARCH_USER_COUNTRY:str=Field(default='',description=_Ez);WEB_SEARCH_USER_TIMEZONE:str=Field(default='',description=_E_);ENABLE_DYNAMIC_FILTERING:bool=Field(default=_D,description='Use dynamic filtering for web search/fetch. Trades speed (~60s vs ~7s) for context efficiency.');ENABLE_TOOL_SEARCH:bool=Field(default=_C,description="Enables a tool to search for tools before use. Trades latency for token efficiency. Wins over OpenWebUI's own Tool Search (Admin > Interface): the tools OpenWebUI holds back go out with Claude's native deferred loading and its search_tools / call_tool are dropped. Off: OpenWebUI's Tool Search runs unchanged if it is on, otherwise no tool search at all.");TOOL_SEARCH_TYPE:Literal['regex','bm25']=Field(default='bm25',description="Type of tool search: 'regex' for pattern matching or 'bm25' for natural language search.");TOOL_SEARCH_MAX_DESCRIPTION_LENGTH:int=Field(default=100,ge=10,le=10000,description='Tools with longer JSON definitions characters will be deferred.');TOOL_SEARCH_EXCLUDE_TOOLS:List[str]=Field(default=list(DEFAULT_TOOL_SEARCH_EXCLUDE_TOOLS),json_schema_extra={_J:{_B:_F0,'options':ANTHROPIC_SERVER_TOOL_NAMES+OPENWEBUI_BUILTIN_TOOL_NAMES}},description='Excluded Tools are always loaded. Anthropic tools and OpenWebUI-native tools (builtin + Open Terminal) are excluded by default.');ENABLE_ADVISOR_TOOL:bool=Field(default=_D,description='Enable the Advisor tool. A faster executor model consults a stronger advisor model mid-generation for strategic guidance.');ADVISOR_MODEL:Literal[_An,_Ba,_q,_n,_AM,_Ag,_B4,_AO,_AB,_AN,_Am,_At,_BZ,_Af,_BY,_As,_BX]=Field(default=_n,description='Advisor model ID. The advisor must be at least as capable as the chat model; an invalid pair falls back to the strongest valid advisor. Fable 5.2 can advise every model.');ADVISOR_MAX_USES:int=Field(default=0,ge=0,le=100,json_schema_extra={_J:{_B:_CM}},description='Max advisor calls per request (0 = unlimited).');ADVISOR_CACHING:Literal[_AZ,'5m','1h']=Field(default=_AZ,description="Enable prompt caching for the advisor's own transcript across calls within a conversation.");USE_FILES_API:bool=Field(default=_D,description="Upload every attached file to Anthropic's Files API for code execution access. Claude then reads it there: its text is no longer sent. Overrides native PDF upload. Required for Anthropic API Skills to access attached files; can also be forced by the Files API Toggle or Companion Filter metadata.");SKILLS:List[str]=Field(default=[],description="Anthropic API Skills to use (e.g., 'pptx', 'xlsx', 'docx', 'pdf' or custom skill IDs). These are not OpenWebUI Skills. Skills require Anthropic code_execution; attached files require USE_FILES_API or the Files API Toggle / Companion Filter.");ENABLE_COMPACTION:bool=Field(default=_D,description="Enable automatic context compaction. When input tokens exceed the trigger threshold, the API summarizes older conversation context to save tokens. If OpenWebUI's own Context Compaction (Admin > Interface) is enabled, it runs first and wins: the pipe detects its summary and does not compact a second time. Turn one of the two off; both at once is wasted work.");COMPACTION_TRIGGER_TOKENS:int=Field(default=50000,ge=50000,le=1000000,description='Token count that triggers compaction. Must be at least 50,000.');COMPACTION_INSTRUCTIONS:str=Field(default='',description='Custom summarization instructions for compaction. Replaces the default prompt entirely when set.');TOOL_RESULT_MAX_TOKENS:int=Field(default=50000,ge=0,description='Backstop against runaway non-image client tool results: text tool output estimated over this many tokens (len//4) is truncated with a note. 0 disables the guard. Image blocks (converted from data:image;base64 tool output) are exempt. OpenWebUI 0.14 cuts tool results at 100,000 characters before this (TOOL_OUTPUT_MAX_CHARS).')
	def __init__(A):A.type='manifold';A.id=_Bh;A.valves=A.Valves();A.logger=logger;A._validated_skills_cache={};A._cache_diff_state={};A._cache_diagnostics_state={}
	def _cache_control_marker(A,scope=_O):
		C=A.valves.CACHE_TTL
		if scope==_F3:
			B=getattr(A.valves,'CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT',_Cz)
			if B!=_Cz:
				if B==_Cy and A.valves.CACHE_TTL==_By:logger.warning('CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT=5 minutes with CACHE_TTL=1 hour is not a valid ordering (longer TTLs must come first); using 1 hour for tools/system instead.')
				else:C=B
		D={_B:_F4}
		if C==_By:D['ttl']='1h'
		return D
	@staticmethod
	def _dump_sdk_obj(obj):
		A=obj
		if A is _A:return
		if hasattr(A,_BW):
			try:return A.model_dump(exclude_none=_C)
			except TypeError:return A.model_dump()
		if isinstance(A,dict):return{A:Pipe._dump_sdk_obj(B)for(A,B)in A.items()}
		if isinstance(A,(list,tuple)):return[Pipe._dump_sdk_obj(A)for A in A]
		if isinstance(A,(str,int,float,bool)):return A
		return str(A)
	@staticmethod
	def _canonicalize_block(node):
		def A(n):
			if isinstance(n,dict):B=sorted(n.items(),key=lambda kv:(kv[0]!=_B,kv[0]));return{B:C if B==_J else A(C)for(B,C)in B}
			if isinstance(n,list):return[A(B)for B in n]
			return n
		return A(node)
	_LOG_STRUCTURAL_KEYS=frozenset({_B,_I,_G,_M,_H,_C_,_CB,'ttl',_DJ});_LOG_SALT=os.urandom(16)
	@classmethod
	def _log_redact(C,value):A=value;B=A if isinstance(A,str)else json.dumps(A,ensure_ascii=_D,default=str);D=hashlib.sha1(C._LOG_SALT+B.encode(_AS,_AL)).hexdigest()[:8];return f"‹{len(B)}c#{D}›"
	def _strip_payload(G,payload):
		def D(node,key=_A):
			A=node
			if isinstance(A,dict):return{A:D(B,A)for(A,B)in A.items()}
			if isinstance(A,list):return[D(A,key)for A in A]
			if isinstance(A,str)and key not in G._LOG_STRUCTURAL_KEYS:return G._log_redact(A)
			return A
		B={}
		for(C,E)in payload.items():
			if C==_A1:import hashlib as H,json as I;A=E or[];F=[I.dumps(A,sort_keys=_D,separators=(_p,_T),default=str)for A in A if isinstance(A,dict)];B[_A1]={'__tools_count__':len(A),'__tools_bytes__':sum(len(A)for A in F),'__tools_sha__':H.sha1(''.join(F).encode(_AS,_AL)).hexdigest()[:10],'names':[A.get(_H)or A.get(_B)or _o for A in A if isinstance(A,dict)],'per_tool':[f"{len(A)}c#{H.sha1(A.encode(_AS,_AL)).hexdigest()[:8]}"for A in F],'cache_control_idx':[B for(B,A)in enumerate(A)if isinstance(A,dict)and _m in A],'deferred':[A.get(_H)for A in A if isinstance(A,dict)and A.get(_Ar)]}
			elif C in(_O,_A2,_BG):B[C]=D(E)
			else:B[C]=E
		return B
	def _log_message_hash_diff(F,chat_id,payload):
		i='bp_prefix';h='bp_pair';g='msgs';O='----------';C=chat_id
		if not C:return
		try:
			J=payload.get(_O,[])or[]
			def P(obj):
				A=obj
				if isinstance(A,dict):return{A:P(B)for(A,B)in A.items()if A!=_m}
				if isinstance(A,list):return[P(A)for A in A]
				return A
			def j(m,limit=6000):B=limit;A=json.dumps(F._strip_payload({_O:[m]})[_O][0],ensure_ascii=_D,separators=(_p,_T),default=str);return A if len(A)<=B else f"{A[:B]}...(truncated {len(A)}c)"
			def U(m):
				import hashlib as B;A=P(m)
				try:C=json.dumps(F._canonicalize_block(A),sort_keys=_D,separators=(_p,_T),ensure_ascii=_D,default=lambda o:repr(o))
				except Exception:C=repr(A)
				try:D=json.dumps(A,sort_keys=_C,separators=(_p,_T),ensure_ascii=_D,default=lambda o:repr(o))
				except Exception:D=repr(A)
				E=B.sha1(C.encode(_AS)).hexdigest()[:10];G=B.sha1(D.encode(_AS)).hexdigest()[:10];return E,G,j(A)
			def k(m):
				F=m.get(_I,_o);C=m.get(_E,'')
				if isinstance(C,str):return f"{F}:text({len(C)}c)"
				if isinstance(C,list):
					A=[]
					for B in C:
						if not isinstance(B,dict):A.append(type(B).__name__);continue
						D=B.get(_B,_o)
						if D==_F:A.append(f"text({len(B.get(_F,''))}c)")
						elif D==_g:A.append(f"tool_use({B.get(_H,_o)})")
						elif D==_U:E=B.get(_E,'');G=len(E)if isinstance(E,str)else len(E)if isinstance(E,list)else 0;A.append(f"tool_result({G})")
						else:A.append(D)
					return f"{F}:[{_p.join(A)}]"
				return f"{F}:?"
			D=[U(A)for A in J];Q=[A[0]for A in D];R=[A[1]for A in D];V=[A[2]for A in D];W=[k(A)for A in J]
			def l(messages):
				B=messages
				for C in range(len(B)-1,-1,-1):
					A=B[C].get(_E,[])
					if not isinstance(A,list):continue
					for D in range(len(A)-1,-1,-1):
						E=A[D]
						if isinstance(E,dict)and _m in E:return C,D
			def X(messages,bp):
				A=messages
				if bp is _A:return
				B,D=bp
				if B>=len(A):return
				C=A[B].get(_E,[])
				if not isinstance(C,list):return
				return U({_I:A[B].get(_I),_E:C[:D+1]})[0]
			L=l(J);m=L[0]if L else _A;M=F._cache_diff_state.get(C)or{};E=M.get(g,[]);n=M.get(h);K=M.get('bp');Y=M.get(i);S=[A[0]for A in E];T=[A[1]for A in E];Z=[A[2]if len(A)>2 else'(previous preview unavailable)'for A in E]
			if E:
				G=min(len(E),len(D));B=_A
				for A in range(G):
					if S[A]!=Q[A]:B=A;break
				H=_A
				for A in range(G):
					if T[A]!=R[A]:H=A;break
				N=B if B is not _A else H
				if N is _A or K is _A:I=_D
				elif N<K:I=_C
				elif N>K:I=_D
				else:a=X(J,n);I=Y is not _A and a is not _A and a!=Y
				u=logger.warning if I else logger.info;o=f"prev_bp=msg[{K}]"if K is not _A else'prev_bp=none'
				if B is _A and H is _A:logger.info(f"🧊 CACHE-DIFF chat={C}: prefix FULLY STABLE (ins+sort) over {G} msgs (prev={len(E)}, now={len(D)}, appended={len(D)-G}) ✓")
				elif not I:logger.info(f"🧊 CACHE-DIFF chat={C}: divergence at msg[{N}] is BEHIND the cached prefix ({o}) — harmless, expected for per-request context on the last message ✓")
				elif B is not _A and H is _A:logger.warning(f"🔥🔑 CACHE-DIFF chat={C}: KEY-ORDER drift at msg[{B}] (content identical, but dict insertion order differs → API sees different bytes)")
				elif B==H:logger.warning(f"🔥 CACHE-DIFF chat={C}: prefix DIVERGES at msg[{B}] (content+order both differ, overlap={G}, prev={len(E)}, now={len(D)})")
				else:logger.warning(f"🔥 CACHE-DIFF chat={C}: ins_diff@{B}, sort_diff@{H} (overlap={G})")
				if B is not _A and I:
					p=max(0,B-1);q=min(max(len(E),len(D)),B+3)
					for A in range(p,q):b=S[A]if A<len(S)else O;c=T[A]if A<len(T)else O;d=Q[A]if A<len(Q)else O;e=R[A]if A<len(R)else O;r=W[A]if A<len(W)else'(absent)';s='  'if b==d and c==e else'**';logger.warning(f"  {s} msg[{A}]: ins prev={b} now={d} | sort prev={c} now={e} {r}")
					if B<len(Z):logger.warning(f"  ** msg[{B}] PREV-INS-ORDER: {Z[B]}")
					if B<len(V):logger.warning(f"  ** msg[{B}] NOW-INS-ORDER: {V[B]}")
			F._cache_diff_state[C]={g:D,'bp':m,h:L,i:X(J,L)}
			if len(F._cache_diff_state)>20:
				f=next(iter(F._cache_diff_state))
				if f!=C:F._cache_diff_state.pop(f,_A)
		except Exception as t:logger.debug(f"_log_message_hash_diff failed: {t}")
	TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION=4
	def _apply_cache_control(A,payload,is_tool_loop=_D,iteration=1):
		D=payload;I=A.valves.CACHE_CONTROL
		if I==_Bp:return
		for Q in D.get(_A1,[]):Q.pop(_m,_A)
		for C in D.get(_A2,[]):C.pop(_m,_A)
		for B in D.get(_O,[]):
			F=B.get(_E,[])
			if isinstance(F,list):
				for C in F:
					if isinstance(C,dict):C.pop(_m,_A)
		J=A._cache_control_marker(_F3);G=D.get(_A1,[])
		if G:
			N=_D
			for H in range(len(G)-1,-1,-1):
				if not G[H].get(_Ar,_D):G[H][_m]=J;N=_C;break
			if not N:G[-1][_m]=J
		if I==_Eu:return
		K=D.get(_A2,[])
		if K:
			for H in range(len(K)-1,-1,-1):
				C=K[H]
				if C.get(_B)==_F and C.get(_F,'').strip():C[_m]=J;break
		if I==_Ev:return
		E=D.get(_O,[])
		if not E:return
		if is_tool_loop:
			L,M=_A,_A
			for B in reversed(E):
				O=A._first_volatile_block_index(B)
				if O is not _A:L,M=B,O;break
			if L is _A:P=_C
			else:
				if M>0:A._place_cache_on_last_cacheable_block(L.get(_E,[])[:M])
				P=iteration>=A.TOOL_LOOP_VOLATILE_CACHE_MIN_ITERATION and A._count_message_breakpoints(E)<2
			if not P:0
			elif A.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
				for B in reversed(E):
					if B.get(_I)==_R:A._place_cache_on_last_cacheable_block(B.get(_E,[]));break
			else:
				for B in reversed(E):
					if B.get(_I)==_c:
						F=B.get(_E,[])
						if F:F[-1][_m]=A._cache_control_marker()
						break
		else:A._cache_last_stable_message(E)
	def _place_cache_on_last_cacheable_block(D,content_blocks):
		B=content_blocks
		if not B:return
		for E in range(len(B)-1,-1,-1):
			A=B[E]
			if isinstance(A,dict):
				C=A.get(_B)
				if C in(_Q,_Aa):continue
				if C==_g and A.get(_Aj):continue
				A[_m]=D._cache_control_marker();return
	@staticmethod
	def _message_carries_volatile_context(msg):return Pipe._first_volatile_block_index(msg)is not _A
	@staticmethod
	def _count_message_breakpoints(messages):
		A=0
		for C in messages:
			B=C.get(_E,[])
			if not isinstance(B,list):continue
			A+=sum(1 for A in B if isinstance(A,dict)and _m in A)
		return A
	@staticmethod
	def _first_volatile_block_index(msg):
		C=msg.get(_E,[])
		if not isinstance(C,list):return
		for(D,A)in enumerate(C):
			if not isinstance(A,dict)or A.get(_B)!=_F:continue
			B=A.get(_F,'')
			if'<context>'in B or _F5 in B or MEMORY_CONTEXT_APPENDIX_HEADER in B:return D
	def _cache_last_stable_message(B,messages):
		A=messages
		if not A:return
		D=len(A)-1
		for H in range(len(A)-1,-1,-1):
			E=A[H];C=E.get(_E)
			if E.get(_I)==_c and not(isinstance(C,list)and C and all(isinstance(A,dict)and A.get(_B)==_U for A in C)):
				if B._first_volatile_block_index(E)is not _A:D=H
				break
		F=A[D];G=B._first_volatile_block_index(F)
		if G is _A:B._place_cache_on_last_cacheable_block(F.get(_E,[]));return
		if G>0:C=F.get(_E,[]);B._place_cache_on_last_cacheable_block(C[:G]);return
		if D<1:return
		B._place_cache_on_last_cacheable_block(A[D-1].get(_E,[]))
	def _convert_messages_to_claude_format(E,raw_messages,rag_metadata=_A):
		F=raw_messages;A=[];J=_A;K=[];M=[]
		if F is _A or len(F)==0:return M,A,K
		F=group_item_runs(F);N=max((A for(A,B)in enumerate(F)if B.get(_I)==_c),default=-1)
		if any(A.get(_I)==_R for A in F[N+1:]):N=-1
		for(U,G)in enumerate(F):
			I=G.get(_I);B=G.get(_E)
			if I==_Er:
				for C in rebuild_run(G[_O]):
					if C[_I]==_R:
						D=E._clean_item_run_text(C)
						if D:K.extend(D)
						if not C[_E]:continue
					A.append(C)
				continue
			if I==_z:
				P=G.get(_CI,'');V=B if isinstance(B,str)else B[0].get(_F,'')if isinstance(B,list)and B else'';Q={_B:_U,_M:P,_E:V}
				if A and A[-1].get(_I)==_c and isinstance(A[-1].get(_E),list)and A[-1][_E]and isinstance(A[-1][_E][0],dict)and A[-1][_E][0].get(_B)==_U:A[-1][_E].append(Q)
				else:A.append({_I:_c,_E:[Q]})
				logger.debug(f"Converted role=tool → tool_result block (id={P!r})");continue
			if I==_R and isinstance(B,str)and _F6 in B:
				R=E._parse_assistant_tool_calls_string(B)
				if R:
					for C in R:
						if C[_I]==_R:
							D=E._extract_metadata_marker_from_message(C)
							if D:K.extend(D)
						A.append(C)
					continue
			O=E._convert_content_to_claude_format(B,role=I)
			if not O:continue
			if I==_A2:
				for H in O:
					W=H[_F];S,J=E._extract_and_remove_memories(W)
					if J:logger.debug(f"✓ Extracted User Context: {len(J)}c, system prompt now {len(S)}c")
					H[_F]=S
					if H[_F].strip():M.append(H)
			else:
				T={_I:I,_E:O};D=E._extract_metadata_marker_from_message(T)
				if D:K.extend(D)
				A.append(T)
				if U==N:
					E._split_rag_into_trailing_block(A[-1],rag_metadata)
					if J:A[-1][_E].append({_B:_F,_F:f"{MEMORY_CONTEXT_APPENDIX_HEADER}{J}"})
		L=-1
		for(X,G)in enumerate(A):
			if G.get(_I)==_R:
				for H in G.get(_E,[]):
					if isinstance(H,dict)and H.get(_B)==_s:L=X;break
		if L>0:Y=len(A[:L]);A=A[L:];logger.info(f"Compaction trim: dropped {Y} messages before compaction boundary")
		return M,pair_tool_results(A),K
	def _clean_item_run_text(C,message):
		A=message
		for B in A[_E]:
			if B.get(_B)==_F:B[_F]=PATTERN_CACHE_DIAGNOSTICS_BLOCK.sub('',B[_F])
		D=C._extract_metadata_marker_from_message(A);A[_E]=[A for A in A[_E]if A.get(_B)!=_F or A.get(_F,'').strip()];return D or[]
	@staticmethod
	def _media_text(kind,transcript=''):
		B=transcript;A='audio'if kind==_D0 else'video'
		if B:return f"[Transcript of the attached {A} file]\n{B}"
		return f"[The user attached {A}, which Claude cannot read, and there is no transcript. Tell them to switch off '{A.capitalize()} Input' in this model's capabilities, so Open WebUI transcribes the file, and to upload it again.]"
	async def _replace_media_parts(D,messages,metadata,user,files,status):
		I=metadata;H=messages;A=[(A,C,B[_B])for A in H if isinstance(A.get(_E),list)for(C,B)in enumerate(A[_E])if isinstance(B,dict)and B.get(_B)in(_D0,_F7)]
		if not A:return
		B=(I or{}).get('media_file_ids')or[]
		if len(B)!=len(A)or not FILES_AVAILABLE:B=[_A]*len(A)
		M=await D._full_text_file_ids(files,I,user)if any(B)else set();N=next((A for A in reversed(H)if A.get(_I)==_c),_A);E=_D
		for((F,O,J),C)in zip(A,B):
			if C in M:P='audio'if J==_D0 else'video';K=f"[Attached {P} file: its transcript is in this conversation as a source.]"
			else:
				G=''
				try:
					L=await D._load_file(C,user)if C else _A
					if L:G=str((L.data or{}).get(_E)or'').strip()
				except Exception as Q:logger.warning(f"Transcript of file {C} not loaded: {Q}")
				K=D._media_text(J,G);E=E or not G and F is N
			F[_E]=[{_B:_F,_F:K}if A==O else B for(A,B)in enumerate(F[_E])]
		if E:await status.notification('Claude cannot read audio or video. Switch off Audio Input and Video Input for this model, so Open WebUI transcribes the file, and upload it again.')
	def _convert_content_to_claude_format(D,content,role=_c):
		M='image_url';C=content
		if C is _A:return[]
		if isinstance(C,str):
			if role==_R:return D._legacy_assistant_blocks(C)
			if C.strip():return[{_B:_F,_F:C}]
			else:return[]
		A=[]
		for B in C:
			if B.get(_B)==_F:
				K=B.get(_F,'')
				if K.strip():A.append({_B:_F,_F:K})
			elif B.get(_B)==M:
				E=B.get(M,{}).get(_l,'')
				if E.startswith('data:image'):
					try:
						N,F=E.split(_p,1);G=N.split(_T)[1].split(';')[0]
						try:O=base64.b64decode(F)
						except Exception as H:logger.debug(f" Image base64 decode failed: {H}");A.append({_B:_F,_F:_Dk});continue
						G,F,L=D._resolve_image_for_anthropic(G,F,O)
						if L:A.append({_B:_F,_F:L});continue
						P=26214400
						try:
							I=base64.b64decode(F)
							if len(I)>P:logger.debug(f" Image too large: {len(I)} bytes");A.append({_B:_F,_F:f"[Image too large for Anthropic API. Max size: 25MB, received: {len(I)//1024//1024}MB]"});continue
						except Exception as H:logger.debug(f" Image base64 decode failed: {H}");A.append({_B:_F,_F:_Dk});continue
						A.append({_B:_Bz,_x:{_B:_Dl,_C_:G,_N:F}})
					except ValueError as J:logger.debug(f"Error parsing image data URL: {J}");A.append({_B:_F,_F:'[Error processing image - invalid data URL format]'})
					except Exception as J:logger.debug(f"Unexpected error processing image: {J}");A.append({_B:_F,_F:'[Unexpected error processing image]'})
				elif E.startswith(('http://','https://')):A.append({_B:_Bz,_x:{_B:_l,_l:E}})
				else:A.append({_B:_F,_F:f"[Invalid image URL format: {E}. Only HTTP/HTTPS URLs are supported]"})
			elif B.get(_B)==_BA:Q=D._process_tool_calls(B);A.extend(Q)
			elif B.get(_B)=='tool_results':R=D._process_tool_results(B);A.extend(R)
			elif B.get(_B)in(_D0,_F7):A.append({_B:_F,_F:D._media_text(B[_B])})
			else:logger.debug(f" Unknown content type: {B.get(_B)}, converting to text");A.append({_B:_F,_F:f"[Unsupported content type: {B.get(_B)}]"})
		return A
	def _process_tool_calls(E,tool_calls_item):
		B=tool_calls_item;C=[]
		if _BA in B:
			for A in B[_BA]:
				if A.get(_B)==_A0 and _A0 in A:D=A[_A0];C.append({_B:_g,_G:A.get(_G,''),_H:D.get(_H,''),_J:D.get(_W,{})})
		return C
	def _process_tool_results(E,tool_results_item):
		B=tool_results_item;C=[]
		if _DV in B:
			for A in B[_DV]:
				if _B9 in A and _AA in A:
					F=A[_B9];D=F.get(_G,'')
					if D:C.append({_B:_U,_M:D,_E:E._convert_tool_result_content(str(A[_AA]))})
		return C
	ANTHROPIC_IMAGE_TYPES=_Dm,_Dn,_F8,_F9;_HEIF_BRANDS=frozenset({b'heic',b'heix',b'hevc',b'hevx',b'heim',b'heis',b'hevm',b'hevs',b'mif1',b'msf1'});_AVIF_BRANDS=frozenset({b'avif',b'avis'})
	@classmethod
	def _sniff_image_media_type(B,raw):
		A=raw
		if A.startswith(b'\xff\xd8\xff'):return _Dm
		if A.startswith(b'\x89PNG\r\n\x1a\n'):return _Dn
		if A[:6]in(b'GIF87a',b'GIF89a'):return _F8
		if A[:4]==b'RIFF'and A[8:12]==b'WEBP':return _F9
		if A[4:8]==b'ftyp':
			C=A[8:12]
			if C in B._AVIF_BRANDS:return _FA
			if C in B._HEIF_BRANDS:return _D1
	@staticmethod
	def _transcode_image_to_jpeg(raw,media_type):
		D='RGB';B=media_type
		try:
			import io;from PIL import Image
			if B==_D1:
				try:import pillow_heif as E;E.register_heif_opener()
				except ImportError:logger.warning('HEIC image received but pillow-heif is not installed; re-import the pipe so OpenWebUI installs its requirements');return
			A=Image.open(io.BytesIO(raw))
			if A.mode not in(D,'L'):A=A.convert(D)
			C=io.BytesIO();A.save(C,format='JPEG',quality=90,optimize=_C);return C.getvalue()
		except Exception as F:logger.warning(f"Image transcode to JPEG failed ({B}): {F}");return
	@classmethod
	def _resolve_image_for_anthropic(C,declared_type,encoded,raw):
		F=raw;E=encoded;D=declared_type;B=C._sniff_image_media_type(F);A=B or D
		if A in C.ANTHROPIC_IMAGE_TYPES:
			if B and B!=D:logger.debug(f"Image declared as {D} is actually {B}; correcting media_type")
			return A,E,_A
		if A in(_D1,_FA):
			G=C._transcode_image_to_jpeg(F,A)
			if G is not _A:logger.debug(f"Transcoded {A} -> image/jpeg ({len(F)} -> {len(G)} bytes)");return _Dm,base64.b64encode(G).decode(_Do),_A
			H='HEIC/HEIF'if A==_D1 else'AVIF';return A,E,f"[{H} image could not be converted on the server. Anthropic accepts JPEG, PNG, GIF and WebP.]"
		logger.debug(f" Unsupported image mime type: {A}");return A,E,f"[Image type {A} not supported. Supported formats: JPEG, PNG, GIF, WebP]"
	@staticmethod
	def _split_rag_into_trailing_block(msg,rag_metadata=_A):
		L='<attached_files>\n';J=msg;F=J.get(_E)
		if not isinstance(F,list):return _D
		K=rag_metadata or{};G=K.get('base_user_prompt');B=_A
		if K.get('sources')and isinstance(G,str)and G:
			H=next((A.get(_F,'')for A in F if isinstance(A,dict)and A.get(_B)==_F),'');A=H[:-len(G)]if H.endswith(G)else H
			if A.endswith('\n</attached_files>\n\n')and L in A:A=A[:A.rindex(L)]
			if A!=H and'<source'in A:B=A
		C=[]
		for D in F:
			if not isinstance(D,dict)or D.get(_B)!=_F:continue
			E=D.get(_F,'')
			if B is not _A:
				if not E.startswith(B):continue
				if B.strip()not in C:C.append(B.strip())
				D[_F]=E[len(B):];continue
			I=PATTERN_RAG_MESSAGE.search(E)
			if not I:continue
			C.append(I.group(0));D[_F]=(E[:I.start()]+E[I.end():]).strip()
		if not C:return _D
		J[_E]=[A for A in F if not(isinstance(A,dict)and A.get(_B)==_F and not A.get(_F,'').strip())];J[_E].append({_B:_F,_F:_CN.join(C)});logger.debug(f"📋 RAG: moved {len(C)} block(s) into a trailing content block (found via {_BG if B is not _A else'template pattern'})");return _C
	@staticmethod
	def _canonical_tool_result_text(text):
		try:A=json.loads(text)
		except(ValueError,TypeError):return text
		if isinstance(A,str):return A
		return json.dumps(A,ensure_ascii=_D)
	def _convert_tool_result_content(C,result_str,user=_A):
		D=user;A=result_str
		if not isinstance(A,str)or not A:return A
		G=list(PATTERN_TOOL_RESULT_DATA_IMAGE.finditer(A))
		if not G:return C._truncate_tool_result_text(A,D)
		B=[];F=0
		for E in G:
			H=A[F:E.start()]
			if H.strip():B.append({_B:_F,_F:C._truncate_tool_result_text(H,D)})
			B.append(C._build_tool_result_image_block(E.group('mime'),E.group(_N),D));F=E.end()
		I=A[F:]
		if I.strip():B.append({_B:_F,_F:C._truncate_tool_result_text(I,D)})
		return B if B else A
	def _tool_result_file_images(E,files,user=_A):
		C=[]
		for A in files or[]:
			D=A.get(_l)if isinstance(A,dict)and A.get(_B)==_Bz else _A;B=PATTERN_TOOL_RESULT_DATA_IMAGE.fullmatch(D)if isinstance(D,str)else _A
			if B:C.append(E._build_tool_result_image_block(B.group('mime'),B.group(_N),user))
		return C
	def _truncate_tool_result_text(E,text,user=_A):
		A=text
		if not A:return A
		B=50000
		try:
			D=user.get(_L)if isinstance(user,dict)else _A
			if D is not _A:B=getattr(D,'TOOL_RESULT_MAX_TOKENS',50000)
		except Exception:0
		if not B or B<=0:return A
		C=B*4
		if len(A)<=C:return A
		logger.debug(f" Tool result text truncated: {len(A)}c > {C}c limit");return A[:C]+'\n[tool result truncated: exceeded TOOL_RESULT_MAX_TOKENS]'
	def _get_tool_result_image_max_dims(G,user=_A):
		C=1568
		try:
			D=(user or{}).get('settings',{}).get('ui',{})or{}
			if D.get('imageCompression'):
				E=D.get('imageCompressionSize')or{};A=E.get('width');B=E.get('height');A=int(A)if A not in(_A,'')else _A;B=int(B)if B not in(_A,'')else _A
				if A and B:return A,B
		except Exception as F:logger.debug(f" Failed to read imageCompressionSize, using default: {F}")
		return C,C
	def _build_tool_result_image_block(L,mime_type,encoded,user=_A):
		G=f"image/{mime_type}";M=26214400
		try:C=base64.b64decode(encoded)
		except Exception as N:logger.debug(f" Tool result image base64 decode failed: {N}");return{_B:_F,_F:_Dk}
		A=C;D=G
		if PIL_AVAILABLE:
			try:
				import io;H,I=L._get_tool_result_image_max_dims(user)
				with PILImage.open(io.BytesIO(C))as B:
					B.load();E,F=B.size
					if E>H or F>I:
						J=min(H/E,I/F);O=max(1,round(E*J)),max(1,round(F*J))
						if B.mode=='P':B=B.convert('RGBA')
						P=B.resize(O,PILImage.LANCZOS);K=io.BytesIO();P.save(K,format='PNG');A=K.getvalue();D=_Dn
			except Exception as Q:logger.debug(f" Tool result image resize failed, sending original: {Q}");A=C;D=G
		if len(A)>M:logger.debug(f" Tool result image too large: {len(A)} bytes");return{_B:_F,_F:f"[Image too large for Anthropic API. Max size: 25MB, received: {len(A)//1024//1024}MB]"}
		return{_B:_Bz,_x:{_B:_Dl,_C_:D,_N:base64.b64encode(A).decode(_Do)}}
	def _legacy_assistant_blocks(J,content):
		R='payload-b64';Q='server_tool_result';B=content;B=PATTERN_TOOL_CALLS_DETAILS.sub('',B);B=PATTERN_CODE_INTERPRETER_DETAILS.sub('',B);B=PATTERN_CACHE_TRACE_DETAILS.sub('',B);F=[]
		for C in PATTERN_REASONING_BLOCK.finditer(B):F.append((C.start(),_Bd,C))
		for C in PATTERN_SERVER_TOOL_USE_BLOCK.finditer(B):F.append((C.start(),_Ab,C))
		for C in PATTERN_SERVER_TOOL_RESULT_BLOCK.finditer(B):F.append((C.start(),Q,C))
		for C in PATTERN_COMPACTION_DETAILS.finditer(B):F.append((C.start(),_s,C))
		for C in PATTERN_HIDDEN_BLOCK.finditer(B):F.append((C.start(),_Bs,C))
		if F:
			N={}
			for(W,H,D)in F:
				if H!=Q:continue
				I=dict(PATTERN_DATA_ATTR.findall(D.group(1)));G=I.get(R,'');A=J._decode_block_payload(G)if G else _A
				if isinstance(A,dict)and A.get(_B,'').endswith(_CO)and A.get(_M):N[A[_M]]=A
			O=set();F.sort(key=lambda t:t[0]);E=[];P=0
			for(W,H,D)in F:
				S=B[P:D.start()]
				if S.strip():E.append({_B:_F,_F:S})
				if H==_Bd:
					K=D.group(1);T=re.search('data-signature="([^"]*)"',K)
					if T:X=html.unescape(T.group(1));Y=D.group(2);Z=html.unescape(PATTERN_REASONING_QUOTED_LINE.sub('',Y)).strip();E.append({_B:_Q,_Q:Z,_Cg:X})
				elif H==_Ab:
					K=D.group(1);I=dict(PATTERN_DATA_ATTR.findall(K));G=I.get(R,'');A=J._decode_block_payload(G)if G else _A
					if isinstance(A,dict)and A.get(_B)==_Ab:
						E.append(A);U=I.get('result-payload-b64','');L=J._decode_block_payload(U)if U else _A
						if isinstance(L,dict)and L.get(_B,'').endswith(_CO):
							E.append(L)
							if L.get(_M):O.add(L[_M])
						else:
							M=A.get(_G,'')
							if M in N:E.append(N[M]);O.add(M)
							else:logger.warning('server_tool_use id=%r has no result carrier; replaying it unpaired will 400 the request',M)
				elif H==Q:
					K=D.group(1);I=dict(PATTERN_DATA_ATTR.findall(K));G=I.get(R,'');A=J._decode_block_payload(G)if G else _A
					if isinstance(A,dict)and A.get(_B,'').endswith(_CO):
						if A.get(_M)not in O:E.append(A)
				elif H==_Bs:
					A=J._decode_block_payload(D.group(1))
					if isinstance(A,list):E.extend(A for A in A if isinstance(A,dict)and A.get(_B))
				elif H==_s:E.append({_B:_s,_E:D.group(1).strip()})
				P=D.end()
			V=B[P:]
			if V.strip():E.append({_B:_F,_F:V})
			return E
		if B.strip():return[{_B:_F,_F:B}]
		return[]
	def _parse_assistant_tool_calls_string(I,content):
		J=content;E=[];K=0
		for L in PATTERN_TOOL_CALLS_BLOCK.finditer(J):E.append((_F,J[K:L.start()]));E.append((_FB,L.group(1)));K=L.end()
		E.append((_F,J[K:]));M=[];A=[];D=[]
		def Q():
			if A:M.append({_I:_R,_E:list(A)});A.clear()
			if D:M.append({_I:_c,_E:list(D)});D.clear()
		for(S,F)in E:
			if S==_F:
				if not F.strip():continue
				B=I._convert_content_to_claude_format(F,role=_R)
				if not B:continue
				if D:
					T={html.unescape(A.get('tool-use-id',''))for A in(dict(PATTERN_DATA_ATTR.findall(A.group(1)))for A in PATTERN_SERVER_TOOL_USE_BLOCK.finditer(F))if A.get('after-client')==_Bg}
					while B and B[0].get(_B)==_Ab and B[0].get(_G)in T:A.append(B.pop(0))
					Q()
				A.extend(B)
			else:
				C=dict(PATTERN_TOOL_CALLS_ATTRS.findall(F));G=html.unescape(C.get(_G,'')or'');N=html.unescape(C.get(_H,'')or'')
				if not G or not N:logger.warning("Skipping malformed <details type='tool_calls'> block (missing id/name) during history reconstruction");continue
				O=html.unescape(C.get(_W,'')or'');R=I._canonical_tool_result_text(html.unescape(C.get(_AA,'')or''));U=(C.get(_B0,_Bg)or _Bg)==_Bg;V=(C.get(_AR,_D2)or _D2)==_Bg
				try:
					H=json.loads(O)if O else{}
					if not isinstance(H,dict):H={}
				except(json.JSONDecodeError,ValueError):logger.warning(f"Failed to parse tool_use arguments for {N!r} ({len(O)}c)");H={}
				A.append({_B:_g,_G:G,_H:N,_J:H})
				if U:
					W=I._convert_tool_result_content(R)if R else'(no result)';P={_B:_U,_M:G,_E:W}
					if V:P[_AJ]=_C
				else:P={_B:_U,_M:G,_E:'tool execution was interrupted',_AJ:_C}
				D.append(P)
		Q();return M
	def _legacy_items(F,text):
		C=text
		if not isinstance(C,str)or'<details'not in C:return
		D=[]
		if _F6 in C:D=F._parse_assistant_tool_calls_string(C)
		if not D:D=[{_I:_R,_E:F._legacy_assistant_blocks(C)}]
		A=ItemStream()
		for E in D:
			if E[_I]==_R:
				A.begin_response()
				for B in E[_E]:A.add_block(B)
				A.end_response()
			else:
				for B in E[_E]:
					if B.get(_B)==_U:A.tool_result(B.get(_M,''),B,_tool_text(B.get(_E)))
		A.finish();return A.items if any(A.get(_B)!=_Z for A in A.items)else _A
	@staticmethod
	def _legacy_comparable(messages):
		C=[]
		for D in messages:
			B=[]
			for A in D[_E]:
				A={A:B for(A,B)in A.items()if A!=_m}
				if A.get(_B)==_F:
					A[_F]=PATTERN_CACHE_DIAGNOSTICS_BLOCK.sub('',A[_F])
					if B and B[-1].get(_B)==_F:B[-1][_F]+=A[_F];continue
				B.append(A)
			C.append([A for A in B if A.get(_B)!=_F or A[_F].strip()])
		return C
	def _migrate_legacy_message(A,message,convert):
		H=convert;B=message
		if B.get(_I)!=_R:return _CP,_A
		E=B.get(_K)if isinstance(B.get(_K),list)else[]
		if any(isinstance(A,dict)and A.get(_B)!=_Z for A in E):return _CP,_A
		C=(H(E)if E else _A)or[{_I:_R,_E:B.get(_E)or''}]
		if len(C)!=1 or not isinstance(C[0].get(_E),str):return _CP,_A
		D=A._legacy_items(C[0][_E])
		if D is _A:return _CP,_A
		def I(middle):return[{_I:_c,_E:'.'},*middle,{_I:_c,_E:'.'}]
		F=A._convert_messages_to_claude_format(I(C));G=A._convert_messages_to_claude_format(I(H(D)))
		if F[1:]==G[1:]:return _FC,D
		if F[2]==G[2]and A._legacy_comparable(F[1])==A._legacy_comparable(G[1]):return'reflowed',D
		return _Dp,_A
	async def _migrate_legacy_chats(V,prefix,apply):
		U='history';T='written';S='chats';G=prefix;from open_webui.models.chat_messages import ChatMessages as D;from open_webui.models.chats import Chats as E;from open_webui.utils.misc import convert_output_to_messages as W
		def X(output):return W(output,raw=_C,reasoning_format=_A,flatten_tool_images=_C)
		A={S:0,_CP:0,_FC:0,'reflowed':0,_Dp:0,T:0,_B2:0,_D3:[]};H=set();I=set()
		try:from open_webui.models.models import Models as Y;I={A.id for A in await Y.get_all_models()if str(A.base_model_id or'').startswith(G+'.')}
		except Exception as Z:logger.warning(f"Legacy migration: workspace models not listed, pipe models only: {Z}")
		def J(model_id):A=model_id;return str(A).startswith(G+'.')or str(A)in I
		a=getattr(D,'get_unique_counts_by_model',_A)or D.get_message_count_by_model
		for K in await a():
			if not J(K):continue
			L=0
			while(M:=await D.get_chat_ids_by_model_id(K,skip=L,limit=200)):H.update(M);L+=len(M)
		for B in sorted(H):
			A[S]+=1
			try:
				b=await E.get_messages_map_by_chat_id(B)or{};N=await E.get_chat_by_id(B);O=(((N.chat if N else _A)or{}).get(U)or{}).get(_O)or{};F={}
				for(C,P)in b.items():
					if not J(P.get(_Y,'')):continue
					Q,R=V._migrate_legacy_message(P,X);A[Q]+=1
					if Q==_Dp and len(A[_D3])<50:A[_D3].append(f"{B}/{C}")
					if R and isinstance(O.get(C),dict):F[C]={**O[C],_K:R}
				if F and apply:
					if await E.update_chat_by_id(B,{U:{_O:F}},touch=_D):A[T]+=1
					else:A[_B2]+=1
			except Exception:A[_B2]+=1;logger.exception(f"Legacy migration: chat {B} failed")
			await asyncio.sleep(0)
		return A
	def _start_legacy_migration(A,model):
		C=model;B=getattr(A.valves,'LEGACY_CHAT_MIGRATION',_AZ)
		if B==_AZ or'.'not in(C or'')or getattr(A,'_legacy_migration_mode',_A)==B:return
		A._legacy_migration_mode=B
		if _owui_version_below((0,12,2)):logger.warning(f"Legacy chat migration skipped: it needs OpenWebUI 0.12.2 or newer, this is {OPENWEBUI_VERSION}");return
		A._legacy_migration_task=asyncio.create_task(A._run_legacy_migration(C.split('.',1)[0],apply=B=='on'))
	async def _run_legacy_migration(G,prefix,apply):
		F='applied';E=prefix;B=apply
		try:from open_webui.env import DATA_DIR as H
		except ImportError:return
		C=os.path.join(str(H),f"anthropic_pipe_legacy_migration_{E}.json");D=C if B else C.replace('.json','.dryrun.json')
		if os.path.exists(C)or os.path.exists(D):return
		I=time.time()
		try:A=await G._migrate_legacy_chats(E,B)
		except Exception:logger.exception('Legacy chat migration failed');return
		A['seconds']=round(time.time()-I,1);A[F]=B;logger.info(f"Legacy chat migration ({F if B else'dry run'}): { {A:B for(A,B)in A.items()if A!=_D3}}")
		if A[_B2]:logger.warning(f"Legacy chat migration: {A[_B2]} chat(s) failed; delete {D} to retry")
		with open(D,'w',encoding=_AS)as J:json.dump({**A,'at':int(time.time())},J,indent=1)
	def _convert_tools_to_claude_format(B,__tools__,body,actual_model_name,__user__,__metadata__):
		A6='eager_input_streaming';A5='web_fetch_20250910';A4='web_search_20250305';A3='input_schema';o='max_uses';F=actual_model_name;D=[];E=set();U=set();P=_A;K=body.get(_b)
		if isinstance(K,dict):
			if K.get(_B)==_A0:P=(K.get(_A0)or{}).get(_H)
			elif K.get(_B)==_z:P=K.get(_H)
		I={_f,_y};V=B._native_tool_search_active(F,__user__);Q=set((__metadata__ or{}).get(_FD)or[]);p=set()
		if Q and V:I=I|{OWUI_SEARCH_TOOL_NAME,OWUI_CALL_TOOL_NAME}
		elif Q:p=Q
		A7=bool(__tools__ and _A7 in __tools__ and __tools__[_A7].get(_h));A8=bool(__tools__ and _Aq in __tools__ and __tools__[_Aq].get(_h));A9=bool(__tools__ and _Ap in __tools__ and __tools__[_Ap].get(_h));q=bool(__metadata__ and(__metadata__.get(_Ee)or __metadata__.get(_Ef)));W=B.valves.ENABLE_BASH_TOOL and A7 and q;X=B.valves.ENABLE_TEXT_EDITOR_TOOL and A8 and A9 and q;J=set()
		if((__tools__ or{}).get(_CT)or{}).get(_AQ)==_Ei and(B.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING and B.get_model_info(F).get(_Av,_D)):I=I|{_CT}
		if W:J.add(_A7)
		if X:J.update({_Aq,_Ap})
		if J:logger.debug(f"Open Terminal bridge active: hiding {sorted(J)} (bash={W}, text_editor={X})")
		r=[];s=[];Y=body.get(_A1,[])
		if Y:
			logger.debug(f"Found {len(Y)} built-in tools in body.tools")
			for t in Y:
				if t.get(_B)==_A0:
					Z=t.get(_A0,{});A=Z.get(_H)
					if not A or A in E or A.startswith('_'):continue
					if A in I:logger.info(f"Skipping body tool '{A}' — handled by Anthropic server tool");continue
					if A in J:logger.info(f"Skipping body tool '{A}' — bridged to native Claude tool");continue
					C={_H:A,_Ai:Z.get(_Ai,f"Tool: {A}"),A3:Z.get(_Cj,{_B:_AT,_A4:{}})};r.append(C);E.add(A)
					if A!=OWUI_CALL_TOOL_NAME and not(__tools__ and A in __tools__ and __tools__[A].get(_h)):U.add(A)
			D.extend(sorted(r,key=lambda t:t[_H]))
		if __tools__ and logger.isEnabledFor(logging.DEBUG):
			try:logger.debug(f"Converting {len(__tools__)} user tools: {json.dumps(__tools__,indent=2)}")
			except(TypeError,ValueError):AA=list(__tools__.keys())[:10];logger.debug(f"Converting {len(__tools__)} user tools (names): {AA}{'...'if len(__tools__)>10 else''}")
		elif not __tools__:logger.debug('No user tools to convert')
		L=B.valves.WEB_SEARCH or __metadata__.get(_DM,_D);u=owui_builtin_allowed(__metadata__,_f)
		if L and not u:logger.info("Web search skipped: the model's Web Search builtin tool is switched off");L=_D
		if L and not B.get_model_info(F).get(_FE,_C):logger.warning(f"Web search skipped: /v1/models reports no web search tool for {F}");L=_D
		if L:
			a=__user__[_L].WEB_SEARCH_USER_CITY or B.valves.WEB_SEARCH_USER_CITY;b=__user__[_L].WEB_SEARCH_USER_REGION or B.valves.WEB_SEARCH_USER_REGION;c=__user__[_L].WEB_SEARCH_USER_COUNTRY or B.valves.WEB_SEARCH_USER_COUNTRY;d=__user__[_L].WEB_SEARCH_USER_TIMEZONE or B.valves.WEB_SEARCH_USER_TIMEZONE;AB=B.get_model_info(F);AC=__user__[_L].ENABLE_DYNAMIC_FILTERING
			if AC and AB.get(_d,_D):R=_Ed
			else:R=A4
			e={_B:R,_H:_f}
			if R==A4:e[o]=__user__[_L].WEB_SEARCH_MAX_USES
			if a or b or c or d:
				M={_B:'approximate'}
				if a:M['city']=a
				if b:M['region']=b
				if c:M['country']=c
				if d:M['timezone']=d
				e['user_location']=M
			D.append(e);E.add(_f);logger.debug(f"Added web_search tool: {R}")
		f=B.get_model_info(F)
		if B.valves.WEB_FETCH and u:
			AD=__user__[_L].ENABLE_DYNAMIC_FILTERING
			if AD and f.get(_d,_D):S='web_fetch_20260209'
			else:S=A5
			v={_B:S,_H:_y}
			if S==A5:v[o]=__user__[_L].WEB_FETCH_MAX_USES
			D.append(v);E.add(_y);logger.debug(f"Added web_fetch tool: {S}")
		AE=B._normalize_model_name(F)
		if __user__[_L].ENABLE_ADVISOR_TOOL:
			w=AE;g=__user__[_L].ADVISOR_MODEL;h=[_As,_BX];i=h+[_Af,_BY];G=[_AM,_n]+i+[_At,_BZ,_Ag];j=G+[_q,_Ba,_AB,_AN];N=j+[_AO,_Am];AF={_As:h,_BX:h,_Af:i,_BY:i,_At:G,_BZ:G,_Ag:G,_AM:G,_n:G,_q:j,_Ba:j,_An:N+[_An],_AN:G+[_AN],_AB:G+[_AB,_AN],_AO:N,_B4:N+[_An,_B4],_Am:N,_Bu:N+[_An,_B4]};x=AF.get(w,[_n]);T=g
			if g not in x:T=x[0];logger.warning(f"Advisor '{g}' invalid for executor '{w}'. Downgrading to '{T}'")
			k={_B:'advisor_20260301',_H:_Ao,_Y:T}
			if __user__[_L].ADVISOR_MAX_USES>0:k[o]=__user__[_L].ADVISOR_MAX_USES
			if __user__[_L].ADVISOR_CACHING!=_AZ:k['caching']={_B:_F4,'ttl':__user__[_L].ADVISOR_CACHING}
			D.append(k);E.add(_Ao);logger.debug(f"Added advisor tool: model={T} max_uses={__user__[_L].ADVISOR_MAX_USES or'unlimited'} caching={__user__[_L].ADVISOR_CACHING}")
		if W:D.append({_B:'bash_20250124',_H:_A6});E.add(_A6);logger.debug('Added native bash tool (bridged to run_command)')
		if X:D.append({_B:'text_editor_20250728',_H:_BD,'max_characters':B.valves.TEXT_EDITOR_MAX_CHARACTERS});E.add(_BD);logger.debug(f"Added native text_editor tool (bridged to write_file+replace_file_content, max_characters={B.valves.TEXT_EDITOR_MAX_CHARACTERS})")
		if __tools__ and len(__tools__)>0:
			for(y,l)in __tools__.items():
				if not isinstance(l,dict)or _Ci not in l:logger.debug(f"Skipping invalid tool: {y} - missing spec");continue
				m=l[_Ci];A=m.get(_H,y)
				if A in E:continue
				if A in I:continue
				if A in p:continue
				if A.startswith('_'):logger.debug(f"Skipping private tool: {A}");continue
				if A in J:logger.debug(f"Skipping bridged Open Terminal tool: {A}");continue
				AG=m.get(_Ai,f"Tool: {A}");n=m.get(_Cj,{});z={_B:_AT,_A4:n.get(_A4,{})}
				if _t in n:z[_t]=n[_t]
				C={_H:A,_Ai:AG,A3:z};s.append(C);E.add(A)
			D.extend(sorted(s,key=lambda t:t[_H]))
		A0=normalize_tool_name_list(__user__[_L].TOOL_SEARCH_EXCLUDE_TOOLS);A0|={A for(A,B)in(__tools__ or{}).items()if(A not in OPENWEBUI_BUILTIN_TOOL_NAMES or A in OPENWEBUI_BUILTIN_TOOL_NAMES_SINCE_0_11_4)and isinstance(B,dict)and str(B.get(_AQ)or'').startswith(('builtin:','machine:',_Ej))}
		for C in D:
			if V and C.get(_H)in Q and C[_H]!=P:C[_Ar]=_C
			elif V:
				A=C[_H]
				if A not in U and A!=P and A not in A0:
					A1=json.dumps(C);AH=len(A1)
					if len(A1)>__user__[_L].TOOL_SEARCH_MAX_DESCRIPTION_LENGTH:C[_Ar]=_C
					else:logger.debug(f"Tool '{A}' will be loaded normally")
			if B.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:
				f=B.get_model_info(F)
				if f.get(_Av,_D):
					if _B not in C:C[_Cc]=[_DK]
			if _B not in C:C[A6]=_C
		if any(A.get(_Ar,_D)for A in D):
			if __user__[_L].TOOL_SEARCH_TYPE=='regex':A2={_B:'tool_search_tool_regex_20251119',_H:_Bi}
			else:A2={_B:'tool_search_tool_bm25_20251119',_H:_Bj}
			D.insert(0,A2)
		logger.debug(f"Total tools converted: {len(D)}")
		for H in D:
			O=[]
			if H.get(_Ar):O.append('DEFERRED')
			if H.get(_Cc):O.append(f"callers={H[_Cc]}")
			if H.get(_B):O.append(f"type={H[_B]}")
			if H.get(A6):O.append('eager_stream')
			logger.debug(f"  🔧 Tool: {H.get(_H)} [{_AP.join(O)or'normal'}]")
		return D,U
	def _native_tool_search_active(A,actual_model_name,__user__):
		if not __user__[_L].ENABLE_TOOL_SEARCH:return _D
		if A.valves.ENABLE_PROGRAMMATIC_TOOL_CALLING:return not A.get_model_info(actual_model_name).get(_Av,_D)
		return _C
	async def _may_read_file(D,record,user):
		B=user;A=record;C=(B or{}).get(_G)
		if not C:return _D
		if A.user_id==C:return _C
		try:from open_webui.utils.access_control.files import has_access_to_file as E;return B.get(_I)=='admin'or bool(await E(A.id,'read',D._owui_user(B)))
		except Exception as F:logger.warning(f"Access to file {A.id} could not be checked, only its owner may read it: {F}");return _D
	async def _load_file(C,file_id,user):
		B=file_id;A=await Files.get_file_by_id(B)
		if A and not await C._may_read_file(A,user):logger.warning(f"File {B} refused: the user may not read it");return
		return A
	async def _drop_unreadable_files(E,files,markers,user,status,told):
		async def B(file_id,name):
			A=file_id
			if not FILES_AVAILABLE or not isinstance(A,str)or not A:return _C
			if A in told:return _D
			try:B=await Files.get_file_by_id(A)
			except Exception:return _C
			if not B or await E._may_read_file(B,user):return _C
			told.add(A);logger.warning(f"File {A} refused: the user may not read it");await status.notification(f"{name or'A file'} was not sent to Claude: you do not have access to it.",type=_BP);return _D
		F=[A for A in files or[]if A.get(_B)!=_AY or await B(A.get(_G),A.get(_H,''))];C=[]
		for D in markers:
			A=D.split(_T,2)
			if len(A)==3 and A[1]in(_Ah,_D4,_C6):
				G,I,H=unquote(A[2]).partition(_T)
				if not await B(G,H):continue
			C.append(D)
		return F,C
	async def _get_pdf_base64_from_file_id(D,file_id,user=_A):
		A=file_id
		if not FILES_AVAILABLE:logger.warning('Files/Storage modules not available for PDF native upload');return
		try:
			B=await D._load_file(A,user)
			if not B:logger.warning(f"File not found: {A}");return
			E=B.meta.get(_CQ,'');F=B.meta.get(_H,B.filename)
			if E!=_FF and not F.lower().endswith(_D5):logger.debug(f"File {A} is not a PDF: {E}");return
			C=Storage.get_file(B.path);C=Path(C)
			if not C.is_file():logger.warning(f"PDF file not found on disk: {A}");return
			if D.valves.ANTHROPIC_BASE_URL.rstrip('/')==D._DEFAULT_API_BASE:G=67108864
			else:G=26214400
			H=C.stat().st_size
			if H>G:logger.warning(f"PDF too large for native upload: {H} bytes");return
			with open(C,'rb')as J:I=J.read();K=base64.b64encode(I).decode(_AS)
			logger.debug(f"Successfully encoded PDF: {A} ({len(I)} bytes)");return K,F
		except Exception as L:logger.error(f"Error reading PDF file {A}: {L}");return
	@staticmethod
	def _collect_file_ids(value):
		A=value;B=[]
		if isinstance(A,dict):
			for C in(_G,_CB):
				D=A.get(C)
				if isinstance(D,str)and D:B.append(D)
			for C in(_AY,_CU,_BG):
				E=A.get(C)
				if E is not _A:B.extend(Pipe._collect_file_ids(E))
		elif isinstance(A,list):
			for F in A:B.extend(Pipe._collect_file_ids(F))
		return B
	@staticmethod
	def _written_user_messages(processed_messages):
		B=[];C=-1
		for(E,D)in enumerate(processed_messages):
			if D.get(_I)!=_c:continue
			C+=1;A=D.get(_E);F=isinstance(A,list)and bool(A)and all(isinstance(A,dict)and A.get(_B)==_U for A in A)
			if not F:B.append((C,E))
		return B
	@classmethod
	def _resolve_full_context_anchors(N,marker_kind,accept,__files__,previous_marker_metadata,processed_messages,raw_messages=_A,include=_A,legacy_idx=_A):
		P=include;O=raw_messages;G={};H={}
		for V in previous_marker_metadata or[]:
			D=V.split(_T,2)
			if len(D)<3 or D[1]!=marker_kind:continue
			try:I=int(D[0])
			except ValueError:continue
			W=unquote(D[2]);J,Y,Q=W.partition(_T)
			if J:
				G[J]=I
				if Q:H[J]=Q
		B=[A for(A,B)in N._written_user_messages(processed_messages)];R=B[-1]if B else 0;K={}
		if O:
			L=-1
			for M in O:
				if not isinstance(M,dict)or M.get(_I)!=_c:continue
				L+=1
				for A in N._collect_file_ids(M.get(_AH)):
					if L<len(B):K.setdefault(A,B[L])
		for(A,X)in(legacy_idx or{}).items():S=[A for A in B if A<=X];K.setdefault(A,S[-1]if S else R)
		E={};F={}
		for C in __files__ or[]:
			if C.get(_B)!=_AY or not(P(C)if P else C.get(_C5)==_BE):continue
			A=C.get(_G)
			if not A:continue
			T=C.get(_H,'')
			if not accept(T):continue
			E[A]=G.get(A,K.get(A,R));F[A]=T
		for(A,I)in G.items():
			if A in E:continue
			E[A]=I
			if A in H:F[A]=H[A]
		U=sorted(E.items(),key=lambda kv:(kv[1],kv[0]));return{A:B for(A,B)in U},{A:F[A]for(A,B)in U if A in F}
	async def _get_file_text_from_file_id(E,file_id,user=_A):
		B=file_id
		if not FILES_AVAILABLE:return
		try:C=await E._load_file(B,user)
		except Exception as F:logger.warning(f"Full-context text: could not load file {B}: {F}");return
		if not C:return
		D=getattr(C,_N,_A);A=D.get(_E)if isinstance(D,dict)else _A
		if isinstance(A,str)and A.strip():return A.strip()
	@staticmethod
	async def _owui_always_full_context():
		try:from open_webui.models.config import Config as A;return bool(await A.get('rag.full_context'))
		except Exception:return _D
	async def _full_text_file_ids(E,__files__,__metadata__,user=_A):
		H=await E._owui_always_full_context();B={A[_G]for A in __files__ or[]if A.get(_B)==_AY and A.get(_G)and(A.get(_C5)==_BE or H and not A.get(_Dq)and not A.get('docs'))}
		for C in(__metadata__ or{}).get('sources')or[]:
			if not isinstance(C,dict):continue
			F=C.get(_x)or{};A=F.get(_G);D=C.get(_CR)or[]
			if F.get(_B)!=_AY or not A or A in B or len(D)!=1:continue
			G=await E._get_file_text_from_file_id(A,user)
			if G and isinstance(D[0],str)and D[0].strip()==G:B.add(A)
		return B
	@staticmethod
	def _native_pdf_ids(__files__,previous_marker_metadata=_A):
		E={}
		for G in previous_marker_metadata or[]:
			C=G.split(_T,2)
			if len(C)<3 or C[1]not in(_Ah,_D4):continue
			A,H,D=unquote(C[2]).partition(_T)
			if A:E.setdefault(A,(C[1],D))
		F={A:C for(A,(B,C))in E.items()if B==_Ah}
		for B in __files__ or[]:
			A=B.get(_G);D=B.get(_H,'')
			if B.get(_B)==_AY and A and A not in E and B.get(_C5)==_BE and D.lower().endswith(_D5)and not B.get(_Dq)and not B.get('docs'):F[A]=D
		return F
	async def _get_full_context_texts(C,__files__,previous_marker_metadata,processed_messages,raw_messages=_A,exclude_pdfs=_C,full_text_ids=_A,native_pdf_ids=_A,user=_A):
		G=full_text_ids;D={};E=[];A=[]
		if not FILES_AVAILABLE:return D,E,A
		H=_A
		if G is not _A:H=lambda f:f.get(_G)in G and f.get(_G)not in(native_pdf_ids or())
		K,L=C._resolve_full_context_anchors(_D4,lambda name:not(exclude_pdfs and name.lower().endswith(_D5)),__files__,previous_marker_metadata,processed_messages,raw_messages,include=H)
		for(B,I)in K.items():
			J=await C._get_file_text_from_file_id(B,user)
			if not J:continue
			F=L.get(B)or B;D.setdefault(I,[]).append({_B:_F,_F:f'<source name="{F}">\n{J}\n</source>'});A.append(F);E.append(C._create_metadata_marker(_D4,f"{B}:{F}",messagenum=I))
		if A:logger.debug(f"📎 Full-context text: anchored {len(A)} file(s) as cacheable blocks")
		return D,E,A
	async def _get_full_context_pdfs(A,__files__,previous_marker_metadata,processed_messages,raw_messages=_A,native_pdf_ids=_A,user=_A):
		E=native_pdf_ids;B={};C=[]
		if not FILES_AVAILABLE:return B,C
		I,J=A._resolve_full_context_anchors(_Ah,lambda name:name.lower().endswith(_D5),__files__,previous_marker_metadata,processed_messages,raw_messages,include=_A if E is _A else lambda f:f.get(_G)in E)
		for(D,F)in I.items():
			G=await A._get_pdf_base64_from_file_id(D,user)
			if not G:continue
			K,L=G;H=J.get(D)or L;B.setdefault(F,[]).append({_B:_CR,_x:{_B:_Dl,_C_:_FF,_N:K},_Al:H});C.append(A._create_metadata_marker(_Ah,f"{D}:{H}",messagenum=F))
		return B,C
	async def _save_output_file(J,file_id,api_key,user_id):
		I='size';A=file_id
		try:import hashlib as K,io,uuid;F=J._build_anthropic_client(api_key);G=await F.beta.files.retrieve_metadata(file_id=A);E=getattr(G,_Dr,A)or A;L=await F.beta.files.download(file_id=A);B=await L.read();C=str(uuid.uuid4());M=f"code_exec_{C}_{E}";S,N=Storage.upload_file(io.BytesIO(B),M,{});D=getattr(G,'mime_type',_A)or'application/octet-stream';O=D.startswith('text/')or D==_EX;P={_E:B.decode(_AS,_AL).replace('\x00','')}if O else{};Q=K.sha256(B).hexdigest();await Files.insert_new_file(user_id=user_id,form_data=type('FileForm',(),{_BW:lambda self_:{_G:C,'hash':Q,_Dr:E,_B1:N,_N:P,_CU:{_CQ:D,I:len(B),_x:'anthropic_code_execution','anthropic_file_id':A}}})());H=D.startswith('image/');return{_B:_Bz if H else _AY,_G:C,_l:f"/api/v1/files/{C}/content"if H else C,_H:E,I:len(B),_CQ:D}
		except Exception as R:logger.error(f"Failed to download file {A}: {R}");return
	@staticmethod
	def _insert_file_blocks(processed_messages,blocks_by_user_msg):
		C=[A for A in processed_messages if A[_I]==_c]
		for(D,F)in blocks_by_user_msg.items():
			if D>=len(C):continue
			E=C[D];A=E[_E]
			if isinstance(A,str):A=[{_B:_F,_F:A}]
			B=0
			while B<len(A)and A[B].get(_B)==_U:B+=1
			E[_E]=A[:B]+F+A[B:]
	def _effective_api_key(A,user):B=getattr((user or{}).get(_L),_CL,'')or'';return B.strip()or A.valves.ANTHROPIC_API_KEY
	def _api_key_scope(A,api_key):import hashlib as B;C=decrypt_valve_secret(api_key).strip(),A.valves.ANTHROPIC_BASE_URL.strip().rstrip('/')or A._DEFAULT_API_BASE,(A.valves.ANTHROPIC_WORKSPACE_ID or'').strip();return B.sha256(_k.join(C).encode()).hexdigest()[:16]
	async def _process_files_api_data(B,__files__,__event_emitter__,processed_messages,previous_marker_metadata=_A,raw_messages=_A,user=_A,container_since=_A):
		f='anthropic_file_ids';e='anthropic_file_msg_idx';V=container_since;U=previous_marker_metadata;T=processed_messages;K=user;W={};X=[];Y={};L=StatusEmitter(__event_emitter__);M=B._effective_api_key(K);Z=B._api_key_scope(M)
		async def N(name,reason):A=reason;A=A.replace(decrypt_valve_secret(M).strip()or'\x00','[API key]');logger.error(f"Files API upload of {name} failed: {A}");await L.notification(f"{name} could not be uploaded to Anthropic: {A[:200]}",type=_BP)
		import io;I={};a={}
		for E in __files__ or[]:
			A=E.get(_G)
			if E.get(_B)!=_AY or not A or E.get('docs')or E.get(_Dq)not in(_A,'',f"file-{A}"):continue
			C=await B._load_file(A,K);O=(C.meta if C else _A)or{};g=E.get(_CQ)or O.get(_CQ)or''
			if g.startswith('image/'):continue
			I[A]=C
			if isinstance(O.get(e),int):a[A]=O[e]
		b,h=B._resolve_full_context_anchors(_C6,lambda name:_C,__files__,U or[],T,raw_messages,include=lambda f:f.get(_G)in I,legacy_idx=a);i=B._build_anthropic_client(M);c={}
		for j in U or[]:
			F=j.split(_T,2)
			if len(F)==3 and F[1]==_C6 and F[0].isdigit():c.setdefault(unquote(F[2]).partition(_T)[0],set()).add(int(F[0]))
		P=B._written_user_messages(T);k=P[-1][0]if P else 0;Q=_A
		if V is not _A:Q=max((A for(A,B)in P if B<V),default=0)
		for A in sorted(b):
			C=I[A]if A in I else await B._load_file(A,K);D=h.get(A)or getattr(C,_Dr,_A)or A
			if not C:await N(D,'the file no longer exists or you do not have access to it.');continue
			G=(C.meta or{}).get(f);G=G if isinstance(G,dict)else{};H=G.get(Z)
			if not H:
				try:
					R=Storage.get_file(C.path)
					if not R or not Path(R).is_file():await N(D,"the file is missing in Open WebUI's storage.");continue
					with open(R,'rb')as l:m=l.read()
					await L.activity(f"☁️ Uploading {D}...");n=await i.beta.files.upload(file=(D,io.BytesIO(m)));H=n.id;await Files.update_file_metadata_by_id(A,{f:{**G,Z:H}});logger.info(f"☁️ Uploaded {A} → {H}");await L.complete(f"☁️ Uploaded {D}")
				except Exception as o:await N(D,str(o));continue
			d=c.get(A,set());J=d or{b[A]}
			if Q is _A or max(J)<Q:J=J|{k}
			for S in sorted(J):
				W.setdefault(S,[]).append({_B:_Em,_CB:H})
				if S not in d:X.append(B._create_metadata_marker(_C6,f"{A}:{D}",messagenum=S))
			Y[A]=D
		return W,X,Y
	async def _validate_and_get_skills(H,skill_names,api_key,__event_emitter__=_A):
		U='custom';T='latest';S='docx';R='pptx';Q='xlsx';M=skill_names;L='latest_version';I=api_key;G='display_title'
		if not M:return[]
		J=StatusEmitter(__event_emitter__)if __event_emitter__ else _A
		async def Z(description,*,done=_D,hidden=_A):
			if J:await J.emit(description,done=done,hidden=hidden)
		async def a(content,*,type=_BP):
			if J:await J.notification(content,type=type)
		if I not in H._validated_skills_cache:H._validated_skills_cache[I]={}
		D=H._validated_skills_cache[I];E=[A for A in M if A not in D]
		if E:
			logger.debug(f"🔧 Validating {len(E)} skills via API: {E}");await Z('🔧 Validating Skills...',hidden=_C)
			try:
				V=H._build_anthropic_client(I);B={}
				def W(info):
					C=info;D=C.get(_G,'');E=C.get(G,'')or D
					for F in(D,D.lower(),E.lower()):
						if F:B[F]=C
					A=f"{D} {E}".lower()
					if Q in A or'excel'in A or'spreadsheet'in A:B.setdefault(Q,C)
					if R in A or'powerpoint'in A or'presentation'in A:B.setdefault(R,C)
					if S in A or'word'in A or _CR in A:B.setdefault(S,C)
					if _Ah in A:B.setdefault(_Ah,C)
				try:
					b=await V.beta.skills.list(source=_Bh,betas=[_CZ])
					for C in b.data:N={_G:C.id,_B:_Bh,_x:_Bh,G:getattr(C,G,C.id),L:getattr(C,L,T)};W(N)
				except Exception as F:logger.warning(f"Failed to fetch Anthropic skills: {F}")
				try:
					c=await V.beta.skills.list(source=U,betas=[_CZ])
					for C in c.data:N={_G:C.id,_B:U,_x:U,G:getattr(C,G,C.id),L:getattr(C,L,T)};W(N)
				except Exception as F:logger.warning(f"Failed to fetch custom skills: {F}")
				logger.debug(f"🔧 Found {len(B)} available skills")
				for A in E:
					X=A.lower().strip()
					if A in B:D[A]=B[A];logger.debug(f"✓ Validated skill '{A}' (exact match)")
					elif X in B:D[A]=B[X];logger.debug(f"✓ Validated skill '{A}' (case-insensitive match)")
					else:D[A]=_A;logger.warning(f"✗ Invalid skill '{A}' - not found in available skills")
			except Exception as F:
				logger.error(f"Failed to validate skills: {F}")
				for A in E:D[A]=_A
		O=[];P=[]
		for A in M:
			K=D.get(A)
			if K:Y=A.lower().strip();d=Y if K.get(_B)==_Bh and Y in{R,Q,S,_Ah}else K[_G];O.append({_B:K[_B],'skill_id':d,'version':T})
			else:P.append(A)
		if P:await a(f"⚠️ Invalid Anthropic API Skills ignored: {_AP.join(P)}. These are Anthropic API Skills, not OpenWebUI Skills.")
		logger.debug(f"🔧 Returning {len(O)} validated skills");return O
	def _remove_sources_from_rag(F,rag_content,filenames_to_remove):
		C=rag_content;B=filenames_to_remove
		if not B:return C
		A=C
		for D in B:E=re.compile(f'<source[^>]*name="{re.escape(D)}"[^>]*>.*?</source>\\s*',re.DOTALL);A=E.sub('',A)
		if PATTERN_EMPTY_CONTEXT.search(A)or not PATTERN_SOURCE_TAGS.search(A):logger.debug(f"📋 RAG: All sources removed, clearing entire RAG message");return''
		logger.debug(f"📋 RAG: Removed {len(B)} source(s) from RAG content");return A
	def _remove_specific_sources_from_rag_message(P,processed_messages,filenames_to_remove):
		I=filenames_to_remove;G=processed_messages
		if not I:return
		for J in range(len(G)-1,-1,-1):
			K=G[J]
			if K.get(_I)!=_c:continue
			H=K.get(_E)
			if not isinstance(H,list):continue
			L=_D;D=[]
			for B in H:
				if B.get(_B)!=_F:D.append(B);continue
				A=B.get(_F,'');M=PATTERN_RAG_MESSAGE.search(A)
				if M:E,F=M.span()
				elif _F5 in A and B is H[-1]:E,F=0,len(A)
				else:D.append(B);continue
				Q=A[E:F];N=P._remove_sources_from_rag(Q,I)
				if not N:C=A[:E]+A[F:];logger.debug(f"📋 RAG: Removed entire RAG block (all sources matched)")
				else:C=A[:E]+N+A[F:];logger.debug(f"📋 RAG: Kept partial RAG content (some sources remain)")
				C=C.strip()
				if C:O=dict(B);O[_F]=C;D.append(O)
				L=_C
			if L:G[J][_E]=D;return
	def _extract_and_remove_memories(H,text):
		A=text
		if'<memory_context>'not in A and'User Context:'not in A:return A.strip(),_A
		B=[]
		def F(match):
			A=match.group(1).strip()
			if A:B.append(A)
			return''
		C=PATTERN_MEMORY_CONTEXT.sub(F,A);D=PATTERN_USER_CONTEXT.search(C)
		if D:
			E=D.group(1).strip()
			if E:B.append(f"User Context:\n{E}")
			C=C[:D.start()]
		G=_CN.join(B)if B else _A;return C.strip(),G
	CONTAINER_LIFETIME_SECONDS=2505600
	def _container_signature(A,user,container):
		B=os.environ.get(_ES,'').strip();C=str((user or{}).get(_G)or'')
		if not(B and C):return''
		try:D=A._api_key_scope(A._effective_api_key(user))
		except ValueError:return''
		E='\x00'.join(('anthropic-container',C,D,container));return hmac.new(B.encode(),E.encode(),hashlib.sha256).hexdigest()
	def _container_marker_value(A,user,container_id):B=f"{int(time.time())+A.CONTAINER_LIFETIME_SECONDS}:{container_id}";C=A._container_signature(user,B);return f"{C}:{B}"if C else''
	def _own_container_id(C,user,marker_value):
		D,E,A=marker_value.partition(_T);B=C._container_signature(user,A)
		if not B or not hmac.compare_digest(D.encode(),B.encode()):return
		F,E,G=A.partition(_T);return G if int(F)>time.time()else _A
	def _create_metadata_marker(B,id,value,messagenum=0):A=quote(value,safe='');return f" [](anthropic:{messagenum}:{id}:{A}) "
	def _extract_metadata_marker_from_message(B,message):
		C=message;D=[]
		if not isinstance(C,dict):return D
		if C.get(_I)==_R:
			J=_A;A=C.get(_E)
			if isinstance(A,list):
				for E in A:
					if isinstance(E,dict)and E.get(_B)==_F:
						H=E.get(_F,'');F=B.METADATA_PATTERN.findall(H)
						for G in F:D.append(G)
						I=B.METADATA_PATTERN.sub('',H);E[_F]=I
			elif isinstance(A,str):
				F=B.METADATA_PATTERN.findall(A)
				for G in F:D.append(G)
				C[_E]=B.METADATA_PATTERN.sub('',A)
		return D
	@staticmethod
	def _encode_block_payload(payload):A=json.dumps(payload,ensure_ascii=_D,separators=(_p,_T));return base64.b64encode(A.encode(_AS)).decode(_Do)
	@staticmethod
	def _decode_block_payload(payload_b64):
		try:A=json.loads(base64.b64decode(payload_b64).decode(_AS));return without_file_refs(A)if _is_result_block(A)else A
		except Exception:return
	@staticmethod
	def _block_visibility_key(name):
		A=name;B=A[:-len(_CO)]if A.endswith(_CO)else A
		if B.startswith(_Dj):return _Dj
		if B.endswith(_i):return _i
		return B
	def _is_block_hidden(B,name):
		if SLIM_OUTPUT.get():return _C
		A=HIDDEN_BLOCKS.get()
		if not A:return _D
		return B._block_visibility_key(name)in A
	@staticmethod
	def _parse_hidden_blocks(raw):
		A=raw
		if isinstance(A,str):A=A.split(_p)
		if not A:return frozenset()
		return frozenset(str(A).strip()for A in A if str(A).strip())
	def _format_hidden_block(B,payloads,label_id=''):
		A=label_id
		if SLIM_OUTPUT.get():return''
		C=f"-{re.sub('[^A-Za-z0-9_]','',A)}"if A else'';return f"\n\n[anthropic-hidden{C}]: #{B._encode_block_payload(payloads)}\n"
	@staticmethod
	def _stringify_terminal_result(result):
		A=result
		if isinstance(A,tuple)and A:A=A[0]
		if isinstance(A,str):return A
		try:return json.dumps(A,ensure_ascii=_D,default=str)
		except(TypeError,ValueError):return str(A)
	async def _emit_terminal_event(D,emitter,event_type,path=''):
		B=event_type;A=emitter
		if not A:return
		C={_B1:path}if path else{}
		try:await A({_B:f"terminal:{B}",_N:C})
		except Exception:logger.debug('terminal:%s event emit failed',B,exc_info=_C)
	async def _dispatch_bash_tool(A,tool_input,__tools__,emitter=_A):
		G='cd ~';E=emitter;D=tool_input
		try:
			B=__tools__.get(_A7,{}).get(_h)
			if not B:return _FG
			if D.get('restart'):
				try:await B(command=G,wait=10)
				except TypeError:await B(command=G)
				await A._emit_terminal_event(E,_A7);return'Bash session reset (working dir → $HOME).'
			F=D.get(_Ak,'')
			if not F:return'Error: missing required parameter `command`.'
			H=await A._run_terminal_command(__tools__,F);await A._emit_terminal_event(E,_A7);return H
		except MachineOffline as C:return f"Error: {C}"
		except Exception as C:logger.exception('bash dispatch failed');return f"Error executing bash command: {C}"
	async def _run_terminal_command(C,__tools__,command):
		P=command;I=__tools__.get(_A7,{}).get(_h)
		if not I:return _FG
		J=max(5,int(C.valves.BASH_TOOL_TIMEOUT));S=time.monotonic()+J
		try:F=await I(command=P,wait=min(J,300))
		except TypeError:F=await I(command=P)
		A=C._parse_terminal_payload(F)
		if not isinstance(A,dict)or _G not in A:return C._stringify_terminal_result(F)
		Q=A.get(_P)
		if Q and Q!=_Cr:return C._format_bash_process_result(A)
		if A.get(_D6):return C._format_bash_process_result(A)
		E=A[_G];G=__tools__.get(_DB,{}).get(_h)
		if not G:return C._stringify_terminal_result(F)
		K=.25;H=0;L=list(A.get(_K)or[]);D=A;M=_C
		while _C:
			R=S-time.monotonic()
			if R<=0:D[_P]=D.get(_P)or'timeout';D[_Ds]=J;break
			try:
				if M:N=await G(process_id=E,offset=H,wait=min(R,25))
				else:await asyncio.sleep(K);K=min(K*2,2.);N=await G(process_id=E,offset=H)
			except TypeError:
				if M:M=_D;continue
				N=await G(process_id=E)
			B=C._parse_terminal_payload(N)
			if not isinstance(B,dict):D={_G:E,_P:_j};break
			if _P not in B and _K not in B:L.append(json.dumps(B));D={_G:E,_P:_AR};break
			D=B;O=B.get(_K)or[]
			if isinstance(O,list):L.extend(O);H=B.get('next_offset',H+len(O))
			if B.get(_P)and B[_P]!=_Cr:break
		D[_K]=L;return C._format_bash_process_result(D)
	async def _await_tool_approval(I,tool_call_data):
		B=tool_call_data;E,F=TOOL_APPROVAL.get()
		if E not in('ask',_A_)or F is _A:return _C,_A
		if E==_A_ and B.get(_Ek)is _D:return _C,_A
		A=B.get(_H,_z);D=B.get(_DW,B.get(_J))
		try:C=json.dumps(D or{},ensure_ascii=_D,indent=2)
		except(TypeError,ValueError):C=str(D)
		if len(C)>2000:C=C[:2000]+'\n… (truncated)'
		try:G=await F({_B:'confirmation',_N:{_Al:f"Run tool: {A}?",_Z:f"The model wants to call `{A}` with:\n\n```json\n{C}\n```",_FB:{_G:B.get(_G),_H:A,_W:D or{}}}})
		except Exception as H:logger.warning("Tool approval prompt failed for '%s': %s",A,H);G=_D
		if G is _C:logger.info("Tool '%s' approved by user",A);return _C,_A
		logger.info("Tool '%s' denied by user",A);return _D,json.dumps({_AR:f"The user denied permission to run '{A}'."},ensure_ascii=_D)
	async def _await_tool_task_result(C,tool_call_data,awaitable,timeout_s=_A,ask=_C):
		D=awaitable;B=tool_call_data;A=timeout_s;J,K,E=B.get(_CA)or('',{},{});F=E.get(_AQ)
		if A is _A and F in OWUI_WAITING_TOOL_IDS:A=float('inf')
		if A is _A:A=getattr(C.valves,'TOOL_CALL_TIMEOUT',C.TOOL_CALL_TIMEOUT);A=max(A,_machine_wait_limit(J,K,E))
		G,H=_C,_A
		if ask and F!=_Eh:G,H=await C._await_tool_approval(B)
		if not G:
			if hasattr(D,'close'):D.close()
			return B,H,_A
		I=TOOL_STARTED.get()
		if I is not _A:I(B.get(_G,''))
		try:L=await asyncio.wait_for(D,timeout=max(1,float(A)));return B,L,_A
		except asyncio.TimeoutError:return B,_A,TimeoutError(f"tool call timed out after {A}s")
		except Exception as M:return B,_A,M
	@staticmethod
	def _owui_user(user):
		try:from open_webui.models.users import UserModel as A;return A(**{A:B for(A,B)in user.items()if A!=_L})
		except Exception:return user
	async def _finish_tool_result(E,request,metadata,user,emitter,resolved,raw):
		N='mimeType';J=metadata;I=request;F=user;A=raw;B,K,L=resolved;G=(L or{}).get(_B)or'pipe';C,D,H=A,[],_A
		if G==_C9 and isinstance(A,tuple):
			try:from open_webui.utils.middleware import build_machine_file_tool_result as O,machine_event_handler as P;C=O(B,K,A,L,J)or A;H=P
			except ImportError:0
		elif G=='mcp'and isinstance(A,list):D=[E._build_tool_result_image_block(A[N].split('/',1)[1],A[_N],F)for A in A if isinstance(A,dict)and A.get(_B)==_Bz and A.get(N)in E.ANTHROPIC_IMAGE_TYPES and A.get(_N)]
		if not(PROCESS_TOOL_RESULT_AVAILABLE and I):return A[0]if isinstance(A,tuple)and A else A,[],[],D
		try:C,M,Q=await process_tool_result(I,B,C,G,metadata=J,user=E._owui_user(F))
		except Exception as R:logger.warning(f"process_tool_result failed for '{B}': {R}");return A[0]if isinstance(A,tuple)and A else A,[],[],D
		D.extend(E._tool_result_file_images(M,F))
		if H:
			try:await H(B,K,C,emitter)
			except Exception:logger.debug("machine event for '%s' failed",B,exc_info=_C)
		return C,M or[],Q or[],D
	@staticmethod
	def _parse_terminal_payload(raw):
		A=raw
		if isinstance(A,tuple)and A:A=A[0]
		if isinstance(A,str):
			try:return json.loads(A)
			except(TypeError,ValueError):return A
		return A
	@staticmethod
	def _format_bash_process_result(data):
		K='log_path';A=data;E=[];G=[]
		for C in A.get(_K)or[]:
			if isinstance(C,dict):L=C.get(_BF)or C.get(_B)or _BU;M=C.get(_N)or C.get(_F)or'';(G if L==_BV else E).append(str(M))
			else:E.append(str(C))
		H=''.join(E).rstrip();I=''.join(G).rstrip();D=[]
		if H:D.append(H)
		if I:D.append(f"[stderr]\n{I}")
		B=[];F=A.get(_P)
		if F and F not in(_B0,_A8):B.append(f"status={F}")
		J=A.get('exit_code')
		if J not in(_A,0):B.append(f"exit_code={J}")
		if A.get('truncated'):B.append('truncated=true')
		if _Ds in A:B.append(f"timed_out_after_s={A[_Ds]}")
		if A.get(_D6):
			B.append(f"process_id={A.get(_G)}")
			if A.get(K):B.append(f"log_path={A[K]}")
		if B:D.append('['+' '.join(B)+']')
		if A.get(_D6):D.append(str(A[_D6]))
		if not D:return'(no output)'
		return _k.join(D)
	async def _dispatch_text_editor_tool(A,tool_input,__tools__,emitter=_A):
		G=emitter;B=tool_input
		try:
			D=B.get(_Ak,'');C=B.get(_B1,'');N=__tools__.get(_A7,{}).get(_h)
			if D=='view':
				if not N:return'Error: run_command callable required for `view`.'
				H=B.get('view_range');E=C.replace("'","'\\''")
				if H and isinstance(H,list)and len(H)==2:
					J,O=H
					if O==-1:F=f"sed -n '{int(J)},$p' '{E}' | nl -ba -s': ' -w1"
					else:F=f"sed -n '{int(J)},{int(O)}p' '{E}' | nl -ba -s': ' -v{int(J)} -w1"
				else:F=f"if [ -d '{E}' ]; then ls -la '{E}'; else cat -n '{E}'; fi"
				I=await A._run_terminal_command(__tools__,F);await A._emit_terminal_event(G,_DA,C);K=A.valves.TEXT_EDITOR_MAX_CHARACTERS
				if len(I)>K:I=I[:K]+f"\n…[truncated to {K} chars]"
				return I
			elif D=='str_replace':
				P=__tools__.get(_Ap,{}).get(_h)
				if not P:return'Error: replace_file_content callable is not available.'
				R=B.get('old_str','');S=B.get('new_str','');L=await P(path=C,old_str=R,new_str=S);await A._emit_terminal_event(G,_Ap,C);return A._stringify_terminal_result(L)
			elif D==_Ck:
				Q=__tools__.get(_Aq,{}).get(_h)
				if not Q:return'Error: write_file callable is not available.'
				T=B.get(_DX,'');L=await Q(path=C,content=T);await A._emit_terminal_event(G,_Aq,C);return A._stringify_terminal_result(L)
			elif D=='insert':
				if not N:return'Error: run_command callable required for `insert`.'
				U=int(B.get('insert_line',0));V=B.get('insert_text','');W=json.dumps({_B1:C,'line':U,_F:V},ensure_ascii=_D);F=rf"""python3 <<'PYEOF'
import json
d=json.loads({json.dumps(W)})
p=d['path']; ln=d['line']; t=d['text']
with open(p,'r',encoding='utf-8') as f: lines=f.readlines()
ins=t if t.endswith('\n') else t+'\n'
lines.insert(ln, ins)
with open(p,'w',encoding='utf-8') as f: f.writelines(lines)
print(f'Inserted {{len(ins.splitlines())}} line(s) at position {{ln}} in {{p}}')
PYEOF""";X=await A._run_terminal_command(__tools__,F);await A._emit_terminal_event(G,_Ap,C);return X
			else:return f"Error: unsupported text_editor command '{D}'."
		except MachineOffline as M:return f"Error: {M}"
		except Exception as M:logger.exception('text_editor dispatch failed');return f"Error in text_editor.{B.get(_Ak,_o)}: {M}"
	def _format_server_tool_use_block(D,tool_name,tool_use_id,tool_input,display_body='',*,result_payload=_A,result_block_type='',result_summary='',result_display_body='',after_client=_D):
		L=result_payload;K=display_body;G=result_block_type;E=tool_use_id;B=tool_name;A=tool_input;M={_B:_Ab,_G:E,_H:B,_J:A if isinstance(A,(dict,list))else{}};P=D._encode_block_payload(M);Q={_f:'🔍',_y:'🌐',_Bi:'🧰',_Bj:'🧰',_Ao:'🧑\u200d⚖️'}.get(B,'🔧');C=''
		if isinstance(A,dict):
			C=A.get(_Bt)or A.get(_l)or''
			if not C:
				for R in('patterns',_Dt):
					H=A.get(R)
					if isinstance(H,list)and H:C=_AP.join(str(A)for A in H[:3]);break
		I=f"{Q} {B}"
		if C:I+=f": {str(C)[:120]}"
		N='';F={_B:G,_M:E,_E:L}if L is not _A and G else _A
		if D._is_block_hidden(B):S=[M]+([F]if F else[]);return D._format_hidden_block(S,E)
		if F is not _A:T=D._encode_block_payload(F);N=f' data-result-kind="{html.escape(G)}" data-result-payload-b64="{T}"';O=result_summary or I;J=result_display_body or K
		else:O=I;J=K
		U=f"{J}\n"if J else'';V=' data-after-client="true"'if after_client else'';return f'<details type="tool_calls" done="true" data-block-kind="server_tool_use" data-tool-name="{html.escape(B)}" data-tool-use-id="{html.escape(E)}" data-payload-b64="{P}"{V}{N}>\n<summary>{html.escape(O)}</summary>\n{U}</details>\n'
	def _format_server_tool_result_block(B,block_type,tool_use_id,content_payload,display_body='',summary_text=''):
		D=display_body;C=tool_use_id;A=block_type;E={_B:A,_M:C,_E:content_payload}
		if B._is_block_hidden(A):return B._format_hidden_block([E],C)
		F=B._encode_block_payload(E);G=summary_text or A;H=f"{D}\n"if D else'';return f'<details type="tool_calls" done="true" data-block-kind="server_tool_result" data-block-type="{html.escape(A)}" data-tool-use-id="{html.escape(C)}" data-payload-b64="{F}">\n<summary>{html.escape(G)}</summary>\n{H}</details>\n'
	def _serialize_tool_result_content(B,result_block):
		A=result_block
		if A is _A:return
		if hasattr(A,_BW):
			try:return A.model_dump(exclude_none=_C,mode='json')
			except Exception:
				try:return A.model_dump(exclude_none=_C)
				except Exception:return
		if isinstance(A,(dict,list,str,int,float,bool)):return A
	async def _persist_server_tool_result(B,content_block,block_type,emit_message_delta,summary_text=''):
		D=block_type;C=content_block;E=getattr(C,_M,'')or''
		if not E:return
		F=getattr(C,_E,_A);A=B._serialize_tool_result_content(F)
		if A is _A:A={}
		G=B._format_server_tool_result_block(block_type=D,tool_use_id=E,content_payload=A,display_body='',summary_text=summary_text or D);await emit_message_delta(G)
	def _format_compaction_block(A,summary):
		B=summary
		if A._is_block_hidden(_s):return A._format_hidden_block([{_B:_s,_E:B}])
		return f'''<details type="compaction">
<summary>📦 Context Summary</summary>

{B}

</details>

'''
	@staticmethod
	def _append_block_to_text(text,block):
		B=block;A=text
		if not A:return B
		if not B:return A
		if A.endswith((_k,'\r'))or B.startswith((_k,'\r')):return A+B
		return f"{A}\n{B}"
	def _format_thinking_block(F,content,duration=_A,signature=_A):
		B=signature;A=duration
		if SLIM_OUTPUT.get():return''
		C=_k.join(f"> {html.escape(A)}"if not A.startswith('>')else html.escape(A)for A in content.splitlines());D=f' data-signature="{html.escape(B)}"'if B else''
		if A is not _A:E=int(A);return f'<details type="reasoning" done="true" duration="{E}"{D}>\n<summary>Thought for {E} seconds</summary>\n{C}\n</details>\n'
		else:return f'<details type="reasoning" done="false"{D}>\n<summary>Thinking…</summary>\n{C}\n</details>\n'
	def _format_tool_result_block(O,tool_call_id,tool_name,tool_input,tool_output,is_error=_D,done=_C,embeds=_A,files=_A):
		H=files;G=embeds;F=tool_input;E=tool_name;D=tool_call_id;B=done;A=tool_output
		if SLIM_OUTPUT.get():return''
		I=html.escape(json.dumps(F,ensure_ascii=_D))if F else'';J=_Bg if B else _D2;K='Tool Executed'if B else'Executing...';L=' error="true"'if is_error and B else''
		if B:
			try:
				if isinstance(A,str):
					try:M=json.loads(A);C=html.escape(json.dumps(M,ensure_ascii=_D))
					except(json.JSONDecodeError,ValueError):C=html.escape(json.dumps(A,ensure_ascii=_D))
				else:C=html.escape(json.dumps(A,ensure_ascii=_D))
			except Exception:C=html.escape(json.dumps(str(A),ensure_ascii=_D))
			N=html.escape(json.dumps(G,ensure_ascii=_D))if G else'';return f'<details type="tool_calls" done="{J}" id="{html.escape(D)}" name="{html.escape(E)}" arguments="{I}" result="{C}" files="{html.escape(json.dumps(H))if H else""}" embeds="{N}"{L}>\n<summary>{K}</summary>\n</details>\n'
		else:return f'<details type="tool_calls" done="{J}" id="{html.escape(D)}" name="{html.escape(E)}" arguments="{I}">\n<summary>{K}</summary>\n</details>\n'
	def _format_code_execution_block(L,code,language=_AK,done=_D,duration=_A,stdout='',stderr='',return_code=_A,download_links=_A,tool_calls_info=_A):
		K=tool_calls_info;J=download_links;I=stderr;H=stdout;G=duration;D=return_code;C=done
		if L._is_block_hidden(_i):return''
		M=_Bg if C else _D2;N='Analyzed'if C else'Analyzing…';O=f"```{language}\n{code}\n```"if code else'';A={}
		if H:A[_BU]=H
		if I:A[_BV]=I
		B=[]
		if D is not _A and D!=0:B.append(f"Exit code: {D}")
		if K:
			for E in K:P=E.get(_H,_o);Q=E.get(_AA,'')[:200];R=' ❌'if E.get(_AJ)else'';B.append(f"🔧 {P}: {Q}{R}")
		if J:B.append('Files: '+_AP.join(J))
		if B:A[_AA]=_k.join(B)
		F=f'type="code_interpreter" done="{M}"'
		if G is not _A and C:F+=f' duration="{G:.1f}"'
		if A:S=json.dumps(A,ensure_ascii=_D);F+=f' output="{html.escape(S)}"'
		return f"<details {F}>\n<summary>{N}</summary>\n{O}\n</details>\n"
	@staticmethod
	def _try_parse_partial_json(buffer):
		A=buffer
		if not A or not A.strip():return
		for B in('','}','"}','"}}',']}'):
			try:return json.loads(A+B)
			except(json.JSONDecodeError,ValueError):continue
	NEWEST_ALIASES={f"claude-{A}-newest":A for A in('opus','sonnet','haiku','fable')}
	@staticmethod
	def _newest_of(family,model_ids):
		B=re.compile(rf"claude-{family}-(\d{{1,2}})(?:-(\d{{1,2}}))?(?:-(\d{{8}}))?");A=[(C,A)for A in model_ids if(C:=B.fullmatch(A))]
		if not A:return
		return max(A,key=lambda e:(int(e[0][1]),int(e[0][2]or 0),e[0][3]or''))[1]
	async def _ensure_model_capabilities(A):
		if A._api_capabilities_cache or(getattr(A.valves,_Du,'')or'').strip():return
		if time.time()-Pipe._capabilities_failed_ts<A.CAPABILITIES_RETRY_SECONDS:return
		try:await asyncio.wait_for(A._discover_anthropic_models(),A.CAPABILITIES_TIMEOUT_SECONDS)
		except asyncio.TimeoutError:logger.warning('Model list did not load in time; using the built-in model data')
		if not A._api_capabilities_cache:Pipe._capabilities_failed_ts=time.time()
	async def _resolve_newest_model(A,body):
		B=body;E=str(B.get(_Y)or'');C=E.split('/')[-1];D=A.NEWEST_ALIASES.get(C)
		if not D:return B
		G=[A[_G].removeprefix(_Dv)for A in await A._discover_anthropic_models()];F=A._newest_of(D,G)or A._newest_of(D,A.MODEL_CAPABILITY_OVERRIDES);logger.info(f"Model {C} resolved to {F}");return{**B,_Y:E.removesuffix(C)+F}
	@classmethod
	def _parse_api_capabilities(L,model):
		C=model;A=getattr(C,_DC,_A);B=lambda obj,attr='supported':getattr(obj,attr,_D)if obj else _D;G=getattr(A,_Q,_A)if A else _A;D=getattr(G,'types',_A)if G else _A;E=getattr(A,_Au,_A)if A else _A;I=getattr(A,_Bn,_A)if A else _A;F=getattr(A,'server_tools',_A)if A else _A;J=getattr(C,_a,0)or 0;K=getattr(C,'max_input_tokens',0)or 0;H={_a:J if J>0 else 4096,_Bm:K if K>0 else 200000,_r:B(G),_V:B(getattr(D,_Bl,_A))if D else _D,_AC:B(E),_AX:B(getattr(E,_C1,_A))if E else _D,_AW:B(getattr(E,_C0,_A))if E else _D,_D7:B(getattr(A,'image_input',_A))if A else _C,_Av:B(getattr(A,_i,_A))if A else _D,_e:B(getattr(I,_EY,_A))if I else _D,_X:B(getattr(A,'structured_outputs',_A))if A else _D,_FE:B(getattr(F,_f,_A))if F else _C,_EW:B(getattr(F,_i,_A))if F else _C,_FH:_C,_d:_D,_BH:_D,_Aw:_D,_AE:_C,_Ca:_C}
		if D and B(getattr(D,_Dh,_A))and not B(getattr(D,_C4,_A)):H[_CW]=_Dh
		M=C.id if hasattr(C,_G)else'';N=L.MODEL_CAPABILITY_OVERRIDES.get(M,{});H.update(N);return H
	@staticmethod
	def _normalize_model_name(model_name):return re.sub('-\\d{8}$','',model_name)
	@classmethod
	def get_model_info(A,model_name):
		B=model_name
		if B in A._api_capabilities_cache:return A._api_capabilities_cache[B]
		C=A._normalize_model_name(B)
		if C!=B and C in A._api_capabilities_cache:return A._api_capabilities_cache[C]
		E={_a:A.MODEL_MAX_TOKENS_FALLBACK.get(B)or A.MODEL_MAX_TOKENS_FALLBACK.get(C,64000),_Bm:A.MODEL_CONTEXT_LENGTH_FALLBACK.get(B)or A.MODEL_CONTEXT_LENGTH_FALLBACK.get(C,200000),_r:_C,_FH:_D,_D7:_C,_AC:_D,_Av:_D,_e:_D,_X:_D,_d:_D,_V:_D,_AX:_D,_AW:_D,_BH:_D,_Aw:_D,_AE:_C,_Ca:_C};D=A.MODEL_CAPABILITY_OVERRIDES.get(B)
		if D is _A:D=A.MODEL_CAPABILITY_OVERRIDES.get(C,{})
		E.update(D);return E
	def _model_pricing(A):return ModelPricing(getattr(A.valves,'MODEL_PRICING_OVERRIDES','')or'')
	def _model_cache_signature(A):B=[(A.valves.ANTHROPIC_API_KEY or'').strip(),(A.valves.ANTHROPIC_BASE_URL or'').strip(),(getattr(A.valves,_FI,'')or'').strip(),(getattr(A.valves,_Du,'')or'').strip()];return hashlib.sha1('\x1f'.join(B).encode(_AS)).hexdigest()
	def _model_filter_allows(D,model_id):
		A=model_id;B=[A.strip().lower()for A in(getattr(D.valves,'MODEL_FILTER','')or'').split(_p)if A.strip()];C=[A for A in B if not A.startswith('!')];E=[A[1:].strip()for A in B if A.startswith('!')];A=A.lower()
		if C and not any(fnmatch.fnmatchcase(A,B)for B in C):return _D
		return not any(fnmatch.fnmatchcase(A,B)for B in E if B)
	async def get_anthropic_models(A):
		B=await A._discover_anthropic_models()
		if getattr(A.valves,'NEWEST_MODELS',_D):C=[A[_G].removeprefix(_Dv)for A in B];B=B+[A._build_openwebui_model_entry(E,A.get_model_info(D),f"Claude {B.capitalize()} (newest)")for(E,B)in A.NEWEST_ALIASES.items()if(D:=A._newest_of(B,C))]
		return[B for B in B if A._model_filter_allows(B[_G].removeprefix(_Dv))]
	async def _discover_anthropic_models(A):
		H='_display_name';I=getattr(A.valves,_Du,'')or''
		if I.strip():L=[A.strip()for A in I.split(_p)if A.strip()];return[A._build_openwebui_model_entry(B,A.get_model_info(B))for B in L]
		E=A._model_cache_signature();J=int(getattr(A.valves,'MODEL_CACHE_TTL_MINUTES',1440))*60;M=A._api_capabilities_cache and E==A._api_capabilities_cache_sig and J>0 and time.time()-A._api_capabilities_cache_ts<J
		if M:
			B=[]
			for(D,C)in A._api_capabilities_cache.items():B.append(A._build_openwebui_model_entry(D,C,C.get(H,'')))
			return B
		from anthropic import AsyncAnthropic;B=[];F={}
		try:
			N=A.valves.ANTHROPIC_API_KEY;O=A._build_anthropic_client(N)
			async for G in O.models.list():D=G.id;K=getattr(G,'display_name',D);C=A._parse_api_capabilities(G);C[H]=K;F[D]=C;P=A._build_openwebui_model_entry(D,C,K);B.append(P)
			if not B:logger.warning('Model listing returned no models; using static fallback');return A._static_fallback_models()
			Pipe._api_capabilities_cache=F;Pipe._api_capabilities_cache_ts=time.time();Pipe._api_capabilities_cache_sig=E;logger.info(f"Cached capabilities for {len(F)} models from API");return B
		except Exception as Q:
			logging.warning(f"Could not fetch models from SDK/API: {Q}")
			if A._api_capabilities_cache and A._api_capabilities_cache_sig==E:
				logging.info('Using stale capability cache as fallback')
				for(D,C)in A._api_capabilities_cache.items():B.append(A._build_openwebui_model_entry(D,C,C.get(H,'')))
				return B
			return B
	@staticmethod
	def _build_openwebui_model_entry(name,info,display_name=''):A=info;return{_G:f"anthropic/{name}",_H:display_name or name,_Bm:A[_Bm],_D7:A[_D7],_r:A[_r],'is_hybrid_model':A[_r],'max_output_tokens':A[_a],'info':{_CU:{_DC:{'status_updates':_C}}}}
	def _build_anthropic_client(E,api_key,default_headers=_A,timeout=_A):
		F=timeout;A=api_key;A=decrypt_valve_secret(A);B=E.valves.ANTHROPIC_BASE_URL.strip()or _A;C={A:B for(A,B)in(default_headers or{}).items()if A.lower()!=_CY}
		if B and B.rstrip('/')!=E._DEFAULT_API_BASE:C[_CY]=A
		G=(getattr(E.valves,_FI,'')or'').strip()
		if G:C.setdefault('anthropic-workspace-id',G)
		D={'api_key':A}
		if B:D['base_url']=B
		if C:D['default_headers']=C
		if F is not _A:D['timeout']=F
		return AsyncAnthropic(**D)
	def _static_fallback_models(A):return[A._build_openwebui_model_entry(B,A.get_model_info(B))for B in A.MODEL_CAPABILITY_OVERRIDES]
	async def pipes(A):return await A.get_anthropic_models()
	MEMORY_REVIEW_TASK='memory_review';TASK_MAX_TOKENS_CAP=8192;TASK_THINKING_HEADROOM=2048;TASK_RESPONSE_SCHEMAS={'title_generation':{_B:_AT,_A4:{_Al:{_B:_AU}},_t:[_Al],_BB:_D},'tags_generation':{_B:_AT,_A4:{'tags':{_B:_D8,_BS:{_B:_AU}}},_t:['tags'],_BB:_D},'follow_up_generation':{_B:_AT,_A4:{_FJ:{_B:_D8,_BS:{_B:_AU}}},_t:[_FJ],_BB:_D},'query_generation':{_B:_AT,_A4:{_Dt:{_B:_D8,_BS:{_B:_AU}}},_t:[_Dt],_BB:_D},'image_prompt_generation':{_B:_AT,_A4:{_Cq:{_B:_AU}},_t:[_Cq],_BB:_D},'autocomplete_generation':{_B:_AT,_A4:{_F:{_B:_AU}},_t:[_F],_BB:_D},MEMORY_REVIEW_TASK:{_B:_AT,_A4:{_FK:{_B:_D8,_BS:{_B:_AT,_A4:{_Ce:{_B:_AU,'enum':['add',_AL,'move','remove']},_G:{_B:_AU},_B:{_B:_AU,'enum':[_c,_C5]},_B1:{_B:_AU},_E:{_B:_AU}},_t:[_Ce],_BB:_D}}},_t:[_FK],_BB:_D}}
	async def _run_task_model_request(B,body,task=_A):
		V='schema';L='json_schema';G=body;C=task
		try:
			M=B._resolve_task_model(G,C);N=G.get(_O,[]);D=B.get_model_info(M);O=G.get(_a)or D.get(_a,4096);P=D.get(_BK)or D.get(_CK);Q=D.get(_Aw)
			if P or Q:O+=B.TASK_THINKING_HEADROOM
			A={_Y:M,_a:min(O,B.TASK_MAX_TOKENS_CAP),_O:B._process_messages_for_task(N),_BF:_D}
			if Q:A[_Q]={_B:D.get(_CW,_C4)}
			H=B.TASK_RESPONSE_SCHEMAS.get(C)if isinstance(C,str)else _A
			if H is _A:
				J=G.get('response_format')
				if isinstance(J,dict)and J.get(_B)==L:H=(J.get(L)or{}).get(V)
			E={}
			if P and D.get(_AC):E[_Au]=_C2
			if H and D.get(_X):E[_CG]={_B:L,V:H};logger.debug(f"Structured output enabled for task {C}")
			if E:A[_BM]=E
			R=B._extract_task_system(N)
			if R:A[_A2]=R
			if logger.isEnabledFor(logging.DEBUG):
				try:logger.debug('[PAYLOAD] task %s',json.dumps(B._strip_payload(A),ensure_ascii=_D,separators=(_p,_T),default=str))
				except Exception as W:logger.debug(f"[PAYLOAD] task strip/log failed: {W}")
			X=B.valves.ANTHROPIC_API_KEY;Y=B._build_anthropic_client(X);F=[A]
			if _CG in E:
				S={A:B for(A,B)in A.items()if A!=_BM}
				if _Au in E:S[_BM]={_Au:E[_Au]}
				F.append(S)
			if _Q in F[-1]or _BM in F[-1]:F.append({A:B for(A,B)in A.items()if A not in(_Q,_BM)})
			while _C:
				A=F.pop(0)
				try:K=await Y.messages.create(**A)
				except Exception as Z:
					if not F:raise
					logger.warning(f"Task {C} rejected, retrying with fewer options: {Z}");continue
				if K.stop_reason==_Dw and F:logger.warning(f"Task {C}: schema_enforcement_failed, retrying without the schema");continue
				break
			if K.stop_reason==_a:logger.warning(f"Task {C}: answer cut off at max_tokens={A[_a]}")
			I=[]
			for T in K.content:
				if T.type==_F:I.append(T.text)
			if _CG in A.get(_BM,{}):I=I[-1:]
			U=''.join(I).strip();logger.debug(f"Task response: {len(U)}c");return U
		except Exception as a:logger.warning(f"Task model error ({C}): {a}");return''
	def _process_messages_for_task(F,messages):
		A=[]
		for E in messages:
			D=E.get(_I)
			if D==_A2:continue
			C=E.get(_E,'')
			if isinstance(C,str):B=C
			elif isinstance(C,list):B=' '.join(A.get(_F,'')for A in C if isinstance(A,dict)and A.get(_B)==_F)
			else:continue
			B=F._sanitize_task_text(B)
			if not B:continue
			if A and A[-1][_I]==D:A[-1][_E]=f"{A[-1][_E]}\n\n{B}"
			else:A.append({_I:D,_E:B})
		return A
	def _resolve_task_model(C,body,task):
		B=body[_Y].split('/')[-1]
		if task!=C.MEMORY_REVIEW_TASK:return B
		A=getattr(C.valves,'MEMORY_REVIEW_MODEL',_Di)
		if not A or A==_Di:return B
		logger.debug(f"Memory review routed to {A} instead of {B}");return A
	@classmethod
	def _sanitize_task_text(C,text):
		B=text
		if not B or'<'not in B and'['not in B:return B
		A=PATTERN_ANY_DETAILS.sub(_k,B);A=PATTERN_HIDDEN_BLOCK.sub('',A);A=PATTERN_INLINE_METADATA_MARKER.sub(' ',A);A=PATTERN_TRAILING_SPACES.sub('',A);return PATTERN_EXCESS_BLANK_LINES.sub(_CN,A).strip()
	@classmethod
	def _extract_task_system(E,messages):
		C=[]
		for D in messages:
			if D.get(_I)!=_A2:continue
			A=D.get(_E,'')
			if isinstance(A,str):B=A
			elif isinstance(A,list):B=' '.join(A.get(_F,'')for A in A if isinstance(A,dict)and A.get(_B)==_F)
			else:continue
			if B.strip():C.append(B.strip())
		return _CN.join(C)
	_REFUSAL_LABELS={'cyber':'cybersecurity policy','cryptanalysis':'cryptanalysis policy','bio':'biological safety policy','frontier_llm':'frontier AI development policy','reasoning_extraction':'reasoning extraction policy','general_harms':'general harms policy'};_SCHEMA_FAILED_NOTE='\n\n⚠️ Claude could not finish this answer in the required format (schema_enforcement_failed), so it was discarded. Please try again.';_URL_BLOCKED_CODES=_FL,'organization_media_urls_disabled';_URL_BLOCKED_MESSAGE='Image and document URLs are blocked for this Anthropic organization. Upload the file to the chat instead of linking it.'
	@classmethod
	def _refusal_message(E,stop_details):B=stop_details;C=getattr(B,'category',_A);A=getattr(B,'explanation',_A);logger.info(f"🚫 Refusal: category={C!r} explanation={len(A or'')}c");D=f"⚠️ Request declined by Claude ({E._REFUSAL_LABELS.get(C,'content policy')}).";return f"{D}\n\n_{A}_"if A else D
	@staticmethod
	def _without_thinking(messages):
		C=[]
		for B in messages:
			A=B.get(_E)
			if isinstance(A,list):
				A=[A for A in A if A.get(_B)not in(_Q,_Aa)]
				if not A:continue
				B={**B,_E:A}
			C.append(B)
		return C
	def _handle_message_start_usage(P,event,*,include_usage,total_usage,stream_output_tokens):
		Q='reason';C=stream_output_tokens;A=total_usage;J=getattr(event,_Z,_A)
		if not J:return C
		R=getattr(J,_G,_A);logger.debug(f" Message started with ID: {R}");N=getattr(J,'input_transformations',_A)or[]
		if N:
			K={}
			for O in N:
				L=getattr(O,Q,_A)
				if L is _A and isinstance(O,dict):L=O.get(Q)
				K[str(L)]=K.get(str(L),0)+1
			S=logging.WARNING if'prefix_binding_mismatch'in K else logging.INFO;logger.log(S,f"API dropped {len(N)} replayed thinking block(s): {K}")
		if not include_usage or A is _A:return C
		B=getattr(J,_A5,{})
		if not B:return C
		F=getattr(B,_Ay,0);D=getattr(B,_B7,0);A[_Ay]+=F;T=D-C;A[_B7]+=T;C=D
		if P.valves.CACHE_CONTROL!=_Bp:
			E=getattr(B,_Bv,0)or 0;G=getattr(B,_Bw,0)or 0;A[_Bv]+=E;A[_Bw]+=G;M=getattr(B,'cache_creation',_A);H=getattr(M,'ephemeral_5m_input_tokens',_A)if M else _A;I=getattr(M,'ephemeral_1h_input_tokens',_A)if M else _A
			if H is _A and I is _A:
				if P.valves.CACHE_TTL==_By:I=E
				else:H=E
			A[_Dc]=A.get(_Dc,0)+(H or 0);A[_Dd]=A.get(_Dd,0)+(I or 0);logger.debug(f" Usage stats: input={F}, output={D}, cache_creation={E}, cache_read={G}")
		else:E=0;G=0;H=I=0;logger.debug(f" Usage stats: input={F}, output={D}")
		A[_Dx]=A.get(_Dx,0)+1;ModelPricing.record_call(A,input_tokens=F or 0,output_tokens=D or 0,cache_write_5m=H or 0,cache_write_1h=I or 0,cache_read=G);ModelPricing.record_billing_modifiers(B,A);A[_D9]=F+E+G;A[_CS]=D;A[_Dy]=A.get(_Ay,0)+A.get(_B7,0);logger.debug(f" Accumulated usage: {A}");return C
	@staticmethod
	def _public_usage(total_usage):A=total_usage;B={A:B for(A,B)in A.items()if not A.startswith('_')};B['prompt_tokens']=A.get(_D9,0);B['completion_tokens']=A.get(_CS,0);return B
	@staticmethod
	async def _wait_before_retry(attempt):await asyncio.sleep(min(2**(attempt-1),10)*random.uniform(.8,1.2))
	async def _handle_stream_exception(C,exc,*,retry_attempts,request_ctx):
		E=request_ctx;B=retry_attempts;A=exc;D=C.valves.MAX_RETRIES;G=StatusEmitter(E.emit_event);K={RateLimitError:f"\n\n⚠️ Rate limit exceeded - maximum retries ({D}) reached. Please try again later.",AuthenticationError:f"\n\nError: API key issues. Reason: {getattr(A,_Z,str(A))}",PermissionDeniedError:f"\n\nError: Permission denied. Reason: {getattr(A,_Z,str(A))}",NotFoundError:f"\n\nError: Resource not found. Reason: {getattr(A,_Z,str(A))}",BadRequestError:f"\n\nError: Invalid request format. Reason: {getattr(A,_Z,str(A))}",UnprocessableEntityError:f"\n\nError: Unprocessable entity. Reason: {getattr(A,_Z,str(A))}"}
		if getattr(A,_w,_A)in C._URL_BLOCKED_CODES:await C.handle_errors(A,E.event_emitter);return _D,B,f"\n\nError: {C._URL_BLOCKED_MESSAGE}"
		for(F,L)in K.items():
			if isinstance(A,F):await C.handle_errors(A,E.event_emitter);return _D,B,L
		M=[(OverloadedError,'⏳ API overloaded, retrying...','🔧 API overloaded'),(InternalServerError,'⏳ Server error, retrying...','🔧 Server error'),(APIConnectionError,'🌐 Connection error, retrying...','🌐 Network connection failed')]
		for(F,N,H)in M:
			if isinstance(A,F):
				B+=1
				if B<=D:await G.activity(f"{N} ({B}/{D})");await C._wait_before_retry(B);return _C,B,''
				await C.handle_errors(A,E.event_emitter)
				if isinstance(A,APIConnectionError):return _D,B,f"\n\n{H} after {D} attempts. Please check your connection."
				return _D,B,f"\n\n{H} - maximum retries ({D}) reached. Please try again later."
		if isinstance(A,APIStatusError):
			I=getattr(A,'body',_A)or{};O=I.get(_AR,{})if isinstance(I,dict)else{};J=O.get(_B)=='overloaded_error'
			if J and B<D:B+=1;await G.activity(f"⏳ API overloaded (streaming), retrying... ({B}/{D})");await C._wait_before_retry(B);return _C,B,''
			await C.handle_errors(A,E.event_emitter)
			if J:return _D,B,f"\n\n🔧 API overloaded (streaming) - maximum retries ({D}) reached. Please try again later."
			return _D,B,f"\n\nError: Anthropic API error. Reason: {getattr(A,_Z,str(A))}"
		await C.handle_errors(A,E.event_emitter);return _D,B,f"\n\nError: {type(A).__name__} occurred. Reason: {A}"
	async def _apply_sdk_stop_reason_fallback(J,*,sdk_final_message,conversation_ended,has_pending_tool_calls,tool_calls,tool_loop_iteration,payload_for_stream,stream_event_counts,request_ctx):
		N='NONE';K=stream_event_counts;H=payload_for_stream;F=tool_calls;E=sdk_final_message;D=has_pending_tool_calls;C=conversation_ended;B=request_ctx
		if not E or C or D:return C,D,F
		O=StatusEmitter(B.emit_event);A=getattr(E,_CJ,_A);G=getattr(E,_E,[])
		if A:
			logger.info(f"📍 Fallback stop_reason from SDK message: {A}")
			if A=='end_turn':C=_C
			elif A==_g:
				D=_C
				if not F:
					for I in G:
						if getattr(I,_B,_A)==_g:logger.warning(f"📍 Rebuilding tool_call from SDK: {getattr(I,_H,_o)}");F.append({_B:_U,_M:getattr(I,_G,''),_E:'Error: tool call was not processed during streaming',_AJ:_C})
			elif A==_FM:D=_C;await O.activity(_FN)
			elif A==_s:D=_C
			elif A in(_a,_Cx,_FO,_Dz):
				C=_C
				if A==_a:L=H.get(_a);await B.note(_FP+(f" (max_tokens = {L:,})"if L else'')+_FQ)
				elif A==_Dz:await B.note('\n\n⚠️ Context window exceeded.')
				elif A==_Cx:
					P=getattr(E,_D_,_A);M=J._refusal_message(P)
					if B.items is not _A:await B.note(_CN+M)
					else:await B.emit_block(M)
			else:
				C=_C;B.state.tool_use.cancel_running()
				if A==_Dw:await B.note(J._SCHEMA_FAILED_NOTE)
				else:logger.warning(f"Unknown stop_reason '{A}', ending the turn")
		elif not G:
			logger.warning(f"⚠️ Empty API response (no stop_reason, no content). Container: {H.get(_Ax,N)}. Events: {K}. Treating as end_turn.");C=_C
			if tool_loop_iteration>1:await B.note('\n\n⚠️ Code execution continuation returned empty response. The container may have timed out.')
		else:Q=[getattr(A,_B,_o)for A in G];R=any(getattr(A,_B,_A)==_F and len(getattr(A,_F,'')or'')>0 for A in G);logger.warning(f"⚠️ Truncated stream: no stop_reason but content present. Blocks: {Q}. has_text={R}. Container: {H.get(_Ax,N)}. Events: {K}.")
		return C,D,F
	async def handle_errors(D,exception,__event_emitter__=_A):
		A=exception
		if getattr(A,_w,_A)in D._URL_BLOCKED_CODES:B=str(A);C=f"🌐 {D._URL_BLOCKED_MESSAGE}"
		elif isinstance(A,RateLimitError):B='Rate limit exceeded. Please wait before making more requests.';C='⚠️ Rate limit reached. Please try again in a moment.'
		elif isinstance(A,AuthenticationError):B='Authentication failed. Please check your API key.';C='🔑 Invalid API key. Please verify your Anthropic API key is correct.'
		elif isinstance(A,PermissionDeniedError):B='Permission denied. Your API key may not have access to this resource.';C="🚫 Access denied. Your API key doesn't have permission for this request."
		elif isinstance(A,NotFoundError):B='Resource not found. The requested model or endpoint may not exist.';C='❓ Resource not found. Please check if the model is available.'
		elif isinstance(A,BadRequestError):B=f"Bad request: {str(A)}";C='📝 Invalid request format. Please check your input and try again.'
		elif isinstance(A,UnprocessableEntityError):B=f"Unprocessable entity: {str(A)}";C='📄 Request format issue. Please check your message structure and try again.'
		elif isinstance(A,InternalServerError):B='Anthropic server error. Please try again later.';C='🔧 Server temporarily unavailable. Please try again in a few moments.'
		elif isinstance(A,APIConnectionError):B='Network connection error. Please check your internet connection.';C='🌐 Connection error. Please check your network and try again.'
		elif isinstance(A,APIStatusError):E=getattr(A,'status_code','Unknown');B=f"API Error ({E}): {str(A)}";C=f"⚡ API Error ({E}). Please try again or contact support."
		else:B=f"Unexpected error: {str(A)}";C='💥 An unexpected error occurred. Please try again.'
		logger.error(f"Exception: {B}")
		if isinstance(A,APIStatusError)and hasattr(A,_CE):
			try:
				F=A.response.headers.get(_FR)
				if F:logger.info(f"Request ID: %s",F)
			except Exception:0
		await D.emit_event({_B:_Cf,_N:{_B:_AR,_E:C}},__event_emitter__);G=traceback.format_exc();await D.emit_event({_B:_x,_N:{_x:{_H:'Anthropic Error',_l:_A},_CR:[G],_BG:[{_x:'anthropic api',_B:_AR,_FS:datetime.utcnow().isoformat()}]}},__event_emitter__);await D.emit_event({_B:_P,_N:{_Ai:'❌ Response with Errors',_B0:_C}},__event_emitter__)
	async def handle_citation(E,event,__event_emitter__,citation_counter=_A):
		I='citation';C=citation_counter;B=event
		try:
			logger.debug(f" Processing citation event type: {getattr(B,_B,_j)}");D=getattr(B,_u,_A);A=_A
			if D and hasattr(D,I):A=D.citation
			elif hasattr(B,I):A=B.citation
			if not A:logger.debug(f"No citation data found in event");return
			logger.debug(f" Citation data found: {getattr(A,_B,_A)or(A.get(_B)if isinstance(A,dict)else _o)}");F=getattr(A,_B,'')
			if F!='web_search_result_location':logger.debug(f" Skipping non-web-search citation type: {F}");return
			G=getattr(A,_l,'');J=getattr(A,_Al,'Unknown Source');K=getattr(A,'cited_text','');L={_x:f"{G}#{C}",_FS:datetime.now().isoformat(),_H:f"[{C}]"};M={_x:{_H:J,_l:G,_G:f"{C}"},_CR:[K],_BG:[L]};await E.emit_event({_B:_x,_N:M},__event_emitter__)
		except Exception as H:logger.error(f"Error handling citation: {str(H)}");await E.handle_errors(H,__event_emitter__)
	async def emit_event(B,event,__event_emitter__=_A):
		if __event_emitter__ is _A:return
		try:await __event_emitter__(event)
		except Exception as A:logger.warning(f"Event emitter failed: {A}")
	def _convert_sdk_message_to_api_blocks(C,message):
		A=[]
		for D in message.content:
			B=C._api_block(D)
			if B is not _A:A.append(B)
		return open_calls_last(A)
	def _api_block(C,block):
		A=block.model_dump(exclude_none=_C);B=A.get(_B,'')
		if B in C._SKIP_BLOCK_TYPES:return
		if B==_s:D=A.get(_E,'');return{_B:_s,_E:D}if D else _A
		E=C._SANITIZE_BLOCK_KEYS.get(B)
		if E is not _A:return{A:B for(A,B)in A.items()if A in E}
		if B==_F:A.pop('citations',_A);return A
		F=A.get(_Aj)
		if isinstance(F,dict)and F.get(_B)==_DN:A.pop(_Aj,_A)
		return A
	async def pipe(A,body,__user__,__event_emitter__,__metadata__={},__tools__=_A,__files__=_A,__task__=_A,__task_body__=_A,__request__=_A,__event_call__=_A):
		B=body;C=dict(body=B,__user__=__user__,__event_emitter__=__event_emitter__,__metadata__=__metadata__,__tools__=__tools__,__files__=__files__,__task__=__task__,__task_body__=__task_body__,__request__=__request__,__event_call__=__event_call__);A._start_legacy_migration(str(B.get(_Y)or''));C['__owui_model__']=B.get(_Y);await A._ensure_model_capabilities();B=C['body']=await A._resolve_newest_model(B)
		if not A._streams_items(B,__event_emitter__,__metadata__,__task__,__request__):logger.debug('pipe(): text mode');return await A._pipe_run(**C)
		logger.debug('pipe(): output item mode');D=ItemStream();return A._item_events(D,A._pipe_run(**C,__items__=D))
	@staticmethod
	def _streams_items(body,event_emitter,metadata,task,request):B=request;A=metadata;A=A or{};C=str(A.get(_Az)or'');D=B is not _A and getattr(getattr(B,'state',_A),'internal',_D)is _C;return bool(body.get(_BF,_C)and event_emitter is not _A and not task and C and A.get(_AV)and not C.startswith('channel:')and not D and not _owui_version_below((0,12,2)))
	@staticmethod
	def _tool_limit_note(used,limit):
		B=limit;A=used;C=B-A
		if C==1:return f"[Tool call limit: {A}/{B} used, 1 left. The turn ends after the next tool call. Answer in text now instead of calling more tools, and suggest that the user continues if needed.]"
		if 1<C<=5:return f"[Tool call limit: {A}/{B} used, {C} left. Plan the remaining tool calls carefully.]"
		return''
	@staticmethod
	async def _unfold_message_start(stream):
		A=_A
		async for E in stream:
			F=getattr(E,_B,_A)
			if F==_FT and A:yield A;A=_A
			yield E
			if F==_E0 and getattr(getattr(E,_u,_A),_CJ,_A):A=_A
			if F!=_FU:continue
			C=getattr(E,_Z,_A);I=list(getattr(C,_E,_A)or[])
			for(G,B)in enumerate(I):
				yield SimpleNamespace(type=_FV,index=G,content_block=B);H=getattr(B,_B,_A);D=_A
				if H==_F:D=SimpleNamespace(type=_DO,text=B.text)
				elif H==_Q:D=SimpleNamespace(type=_DP,thinking=B.thinking)
				elif H==_Ab:D=SimpleNamespace(type=_Cd,partial_json=json.dumps(getattr(B,_J,_A)or{}))
				if D is not _A:yield SimpleNamespace(type=_FW,index=G,delta=D)
				yield SimpleNamespace(type=_FX,index=G,content_block=B)
			if I and getattr(C,_CJ,_A):A=SimpleNamespace(type=_E0,usage=_A,delta=SimpleNamespace(stop_reason=C.stop_reason,container=getattr(C,_Ax,_A),stop_details=getattr(C,_D_,_A)))
		if A:yield A
	async def _item_events(F,items,run):
		A=items;B=asyncio.ensure_future(run)
		try:
			while not(B.done()and A.queue.empty()):
				C=asyncio.ensure_future(A.queue.get());G,I=await asyncio.wait({C,B},return_when=asyncio.FIRST_COMPLETED)
				if C in G:yield C.result()
				else:C.cancel()
			E=''
			try:D=B.result()
			except Exception as H:F.logger.exception('Pipe run failed while streaming items');D,E=_A,_AR;A.note(f"\n\nError: {H}")
			if not A.items and isinstance(D,str)and D.strip():A.note(D)
			A.finish(E);A.completed(A.usage)
			while not A.queue.empty():yield A.queue.get_nowait()
		finally:
			if not B.done():B.cancel()
	async def _pipe_run(B,body,__user__,__event_emitter__,__metadata__={},__tools__=_A,__files__=_A,__task__=_A,__task_body__=_A,__request__=_A,__event_call__=_A,__items__=_A,__owui_model__=_A):
		By='<details type="cache-diagnostics">';Bx='Error: tool execution failed - no result was produced';Bw='Claude has reached the maximum context window for this model.';Bv='Claude stopped generating based on stop sequence.';Bu='native';Bt='function_calling';B9='cost_usd';B8='finish_reason';B7='request_id';Ad='choices';Q=body;__owui_model__=__owui_model__ or Q.get(_Y);A=PipeRequestContext(pipe=B,event_emitter=__event_emitter__);A.items=__items__;TOOL_STARTED.set(__items__.started if __items__ is not _A else _A);Y=A.final_message;i=A.emit_event;Ae=A.emit_delta;BA=A.emit_replace;CV=A.update_content_block;J=A.text;O=StatusEmitter(i);A.status=O;A.metadata=__metadata__ or{};A.user=__user__ or{};A.tools=__tools__;Af=HandlerRegistry(default_handlers());q=_D;T=A.run_id;logger.info('[RUN %s] pipe() start chat_id=%s message_id=%s session_id=%s',T,(__metadata__ or{}).get(_Az),(__metadata__ or{}).get(_AV),(__metadata__ or{}).get('session_id'))
		try:
			if logger.isEnabledFor(logging.DEBUG):
				logger.debug(f"OpenWebUI version: {OPENWEBUI_VERSION}");logger.debug(f"Valves: {B.valves.model_dump(exclude={_CL})}");j=__user__.get(_L)
				if j and hasattr(j,_BW):logger.debug(f"UserValves: {j.model_dump(exclude={_CL})}")
			j=__user__.get(_L);r=getattr(j,_CL,'')if j else'';z=r.strip()if r and r.strip()else B.valves.ANTHROPIC_API_KEY;BB=decrypt_valve_secret(z).strip()
			if not BB or BB==_Et:BC='Error: No API key configured. Set it in admin Valves or your personal UserValves.';logger.error(f"{BC}");await O.complete('No API Key Set!');return BC
			HIDDEN_BLOCKS.set(B._parse_hidden_blocks(getattr(j,_F1,_A)));TOOL_APPROVAL.set(((__metadata__ or{}).get(_AF,{}).get('tool_approval_mode',_BE),__event_call__));q=bool(__request__ is not _A and getattr(getattr(__request__,'state',_A),'internal',_D)is _C);SLIM_OUTPUT.set(q)
			if q:logger.debug('Internal (sub-agent) run: emitting slim prose output')
			if __task__:return await B._run_task_model_request(Q,task=__task__)
			if inspect.isawaitable(__tools__):__tools__=await __tools__
			A0={};BD=__metadata__.get(_A1,{})if __metadata__ else{}
			if BD:
				for(Ag,Ah)in BD.items():
					if Ag not in A0 and(not __tools__ or Ag not in __tools__):
						if isinstance(Ah,dict)and Ah.get(_h):A0[Ag]=Ah
				if A0:logger.debug(f"After metadata merge, builtin_tools: {list(A0.keys())}")
			if __tools__ and MODELS_AVAILABLE and _owui_version_below((0,10,0)):
				AC=(__metadata__ or{}).get('model_id')or __owui_model__
				try:
					k=Models.get_model_by_id(AC)if AC else _A
					if inspect.isawaitable(k):k=await k
					Ai=dict(k.params or{})if k else{}
					if k and Ai.get(Bt)!=Bu:
						Ai[Bt]=Bu;BE=k.model_dump();BE[_AF]=Ai;BF=Models.update_model_by_id(AC,ModelForm(**BE))
						if inspect.isawaitable(BF):await BF
						await i({_B:_Cf,_N:{_B:'info',_E:f"Enabling native function calling for model: {AC}. Please re-run your query."}})
				except Exception as F:logger.warning(f"Could not auto-enable native function calling: {F}")
			if __metadata__ is not _A:__metadata__.setdefault(_AF,{})['reasoning_tags']=_D
			if __metadata__ and __metadata__.get(_FD)and B._native_tool_search_active(Q[_Y].split('/')[-1],__user__):
				for H in Q.get(_O,[]):
					if H.get(_I)==_A2 and isinstance(H.get(_E),str):H[_E]=OWUI_TOOL_MANIFEST_RE.sub('',H[_E])
			BG=(__metadata__ or{}).get('features')or{}
			if BG.get(_f)and B.valves.WEB_SEARCH and __metadata__ is not _A:__metadata__[_DM]=_C
			if BG.get(_CX)and B.valves.CODE_EXECUTION and CODE_INTERPRETER_PYODIDE_PROMPT and owui_builtin_allowed(__metadata__,_CX):
				for H in Q.get(_O,[]):
					if H.get(_I)==_A2 and isinstance(H.get(_E),str):H[_E]=H[_E].replace(_k+CODE_INTERPRETER_PYODIDE_PROMPT,'').replace(CODE_INTERPRETER_PYODIDE_PROMPT,'')
			Aj,BH,R,Bz=await B._create_payload(Q,__metadata__,__user__,__tools__,__event_emitter__,__files__);z=BH.get(_CY,B.valves.ANTHROPIC_API_KEY)
			if r and r.strip():z=r.strip();logger.debug('Using user-provided API key from UserValves')
			B_=B.valves.REQUEST_TIMEOUT;A.api_key=z;A.builtin_tools=A0;A.api_tool_names=Bz;A.offered_tool_names={A.get(_H)for A in Aj.get(_A1)or[]};BI=B._build_anthropic_client(z,default_headers=BH,timeout=B_);C={A:B for(A,B)in Aj.items()if A!=_BF};Z=__user__[_L].SHOW_TOKEN_COUNT!='Off'or Q.get('stream_options',{}).get('include_usage',_D);D=_A
			if Z:
				D={_Ay:0,_B7:0,_Dy:0,_Bv:0,_Bw:0,_D9:0,_CS:0}
				if B.valves.CACHE_CONTROL!=_Bp:D[_Bv]=0;D[_Bw]=0
			M=[];AD=__metadata__.get(_Az)if __metadata__ else _A;e=B.valves.MAX_TOOL_CALLS;K=_A;L=A.state.tool_use;U=_D;I=[];A1=A.state.server_tool;C0=Aj.get(_A1,[]);C1=any(A.get(_H)==_i for A in C0);A1.has_explicit_code_execution=C1;E=A.state.text;S=_D;f=0;g=0;await O.waiting();a=0;A2=len(C[_O]);s=MessageThread()
			if not getattr(B.valves,'ENABLE_MESSAGE_THREADS',_D):s.disable()
			t='';BJ=0
			async def h():
				nonlocal U,I,K
				if J()!=t:await BA(t)
				Y[:]=[t]if t else[];E.reset_for_retry();A.state.thinking.reset_for_retry();A1.reset_for_retry();L.reset_for_retry(BJ);A.state.reset_current_block();U,I,K=_D,[],_A
				if A.items is not _A:A.items.rollback()
			while g<e and not S and f<=B.valves.MAX_RETRIES:
				a+=1;t=J();BJ=len(L.passthrough_calls);AE=0;BK=0
				try:
					A3={};B._apply_cache_control(C,is_tool_loop=a>1,iteration=a);C2=__metadata__.get(_Az)if __metadata__ else _A;B._log_message_hash_diff(C2,C)
					if logger.isEnabledFor(logging.DEBUG):
						try:logger.debug('[PAYLOAD run=%s] iter=%d retry=%d %s',T,a,f,json.dumps(B._strip_payload(C),ensure_ascii=_D,separators=(_p,_T),default=str))
						except Exception as C3:logger.debug(f"[PAYLOAD] strip/log failed: {C3}")
					C4=BI.with_options(max_retries=0)if C.get(_Bk)==_BI else BI
					if A.items is not _A:A.items.begin_response()
					Ak=s.request(C)
					if s.threaded:logger.debug('[THREAD run=%s] iter=%d %s, %d of %d message(s) sent',T,a,Ak[_Bo]['thread'][_B],len(Ak[_O]),len(C[_O]))
					async with C4.beta.messages.stream(**Ak)as AF:
						async for b in B._unfold_message_start(AF):
							c=getattr(b,_B,_A);A3[c]=A3.get(c,0)+1;logger.debug(f"Received stream event: {c} | counts: {A3}")
							if c==_FU:
								AE=B._handle_message_start_usage(b,include_usage=Z,total_usage=D if Z else _A,stream_output_tokens=AE)
								if getattr(B.valves,_Cb,_D):
									H=getattr(b,_Z,_A);Al=getattr(H,_G,_A)if H else _A;AG=_A
									try:AG=AF.response.headers.get(_FR)
									except Exception:0
									AH=getattr(H,_AD,_A)if H else _A
									if AH is _A and isinstance(H,dict):AH=H.get(_AD)
									Am=B._dump_sdk_obj(AH)if AH else _A;BL=getattr(H,_A5,_A)if H else _A;An=B._dump_sdk_obj(BL)if BL else _A
									if Al or Am or AG or An:M.append({_AV:Al,B7:AG,_A5:An,_AD:Am});logger.info(f"[CACHE-DIAG run={T}] record #{len(M)} iter={a} retry={f} chat_id={AD} message_id={Al} request_id={AG} usage={An} diagnostics={Am}")
							elif c==_FV:
								BM=getattr(b,_A3,_A);CW=getattr(BM,_B,_A)
								if not BM:continue
								await Af.handle_start(b,A)
							elif c==_FW:await Af.handle_delta(b,A)
							elif c==_FX:await Af.handle_stop(b,A)
							elif c==_E0:
								if Z:
									AI=getattr(b,_A5,_A)
									if AI:AJ=getattr(AI,_B7,0);C5=AJ-AE;D[_B7]+=C5;AE=AJ;D[_CS]=AJ;D[_Dy]=D.get(_Ay,0)+D.get(_B7,0);BN=getattr(AI,_Ab,_A);BO=getattr(BN,'web_search_requests',0)or 0 if BN else 0;D[_De]=D.get(_De,0)+(BO-BK);BK=BO;ModelPricing.record_billing_modifiers(AI,D);ModelPricing.update_call_output(D,AJ)
								BP=getattr(b,_u,_A);u=getattr(BP,_Ax,_A)
								if u:
									A4=getattr(u,_G,_A)if hasattr(u,_G)else u.get(_G)if isinstance(u,dict)else str(u)
									if A4:
										AK=C.get(_Ax)
										if isinstance(AK,dict):AK=AK.get(_G)
										BQ=B._container_marker_value(__user__,A4)
										if AK!=A4 and BQ:
											BR=B._create_metadata_marker(_DJ,BQ,messagenum=len(C.get(_O,[])))
											if A.items is not _A:
												if not isinstance(R,list):R=list(R or[])
												R.append(BR)
											else:E.chunk+=BR
											logger.debug(f"📦 Container ID from message_delta: {A4}")
										C[_Ax]=A4
								P=getattr(BP,_CJ,_A)
								if P:logger.debug(f"📍 stop_reason received: {P}")
								if P==_g:
									if E.chunk:
										if not E.chunk.endswith(_k):E.chunk+=_k
										await Ae(E.chunk);E.chunk='';E.chunk_count=0
									if L.api_passthrough and not L.running_tasks:logger.info('🔄 API tool passthrough complete — skipping tool loop');S=_C;break
									if L.running_tasks:
										logger.debug(f"⏳ Waiting for %d tool tasks to complete...",len(L.running_tasks))
										try:
											AL=0
											for C6 in asyncio.as_completed(L.running_tasks):
												AM,N,BS=await C6;AL+=1;V=AM.get(_G,'');AN=AM.get(_H,'');Ao=AM.get(_J,{})
												if BS is not _A:N=f"Error executing tool '{AN}': {BS}"
												AO=[];v=[];AP=[];l=_A
												if isinstance(N,OwuiToolBatch):
													l=[]
													for d in N:
														G,C7,C8,C9=await B._finish_tool_result(__request__,__metadata__,__user__,__event_emitter__,(d[_S],d[_W],d[_z]),d[_K]);AP.extend(C9)
														if not isinstance(G,str):
															try:G=json.dumps(G,ensure_ascii=_D)
															except(TypeError,ValueError):G=str(G)
														l.append({_H:d[_S],_W:d[_W],_BQ:d[_BQ],_P:d[_P],_F:G,_AH:C7 or[],_Bf:C8 or[],_Ac:d[_Ac],_B3:d[_B3]})
													N=N.combined([A[_F]for A in l]);v=[B for A in l for B in A[_AH]];AO=[B for A in l for B in A[_Bf]]
												else:N,v,AO,AP=await B._finish_tool_result(__request__,__metadata__,__user__,__event_emitter__,AM.get(_CA)or(AN,Ao,_A),N)
												if v and __event_emitter__:await __event_emitter__({_B:_AH,_N:{_AH:v}})
												Ap=isinstance(N,str)and(N.startswith('Error:')or N.startswith('Error executing tool'))
												if isinstance(N,str):W=N
												else:
													try:W=json.dumps(N,ensure_ascii=_D)
													except(TypeError,ValueError):W=str(N)
												W=B._canonical_tool_result_text(W);CA=W
												if AL==len(L.running_tasks)and V not in L.programmatic_ids:
													Aq=B._tool_limit_note(g+AL,e)
													if Aq:W=f"{W}\n\n{Aq}"if W else Aq
												m=B._convert_tool_result_content(W,__user__)
												if AP and V not in L.programmatic_ids:
													if isinstance(m,str):m=[{_B:_F,_F:m}]if m else[]
													m=[*m,*AP]
												AQ={_B:_U,_M:V,_E:m}
												if Ap:AQ[_AJ]=_C
												I.append(AQ)
												if A.items is not _A and l:A.items.batch_result(V,AQ,l)
												elif A.items is not _A:A.items.tool_result(V,AQ,CA,files=v,embeds=AO)
												if A1.in_code_execution:A1.tool_calls_info.append({_H:AN,_J:Ao,_AA:W,_AJ:Ap})
												else:
													AR=B._format_tool_result_block(V,AN,Ao,W,is_error=Ap,done=_C,files=v,embeds=AO);A5=L.progress_blocks.pop(V,_A)
													if A5:G=J();G=G.replace(A5,AR,1);Y.clear();Y.append(G);await A.emit_event({_B:_AL,_N:{_E:G}})
													else:G=B._append_block_to_text(J(),AR);Y.clear();Y.append(G);await BA(G)
											logger.debug(f"✅ All %d tool tasks completed",AL)
										except Exception as BT:
											logger.error(f"❌ Tool execution failed: %s",BT)
											for BU in L.running_tasks:
												if not BU.done():BU.cancel()
											for(V,A5)in list(L.progress_blocks.items()):
												Ar=f"Error executing tool: {str(BT)}";I.append({_B:_U,_M:V,_E:Ar,_AJ:_C})
												if A.items is not _A:A.items.tool_result(V,I[-1],Ar)
												AR=B._format_tool_result_block(V,_j,{},Ar,is_error=_C,done=_C)
												if A5:G=J();G=G.replace(A5,AR,1);Y.clear();Y.append(G);await A.emit_event({_B:_AL,_N:{_E:G}})
											L.progress_blocks={}
									logger.debug(f" Tool use detected, collected {len(I)} tool results");L.reset_for_iteration();U=_C
								elif P==_a:
									BV=C.get(_a);BW=_FP+(f" (max_tokens = {BV:,})"if BV else'')+_FQ
									if A.items is not _A:await A.note(BW)
									else:E.chunk+=BW
									S=_C
								elif P=='end_turn':S=_C
								elif P==_FM:U=_C;await O.activity(_FN)
								elif P==_Cx:
									BX=getattr(AF,'current_message_snapshot',_A);CB=getattr(BX,_D_,_A)if BX else _A;BY=B._refusal_message(CB)
									if A.items is not _A:await A.note(BY)
									else:E.chunk+=BY
									S=_C
								elif P==_FO:
									if A.items is not _A:await A.note(Bv)
									else:E.chunk+=Bv
									S=_C
								elif P==_Dz:
									if A.items is not _A:await A.note(Bw)
									else:E.chunk+=Bw
									S=_C
								elif P==_s:U=_C;logger.info('Compaction stop_reason — will auto-continue')
								elif P==_Dw:logger.warning('stop_reason schema_enforcement_failed: answer discarded');await h();await A.note(B._SCHEMA_FAILED_NOTE);S=_C
								elif P:logger.warning(f"Unknown stop_reason '{P}', ending the turn");L.cancel_running();S=_C
							elif c==_FT:0
							elif c=='message_error':
								n=getattr(b,_AR,_A)
								if n:
									As=f"Stream Error: {getattr(n,_Z,str(n))}"
									if hasattr(n,_B):As=f"Stream Error ({n.type}): {getattr(n,_Z,str(n))}"
									CC=Exception(As);await B.handle_errors(CC,__event_emitter__);return J()+f"\n\nAn error occurred: {As}"
							if E.chunk_count>1:
								if E.chunk:await Ae(E.chunk);E.chunk='';E.chunk_count=0
						K=AF.current_message_snapshot
					s.responded(K)
					if A.items is not _A:A.items.end_response()
					logger.debug(f"📊 Stream events: {A3}")
					if getattr(B.valves,_Cb,_D)and M:
						try:
							w=K;AS=getattr(w,_AD,_A)if w else _A
							if AS is _A and isinstance(w,dict):AS=w.get(_AD)
							At=B._dump_sdk_obj(AS)if AS else _A;BZ=getattr(w,_A5,_A)if w else _A;Ba=B._dump_sdk_obj(BZ)if BZ else _A;Au=M[-1]
							if At:Au[_AD]=At
							if Ba:Au[_A5]=Ba
							logger.info(f"[CACHE-DIAG run={T}] final-message refresh chat_id={AD} message_id={Au.get(_AV)} diagnostics={At}")
						except Exception as Av:logger.debug(f"[CACHE-DIAG] final-message refresh failed: {Av}")
					S,U,I=await B._apply_sdk_stop_reason_fallback(sdk_final_message=K,conversation_ended=S,has_pending_tool_calls=U,tool_calls=I,tool_loop_iteration=a,payload_for_stream=C,stream_event_counts=A3,request_ctx=A)
					if E.chunk:await Ae(E.chunk);E.chunk='';E.chunk_count=0
					if U and I:
						CD=[A.get(_H,A.get(_M,_o))for A in I];Aw=[getattr(A,_B,_o)for A in K.content]if K else[];logger.info(f"🔧 Tool loop iter {a} complete | {len(I)} tool results: {CD} | SDK blocks: {Aw}");CE=sum(1 for A in I if A.get(_B)==_U);g+=CE
						if g>=e:await O.complete(f"⚠️ Maximum tool call limit ({e}) reached. Stopping tool execution.");await i({_B:_Cf,_N:{_B:_BP,_E:f"Tool call limit ({e}) reached. Increase MAX_TOOL_CALLS in valves if needed."}});await A.note(f"\n\n⚠️ **Tool call limit reached** ({g}/{e}). Some tool results may not have been processed. You can increase the limit in the model's valve settings.");break
						if K:X=B._convert_sdk_message_to_api_blocks(K);logger.debug(f"Built assistant_content from SDK message: {[A.get(_B)for A in X]}")
						else:
							X=[];Bb=J()
							if Bb.strip():X.append({_B:_F,_F:Bb})
							logger.warning('No SDK message available, using text fallback')
						if X:
							for(A6,o)in enumerate(X):
								A7=o.get(_B,_o)
								if A7==_Q:logger.debug(f"  assistant_content[{A6}]: thinking ({len(o.get(_Q,''))}c, sig={len(o.get(_Cg,''))}c)")
								elif A7==_Aa:logger.debug(f"  assistant_content[{A6}]: redacted_thinking (data={len(o.get(_N,''))}c)")
								elif A7==_g:logger.debug(f"  assistant_content[{A6}]: tool_use name={o.get(_H)}, id={o.get(_G)}")
								elif A7==_F:logger.debug(f"  assistant_content[{A6}]: text ({len(o.get(_F,''))}c)")
								else:logger.debug(f"  assistant_content[{A6}]: {A7}")
							C[_O].append({_I:_R,_E:X})
						CF={A.get(_G)for A in X if A.get(_B)==_g};CG={A.get(_M)for A in I if A.get(_B)==_U};CH=CF-CG
						for A8 in CH:logger.warning(f"⚠️ Missing tool_result for tool_use {A8}, adding error result");I.append({_B:_U,_M:A8,_E:Bx,_AJ:_C})
						AT=I.copy()
						if AT:
							C[_O].append({_I:_c,_E:AT})
							if logger.isEnabledFor(logging.DEBUG):
								for AU in AT:
									if AU.get(_B)==_U:Ax=AU.get(_E,'');CI=len(Ax)if isinstance(Ax,str)else len(json.dumps(Ax,default=str));logger.debug(f"📤 tool_result: id={AU.get(_M,_o)[:25]} | is_error={AU.get(_AJ,_D)} | content_size={CI}c")
						if A.items is not _A:
							for A8 in A.items.open_client_calls():Bc=Bx;A.items.tool_result(A8,{_B:_U,_M:A8,_E:Bc,_AJ:_C},Bc)
							C[_O][A2:]=rebuild_run(owui_messages(A.items.items))
						if not X and not AT:logger.debug(f"🔧 No valid content to add, ending conversation");break
						AV=e-g
						if AV<=0:break
						elif AV==1:await O.activity(f"⚠️ Final tool call available ({g}/{e} used)");await asyncio.sleep(.05)
						elif AV<=5:await O.activity(f"⚠️ {AV} tool call(s) remaining ({g}/{e} used)");await asyncio.sleep(.05)
						U=_D;I=[];K=_A;Bd=C.get(_b)
						if isinstance(Bd,dict)and Bd.get(_B)in{_z,'any'}:C.pop(_b,_A);logger.debug('Cleared forced tool_choice after tool loop iteration')
						E.reset_for_iteration();continue
					elif U and not I:
						logger.info(f"⏸️ pause_turn continuation (iter {a})")
						if K:
							X=B._convert_sdk_message_to_api_blocks(K)
							if X:C[_O].append({_I:_R,_E:X})
						if A.items is not _A:C[_O][A2:]=rebuild_run(owui_messages(A.items.items))
						U=_D;K=_A
						if(C.get(_b)or{}).get(_B)in(_z,'any'):C.pop(_b)
						E.reset_for_iteration();continue
					if not S:
						f+=1
						if f<=B.valves.MAX_RETRIES:Aw=[getattr(A,_B,_o)for A in getattr(K,_E,[])]if K else[];logger.warning(f"⚠️ [RUN {T}] Truncated stream (no stop_reason, no tool handling). SDK blocks: {Aw}. iter={a} diag_records={len(M)} discarding {len(J())-len(t)} char(s) of accumulated text. Auto-retrying ({f}/{B.valves.MAX_RETRIES})...");await O.activity(f"⚠️ Stream abgebrochen, Retry ({f}/{B.valves.MAX_RETRIES})...");await h();continue
						else:logger.error(f"❌ Truncated stream: max retries ({B.valves.MAX_RETRIES}) exhausted. Returning error to user.");await A.note(f"\n\n⚠️ Die Anthropic API hat den Stream mehrfach abgebrochen ({B.valves.MAX_RETRIES} Versuche). Bitte versuche es erneut.")
					break
				except Exception as F:
					if s.threaded and isinstance(F,(BadRequestError,NotFoundError)):logger.warning(f"[THREAD] threaded request rejected, sending the full conversation: {F}");s.disable();await h();continue
					if isinstance(F,BadRequestError)and'bound to a different conversation'in str(F):
						A9=C.get(_Q)
						if A9 is _A and B.get_model_info(C[_Y]).get(_V):A9={_B:_Bl}
						if(A9 or{}).get(_B)in(_Bl,'enabled'):
							if _C3 not in A9:
								logger.warning('[THINKING-BINDING] prompt prefix changed since earlier thinking blocks were produced; retrying with prefix_mismatch_behavior=drop_block');C[_Q]={**A9,_C3:{_DH:_DI}};Ay=list(C.get(_BN)or[])
								if _DL not in Ay:Ay.append(_DL)
								C[_BN]=Ay;await h();continue
						else:
							Az=C[_O];Be=B._without_thinking(Az[:A2]);Bf=Be+B._without_thinking(Az[A2:])
							if Bf!=Az:logger.warning('[THINKING-BINDING] prompt prefix changed and thinking is off; retrying without the replayed thinking blocks');C[_O]=Bf;A2=len(Be);await h();continue
					A_=str(F).lower();Bg=C.get(_A1)or[]
					if isinstance(F,BadRequestError)and(getattr(F,_w,_A)==_FL or'not enabled'in A_ and('web fetch'in A_ or _y in A_))and any(A.get(_H)==_y for A in Bg):
						logger.warning(f"[WEB-FETCH] disabled for this organization, retrying without it: {F}");C[_A1]=[A for A in Bg if A.get(_H)!=_y]
						if not C[_A1]:C.pop(_A1);C.pop(_b,_A)
						await O.notification('Fetching URLs is turned off for this Anthropic organization - answering without web fetch. An organization admin can allow it in the Claude Console; with the WEB_FETCH valve off the pipe no longer asks for it.',type=_BP);await h();continue
					if isinstance(F,RateLimitError)and C.get(_Bk)==_BI:logger.warning(f"[FAST-MODE] 429 on fast request, falling back to standard speed: {F}");C.pop(_Bk,_A);C[_BN]=[A for A in C.get(_BN)or[]if A!=_Ea];await O.notification('Fast mode rate-limited or not enabled for this organization - falling back to standard speed.',type=_BP);await h();continue
					await _finalize_open_code_block(A);A1.current_code='';CJ,f,B0=await B._handle_stream_exception(F,retry_attempts=f,request_ctx=A)
					if CJ:await h();continue
					if B0:
						if A.items is not _A:await A.note(B0)
						return J()+B0
					return J()
		except asyncio.CancelledError:
			try:
				await O.emit('⏹️ Request Cancelled',done=_C,hidden=_D,force=_C);p=J()
				if p:await i({_B:_AL,_N:{_E:p}})
				await i({_B:_DE,_N:{Ad:[{B8:'stop',_u:{_E:''}}],_B0:_C}})
			except Exception as CK:logger.debug(f"Cancel cleanup emit failed: {CK}")
			raise
		except Exception as F:await B.handle_errors(F,__event_emitter__);return J()
		x='✅ Response Complete'
		if D and __owui_model__!=Q.get(_Y):D[_Y]=Q[_Y].split('/')[-1]
		if Z and D and getattr(__user__[_L],'SHOW_COST',_C):
			B1=B._model_pricing().breakdown(Q[_Y].split('/')[-1],D)
			if B1 is not _A:D[B9]=round(sum(B1.values()),6);D['cost_breakdown_usd']=B1
		Bh=__user__[_L].SHOW_TOKEN_COUNT;Bi=bool(Z and Bh!='Off'and D and not q)
		if Bi:
			def B2(n):
				if n>=1000000:return f"{n/1000000:.1f}M"
				if n>=1000:return f"{n/1000:.1f}K"
				return str(n)
			Bj=D.get(_D9,0)+D.get(_CS,0);CL=B.get_model_info(Q[_Y].split('/')[-1]);AW=CL.get(_Bm,200000);CM=f"{AW//1000}k"if AW<1000000 else f"{AW/1000000:.0f}M";Bk=min(Bj/AW*100,100);Bl=int(Bk/10);CN='█'*Bl+'░'*(10-Bl);x+=f" [{CN}] {B2(Bj)}/{CM} ({Bk:.1f}%)";Bm=D.get(_Dx,1)
			if Bm>1:x+=f" · {Bm} calls"
			if Bh==_F2 and B.valves.CACHE_CONTROL!=_Bp:
				CO='1hr'if B.valves.CACHE_TTL==_By else'5min';Bn=D.get(_Bv,0);B3=D.get(_Bw,0);CP=D.get(_Ay,0);Bo=Bn+B3+CP;x+=f" | 📝 {B2(Bn)} ({CO}) | 📖 {B2(B3)}"
				if Bo:x+=f" | ⚡ {B3/Bo*100:.0f}% cached"
			if B9 in D:x+=f" | 💵 ≈{ModelPricing.format_usd(D[B9])}"
		if getattr(B.valves,_Cb,_D)and M and not q:
			try:
				AX=next((A.get(_AV)for A in reversed(M)if A.get(_AV)),_A)
				if AD and AX:B._cache_diagnostics_state[AD]=AX
				if AX:
					try:
						if not isinstance(R,list):R=list(R or[])
						R.append(B._create_metadata_marker(_Eb,AX))
					except Exception as Av:logger.debug(f"[CACHE-DIAG] could not persist id marker: {Av}")
				AY=next((A for A in M if A.get(_AD)),M[0]if M else _A)
				if AY:
					import json as CQ;y=[A[B7]for A in M if A.get(B7)];AZ=[A[_AV]for A in M if A.get(_AV)];Aa=[A[_A5]for A in M if A.get(_A5)];AA={}
					if y:AA['request_ids']=y if len(y)>1 else y[0]
					if AZ:AA['message_ids']=AZ if len(AZ)>1 else AZ[0]
					if Aa:AA[_A5]=Aa if len(Aa)>1 else Aa[0]
					if AY.get(_AD):AA[_AD]=AY[_AD]
					CR=CQ.dumps(AA,indent=2,ensure_ascii=_D,default=str);Ab=''
					try:Ab=(AY.get(_AD)or{}).get('cache_miss_reason',{}).get(_B,'')
					except Exception:Ab=''
					CS=f"Cache Diagnostics{' — '+Ab if Ab else''}";CT=f'''

<details type="cache-diagnostics">
<summary>{CS}</summary>

```json
{CR}
```
</details>
''';B4=J().count(By);logger.info('[CACHE-DIAG run=%s] emit block: records=%d request_ids=%s already_present=%d accumulated=%d char(s) fragments=%d',T,len(M),y,B4,len(J()),len(Y))
					if B4:logger.warning('[CACHE-DIAG run=%s] DUPLICATE: %d block(s) already in the accumulated text before emitting request_ids=%s — finalisation ran more than once for this message',T,B4,y)
					await A.note(CT)
			except Exception as F:logger.warning(f"[CACHE-DIAG] failed to emit diagnostics block: {F}")
		if R and not q:
			AB=''.join(R)if isinstance(R,list)else str(R)
			if AB and A.items is not _A:await A.note(AB)
			elif AB:Y.append(AB);logger.debug('Persisted %d metadata marker char(s)',len(AB))
		p=J();logger.info('[RUN %s] final replace: %d char(s), %d diagnostics block(s), %d fragment(s)',T,len(p),p.count(By),len(Y))
		if p:await i({_B:_AL,_N:{_E:p}})
		if Bi:await O.complete(x)
		else:
			Bp=_A
			if __metadata__ and __metadata__.get(_Az)and __metadata__.get(_AV):
				try:from open_webui.models.chats import Chats as Bq;CU=await Bq.get_message_by_id_and_message_id(__metadata__[_Az],__metadata__[_AV]);Bp=(CU or{}).get('statusHistory')
				except Exception as F:logger.debug(f"statusHistory lookup failed: {F}")
			await O.complete_quietly(Bp)
		Br={Ad:[{B8:'stop',_u:{_E:''}}],_B0:_C}
		if Z and D:Br[_A5]=B._public_usage(D)
		await i({_B:_DE,_N:Br})
		if A.items is not _A:A.items.usage=B._public_usage(D)if Z and D else{}
		elif Z and D and CHATS_AVAILABLE and __metadata__:
			B5=__metadata__.get(_Az);Bs=__metadata__.get(_AV)
			if B5 and Bs and not str(B5).startswith('local:'):
				try:await Bq.upsert_message_to_chat_by_id_and_message_id(B5,Bs,{_A5:B._public_usage(D)})
				except Exception as F:logger.warning(f"Failed to persist usage to chat_message: {F}")
		B6=A.state.tool_use.passthrough_calls
		if B6 and not Q.get(_BF,_C):
			logger.info('Returning %d passthrough tool_call(s) as an OpenAI completion object',len(B6));Ac={_G:f"chatcmpl-{T}",_AT:'chat.completion','created':int(time.time()),_Y:__owui_model__ or'',Ad:[{_CD:0,_Z:{_I:_R,_E:B._sanitize_task_text(A.state.tool_use.text_before_passthrough or''),_BA:B6},B8:_BA}]}
			if Z and D:Ac[_A5]=B._public_usage(D)
			Ac[_K]=[{_B:_Z,_G:f"msg-{T}",_P:_A8,_I:_R,_E:[{_B:_Ct,_F:Ac[Ad][0][_Z][_E]}]}];return Ac
		return J()
	async def _create_payload(A,body,__metadata__,__user__,__tools__,__event_emitter__,__files__=_A):return await create_request_payload(A,body,__metadata__,__user__,__tools__,__event_emitter__,__files__)
	_SANITIZE_BLOCK_KEYS={_Q:{_B,_Q,_Cg},_Aa:{_B,_N}};_SKIP_BLOCK_TYPES=frozenset({'context_cleared'});METADATA_PATTERN=re.compile('\\[\\]\\(anthropic:([^)]+)\\)')
