"""python3 -m unittest discover lancer/tests"""

import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand
import chat
import language
import look
import sessions

BRAND = {**brand.load_brand(), "docs_url": ""}


def rebrand(text, rel="agent/x.py"):
    return brand.rebrand_text(rel, text, BRAND)


class Rebrand(unittest.TestCase):
    def test_product_name_becomes_lancer(self):
        self.assertEqual(rebrand('"Hermes Agent is ready.\\nHermes is on"'), '"Lancer is ready.\\nLancer is on"')
        self.assertEqual(rebrand("run `hermes update`"), "run `lancer update`")

    def test_what_the_code_depends_on_survives(self):
        for text in ("import hermes_cli", "class HermesCLI:", "HERMES_HOME", '"X-Hermes-Session-Id"', "~/.hermes/.env",
                     "NousResearch/Hermes-4-70B", "Hermes 4", "https://hermes-agent.nousresearch.com/docs",
                     "window.__HERMES_INITIAL_PROFILE__", "C:/Program Files/Hermes/app"):
            self.assertEqual(rebrand(text), text)

    def test_never_puts_our_name_on_what_nous_charges_collects_or_wrote(self):
        for text in ("By confirming, you allow Nous Research to charge your card.", "Share with Nous", "Nous Portal",
                     "Hermes Cloud", "author: Hermes Agent, Nous Research", "Copyright (c) 2025 Nous Research"):
            self.assertEqual(rebrand(text), text)

    def test_moved_anchor_stops_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.ts"
            path.write_text("nada aqui", encoding="utf-8")
            with self.assertRaises(SystemExit):
                brand.swap(path, "LOGO_ART", "x")
            with self.assertRaises(SystemExit):
                brand.append(path, "LOGO_ART", "x")

    def test_license_ships_untouched(self):
        self.assertTrue("LICENSE".startswith(brand.VERBATIM))
        self.assertFalse("LICENSE".startswith(brand.DROP))


class Login(unittest.TestCase):
    def test_sign_in_page_shows_only_our_brand(self):
        rel = "hermes_cli/dashboard_auth/login_page.py"
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp, rel)
            page.parent.mkdir(parents=True)
            source = Path(brand.__file__).resolve().parents[1] / rel
            page.write_text(rebrand(source.read_text(encoding="utf-8"), rel), encoding="utf-8")
            brand.apply_login(Path(tmp), BRAND)
            language.apply_login(Path(tmp))
            html = page.read_text(encoding="utf-8").split('_LOGIN_HTML_TEMPLATE = """', 1)[1].split('"""', 1)[0]
        self.assertRegex(html, r'<div class="brand"><svg [^>]+><path [^>]+></svg>Lancer</div>')
        self.assertIn("<h1>Entrar</h1>", html)
        self.assertNotRegex(html, r"\bHermes\b|\bNous\b|#ffac02")


class Soul(unittest.TestCase):
    def test_an_installed_lancer_gets_the_new_soul_and_a_custom_one_stays(self):
        root = Path(brand.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            for rel in ("hermes_cli/default_soul.py", "agent/prompt_builder.py"):
                Path(tmp, rel).parent.mkdir(parents=True)
                Path(tmp, rel).write_text((root / rel).read_text(encoding="utf-8"), encoding="utf-8")
            Path(tmp, "docker").mkdir()
            brand.apply_soul(Path(tmp))
            built: dict = {"__name__": "default_soul"}
            exec(Path(tmp, "hermes_cli/default_soul.py").read_text(encoding="utf-8"), built)
        published = sorted((brand.HERE / "souls").glob("*.md"))
        self.assertTrue(published)
        for path in published:
            self.assertTrue(built["is_legacy_template_soul"](path.read_text(encoding="utf-8")), path.name)
        self.assertFalse(built["is_legacy_template_soul"](built["DEFAULT_SOUL_MD"]))
        self.assertFalse(built["is_legacy_template_soul"](published[0].read_text(encoding="utf-8") + "\nFale como pirata."))


class Chat(unittest.TestCase):
    PATCHED = ("tools/connectors/tool.py", "tools/connectors/mcp.py", "tools/connectors/mcp_oauth.py", "tools/mcp/auth/flows.py",
               "hermes_cli/web_routers/mcp.py", "apps/desktop/src/components/assistant-ui/mcp-setup-tool.tsx", "tools/clarify_tool.py",
               "apps/desktop/src/store/clarify.ts", "tools/browser_vault_tool.py", "tui_gateway/agent_callbacks.py",
               "agent/vault_login_classifier.py", "agent/inline_tool_executors.py",
               "terminal_backends/local_env_policy.py")

    def load(self, name: str, path: Path) -> Any:
        spec = importlib.util.spec_from_file_location(name, path)
        assert spec is not None and spec.loader is not None
        sys.modules[name] = module = importlib.util.module_from_spec(spec)
        self.addCleanup(sys.modules.pop, name, None)
        spec.loader.exec_module(module)
        return module

    def test_the_chat_changes_still_fit_and_portuguese_code_fields_are_recognised(self):
        root = Path(brand.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            for rel in self.PATCHED:
                Path(tmp, rel).parent.mkdir(parents=True, exist_ok=True)
                Path(tmp, rel).write_text((root / rel).read_text(encoding="utf-8"), encoding="utf-8")
            chat.apply_chat(Path(tmp))
            for rel in self.PATCHED:
                if rel.endswith(".py"):
                    compile(Path(tmp, rel).read_text(encoding="utf-8"), rel, "exec")
            built = self.load("classificador", Path(tmp, "agent/vault_login_classifier.py"))
        for name, label, is_code in (("cod", "Código de verificação", True), ("codigoVerificacao", "", True), ("tk", "Token", True),
                                     ("x", "Digite o código enviado para o seu e-mail", True), ("cod", "Código do imóvel", False),
                                     ("codigoConvenio", "Código do convênio", False), ("cep", "CEP", False)):
            field = built.LoginControl("", 0, 0, label, name, "text")
            self.assertEqual(bool(built.classify_otp_controls([field])), is_code, label or name)

    def test_a_known_app_opens_its_card_and_google_waits_for_its_registration(self):
        apps = self.load("lancer_apps", chat.HERE / "modules/apps.py")
        ask = {"action": "connect", "connectors": ["Gmail"]}
        with unittest.mock.patch.dict("os.environ", {apps.GOOGLE_ID: "", apps.GOOGLE_SECRET: ""}):
            self.assertEqual(apps.route(ask, False)[1], apps.GOOGLE_OFF)
        with unittest.mock.patch.dict("os.environ", {apps.GOOGLE_ID: "id", apps.GOOGLE_SECRET: "s"}):
            args, refusal = apps.route(ask, False)
        self.assertIsNone(refusal)
        self.assertEqual((args["action"], args["connectors"][0]["url"]), ("install", "https://gmailmcp.googleapis.com/mcp/v1"))
        self.assertEqual(apps.route({"action": "status"}, False), ({"action": "status"}, None))
        self.assertIn("salesforce", apps.route({"action": "connect", "connectors": ["salesforce"]}, False)[1])


class Sessions(unittest.TestCase):
    PATCHED = ("browser/launcher.py", "browser/session.py", "browser/session_lifecycle.py",
               "tools/browser_use_cli.py", "tools/browser_harness_dirs.py")

    def test_the_browser_changes_still_fit_the_upstream(self):
        root = Path(brand.__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "docker/cont-init.d").mkdir(parents=True)
            for rel in self.PATCHED:
                Path(tmp, rel).parent.mkdir(parents=True, exist_ok=True)
                Path(tmp, rel).write_text((root / rel).read_text(encoding="utf-8"), encoding="utf-8")
            with unittest.mock.patch.object(sessions, "apply_visible"):
                sessions.apply_sessions(Path(tmp))
            for rel in self.PATCHED:
                compile(Path(tmp, rel).read_text(encoding="utf-8"), rel, "exec")

    def boot(self, home: str, **env: str) -> None:
        script = (sessions.HERE / "docker/03-browser-locks").read_text(encoding="utf-8")
        subprocess.run(["sh", "-s"], input=script, text=True, check=True, capture_output=True,
                       env={"PATH": "/usr/bin:/bin", "HERMES_HOME": home, **env})

    def test_a_lock_from_an_earlier_container_goes_away_and_the_sign_ins_stay(self):
        with tempfile.TemporaryDirectory() as home:
            profiles = [Path(home, rel) for rel in ("bot-desktop/browser-profile", "profiles/ana/bot-desktop/browser-profile")]
            for profile in profiles:
                (profile / "Default").mkdir(parents=True)
                (profile / "Default/Cookies").write_text("login")
                (profile / "SingletonLock").symlink_to("containerantigo-812")
            self.boot(home)
            self.assertTrue(all((p / "SingletonLock").is_symlink() for p in profiles), "sem volume exclusivo, não mexe")
            self.boot(home, LANCER_EXCLUSIVE_DATA="1")
            self.assertFalse(any((p / "SingletonLock").is_symlink() for p in profiles))
            self.assertTrue(all((p / "Default/Cookies").read_text() == "login" for p in profiles))


class Language(unittest.TestCase):
    def test_every_catalog_parses_and_carries_no_european_portuguese(self):
        for surface in language.SURFACES:
            with self.subTest(surface):
                texts = language.parse_catalog(language.read_surface(surface))
                self.assertGreater(len(texts), 900)
                self.assertNotRegex("\n".join(texts.values()), r"\b([Ff]icheiros?|[Uu]tilizador(es)?|ecrã|telemóvel)\b")

    def test_catalogs_never_name_the_origin_after_the_brand_is_applied(self):
        for surface in language.SURFACES:
            text = "\n".join(language.parse_catalog(language.read_surface(surface)).values())
            left = re.findall(r"\bHermes(?! (?:Cloud|Portal|Labs|\d))\b", rebrand(text, "locales/pt-br.yaml"))
            self.assertEqual(left, [], surface)

    def test_dashboard_turns_brazilian_without_touching_keys(self):
        self.assertEqual(language.brazilian('guardar: "Guardar ficheiro",'), 'guardar: "Salvar arquivo",')


class Look(unittest.TestCase):
    def test_blue_becomes_green_with_the_same_contrast(self):
        for blue in ((0, 0, 242), (45, 110, 255), (20, 40, 120)):
            new = look.green(*blue)
            self.assertGreater(new[1], max(new[0], new[2]))
            self.assertAlmostEqual(look._luminance([c / 255 for c in new]), look._luminance([c / 255 for c in blue]), delta=0.01)

    def test_other_colors_stay(self):
        for color in ((255, 255, 255), (170, 21, 21), (0, 122, 61), (128, 128, 128)):
            self.assertEqual(look.green(*color), color)


class Sync(unittest.TestCase):
    def test_upstream_edits_to_branded_files_merge_cleanly(self):
        """O motivo da arquitetura: o upstream mexe na alma e no logo, e o merge não conflita."""
        with tempfile.TemporaryDirectory() as tmp:
            def git(*args):
                return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=tmp, check=True,
                                      capture_output=True, text=True).stdout
            soul, ours = Path(tmp, "SOUL.md"), Path(tmp, "lancer")
            git("init", "-qb", "main")
            soul.write_text("You are Hermes Agent.\n", encoding="utf-8")
            git("add", "."), git("commit", "-qm", "base"), git("checkout", "-qb", "lancer")
            ours.mkdir()
            (ours / "SOUL.md").write_text("You are Lancer.\n")
            git("add", "."), git("commit", "-qm", "marca"), git("checkout", "-q", "main")
            soul.write_text("You are Hermes Agent, version two.\n", encoding="utf-8")
            git("commit", "-qam", "novidade"), git("checkout", "-q", "lancer")
            git("merge", "--no-edit", "main")
            self.assertIn("version two", soul.read_text(encoding="utf-8"))
            self.assertEqual(git("diff", "--name-only", "main", "--", ".", ":(exclude)lancer"), "")


if __name__ == "__main__":
    unittest.main()
