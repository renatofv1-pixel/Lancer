"""Desenha a arte do Lancer (feixes de luz e pontas de lança) no lugar das ilustrações de fábrica.

Só precisa rodar quando a arte ou as cores mudarem; o resultado fica versionado em lancer/assets/art.
Uso: python lancer/art.py [pasta]   (precisa de numpy e Pillow)
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).parent
COLORS = tomllib.loads((HERE / "brand.toml").read_text(encoding="utf-8"))["colors"]


def rgb(value: str) -> np.ndarray:
    return np.array([int(value[i : i + 2], 16) for i in (1, 3, 5)], float)


GROUND, PRIMARY = rgb(COLORS["background"]) * 0.55, rgb(COLORS["primary"])


class Canvas:
    """Campo de luz 0..1+ em coordenadas de 0 a 1 na largura (altura = proporção)."""

    def __init__(self, width: int, height: int, seed: int):
        self.size = (width, height)
        scale = min(1.0, 1100 / width)
        w, h = round(width * scale), round(height * scale)
        self.ratio = height / width
        self.x, self.y = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / w)
        self.light = np.zeros((h, w))
        self.rng = np.random.default_rng(seed)

    def beam(self, a, b, width, power, fade=1.0):
        """Feixe de `a` até `b`: some aos poucos na direção de `a` e afina na ponta `b`."""
        a, b = np.array(a, float), np.array(b, float)
        d = b - a
        length = np.hypot(*d)
        t = ((self.x - a[0]) * d[0] + (self.y - a[1]) * d[1]) / length**2
        off = np.abs((self.x - a[0]) * d[1] - (self.y - a[1]) * d[0]) / length
        taper = np.clip((1 - t) * 6, 0.0, 1.0)
        body = np.clip(t, 0, 1) ** fade * (t < 1)
        self.light += power * body * np.exp(-((off / (width * (0.15 + 0.85 * taper))) ** 2))

    def glow(self, at, radius, power):
        self.light += power * np.exp(-(((self.x - at[0]) ** 2 + (self.y - at[1]) ** 2) / radius**2))

    def tip(self, at, size, power, angle=0.0):
        """A ponta de lança da marca, com a borda iluminada."""
        shape = np.array([(0, -1), (0.36, 0.28), (0.13, 0.22), (0, 0.52), (-0.13, 0.22), (-0.36, 0.28)]) * size
        c, s = np.cos(angle), np.sin(angle)
        points = shape @ np.array([[c, s], [-s, c]]) + at
        inside = np.zeros(self.light.shape, bool)
        edge = np.full(self.light.shape, 9.0)
        for (x0, y0), (x1, y1) in zip(points, np.roll(points, -1, 0)):
            cross = (y0 > self.y) != (y1 > self.y)
            inside ^= cross & (self.x < (x1 - x0) * (self.y - y0) / ((y1 - y0) or 1e-9) + x0)
            t = np.clip(((self.x - x0) * (x1 - x0) + (self.y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
            edge = np.minimum(edge, np.hypot(self.x - x0 - t * (x1 - x0), self.y - y0 - t * (y1 - y0)))
        self.light = np.where(inside, self.light * 0.15 + power * (0.10 + 0.9 * np.exp(-edge / (size * 0.05))), self.light)
        self.light += power * 0.55 * np.exp(-edge / (size * 0.16)) * ~inside

    def field(self) -> np.ndarray:
        light = 1 - np.exp(-self.light)
        im = Image.fromarray(np.uint8(np.clip(light, 0, 1) * 255)).resize(self.size, Image.Resampling.BICUBIC)
        return np.asarray(im, float) / 255

    def grain(self, amount):
        return self.rng.normal(0, amount, (self.size[1], self.size[0]))


def ramp(light: np.ndarray) -> np.ndarray:
    stops = [(0, GROUND), (0.30, PRIMARY * 0.28), (0.66, PRIMARY), (0.9, PRIMARY * 0.25 + 185), (1, np.full(3, 250.0))]
    xs = [s for s, _ in stops]
    return np.stack([np.interp(light, xs, [c[i] for _, c in stops]) for i in range(3)], -1)


def dark(canvas: Canvas, grain=0.018) -> Image.Image:
    return Image.fromarray(np.uint8(np.clip(ramp(np.clip(canvas.field() + canvas.grain(grain), 0, 1)), 0, 255)))


def on_black(canvas: Canvas) -> Image.Image:
    """Para camadas em `screen`: o preto some."""
    out = ramp(canvas.field()) - GROUND
    return Image.fromarray(np.uint8(np.clip(out, 0, 255)))


def on_white(canvas: Canvas) -> Image.Image:
    """Para camadas em `multiply`: o branco some."""
    light = np.clip(canvas.field() * 0.62, 0, 1)[..., None]
    return Image.fromarray(np.uint8(np.clip(255 - light * (255 - PRIMARY), 0, 255)))


def gray(canvas: Canvas, top=255.0) -> Image.Image:
    return Image.fromarray(np.uint8(np.clip(canvas.field() + canvas.grain(0.01), 0, 1) * top)).convert("RGB")


def ink(canvas: Canvas, color: np.ndarray) -> Image.Image:
    alpha = np.uint8(np.clip(canvas.field(), 0, 1) * 255)
    flat = np.broadcast_to(np.uint8(color), (*alpha.shape, 3))
    return Image.fromarray(np.dstack([flat, alpha]), "RGBA")


def rising(c: Canvas, n=26, center=0.5, spread=0.42, lean=0.10):
    r = c.ratio
    for _ in range(n):
        x = center + c.rng.normal(0, spread / 2)
        top = r * c.rng.uniform(0.05, 0.62)
        c.beam((x - lean * r, r * 1.08), (x, top), c.rng.uniform(0.002, 0.016), c.rng.uniform(0.25, 1.5), 0.6)
    c.glow((center, r * 1.02), 0.34, 0.8)


def fan(c: Canvas, origin, start, stop, n, reach, power=0.9, width=0.006):
    for angle in np.linspace(start, stop, n):
        far = reach * c.rng.uniform(0.72, 1.0)
        end = (origin[0] + np.cos(angle) * far, origin[1] + np.sin(angle) * far)
        c.beam(origin, end, width * c.rng.uniform(0.5, 1.6), power * c.rng.uniform(0.4, 1.1), 0.5)


def ascend(w, h):
    c = Canvas(w, h, 3)
    rising(c)
    c.tip((0.5, c.ratio * 0.40), 0.15, 2.2)
    c.beam((0.5, c.ratio), (0.5, c.ratio * 0.48), 0.007, 2.4, 0.2)
    return c


def cathedral(w, h):
    c = Canvas(w, h, 5)
    fan(c, (0.5, 0.26), np.pi * 0.08, np.pi * 0.92, 25, 1.0, 0.75, 0.010)
    c.glow((0.5, 0.26), 0.13, 1.8)
    c.tip((0.5, 0.30), 0.10, 2.4)
    return c


def forest(w, h):
    c = Canvas(w, h, 7)
    for depth in np.linspace(0.12, 1, 15):
        for side in (-1, 1):
            x = 0.5 + side * depth * 0.52
            foot, top = 0.56 + depth * 0.40, 0.52 - depth * 0.46
            c.beam((x, foot), (x, top), 0.0025 + depth * 0.007, 1.6 * (1.15 - depth), 0.25)
    c.glow((0.5, 0.55), 0.17, 1.5)
    return c


def angel(w, h):
    c = Canvas(w, h, 11)
    for side in (0, 1):
        a, b = (np.pi * 1.08, np.pi * 1.42) if side == 0 else (-np.pi * 0.42, -np.pi * 0.08)
        fan(c, (0.5, c.ratio * 0.82), a, b, 15, 0.52, 1.3, 0.007)
    c.tip((0.5, c.ratio * 0.45), 0.15, 2.4)
    c.glow((0.5, c.ratio * 0.95), 0.20, 1.1)
    return c


def sword(w, h):
    c = Canvas(w, h, 13)
    for off in np.linspace(-0.30, 0.30, 13):
        c.beam((-0.1 + off, 1.1 + off), (0.72 + off + c.rng.uniform(-0.1, 0.1), 0.28 + off), 0.005, 0.5, 1.2)
    c.beam((0.0, 1.0), (0.64, 0.36), 0.012, 2.2, 0.5)
    c.tip((0.70, 0.30), 0.20, 2.6, np.pi / 4)
    return c


def throne(w, h):
    c = Canvas(w, h, 17)
    c.light += 1.1 * np.exp(-(((c.y - 0.66) / 0.012) ** 2)) * np.exp(-(((c.x - 0.5) / 0.34) ** 2))
    c.light += 0.55 * np.exp(-np.clip(c.y - 0.66, 0, None) / 0.07) * (c.y > 0.66) * np.exp(-(((c.x - 0.5) / 0.3) ** 2))
    for x in np.linspace(0.28, 0.72, 9):
        c.beam((x, 0.66), (x, 0.60 - 0.30 * np.exp(-(((x - 0.5) / 0.12) ** 2))), 0.004, 1.5, 0.15)
    c.tip((0.5, 0.27), 0.10, 2.4)
    return c


def lattice(w, h):
    c = Canvas(w, h, 19)
    r = np.hypot(c.x - 0.5, c.y - 0.5)
    angle = np.arctan2(c.y - 0.5, c.x - 0.5)
    for i, radius in enumerate(np.linspace(0.10, 0.44, 8)):
        sweep = 0.5 + 0.5 * np.cos(angle - i * 0.9 - 0.6)
        c.light += 1.6 * sweep**3 * np.exp(-(((r - radius) / 0.0035) ** 2)) + 0.35 * sweep**4 * np.exp(-(((r - radius) / 0.02) ** 2))
    c.tip((0.5, 0.5), 0.085, 2.4, np.pi / 4)
    return c


def feathers(w, h):
    c = Canvas(w, h, 23)
    for i in range(3):
        fan(c, (0.10, 0.76), -np.pi * (0.30 - 0.07 * i), -np.pi * (0.20 - 0.06 * i), 9, 0.98 - 0.17 * i, 2.2, 0.0035)
    return c


def engraving(w, h):
    c = Canvas(w, h, 29)
    r = np.hypot(c.x - 0.5, c.y - c.ratio / 2)
    angle = np.arctan2(c.y - c.ratio / 2, c.x - 0.5)
    rays = np.clip(np.cos(angle * 72), 0, 1) ** 12
    c.light += 0.9 * rays * np.clip((r - 0.10) * 5, 0, 1) * np.exp(-((r / 0.42) ** 4))
    c.light += 0.7 * np.clip(np.cos(r * 420), 0, 1) ** 8 * np.exp(-(((r - 0.20) / 0.05) ** 2))
    c.tip((0.5, c.ratio / 2), 0.13, 1.8)
    return c


def scene(w, h, seed, tip_at=None, lean=0.25, center=0.6):
    c = Canvas(w, h, seed)
    rising(c, 22, center, 0.55, lean)
    if tip_at:
        c.tip(tip_at, 0.12, 2.3, np.arctan(lean))
    return c


def veil(w, h, seed, corner):
    """Faixas do topo das páginas: luz que desce de um canto e acaba antes do texto."""
    c = Canvas(w, h, seed)
    for _ in range(20):
        x = corner + c.rng.normal(0, 0.16)
        c.beam((x + 0.16, -0.03), (x - c.rng.uniform(0.05, 0.16), c.ratio * c.rng.uniform(0.25, 0.62)), c.rng.uniform(0.004, 0.02), c.rng.uniform(0.15, 0.7), 1.0)
    c.light = np.asarray(c.light[::1]) * np.clip(1 - c.y / (c.ratio * 0.72), 0, 1) ** 1.2
    return c


def _ring(x, y, _k, rng):
    side = 1 if rng.random() < 0.5 else -1
    return ((np.hypot(x, y) % 0.36) < 0.18) & (x * y * side > 0)


def _corner(x, y, _k, _rng):
    return ((x > -0.62) & (x < -0.22) & (y < 0.62) & (y > -0.7)) | (
        (y > 0.22) & (y < 0.62) & (x > -0.62) & (x < 0.7 - (0.62 - y)))


SYMBOLS = (
    lambda x, y, k, _: np.abs(x) < np.clip((y + 0.85) * 0.42 * k, 0, None) * (y < 0.35),
    lambda x, y, k, _: (np.abs(((x + y * 0.7) * 2.6 * k) % 1 - 0.5) < 0.22) & (np.hypot(x, y) < 0.82),
    lambda x, y, k, _: (np.abs(x) + np.abs(y) < 0.78 * k) ^ (np.abs(x) + np.abs(y) < 0.40 * k),
    lambda x, y, k, _: (np.hypot(x, y) < 0.74) & (y < x * 0.35 * k),
    lambda x, y, k, _: np.abs(np.abs(x) * 0.9 * k + y) % 0.52 < 0.24,
    _ring,
    _corner,
    lambda x, y, k, _: (np.hypot(x - 0.25 * k, y) < 0.62) ^ (np.hypot(x + 0.25 * k, y) < 0.62),
)


def avatars(cell=160, grid=16) -> Image.Image:
    """256 símbolos geométricos em cinza; a cor de cada agente é aplicada por cima."""
    rng = np.random.default_rng(31)
    sheet = Image.new("L", (cell * grid, cell * grid))
    ax = (np.arange(cell) + 0.5) / cell * 2 - 1
    x0, y0 = np.meshgrid(ax, ax)
    for index in range(grid * grid):
        turn = rng.integers(0, 8) * np.pi / 4
        x, y = x0 * np.cos(turn) - y0 * np.sin(turn), x0 * np.sin(turn) + y0 * np.cos(turn)
        shade = 0.10 + 0.16 * (y + 1) / 2
        kind = (index * 5 + index // grid * 3) % 8
        k = rng.uniform(0.8, 1.2)
        mask = SYMBOLS[kind](x, y, k, rng)
        light = np.where(mask, 0.62 + 0.36 * (1 - (x0 + y0 + 2) / 4), shade)
        art = Image.fromarray(np.uint8(np.clip(light, 0, 1) * 255))
        sheet.paste(art, ((index % grid) * cell, (index // grid) * cell))
    return sheet


def everything() -> dict[str, Image.Image]:
    art = {
        "artwork-ascend": dark(ascend(2200, 1680)),
        "artwork-cathedral": dark(cathedral(2048, 2048)),
        "artwork-forest": dark(forest(2048, 2048)),
        "artwork-angel": dark(angel(2400, 1527)),
        "artwork-sword": dark(sword(2048, 2048)),
        "artwork-throne": dark(throne(2048, 2048)),
        "artwork-lattice": dark(lattice(2048, 2048)),
        "artwork-karborn": gray(engraving(2048, 1509), 60),
        "artwork-wing": ink(feathers(1600, 1600), PRIMARY),
        "artwork-wing-ghost": ink(feathers(1600, 1600), np.full(3, 255.0)),
    }
    for name, image in list(art.items()):
        thumb = image.copy()
        thumb.thumbnail((640, 640))
        art[f"{name}-thumb"] = thumb
    art |= {
        "gateway-mode-cloud": dark(scene(558, 388, 41, center=0.5, lean=0.0)),
        "gateway-mode-local": dark(scene(558, 388, 42, (0.5, 0.28), 0.0, 0.5)),
        "gateway-mode-remote": dark(scene(558, 388, 43, (0.62, 0.26), 0.35, 0.55)),
        "gateway-mode-ssh": dark(scene(279, 194, 44, None, 0.5, 0.6)),
        "light-setup-rider": ink(scene(456, 168, 45, None, 0.5, 0.6), PRIMARY),
        "account-portrait": gray(scene(480, 268, 46, (0.55, 0.24), 0.2, 0.55)),
        "settings-agent-lattice": dark(lattice(960, 960)),
        "sidebar-agent-crt": gray(scene(612, 1329, 47, None, 0.12, 0.6)),
        "agent-avatars-sheet": avatars(),
    }
    for name, seed, corner in (("stream", 51, 0.55), ("tide", 52, 0.82), ("veil", 53, 0.72)):
        size = {"stream": (1920, 732), "tide": (1920, 1005), "veil": (1920, 1072)}[name]
        art[f"page-hero-{name}-dark"] = on_black(veil(*size, seed, corner))
        art[f"page-hero-{name}-light"] = on_white(veil(*size, seed, corner))
    return art


def main() -> None:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "assets/art"
    out.mkdir(parents=True, exist_ok=True)
    for name, image in everything().items():
        image.save(out / f"{name}.avif", quality=62)


if __name__ == "__main__":
    main()
