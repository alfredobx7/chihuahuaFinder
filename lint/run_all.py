import sys

from lint import finite_json, history_lines, key_compare, no_comments, pixel_limit

RULES = {"no_comments": no_comments, "history_lines": history_lines, "finite_json": finite_json,
         "key_compare": key_compare, "pixel_limit": pixel_limit}


if __name__ == "__main__":
    found = [f"{rule}: {place}" for rule, module in RULES.items() for place in module.violations()]
    print("\n".join(found) or f"All {len(RULES)} lint rules: OK")
    sys.exit(1 if found else 0)
