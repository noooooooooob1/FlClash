"""Rebuild the Aou app icons from the source artwork.

Downloads the icon, trims its transparent padding, and writes every file the
Windows build reads:

- assets/images/icon.png   the in-app logo
- assets/images/icon.ico   the window icon the desktop runner loads
- windows/runner/resources/app_icon.ico   the exe icon (Runner.rc -> IDI_APP_ICON)
"""

import io
import sys
import urllib.request

from PIL import Image

URL = sys.argv[1] if len(sys.argv) > 1 else "https://aka.doubaocdn.com/s/uMgoOTe6Jf"
ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
MASTER = 1024
MARGIN = 1.04


def load(url: str) -> Image.Image:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(request, timeout=90) as response:
        return Image.open(io.BytesIO(response.read())).convert("RGBA")


def trimmed_square(image: Image.Image) -> Image.Image:
    box = image.getbbox()
    if box:
        image = image.crop(box)
    side = int(max(image.size) * MARGIN)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(image, ((side - image.width) // 2, (side - image.height) // 2))
    return canvas.resize((MASTER, MASTER), Image.LANCZOS)


def main() -> None:
    master = trimmed_square(load(URL))
    sizes = [(size, size) for size in ICO_SIZES]
    master.resize((512, 512), Image.LANCZOS).save("assets/images/icon.png")
    master.resize((512, 512), Image.LANCZOS).save("assets/images/icon.ico", sizes=sizes)
    master.save("windows/runner/resources/app_icon.ico", sizes=sizes)
    print("Aou icons written: assets/images/icon.png, assets/images/icon.ico, windows/runner/resources/app_icon.ico")


if __name__ == "__main__":
    main()
