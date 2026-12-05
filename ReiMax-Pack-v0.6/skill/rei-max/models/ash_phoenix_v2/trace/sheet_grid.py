"""Gridded crops of the Ash Phoenix sheet for hand measuring (lessons.md item 24).
Run: python sheet_grid.py  (from this folder). Writes grid_*.png.
Red lines every 100 sheet px, blue every step, labels in sheet px."""
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).parent
SHEET = HERE.parent / "refs" / "sheet.png"

CROPS = {  # name: (left, top, right, bottom, scale, step)
    "side": (392, 30, 917, 672, 2, 20),
    "front": (26, 30, 381, 672, 2, 20),
    "back": (919, 28, 1263, 672, 2, 20),
    "side_head": (392, 30, 640, 330, 4, 10),
    "front_head": (110, 30, 300, 260, 4, 10),
    "side_leg": (480, 360, 720, 672, 3, 10),
}


def crop(im, name, box):
    l, t, r, b, sc, step = box
    c = im.crop((l, t, r, b)).resize(((r - l) * sc, (b - t) * sc), Image.LANCZOS)
    d = ImageDraw.Draw(c)
    for x in range((l // step + 1) * step, r, step):
        major = x % 100 == 0
        d.line([((x - l) * sc, 0), ((x - l) * sc, c.size[1])],
               fill=(255, 0, 0) if major else (0, 120, 255), width=1)
        if x % (step * 2) == 0:
            d.text(((x - l) * sc + 2, 2), str(x), fill=(255, 255, 0))
    for y in range((t // step + 1) * step, b, step):
        major = y % 100 == 0
        d.line([(0, (y - t) * sc), (c.size[0], (y - t) * sc)],
               fill=(255, 0, 0) if major else (0, 120, 255), width=1)
        if y % (step * 2) == 0:
            d.text((2, (y - t) * sc + 2), str(y), fill=(255, 255, 0))
    c.save(HERE / f"grid_{name}.png")


if __name__ == "__main__":
    image = Image.open(SHEET).convert("RGB")
    for crop_name, crop_box in CROPS.items():
        crop(image, crop_name, crop_box)
    print("wrote", ", ".join(f"grid_{n}.png" for n in CROPS))
