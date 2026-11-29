import tempfile
from pathlib import Path

from lint import no_local_paths

assert list(no_local_paths.violations()) == []

for leak in (r"C:\Users\anna\data\a.jpg", r"C:\\Users\\anna\\data", "c:/users/anna/x", "/Users/anna/x", "/home/anna/x",
             f"{Path.home().name} trained"):
    assert no_local_paths.leaks_local_path(f'{{"log": "Fel: {leak}"}}'), leak
for clean in (r"\data\chihuahua\a.jpg", "~\\other\\b.jpg", "https://example.com/users/x", "inte_chihuahua/pug_1.jpg"):
    assert not no_local_paths.leaks_local_path(clean), clean

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "dashboard").mkdir()
    (root / "data").mkdir()
    (root / "dashboard/clean.json").write_text('{"log": "\\\\data\\\\a.jpg"}')
    (root / "dashboard/leak.json").write_text('{"log": "C:\\\\Users\\\\anna\\\\a.jpg"}')
    (root / "data/private.json").write_text(r"C:\Users\anna")
    assert list(no_local_paths.violations(root)) == ["dashboard/leak.json"]
print("OK")
