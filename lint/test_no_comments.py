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
    (root / "feature/page.js").write_text('fetch("https://example.com");\n// explain\nlet a = 1; // more\n'
                                          'let b = "a//b";\nfetch("https://x"); //todo\n/* block */\n')
    (root / "feature/style.css").write_text('a { background: url("https://x/y.png"); }\n/* why */\n')
    (root / "feature/page.html").write_text('<a href="https://x">x</a>\n<!-- hidden -->\n')
    (root / "data/ignored.py").write_text("# not code\n")
    assert sorted(no_comments.violations(root)) == [
        "feature/comment.py:1", "feature/docstring.py:2", "feature/page.html:2",
        "feature/page.js:2", "feature/page.js:3", "feature/page.js:5", "feature/page.js:6", "feature/style.css:2"]
print("OK")
