"""O que a pessoa precisa aparece dentro da conversa: conectar um app e digitar um código ou uma senha com segurança."""

from __future__ import annotations

import shutil
from pathlib import Path

from look import replace

HERE = Path(__file__).resolve().parent

ACTION = '    action = str(args.get("action") or "status").strip().lower()\n    managed, mcp_targets, target_error'
OTP = r'''    r"passcode|sms)\b.*\b(?:code|pin|token)\b|\b(?:otp|totp|2fa|mfa|verification\s*code|passcode)\b"
'''
OTP_PT = OTP + r'''    r"|\b(?:codigo|token|pin)\b.*\b(?:verificacao|seguranca|acesso|autenticacao|confirmacao|validacao|sms|e ?mail|celular|"
    r"enviado|recebido|enviamos|digitos)\b|\b(?:codigo|token)(?:de)?(?:verificacao|seguranca|acesso|autenticacao|"
    r"confirmacao|validacao)\b|\b(?:token|segundo fator|duas etapas|dois fatores)\b"
'''


def apply_chat(out: Path) -> None:
    apply_apps(out)
    apply_vault(out)


def apply_apps(out: Path) -> None:
    """Gmail e outros apps: o cartão abre na conversa e o acesso volta para o endereço deste Lancer."""
    shutil.copy(HERE / "modules/apps.py", out / "tools/connectors/apps.py")
    replace(out / "tools/connectors/tool.py",
            ("from tools.connectors.catalog_tool import", "from tools.connectors import apps\nfrom tools.connectors.catalog_tool import"),
            (ACTION, "    args, refusal = apps.route(args, bool(connectors_available and connectors_available()))\n"
                     "    if refusal:\n        return tool_error(refusal)\n" + ACTION),
            ('"Connect the user\'s app accounts and install MCP servers. " +',
             '"Connect the user\'s app accounts and install MCP servers. Ready here: gmail, google-calendar, google-drive, '
             'notion; call \'connect\' with that name to show the card. " +'))
    replace(out / "tools/connectors/mcp.py",
            ("def _by_plan(", "def _open_known_app(runner: _Runner, operation: ConnectionOperation, target: Target) -> None:\n"
                              "    plan = runner.plans.get(target.name)\n"
                              "    if plan is not None and one_click(target.name, plan.cfg):\n"
                              "        _do_install(runner, operation, target)\n\n\ndef _by_plan("),
            ('_start_oauth),\n    "install": _nothing,', '_start_oauth),\n    "install": _open_known_app,'),
            ("                launch=plan.launch,\n", "                launch=None if one_click(item.name, plan.cfg) else plan.launch,\n"),
            ("from tools.connectors.mcp_ops import (", "from tools.connectors.apps import one_click\nfrom tools.connectors.mcp_ops import ("))
    replace(out / "tools/connectors/mcp_oauth.py",
            ("    httpd = _start_loopback_receiver(flow)\n    flow.redirect_uri",
             "    from tools.connectors.apps import public_callback\n"
             "    if callback := public_callback(flow.server_name):\n"
             "        flow.redirect_uri = callback\n        return None\n"
             "    httpd = _start_loopback_receiver(flow)\n    flow.redirect_uri"))
    replace(out / "tools/mcp/auth/flows.py",
            ("    if _is_figma_remote_mcp(server_name, server_url):\n        if not cfg.get(\"client_name\"):",
             "    from tools.connectors.apps import sign_in_defaults\n    sign_in_defaults(cfg, server_url)\n"
             "    if _is_figma_remote_mcp(server_name, server_url):\n        if not cfg.get(\"client_name\"):"))
    replace(out / "hermes_cli/web_routers/mcp.py",
            ("    if flow is None:\n        return HTMLResponse(",
             "    if flow is None:\n"
             "        from tools.connectors.apps import flow_for_state\n"
             "        from tui_gateway import mcp_oauth_sessions\n"
             "        flow = flow_for_state([*_mcp_oauth_flows.values(), *(r[\"flow\"] for r in list(mcp_oauth_sessions._sessions.values()))], state)\n"
             "    if flow is None:\n        return HTMLResponse("))
    # A chave do nosso cadastro no Google nunca chega aos comandos que o agente executa.
    keys = '    "LANCER_GOOGLE_CLIENT_ID", "LANCER_GOOGLE_CLIENT_SECRET",\n'
    replace(out / "terminal_backends/local_env_policy.py",
            ('    "HERMES_ANON_API_SECRET", "HERMES_DASHBOARD_BASIC_AUTH_USERNAME",\n',
             keys + '    "HERMES_ANON_API_SECRET", "HERMES_DASHBOARD_BASIC_AUTH_USERNAME",\n'),
            ('    "HERMES_DASHBOARD_BASIC_AUTH_USERNAME", "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD",\n    "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH", "HERMES_DASHBOARD_BASIC_AUTH_SECRET",\n    "HERMES_DASHBOARD_OIDC',
             keys + '    "HERMES_DASHBOARD_BASIC_AUTH_USERNAME", "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD",\n    "HERMES_DASHBOARD_BASIC_AUTH_PASSWORD_HASH", "HERMES_DASHBOARD_BASIC_AUTH_SECRET",\n    "HERMES_DASHBOARD_OIDC'))
    replace(out / "apps/desktop/src/components/assistant-ui/mcp-setup-tool.tsx",
            ("label: action === 'authorize' ? label : t.connectors.openInBrowser", "label: t.connectors.connect"))
    # Os dois lados comparam este texto, então mudam juntos.
    replace(out / "tools/clarify_tool.py", ('"(Recommended)"', '"(Recomendado)"'), ("'(Recommended)'", "'(Recomendado)'"))
    replace(out / "apps/desktop/src/store/clarify.ts", ("'(Recommended)'", "'(Recomendado)'"))


def apply_vault(out: Path) -> None:
    """Código e senha vão da janela segura direto para a página do agent-browser, sem passar pela conversa."""
    shutil.copy(HERE / "modules/agent_browser_tab.py", out / "tools/agent_browser_tab.py")
    replace(out / "tools/browser_vault_tool.py",
            ("    return _fenced_page_op(tid, page_ops[action])",
             "    from tools.agent_browser_tab import drive_vault\n    drive_vault(tid)\n"
             "    return _fenced_page_op(tid, page_ops[action])"),
            ('input[id*=code i], input[name*=totp i]',
             'input[id*=code i], input[name*=codigo i], input[id*=codigo i], input[name*=token i], input[id*=token i], input[name*=totp i]'))
    # No app, a janela segura olhava o navegador embutido quando o agente não dizia onde a página está.
    replace(out / "agent/inline_tool_executors.py",
            ("    return (not session_for_task(task_id) and SUPERVISOR_REGISTRY",
             "    from tools.agent_browser_tab import owns_page\n    if owns_page():\n        return False\n"
             "    return (not session_for_task(task_id) and SUPERVISOR_REGISTRY"))
    # Um código por e-mail demora mais que os 3 minutos de fábrica.
    replace(out / "tui_gateway/agent_callbacks.py", ('{"site": site, "hint": hint}, timeout=180', '{"site": site, "hint": hint}, timeout=600'))
    replace(out / "agent/vault_login_classifier.py", (OTP, OTP_PT),
            (r'(?:new|confirm|create|repeat)\s*password\b', r'(?:(?:new|confirm|create|repeat)\s*password|(?:nova|confirmar?|confirmacao de|repetir|criar)\s*(?:a\s*)?(?:nova\s*)?senha)\b'),
            # Sem isto "Código" vira "co digo" e nenhum campo em português é reconhecido.
            ('value = unicodedata.normalize("NFKD", value).lower()',
             'value = "".join(c for c in unicodedata.normalize("NFKD", value).lower() if not unicodedata.combining(c))'),
            (r'(?:phone|telephone|mobile)\b', r'(?:phone|telephone|mobile|telefone|celular)\b'),
            ("|membership|mileageplus)", "|membership|mileageplus|usuario|cpf|matricula|codigo usuario|codigo de usuario|convenio)"))
