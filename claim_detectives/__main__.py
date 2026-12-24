"""CLI: python3 -m claim_detectives [claim.json]

Reads a JSON object with Claim fields (see checklist.Claim) from a file
argument, or from stdin when no argument is given. With --example it
checks a built-in worked example instead.
"""

from __future__ import annotations

import json
import sys

from .checklist import Claim, check_claim

EXAMPLE = {
    "text": "Twice as many users came back after the redesign!",
    "numerator": 200,
    "silence_count": None,
    "falsifier": "Return rate per cohort, before vs after, over the same window.",
}


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] == "--example":
        data = EXAMPLE
    elif args:
        with open(args[0], encoding="utf-8") as fh:
            data = json.load(fh)
    else:
        data = json.load(sys.stdin)
    if "text" not in data:
        print("error: input JSON needs at least a 'text' field", file=sys.stderr)
        return 2
    report = check_claim(Claim(**data))
    print(report.render())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
