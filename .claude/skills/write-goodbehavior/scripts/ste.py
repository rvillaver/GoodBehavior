#!/usr/bin/env python3
"""ASD-STE100 structural checker, register-aware.

Measures the STRUCTURAL subset of ASD-STE100 (Issue 9, January 2025 — 53 writing rules) that can
be checked deterministically, and reports compliance per rule. It does NOT check the lexical half:
the ~900-word approved Dictionary, one-word-one-meaning, or approved part-of-speech. Those need
the Dictionary itself and a human; this reports structure only and says so in its own output.

STE's noun-cluster rule (<= 3 words) is also NOT checked. Detecting a noun cluster needs
part-of-speech tagging; a proxy counting consecutive non-function words was tried against
CLAUDE.md and flagged 39 runs of which nearly all were verb sequences and clause fragments
("time build verify live record"). A check with that false-positive rate is worse than no check,
and this bundle takes no third-party dependencies, so the rule is left to the reader.

Register decides the limit, because STE sets different caps for different text types and so does
write-goodbehavior:

    RULE      (procedural)  <= 20 words   imperative, active
    RATIONALE (descriptive) <= 25 words   passive only where the agent is unknown
    REFERENCE               exempt        code, tables, quoted output, links -- never counted

A sentence is RULE if it carries an obligation marker or arrived bolded; everything else is
RATIONALE. That is a heuristic, not a parse: it is the same marker set fingerprint.py uses, so the
two tools agree about what a rule is.

Usage:
    python3 scripts/write/ste.py <file.md> [file.md ...]        -> per-rule compliance
    python3 scripts/write/ste.py --json <file.md> [...]         -> machine-readable
"""
import json
import os
import re
import sys

RULE_CAP, RATIONALE_CAP, PARA_CAP = 20, 25, 6

OBLIGATION = re.compile(
    r"\b(never|must|musn'?t|shall|always|don'?t|do not|cannot|can'?t|required?|refuse|forbidden"
    r"|only|before|until|instead of|rather than|stop|ask|confirm)\b", re.I)

BE = r"(?:is|are|was|were|be|been|being|get|gets|got)"
# The -ne arm catches real participles (done, gone) but also plain words; a participle that is not
# one is excluded by name rather than by dropping the arm. Found by `is one` scoring as passive.
NOT_PARTICIPLE = {"one", "none", "alone", "nine", "line", "fine", "mine", "prone"}
_PASSIVE_RE = re.compile(rf"\b{BE}\s+(?:\w+ly\s+)?(\w+(?:ed|en|wn|ne))\b", re.I)


class _Passive:
    """re-like wrapper that drops matches whose participle is not one."""

    @staticmethod
    def search(s):
        for m in _PASSIVE_RE.finditer(s):
            if m.group(1).lower() not in NOT_PARTICIPLE:
                return m
        return None


PASSIVE = _Passive
# -ing as a verb or gerund. STE allows -ing only inside a technical noun or as a modifier.
GERUND = re.compile(rf"\b{BE}\s+\w+ing\b|^\s*\w+ing\b", re.I)


def split_reference(text):
    """Return (prose, reference_chars). REFERENCE is removed before any sentence is measured."""
    ref = 0
    def eat(pat, s, flags=0):
        nonlocal ref
        def sub(m):
            nonlocal ref
            ref += len(m.group(0))
            return " "
        return re.sub(pat, sub, s, flags=flags)
    t = eat(r"```.*?```", text, re.S)        # fenced code
    t = eat(r"`[^`]*`", t)                   # inline code
    t = eat(r"^\s*\|.*$", t, re.M)           # tables
    t = eat(r"^\s*>.*$", t, re.M)            # block quotes (quoted output)
    t = eat(r"https?://\S+", t)              # links
    t = eat(r"^#{1,6}\s+.*$", t, re.M)       # headings are labels, not sentences
    return t, ref


def strip_frontmatter(text):
    """YAML frontmatter is metadata, not prose. fingerprint.py drops it; this must agree."""
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S)


def sentences(text):
    out = []
    for para_i, para in enumerate(re.split(r"\n\s*\n", text)):
        if not para.strip():
            continue
        # a markdown list item is its own unit, as STE treats a vertical-list entry
        for chunk in re.split(r"\n(?=\s*[-*+]\s|\s*\d+[.)]\s)", para):
            for s in re.split(r"(?<=[.!?])\s+(?=[A-Z(\"'*])", chunk):
                s = re.sub(r"\s+", " ", s).strip()
                if len(s.split()) > 2:
                    out.append((para_i, s))
    return out


def register(s):
    bolded = s.strip().startswith("**") or re.match(r"^\s*[-*+]\s*\*\*", s)
    return "RULE" if (OBLIGATION.search(s) or bolded) else "RATIONALE"



def check(paths):
    res = {"files": list(paths), "sentences": 0, "reference_chars": 0,
           "by_register": {"RULE": 0, "RATIONALE": 0}, "violations": {}, "worst": []}
    counts = {"sentence_length": 0, "passive_voice": 0, "gerund": 0}
    para_sent = {}
    for p in paths:
        try:
            raw = open(p, encoding="utf-8").read()
        except OSError:
            continue
        prose, ref = split_reference(strip_frontmatter(raw))
        res["reference_chars"] += ref
        for para_i, s in sentences(prose):
            reg = register(s)
            n = len(s.split())
            cap = RULE_CAP if reg == "RULE" else RATIONALE_CAP
            res["sentences"] += 1
            res["by_register"][reg] += 1
            para_sent[(p, para_i)] = para_sent.get((p, para_i), 0) + 1
            over = n > cap
            if over:
                counts["sentence_length"] += 1
                res["worst"].append({"file": os.path.basename(p), "register": reg,
                                     "words": n, "cap": cap, "text": s[:95]})
            if PASSIVE.search(s):
                counts["passive_voice"] += 1
            if GERUND.search(s):
                counts["gerund"] += 1
    over_para = sum(1 for v in para_sent.values() if v > PARA_CAP)
    total = max(res["sentences"], 1)
    res["violations"] = counts
    res["paragraphs"] = {"total": len(para_sent), "over_cap": over_para}
    res["compliance"] = {k: round((1 - v / total) * 100, 1) for k, v in counts.items()}
    res["compliance"]["paragraph_length"] = round(
        (1 - over_para / max(len(para_sent), 1)) * 100, 1)
    res["worst"].sort(key=lambda w: -w["words"])
    res["worst"] = res["worst"][:10]
    return res


def main(argv):
    as_json = "--json" in argv
    paths = [a for a in argv[1:] if not a.startswith("--")]
    if not paths:
        print(__doc__, file=sys.stderr)
        return 2
    r = check(paths)
    if as_json:
        print(json.dumps(r, indent=2))
        return 0
    print(f"ASD-STE100 structural check — {len(r['files'])} file(s), {r['sentences']} sentences "
          f"(RULE {r['by_register']['RULE']}, RATIONALE {r['by_register']['RATIONALE']}; "
          f"{r['reference_chars']} chars of REFERENCE excluded)")
    print()
    print(f"  {'rule':<20}{'compliant':>11}   violations")
    for k in ("sentence_length", "passive_voice", "gerund"):
        print(f"  {k:<20}{r['compliance'][k]:>10.1f}%   {r['violations'][k]}")
    print(f"  {'paragraph_length':<20}{r['compliance']['paragraph_length']:>10.1f}%   "
          f"{r['paragraphs']['over_cap']} of {r['paragraphs']['total']} paragraphs")
    if r["worst"]:
        print(f"\n  longest sentences over cap:")
        for w in r["worst"][:5]:
            print(f"    {w['words']:>3}w (cap {w['cap']}, {w['register']}) {w['file']}: {w['text']}")
    print("\n  NOT CHECKED: approved Dictionary (~900 words), one-word-one-meaning, approved "
          "part-of-speech,\n  noun clusters (needs POS tagging). Structural compliance is not STE "
          "compliance. Technical\n  Names and Technical Verbs a project has DEFINED are permitted "
          "by the spec, not flagged here.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
