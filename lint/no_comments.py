import ast
import io
import re
import sys
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIPPED_FOLDERS = {"data", "dashboard"}
STRING_LITERAL = re.compile(r'"(?:\\.|[^"\\\n])*"' + r"|'(?:\\.|[^'\\\n])*'" + r"|`(?:\\.|[^`\\])*`")
COMMENT_MARKERS = {".js": ("//", "/*"), ".html": ("//", "/*", "<!--"), ".css": ("/*",)}


def feature_folders(root):
    return [p for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith((".", "_")) and p.name not in SKIPPED_FOLDERS]


def python_comments(path):
    source = path.read_text(encoding="utf-8")
    found = [tok.start[0] for tok in tokenize.generate_tokens(io.StringIO(source).readline) if tok.type == tokenize.COMMENT]
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                found.append(first.lineno)
    return found


def marked_comments(path):
    markers = COMMENT_MARKERS[path.suffix]
    lines = STRING_LITERAL.sub('""', path.read_text(encoding="utf-8")).splitlines()
    return [number for number, line in enumerate(lines, 1) if any(marker in line for marker in markers)]


def violations(root=ROOT):
    for folder in feature_folders(root):
        for path in sorted(folder.rglob("*")):
            check = python_comments if path.suffix == ".py" else marked_comments if path.suffix in COMMENT_MARKERS else None
            for line in check(path) if check else []:
                yield f"{path.relative_to(root).as_posix()}:{line}"


if __name__ == "__main__":
    found = list(violations())
    print("\n".join(f"{place}: comment or docstring" for place in found) or "No comments found.")
    sys.exit(1 if found else 0)
