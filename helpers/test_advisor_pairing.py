"""Self-check for the advisor tool's executor-pair guard under dated model ids.

Anthropic accepts only certain executor/advisor pairs and answers any other with a
400, so the pipe replaces an invalid advisor with the strongest valid one. Azure/custom
proxies hand us dated ids like ``claude-opus-5-5-20260215``; looked up as they are, they
miss the pair table and end up with the wrong advisor. The lookup must normalize the id
exactly like ``get_model_info`` does.

Runs without OpenWebUI and without network access, against the real ``Pipe`` class of
the built ``anthropic_pipe.py``.

Usage:
    python helpers/test_advisor_pairing.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Load the built pipe itself: it brings every helper along, wherever a refactoring
# moves it. After editing src/, rebuild before running this check.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.modules["open_webui"] = None  # same result where OpenWebUI is installed
import anthropic_pipe  # noqa: E402

Pipe = anthropic_pipe.Pipe


def _advisor_tool(model_name: str, advisor_model: str = "claude-opus-5"):
    pipe = Pipe()
    tools, _ = pipe._convert_tools_to_claude_format(
        __tools__={},
        body={},
        actual_model_name=model_name,
        __user__={
            "valves": Pipe.UserValves(ENABLE_ADVISOR_TOOL=True, ADVISOR_MODEL=advisor_model)
        },
        __metadata__={},
    )
    return next((t for t in tools if t.get("name") == "advisor"), None)


def check(desc: str, cond: bool):
    print(f"{'PASS' if cond else 'FAIL'}: {desc}")
    if not cond:
        check.failed = True


check.failed = False

# 1. Normalizer strips a trailing -YYYYMMDD suffix, leaves other ids untouched.
check(
    "_normalize_model_name strips dated suffix",
    Pipe._normalize_model_name("claude-opus-5-5-20260215") == "claude-opus-5-5",
)
check(
    "_normalize_model_name leaves undated id untouched",
    Pipe._normalize_model_name("claude-opus-5-5") == "claude-opus-5-5",
)



def check_pair(executor: str, configured: str, expected: str):
    tool = _advisor_tool(executor, advisor_model=configured)
    got = tool and tool.get("model")
    check(f"{executor} with {configured} -> {expected} (got {got})", got == expected)


# 2. Opus 5.5 rejects Opus 4.8 as advisor, dated or not. An id missing from the table
#    would get claude-opus-5 instead.
check_pair("claude-opus-5-5-20260215", "claude-opus-4-8", "claude-opus-5-5")
check_pair("claude-opus-5-5", "claude-opus-4-8", "claude-opus-5-5")

# 3. A valid pair stays as configured, also for a dated id.
check_pair("claude-fable-5-20260101", "claude-opus-5-6", "claude-opus-5-6")

# 4. Fable 5.2 pairs only with Fable / Mythos 5.2.
check_pair("claude-fable-5-2-20260101", "claude-opus-5", "claude-fable-5-2")

if check.failed:
    print("\nFAILURES above")
    sys.exit(1)
print("\nAll advisor-pairing checks passed")
