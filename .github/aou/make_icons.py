"""Rebuild the Aou app icons from the source artwork.

Downloads the icon, trims its transparent padding, and writes every file the
builds read:

- assets/images/icon.png   the in-app logo
- assets/images/icon.ico   the window icon the desktop runner loads
- windows/runner/resources/app_icon.ico   the exe icon (Runner.rc -> IDI_APP_ICON)
- assets/images/tray/windows/status_1..4.ico   the tray icons, one per state
- android/app/src/main/res/**   the launcher icons (adaptive + legacy webp)

The tray icons are drawn rather than downscaled: at 16 px a square logo turns
into a blob, while a two-stroke A stays readable. The Android foreground is the
same two-stroke A, drawn white on a brand background colour.
"""

import io
import os
import sys
import time
import urllib.request

from PIL import Image, ImageDraw

URL = sys.argv[1] if len(sys.argv) > 1 else "https://aka.doubaocdn.com/s/uMgoOTe6Jf"
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
TRAY_SIZES = [16, 20, 24, 32, 40, 48, 64]
MASTER = 1024
MARGIN = 1.04
GLYPH_SUPERSAMPLE = 8
DOWNLOAD_ATTEMPTS = 4

ANDROID_RES = "android/app/src/main/res"
MIPMAP_DENSITIES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}
ADAPTIVE_DP = 108
ADAPTIVE_SCALE = 4
ADAPTIVE_BACKGROUND = "#FF5B3FEA"
GLYPH_RATIO = 0.46

# State 1 idle, 2 connecting, 3 connected, 4 tun/full.
TRAY_COLORS = {
    1: (142, 142, 147, 255),
    2: (255, 159, 10, 255),
    3: (108, 75, 246, 255),
    4: (52, 199, 89, 255),
}


def load(url: str) -> Image.Image:
    """The CDN is flaky from CI runners, and a dead link must not fail the build."""
    last: Exception | None = None
    for attempt in range(DOWNLOAD_ATTEMPTS):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                return Image.open(io.BytesIO(response.read())).convert("RGBA")
        except Exception as exc:  # noqa: BLE001 - retried below
            last = exc
            print(f"download attempt {attempt + 1} failed: {exc}")
            time.sleep(3 * (attempt + 1))
    assert last is not None
    raise last


def trimmed_square(image: Image.Image) -> Image.Image:
    box = image.getbbox()
    if box:
        image = image.crop(box)
    side = int(max(image.size) * MARGIN)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return canvas.resize((MASTER, MASTER), Image.LANCZOS)


def aou_glyph(color) -> Image.Image:
    side = 256 * GLYPH_SUPERSAMPLE
    image = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    width = int(side * 0.16)
    cap = width / 2

    def at(x: float, y: float):
        return (side * x, side * y)

    strokes = [
        ((0.22, 0.90), (0.50, 0.12)),
        ((0.78, 0.90), (0.50, 0.12)),
        ((0.31, 0.62), (0.69, 0.62)),
    ]
    for start, end in strokes:
        draw.line([at(*start), at(*end)], fill=color, width=width, joint="curve")
    for x, y in [point for stroke in strokes for point in stroke]:
        cx, cy = at(x, y)
        draw.ellipse([cx - cap, cy - cap, cx + cap, cy + cap], fill=color)

    return image.resize((256, 256), Image.LANCZOS)


def write_tray_icons() -> None:
    sizes = [(size, size) for size in TRAY_SIZES]
    for state, color in TRAY_COLORS.items():
        path = f"assets/images/tray/windows/status_{state}.ico"
        aou_glyph(color).save(path, sizes=sizes)


ADAPTIVE_ICON = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@color/aou_launcher_background"/>
    <foreground android:drawable="@drawable/aou_launcher_fg"/>
    <monochrome android:drawable="@drawable/aou_launcher_fg"/>
</adaptive-icon>
"""

ADAPTIVE_COLOR = """<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="aou_launcher_background">%s</color>
</resources>
"""


def write_android_icons(master: Image.Image) -> None:
    """Android 8+ draws the adaptive icon, older releases the legacy webp."""
    if not os.path.isdir(ANDROID_RES):
        print("no android/ in this tree, skipping the launcher icons")
        return

    side = ADAPTIVE_DP * ADAPTIVE_SCALE
    glyph = int(side * GLYPH_RATIO)
    foreground = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    mark = aou_glyph((255, 255, 255, 255)).resize((glyph, glyph), Image.LANCZOS)
    foreground.paste(mark, ((side - glyph) // 2, (side - glyph) // 2), mark)
    foreground.save(
        f"{ANDROID_RES}/drawable/aou_launcher_fg.webp",
        format="WEBP",
        quality=95,
        lossless=True,
    )

    with open(f"{ANDROID_RES}/values/aou_colors.xml", "w", encoding="utf-8") as file:
        file.write(ADAPTIVE_COLOR % ADAPTIVE_BACKGROUND)
    for name in ("ic_launcher", "ic_launcher_round"):
        with open(
            f"{ANDROID_RES}/mipmap-anydpi-v26/{name}.xml", "w", encoding="utf-8"
        ) as file:
            file.write(ADAPTIVE_ICON)

    for density, size in MIPMAP_DENSITIES.items():
        square = master.resize((size, size), Image.LANCZOS)
        square.save(
            f"{ANDROID_RES}/mipmap-{density}/ic_launcher.webp",
            format="WEBP",
            quality=95,
        )
        round_mask = Image.new("L", (size * 4, size * 4), 0)
        ImageDraw.Draw(round_mask).ellipse(
            [0, 0, size * 4 - 1, size * 4 - 1], fill=255
        )
        rounded = square.copy()
        rounded.putalpha(round_mask.resize((size, size), Image.LANCZOS))
        rounded.save(
            f"{ANDROID_RES}/mipmap-{density}/ic_launcher_round.webp",
            format="WEBP",
            quality=95,
        )

    print(
        "Aou android icons written: drawable/aou_launcher_fg.webp, "
        "values/aou_colors.xml, mipmap-anydpi-v26/ic_launcher*.xml, "
        "mipmap-*/ic_launcher*.webp"
    )


def main() -> None:
    master = trimmed_square(load(URL))
    sizes = [(size, size) for size in ICO_SIZES]
    master.resize((512, 512), Image.LANCZOS).save("assets/images/icon.png")
    master.resize((512, 512), Image.LANCZOS).save(
        "assets/images/icon.ico", sizes=sizes
    )
    master.save("windows/runner/resources/app_icon.ico", sizes=sizes)
    write_tray_icons()
    write_android_icons(master)
    print(
        "Aou icons written: assets/images/icon.png, assets/images/icon.ico, "
        "windows/runner/resources/app_icon.ico, assets/images/tray/windows/status_1..4.ico"
    )


if __name__ == "__main__":
    main()
