import tempfile
from pathlib import Path

from lint import no_comments

assert list(no_comments.violations()) == []

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    (root / "feature").mkdir()
    (root / "data").mkdir()
    (root / "feature/clean.py").write_text('URL = "https://example.com"\nx = "#"\n')
    (root / "feature/comment.py").write_text("x = 1  # set x\n")
    (root / "feature/docstring.py").write_text('def f():\n    """Does f."""\n    return 1\n')
    (root / "feature/page.js").write_text('fetch("https://example.com");\n// explain\nlet a = 1; // more\n')
    (root / "data/ignored.py").write_text("# not code\n")
    assert sorted(no_comments.violations(root)) == [
        "feature/comment.py:1", "feature/docstring.py:2", "feature/page.js:2", "feature/page.js:3"]
print("OK")
