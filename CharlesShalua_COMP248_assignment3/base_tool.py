"""
base_tool.py - The common shape of every tool Genius can use.

Design pattern: Template Method.
    BaseTool.run() fixes the steps every tool call goes through:
        1. check the action is allowed for this tool
        2. execute it
        3. wrap the outcome in a ToolResult (never raise into the agent)
        4. write it to the audit log (decision provenance)
    Each concrete tool only writes its own actions.

Calling a tool as run("action", **params) is the same shape as an LLM
function call (tool name + JSON arguments), so a real LLM planner could drive
these tools without any change to them.
"""

from __future__ import annotations

import time
from abc import ABC
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class ToolResult:
    """What every tool call returns to the agent."""
    tool: str
    action: str
    ok: bool
    data: Any = None
    message: str = ""
    duration_ms: float = field(default=0.0)

    def __str__(self) -> str:
        status = "OK  " if self.ok else "FAIL"
        return f"[{status}] {self.tool}.{self.action}: {self.message}"


class BaseTool(ABC):
    """Parent class of all Genius tools."""

    name: str = "base_tool"
    description: str = ""
    actions: tuple = ()            # public methods the agent may call

    def __init__(self, logger=None):
        self.logger = logger       # AuditLogger (optional)

    # ---- Template Method -------------------------------------------------
    def run(self, action: str, **params) -> ToolResult:
        if action not in self.actions:
            result = ToolResult(self.name, action, False,
                                message=f"unknown action '{action}' (allowed: {', '.join(self.actions)})")
            return self._finish(result, params)

        start = time.perf_counter()
        try:
            data = getattr(self, action)(**params)
            result = ToolResult(self.name, action, True, data, summarize(data))
        except (ValueError, KeyError, FileNotFoundError, OSError) as exc:
            result = ToolResult(self.name, action, False, None, f"{type(exc).__name__}: {exc}")
        result.duration_ms = round((time.perf_counter() - start) * 1000, 1)
        return self._finish(result, params)

    def _finish(self, result: ToolResult, params: dict) -> ToolResult:
        if self.logger is not None:
            self.logger.log_tool_call(result, params)
        return result


def summarize(value: Any) -> str:
    """Short, log-friendly description of any value (never dumps whole tables)."""
    if isinstance(value, pd.DataFrame):
        return f"DataFrame {value.shape[0]} rows x {value.shape[1]} cols"
    if isinstance(value, dict):
        parts = []
        for key, val in value.items():
            if isinstance(val, (list, tuple, pd.DataFrame)):
                parts.append(f"{key}={len(val)}")
            elif isinstance(val, (str, int, float, bool)) or val is None:
                text = str(val)
                parts.append(f"{key}={text[:40] + '...' if len(text) > 40 else text}")
        return ", ".join(parts)
    if isinstance(value, (list, tuple)):
        return f"{len(value)} items"
    if isinstance(value, str):
        return f"text, {len(value)} chars"
    return str(value)
