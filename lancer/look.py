"""Identidade visual do Lancer: cores, letra, ícones, artes e nomes dos temas.

`apply_look` age só na cópia montada por brand.py. Cada troca exige que o ponto exista no upstream:
se ele mudar de lugar, o build para em vez de sair com metade da cara antiga.
"""

from __future__ import annotations

import colorsys
import re
import shutil
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
DESKTOP = "apps/desktop/src"
BRAND_HUE = 142 / 360
HEX = re.compile(r"#([0-9a-fA-F]{6})\b")
CHANNELS = re.compile(r"\b(\d{1,3}) (\d{1,3}) (\d{1,3})(?=(?: /|\)|;))")

# Arquivos cujo azul é o da marca da Nous. Os demais azuis do produto (GitHub, Linear, gráficos) têm
# significado próprio e ficam.
BLUE_FILES = (
    f"{DESKTOP}/app/redesign/tokens/raw.css", f"{DESKTOP}/themes/portal.ts", f"{DESKTOP}/themes/accents.ts",
    f"{DESKTOP}/lib/portal-profile-color.ts", f"{DESKTOP}/lib/boot-failure.ts", f"{DESKTOP}/lib/wing-breeze/portal-ink.ts",
    f"{DESKTOP}/lib/wing-breeze/engine.ts", f"{DESKTOP}/store/portal-accent.ts", f"{DESKTOP}/app/settings/billing/tier-art.tsx",
    f"{DESKTOP}/components/free-tier/plan-limit.css",
)
STYLES_BLUES = ("#0053fd", "#f8faff", "#f3f7ff", "#0000f2")


def _linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _luminance(rgb) -> float:
    return sum(weight * _linear(channel) for weight, channel in zip((0.2126, 0.7152, 0.0722), rgb))


def green(r: int, g: int, b: int) -> tuple[int, int, int]:
    """O mesmo tom em verde, com a mesma luminância: todo contraste já conferido no upstream continua valendo."""
    rgb = (r / 255, g / 255, b / 255)
    hue, _light, sat = colorsys.rgb_to_hls(*rgb)
    if not (205 / 360 <= hue <= 252 / 360) or max(rgb) - min(rgb) < 0.02:
        return r, g, b
    target, low, high = _luminance(rgb), 0.0, 1.0
    for _ in range(24):
        middle = (low + high) / 2
        low, high = (middle, high) if _luminance(colorsys.hls_to_rgb(BRAND_HUE, middle, sat * 0.8)) < target else (low, middle)
    red, green_, blue = (round(c * 255) for c in colorsys.hls_to_rgb(BRAND_HUE, low, sat * 0.8))
    return red, green_, blue


def green_text(text: str) -> str:
    def hexa(m: re.Match) -> str:
        value = m[1]
        return "#" + bytes(green(*bytes.fromhex(value))).hex()

    def channels(m: re.Match) -> str:
        rgb = tuple(int(c) for c in m.groups())
        return " ".join(map(str, green(*rgb))) if max(rgb) < 256 else m[0]

    return CHANNELS.sub(channels, HEX.sub(hexa, text))


def edit(path: Path, change) -> None:
    old = path.read_text(encoding="utf-8")
    new = change(old)
    if new == old:
        raise SystemExit(f"âncora mudou no upstream: nada a trocar em {path.name}")
    path.write_text(new, encoding="utf-8")


def replace(path: Path, *pairs: tuple[str, str]) -> None:
    def change(text: str) -> str:
        for old, new in pairs:
            if old not in text:
                raise SystemExit(f"âncora mudou no upstream: {path.name}: falta {old!r}")
            text = text.replace(old, new)
        return text

    edit(path, change)


def add_css(path: Path, css: str) -> None:
    edit(path, lambda text: f"{text.rstrip()}\n\n/* Lancer */\n{css.strip()}\n")


def apply_colors(out: Path, c: dict) -> None:
    for rel in BLUE_FILES:
        edit(out / rel, green_text)
    edit(out / f"{DESKTOP}/styles.css", lambda text: re.sub(
        "|".join(STYLES_BLUES), lambda m: green_text(m[0]), text))
    # Paletas clássicas da Nous (`nous` e `nous-alt`): só esses blocos.
    edit(out / "apps/shared/src/theme-presets.ts", lambda text: re.sub(
        r"const NOUS_ALT_BLUE = .*?NOUS_ALT_CREAM|\n  nous: \{\n.*?\n  \},\n|\n  'nous-alt': \{\n.*?\n  \},?\n",
        lambda m: green_text(m[0]), text, flags=re.DOTALL))
    # A marca: verde claro com texto escuro em cima. O "verde" da paleta de cores vira o azul, que ficou vago.
    add_css(out / f"{DESKTOP}/app/redesign/tokens/raw.css", f"""
:root[data-shell='portal'] {{
  --portal-raw-accent: {c["primary"]};
  --portal-raw-accent-on: {c["ink"]};
  --portal-raw-accent-ink-light: {c["deep"]};
  --portal-raw-accent-ink-dark: {c["accent"]};
  --portal-raw-spectrum-red: {c["accent"]};
  --portal-raw-spectrum-yellow: #c9f56b;
}}

:root[data-shell='portal'][data-portal-accent='green'] {{
  --portal-raw-accent: #1d4ed8;
  --portal-raw-accent-on: var(--portal-raw-white);
  --portal-raw-accent-ink-light: #1d4ed8;
  --portal-raw-accent-ink-dark: #8fb4ff;
}}""")
    add_css(out / f"{DESKTOP}/app/redesign/tokens/color.css", f"""
:root[data-shell='portal'] {{
  --portal-orb-mask-blue: {c["border"]};
  --portal-orb-mask-green: #1d4ed8;
}}

:root[data-shell='portal']:not(.dark) {{
  --portal-orb-mask-blue: {c["deep"]};
  --portal-orb-mask-green: #1d4ed8;
}}""")
    add_css(out / f"{DESKTOP}/app/discovery/discovery.css", f"""
:root[data-shell='portal'] .discovery-theme-color {{
  --discovery-swatch: {c["primary"]};
}}

:root[data-shell='portal'] .discovery-theme-color[data-accent='green'] {{
  --discovery-swatch: #1d4ed8;
}}""")
    swatches = out / f"{DESKTOP}/lib/portal-profile-color.ts"
    replace(swatches, ("at: 240,", "at: 142,"), ("at: 150,", "at: 220,"), ("label: 'Blue'", "label: 'Lancer'"),
            ("label: 'Green'", "label: 'Blue'"), ("hue: '#00f279'", "hue: '#1d4ed8'"), ("solid: '#007a3d'", "solid: '#1d4ed8'"))
    names = re.compile(r"(\n +blue: ')([^']+)('(?:(?!\n +blue: ').)*?\n +green: ')([^']+)(')", re.DOTALL)
    edit(out / f"{DESKTOP}/app/discovery/first-time-copy.ts",
         lambda text: names.sub(lambda m: m[1] + m[4] + m[3] + m[2] + m[5], text))
    page = out / f"{DESKTOP}/../index.html"
    replace(page, ("'#111111'", f"'{c['background']}'"), ('content="#0a0a0a"', f'content="{c["background"]}"'))


def apply_type(out: Path) -> None:
    fonts, desktop = HERE / "assets/fonts", out / "apps/desktop"
    for name in ("Archivo.woff2", "ArchivoDisplay.woff2"):
        shutil.copy(fonts / name, desktop / "src/fonts" / name)
    for name in ("MonaSans", "Oswald"):
        (desktop / f"src/fonts/{name}.ttf").unlink()
        (desktop / f"public/licenses/fonts/{name}-OFL.txt").unlink()
    shutil.copy(fonts / "Archivo-OFL.txt", desktop / "public/licenses/fonts/Archivo-OFL.txt")
    tokens = desktop / "src/app/redesign/tokens/type.css"
    replace(tokens, ("fonts/Oswald.ttf') format('truetype')", "fonts/ArchivoDisplay.woff2') format('woff2')"),
            ("fonts/MonaSans.ttf') format('truetype')", "fonts/Archivo.woff2') format('woff2')"),
            ("'Oswald'", "'Archivo Display'"), ("'Mona Sans'", "'Archivo'"),
            # A letra de título é larga: um passo a menos em cada tamanho.
            ("--portal-type-display-xl-size: 2.5rem", "--portal-type-display-xl-size: 2.125rem"),
            ("--portal-type-display-lg-size: 1.875rem", "--portal-type-display-lg-size: 1.5rem"),
            ("--portal-type-display-md-size: 2.25rem", "--portal-type-display-md-size: 1.75rem"),
            ("--portal-type-tray-title-size: 1.75rem", "--portal-type-tray-title-size: 1.375rem"),
            ("--portal-tracking-title: -1px", "--portal-tracking-title: -0.02em"),
            ("--portal-weight-regular: 500", "--portal-weight-regular: 450"))
    replace(desktop / "src/components/gateway-connecting-overlay.css", ("'Oswald'", "'Archivo Display'"))
    replace(desktop / "src/themes/portal.ts", ('"Mona Sans"', '"Archivo"'))
    replace(desktop / "index.html", ("Oswald.ttf", "ArchivoDisplay.woff2"), ("MonaSans.ttf", "Archivo.woff2"),
            ('type="font/ttf"', 'type="font/woff2"'))
    google = "family=Mona+Sans:wght@200..900&amp;family=Oswald:wght@200..700"
    archivo = (google, "family=Archivo:wght@100..900")
    replace(out / "web/index.html", archivo)
    replace(out / "hermes_cli/dashboard_auth/login_page.py", archivo, ("'Mona Sans'", "'Archivo'"), ("'Oswald'", "'Archivo'"))
    replace(out / "web/src/index.css", ("'Oswald'", "'Archivo'"), ('"Mona Sans"', '"Archivo"'))
    replace(out / "web/src/themes/presets.ts", ('"Mona Sans"', '"Archivo"'))


def apply_icons(out: Path) -> None:
    names = tomllib.loads((HERE / "icons.toml").read_text(encoding="utf-8"))
    kept = []

    def line(m: re.Match) -> str:
        if m[1] not in names:
            kept.append(m[1])
            return m[0]
        return f"import {{ Icon{names[m[1]]} as Px{m[1]} }} from '@tabler/icons-react'"

    def change(text: str) -> str:
        text = re.sub(r"import \{ (\w+) as Px\1 \} from 'pixelarticons/react/\w+\.js'", line, text)
        # Glifos que o upstream desenha à mão na grade de pixels.
        imports = []
        for name in re.findall(r"\nconst Px(\w+): ComponentType", text):
            if name not in names:
                kept.append(name)
                continue
            text, _ = re.subn(rf"\nconst Px{name}: ComponentType.*?\n  \)\n", "\n", text, count=1, flags=re.DOTALL)
            imports.append(f"import {{ Icon{names[name]} as Px{name} }} from '@tabler/icons-react'\n")
        return "".join(imports) + text

    edit(out / f"{DESKTOP}/lib/pixel-icon-registry.ts", change)
    if kept:
        print("ícones novos no upstream, ainda com o desenho original:", ", ".join(kept))
    # Traço mais fino que o padrão, no peso da letra; ícone cheio não tem traço.
    replace(out / f"{DESKTOP}/components/ui/pixel-icon.tsx", ("      focusable=\"false\"\n", "      focusable=\"false\"\n      strokeWidth={1.75}\n"))
    robot = ('<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 24 24" fill="none" stroke="white" '
             'stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M6 6a2 2 0 0 1 2 -2h8a2 2 0 0 1 2 2v4'
             'a2 2 0 0 1 -2 2h-8a2 2 0 0 1 -2 -2l0 -4"/><path d="M12 2v2"/><path d="M9 12v9"/><path d="M15 12v9"/>'
             '<path d="M5 16l4 -2"/><path d="M15 14l4 2"/><path d="M9 18h6"/><path d="M10 8v.01"/><path d="M14 8v.01"/></svg>\n')
    for name in ("figma-rail-robot", "figma-agent-robot"):
        path = out / f"{DESKTOP}/assets/{name}.svg"
        edit(path, lambda _old: robot.format(s=20))


def apply_art(out: Path) -> None:
    from PIL import Image

    for source in sorted((HERE / "assets/art").iterdir()):
        for folder in (f"{DESKTOP}/assets", f"{DESKTOP}/assets/tiers"):
            target = out / folder / source.name
            if target.exists():
                break
        else:
            raise SystemExit(f"âncora mudou no upstream: imagem {source.name} não existe mais")
        with Image.open(source) as new, Image.open(target) as old:
            # Caixas do CSS dependem da proporção original; as miniaturas só precisam cobrir o cartão.
            if "thumb" not in source.name and abs(new.width / new.height - old.width / old.height) > 0.02:
                raise SystemExit(f"{source.name}: proporção mudou no upstream ({old.size}); refaça com lancer/art.py")
        shutil.copy(source, target)


def apply_names(out: Path, name: str) -> None:
    """Nomes de tema e de cor que ainda citavam a Nous."""
    themes = out / f"{DESKTOP}/themes"
    replace(themes / "portal.ts", ("label: 'Hermes Portal'", f"label: '{name}'"), ("Portal typography and", "Archivo type and"))
    replace(themes / "presets.ts", ("label: 'Nous',", f"label: '{name} Clean',"), ("label: 'Nous Alt',", f"label: '{name} Alt',"),
            ("GitHub chrome, Nous blue accent", f"Neutral chrome, {name} green accent"),
            ("Glass neutrals, cream on mission-blue", "Glass neutrals, cream on deep green"))
    replace(themes / "accents.ts", ("name: 'Nous blue'", f"name: '{name} green'"))


def apply_dashboard(out: Path, c: dict, name: str) -> None:
    replace(out / "web/src/themes/presets.ts",
            (f'label: "{name} Teal"', f'label: "{name}"'),
            (f"Classic dark teal — the canonical {name} look", f"{name} green on near-black"),
            ('background: { hex: "#041c1c", alpha: 1 }', f'background: {{ hex: "{c["background"]}", alpha: 1 }}'),
            ('midground: { hex: "#ffe6cb", alpha: 1 }', 'midground: { hex: "#e3f5e9", alpha: 1 }'),
            ("rgba(255, 189, 56, 0.35)", "rgba(34, 197, 94, 0.30)"))


def apply_look(out: Path, brand: dict) -> None:
    colors, name = brand["colors"], brand["name"]
    apply_colors(out, colors)
    apply_type(out)
    apply_icons(out)
    apply_art(out)
    apply_names(out, name)
    apply_dashboard(out, colors, name)
