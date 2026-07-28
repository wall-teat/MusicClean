from pathlib import Path

from PIL import Image

from tools.build_icon import WINDOWS_ICON_SIZES, build_icon


def test_build_icon_contains_windows_sizes(tmp_path: Path) -> None:
    source = tmp_path / "source.png"
    destination = tmp_path / "app.ico"
    image = Image.new("RGBA", (512, 512), (30, 80, 220, 255))
    image.putpixel((0, 0), (0, 0, 0, 0))
    image.save(source)

    build_icon(source, destination)

    icon = Image.open(destination)
    assert set(icon.ico.sizes()) == {(size, size) for size in WINDOWS_ICON_SIZES}
