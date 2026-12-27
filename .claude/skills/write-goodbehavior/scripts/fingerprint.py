#!/usr/bin/env python3
"""Rule fingerprint — extracts every OBLIGATION a document imposes, so a prose rewrite can be
proved not to have dropped one. Deterministic: obligation clauses (never/must/don't/always/...),
bolded spans, and headings, normalised to a content-word bag.

Matching between two versions is fuzzy (Jaccard >= 0.45 on content words) because a rewrite
legitimately changes wording. This is a gate that FAILS LOUDLY, not a proof: an unmatched
obligation means "a human must look at this", not "a rule was definitely lost".

Usage:
    python3 scripts/write/fingerprint.py <file|dir>              -> JSON list of obligations
    python3 scripts/write/fingerprint.py --diff <before> <after> -> dropped/added report
"""
import json
import os
import re
import sys

OBLIGATION = re.compile(
    r"\b(never|must|musn'?t|shall|always|don'?t|do not|cannot|can'?t|required?|refuse|forbidden"
    r"|only|before|until|instead of|rather than|stop|ask|confirm)\b", re.I)

STOP = set(
    "a an the and or of to in is are be it its this that for on with as at by from you your we our "
    "not no if then so than them their there here what which who how when any all each every one two "
    "some more most other such own same very can will just also into out up down about".split())


def stem(w):
    """Strip common inflections so `delete` and `deleted` are the same obligation.

    Deliberately weaker than a real stemmer: it only folds plural and tense endings. Applying the
    ASD-STE100 caps forces rewording and sentence-splitting, which is exactly what an unstemmed
    match penalises -- `Never delete a finding` against `A finding must never be deleted` scored
    0.43 and was reported dropped. Folding the inflection carries it to 0.67. Distinct obligations
    must still not collide; test_write pins both directions.
    """
    for suf in ("s",):
        if len(w) > 3 and w.endswith(suf) and not w.endswith("ss"):
            w = w[: -len(suf)]
    for suf in ("ing", "ed", "es"):
        if len(w) > len(suf) + 2 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    if len(w) > 3 and w.endswith("e"):
        w = w[:-1]
    return w


def words(s):
    s = re.sub(r"`[^`]*`", " ", s.lower())
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return [stem(w) for w in s.split() if len(w) > 2 and w not in STOP]


def extract(path):
    text = open(path, encoding="utf-8").read()
    body = re.sub(r"^---\n.*?\n---\n", "", text, flags=re.S)  # drop frontmatter
    units = []

    def push(kind, s):
        w = words(s)
        if len(w) >= 3:
            units.append({"kind": kind, "text": re.sub(r"\s+", " ", s.strip())[:160], "words": w})

    for m in re.finditer(r"\*\*([^*\n]{6,})\*\*", body):
        push("bold", m.group(1))
    for m in re.finditer(r"^#{1,6}\s+(.+)$", body, re.M):
        push("heading", m.group(1))
    for raw in re.split(r"(?<=[.!?:])\s+|\n\n+|\n(?=[-*|#])", body):
        s = re.sub(r"\s+", " ", raw).strip()
        if len(s) > 15 and OBLIGATION.search(s):
            push("obligation", s.replace("**", ""))
    return units


def md_files(p):
    if not os.path.isdir(p):
        return [p]
    out = []
    for dp, _, fns in os.walk(p):
        out += [os.path.join(dp, f) for f in fns if f.endswith(".md")]
    return sorted(out)


# `file` scopes matching so a rule can't "match" its counterpart in an unrelated file. A single-file
# compare uses "" for both sides on purpose: before/after are usually two different filenames (a git
# checkout vs the working copy), and keying on basename there matched nothing and flagged every rule.
def collect(p):
    listing = md_files(p)
    single = len(listing) == 1
    out = []
    for f in listing:
        for u in extract(f):
            out.append({**u, "file": "" if single else os.path.relpath(f, p)})
    return out


def jaccard(a, b):
    A, B = set(a), set(b)
    i = len(A & B)
    union = len(A) + len(B) - i
    return i / union if union else 0.0


def diff(before_path, after_path):
    before, after = collect(before_path), collect(after_path)
    used, dropped = set(), []
    for b in before:
        best, bi = -1.0, -1
        for i, a in enumerate(after):
            if i in used or a["file"] != b["file"]:
                continue
            s = jaccard(b["words"], a["words"])
            if s > best:
                best, bi = s, i
        if best >= 0.45:
            used.add(bi)
        else:
            dropped.append({"file": b["file"], "kind": b["kind"],
                            "score": round(best, 2), "text": b["text"]})
    added = [{"file": a["file"], "kind": a["kind"], "text": a["text"]}
             for i, a in enumerate(after) if i not in used]
    return {"beforeCount": len(before), "afterCount": len(after),
            "droppedCount": len(dropped), "addedCount": len(added),
            "dropped": dropped, "added": added}


def main(argv):
    if len(argv) >= 4 and argv[1] == "--diff":
        print(json.dumps(diff(argv[2], argv[3]), indent=2))
    elif len(argv) >= 2:
        print(json.dumps(collect(argv[1]), indent=2))
    else:
        print(__doc__, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
