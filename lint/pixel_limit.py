import ast

from lint.python_rules import ROOT, called_name, enclosing_function, python_sources, report, with_parents

IMAGE_LOADER = ("model/network.py", "load_image")
IMAGE_OPENER = "PIL.Image.open"
PUBLIC_FOLDER = "public_site/"
PILLOW_WARNING_LIMIT = "Pillow's MAX_IMAGE_PIXELS only warns below double its value. Pass max_pixels to load_image instead"
OPENED_ELSEWHERE = "open images only in model/network.py load_image, where the pixel limit is checked before decoding"
NO_LIMIT = "load_image on the public site must get a pixel limit, or one small upload can fill the memory"


def sets_pillow_limit(node):
    targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AugAssign, ast.AnnAssign)) else []
    return any(isinstance(t, ast.Attribute) and t.attr == "MAX_IMAGE_PIXELS" for t in targets)


def opens_image(node, name, imported):
    if not (isinstance(node, ast.Call) and called_name(node, imported) == IMAGE_OPENER):
        return False
    function = enclosing_function(node)
    return (name, function.name if function else None) != IMAGE_LOADER


def given_limit(call):
    limits = call.args[1:2] + [k.value for k in call.keywords if k.arg == "max_pixels"]
    return any(not (isinstance(limit, ast.Constant) and limit.value is None) for limit in limits)


def loads_without_limit(node, name, imported):
    return (name.startswith(PUBLIC_FOLDER) and isinstance(node, ast.Call)
            and called_name(node, imported).endswith("load_image") and not given_limit(node))


def violations(root=ROOT):
    for name, tree in python_sources(root):
        for node in ast.walk(with_parents(tree)):
            if sets_pillow_limit(node):
                yield f"{name}:{node.lineno}: {PILLOW_WARNING_LIMIT}"
            elif opens_image(node, name, tree.imported):
                yield f"{name}:{node.lineno}: {OPENED_ELSEWHERE}"
            elif loads_without_limit(node, name, tree.imported):
                yield f"{name}:{node.lineno}: {NO_LIMIT}"


if __name__ == "__main__":
    report(list(violations()), "pixel_limit")
