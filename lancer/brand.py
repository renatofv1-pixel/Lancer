#!/usr/bin/env python3
"""Monta o Lancer a partir do código do Hermes, sem editar o código do Hermes.

    python3 lancer/brand.py build [--out DIR]   cópia do repositório com a marca aplicada
    python3 lancer/brand.py audit [DIR]         o que ainda cita a origem nas telas do usuário
    python3 lancer/brand.py purity REF          arquivos fora de lancer/ que divergem de REF
    python3 lancer/brand.py language [DIR]      o que falta traduzir para o português do Brasil

Os arquivos do upstream nunca mudam no git, então `git merge` do upstream não conflita com a marca.
Cada ponto de troca que não é texto simples usa uma âncora: se o upstream mover a âncora, o build
para com erro em vez de publicar um produto meio trocado.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tomllib
from collections import defaultdict
from pathlib import Path

from language import apply_language, missing
from look import add_css, apply_look, replace
from chat import apply_chat
from sessions import apply_sessions

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DEFAULT_OUT = ROOT / ".build" / "lancer"

# Não vão para o produto: esta pasta, testes, docs e automação do upstream.
DROP = ("lancer/", "tests/", "tests-js/", ".github/", "website/", "contributors/", "evals/",
        "apps/desktop/e2e/", "apps/desktop/docs/", "apps/desktop/pr-assets/")
# Vão, mas sem troca: licenças, travas de dependência, hashes de catálogo e o empacotador.
VERBATIM = ("LICENSE", "SECURITY", "CONTRIBUTING", "README", "AGENTS.md", "apps/docs/", "plugin-catalog/", "pm/",
            "nix/", "scripts/", "uv.lock", "pnpm-lock.yaml", "apps/desktop/electron/", "apps/bootstrap-installer/",
            # Referências a caminhos/contratos do upstream, não texto de tela.
            "hermes_cli/default_soul.py", "hermes_cli/left_core_migration/", "hermes_cli/data/",
            "tools/skill_linter.py", "tools/skills_sync_bundled_ops.py")
TEXT = {".py", ".ts", ".tsx", ".js", ".mjs", ".html", ".css", ".yaml", ".yml", ".json", ".md"}
# Superfícies que o cliente enxerga; `audit` só olha para elas.
SCREENS = ("web/src/", "web/index.html", "ui-tui/src/", "apps/desktop/src/", "apps/desktop/index.html", "locales/",
           "gateway/", "hermes_cli/", "agent/", "tools/", "tui_gateway/", "cron/", "plugins/", "skills/")

# "Hermes" como nome de produto. Fora: identificadores, caminhos, cabeçalhos X-Hermes-*, os modelos
# Hermes 3/4 e os serviços operados pela Nous (renomeá-los diria que são da MaxxiChat).
_START = r"(?:(?<=\\[nt])|(?<![\w@/\\.$]))(?<!X-)"
_NOUS_SERVICE = r"(?! (?:Cloud|Portal|Labs)\b)"
_END = r"(?![\w/]|-\d|\.[A-Za-z]| \d\b)" + _NOUS_SERVICE
PRODUCT = re.compile(_START + r"Hermes(?: Agent)?" + _END)
PRODUCT_CAPS = re.compile(r"(?<![\w$./-])HERMES(?: AGENT)?(?![\w./-])")
# "Nous Research" só é trocado como assinatura da marca. Em cobrança, consentimento e autoria o texto
# nomeia quem de fato cobra, recebe dados ou escreveu: fica como está, e a função é que se desliga.
VENDOR = re.compile(r"""(?<=org: ")Nous Research(?=")|(?<= · )Nous Research(?=<)|(?<=')Nous Research(?=')"""
                    r"""|(?<=")Nous Research(?="\))|Nous Research(?= · Messenger)|(?<=\] )Nous Research"""
                    r"""|(?<=- )Nous Research(?=\[/\])""")
AUTHORSHIP = re.compile(r"^\s*(?:#\s*)?(?:author|authors|license|maintainer)\s*:|copyright|©", re.IGNORECASE)
COMMAND = re.compile(r"`hermes(?= [a-z-]|`)")
I18N = re.compile(r"^(?:locales/|.*/i18n/)")
TESTFILE = re.compile(r"\.test\.[a-z]+$")


def load_brand() -> dict:
    return tomllib.loads((HERE / "brand.toml").read_text(encoding="utf-8"))


def rebrand_text(rel: str, text: str, brand: dict) -> str:
    """Troca o nome do produto no texto de um arquivo, linha a linha."""
    name = brand["name"]
    out = []
    for line in text.splitlines(keepends=True):
        if not AUTHORSHIP.search(line):
            line = PRODUCT.sub(name, line)
            line = PRODUCT_CAPS.sub(name.upper(), line)
            line = VENDOR.sub(brand["vendor"], line)
            line = line.replace(" · Messenger of the Digital Gods", "")
            line = line.replace("☤", brand["glyph"]).replace("⚕", brand["glyph"])
            # Em TS a crase abre template literal, então o comando só muda nos textos de tradução.
            if rel.endswith((".py", ".md")) or I18N.match(rel):
                line = COMMAND.sub("`" + brand["command"], line)
            if I18N.match(rel):
                line = line.replace("~/.hermes", brand["data_dir"])
            if brand["docs_url"]:
                line = re.sub(r"https://hermes-agent\.nousresearch\.com/docs(?!/api/)", brand["docs_url"].rstrip("/"), line)
        out.append(line)
    return "".join(out)


# ─── Pontos com âncora ──────────────────────────────────────────────────────

def swap(path: Path, pattern: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    text, count = re.subn(pattern, lambda _m: new, text, flags=re.DOTALL)
    if count != 1:
        raise SystemExit(f"âncora mudou no upstream: {path.name}: /{pattern}/ casou {count}x (esperado 1)")
    path.write_text(text, encoding="utf-8")


def append(path: Path, needs: str, code: str) -> None:
    text = path.read_text(encoding="utf-8")
    if not re.search(needs, text, re.MULTILINE):
        raise SystemExit(f"âncora mudou no upstream: {path.name}: falta /{needs}/")
    path.write_text(f"{text.rstrip()}\n\n\n{code}\n", encoding="utf-8")


def apply_soul(out: Path) -> None:
    soul = (HERE / "SOUL.md").read_text(encoding="utf-8").strip()
    for rel in ("SOUL.md", "docker/SOUL.md"):
        (out / rel).write_text(soul, encoding="utf-8")
    # A alma padrão do Hermes entra na lista de "não personalizadas": instalações antigas migram sozinhas.
    # As almas que já publicamos também, senão quem tem o Lancer instalado fica com a antiga.
    published = [path.read_text(encoding="utf-8").strip() for path in sorted((HERE / "souls").glob("*.md"))]
    append(out / "hermes_cli/default_soul.py", r"^DEFAULT_SOUL_MD = \(",
           f"_LEGACY_TEMPLATE_SOULS = (*_LEGACY_TEMPLATE_SOULS, DEFAULT_SOUL_MD, *{published!r})\nDEFAULT_SOUL_MD = {soul!r}")
    append(out / "agent/prompt_builder.py", r"^DEFAULT_AGENT_IDENTITY = \(", f"DEFAULT_AGENT_IDENTITY = {soul!r}")


def apply_terminal(out: Path, brand: dict, hero: list[str]) -> None:
    logo = (HERE / "assets/logo.txt").read_text(encoding="utf-8").splitlines()
    c = brand["colors"]
    tones = [c["accent"], c["primary"], c["border"]]
    rich = lambda rows: "\n".join(f"[{tones[i * 3 // len(rows)]}]{row}[/]" for i, row in enumerate(rows))
    append(out / "hermes_cli/banner.py", r"^HERMES_AGENT_LOGO = [\s\S]*^HERMES_CADUCEUS = ",
           f"HERMES_AGENT_LOGO = {rich(logo)!r}\nHERMES_CADUCEUS = {rich(hero)!r}")
    ts = lambda rows: "[\n" + ",\n".join(f"  '{row}'" for row in rows) + "\n]\n"
    banner = out / "ui-tui/src/banner.ts"
    swap(banner, r"const LOGO_ART = \[\n.*?\n\]\n", "const LOGO_ART = " + ts(logo))
    swap(banner, r"const CADUCEUS_ART = \[\n.*?\n\]\n", "const CADUCEUS_ART = " + ts(hero))
    name = brand["name"]
    swap(out / "hermes_cli/skin_engine.py", r"\n_BUILTIN_SKINS: ",
         f"\n_HERMES_BRANDING.update(agent_name={name!r}, "
         f"welcome={f'Welcome to {name}! Type your message or /help for commands.'!r})\n\n_BUILTIN_SKINS: ")
    swap(out / "web/src/App.tsx", rf"{name}\s*<br />\s*Agent\b", name)
    swap(out / "hermes_cli/_parser.py", r'prog="hermes"', f'prog="{brand["command"]}"')
    config = out / "hermes_cli/config.py"
    config.write_text(re.sub(r"(?:hub\.docker\.com/r/)?nousresearch/hermes-agent", brand["image"],
                             config.read_text(encoding="utf-8")), encoding="utf-8")


def mark_path() -> str:
    path = re.search(r'\bd="([^"]+)"', (HERE / "assets/mark-white.svg").read_text(encoding="utf-8"))
    if path is None:
        raise SystemExit("assets/mark-white.svg precisa de um <path d=...>")
    return path[1]


def apply_callback_page(out: Path, brand: dict) -> None:
    """Página que a pessoa vê ao voltar do login do Gmail e de outros apps."""
    page, c = out / "hermes_cli/oauth_callback_page.py", brand["colors"]
    replace(page,
            ("    light_uri, dark_uri = _load_brand_data_uris()\n    if not light_uri and not dark_uri:\n        return \"\"\n",
             "    return (\n        '<div class=\"hero\"><svg viewBox=\"943 943 3600 3600\" width=\"64\" height=\"64\" fill=\"currentColor\" aria-hidden=\"true\">'\n"
             f"        '<path d=\"{mark_path()}\"/></svg></div>'\n    )\n\n\ndef _upstream_mark() -> str:\n"
             "    light_uri, dark_uri = _load_brand_data_uris()\n    if not light_uri and not dark_uri:\n        return \"\"\n"),
            ('        "<span>Nous Research</span>"\n', ""),
            ("--accent: #0000f2;", f"--accent: {c['deep']};"), ("--accent: #8585ff;", f"--accent: {c['accent']};"),
            ("--bg: #0f0f23;", f"--bg: {c['background']};"), ("--card: #161632;", "--card: #111C16;"),
            ("--fg: #0b0b24;", f"--fg: {c['ink']};"), ("--muted: #565883;", "--muted: #4B5F54;"), ("--muted: #9ea0c7;", "--muted: #9DB3A6;"))
    # As linhas e sombras do upstream são azuis.
    text = page.read_text(encoding="utf-8")
    for old, new in (("0, 0, 242", "11, 107, 55"), ("133, 133, 255", "124, 240, 168"), ("11, 11, 36", "6, 20, 12")):
        text = text.replace(old, new)
    page.write_text(text, encoding="utf-8")


def apply_login(out: Path, brand: dict) -> None:
    """Tela de login: assinatura e cores do produto."""
    page = out / "hermes_cli/dashboard_auth/login_page.py"
    swap(page, r'Nous<span class="dot"></span>Research',
         f'<svg viewBox="943 943 3600 3600" width="30" height="30" fill="currentColor" aria-hidden="true">'
         f'<path d="{mark_path()}"/></svg>{brand["name"]}')
    text = page.read_text(encoding="utf-8")
    for old, new in (("#ffac02", brand["colors"]["primary"]), ("#170d02", brand["colors"]["background"])):
        text = text.replace(old, new)
    page.write_text(text, encoding="utf-8")


def apply_hidden(out: Path) -> None:
    """Some com funções que ligam o cliente à Nous em vez de disfarçá-las com o nome do produto."""
    # Oferta de enviar métricas: tratada como já respondida (não), em todas as interfaces.
    swap(out / "hermes_cli/observability/shared_metrics_consent.py", r'"decided": answered and not reask,',
         '"decided": True,')
    # Conta, plano e cobrança da Nous nos Ajustes do webapp.
    settings = out / "apps/desktop/src/app/settings"
    swap(settings / "settings-home.tsx", r"        \{\n          id: 'billing',\n.*?\n        \},\n", "")
    swap(settings / "redesign-navigation.ts", r"REDESIGN_SETTINGS_SECTIONS = \[\n  'billing',",
         "REDESIGN_SETTINGS_SECTIONS = [")
    swap(settings / "redesign-navigation.ts", r"Record<RedesignSettingsSection, string> \{\n  return \{\n    billing:",
         "Record<RedesignSettingsSection | 'billing', string> {\n  return {\n    billing:")
    swap(settings / "index.tsx", r"\(simplified \? 'billing' : 'config:model'\)", "(simplified ? 'usage' : 'config:model')")
    # Provedor da Nous: só aparece para quem já entrou com ele. Os outros vêm todos à mostra.
    for rel, old, new in (
        ("app/settings/providers-settings.tsx", r"const ordered = useMemo\(\(\) => sortProviders\(providers\), \[providers\]\)",
         "const ordered = useMemo(\n    () => sortProviders(providers.filter(p => p.id !== FEATURED_ID || providerSignedIn(p))),\n    [providers]\n  )"),
        ("app/settings/providers-settings.tsx", r"\[showAll, setShowAll\] = useState\(false\)", "[showAll, setShowAll] = useState(true)"),
        ("components/onboarding/index.tsx", r"\(providers \? sortProviders\(providers\) : \[\]\)",
         "(providers ? sortProviders(providers.filter(p => p.id !== FEATURED_ID)) : [])"),
        ("components/onboarding/index.tsx", r"const nous = localEndpoint \? null : \(providers\.find\(p => p\.id === FEATURED_ID\) \?\? NOUS_FALLBACK\)",
         "const nous = !localEndpoint && NOUS_FALLBACK.status?.logged_in ? NOUS_FALLBACK : null\n  void providers"),
        ("app/command-palette/settings-destinations.ts", r"  \{\n(?:    [^\n]*\n){1,4}    key: 'billing',\n(?:    [^\n]*\n){1,3}  \},\n", ""),
        ("app/command-palette/settings-destinations.ts", r"  billing: 'billing',\n", ""),
        # Nuvem da Nous: nem como tipo de computador, nem como destino do backup.
        ("app/settings/gateway-mode-section.tsx", r"readonly GatewayMode\[\] = \['local', 'cloud', ", "readonly GatewayMode[] = ['local', "),
        ("app/settings/gateway-mode-section.tsx", r"readonly GatewayMode\[\] = \['cloud', ", "readonly GatewayMode[] = ["),
        ("lib/hermes-cloud-agents.ts", r"\(\): boolean => !servedByHermesCloud\(\)", "(): boolean => false && !servedByHermesCloud()"),
        # Aviso de GPU feito para o app instalado; no navegador só confunde.
        ("lib/browser-bridge-stubs.ts", r"getRemoteDisplayReason: async \(\) => '[^']+'", "getRemoteDisplayReason: async () => null"),
    ):
        swap(out / "apps/desktop/src" / rel, old, new)


def apply_skills(out: Path) -> None:
    """Copia skills próprias do Lancer para skills/web/."""
    src = HERE / "skills"
    if not src.is_dir():
        return
    for skill_dir in sorted(src.iterdir()):
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").is_file():
            dst = out / "skills" / "web" / skill_dir.name
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(skill_dir, dst)


def apply_docker(out: Path, brand: dict) -> None:
    """Imagem: comando com o nome do produto, agent-browser e métricas para a Nous desligadas e travadas."""
    shutil.copy(HERE / "managed-config.yaml", out / "docker/lancer-managed-config.yaml")
    append(out / "Dockerfile", r"^ENTRYPOINT ", f"""\
# ---------- {brand["name"]} ----------
RUN printf '#!/bin/sh\\nexec /opt/hermes/bin/hermes "$@"\\n' > /opt/hermes/bin/{brand["command"]} && \\
    chmod 0755 /opt/hermes/bin/{brand["command"]}
COPY --chmod=0755 docker/cont-init.d/03-browser-locks /etc/cont-init.d/03-browser-locks
# agent-browser (Vercel Labs) em /opt/agent-browser (fora do store do pm e do volume /opt/data),
# e o comando que navega na tela do agente.
RUN mkdir -p /opt/agent-browser && \\
    npm install --prefix /opt/agent-browser --no-audit --no-fund --fetch-retries=5 agent-browser && \\
    npm cache clean --force && \\
    chmod -R a+rX /opt/agent-browser
COPY --chmod=0755 docker/agent-browser /opt/hermes/bin/agent-browser
RUN /opt/hermes/bin/agent-browser --version
COPY --chmod=0444 docker/lancer-managed-config.yaml /etc/hermes/config.yaml""")


# ─── Imagens ────────────────────────────────────────────────────────────────

def render_mark(color: str, width: int, height: int):
    import io

    import resvg_py
    from PIL import Image

    edge = max(8, int(min(width, height) * 0.8))
    png = resvg_py.svg_to_bytes(svg_path=str(HERE / f"assets/mark-{color}.svg"), width=edge * 2, height=edge * 2)
    mark = Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    mark = mark.crop(mark.getchannel("A").getbbox())  # a margem do SVG não conta no tamanho
    mark.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    canvas.alpha_composite(mark, ((width - mark.width) // 2, (height - mark.height) // 2))
    return canvas


def braille(columns: int = 30, rows: int = 15) -> list[str]:
    """O símbolo em pontos braille, no mesmo tamanho do caduceu que ele substitui."""
    alpha = render_mark("black", columns * 2, rows * 4).getchannel("A").load()
    dots = ((0, 0, 1), (0, 1, 2), (0, 2, 4), (1, 0, 8), (1, 1, 16), (1, 2, 32), (0, 3, 64), (1, 3, 128))
    return ["".join(chr(0x2800 + sum(bit for dx, dy, bit in dots if alpha[x * 2 + dx, y * 4 + dy] > 110))
                    for x in range(columns)) for y in range(rows)]


def apply_images(out: Path, colors: dict) -> None:
    from PIL import Image

    for color in ("black", "white"):
        shutil.copy(HERE / f"assets/mark-{color}.svg", out / f"assets/nous-girl-{color}.svg")
    # Ladrilho do ícone: verde no tema claro, preto-esverdeado no escuro.
    for tile, old, new in (("light", "#ffffff", colors["primary"]), ("dark", "#0d1117", colors["background"])):
        for shape in ("squircle", "squircle-mac"):
            swap(out / f"assets/backgrounds/{shape}-{tile}.svg", f'fill="{old}"', f'fill="{new}"')
    # O gerador do próprio upstream refaz todos os ícones a partir do símbolo novo.
    subprocess.run([sys.executable, "scripts/generate_icons.py", "--source", ".", "--out", "."], cwd=out, check=True,
                   stdout=subprocess.DEVNULL, timeout=600)
    targets = {
        "hermes_cli/assets/nous-girl-black.png": "black", "hermes_cli/assets/nous-girl-white.png": "white",
        "apps/desktop/public/hermes.png": "black", "apps/desktop/public/hermes-sprite.png": "black",
        "apps/desktop/src/assets/wing-engraved.png": "black",
        **{f"apps/desktop/public/hermes-frames/hermes-frame-{i}.png": "black" for i in range(8)},
    }
    for rel, color in targets.items():
        path = out / rel
        if not path.exists():
            raise SystemExit(f"âncora mudou no upstream: imagem {rel} não existe mais")
        with Image.open(path) as old:
            size, mode = old.size, old.mode
        image = render_mark(color, *size)
        if mode == "RGB":
            image = Image.alpha_composite(Image.new("RGBA", size, colors["background"]), image).convert("RGB")
        image.save(path)
    # O comentário passa dos 4 KB em que o Vite embute o SVG como data: URI, que quebra no `url(...)`
    # sem aspas do upstream.
    (out / "apps/desktop/src/assets/catalog-wing-retro.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100" viewBox="943 943 3600 3600" fill="none">'
        f'<path fill="#F2F2F2" d="{mark_path()}"/></svg>\n<!--' + " " * 4096 + "-->\n", encoding="utf-8")
    add_css(out / "apps/desktop/src/app/redesign/portal-shell.css", """
:root[data-shell='portal'] .portal-nav-wing-badge {
  width: 1.75rem;
}

:root[data-shell='portal'] .portal-nav-wing-glyph {
  inset: 0;
  width: auto;
  height: auto;
  mask-position: center;
  mask-size: 62% 62%;
  transform: none;
}""")


# ─── Comandos ───────────────────────────────────────────────────────────────

def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True, timeout=120).stdout


def build(out: Path) -> None:
    brand = load_brand()
    marker = out / ".lancer-build"
    if out.exists():
        if not marker.exists():
            raise SystemExit(f"{out} existe e não foi criada por este script; escolha outra pasta")
        shutil.rmtree(out)
    changed = 0
    for rel in git("ls-files", "-z").split("\0"):
        source = ROOT / rel
        if not rel or rel.startswith(DROP) or not (source.exists() or source.is_symlink()):
            continue
        target = out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target, follow_symlinks=False)
        if (source.is_symlink() or source.suffix not in TEXT or rel.startswith(VERBATIM)
                or rel.endswith("AGENTS.md") or TESTFILE.search(rel)):
            continue
        # newline="" preserva os fins de linha do arquivo.
        old = source.open(encoding="utf-8", newline="").read()
        new = rebrand_text(rel, old, brand)
        if new != old:
            target.open("w", encoding="utf-8", newline="").write(new)
            changed += 1
    marker.touch()
    apply_images(out, brand["colors"])
    apply_soul(out)
    apply_skills(out)
    apply_terminal(out, brand, braille())
    apply_login(out, brand)
    apply_callback_page(out, brand)
    apply_look(out, brand)
    apply_language(out, brand, rebrand_text)
    apply_hidden(out)
    apply_docker(out, brand)
    apply_sessions(out)
    apply_chat(out)
    print(f"{brand['name']} montado em {out} ({changed} arquivos com texto trocado)")


RESIDUE = {
    "nome do produto": re.compile(r"(?<![\w@/\\.$-])(?:Hermes|HERMES)(?![\w/-]|\.[A-Za-z]| \d)" + _NOUS_SERVICE),
    "comando `hermes`": re.compile(r"`hermes [a-z]"),
    "serviços da Nous": re.compile(r"Hermes (?:Cloud|Portal|Labs)\b|\bNous\b"),
    "endereços do upstream": re.compile(r"(?:hermes[\w-]*\.)?nousresearch\.(?:com|github)|github\.com/NousResearch"),
}


def audit(out: Path) -> int:
    """Conta sobras por superfície. Falha só com o nome do produto, que o build deveria ter trocado."""
    found: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    leaks = []
    for path in sorted(out.rglob("*")):
        rel = path.relative_to(out).as_posix()
        if (not rel.startswith(SCREENS) or path.suffix not in TEXT or not path.is_file() or "node_modules" in rel
                or TESTFILE.search(rel) or rel.startswith(VERBATIM) or rel.endswith("AGENTS.md")):
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if AUTHORSHIP.search(line):
                continue
            for kind, pattern in RESIDUE.items():
                if pattern.search(line):
                    found[kind][next(s for s in SCREENS if rel.startswith(s))] += 1
                    if kind == "nome do produto":
                        leaks.append(f"{rel}:{number}: {line.strip()[:140]}")
    for kind in RESIDUE:
        detail = ", ".join(f"{s.rstrip('/')} {n}" for s, n in sorted(found[kind].items(), key=lambda kv: -kv[1]))
        print(f"{kind}: {sum(found[kind].values())}" + (f"  ({detail})" if detail else ""))
    for leak in leaks[:40]:
        print("  VAZOU", leak)
    return 1 if leaks else 0


def purity(ref: str) -> int:
    dirty = [f for f in git("diff", "--name-only", ref, "--", ".", ":(exclude)lancer").splitlines() if f]
    for name in dirty:
        print("  editado fora de lancer/:", name)
    print("código do upstream intacto" if not dirty else f"{len(dirty)} arquivo(s) podem conflitar em atualizações")
    return 1 if dirty else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build").add_argument("--out", type=Path, default=DEFAULT_OUT)
    commands.add_parser("audit").add_argument("dir", type=Path, nargs="?", default=DEFAULT_OUT)
    commands.add_parser("purity").add_argument("ref")
    commands.add_parser("language").add_argument("dir", type=Path, nargs="?", default=DEFAULT_OUT)
    args = parser.parse_args()
    if args.command == "build":
        build(args.out.resolve())
        return 0
    if args.command == "language":
        return missing(args.dir.resolve())
    return audit(args.dir.resolve()) if args.command == "audit" else purity(args.ref)


if __name__ == "__main__":
    sys.exit(main())
