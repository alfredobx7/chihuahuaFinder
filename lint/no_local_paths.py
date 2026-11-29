import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED_FOLDERS = ("dashboard",)
HOME_FOLDER = re.compile(r"[A-Za-z]:(\\|/)+(Users|Documents and Settings)(\\|/)+|/(Users|home)/[^/\s\"']+/", re.IGNORECASE)


def leaks_local_path(text):
    return bool(HOME_FOLDER.search(text)) or Path.home().name in text


def violations(root=ROOT):
    for folder in PUBLISHED_FOLDERS:
        for path in sorted((root / folder).rglob("*")):
            if path.is_file() and leaks_local_path(path.read_text(encoding="utf-8", errors="replace")):
                yield path.relative_to(root).as_posix()


if __name__ == "__main__":
    found = list(violations())
    print("\n".join(f"{place}: path from this computer" for place in found) or "No local paths found.")
    sys.exit(1 if found else 0)
