"""Prepare the images used in the visitor interface and the sampled floor material."""
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parents[1]
assets = root / "assets"
build = root / "build"
build.mkdir(exist_ok=True)
(root / "outputs").mkdir(exist_ok=True)
Image.MAX_IMAGE_PIXELS = 200_000_000

with Image.open(assets / "room.jpg") as room:
    room.crop((4100, 3110, 4612, 3622)).save(build / "floorref.jpg")

for index, original in enumerate(["pano1.source", "pano2full.jpg"]):
    with Image.open(assets / original) as panorama:
        photo = panorama.convert("RGB")
        photo.thumbnail((9800, 1800), Image.Resampling.LANCZOS)
        photo.save(build / f"photo{index}.jpg", quality=91, subsampling=1)

for number in [1, 2]:
    with Image.open(assets / f"pano{number}.source") as panorama:
        panorama.thumbnail((4000, 2500), Image.Resampling.LANCZOS)
        panorama.convert("RGB").save(build / f"pano{number}.jpg", quality=90)
