"""Navegador do agente: uma sessão aberta, travada ou esquecida nunca impede a próxima.

O upstream recusa abrir o perfil quando não sabe se há outro navegador nele, porque os dados podem estar em uso por
outra máquina. No Lancer cada volume de dados é de um container só, então dá para resolver sozinho.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from look import replace

HERE = Path(__file__).resolve().parent

HUNG = "    while attached is None and _live_local_holder(user_data_dir) == pid:\n        if time.monotonic() >= deadline:\n"
OWN_TAB = "    if session and not private_browser:\n        code = _OWN_TAB_PREAMBLE + code\n"
DAEMON = '    if not stem.startswith("bu-named-"):\n        return None\n'

REPLACE_HUNG = '''def _replace_hung(user_data_dir: str, pid: int) -> bool:
    """Stop the agent's own browser that went silent, so a launch can start a new one on its profile. Never while
    a person holds the screen: they may be typing into it."""
    from bots.desktop import lease
    if lease.human_holds():
        return False
    logger.warning("browser: Chromium pid %s on %s stopped responding; replacing it", pid, user_data_dir)
    _terminate(pid, _start_time(pid), None)
    return _live_local_holder(user_data_dir) is None


def replaced_hung(browser: LaunchedBrowser) -> bool:
    """Whether ``browser`` stayed silent for the whole wait and was stopped, so its session must be rebuilt."""
    endpoint = (int(browser.http_url.rsplit(":", 1)[1]), _devtools_id(browser) or "")
    if browser.ephemeral or browser.foreign or browser.pid is None or _devtools_endpoint_live(*endpoint):
        return False
    deadline = time.monotonic() + _UNRESPONSIVE_WAIT_S
    while _alive(browser):
        if time.monotonic() >= deadline:
            return _replace_hung(browser.user_data_dir, browser.pid)
        time.sleep(0.5)
        if _devtools_endpoint_live(*endpoint):
            return False
    return True


def _attach_local(key: str,'''
DEAD = """        from browser.launcher import get_browser
        browser = get_browser(launcher_key)
        return browser is None or browser.cdp_url != session_info.get("cdp_url")
"""
CONVERSATION_TAB = '''    if not session and task_id and local_engine and not private_browser and not local_sidecar:
        env["BU_NAME"] = conversation_daemon_name(task_id)
        code = _OWN_TAB_PREAMBLE + code
'''
CONVERSATION_NAME = '''def conversation_daemon_name(task_id: str) -> str:
    """BU_NAME of the harness daemon (and so the tab) of one conversation on the shared browser."""
    return "conversation-" + hashlib.sha256(task_id.encode()).hexdigest()[:24]


def daemon_identity('''


def apply_sessions(out: Path) -> None:
    # Navegador que parou de responder: encerra e abre outro, salvo se a pessoa estiver com o controle da tela.
    replace(out / "browser/launcher.py",
            ("_UNRESPONSIVE_WAIT_S = 10 ", "_UNRESPONSIVE_WAIT_S = 20 "),
            (HUNG, HUNG + "            if _replace_hung(user_data_dir, pid):\n                return None, None\n"),
            ("        existing = get_browser(key)\n        if existing is not None:\n",
             "        existing = get_browser(key)\n        if existing is not None and not replaced_hung(existing):\n"),
            ("def _attach_local(key: str,", REPLACE_HUNG))
    replace(out / "browser/session.py", (DEAD, DEAD.replace("import get_browser", "import get_browser, replaced_hung").replace(
        'session_info.get("cdp_url")', 'session_info.get("cdp_url") or replaced_hung(browser)')))
    # Conversas simultâneas usam o mesmo navegador (os logins valem para todas), cada uma na sua aba.
    replace(out / "tools/browser_use_cli.py",
            (OWN_TAB, CONVERSATION_TAB + OWN_TAB),
            ("from tools.browser_harness_dirs import (\n", "from tools.browser_harness_dirs import (\n    conversation_daemon_name,\n"))
    replace(out / "tools/browser_harness_dirs.py", ("def daemon_identity(", CONVERSATION_NAME))
    replace(out / "browser/session_lifecycle.py", (DAEMON, DAEMON.replace(
        "return None", "return None if sidecar else browser_harness_dirs.conversation_daemon_name(stem)")))
    # Bloqueios deixados por um navegador de antes de o container subir.
    shutil.copy(HERE / "docker/03-browser-locks", out / "docker/cont-init.d/03-browser-locks")
    apply_visible(out)


def apply_visible(out: Path) -> None:
    """O agent-browser navega na tela do agente, e ela abre sozinha (a pessoa pode desligar no menu do agente)."""
    shutil.copy(HERE / "docker/agent-browser", out / "docker/agent-browser")
    replace(out / "browser/desktop_profile.py", ('("--test-type", ', '("--test-type", "--accept-lang=pt-BR,pt", '))
    bots = out / "apps/desktop/src/plugins/hermes-bots"
    replace(bots / "screen-autoraise.ts",
            ("!botRosterMeta(bot, meta)?.screenAutoOpen ||", "botRosterMeta(bot, meta)?.screenAutoOpen === false ||"),
            ("  const payload = event.payload as { name?: string } | undefined\n\n  if (!isScreenTool(payload?.name)) {",
             "  const payload = event.payload as { args?: { command?: unknown }; name?: string } | undefined\n"
             "  const command = payload?.name === 'terminal' ? String(payload.args?.command ?? '') : ''\n"
             "  const visible = /\\bagent-browser\\b/.test(command) && !command.includes('--invisible')\n\n"
             "  if (!visible && !isScreenTool(payload?.name)) {"))
    replace(bots / "screen-open.tsx", ("const next = !current.screenAutoOpen", "const next = current.screenAutoOpen === false"))
    replace(bots / "bot-row.tsx", ("checked={Boolean(meta?.screenAutoOpen)}", "checked={meta?.screenAutoOpen !== false}"))
    replace(out / "apps/desktop/src/app/chat/sidebar/portal/portal-bot-agent-items.tsx",
            ("checked={Boolean(botMeta?.screenAutoOpen)}", "checked={botMeta?.screenAutoOpen !== false}"))
