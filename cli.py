import argparse
import json
import sys
from pathlib import Path

from logic import merge_inputs


def main():
    p = argparse.ArgumentParser(description="Analyze an offline synthetic JSON fixture.")
    p.add_argument("fixture", type=Path, nargs="+", help="one or more local event files")
    args = p.parse_args()
    try:
        payloads = ((str(path), json.loads(path.read_text(encoding="utf-8"))) for path in args.fixture)
        result = merge_inputs(payloads)
    except (AttributeError, ValueError, OverflowError, OSError, KeyError, TypeError, RecursionError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
