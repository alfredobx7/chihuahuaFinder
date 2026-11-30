import ast

from lint.python_rules import ROOT, ancestors, called_name, full_name, python_sources, report, with_parents

ALLOWED_FILE = "monitor/runs.py"
PARSER = "json.loads"
LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
MESSAGE = ("json.loads on many lines: read each history or progress line with monitor.runs.run_from_line, "
           "which skips lines that are not a readable run instead of crashing")


def parses_many_lines(node, imported):
    if not isinstance(node, ast.Call):
        return False
    if called_name(node, imported) == PARSER:
        return any(isinstance(a, LOOPS) for a in ancestors(node))
    return called_name(node, imported) == "map" and any(full_name(arg, imported) == PARSER for arg in node.args)


def violations(root=ROOT):
    for name, tree in python_sources(root):
        if name == ALLOWED_FILE:
            continue
        for node in ast.walk(with_parents(tree)):
            if parses_many_lines(node, tree.imported):
                yield f"{name}:{node.lineno}: {MESSAGE}"


if __name__ == "__main__":
    report(list(violations()), "history_lines")
