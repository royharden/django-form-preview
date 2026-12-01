"""Read one JSON row from a file or stdin and print a fixed JSON result."""

import json
import sys
from pathlib import Path

from formpreview.categories import INVALID_INPUT
from formpreview.preview import preview


def _emit(payload: dict, code: int) -> int:
    sys.stdout.write(json.dumps(payload, ensure_ascii=True, separators=(",", ":")) + "\n")
    return code


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if len(args) > 1:
        return _emit({"error": INVALID_INPUT}, 2)
    try:
        if len(args) == 1:
            text = Path(args[0]).read_text(encoding="utf-8")
        else:
            text = sys.stdin.read()
        raw = json.loads(text)
    except (OSError, json.JSONDecodeError, UnicodeError):
        return _emit({"error": INVALID_INPUT}, 2)
    payload, code = preview(raw)
    return _emit(payload, code)
