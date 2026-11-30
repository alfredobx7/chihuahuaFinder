import ast

from lint.python_rules import ROOT, called_name, enclosing_function, python_sources, report, with_parents

CHECKER = "key_matches"
LENGTH_GUARD = "MIN_KEY_LENGTH"
SECRET_NAME = "KEY"
COMPARERS = ("hmac.compare_digest", "secrets.compare_digest")
OUTSIDE = f"compare a secret key only inside {CHECKER}(), so an empty key can never let everyone in"
UNGUARDED = f"{CHECKER}() must check {LENGTH_GUARD}, or an empty key file matches an empty key"
PLAIN = f"never compare {SECRET_NAME} with == or !=; use {CHECKER}(), which is safe against timing and empty keys"


def guards_length(function):
    return any(isinstance(n, ast.Name) and n.id == LENGTH_GUARD for n in ast.walk(function))


def names_secret(node):
    return (isinstance(node, ast.Name) and node.id == SECRET_NAME) or (isinstance(node, ast.Attribute) and node.attr == SECRET_NAME)


def compares_plainly(node):
    return (isinstance(node, ast.Compare) and any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops)
            and any(names_secret(side) for side in [node.left, *node.comparators]))


def violations(root=ROOT):
    for name, tree in python_sources(root):
        for node in ast.walk(with_parents(tree)):
            if compares_plainly(node):
                yield f"{name}:{node.lineno}: {PLAIN}"
            elif isinstance(node, ast.Call) and called_name(node, tree.imported) in COMPARERS:
                function = enclosing_function(node)
                if function is None or function.name != CHECKER:
                    yield f"{name}:{node.lineno}: {OUTSIDE}"
                elif not guards_length(function):
                    yield f"{name}:{function.lineno}: {UNGUARDED}"


if __name__ == "__main__":
    report(list(violations()), "key_compare")
