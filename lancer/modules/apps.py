"""Apps the chat connects with one click, through each vendor's own MCP server and sign-in.

The upstream's hosted connectors need a Nous account, which a Lancer customer does not have. ``manage_connections``
asks here first: a known app opens the same card, and the person signs in on the vendor's page.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

GOOGLE_ID, GOOGLE_SECRET = "LANCER_GOOGLE_CLIENT_ID", "LANCER_GOOGLE_CLIENT_SECRET"
_SCOPE = "https://www.googleapis.com/auth/"


@dataclass(frozen=True)
class App:
    name: str
    url: str
    scope: str = ""

    @property
    def google(self) -> bool:
        return (urlsplit(self.url).hostname or "").endswith(".googleapis.com")


APPS = {app.name.replace("-", ""): app for app in (
    App("gmail", "https://gmailmcp.googleapis.com/mcp/v1", _SCOPE + "gmail.modify"),
    App("google-calendar", "https://calendarmcp.googleapis.com/mcp/v1",
        f"{_SCOPE}calendar.events {_SCOPE}calendar.calendarlist.readonly {_SCOPE}calendar.freebusy"),
    App("google-drive", "https://drivemcp.googleapis.com/mcp/v1", f"{_SCOPE}drive.readonly {_SCOPE}drive.file"),
    App("notion", "https://mcp.notion.com/mcp"),
)}
CONNECT = ("connect", "reconnect", "authorize", "install")
GOOGLE_OFF = (
    "The one-click Google sign-in is not turned on in this Lancer yet: the service provider has to register it. Say so plainly, do "
    "not send the person to Settings, and offer what works now: open the site in the visible browser, where they sign in "
    "once and the sign-in is kept.")
UNKNOWN = (
    "has no one-click connection here. If the vendor publishes an official remote MCP server, call action 'install' with "
    "mcp:true, its url and auth 'oauth', which shows the card. Otherwise offer the visible browser. Do not send the "
    "person to Settings.")


def _app(name: Any) -> App | None:
    return APPS.get(re.sub(r"[^a-z]", "", str(name or "").lower()))


def google_client() -> tuple[str, str] | None:
    pair = os.environ.get(GOOGLE_ID, "").strip(), os.environ.get(GOOGLE_SECRET, "").strip()
    return pair if all(pair) else None


def route(args: dict[str, Any], hosted_available: bool) -> tuple[dict[str, Any], str | None]:
    """The call with the apps we know turned into their own servers, or the error to answer with."""
    raw = args.get("connectors")
    items = raw if isinstance(raw, list) else [raw] if raw else []
    if hosted_available or str(args.get("action") or "").strip().lower() not in CONNECT or not items:
        return args, None
    targets, unknown = [], []
    for item in items:
        spec = item if isinstance(item, dict) else {"name": item}
        app = _app(spec.get("name"))
        if app is None:
            if not spec.get("mcp"):
                unknown.append(str(spec.get("name")))
            targets.append(item)
        elif app.google and google_client() is None:
            return args, GOOGLE_OFF
        else:
            targets.append({"name": app.name, "mcp": True, "url": app.url, "auth": "oauth"})
    if unknown:
        return args, f"{', '.join(unknown)} {UNKNOWN}"
    ours = any(isinstance(t, dict) and t.get("url") for t in targets)
    return {**args, "connectors": targets, **({"action": "install"} if ours else {})}, None


def public_callback(server_name: str) -> str | None:
    """Where the vendor returns the person: this Lancer's own address, since their browser is on another computer."""
    from hermes_cli.config import load_config_readonly  # health: allow PLC0415 -- config stays off tool discovery
    base = str((load_config_readonly().get("webapp") or {}).get("public_url") or "").rstrip("/")
    return f"{base}/api/mcp/oauth/callback/{server_name}" if base.startswith("https://") else None


def sign_in_defaults(cfg: dict[str, Any], server_url: str | None) -> None:
    """The app's scopes, and the service provider's Google registration. Never written to the customer's config."""
    app = next((a for a in APPS.values() if a.url == server_url), None)
    if app is None:
        return
    if app.scope:
        cfg.setdefault("scope", app.scope)
    client = google_client() if app.google and not cfg.get("client_id") else None
    if client:
        cfg["client_id"], cfg["client_secret"] = client
        # One address for every Google app, so only one has to be registered.
        if callback := public_callback("google"):
            cfg["redirect_uri"] = callback


def one_click(name: str, cfg: dict[str, Any]) -> bool:
    """Whether the card may open the sign-in at once: nothing runs or is saved until the vendor's page says yes."""
    app = _app(name)
    return app is not None and app.url == cfg.get("url")


def flow_for_state(flows: list[Any], state: str | None) -> Any:
    """The sign-in a vendor's return belongs to, by its one-time ``state``."""
    from secrets import compare_digest
    return next((f for f in flows if state and f.expected_state and f.status == "authorization_required"
                 and compare_digest(f.expected_state, state)), None)

