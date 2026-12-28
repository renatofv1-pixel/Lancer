"""Points the vault (saved logins and one-time codes) at the tab ``agent-browser`` drives in this conversation."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any

from bots.desktop import lease, runtime


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:24]


def state_dir() -> Path:
    return runtime.state_dir() / "agent-browser"


def conversation_file(conversation: str) -> Path:
    """Holds the ``--session`` name this conversation used last on the screen, then the terminal's HOME and
    XDG_RUNTIME_DIR: agent-browser finds its running session there, and the terminal's are not always ours."""
    return state_dir() / f"last-{digest(conversation or 'default')}"


def _active_tab() -> str | None:
    from gateway.session_context import get_session_env  # health: allow PLC0415 -- gateway stays off tool discovery
    try:
        session, home, runtime_dir = conversation_file(get_session_env("HERMES_SESSION_ID", "")).read_text().split("\n")
        env = {k: v for k, v in os.environ.items() if k not in ("HOME", "XDG_RUNTIME_DIR")}
        env.update({k: v for k, v in (("HOME", home), ("XDG_RUNTIME_DIR", runtime_dir)) if v})
        port = (state_dir() / digest(session)).read_text().split(" ", 1)[0]
        real = os.environ.get("LANCER_AGENT_BROWSER", "/opt/agent-browser/node_modules/.bin/agent-browser")
        listed = subprocess.run([real, "--cdp", port, "--session", session, "tab", "list", "--json"],
                                capture_output=True, text=True, timeout=20, check=False, env=env)
        tabs: list[dict[str, Any]] = json.loads(listed.stdout)["data"]["tabs"]
        return next((str(t["targetId"]) for t in tabs if t.get("active")), None)
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return None


def owns_page() -> bool:
    """Whether this conversation's page is the one agent-browser shows on the screen, not the app's built-in browser."""
    return _active_tab() is not None


def drive_vault(task_id: str | None) -> None:
    """Nothing to do when this conversation has no agent-browser tab, or while a person holds the screen (the vault
    refuses by itself then)."""
    if lease.human_holds() or (tab := _active_tab()) is None:
        return
    from browser.session import get_session_info  # health: allow PLC0415 -- the browser stays off tool discovery
    from tools.browser_vault_tool import _ensure_supervisor  # health: allow PLC0415 -- it imports this module
    task = task_id or "default"
    get_session_info(task)
    if (supervisor := _ensure_supervisor(task)) is not None:
        supervisor.set_driven_target(tab)
