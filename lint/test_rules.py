import tempfile
from pathlib import Path

from lint import finite_json, history_lines, key_compare, pixel_limit, run_all


def found_in(rule, files):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name, source in files.items():
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(source, encoding="utf-8")
        return sorted(place.split(": ")[0] for place in rule.violations(root))


for module in run_all.RULES.values():
    assert list(module.violations()) == [], module.__name__

assert found_in(history_lines, {
    "monitor/runs.py": "import json\nruns = [json.loads(x) for x in lines]\n",
    "monitor/terminal.py": "import json\nfor line in lines:\n    runs.append(json.loads(line))\n"
                           "record = json.loads(text)\nall_runs = list(map(json.loads, lines))\n",
    "training/test_only.py": "import json\nwhile True:\n    json.loads(line)\n",
    "monitor/test_terminal.py": "import json\n[json.loads(x) for x in lines]\n",
    "monitor/test_orphan.py": "import json\n[json.loads(x) for x in lines]\n",
    "monitor/alias.py": "import json as j\nfrom json import loads\nfor x in lines:\n    j.loads(x)\n    loads(x)\n"
                        "list(map(loads, lines))\n",
}) == ["monitor/alias.py:4", "monitor/alias.py:5", "monitor/alias.py:6", "monitor/terminal.py:3",
       "monitor/terminal.py:5", "monitor/test_orphan.py:2", "training/test_only.py:3"]

assert found_in(finite_json, {
    "monitor/runs.py": "import json\njson.dumps(entry, allow_nan=False)\njson.dumps(entry)\n",
    "training/train.py": "import json\njson.dump(entry, f, allow_nan=True)\njson.dumps(entry, ensure_ascii=False)\n",
    "monitor/alias.py": "from json import dumps as d\nd(entry)\n",
    "monitor/app.py": "from flask import Flask, jsonify\napp = Flask(__name__)\njsonify(x=1)\n",
    "public_site/app.py": "import flask\nfrom monitor.runs import FiniteJSONProvider\napp = flask.Flask(__name__)\n"
                          "app.json = FiniteJSONProvider(app)\nflask.jsonify(x=1)\n",
}) == ["monitor/alias.py:2", "monitor/app.py:3", "monitor/runs.py:3", "training/train.py:2", "training/train.py:3"]

assert found_in(key_compare, {
    "monitor/app.py": "import hmac\nMIN_KEY_LENGTH = 32\n"
                      "def key_matches(given):\n    return len(KEY) >= MIN_KEY_LENGTH and hmac.compare_digest(given, KEY)\n"
                      "def before():\n    return hmac.compare_digest(a, b)\n",
    "other/app.py": "from secrets import compare_digest\ndef key_matches(given):\n    return compare_digest(given, KEY)\n",
    "monitor/alias.py": "import hmac as h\ndef check(given):\n"
                        "    return h.compare_digest(given, KEY) or given == KEY or app.KEY != given\n",
}) == ["monitor/alias.py:3", "monitor/alias.py:3", "monitor/alias.py:3", "monitor/app.py:6", "other/app.py:2"]

assert found_in(pixel_limit, {
    "model/network.py": "from PIL import Image\ndef load_image(source, max_pixels=None):\n    return Image.open(source)\n"
                        "def other(source):\n    return Image.open(source)\n",
    "public_site/app.py": "from PIL import Image\nImage.MAX_IMAGE_PIXELS = 10\nload_image(data)\n"
                          "load_image(data, LIMIT)\nload_image(data, max_pixels=LIMIT)\n",
    "public_site/alias.py": "import PIL.Image\nfrom PIL import Image as I\nfrom model.network import load_image as load\n"
                            "PIL.Image.open(x)\nI.open(x)\nload(data, None)\nload(data, max_pixels=None)\n",
    "training/train.py": "load_image(path)\n",
}) == ["model/network.py:5", "public_site/alias.py:4", "public_site/alias.py:5", "public_site/alias.py:6",
       "public_site/alias.py:7", "public_site/app.py:2", "public_site/app.py:3"]
print("OK")
