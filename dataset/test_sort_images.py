import io
import sys
import tempfile
from pathlib import Path

from PIL import Image

from dataset import sort_images


def picture(color, fmt="JPEG"):
    out = io.BytesIO()
    Image.new("RGB", (20, 20), color).save(out, fmt)
    return out.getvalue()


tmp = Path(tempfile.mkdtemp())

# Sorteringen: facit ur namnet, och samma namn två gånger stoppar.
chosen = sort_images.choose(["chihuahua_1.jpg", "Sphynx_2.jpg", "IMG.jpg", "pug_3.png"], None)
assert chosen == {"chihuahua_1.jpg": "chihuahua", "Sphynx_2.jpg": "inte_chihuahua", "pug_3.png": "inte_chihuahua"}
assert len(sort_images.choose([f"pug_{i}.jpg" for i in range(50)], 6)) == 6
src = tmp / "src"
for sub, color in (("a", 1), ("b", 2)):
    (src / sub).mkdir(parents=True)
    (src / sub / "chihuahua_1.jpg").write_bytes(picture((color,) * 3))
sys.argv = ["sort_images.py", str(src), "--data", str(tmp / "out")]
try:
    sort_images.main()
    raise AssertionError("samma namn passerade")
except SystemExit as e:
    assert "flera gånger" in str(e)
print("OK")
