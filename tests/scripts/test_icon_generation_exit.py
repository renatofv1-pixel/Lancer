"""Icon generation reports per-target failures without hiding later targets."""
import importlib.util
import io
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest
from defusedxml import ElementTree as SafeET
from PIL import Image


@pytest.mark.parametrize("bom", [b"", b"\xef\xbb\xbf"])
@pytest.mark.parametrize("editor_export", [False, True])
def test_svg_readers_accept_bom_without_rewriting_assets(tmp_path, monkeypatch, bom, editor_export):
    monkeypatch.setitem(sys.modules, "resvg_py", ModuleType("resvg_py"))
    script = Path(__file__).resolve().parents[2] / "scripts/generate_icons.py"
    spec = importlib.util.spec_from_file_location("icon_readers_under_test", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    path = tmp_path / "art.svg"
    element = '<path d="M0 0 L1 1" aria-label="café 東京"/>'
    declaration = '<?xml version="1.0" encoding="UTF-8"?>\n' if editor_export else ""
    namespaces = ' xmlns="http://www.w3.org/2000/svg" xmlns:editor="urn:editor"'
    metadata = '<editor:namedview editor:zoom="1"/>' if editor_export else ""
    document = f'<svg{namespaces} viewBox="0 0 20 30">{metadata}{element}</svg>'
    raw = bom + (declaration + document).encode("utf-8")
    path.write_bytes(raw)
    art = SimpleNamespace(marks={"black": path}, paths={}, backgrounds=tmp_path, colors=None)
    assert module.mark_path(art, "black") == element
    inner, width, height = module.background_inner(art, path.name)
    composed = SafeET.fromstring(f'<svg xmlns="http://www.w3.org/2000/svg">{inner}</svg>')
    assert (width, height) == (20, 30)
    assert [ET.tostring(child) for child in composed] == [
        ET.tostring(child) for child in SafeET.fromstring(document)
    ]
    assert path.read_bytes() == raw
    path.write_bytes(bom + b"<svg/>")
    art.paths.clear()
    with pytest.raises(AssertionError, match="no <path>"):
        module.mark_path(art, "black")
    with pytest.raises(AssertionError, match="viewBox"):
        module.background_inner(art, path.name)


@pytest.mark.parametrize("failure", [None, "render", "directory", "verify"])
def test_write_status_includes_every_target(tmp_path, monkeypatch, capsys, failure):
    # The renderer is build-only. This test injects failures at its byte boundary.
    monkeypatch.setitem(sys.modules, "resvg_py", ModuleType("resvg_py"))
    script = Path(__file__).resolve().parents[2] / "scripts" / "generate_icons.py"
    spec = importlib.util.spec_from_file_location("icon_generator_under_test", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path / "immutable source"
    source.mkdir()
    monkeypatch.setattr(module, "IconArt", lambda root: root)
    monkeypatch.setattr(sys, "argv", [str(script), "--source", str(source), "--out", str(tmp_path)])

    image = io.BytesIO()
    Image.new("RGBA", (2, 2), (0, 0, 0, 0)).save(image, "PNG")
    good_bytes = image.getvalue()
    first = "blocked/icon.png" if failure == "directory" else "first.png"
    if failure == "directory":
        (tmp_path / "blocked").write_text("not a directory", encoding="utf-8")
    monkeypatch.setattr(module, "TARGETS", [(first, "png", "first"), ("last.png", "png", "last")])

    def target_bytes(art, kind, target):
        assert art == source
        assert not list(source.iterdir())
        if target == "first":
            if failure == "render":
                raise RuntimeError("injected render failure")
            if failure == "verify":
                return b"not an image"
        return good_bytes

    monkeypatch.setattr(module, "target_bytes", target_bytes)
    code = 0
    try:
        module.main()
    except SystemExit as stopped:
        code = stopped.code
    assert bool(code) is (failure is not None)
    assert (tmp_path / "last.png").read_bytes() == good_bytes
    output = capsys.readouterr().out
    assert "last.png: PNG (2, 2)" in output
    assert ("FAILED" in output) is (failure is not None)


@pytest.mark.parametrize("platform", ["", "mac-"])
@pytest.mark.parametrize("appearance,color", [("light", "black"), ("dark", "white")])
@pytest.mark.parametrize("colors", [None, ("#f5cc32", "#443808"), ("#e34850", "#4a1117")])
def test_icon_mark_sits_centered_on_the_plain_tile(monkeypatch, platform, appearance, color, colors):
    """The tile keeps the background's own geometry and fill with no stroke
    (the ring is disabled); the mark is centered inside it, never cropped, and
    stays clear of the commit badge."""
    monkeypatch.setitem(sys.modules, "resvg_py", ModuleType("resvg_py"))
    source = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("icon_geometry_under_test", source / "scripts/generate_icons.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    art = SimpleNamespace(
        backgrounds=source / "assets/backgrounds", colors=colors, commit="0123456",
        bboxes={color: (0, 0, 100, 90)}, paths={color: '<path d="M 0 0 L 100 0 L 100 90 L 0 90 z"/>'},
    )
    name = f"squircle-{platform}{appearance}.svg"
    ns = {"svg": "http://www.w3.org/2000/svg"}
    original = SafeET.parse(art.backgrounds / name).find("svg:rect", ns)
    result = SafeET.fromstring(module.compose_svg(art, color, name))
    tile = result.find("svg:rect", ns)
    assert original is not None and tile is not None
    geometry = tuple(float(original.attrib[key]) for key in ("x", "y", "width", "height", "rx"))
    assert tuple(float(tile.attrib[key]) for key in ("x", "y", "width", "height", "rx")) == geometry
    assert tile.get("stroke") is None and tile.get("stroke-width") is None
    expected_fill = (colors or ("#ffffff", module.DARK_HEX))[appearance == "dark"]
    assert tile.get("fill") == expected_fill
    clip = result.find("svg:defs/svg:clipPath/svg:rect", ns)
    assert clip is not None
    assert tuple(float(clip.attrib[key]) for key in ("x", "y", "width", "height", "rx")) == geometry
    group = result[-1]
    badge, mark = group
    assert badge.tag == f"{{{ns['svg']}}}g" and mark.tag == f"{{{ns['svg']}}}svg"
    assert mark.get("preserveAspectRatio") == "xMidYMid meet"
    x, y, width, height, _ = geometry
    mx, my, mw, mh = (float(mark.attrib[key]) for key in ("x", "y", "width", "height"))
    assert (mx + mw / 2, my + mh / 2) == pytest.approx((x + width / 2, y + height / 2))
    assert x < mx and y < my and mx + mw < x + width and my + mh < y + height
    badge_bottom = module.BADGE_RECT[1] + module.BADGE_RECT[3]
    assert my > y + badge_bottom * width / module.ICON_CANVAS


@pytest.mark.parametrize("fmt", ["PNG", "ICO"])
def test_rewrite_keeps_committed_bytes_when_only_the_encoding_differs(tmp_path, monkeypatch, fmt):
    # Pillow's deflate may encode the same pixels as a different stream on another run;
    # the committed file must survive that, and still be replaced when the image changes.
    monkeypatch.setitem(sys.modules, "resvg_py", ModuleType("resvg_py"))
    script = Path(__file__).resolve().parents[2] / "scripts" / "generate_icons.py"
    spec = importlib.util.spec_from_file_location("icon_rewrite_under_test", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "IconArt", lambda root: root)
    monkeypatch.setattr(sys, "argv", [str(script), "--source", str(tmp_path), "--out", str(tmp_path)])

    def encode(color, level):
        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        image.paste(color, (8, 8, 56, 56))
        buf = io.BytesIO()
        extra = {"sizes": [(16, 16), (64, 64)]} if fmt == "ICO" else {}
        image.save(buf, fmt, compress_level=level, **extra)
        return buf.getvalue()

    committed, reencoded = encode((200, 10, 10, 255), 9), encode((200, 10, 10, 255), 1)
    changed = encode((10, 200, 10, 255), 1)
    assert committed != reencoded
    rel = f"icon.{fmt.lower()}"
    (tmp_path / rel).write_bytes(committed)
    produced = {"data": reencoded}
    monkeypatch.setattr(module, "TARGETS", [(rel, "png", None)])
    monkeypatch.setattr(module, "target_bytes", lambda art, kind, arg: produced["data"])
    with pytest.raises(SystemExit) as stopped:
        module.main()
    assert stopped.value.code == 0
    assert (tmp_path / rel).read_bytes() == committed
    produced["data"] = changed
    with pytest.raises(SystemExit):
        module.main()
    assert (tmp_path / rel).read_bytes() == changed


@pytest.mark.parametrize("fmt", ["ICO", "ICNS"])
def test_rewrite_replaces_a_container_whose_smaller_frame_changed(tmp_path, monkeypatch, fmt):
    monkeypatch.setitem(sys.modules, "resvg_py", ModuleType("resvg_py"))
    script = Path(__file__).resolve().parents[2] / "scripts" / "generate_icons.py"
    spec = importlib.util.spec_from_file_location("icon_frames_under_test", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    def encode(small_color):
        large = Image.new("RGBA", (64, 64), (200, 10, 10, 255))
        buf = io.BytesIO()
        if fmt == "ICO":
            small = Image.new("RGBA", (16, 16), small_color)
            large.save(buf, "ICO", sizes=[(16, 16), (64, 64)], append_images=[small])
        else:
            # ICNS takes an appended image for the entry of the same pixel size (16@2x).
            large.save(buf, "ICNS", append_images=[Image.new("RGBA", (32, 32), small_color)])
        return buf.getvalue()

    committed, changed = encode((200, 10, 10, 255)), encode((10, 200, 10, 255))
    assert module.decoded_frames(committed)[-1] == module.decoded_frames(changed)[-1]
    assert committed != changed
    path = tmp_path / f"icon.{fmt.lower()}"
    path.write_bytes(committed)
    module.write_target(path, fmt.lower(), changed)
    assert path.read_bytes() == changed
