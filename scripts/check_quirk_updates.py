"""Deprecated: use check_quirk_pr_match.py.

Historical pointer-monitor that opened GitHub issues for SOURCE pin drift.
Vendored quirks now live in quirks/**/quirk.py; CI runs check_quirk_pr_match.py
instead. This stub remains so old workflow references fail closed with guidance.
"""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "check_quirk_updates.py is retired. Run: python scripts/check_quirk_pr_match.py",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
