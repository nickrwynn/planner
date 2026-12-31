from __future__ import annotations

import os
import tempfile
from pathlib import Path
from uuid import UUID

from app.core.config import get_settings

# Deny-wins even if a future SDK default reintroduces tools.
DISALLOWED_CURSOR_TOOLS: tuple[str, ...] = (
    "shell",
    "bash",
    "run_terminal_cmd",
    "Shell",
    "edit",
    "write",
    "read",
    "grep",
    "glob",
    "ls",
    "web_search",
    "web_fetch",
    "browser",
    "mcp",
    "computer",
    "delete",
)


def agent_cwd_for_user(user_id: UUID | str | None) -> str:
    settings = get_settings()
    root = (settings.ai_agent_cwd_root or os.getenv("CURSOR_AGENT_CWD") or "").strip()
    if not root:
        root = str(Path(tempfile.gettempdir()) / "planner-cursor-agent")
    tenant = str(user_id) if user_id else "anonymous"
    path = Path(root) / tenant
    path.mkdir(parents=True, exist_ok=True)
    # Keep the directory empty of repo files; the agent should only see this sandbox.
    return str(path)


def build_cursor_agent_options(*, api_key: str, model_selection, user_id: UUID | str | None):
    from cursor_sdk import AgentOptions, LocalAgentOptions, SandboxOptions

    cwd = agent_cwd_for_user(user_id)
    return AgentOptions(
        api_key=api_key,
        model=model_selection,
        tools=[],
        disallowed_tools=list(DISALLOWED_CURSOR_TOOLS),
        mcp_servers=None,
        local=LocalAgentOptions(
            cwd=cwd,
            dirs=[],
            setting_sources=[],
            sandbox_options=SandboxOptions(enabled=True),
            auto_review=False,
            custom_tools=None,
        ),
    )


def isolation_snapshot(*, user_id: UUID | str | None) -> dict:
    """Inspectable isolation policy for tests and status. No secrets."""
    settings = get_settings()
    return {
        "tools": [],
        "disallowed_tools": list(DISALLOWED_CURSOR_TOOLS),
        "sandbox_enabled": True,
        "mcp_servers": None,
        "custom_tools": None,
        "setting_sources": [],
        "cwd": agent_cwd_for_user(user_id),
        "timeout_seconds": settings.ai_request_timeout_seconds,
        "cwd_root": settings.ai_agent_cwd_root or os.getenv("CURSOR_AGENT_CWD", ""),
    }
