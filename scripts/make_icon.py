"""Generates assets/beat50.png and assets/beat50.icns: the "disc" icon, a record with "beat50" on its amber label.

The drawing is views.BRAND_MARK (824 px, the rounded square of the macOS icon grid), placed on the 1024 px canvas,
rendered with sips and packed with iconutil. The wordmark is Bricolage Grotesque 800 turned into a path, so no font
is needed. Run it once; the results are committed.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from beat50.app.views import BRAND_MARK  # noqa: E402

SIZE = 1024
BODY = BRAND_MARK.replace("<svg ", '<svg width="824" height="824" ', 1)
SVG = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="-100 -100 {SIZE} {SIZE}">'
       f'{BODY}</svg>')


def main():
    with tempfile.TemporaryDirectory() as tmp:
        svg = Path(tmp) / "beat50.svg"
        svg.write_text(SVG)
        base = Path(tmp) / "beat50.png"
        subprocess.run(["sips", "-s", "format", "png", "-z", str(SIZE), str(SIZE), str(svg), "--out", str(base)],
                       check=True, capture_output=True)
        iconset = Path(tmp) / "beat50.iconset"
        iconset.mkdir()
        for side in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                name = f"icon_{side}x{side}{'@2x' if scale == 2 else ''}.png"
                px = str(side * scale)
                subprocess.run(["sips", "-z", px, px, str(base), "--out", str(iconset / name)],
                               check=True, capture_output=True)
        target = ROOT / "assets" / "beat50.icns"
        target.parent.mkdir(exist_ok=True)
        subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(target)], check=True)
        shutil.copy(base, ROOT / "assets" / "beat50.png")
    print(target)


if __name__ == "__main__":
    main()
