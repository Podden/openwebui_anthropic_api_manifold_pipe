# 🚀 Anthropic API Manifold Pipe for Open WebUI

> Near-complete Anthropic Messages API parity for OpenWebUI — model auto-discovery, native streaming, citations, web search/fetch, code execution, Files API, Agent Skills, prompt caching, compaction, and programmatic tool calling.

---

## 📌 Current status

- **Current pipe version:** `0.12.0`
- **Security:** `0.12.0` closes two security holes. All older versions are affected, please update (see [changelog](#v0120))
- **Recommended OpenWebUI:** `0.12.2` or newer. Works from `0.9.0`, see [Compatibility](#-openwebui-compatibility-notes)
- **Requirements:** `pydantic>=2.0.0`, `anthropic~=2.7`, `pillow-heif>=0.18.0` (OpenWebUI installs them)
- **Anthropic API version:** `2026-10-21`
- **Models:** read from Anthropic's Models API, with their limits and features. Current ones: `Claude Fable 5.2`, `Claude Opus 5.6`, `Claude Sonnet 5.6`, `Claude Haiku 5.5`
- **New here?** Start with the [step-by-step setup](#-setup)

This pipe targets the **Anthropic Messages API** directly through the official **Anthropic Python SDK** and keeps the OpenWebUI experience close to Anthropic-native behavior while still playing nicely with OpenWebUI models, tools, filters, files, notes, channels, and task generation.

---

## ✨ Highlights

| Area | What you get |
|------|---------------|
| **Models & capabilities** | Auto-discovered Claude models, a filter for the list, optional "newest" entries, capability parsing from Anthropic's Models API, no hardcoded model tables to babysit |
| **Streaming UX** | SDK-based streaming, grouped reasoning/tool/code blocks, rich tool result rendering via OpenWebUI's `process_tool_result()` |
| **Reasoning controls** | Extended thinking, adaptive thinking where supported, interleaved thinking, `thinking.display="omitted"`, effort levels up to `max`, selectable in the chat input |
| **Web tooling** | Native `web_search` + `web_fetch`, citations, location-aware searches, optional dynamic filtering on supported models |
| **Execution** | Anthropic code execution, persistent container reuse across turns, unified code/tool/output display, programmatic tool calling |
| **Files** | Native PDF upload, Anthropic Files API upload/download, file persistence markers, code-exec file roundtrips |
| **Skills** | Prebuilt and custom Agent Skills, skill validation, API-side skill support via Files API + code execution |
| **Context efficiency** | Prompt caching, optional 1-hour cache TTL, token/cache stats, compaction, tool search, Advisor sub-inference |
| **OpenWebUI integration** | Notes, channels, task generation, built-in tools, MCP tools, sub-agents, tool approval, toggle filters; OpenWebUI's Web Search / Code Interpreter buttons switch on the Anthropic tools |

---

## 📦 Setup

The menu names and screenshots are from OpenWebUI `0.14.3`. On `0.13` and older, the same pages are under **Admin Panel** → **Functions** and **Admin Panel** → **Settings** → **Models**.

1. [What you need](#1-what-you-need)
2. [Install the pipe](#2-install-the-pipe)
3. [Choose your models](#3-choose-your-models)
4. [Add the toggle filters](#4-add-the-toggle-filters)
5. [Set up a model](#5-set-up-a-model)
6. [First chat](#6-first-chat)
7. [Troubleshooting](#7-troubleshooting)

### 1. What you need

- An Anthropic API key from the [Claude Console](https://platform.claude.com/). API usage is billed separately from a Claude subscription.
- OpenWebUI `0.12.2` or newer. The pipe works from `0.9.0`, with limits (see [Compatibility](#-openwebui-compatibility-notes)).
- An admin account in OpenWebUI. Only admins can install functions.
- A fixed `WEBUI_SECRET_KEY` for your OpenWebUI server. The pipe uses it to store the API key encrypted (see [API key storage](#-api-key-storage)) and to keep the code containers of your users apart. If you do not set it yourself, OpenWebUI usually creates one, but with Docker you can get a new one when the container is recreated. You then have to enter the API key again.

OpenWebUI installs the Python packages the pipe needs by itself. The server needs internet access for that, and the first save can take a minute.

### 2. Install the pipe

**Open the functions page.** Click your avatar at the bottom left (1), then **Settings** (2).

<img src="docs/images/01-open-settings.png" width="254" alt="User menu of OpenWebUI. Marker 1 is on the avatar, marker 2 on the Settings entry.">

Scroll down in the left column to **Functions** (1). Click the small arrow next to **+** (2) and choose **Import from URL** (3).

![Functions page. Marker 1 is on Functions in the left column, marker 2 on the arrow next to the plus button, marker 3 on Import from URL.](docs/images/02-functions-menu.png)

**Import the file.** Paste this address (1) and click **Import** (2):

```
https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe.py
```

<img src="docs/images/03-import-from-url.png" width="478" alt="Import dialog. Marker 1 is on the URL field, marker 2 on the Import button.">

**Save it.** The editor opens with the code. Name, ID and description are filled in; the description (1) must not be empty. Click **Save & Create** (2) and confirm the warning about running code.

The **Filter** box at the top right does not matter. OpenWebUI recognises the pipe from the code.

![Function editor with the pipe code. Marker 1 is on the description field, marker 2 on Save & Create.](docs/images/04-save-function.png)

> **Other ways to install**
> - **Paste the code:** click **+** and replace the example code with the content of [`anthropic_pipe.py`](anthropic_pipe.py). OpenWebUI suggests the ID `anthropic_api_integration`. Change it to `anthropic_pipe`, the ID that the import uses. Type a description and save.
> - **From openwebui.com:** open [anthropic_pipe](https://openwebui.com/f/podden/anthropic_pipe) and click **Get function**. This needs an openwebui.com account.
>
> The function ID becomes part of every model ID, so use `anthropic_pipe` whichever way you install. If you reinstall the pipe under another ID, OpenWebUI treats all models as new and their settings are gone. If your pipe already runs under another ID, keep that one. To update, open the installed function, replace the code and save.

**Set the API key.** The pipe is now in the list, switched off. Click the gear (1).

![Row of the pipe in the functions list. Marker 1 is on the gear, marker 2 on the switch.](docs/images/06-switch-on.png)

Settings of a function are called valves. Each valve shows **Default** until you change it. Click **Default** next to **Anthropic Api Key**; it changes to **Custom** (1) and a field opens. Paste your key (2), scroll down and click **Save**.

<img src="docs/images/05-api-key.png" width="480" alt="Valves dialog with an empty Anthropic Api Key field. Marker 1 is on the Custom button, marker 2 on the empty field.">

When you open the valves again, the field shows a long text that starts with `encrypted:`. That is your key in encrypted form. Leave it as it is.

If the server has the environment variable `ANTHROPIC_API_KEY`, the pipe uses it and you can leave this valve on **Default**.

**Switch it on.** Close the dialog and click the switch in the row of the pipe (2). The Claude models are now in the model list of the chat.

### 3. Choose your models

The pipe reads the model list from Anthropic. Without further settings you see every model your key can use. Two valves change that. Open the gear of the pipe again. For each valve, click **Default** first, then fill in the field or turn on the switch. Click **Save** at the bottom when you are done. The dialog writes valve names with spaces: `MODEL_FILTER` is **Model Filter** there.

<img src="docs/images/07-model-valves.png" width="480" alt="Valves dialog. Marker 1 is on the Model Filter field, marker 2 on the switch of Newest Models.">

**`MODEL_FILTER`** (1) limits the list. Write model IDs or patterns, separated by commas. `*` stands for any text, `!` in front hides matches.

| `MODEL_FILTER` | You see |
|---|---|
| empty | All models |
| `!claude-*-4-*` | All models except the 4.x generation |
| `claude-opus-*, claude-haiku-5-5` | All Opus models and Haiku 5.5 |
| `*-newest` | Only the "newest" entries (needs `NEWEST_MODELS`) |

A hidden model is gone from OpenWebUI completely. Workspace models based on it stop working until you list it again. If you open an old chat that used it, OpenWebUI may pick another model from your list, so check the model name before you send.

**`NEWEST_MODELS`** (2) adds one entry each for Opus, Sonnet, Haiku and Fable, for example **Claude Opus (newest)**. The entry always runs the newest model of its family.

<img src="docs/images/08-newest-models.png" width="330" alt="Model list of the chat, searched for the word newest, with the entries Claude Opus, Haiku, Fable and Sonnet, each marked newest.">

- **Good for:** you set icon, filters, access and position once, and they stay when a new model comes out.
- **Downside:** behaviour and price can change on the day Anthropic releases a model, without you doing anything. If you need the same results or a fixed price, use the entry with a version number.

The pipe caches the model list for 24 hours (`MODEL_CACHE_TTL_MINUTES`). A new model can take that long to appear.

### 4. Add the toggle filters

Toggle filters are small extra functions. They add switches to the chat input. All of them are optional. Most people want **Effort**.

| Filter | What it does | File for "Import from URL" |
|---|---|---|
| **Effort** | Turns thinking on, with an effort level you choose | [`anthropic_pipe_effort_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_effort_toggle.py) |
| **Thinking** | Turns thinking on, with the effort from your user valves | [`anthropic_pipe_thinking_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_thinking_toggle.py) |
| **Fast Mode** | Faster answers at a higher price (Fable 5.2, Opus 5.5, Opus 5) | [`anthropic_pipe_fast_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_fast_toggle.py) |
| **Files API** | Uploads every attached file (except images) to Anthropic for code execution and Skills. Claude reads the files there; their text is not sent as well | [`anthropic_pipe_files_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_files_toggle.py) |
| **Web Search** | Only useful if you switch the valve `WEB_SEARCH` off | [`anthropic_pipe_web_search_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_web_search_toggle.py) |
| **Code Execution** | Only useful if you switch the valve `CODE_EXECUTION` off | [`anthropic_pipe_code_execution_toggle.py`](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/blob/main/anthropic_pipe_code_execution_toggle.py) |

**Install** a filter the same way as the pipe: **Import from URL**, paste the address of the file, **Import**, **Save & Create**, confirm. Then switch it on in the list (1). Filters need no API key.

![Functions list with three filters, all switched on. Marker 1 is on the switch of the first filter.](docs/images/09-filters.png)

**Attach** it to a model. A filter does nothing until a model uses it. In **Settings**, open **Models** in the left column and click the pencil of the model (1).

![Models page. Marker 1 is on the pencil of Claude Haiku 5.5.](docs/images/10-model-list.png)

Click **Filters** (2) and choose the filters (3). To have a filter on in every new chat, switch on **Start enabled in new chats** below it (4). Click **Done**, then **Save & Update** at the bottom right.

![Model page with the filter list open. Marker 2 is on Filters, marker 3 on Anthropic Effort, marker 4 on the switch Start enabled in new chats.](docs/images/11-attach-filter.png)

To offer a filter on every model at once, click **…** in its row on the functions page and switch on **Global**. It then also shows up on models that are not from Anthropic, where it has no use.

### 5. Set up a model

Stay on the page of the model (**Settings** → **Models** → pencil). Click **Advanced Params** and **Builtin Tools** to open them.

![Model page. Marker 1 is on the icon, marker 2 on Function Calling, marker 3 on the Web Search and Code Interpreter switches, marker 4 on the Access button.](docs/images/12-model-settings.png)

1. **Icon:** click the picture to upload your own.
2. **Function Calling:** leave it on **Default**, which means **Native** since OpenWebUI `0.10`. The pipe needs Native. With **Legacy** you also need the [Companion Filter](#toggle-filters--companion-filter).
3. **Builtin Tools:** decide what the model may use.
   - **Web Search** off: Claude can neither search the web nor open web pages.
   - **Code Interpreter** off: no code execution on request.
4. **Access:** new models are **Private**, so only admins see them. Click **Access** and choose **Public**, or add single users and groups. This is saved at once.

Click **Save & Update** for everything except Access.

**Web Search is missing from the list?** Then web search is off in OpenWebUI. Open **Settings** → **Web Search** and switch on **Web Search**. OpenWebUI insists on a search engine, but Claude models do not use it: with the valve `WEB_SEARCH` on, Anthropic does the search. Choose **DDGS**. If it is greyed out (slim image), choose **searxng** and enter any address, for example `http://unused.invalid`. Models from other providers then have no working web search. Click **Save**, then **Save** again in the dialog. This also adds the Web Search switch to the chat input.

### 6. First chat

Open a new chat, choose a Claude model and send a message.

**Switches.** Click **+** in the chat input (1). Your filters are in this menu, together with OpenWebUI's own **Web Search** and **Code Interpreter**. For Claude models these two use the Anthropic tools. **Web Search** forces a search when thinking is off and the model allows it. Otherwise Claude decides whether to search.

<img src="docs/images/13-chat-menu.png" width="296" alt="Plus menu of the chat input with Anthropic Effort switched on. Marker 1 is on the plus button, marker 2 on the sliders icon next to Anthropic Effort.">

**Effort level.** Effort is how long Claude thinks. More effort takes longer and costs more. Click the sliders icon next to **Anthropic Effort** (2). In the dialog, click **Default**, choose a level (1) and save (2). It stays until you change it. The filter starts with `medium`.

<img src="docs/images/14-effort-level.png" width="480" alt="Valves dialog of the effort filter. Marker 1 is on the level, marker 2 on Save.">

**Effort without the filter.** Click the sliders icon on the right of the model name (1), open **Advanced Params**, type `Reasoning Effort` into **Add parameter**, choose it (2) and enter `low`, `medium`, `high`, `xhigh` or `max`.

<img src="docs/images/15-reasoning-effort.png" width="380" alt="Chat controls with Advanced Params open. Marker 1 is on the sliders icon, marker 2 on the Reasoning Effort field set to high.">

This sets the level but does not turn thinking on. Turn thinking on as well, with the Thinking filter or the user valve `ENABLE_THINKING`. Otherwise the pipe lowers the level on many models (details in [Important behavior notes](#important-behavior-notes)). If the Effort filter is on, its level wins.

**OpenWebUI's own effort choice does not work here.** The **Model controls** section on the model page lets admins offer presets in the chat. OpenWebUI does not show them for models that come from a pipe. Use the filter instead.

**Your own settings.** The sliders icon next to **+** opens your user valves: your own API key, how thinking is shown, token count, cost and more. See [UserValves](#uservalves-per-user).

This is what an answer with web search looks like:

![Chat with Claude Haiku 5.5. Above the answer it says Searched 9 sites, below it is a source.](docs/images/16-web-search.png)

### 7. Troubleshooting

| What you see | Cause and fix |
|---|---|
| No Claude models in the list | The pipe is switched off, or the API key is missing or wrong. Check the switch and the valve `ANTHROPIC_API_KEY` |
| Only admins see the models | New models are private. Set **Access** ([step 5](#5-set-up-a-model)) |
| `Error: No API key configured` | Set `ANTHROPIC_API_KEY` in the valves of the pipe, or in your own user valves |
| `Error: API key issues` with `401` and `invalid x-api-key` | The key is wrong or was deleted. Create a new one in the Claude Console and paste it into the valve |
| The pipe says the stored API key could not be decrypted | `WEBUI_SECRET_KEY` has changed since you saved the key. Enter the key again |
| **Save & Create** does nothing | The description is empty. Type any text |
| A filter is not in the **+** menu | It is switched off, or not attached to this model ([step 4](#4-add-the-toggle-filters)) |
| No **Web Search** in the **+** menu | Web search is off in OpenWebUI ([step 5](#5-set-up-a-model)), or off for this model |
| `Model not found`, or a chat suddenly uses another model | `MODEL_FILTER` hides the model, or the pipe was reinstalled under another ID |
| A new Claude model is missing | The model list is cached for 24 hours. Set `MODEL_CACHE_TTL_MINUTES` to `0`, reload the page, then set it back |
| Effort seems to have no effect | Thinking is off ([step 6](#6-first-chat)) |
| `... was not sent to Claude: you do not have access to it.` | The file belongs to another user and is not shared with you. Upload it yourself or ask the owner to share it |
| `... could not be uploaded to Anthropic` | The upload in Files API mode failed. The reason is in the message |
| Claude no longer finds files it created earlier with code execution | The code container is older than 29 days, or `WEBUI_SECRET_KEY` is missing (see [behavior notes](#important-behavior-notes)) |

Still stuck? Open an [issue](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/issues) with the pipe version, the OpenWebUI version and the error text.

---

## 🔌 OpenWebUI compatibility notes

| OpenWebUI | Status with pipe `0.12.0` |
|---|---|
| `0.13.5`, `0.14.0`, `0.14.3` | Tested live |
| Other versions from `0.12.2` | All features of the pipe, according to a comparison of the OpenWebUI code. Newer OpenWebUI versions add some of their own (list below) |
| `0.9.0` to `0.12.1` | Works according to the same comparison, but not tested with this version. Answers use the older text path, and old chats are not converted |
| Older than `0.9.0` | Does not work |

OpenWebUI releases that matter for this pipe:

- **0.9.0**
   - async plugin/backend migration for Tools, Functions, Pipes, Filters, and Actions
   - built-in and MCP tools reach pipes more reliably
   - richer Anthropic-compatible tool result content and citation rendering
   - active filter badges can expose valve configuration shortcuts directly in chat
- **0.9.2**
   - persisted skill mentions inject into system prompts reliably on stored chats
- **0.11**
   - sub-agents (`delegate_task`) and the built-in tools `notify`, `timer`, `list_chat_files`, `grep_chat_files`, `query_chat_files`
   - auto-compaction reads the context gauge the pipe reports
- **0.11.1**
   - human-in-the-loop tool approval, and the `ask_user` built-in tool
   - multiselect valve inputs
- **0.11.3**
   - OpenWebUI's own Context Compaction (Admin → Interface). When it has summarized a chat, the pipe's API-side compaction steps aside for that request
- **0.12.3**
   - OpenWebUI's own Tool Search (Admin → Interface) holds large tools back behind `search_tools` / `call_tool`. With `ENABLE_TOOL_SEARCH` on, Claude's native tool search replaces it; with it off, OpenWebUI's Tool Search runs and the pipe resolves `call_tool` in its tool loop

- **0.12.2**
   - pipes can stream OpenWebUI output items with provider data (`provider_function`, `reasoning_details`) that come back on the next turn. From pipe 0.11.0 on, answers stream this way: thinking, tool calls and server tools render natively and the prompt cache holds across them
- **0.13**
   - skill list, memories and attached knowledge arrive as hidden tool results after the user's message; Tool Call Labels and the "Auto" tool permission mode, both honoured by the pipe (0.11.1+)
   - **0.13.1:** `call_tool` takes a batch of calls; the pipe runs each and shows it as its own tool
- **0.14**
   - the admin pages for functions and models are part of **Settings**
   - OpenWebUI removes its file list from the text it reports to pipes. Pipe 0.12.0 handles that, older pipe versions lose the prompt cache in chats with files
   - new builtin tools and background commands in Open Terminal, both known to pipe 0.12.0

If you fork this pipe or copy code into your own plugin, note that OpenWebUI `0.9.0+` moved DB/model helpers to async. The pipe is already migrated, but custom additions must also follow the async model/helper rules. See the OpenWebUI plugin reference: https://docs.openwebui.com/reference/plugins/

---

## 🔧 Configuration

### Global Valves (admin-wide)

| Valve | Default | Description |
|-------|---------|-------------|
| `ANTHROPIC_API_KEY` | `$ANTHROPIC_API_KEY` | Anthropic API key, unless overridden by a per-user key. Falls back to the `ANTHROPIC_API_KEY` environment variable. Stored encrypted, see [below](#-api-key-storage) |
| `ANTHROPIC_BASE_URL` | `https://api.anthropic.com` | Custom base URL / proxy (Azure, `aws-external-anthropic`, gateways) |
| `ENABLED_MODELS` | `""` | Comma-separated model IDs to expose. Bypasses `/v1/models` auto-discovery — needed for endpoints without a models API |
| `MODEL_FILTER` | `""` | Limits the model list. Comma-separated IDs or patterns (`*`, `?`, `[`), upper and lower case are the same; a leading `!` hides matches. Applies to `ENABLED_MODELS` too. Empty shows all models. See [Choose your models](#3-choose-your-models) |
| `NEWEST_MODELS` | `false` | Adds one entry each for the newest Opus, Sonnet, Haiku and Fable. Behaviour and price change when Anthropic releases a model |
| `ANTHROPIC_WORKSPACE_ID` | `""` | Experimental: "Claude on AWS" workspace ID, sent as the `anthropic-workspace-id` header |
| `LEGACY_CHAT_MIGRATION` | `dry-run` | One-time upgrade of chats written before pipe 0.11 to output items. `dry-run` counts and writes `anthropic_pipe_legacy_migration_*.dryrun.json` to OpenWebUI's data directory, `on` converts (one write per chat), `off` skips. Each mode runs once; delete its file to run it again. Skipped on OpenWebUI below `0.12.2`. Turns that carried the cache-diagnostics block or adjacent text blocks miss the prompt cache once |
| `ENABLE_MESSAGE_THREADS` | `false` | Message threads (beta): inside a tool loop only the new tool results are sent instead of the whole conversation on every request. Anthropic holds the conversation in memory for up to 1 hour (not ZDR-eligible). Not faster at ~25k tokens of context, and after a web search the next request re-writes the search result to the cache (API-side). Not used together with compaction; any thread error falls back to full requests |
| `ENABLE_FAST_MODE` | `false` | Sends Anthropic's `speed: "fast"` tier on models that support it (Fable 5.2, Opus 5.5 / 5; up to ~2.5x faster, higher cost). Per message: Fast Mode Toggle |
| `REFUSAL_FALLBACK` | `off` | Retry a safety-refused request server-side: `off`, `default` (Anthropic's per-category recommendation), or a pinned model. Claude API only; skipped for Haiku 5.5, which has no server-side fallback |
| `ENABLE_INTERLEAVED_THINKING` | `true` | Allows thinking blocks between tool calls where supported |
| `WEB_SEARCH` | `true` | Anthropic web search replaces OpenWebUI's `search_web` / `fetch_url`. A model whose Web Search builtin tool is switched off cannot search, even with this on. The Web Search button forces a search when thinking is off and the model allows it, otherwise Claude decides |
| `WEB_FETCH` | `true` | Anthropic native URL fetch (replaces `fetch_url`; follows the model's Web Search switch) |
| `CODE_EXECUTION` | `true` | The Code Interpreter button turns on Anthropic code execution instead of OpenWebUI's `execute_code` (and removes the pyodide note OpenWebUI adds to the system prompt). A model whose Code Interpreter builtin tool is switched off gets neither |
| `MAX_TOOL_CALLS` | `15` | Maximum Claude → tool → Claude loop count per request |
| `MAX_RETRIES` | `3` | Retries for overload, rate limits, and transient transport/provider errors |
| `CACHE_CONTROL` | `cache tools array, system prompt and messages` | Prompt caching scope (see below) |
| `CACHE_TTL` | `5 minutes` | Anthropic cache TTL (`1 hour` is also supported, at higher write cost) |
| `CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT` | `same as CACHE_TTL` | Separate TTL for tools array + system prompt, independent of messages. Useful for big multi-user setups |
| `MEMORY_REVIEW_MODEL` | `claude-haiku-5-5` | Model used for OpenWebUI's background memory review (`same as chat model` to disable the override) |
| `WEB_SEARCH_USER_CITY / REGION / COUNTRY / TIMEZONE` | `""` | Default search-location hints for Anthropic web search |
| `ENABLE_PROGRAMMATIC_TOOL_CALLING` | `false` | Allows Claude to call OpenWebUI tools from inside code execution |
| `ENABLE_BASH_TOOL` | `false` | Experimental: Claude's native `bash_20250124` tool, bridged to Open Terminal's `run_command`. Only activates when `run_command` is present in tools |
| `BASH_TOOL_TIMEOUT` | `120` | Seconds to wait for an Open Terminal bash command before returning partial output. In a saved chat on OpenWebUI `0.14` or newer at most 300: a command that still runs then goes to the background, and OpenWebUI starts a new reply with its result |
| `ENABLE_TEXT_EDITOR_TOOL` | `false` | Experimental: Claude's native `text_editor_20250728` (`str_replace_based_edit_tool`), bridged to `write_file` + `replace_file_content` (+ `run_command` fallback for `view`/`insert`). Only activates when both callables are present |
| `TEXT_EDITOR_MAX_CHARACTERS` | `10000` | Anthropic-side truncation limit for text_editor `view` results |
| `DATA_RESIDENCY` | `global` | Anthropic `inference_geo` routing: `global` or `us` (`us` costs 1.1x tokens) |
| `REQUEST_TIMEOUT` | `300` | Anthropic API timeout in seconds |
| `TOOL_CALL_TIMEOUT` | `30` | Per-tool execution timeout in seconds. Does not apply to `ask_user`, `delegate_task` and `run_program`. Open Terminal's `run_command` and `get_process_status` get at least their own `wait` (300 s if none is given, never more than 300 s) plus 15 s |
| `ENABLE_CACHE_DIAGNOSTICS` | `false` | Logs cache-prefix diffs between turns. Debugging only |
| `MODEL_CACHE_TTL_MINUTES` | `1440` | How long the discovered model list is cached (`0` = re-fetch on every model list render). Changing API key, base URL, workspace or `ENABLED_MODELS` refreshes immediately regardless |
| `MODEL_PRICING_OVERRIDES` | `""` | JSON with your own prices in USD per million tokens, for the cost estimate of `SHOW_COST`. Example: `{"claude-sonnet-5": {"input": 3, "output": 15}}` |

#### `CACHE_CONTROL` options

| Value | Meaning |
|-------|---------|
| `cache disabled` | Disable Anthropic prompt caching |
| `cache tools array only` | Cache tool definitions only |
| `cache tools array and system prompt` | Cache tools + system prompt |
| `cache tools array, system prompt and messages` | Cache tools + system + growing message history |

### UserValves (per-user)

#### Reasoning and output

| Valve | Default | Description |
|-------|---------|-------------|
| `ANTHROPIC_API_KEY` | `""` | Your own key instead of the admin's. All your requests and file uploads then use it |
| `ENABLE_THINKING` | `false` | Enables extended thinking. On models with thinking on by default turning it **off** sends their lowest setting: `disabled` on Opus 5 / Sonnet 5 / Haiku 5.5, `between_tools` on Sonnet 5.5, effort `low` on Opus 5.5 / 5.6, Sonnet 5.6 and Fable 5.2 (thinking cannot be turned off there) |
| `THINKING_BUDGET_TOKENS` | `8192` | Manual thinking budget for models that still use `budget_tokens` |
| `THINKING_DISPLAY` | `omitted` | `summarized` streams summarized thinking, `omitted` hides it for faster time-to-first-text, `updates` (beta) hides reasoning but shows the short progress updates Fable 5 / 5.1, Opus 5.5 / 5.6 and Sonnet 5.5 / 5.6 write before a tool call, `titles` (beta) shows a short title per thinking step in the status line (not for HIPAA-enabled organizations). On Opus 5.6 and Sonnet 5.6 a summary arrives only after the thinking is over, so `titles` is the live view there |
| `EFFORT` | `high` | `low`, `medium`, `high`, `xhigh`, `max` (clamped by model support). Also settable with the Effort filter or OpenWebUI's Reasoning Effort, see [First chat](#6-first-chat) |
| `HIDE_BLOCKS` | `[]` | Multiselect: block types to hide from the chat display while still replaying them to the API — `web_search`, `web_fetch`, `tool_search`, `advisor`, `code_execution`, `compaction` |
| `SHOW_TOKEN_COUNT` | `Off` | `Off`, `On`, or `With Cache` (adds cache read/write tokens and call count) |
| `SHOW_COST` | `true` | Estimated cost of the turn in USD, from Anthropic's list prices. Shown in the message info, and in the status line when `SHOW_TOKEN_COUNT` is on |
| `TOOL_RESULT_MAX_TOKENS` | `50000` | Backstop truncation for oversized text tool results (`0` disables). Image blocks are exempt |

#### Search, files, and skills

| Valve | Default | Description |
|-------|---------|-------------|
| `USE_PDF_NATIVE_UPLOAD` | `true` | Send PDFs as native Anthropic documents instead of extracted text. Applies to files set to "Use Full Document" |
| `WEB_SEARCH_MAX_USES` | `5` | Maximum native web searches per turn |
| `WEB_FETCH_MAX_USES` | `5` | Maximum native web fetch calls per turn |
| `WEB_SEARCH_USER_CITY / REGION / COUNTRY / TIMEZONE` | `""` | Per-user search-location overrides |
| `ENABLE_DYNAMIC_FILTERING` | `false` | Enables Anthropic dynamic filtering flow for web search/fetch on supported models |
| `USE_FILES_API` | `false` | Uploads every attached file (except images) to Anthropic's Files API for code execution and Skills. Claude reads the files there; their text is not sent as well. Overrides native PDF upload |
| `SKILLS` | `[]` | Anthropic Skill IDs such as `pptx`, `xlsx`, `docx`, `pdf`, or custom uploaded skill IDs. Not the same as OpenWebUI's Skills. They need code execution (Code Interpreter button); to work with attached files they also need Files API mode |

#### Tool Search and Advisor

| Valve | Default | Description |
|-------|---------|-------------|
| `ENABLE_TOOL_SEARCH` | `true` | Claude's native deferred tool loading with search for large tool sets. Wins over OpenWebUI's own Tool Search; off: OpenWebUI's Tool Search runs if enabled, otherwise no tool search |
| `TOOL_SEARCH_TYPE` | `bm25` | Tool search mode: `bm25` or `regex` |
| `TOOL_SEARCH_MAX_DESCRIPTION_LENGTH` | `100` | Tools with longer JSON definitions are deferred for lazy loading |
| `TOOL_SEARCH_EXCLUDE_TOOLS` | Anthropic server tools + OpenWebUI built-ins + Open Terminal tools | Multiselect: always keep these tools loaded. Tools passed in the request body are never deferred |
| `ENABLE_ADVISOR_TOOL` | `false` | Enables the Advisor tool (beta `advisor-tool-2026-03-01`). Executor model consults a stronger advisor mid-generation for strategic guidance. Billed at the advisor's rate. |
| `ADVISOR_MODEL` | `claude-opus-5` | Advisor model, at least as capable as the chat model (Opus 4.6 to 5.6, Sonnet 4.6 / 5 / 5.5 / 5.6, Haiku 5.5, Fable / Mythos 5 to 5.2). `claude-fable-5-2` can advise every model; an invalid pair falls back to the strongest valid advisor |
| `ADVISOR_MAX_USES` | `0` | Max advisor calls per request (`0` = unlimited). Beyond this, further calls return `advisor_tool_result_error` with `max_uses_exceeded`. |
| `ADVISOR_CACHING` | `off` | Ephemeral prompt caching for the advisor transcript: `off`, `5m`, or `1h` |

#### Compaction

| Valve | Default | Description |
|-------|---------|-------------|
| `ENABLE_COMPACTION` | `false` | Enables Anthropic API compaction where the model supports it. Steps aside on chats OpenWebUI's own Context Compaction has already summarized |
| `COMPACTION_TRIGGER_TOKENS` | `50000` | Token threshold that triggers compaction |
| `COMPACTION_INSTRUCTIONS` | `""` | Optional custom compaction prompt |

### Which tool runs when

OpenWebUI brings its own built-in tools (`search_web`, `fetch_url`, `execute_code`) and its own Tool Search. The pipe offers Claude only one of each pair:

| Feature | Anthropic tool when | Otherwise |
|---------|--------------------|-----------|
| Web search | `WEB_SEARCH` on (or the Web Search Toggle) **and** the model's Web Search switch on → `web_search`, OpenWebUI's `search_web` is dropped. The Web Search button forces a search when thinking is off and the model allows it, otherwise Claude decides | OpenWebUI's `search_web`, if its Web Search button is on |
| Fetch a URL | `WEB_FETCH` on **and** the model's Web Search switch on → `web_fetch`, `fetch_url` is dropped | OpenWebUI's `fetch_url` |
| Code | Code Interpreter button (with `CODE_EXECUTION` on), Code Execution Toggle, Files API uploads or programmatic tool calling → `code_execution`, `execute_code` is dropped. Button and toggle need the model's Code Interpreter switch | OpenWebUI's `execute_code`, if its Code Interpreter button is on and `CODE_EXECUTION` is off |
| Tool Search | `ENABLE_TOOL_SEARCH` on → Claude's native tool search (off under programmatic tool calling on models that support it) | OpenWebUI's Tool Search if enabled in Admin → Interface, otherwise all tools loaded |

### Setup by OpenWebUI version

| OpenWebUI | Function Calling | Companion Filter | Worth setting up |
|-----------|------------------|------------------|------------------|
| `0.9.x` | **Native**. Unset meant the prompt-based mode there, which bypasses the pipe's tool loop; the pipe switches the model to Native on the first request with tools and asks you to re-run it | Not needed with Native | Toggle filters, the model's Builtin Tools switches. Answers use the text path |
| `0.10` – `0.12.1` | Native is the default | Only for models set to **Legacy** | `ENABLE_VALVE_ENCRYPTION=true` if you want OpenWebUI to encrypt valves itself (otherwise the pipe encrypts the API key). Tool approval from `0.11.1`, OpenWebUI's Context Compaction from `0.11.3` (the pipe's `ENABLE_COMPACTION` steps aside on chats it summarized) |
| `0.12.2` – `0.12.x` | Native | Only for Legacy | Answers stream as output items (recommended minimum). From `0.12.3` OpenWebUI has its own Tool Search: `ENABLE_TOOL_SEARCH` on uses Claude's instead, off uses OpenWebUI's |
| `0.13` | Native | Only for Legacy | Tool Call Labels and the "Auto" tool permission mode work with the pipe's tool calls; `call_tool` batches from `0.13.1` |
| `0.14` | Native | Only for Legacy | The admin pages moved into **Settings**. Needs pipe `0.12.0` for a stable prompt cache in chats with files and for background terminal commands |

Toggle filters, by need:

| Toggle | Use it when |
|--------|-------------|
| **Effort**, **Thinking**, **Fast Mode**, **Files API** | Any version: switches in the chat input for things OpenWebUI has no button for |
| **Web Search** | Only if `WEB_SEARCH` is off and you want Anthropic search for single messages. With the valve on, OpenWebUI's own Web Search button does the same |
| **Code Execution** | Only if `CODE_EXECUTION` is off and you want Anthropic code execution for single messages. With the valve on, OpenWebUI's Code Interpreter button does the same |

Both the Web Search and the Code Execution toggle respect the model's Builtin Tools switches: with the switch off they do nothing.

A chat that started with another model can carry that model's calls to `search_web` or OpenWebUI's `call_tool`. If Claude repeats such a call, the pipe answers with the tool to use instead (for example "Use the 'web_search' tool instead") rather than a dead-end error.

### Important behavior notes

- The pipe automatically prefers **adaptive thinking** whenever the model advertises it (Fable and Mythos 5 / 5.1 / 5.2, Opus 5.6 / 5.5, Sonnet 5.6 / 5.5, Haiku 5.5, Opus 5, Sonnet 5, Opus 4.8/4.7/4.6, Sonnet 4.6).
- Anthropic recommends **`effort`** as the main control for adaptive-thinking models. Effort levels are clamped per model from the Models API, so unsupported values (`xhigh`, `max`) degrade instead of erroring.
- On **Opus 5 / Sonnet 5 / Haiku 5.5**, thinking is **on by default**. Switching `ENABLE_THINKING` off sends `thinking: {"type": "disabled"}` and clamps effort to `high`, because disabled thinking is rejected at `xhigh`/`max`. **Sonnet 5.5** rejects `disabled`; it gets `thinking: {"type": "between_tools"}` (no up-front thinking) with the same clamp. **Opus 5.5 / 5.6, Sonnet 5.6 and Fable 5.2** always think, so "off" lowers effort to `low`.
- **Opus 5.5 / 5.6, Sonnet 5.5 / 5.6, Fable 5.1 / 5.2 and Mythos 5.1 / 5.2** reject forced `tool_choice` (`tool` / `any`). The pipe degrades it to `auto` on those models instead of failing the request.
- `THINKING_DISPLAY="omitted"` suppresses streamed `thinking_delta` events, matching Anthropic's streaming behavior.
- **Files API mode** (`USE_FILES_API` or the Files API toggle) **overrides** native PDF upload. The pipe uploads every attached file to Anthropic, with or without "Use Full Document". The text of an uploaded file is not sent as well; Claude reads the file with code execution. Images still go to Claude as images, and knowledge collections stay with OpenWebUI. If an upload fails, you get a notification. Uploads use the user's own API key if they have set one, otherwise the admin's.
- **Attached files** are only read if the user may read them in OpenWebUI: their own files, files shared with them, and all files for admins. A file the user may not read is left out, and the user is told.
- **Code containers** belong to one user and one API key. Claude keeps using the same container, with the files in it, in later messages of a chat, for 29 days after it was created. After that Claude gets a new one: files you attached are put back in, files Claude created are gone. This needs `WEBUI_SECRET_KEY`: without it, every message starts with a new container.
- Anthropic's **Files API** supports create-once / use-many flows, but remains **beta**.
- Anthropic **citations** work well with prompt caching, but Anthropic docs note they are incompatible with strict structured outputs.
- `CACHE_TTL="1 hour"` maps to Anthropic's extended cache TTL (`{"type": "ephemeral", "ttl": "1h"}`).
- `ENABLE_DYNAMIC_FILTERING` improves quality for supported web-search / web-fetch models but is **substantially slower** than the normal flow.
- **Tool approval** (OpenWebUI `0.11.1`) is honored by the pipe itself. OpenWebUI enforces its own gate inside its native tool loop, which a manifold never enters — so without this the setting silently did nothing. Enable it with `ENABLE_TOOL_PERMISSIONS=true` **and** the matching admin toggle (Admin Settings → Chat → tool permissions); the env var only seeds the persisted config on a fresh database. With approval set to `ask`, every client, built-in and Open Terminal tool call waits for an explicit allow/deny, one prompt per call. A denial is returned to the model as an ordinary tool result, so the conversation continues instead of erroring.

### 🔐 API key storage

The API key valve — admin-wide and the per-user override — is encrypted before it reaches the database: Fernet, with the key derived from `WEBUI_SECRET_KEY` the same way OpenWebUI derives it.

| Situation | What happens |
|-----------|--------------|
| **Default OpenWebUI install, any version** | The pipe encrypts the key. OpenWebUI's own valve encryption is **off unless you set `ENABLE_VALVE_ENCRYPTION=true`** — without it, valves land in the `functions` table in plaintext |
| `ENABLE_VALVE_ENCRYPTION=true` (0.10.0+) | The pipe steps aside and lets OpenWebUI handle it — no double encryption. Keys encrypted before you flipped the flag stay readable |
| No `WEBUI_SECRET_KEY`, or `cryptography` unavailable | The key is stored in plaintext and keeps working. Without `WEBUI_SECRET_KEY`, code containers are also not reused between messages |
| Upgrading with a key already configured | Keeps working as-is. Plaintext values are read unchanged; no migration step |
| `WEBUI_SECRET_KEY` changed after the key was stored | The pipe reports that the key could not be decrypted and asks you to re-enter it, instead of failing with a confusing `401` |

### Toggle filters & companion filter

A toggle stays on in the chat until you switch it off.

| Component | Purpose |
|-----------|---------|
| **Effort** | Turns thinking on with the effort level chosen in the filter (default `medium`). Wins over `EFFORT` and OpenWebUI's Reasoning Effort |
| **Thinking Toggle** | Turns thinking on, with the effort from `EFFORT` or OpenWebUI's Reasoning Effort |
| **Web Search Toggle** | Turns on Anthropic web search. Forces a search when thinking is off and the model allows it, otherwise Claude decides. Only needed with `WEB_SEARCH` off, see [Setup by OpenWebUI version](#setup-by-openwebui-version) |
| **Code Execution Toggle** | Turns on Anthropic code execution. Only needed with `CODE_EXECUTION` off |
| **Files API Toggle** | Turns on Files API mode: attached files are uploaded to Anthropic and read there with code execution |
| **Fast Mode Toggle** | Turns on fast mode (Fable 5.2, Opus 5.5 / 5; ignored on other models) |
| **Companion Filter** | Only for Function Calling `Legacy`: switches off OpenWebUI's own web search / code interpreter so the Anthropic tools run instead. With `Native` the pipe handles the buttons itself |

---

## 📝 Recent pipe changes

This section is the changelog of the pipe, newest version first. There is no separate changelog file.

### `v0.12.0`
_For OpenWebUI 0.14.3; 0.13 keeps working._

**Security fixes. All versions before 0.12.0 are affected. Please update.**
- **Attached files:** the pipe only reads a file if the user may read it, by OpenWebUI's own rule (owner, admin, or shared with the user). Before, the pipe did not check this, so a user could get at the content of other users' files. A refused file is left out and the user is told.
- **Code execution containers:** a container is only reused by the user and API key it was started for, and for 29 days at most. Before, a copied chat could lead into the container of its original author, with the files in it. The pipe now signs the note about the container in the chat with `WEBUI_SECRET_KEY`. After the update, running chats start one new container. Without `WEBUI_SECRET_KEY`, every message starts a new one.

**New and changed**
- **Claude Opus 5.6 and Sonnet 5.6:** model data, prices, advisor pairs and refusal fallbacks. Both reject a request if the system prompt, the tools or older messages changed since a thinking block was signed; the pipe tells the API to drop such blocks instead. Neither accepts a forced tool: with the Web Search button on, Claude decides itself whether to search. With thinking off they run at effort `low`.
- **New valve `NEWEST_MODELS`** (off by default): one entry each for the newest Opus, Sonnet, Haiku and Fable. Icon, filters, access and position are set once and stay when a new model comes out. Behaviour and price change with the model behind the entry.
- **New toggle filter "Anthropic Effort"** ([file](anthropic_pipe_effort_toggle.py)): pick the effort level from the chat input. It turns thinking on.
- `THINKING_DISPLAY` has a new option `titles`: short titles of the thinking steps in the status line.
- Chats with an attached file keep their prompt cache from the second message on. OpenWebUI 0.14 removes its file list from the text it reports, so the pipe moved the list and the cached part changed.
- Open Terminal: commands may run as long as their own `wait` allows (300 s by default) instead of being cut after `TOOL_CALL_TIMEOUT`. Background commands on OpenWebUI 0.14 are reported once, not twice. `ask_user`, `delegate_task` and `run_program` have no pipe timeout.
- Tools: tool search knows the new builtin tools of OpenWebUI 0.14. Wrong arguments to a builtin tool return OpenWebUI's error text. A tool the admin switched off for a model can no longer be reached through the fallback.
- **Changed: Files API mode** (`USE_FILES_API` or the Files API toggle) uploads every attached file, not only those with "Use Full Document". The text of an uploaded file is no longer sent as well; Claude reads the file with code execution. The upload stays in its message on later turns.
- Files API mode: no more error 400 when OpenWebUI adds its skills list. A failed upload shows a notification.
- **Changed: the Web Search button** forces a search again when thinking is off (Opus 5, Sonnet 5, Haiku 5.5). With thinking on, and on models that reject a forced tool (Opus 5.5 / 5.6, Sonnet 5.5 / 5.6, Fable and Mythos 5.1 / 5.2), Claude decides itself.
- Several tool calls one after the other in one code execution script work. Before, the same request was repeated until `MAX_TOOL_CALLS`.
- Later turns keep a script whose calls finished one after the other, with its results. OpenWebUI dropped it from the history.
- After an update or restart the pipe loads the model data with the first message. Before, programmatic tool calling stayed off until somebody opened the model list.
- Fixed an error 400 ("tool_use ids were found without tool_result blocks") when Claude called a tool from code execution while a web search ran in the same answer.
- Sonnet 5.5 and Haiku 5.5 sometimes put all tool arguments under one extra `params` key. The pipe unwraps them, so the call no longer fails and costs another round.
- Audio and video attachments reach Claude as their stored transcript, or as a clear note if there is none.
- The pipe waits about 1, 2 and 4 seconds between its own retries when Anthropic is overloaded or the connection fails. Before, they followed each other without a pause.
- An unknown stop reason ends the answer and keeps its text. A retry after a broken stream keeps the text of earlier rounds.
- Files Claude makes in code execution show as file cards and images on the answer, in addition to the link in the code block (#62, reported by @ryudwig).
- A tool call without a result, or a result without its call (stopped or edited turn, history of another model), no longer blocks the chat with an error 400 (#57, reported by @bmc0923).
- **Changed: `anthropic_pipe.py` is now the small build**, about 65 % smaller than before and the same pipe. The version with comments is [`anthropic_pipe.full.py`](anthropic_pipe.full.py); `anthropic_pipe.min.py` is gone.
- `LEGACY_CHAT_MIGRATION` is skipped on OpenWebUI below 0.12.2, because older versions replace the whole chat when the pipe writes it back.

### `v0.11.7`
- **New valve `MODEL_FILTER`:** limits the model list the pipe shows. Comma-separated IDs or patterns (`*`, `?`, `[`), upper and lower case are the same; a leading `!` hides matches. Example: `!claude-*-4-*, !claude-opus-5` keeps every model except the 4.x generation and Opus 5. Applies to `ENABLED_MODELS` too; empty shows all models as before. A hidden model is gone from OpenWebUI as a whole: an old chat on it continues with another model without a notice (OpenWebUI 0.14.3), and the API answers "Model not found", until it is listed again.

### `v0.11.6`
_Includes the changes of v0.11.5, which was not released on its own._
- Files that OpenWebUI puts into the prompt whole are cached: those set to "Use Full Document" as before, and now also those under OpenWebUI's full-text threshold (Documents > Full Text Threshold). Before, they were sent again uncached on every turn.
- With "Always use full context" (Documents) on, each attached file goes out as its stored text in one cached block, instead of all its chunks uncached on every turn. PDFs stay text there; native PDF upload still needs "Use Full Document".
- A file keeps the form of its first turn (native PDF or text) for the whole chat. Before, switching `USE_PDF_NATIVE_UPLOAD` in the middle of a chat sent a "Use Full Document" PDF twice.

### `v0.11.4`
_For OpenWebUI 0.13.5; 0.13.3 keeps working._
- Open Terminal: the native bash and text editor tools work again on OpenWebUI 0.13.5, which renamed the ID of the attached terminal. Older versions are not affected.
- Retrieved file context (RAG) is recognised by what OpenWebUI reports, not by the wording of the template. OpenWebUI 0.13.5 changed its default template, and the cache then covered one message less. Custom templates are recognised too.
- Tool search: builtin and Open Terminal tools the pipe does not know yet stay loaded. The list of tools to exclude has new entries, such as `create_tool`, `generate_video`, `search_users` and `send_message`.

### `v0.11.3`
_Tested on OpenWebUI 0.13.3._
- Images a local tool returns as base64 data URIs reach the model. OpenWebUI moves them out of the tool result before the pipe sees it ("[image]" on 0.12 and 0.13, "Image file read successfully." on older versions), so Claude got the placeholder only. They now go into the tool result as image blocks; the chat shows them as before. A tool called from code execution (programmatic tool calling) keeps the text, the API takes no images there (#61, reported by @SPI-git-devel).
- LEGACY_CHAT_MIGRATION includes chats made through workspace models (Workspace > Models) whose base model is one of the pipe's models. OpenWebUI stores the workspace model's id on those messages, so the migration found 0 chats there. If a dry run already wrote `anthropic_pipe_legacy_migration_<id>.dryrun.json` to OpenWebUI's data directory, delete it to run it again (#60, reported by @MarshalX).

### `v0.11.2`
_Tested on OpenWebUI 0.13.3._
- WEB_SEARCH now means: Anthropic web search replaces OpenWebUI's search_web / fetch_url. While web_search / web_fetch go out, OpenWebUI's two tools are dropped from the request. New valve CODE_EXECUTION (on by default) does the same for the Code Interpreter button: it turns on Anthropic code execution instead of OpenWebUI's execute_code, and the pyodide note OpenWebUI appends to the system prompt for its tool is removed.
- The Web Search and Code Interpreter buttons work without the Companion Filter: the pipe reads them itself. The filter is only needed with function calling set to "legacy".
- The model's Builtin Tools switches apply: with Web Search off the model gets neither web_search nor web_fetch (even with WEB_SEARCH on or the web search toggle), with Code Interpreter off no code execution on request. Files API uploads and programmatic tool calling still turn code execution on, they need it.
- A chat started with another model can carry its calls to search_web or OpenWebUI's call_tool. Claude copied them, got "not available ... not configured" and answered without searching. A call to a replaced tool now gets "Use the 'web_search' tool instead" (only when that tool is in the request), a call_tool the request does not offer says to call tools by name.

### `v0.11.1`
_Tested on OpenWebUI 0.12.3 and 0.13.3. Needs `anthropic~=2.7`; OpenWebUI installs it when it loads the pipe._
- Claude Fable 5.2 and Mythos 5.2: model data, prices ($8 / $40 per MTok, fast mode $16 / $80) and fast mode, which needs no beta header there. Thinking cannot be switched off on them; with the thinking toggle off the pipe sends effort `low`, as on Opus 5.5.
- Advisor pairs follow Anthropic's current table: Fable 5.2 can advise every model, a Fable 5.2 chat model takes only Fable / Mythos 5.2, Opus 5.5 gets an advisor (the tool was skipped there before), and Sonnet 4.6 / 5 / 5.5, Haiku 5.5 and Opus 4.6 are selectable advisors. An invalid pair still falls back to the strongest valid advisor.
- New valve ENABLE_MESSAGE_THREADS (beta, off by default): inside a tool loop the pipe sends only the new tool results instead of the whole conversation on every request, so requests get smaller. Measured with about 25k tokens of context it is not faster, and after a web search the next request writes the search result to the cache again (an API-side miss, reported to Anthropic), so it stays off unless your loops are long and search-free. Anthropic holds the conversation in memory for up to an hour (not eligible for zero data retention). Not used together with compaction; any thread error falls back to full requests.
- OpenWebUI 0.13 puts the skill list, memories and attached knowledge after the user's message as hidden tool results. The pipe took that tool result for the user's message: retrieved file context (RAG) ended up inside the cached prefix, so every follow-up in a chat with files re-wrote the conversation instead of reading it from the prompt cache, and a newly attached full-context file was placed on the tool result. Both now go by the message the user wrote. OpenWebUI 0.12 behaves as before.
- OpenWebUI 0.13: Tool Call Labels show on the pipe's tool calls, and the label and approval fields OpenWebUI adds to tool schemas no longer reach the tool. Tool permission mode "Auto" is honoured: a tool runs unasked only when the model marks the call as needing no approval, otherwise the pipe asks.
- The chat migration from 0.11.0 (LEGACY_CHAT_MIGRATION) stopped with an error on OpenWebUI 0.12.4 and newer, which renamed a database call; neither the dry run nor `on` did anything there. It runs again; chatting was not affected.
- OpenWebUI 0.13.1 Tool Search: `call_tool` now takes a batch (`calls`: list of tool_name + params). The pipe only knew the single-call form, so every deferred tool failed with "call_tool requires tool_name and params". The calls run in order; each shows as its own tool with its own result and card, as in OpenWebUI's own loop, while the API gets one call with one combined result, so the replay and the prompt cache are unchanged. OpenWebUI 0.13.0 and older keep the single-call form.
- Tool Rich UI (HTML cards such as a weather widget) shows again in chats with output items: the embeds and files a tool returns now sit on its result item, as OpenWebUI's own connections store them. Since 0.11.0 they were dropped there.
- OpenWebUI Tool Search: the call shows as the tool it ran (e.g. get_weather) instead of a hidden call_tool, like OpenWebUI's own loop; the replay still sends the API's call_tool.
- Tool calls carry started_at / ended_at / duration. OpenWebUI's Stop handling uses them to tell "outcome unknown" from "not executed", its analytics show the time.
- Without the token display (SHOW_TOKEN_COUNT `Off`) a turn ends without the "✅ Response Complete" line, like OpenWebUI's own connections. OpenWebUI's own finished statuses (e.g. retrieved sources), notices and a web search's source list stay visible.
- Number valves show as sliders on OpenWebUI 0.12.5+ (thinking budget, max uses, retries).
- Cache diagnostics goes out without its beta header (generally available). Requirement raised to `anthropic~=2.7`; OpenWebUI installs it when it loads the pipe.

### `v0.11.0`
_Streaming as output items needs OpenWebUI 0.12.2; older versions keep the text path._
- Answers stream as OpenWebUI output items, the way OpenWebUI's own OpenAI and Ollama connections do: thinking as reasoning, text as a message, every tool call (local tools, web search, web fetch, code execution, tool search, advisor) as a function call with its result. OpenWebUI renders them natively, writes the chat once at the end and serves reloads and reconnects from its own copy. The exact Anthropic blocks (thinking signatures, encrypted search results) ride in `reasoning_details` and `provider_function`, so the next turn sends the API byte for byte what it saw and the prompt cache holds across thinking, tools and server tools.
- The tool loop builds its next request from the same items the next turn replays, so the two cannot drift apart (the cause of #58 and of the `caller` cache break fixed in 0.10.3).
- Every tool call has an output before the stream ends, an error if the run failed, so OpenWebUI never runs one of the pipe's calls itself. When the user stops an answer, OpenWebUI marks open calls incomplete and the next turn leaves them out.
- Chats written before 0.11 convert once to output items: valve LEGACY_CHAT_MIGRATION, default `dry-run` (counts and writes a report to OpenWebUI's data directory), `on` converts. A turn is converted only if the API gets the same messages afterwards; turns that still carried the cache-diagnostics block or two adjacent text blocks miss the prompt cache once. The `<details>` parser moved to its own module and goes away in a later release.
- In item mode the 5-second `replace` throttle and the 2-second resync from 0.10.3 are gone: OpenWebUI stores and resyncs items itself.
- A response that is retried (stream cut off, overloaded API) replaces what the failed attempt had shown instead of being appended to it.

### `v0.10.3`
- Streaming no longer rewrites the chat in the database on every delta. OpenWebUI stores each `replace` and `message` event by rewriting the whole chat row, so a long answer wrote a long chat hundreds of times per turn and Postgres grew until it ran out of space. Text deltas now go out as `chat:message:delta` and thinking, tool-input, code-preview and compaction re-renders as `chat:message` (both shown, not stored); the stored copy follows at most every 5 seconds and at every block end. A thinking answer went from 111 stored events to 8 (#59, reported by @icsy7867).
- Reloading the page, reopening the tab, a dropped connection or a phone that put the browser in the background mid-stream: the answer is whole again within 2 seconds and keeps streaming. OpenWebUI's frontend only appends deltas, so a reloaded or reconnected page missed everything in between; every 2 s a delta now goes out as the full content instead. Tested in the browser for reload, tab close, offline, 10 s / 60 s freeze, stop, and reload during thinking.
- Follow-ups no longer fail with "tool_use ids were found without tool_result blocks immediately after" when a local tool round was followed by thinking or a server tool such as web search. Replay used to end a tool round only at text and folded two rounds into one assistant message; it now ends the round at any content. A server tool the model called in the same response as a client tool stays with it (marked since v0.9.39). Chats replayed with the old structure get one prompt-cache miss (#58, reported by @yinccc999).
- A web search in the same turn as a local tool no longer breaks the prompt cache on the next message: the tool loop sent the result's `caller: direct` field, replay rebuilt the block without it. `direct` callers are now dropped from every block, as they already were on tool_use.
- Fast mode is no longer offered on Opus 4.8: Anthropic removes it on 2026-11-30, after which speed "fast" on claude-opus-4-8 returns an error. Opus 5.5 and Opus 5 keep it. The fast toggle filter's description now names those two.
- Native PDF upload takes PDFs up to 64 MB on the Claude API (was 25 MB), following the request limit raised from 32 to 128 MB. A custom ANTHROPIC_BASE_URL keeps 25 MB. The size is checked before the file is read.

### `v0.10.2`
- Logs carry no chat content or personal data at any level, DEBUG included. The `[PAYLOAD]` line replaces every string in `messages`, `system` and `metadata` with its length and a salted hash (`‹33c#8cf3e5f8›`); type, role, ids, tool names and `cache_control` stay readable, so prompt-cache drift is still traceable. Before, the system prompt (memories, user name, location) went out in full and message text clipped to 20 characters
- Also gone from the logs: stream event bodies, tool arguments and results, web/tool search queries, bash commands, code execution / web search / advisor results, citations, file names (now file ids), extracted memories, refusal explanations, task responses (titles, tags), the CACHE-DIFF message dumps, and the API key in the DEBUG Valves dump
- The `anthropic` SDK logger is capped at INFO: under `GLOBAL_LOG_LEVEL=DEBUG` it logged every request body in full. OpenWebUI's own DEBUG logs still contain chat content; keep `GLOBAL_LOG_LEVEL` at INFO or above in production

### `v0.10.1`
- OpenWebUI Tool Search with `ENABLE_TOOL_SEARCH` on: Claude's native tool search wins, and the `call_tool` dispatcher OpenWebUI 0.12.3 added is dropped along with `search_tools`. Before, `call_tool` reached the model pointing at a missing `search_tools`, and calling it ended the turn with its arguments shown as message text
- `ENABLE_TOOL_SEARCH` off: OpenWebUI's Tool Search now runs as OpenWebUI designed it (manifest, `search_tools`, `call_tool`, which the pipe resolves in its own tool loop) instead of being replaced by Claude's tool search anyway. Both off: no tool search

### `v0.10.0`
- API version `2026-10-21` and anthropic SDK 2.x (requirement `anthropic~=2.0`; OpenWebUI upgrades it when it loads the pipe)
- `temperature` / `top_p` / `top_k` from model params are no longer sent. `2026-10-21` rejects them on every model, and with SDK 1.9+ they already failed with a `TypeError` on Haiku 4.5, Sonnet 4.5 and Opus 4.5
- SDK 2.x authenticates with `Authorization: Bearer`. A custom `ANTHROPIC_BASE_URL` (proxy, gateway) also gets the key as `x-api-key`, so gateways that read only that header keep working
- Fast mode on Opus 5.5 is GA and goes out without the beta header; Opus 5 and Opus 4.8 keep it
- `/v1/models`: `server_tools` gates the web search and code execution tools per model, `thinking.types` picks how a thinking-on-by-default model is switched off (`disabled` or `between_tools`)
- Web fetch switched off for the organization in the Claude Console: the turn retries once without the tool and shows a warning instead of failing with a 400

### `v0.9.39`
- Prompt cache kept across tool calls: the tool loop now sends a tool result in the same form the next turn replays it (JSON compacted, plain text unquoted). Before, every turn after a tool call lost the cache from the first tool result on
- Prompt cache kept for tool calls with two or more arguments (e.g. tool search's `query` + `limit`): replay no longer re-sorts the model's `input` keys, which the API renders into the prompt (cache diagnostics: `messages_changed`)
- A server tool the model calls right after a client tool in the same response (e.g. `bash` after `view_knowledge_file`) stays in that assistant message on replay instead of moving into the next one
- Tool search: the system hint now names the deferred tools (sorted, changes only with the tool set). Without the names the model answered "use the weather tool" with web search instead of searching for the deferred tool
- Open Terminal plus code execution in one request: a system hint tells the model that only the terminal tools reach the user's terminal. Asked to run a command in the terminal, it used Anthropic's isolated code execution sandbox instead
- `CACHE-DIFF` debug log no longer reports block key-order differences as breaks (the API ignores them; only tool `input` order counts). The `[PAYLOAD]` log line lists deferred tools

### `v0.9.38`
- Estimated USD cost per turn (new `SHOW_COST` user valve, contributed by Willian-Zhang in #49): `cost_usd` plus a per-component `cost_breakdown_usd` in the message usage (message info tooltip, persisted for analytics) and appended to the `SHOW_TOKEN_COUNT` status line. Prices come from a built-in list-price table (verified 2026-10-13); admins patch it via the `MODEL_PRICING_OVERRIDES` valve (JSON, USD per MTok)
- The estimate follows the bill: cache writes split 5m/1h, fast mode, Haiku 5.5's prompt-length tier and US data residency priced per API call from the response usage, web searches at $10 per 1,000

### `v0.9.37`
- Removed the beta headers of features Anthropic made generally available (effort, code execution 20250825, web fetch 20250910, tool search / programmatic tool calling, prompt caching); verified live without them
- Removed context editing (`CONTEXT_EDITING_*` user valves): off by default, and it invalidated the prompt cache whenever it cleared. Compaction stays

### `v0.9.36`
- OpenWebUI < 0.10 only: the auto-switch to native function calling is back, gated on the running version. From 0.10 on an unset `function_calling` already means native, so the pipe no longer rewrites model rows there or overrides an explicit "legacy"

### `v0.9.35`
- Removed the native-function-calling auto-switch for OpenWebUI 0.12, where it rewrote every model row without the param, showed a "re-run your query" toast and overrode "legacy" (restored for < 0.10 in v0.9.36)
- `web_search` enforcement (`tool_choice`) no longer depends on any beta header being sent; with caching and all betas off it was silently skipped
- Dead code removed (unused helpers, SDK < 0.121 shims, fallback emitters); payload/task JSON dumps only serialize at DEBUG; per-tool log lines moved to DEBUG

### `v0.9.34`
- OpenWebUI 0.12 Tool Search: tools OpenWebUI holds back are sent with native `defer_loading` (Claude's tool search); OpenWebUI's `search_tools` and its `<available_tools>` manifest are dropped
- Tool approval uses OpenWebUI 0.12's native Tool Permissions dialog (`tool_call` in the confirmation event). Only an explicit allow approves; a timed-out or closed dialog no longer counts as approval
- Private tool helpers (names starting with `_`) stored in a tool's specs are no longer sent to the model
- Removed the dead skill-id resolution; skill tools come from OpenWebUI, gated by the model's Builtin Tools > Skills switch

### `v0.9.33`
- Fast mode falls back to standard speed on a `429`. Fast requests are sent without SDK retries; when fast mode is rate-limited (or not enabled for your organization: fast mode is a research preview, limit `0`), the turn is retried at standard speed and a warning notification says so, instead of failing with "Rate limit exceeded" after several backoffs. The fallback costs one prompt-cache miss, since fast and standard requests share no cached prefix

### `v0.9.32`
- Fixed the per-message **Fast Mode Toggle** not sending the `fast-mode-2026-02-01` beta header when the admin valve `ENABLE_FAST_MODE` is off (#52)
- Fixed the Opus-5.5 advisor skip and the executor→advisor fallback lookup missing dated model ids. Endpoints that serve dated aliases (e.g. `claude-opus-5-5-20260215` from Azure/custom proxies) slipped past the literal `claude-opus-5-5` check, which re-enabled the advisor tool on an executor that has no valid pair and 400'd the request. Both paths now normalize the id (strip the `-YYYYMMDD` suffix) through the same helper `get_model_info` uses

### `v0.9.31`
- Added **Claude Sonnet 5.5** (`claude-sonnet-5-5`): 1M context, 128k output, adaptive thinking on by default, full effort ladder including `max`
- Sonnet 5.5 rejects `thinking: {"type": "disabled"}`. The Thinking Toggle / `ENABLE_THINKING=off` now sends its lowest setting there, `thinking: {"type": "between_tools"}`: no up-front thinking, while the notes between tool calls still arrive as thinking blocks. Like the Opus 5 disable, it is capped at effort `high`
- Sonnet 5.5 rejects forced `tool_choice` (`tool` / `any`); it is degraded to `auto`, as on Opus 5.5 / Fable 5.1
- Added **Claude Haiku 5.5** (`claude-haiku-5-5`): 1M context, 128k output, adaptive thinking on by default, full effort ladder including `max`. Thinking off sends `thinking: {"type": "disabled"}` (capped at effort `high`); forced `tool_choice` keeps working
- Haiku 5.5 has no server-side refusal fallback, and a pinned fallback model returns a 400, so `REFUSAL_FALLBACK` is skipped for it
- Advisor pairs for Sonnet 5.5 and Haiku 5.5 executors; Opus 5.5 is now selectable as `ADVISOR_MODEL`
- `MEMORY_REVIEW_MODEL` now defaults to Haiku 5.5, at about a tenth of Haiku 4.5's price. Sonnet 5.5 is selectable there as well, and as a `REFUSAL_FALLBACK` target
- The `drop_block` retry for changed prompt prefixes is skipped for `between_tools` requests, which accept no other thinking field

### `v0.9.30`
- Added **Claude Opus 5.5** (`claude-opus-5-5`): 1M context, 128k output, always-on adaptive thinking, full effort ladder including `max`, fast mode
- Opus 5.5 rejects `thinking: {"type": "disabled"}`: the Thinking Toggle / `ENABLE_THINKING=off` lowers effort to `low` there instead of disabling thinking
- Opus 5.5 rejects forced `tool_choice` (`tool` / `any`); it is degraded to `auto`, as on Fable 5.1
- `thinking.block_binding` `"drop_block"` is no longer sent up front. On accounts created before 2026-08-31 it opted every request in to the prefix check and dropped thinking blocks the model could otherwise still read. Newer accounts get a 400 for a changed prefix instead; the pipe retries that request once with `drop_block`, so the turn still goes through
- `THINKING_DISPLAY="updates"` also covers Opus 5.5, where the notes between tool calls arrive as thinking blocks and stay empty at `omitted`. Its beta header is sent whenever `updates` is used
- Opus 5.5 is not a valid advisor executor yet: the advisor tool is skipped on that model instead of failing the request

### `v0.9.29`
- Added **Claude Fable 5.1 / Mythos 5.1**: 128k output, 1M context, adaptive thinking, compaction, structured outputs, and selectable as advisor models
- Forced `tool_choice` (`tool` / `any`) is no longer sent to models that reject it: Fable 5.1 and Mythos 5.1 return a 400 for forced tool use, so web-search enforcement and a forced `tool_choice` from the request body degrade to `auto` on them (logged)
- Thinking blocks replayed to Fable 5.1 are bound to the request prefix (system, tools, earlier messages). OpenWebUI changes that prefix between turns (memory/RAG appendix, tool toggles, context compaction summary); the pipe now handles a prefix mismatch instead of surfacing a 400
- `THINKING_DISPLAY` accepts `updates` (beta): reasoning stays hidden, the one-line progress updates Fable 5 / 5.1 write before a tool call are shown as thinking text
- `ENABLE_COMPACTION` steps aside when OpenWebUI's own Context Compaction (`0.11.3+`) has already summarized the chat, so the two never run on the same conversation

### `v0.9.28`
- Fixed every tool being deferred for tool search regardless of the exclude list: the `TOOL_SEARCH_EXCLUDE_TOOLS` default shipped as one comma-separated blob inside a one-element list, so nothing ever matched. Server tools and even `tool_search` itself were deferred, which proxies without deferred loading (litellm, Bedrock) answered with a 400 (#44, reported by @icsy7867)
- `TOOL_SEARCH_EXCLUDE_TOOLS` is now a multiselect with a real list default; comma-separated and legacy blob values still load
- Raised the `max_tokens` fallback for unrecognised model ids from 4096 to 64000. Proxies that rename models (`us.anthropic.claude-sonnet-5-v1:0`) missed the lookup table and truncated long answers (#43, reported by @icsy7867)
- The truncation notice now names the actual output limit instead of suggesting a full context window
- Fixed a truncated answer being retried up to `MAX_RETRIES` times: `stop_reason: "max_tokens"` fell through to the truncated-stream retry, and each attempt was billed
- Non-streaming requests that carry their own `tools` now return a real OpenAI `tool_calls` array with `finish_reason: "tool_calls"` instead of the arguments serialized into `message.content` (#35, reported by @kdo-jl)
- Tools passed in `body.tools` are no longer deferred for tool search; the caller runs them itself (#35)
- Added a **Fast Mode Toggle** filter (`anthropic_pipe_fast_toggle.py`) for per-message fast requests, next to the admin valve. It is ignored on models without fast mode (#50, requested by @Willian-Zhang)

### `v0.9.27`
- Fixed a follow-up request failing with `tool use found without a corresponding tool_result block` after a turn with several Anthropic-hosted code-execution calls. The stored carriers interleave once server tools run in quick succession, and replaying them in document order separated a `server_tool_use` from its result. Results are now pulled forward so the pair stays adjacent (#40, by @JaWoDigiB)
- Fixed error notices and the File Content collapsible being swallowed into the preceding paragraph: code-execution / text-editor errors and safety refusals now go through the same own-line guarantee as every other rendered block (#46, by @Willian-Zhang)
- Fixed model display names being lost while the model list is served from cache — the cached entries were built without the stored display name, so the picker fell back to raw ids (`claude-opus-5` instead of `Claude Opus 5`) for the whole cache TTL (#47, reported by @clang13)
- Fixed an empty `SKILLS` valve triggering the code-execution notification: OpenWebUI stores an empty array valve as `""`, which round-trips back as `[""]`, and that is truthy. Blank entries are now dropped (#48, reported by @clang13)

### `v0.9.26`
- Added **human-in-the-loop tool approval** (OpenWebUI `0.11.1`). OpenWebUI enforces its gate inside its own tool loop, which a manifold never enters — so the setting silently did nothing here. Now, with approval set to `ask`, every client, built-in and Open Terminal tool call waits for an explicit allow/deny, and a denial goes back to the model as a normal tool result so the turn continues instead of erroring
- Fixed a client tool failing outright when the model sends an argument its schema does not declare (observed: `{"params": "{}"}` for a parameterless tool, streamed by the API itself). Undeclared keys are dropped before the call, matching what OpenWebUI does in its own tool loop
- `HIDE_BLOCKS` is now a **multiselect** instead of a comma-separated string; existing string values still load
- Fixed `HIDE_BLOCKS` never hiding code execution: the collapsible ignored the valve entirely, and the bash / text editor variants were not recognised as the same block
- Fixed `total_tokens` double-counting cache traffic — now `input + output`, matching OpenWebUI's own usage contract. Cache reads and writes stay in their own two fields
- Added `ask_user` (OpenWebUI `0.11.1`) to the tool-search exclude list

### `v0.9.25`
- The Anthropic API key (admin valve and per-user override) is stored **encrypted** — Fernet, key derived from `WEBUI_SECRET_KEY`. OpenWebUI's own valve encryption is opt-in (`ENABLE_VALVE_ENCRYPTION`, default off), so on a default install this is what keeps the key out of the database in plaintext. Where that flag is on, the pipe defers to OpenWebUI instead of encrypting twice. Existing plaintext keys keep working, no migration needed
- Debug logs start with the detected OpenWebUI version and no longer contain the API key in plaintext
- Added `MODEL_CACHE_TTL_MINUTES` (default `1440`, `0` disables caching): controls how long the discovered model list is cached. The 24h TTL used to be hardcoded, so a newly released Claude model could not be picked up without restarting OpenWebUI
- Fixed the model cache surviving a connection change — the cached list is fingerprinted against API key, base URL, workspace ID and `ENABLED_MODELS`. Repointing the pipe at a different endpoint used to keep serving the old endpoint's models for up to 24 hours
- A failed model refresh no longer falls back to a cache fetched with different connection settings

### `v0.9.24`
- Fixed the context-window reading OpenWebUI uses for auto-compaction: `prompt_tokens` / `completion_tokens` now carry the last call's full input (uncached + cache writes + cache reads). `input_tokens` / `output_tokens` stay cumulative and uncached-only, so cost and the analytics page are unchanged. Under caching the old numbers understated occupancy badly and compaction fired far too late or never
- Sub-agent runs (OpenWebUI 0.11) return plain prose: no collapsibles, replay carriers, token footer, or metadata markers — their text is pasted into the parent agent's context, where all of that is pure token cost
- Task models (title, tags, follow-ups, queries, image prompts, autocomplete, memory review) pin their response shape with structured outputs
- Added the OpenWebUI 0.11 builtin tools to the tool-search exclude list: `notify`, `timer`, `delegate_task`, `list_chat_files`, `grep_chat_files`, `query_chat_files`
- Fixed sampling params being sent to adaptive-thinking models on endpoints without capability metadata (Azure/proxies, manual `ENABLED_MODELS`), which the API answered with a 400 (#36, reported by @attilaolah)
- Corrected stale static model limits: Opus 4.6/4.7/4.8 and Sonnet 4.6 serve 128k output, Sonnet 4.5 serves a 1M window, and the 1M window no longer needs a beta header
- Requires `anthropic>=0.121.0`

### `v0.9.23`
- Added **Claude Opus 5** (`claude-opus-5`): 1M context, 128k output, thinking on by default, full effort ladder incl. `max`, fast mode (#45, by @AliD101v)
- Thinking Toggle now works on thinking-on-by-default models: turning it off sends `thinking: {"type": "disabled"}` and clamps effort to `high`
- Added `REFUSAL_FALLBACK` valve: retry a safety-refused request server-side, on Anthropic's per-category recommendation or a pinned model
- Removed Fast Mode for Opus 4.7 (2026-07-24): `speed: "fast"` now errors there
- Fixed a prompt-cache killer: user tools are appended name-sorted, so OpenWebUI's shifting tool order no longer rebuilds the whole cache

### `v0.9.22`
- Compatibility with OpenWebUI's `ENABLE_MEMORY_BACKGROUND_REVIEW`: task requests forward their system prompt again
- Added `MEMORY_REVIEW_MODEL` valve to run background memory review on a cheap model (default Haiku)
- Task requests are stripped to plain prose: no collapsibles, cache diagnostics, replay carriers, or inline markers
- `HIDE_BLOCKS` moved from admin Valves to UserValves

### `v0.9.21`
- Added `HIDE_BLOCKS` valve to hide individual collapsibles: `web_search`, `web_fetch`, `tool_search`, `advisor`, `code_execution`, `compaction`
- Added `CACHE_TTL_FOR_TOOLS_AND_SYSTEM_PROMT` valve to cache system prompt and tools array for an hour separately
- Compatibility with the new OpenWebUI memory format so the cache stays stable
- Added cached-% and multi-call count to the token display
- Fixed markdown breaking at text `content_block` boundaries

### `v0.9.20`
- Fixed an "API key is invalid" error when using the `ANTHROPIC_API_KEY` valve

### `v0.9.19`
- Removed static `ANTHROPIC_BUILTIN_TOOL_NAMES` in favor of a default `TOOL_SEARCH_EXCLUDE_TOOLS` covering all OpenWebUI internal tools
- Fixed Open Terminal tool calls and `read_file` bugs; experimental bash and text_editor support now works
- Fixed token explosion on requests containing images and binary files from older `read_file` calls

### `v0.9.18`
- Client tool results with base64 image data are converted into Anthropic image blocks instead of raw base64 text
- Uses OpenWebUI's native image compression user settings
- Added **Claude Sonnet 5** (`claude-sonnet-5`): 1M context, 128k output, adaptive thinking on by default
- Experimental Claude on AWS support via `ANTHROPIC_WORKSPACE_ID`
- Added `ENABLED_MODELS` valve + date-suffix normalization + static model fallback for endpoints without `/v1/models`
- Reads the `ANTHROPIC_API_KEY` environment variable
- Fixed file downloads from the code execution container via the Files API

### `v0.9.17`
- Added Fable and Mythos as advisor models
- Advisor model is dynamically adjusted to the next best model if incompatible

### `v0.9.16`
- Added Claude Fable and Mythos 5 alongside new stop_reasons and refusals

### `v0.9.15`
- Fixed Newline after Citations
- Fixed Tool calling error when tools payload changes while old tool results are still present in previous answers
- Fixed Stop Handling
- Fixed Status Emitting for Tool Search and Advisor

### `v0.9.14`
- Added Claude Opus 4.8
- Promt caching bugfixes when using native PDF Upload and Images

### `v0.9.13`
- Token counting is now Claude-Code-style: `total_tokens` only counts NEW tokens (uncached input + cache_creation + output) instead of all tokens
- Added `ENABLE_CACHE_DIAGNOSTICS` valve for debug purposes

### `v0.9.12`
- Refactored the pipe into modular source files under `src/anthropic_pipe/`.
- Extracted request payload creation into `request_payload.py` for cache/debug work.
- Split streaming content-block handling into per-content modules and added a build step that compiles/minifies the OpenWebUI single-file artifact before deploy.
- Fixed Anthropic API Skills container payload shape and added clearer Files API / code execution guidance.

### `v0.9.11`
- Added async handling for Open Terminal `run_command` ↔ Anthropic `bash` tool bridging
- Added all Anthropic server tools to the hardcoded tool-search excludes so they never get deferred

### `v0.9.10`
- Added an experimental path for Anthropic's native `bash_20250124` tool via Open Terminal (`ENABLE_BASH_TOOL`)
- Added an experimental path for Anthropic's native `text_editor_20250728` / `str_replace_based_edit_tool` via Open Terminal (`ENABLE_TEXT_EDITOR_TOOL`)

### `v0.9.9`
- Fixed tool-search block reconstruction so results render as a collapsible instead of a status message
- Added experimental Advisor tool support (beta `advisor-tool-2026-03-01`) with `ENABLE_ADVISOR_TOOL`, `ADVISOR_MODEL`, `ADVISOR_MAX_USES`, and `ADVISOR_CACHING`

### `v0.9.8`
- Complete overhaul of how message blocks are recreated for a new turn to align with Anthropic cache restrictions
- Cache should now stay intact on new turns even when using **RAG**, **image/PDF upload**, **memory**, **tools**, and similar flows
- Group tool / thinking output into **one** collapsible UI block

### `v0.9.7`
- Preserve thinking signatures across turns for better replay continuity and cache behavior

### `v0.9.6`
- Updated for Open WebUI `0.9.0+` async APIs

### `v0.9.5`
- Added **Claude Opus 4.7** and the new **`xhigh`** effort level

### `v0.9.4`
- Add cache statistics to token-count output

### `v0.9.3`
- Moved **Compaction** and **Context Editing** into **UserValves**
- Upgraded token display to **`Off / On / With Cache`**

### `v0.9.2`
- Add compaction and client-side pre-trim before request submission

### `v0.9.1`
- Return the full final message and persist stream content through `message` delta behavior to avoid empty saved messages

### `v0.9.0`
- Fetch model capabilities directly from Anthropic's Models API
- Add support for `thinking.display: "omitted"`
- Fix usage handling when analytics/token capabilities differ between models

<details>
<summary><b>Older 0.8.x milestones</b></summary>

### `v0.8.12`
- API tool passthrough for external function calling
- Add `ANTHROPIC_BASE_URL`
- Fix OpenTerminal tools and tool-result grouping

### `v0.8.11`
- Add `CACHE_TTL`
- Add proper stream completion event in final phase
- Fix programmatic tool calling and OpenWebUI 0.8.11 grouping behavior

### `v0.8.10`
- Rich UI tool results (`HTMLResponse`, embeds, files)
- OpenWebUI Skills support

### `v0.8.9`
- Request / tool timeouts
- Optional per-user API key override
- Remove separate 1M-context valve now that extended context is model/capability driven

### `v0.8.8`
- Interleaved thinking + tool-call fixes
- Stream code/tool input into live collapsible blocks
- Surface tool-call errors correctly instead of spinning forever

### `v0.8.7`
- Native OpenWebUI `code_interpreter` details format for code execution
- Removed redundant code-exec status events

### `v0.8.0`
- Major streaming refactor to Anthropic SDK message accumulation
- Web fetch
- programmatic tool calling
- unified code execution display
- `web_search_20260209` support

</details>

---

## 🛠️ Development

You only need Python 3.11+ to build — the build and minify scripts use the standard library only. The Anthropic SDK is a runtime dependency of the pipe inside OpenWebUI, not of the build.

### Repo layout

| Path | Role |
|------|------|
| `src/anthropic_pipe/` | Maintainable sources — **edit here** |
| `helpers/build_anthropic_pipe.py` | Compiles the sources into the single-file artifact |
| `helpers/minify_pipe.py` | Makes the small install file: no comments or annotations, short local names (needs [uv](https://docs.astral.sh/uv/)) |
| `helpers/test_model_cache.py` | Self-check for model-list caching and invalidation (`python helpers/test_model_cache.py`) |
| `helpers/test_valve_encryption.py` | Self-check for API key encryption at rest (`python helpers/test_valve_encryption.py`) |
| `helpers/test_advisor_pairing.py` | Self-check for which advisor models each chat model accepts (`python helpers/test_advisor_pairing.py`) |
| `helpers/test_fast_mode_header.py` | Self-check for when the fast mode header is sent (`python helpers/test_fast_mode_header.py`) |
| `anthropic_pipe.py` | **Generated** small single-file pipe (this is what you install) |
| `anthropic_pipe.full.py` | **Generated** same pipe with comments and full names, for reading and debugging |
| `anthropic_pipe_*_toggle.py`, `anthropic_manifold_companion_filter.py` | Standalone filters, edited directly |

Inside `src/anthropic_pipe/`, `request/` holds everything that converges on the request payload, `response/` has one module per Anthropic `content_block` family plus rendering helpers, `shared/` holds model discovery and OpenWebUI task handling, and `pipe_template.py` carries the pipe frontmatter (title, version, requirements) and the class skeleton.

### Build

```bash
# compiles src/ into anthropic_pipe.full.py and the small anthropic_pipe.py
python helpers/build_anthropic_pipe.py
```

The build writes both files together, so they never differ. The small file is still plain Python, not packed or encoded, so you can read what you install. Error traces from it show short local names; install `anthropic_pipe.full.py` under the same function ID if you need the full ones.

Do **not** hand-edit the `# BEGIN/END GENERATED SECTION` blocks in `anthropic_pipe.full.py` — the next build overwrites them. If the artifact and the template ever drift apart, pull the artifact back in with `python helpers/build_anthropic_pipe.py --refresh-template`.

Version bumps and changelog entries go into the module docstring of `src/anthropic_pipe/pipe_template.py`, then get mirrored into this README.

See [`AGENTS.md`](AGENTS.md) for architecture anchors, invariants, and common failure patterns.

---

## 🤝 Contributing

Bug reports and feature requests are welcome. If something breaks, opens twice, or starts philosophizing in HTML, please [open an issue](https://github.com/Podden/openwebui_anthropic_api_manifold_pipe/issues).

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built for [Open WebUI](https://github.com/open-webui/open-webui)
- Powered by [Anthropic Claude](https://www.anthropic.com/)
- Based on earlier work by Balaxxe and nbellochi
