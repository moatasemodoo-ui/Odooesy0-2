#!/usr/bin/env python3
"""Check Arabic translation coverage of Odoo .po files.

Usage:
    python3 tools/check_translations.py [addons_dir]

Walks <repo>/odoo-dev/custom-addons and reports, for every i18n/ar.po
found, how many entries are translated vs. total (the header entry
msgid "" is excluded). Fuzzy entries are counted separately: they
have a translation but it is flagged for review.

Standard library only — no polib dependency, so it runs the same in
the cloud and on a client's own server. Exit code is always 0; the
report is informational, not a gate.

Limitations (documented, not hidden): multiline msgid/msgstr values
are joined before counting; plural forms count as one entry and use
msgstr[0]; entries with an empty msgstr are untranslated even if a
previous translation existed in a comment.
"""

import re
import sys
from pathlib import Path

MSGID_RE = re.compile(r'^msgid\s+"(.*)"\s*$')
MSGSTR_RE = re.compile(r'^msgstr(?:\[\d+\])?\s+"(.*)"\s*$')
CONT_RE = re.compile(r'^\s*"(.*)"\s*$')


def _unescape(text):
    return (
        text.replace("\\n", "\n")
        .replace("\\t", "\t")
        .replace('\\"', '"')
        .replace("\\\\", "\\")
    )


def parse_po(path):
    """Return (total, translated, fuzzy, untranslated_msgids)."""
    entries = []
    current = None
    in_msgid = in_msgstr = False

    def flush():
        nonlocal current
        if current is not None:
            entries.append(current)
        current = None

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("#,") and "fuzzy" in line:
            # A fuzzy flag applies to the entry that follows it.
            if current is None:
                current = {"msgid": "", "msgstr": "", "fuzzy": True}
            else:
                current["fuzzy"] = True
            in_msgid = in_msgstr = False
            continue
        if line.startswith("#"):
            continue
        m = MSGID_RE.match(line)
        if m:
            flush()
            current = {"msgid": _unescape(m.group(1)), "msgstr": "", "fuzzy": False}
            in_msgid, in_msgstr = True, False
            continue
        m = MSGSTR_RE.match(line)
        if m and current is not None:
            current["msgstr"] = _unescape(m.group(1))
            in_msgid, in_msgstr = False, True
            continue
        m = CONT_RE.match(line)
        if m and current is not None:
            if in_msgid:
                current["msgid"] += _unescape(m.group(1))
            elif in_msgstr:
                current["msgstr"] += _unescape(m.group(1))
            continue
        if not line:
            flush()
            in_msgid = in_msgstr = False
    flush()

    # The header entry (empty msgid) is not a translatable string.
    entries = [e for e in entries if e["msgid"] != ""]
    total = len(entries)
    fuzzy = sum(1 for e in entries if e["fuzzy"])
    translated = sum(1 for e in entries if e["msgstr"].strip() and not e["fuzzy"])
    untranslated = [e["msgid"] for e in entries if not e["msgstr"].strip()]
    return total, translated, fuzzy, untranslated


def main(argv):
    addons = Path(argv[1]) if len(argv) > 1 else (
        Path(__file__).resolve().parent.parent
        / "odoo-dev"
        / "custom-addons"
    )
    files = sorted(addons.rglob("i18n/ar.po"))
    if not files:
        print(f"No i18n/ar.po files found under {addons}")
        return 0

    print(f"Arabic translation coverage — {addons}")
    print(f"{'Module':<32} {'Total':>6} {'Done':>6} {'Fuzzy':>6} {'Cover':>7}")
    print("-" * 62)
    grand_total = grand_done = grand_fuzzy = 0
    for path in files:
        total, done, fuzzy, missing = parse_po(path)
        grand_total += total
        grand_done += done
        grand_fuzzy += fuzzy
        cover = (100.0 * done / total) if total else 100.0
        module = path.parent.parent.name
        print(f"{module:<32} {total:>6} {done:>6} {fuzzy:>6} {cover:>6.1f}%")
        if missing:
            sample = ", ".join(m[:40] for m in missing[:3])
            print(f"    untranslated ({len(missing)}): {sample}"
                  + (" ..." if len(missing) > 3 else ""))
    print("-" * 62)
    cover = (100.0 * grand_done / grand_total) if grand_total else 100.0
    print(f"{'TOTAL':<32} {grand_total:>6} {grand_done:>6} {grand_fuzzy:>6} {cover:>6.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
