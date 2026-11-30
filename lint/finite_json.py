import ast

from lint.python_rules import ROOT, called_name, python_sources, report

WRITERS = ("json.dumps", "json.dump")
FLASK_WRITER = "flask.jsonify"
FINITE_PROVIDER = "FiniteJSONProvider"
MESSAGE = ("json.dumps without allow_nan=False can write NaN or Infinity, which browsers cannot read. "
           "Use monitor.runs.as_line, or pass allow_nan=False")
FLASK_MESSAGE = (f"jsonify can send NaN or Infinity to the browser. Set app.json = {FINITE_PROVIDER}(app) "
                 "from monitor.runs in this file")


def refuses_nan(call):
    return any(k.arg == "allow_nan" and isinstance(k.value, ast.Constant) and k.value.value is False
               for k in call.keywords)


def sets_finite_provider(tree):
    return any(isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
               and called_name(node.value, tree.imported).endswith(FINITE_PROVIDER)
               and any(isinstance(t, ast.Attribute) and t.attr == "json" for t in node.targets)
               for node in ast.walk(tree))


def violations(root=ROOT):
    for name, tree in python_sources(root):
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        for call in calls:
            if called_name(call, tree.imported) in WRITERS and not refuses_nan(call):
                yield f"{name}:{call.lineno}: {MESSAGE}"
        flask_calls = [call for call in calls if called_name(call, tree.imported) == FLASK_WRITER]
        if flask_calls and not sets_finite_provider(tree):
            yield f"{name}:{flask_calls[0].lineno}: {FLASK_MESSAGE}"


if __name__ == "__main__":
    report(list(violations()), "finite_json")
