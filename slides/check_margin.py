"""Every click state: nothing in the slide body may pass the side margins (110px left, 1810px right).
Reads the screenshots that check.py wrote."""
import os, re, sys
from PIL import Image

S = os.environ.get("DECK_SHOTS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots"))
bad = []
for n in sorted(os.listdir(S)):
    if not re.match(r"^\d{2}-\d+\.png$", n):
        continue
    im = Image.open(os.path.join(S, n)).convert("L")
    for side, box in (("right", (1814, 170, 1920, 1010)), ("left", (0, 170, 106, 1010))):
        strip = im.crop(box).point(lambda v: 255 if v < 200 else 0)
        bb = strip.getbbox()
        if bb:
            bad.append((n, side, bb))
for b in bad:
    print(*b)
print("margin issues", len(bad))
sys.exit(1 if bad else 0)
