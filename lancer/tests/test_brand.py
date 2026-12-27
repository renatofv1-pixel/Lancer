"""python3 -m unittest discover lancer/tests"""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import brand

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
            html = page.read_text(encoding="utf-8").split('_LOGIN_HTML_TEMPLATE = """', 1)[1].split('"""', 1)[0]
        self.assertIn('<div class="brand">Lancer</div>', html)
        self.assertNotRegex(html, r"\bHermes\b|\bNous\b|#ffac02")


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
