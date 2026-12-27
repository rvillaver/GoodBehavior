#!/usr/bin/env python3
"""The write-goodbehavior tooling, held to the standard it enforces.

Every check is NEGATIVE-tested: the input is perturbed so the check has to fire, rather than only
observed passing on prose that already complies. A checker that cannot be shown to fail proves
nothing about the prose it passes.

Covers: the six-pattern counter, the obligation fingerprint (a dropped rule is caught, a reworded
one is not a false alarm), and the ASD-STE100 structural caps per register.
"""
import os
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPTS = os.path.join(ROOT, ".claude", "skills", "write-goodbehavior", "scripts")
sys.path.insert(0, SCRIPTS)

import fingerprint  # noqa: E402
import patterns  # noqa: E402
import ste  # noqa: E402


def write(d, name, text):
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write(text)
    return p


def main():
    failures = []

    def check(label, cond, detail=""):
        print(f"  {'PASS' if cond else 'FAIL'}  {label}" + (f" — {detail}" if not cond and detail else ""))
        if not cond:
            failures.append(label)

    # ---- patterns: counts, and code excluded ------------------------------------------------
    c = patterns.count("One — two — three. A plain sentence.")
    check("patterns: counts em dashes", c["em_dash"] == 2, str(c["em_dash"]))
    c = patterns.count("```\na — b — c\n```\nreal — text")
    check("patterns: em dashes inside a fence are not counted", c["em_dash"] == 1, str(c["em_dash"]))
    c = patterns.count("Pick a genuine decision, a real failure, or an irreversible step.")
    check("patterns: counts a three-item construction", c["rule_of_three"] == 1, str(c["rule_of_three"]))
    c = patterns.count("**Marking done and archiving are one action.**")
    check("patterns: counts a short bolded declarative as an aphorism", c["aphorism"] == 1, str(c["aphorism"]))
    c = patterns.count("It is not a style question, it's a correctness question.")
    check("patterns: counts negative parallelism", c["neg_parallel"] >= 1, str(c["neg_parallel"]))

    # ---- fingerprint: a dropped obligation is caught, a reworded one is not ------------------
    with tempfile.TemporaryDirectory() as d:
        before = write(d, "before.md",
                       "# Guide\n\nYou must archive a closed phase.\n\nNever delete a finding to tidy up.\n")
        # (a) an obligation removed outright
        after_drop = write(d, "after_drop.md", "# Guide\n\nYou must archive a closed phase.\n")
        r = fingerprint.diff(before, after_drop)
        dropped_texts = " ".join(x["text"].lower() for x in r["dropped"])
        check("fingerprint: a deleted obligation is reported dropped",
              r["droppedCount"] >= 1 and "delete a finding" in dropped_texts,
              f"droppedCount={r['droppedCount']}")
        # (b) the SAME obligation reworded — must NOT be a false alarm
        after_reword = write(d, "after_reword.md",
                             "# Guide\n\nA closed phase must be archived.\n\n"
                             "A finding must never be deleted merely to tidy up.\n")
        r2 = fingerprint.diff(before, after_reword)
        check("fingerprint: a reworded obligation is not a false alarm",
              r2["droppedCount"] == 0,
              f"droppedCount={r2['droppedCount']} {[x['text'] for x in r2['dropped']]}")
        # the stemmer must not make everything match: a file whose obligations are REPLACED by
        # different ones still reports the originals dropped.
        after_other = write(d, "after_other.md",
                            "# Guide\n\nYou must rotate the signing key every quarter.\n\n"
                            "Never expose a credential in a log line.\n")
        r3 = fingerprint.diff(before, after_other)
        check("fingerprint: stemming does not collapse distinct obligations",
              r3["droppedCount"] == 2, f"droppedCount={r3['droppedCount']}")

    # ---- fingerprint: the stemmer itself ------------------------------------------------------
    check("fingerprint: stem folds tense (delete/deleted)",
          fingerprint.stem("delete") == fingerprint.stem("deleted"),
          f"{fingerprint.stem('delete')} vs {fingerprint.stem('deleted')}")
    check("fingerprint: stem folds plural (finding/findings)",
          fingerprint.stem("finding") == fingerprint.stem("findings"))
    check("fingerprint: stem keeps distinct words distinct",
          fingerprint.stem("archive") != fingerprint.stem("evidence")
          and fingerprint.stem("rotate") != fingerprint.stem("restore"))

    # ---- ste: the caps, per register ---------------------------------------------------------
    rule_20 = "You must " + " ".join(f"w{i}" for i in range(18))          # 20 words, obligation -> RULE
    rule_21 = "You must " + " ".join(f"w{i}" for i in range(19))          # 21 words
    check("ste: a RULE is classified procedural", ste.register(rule_20) == "RULE", ste.register(rule_20))
    with tempfile.TemporaryDirectory() as d:
        p = write(d, "a.md", rule_20 + ".\n")
        check("ste: a 20-word RULE is within the procedural cap",
              ste.check([p])["violations"]["sentence_length"] == 0)
        p = write(d, "b.md", rule_21 + ".\n")
        check("ste: a 21-word RULE breaks the procedural cap",
              ste.check([p])["violations"]["sentence_length"] == 1)

        # RATIONALE gets the looser descriptive cap: the SAME length passes there
        rat_21 = " ".join(f"w{i}" for i in range(21))
        rat_26 = " ".join(f"w{i}" for i in range(26))
        p = write(d, "c.md", rat_21 + ".\n")
        res = ste.check([p])
        check("ste: 21 words as RATIONALE is within the descriptive cap",
              res["violations"]["sentence_length"] == 0 and res["by_register"]["RATIONALE"] == 1,
              str(res["by_register"]))
        p = write(d, "d.md", rat_26 + ".\n")
        check("ste: 26 words as RATIONALE breaks the descriptive cap",
              ste.check([p])["violations"]["sentence_length"] == 1)

        # REFERENCE is exempt: the same over-cap sentence inside a fence is never counted
        p = write(d, "e.md", "```\n" + rule_21 + ".\n```\n")
        res = ste.check([p])
        check("ste: an over-cap sentence inside a fence is exempt",
              res["violations"]["sentence_length"] == 0 and res["reference_chars"] > 0,
              f"violations={res['violations']['sentence_length']} ref={res['reference_chars']}")
        p = write(d, "front.md", "---\nname: x\ndescription: " + rat_26 + "\n---\n\nShort line here.\n")
        res = ste.check([p])
        check("ste: YAML frontmatter is not measured as prose",
              res["violations"]["sentence_length"] == 0, str(res["violations"]))

        p = write(d, "f.md", "| " + rule_21 + " |\n")
        check("ste: a table row is exempt", ste.check([p])["violations"]["sentence_length"] == 0)

        # paragraph cap
        p = write(d, "g.md", "\n\n".join(["Aa bb cc. Dd ee ff. Gg hh ii. Jj kk ll. Mm nn oo. Pp qq rr. Ss tt uu."]))
        check("ste: a paragraph over six sentences is reported",
              ste.check([p])["paragraphs"]["over_cap"] == 1)

    # ---- ste: the passive regression ---------------------------------------------------------
    check("ste: 'is done' counts as passive", ste.PASSIVE.search("A change is done when it ships") is not None)
    check("ste: 'is one' does NOT count as passive (regression)",
          ste.PASSIVE.search("A closed phase is one line") is None)
    check("ste: 'are one' does NOT count as passive (regression)",
          ste.PASSIVE.search("Marking done and archiving are one action") is None)
    check("ste: a sentence-initial gerund is reported",
          ste.GERUND.search("Asking should I continue is the same failure") is not None)

    # ---- the skill ships what it tells you to run ---------------------------------------------
    skill = os.path.join(ROOT, ".claude", "skills", "write-goodbehavior", "SKILL.md")
    body = open(skill, encoding="utf-8").read()
    for tool in ("patterns.py", "fingerprint.py", "ste.py"):
        check(f"skill ships {tool} it tells you to run",
              os.path.isfile(os.path.join(SCRIPTS, tool)) and tool in body)

    print(("test_write: all passed" if not failures else f"test_write: FAILED: {', '.join(failures)}"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
