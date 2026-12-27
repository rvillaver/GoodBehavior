#!/usr/bin/env python3
"""Counts the six AI-register patterns, normalised per 1000 words, over any set of files.

Patterns 2, 4 and 6 are regex PROXIES, not reliable detectors: they undercount paraphrased cases
and overcount legitimate ones. Treat them as a consistent yardstick applied identically to two
versions of one document, never as ground truth about one document on its own.

`rule_of_three` is the clearest case and worth stating so nobody "fixes" a document to satisfy it.
It counts three-item constructions; it cannot tell a padded triple from a real closed list. A
rules-dense doc scored 13 per 1000 words and every match was a genuine enumeration. The rule is
"don't find a third item to complete the rhythm", NOT "never write three things" — editing real
content to lower this number is the proxy-gaming the method exists to stop. Same for `aphorism`:
bolding rules raises it by design.

Usage:
    python3 scripts/write/patterns.py <label> '{"before":["a.md"],"after":["b.md"]}'
"""
import json
import re
import sys

KEYS = ("em_dash", "neg_parallel", "aphorism", "rule_of_three", "inflated_abs", "reversal")

# A defined term is vocabulary, not inflation. Counting these is still useful as a yardstick, but
# a RISE here during an edit means synonym-cycling a defined term, which is the actual error.
INFLATED = r"\b(discipline|invariant|throughline|doctrine|non-negotiable|cheatable|load-bearing|earned escalation|the real thing)\b"


def strip_code(s):
    s = re.sub(r"```.*?```", " ", s, flags=re.S)
    return re.sub(r"`[^`]*`", " ", s)


def count(text):
    t = strip_code(text)
    words = len([w for w in re.split(r"\s+", t) if w]) or 1
    n = lambda pat, flags=0: len(re.findall(pat, t, flags))

    aphorisms = [
        s.replace("**", "") for s in re.findall(r"\*\*[^*\n]{8,70}\*\*", t)
    ]
    aphorism = len([
        s for s in aphorisms
        if re.match(r"^[A-Z@\"'`]", s) and s.endswith(".") and len(s.split()) <= 11
    ])

    return {
        "words": words,
        "em_dash": n(r"—"),
        "neg_parallel": (
            n(r"\bnot\s+[^.;\n]{2,45}[,;]\s*(?:but|it'?s|rather)\b", re.I)
            + n(r"\b(?:isn'?t|aren'?t|is not|are not)\b[^.\n]{0,70}\bit'?s\b", re.I)
            + n(r"\bnot\s+(?:just|only|merely)\b[^.\n]{0,45}\bbut\b", re.I)
            + n(r"^\s*\*{0,2}(?:Not|No)\s+[a-z]", re.M)
        ),
        "aphorism": aphorism,
        "rule_of_three": n(r"\b[\w'-]+(?:\s+[\w'-]+){0,3},\s+[\w'-]+(?:\s+[\w'-]+){0,3},\s+(?:and|or)\s+", re.I),
        "inflated_abs": n(INFLATED, re.I),
        "reversal": (
            n(r"(?:^|[.!?]\s+)\*{0,2}(?:But|Yet|In fact|Actually|Instead|Rather)\b")
            + n(r"\b(?:is|are|was|were)\s+not\s+[^.\n]{2,45}\.\s*(?:It|They)\s+(?:is|are)\b", re.I)
        ),
    }


def gather(paths):
    out = []
    for p in paths:
        try:
            out.append(open(p, encoding="utf-8").read())
        except OSError:
            pass
    return "\n".join(out)


def per_1k(c, k):
    return c[k] / c["words"] * 1000


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip().splitlines()[-1].strip(), file=sys.stderr)
        return 2
    mode, sets = argv[1], json.loads(argv[2])
    res = {label: count(gather(paths)) for label, paths in sets.items()}
    labels = list(res)
    print(mode)
    print("pattern".ljust(14) + "".join(l.ljust(13) for l in labels) + ("change" if len(labels) > 1 else ""))
    for k in KEYS:
        v = [per_1k(res[l], k) for l in labels]
        raw = [res[l][k] for l in labels]
        chg = None if len(labels) < 2 else (((v[1] - v[0]) / v[0] * 100) if v[0] > 0 else 0.0)
        line = k.ljust(14) + "".join(f"{v[i]:.1f} ({raw[i]})".ljust(13) for i in range(len(labels)))
        print(line + ("" if chg is None else f"{'+' if chg >= 0 else ''}{chg:.0f}%"))
    print("words".ljust(14) + "".join(str(res[l]["words"]).ljust(13) for l in labels))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
