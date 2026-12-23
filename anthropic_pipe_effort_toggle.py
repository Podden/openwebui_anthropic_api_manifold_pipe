"""
title: Anthropic Effort
author: Podden (https://github.com/Podden/)
github: https://github.com/Podden/openwebui_anthropic_api_manifold_pipe
id: anthropic_pipe_effort_toggle_filter
description: Think with the effort level you pick behind the settings icon next to this toggle, instead of the pipe's EFFORT user valve. Turns thinking on. Use in combination with my Anthropic Pipe: https://openwebui.com/f/podden/anthropic_pipe
version: 0.1
"""

from __future__ import annotations

from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class Filter:
    class Valves(BaseModel):
        pass

    class UserValves(BaseModel):
        EFFORT: Literal["low", "medium", "high", "xhigh", "max"] = Field(
            default="medium",
            description="Effort while this toggle is on. Higher thinks longer and costs more. "
            "A level the model does not support becomes high.",
        )

    def __init__(self) -> None:
        self.valves = self.Valves()
        self.toggle = True

    async def inlet(
        self,
        body: Dict[str, Any],
        __user__: Optional[dict] = None,
        __metadata__: Optional[dict] = None,
    ) -> Dict[str, Any]:
        valves = (__user__ or {}).get("valves") or self.UserValves()
        body["reasoning_effort"] = valves.EFFORT
        # Without this, "thinking off" caps the effort (low on models that
        # always think, high on the others).
        if __metadata__ is not None:
            __metadata__["anthropic_thinking"] = True
        return body
