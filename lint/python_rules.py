import ast
import sys

from lint.no_comments import ROOT, feature_folders


def is_test_of_neighbour(path):
    return path.name.startswith("test_") and path.with_name(path.name.removeprefix("test_")).exists()


def python_sources(root=ROOT):
    for folder in feature_folders(root):
        for path in sorted(folder.rglob("*.py")):
            if not is_test_of_neighbour(path):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                tree.imported = imported_names(tree)
                yield path.relative_to(root).as_posix(), tree


def imported_names(tree):
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                names[alias.asname or top] = alias.name if alias.asname else top
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                names[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return names


def full_name(node, imported):
    if isinstance(node, ast.Name):
        return imported.get(node.id, node.id)
    if isinstance(node, ast.Attribute):
        return f"{full_name(node.value, imported)}.{node.attr}"
    return "?"


def called_name(call, imported):
    return full_name(call.func, imported)


def with_parents(tree):
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            child.parent = parent
    return tree


def ancestors(node):
    while hasattr(node, "parent"):
        node = node.parent
        yield node


def enclosing_function(node):
    return next((a for a in ancestors(node) if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef))), None)


def report(found, rule):
    print("\n".join(found) or f"{rule}: OK")
    sys.exit(1 if found else 0)
