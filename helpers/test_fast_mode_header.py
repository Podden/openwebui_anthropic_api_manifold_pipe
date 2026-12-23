"""Self-check regression test for the Fast Mode beta-header bug.

``create_request_payload`` sets ``payload["speed"] = "fast"`` whenever fast
mode is requested either via the admin valve (``ENABLE_FAST_MODE``) OR the
per-message toggle (``__metadata__["anthropic_fast"]``), gated on the model
supporting it. The ``anthropic-beta`` header must follow that same decision
(``fast-mode-2026-02-01``). The bug being guarded here: the beta header was
previously gated on the valve alone, so a per-message toggle set
``payload["speed"] = "fast"`` without sending the beta header the API needs
to honour it.

Runs without OpenWebUI and without network access: ``create_request_payload``
of the built ``anthropic_pipe.py`` is called with the real ``Pipe`` and its default
valves; only the model's fast-mode capabilities are faked.

Usage:
    python helpers/test_fast_mode_header.py
"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, Optional

# Load the built pipe itself: it brings every helper along, wherever a refactoring
# moves it. After editing src/, rebuild before running this check.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.modules["open_webui"] = None  # same result where OpenWebUI is installed
import anthropic_pipe  # noqa: E402


async def _noop_event_emitter(event: Dict[str, Any]) -> None:
    """Async no-op standing in for OpenWebUI's __event_emitter__."""


def build_pipe(
    module,
    *,
    enable_fast_mode_valve: bool,
    supports_fast_mode: bool,
    fast_mode_beta: bool = True,
):
    pipe = module.Pipe()
    pipe.valves = module.Pipe.Valves(
        ANTHROPIC_API_KEY="sk-admin-key", ENABLE_FAST_MODE=enable_fast_mode_valve
    )
    real_info = pipe.get_model_info
    pipe.get_model_info = lambda model_name: {
        **real_info(model_name),
        "supports_fast_mode": supports_fast_mode,
        # True for the research-preview models (Opus 5, Opus 4.8); Opus 5.5 is GA.
        "fast_mode_beta": fast_mode_beta,
    }
    return pipe


async def _call(
    module,
    pipe,
    *,
    anthropic_fast_metadata: Optional[bool] = None,
):
    body = {"model": "anthropic/claude-test-fast", "messages": []}
    metadata: Dict[str, Any] = {}
    if anthropic_fast_metadata is not None:
        metadata["anthropic_fast"] = anthropic_fast_metadata
    user = {"valves": module.Pipe.UserValves()}
    return await module.create_request_payload(
        pipe, body, metadata, user, None, _noop_event_emitter, None
    )


async def test_metadata_toggle_without_valve_sends_beta_header(module):
    """The bug: ENABLE_FAST_MODE off, but the per-message toggle requests
    fast mode on a fast-capable model -- the beta header must be sent."""
    pipe = build_pipe(module, enable_fast_mode_valve=False, supports_fast_mode=True)
    payload, headers, _marker_metadata, _api_tool_names = await _call(
        module, pipe, anthropic_fast_metadata=True
    )
    assert payload.get("speed") == "fast", (
        f"expected payload['speed'] == 'fast', got {payload.get('speed')!r}"
    )
    beta_header = headers.get("anthropic-beta", "")
    assert "fast-mode-2026-02-01" in beta_header.split(","), (
        "per-message fast-mode toggle must send the fast-mode beta header, "
        f"got anthropic-beta={beta_header!r}"
    )


async def test_no_fast_request_omits_speed_and_header(module):
    """Negative: neither the valve nor the per-message toggle requests fast
    mode -- no speed field, no beta header, even though the model supports
    fast mode."""
    pipe = build_pipe(module, enable_fast_mode_valve=False, supports_fast_mode=True)
    payload, headers, _marker_metadata, _api_tool_names = await _call(module, pipe)
    assert "speed" not in payload, f"expected no payload['speed'], got {payload.get('speed')!r}"
    beta_header = headers.get("anthropic-beta", "")
    assert "fast-mode-2026-02-01" not in beta_header.split(","), (
        f"fast-mode beta header must be absent, got anthropic-beta={beta_header!r}"
    )


async def test_admin_valve_alone_still_sends_beta_header(module):
    """The valve-only path (admin turns fast mode on for every request) must
    keep working after the fix."""
    pipe = build_pipe(module, enable_fast_mode_valve=True, supports_fast_mode=True)
    payload, headers, _marker_metadata, _api_tool_names = await _call(module, pipe)
    assert payload.get("speed") == "fast", (
        f"expected payload['speed'] == 'fast', got {payload.get('speed')!r}"
    )
    beta_header = headers.get("anthropic-beta", "")
    assert "fast-mode-2026-02-01" in beta_header.split(","), (
        f"admin-valve fast mode must send the fast-mode beta header, got anthropic-beta={beta_header!r}"
    )


async def test_ga_fast_mode_model_omits_beta_header(module):
    """Opus 5.5: fast mode is GA, so speed=fast goes out without the beta header."""
    pipe = build_pipe(
        module, enable_fast_mode_valve=True, supports_fast_mode=True, fast_mode_beta=False
    )
    payload, headers, _marker_metadata, _api_tool_names = await _call(module, pipe)
    assert payload.get("speed") == "fast", (
        f"expected payload['speed'] == 'fast', got {payload.get('speed')!r}"
    )
    beta_header = headers.get("anthropic-beta", "")
    assert "fast-mode-2026-02-01" not in beta_header.split(","), (
        f"GA fast mode must not send the beta header, got anthropic-beta={beta_header!r}"
    )


async def main():
    module = anthropic_pipe
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for test in tests:
        await test(module)
        print(f"  ok  {test.__name__}")
    print(f"\n{len(tests)} checks passed")


if __name__ == "__main__":
    asyncio.run(main())
