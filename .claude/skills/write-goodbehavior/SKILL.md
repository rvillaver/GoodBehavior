---
name: write-goodbehavior
description: Write or edit documentation and other human-facing material so every word is load-bearing and the structure meets ASD-STE100, under a fingerprint gate that proves no rule was lost. Use when producing or revising a document someone has to read. Not for code.
---

**Loop position:** called on its own, or as the last step of any change that produced prose a human will read.

**Scope — documentation and written material, not code.** Guides, references, reports, release notes,
UAT plans, onboarding docs, anything a reader opens. It does not touch source, code comments, commit
messages or identifiers; those answer to the project's code conventions, not to this.

Two standards apply together. **Load-bearing density** decides what earns a place: emphasis spent only
where it changes what a reader does. **ASD-STE100** decides the shape of what survives: short sentences,
active voice, one instruction at a time. Density is judged; structure is measured.

## The one test

> **Delete the device. If no reader would ACT differently, it was decoration.**

Applies to em dashes, bold, negations, parallelism, and abstraction alike. One test, not a checklist.

## Step 1 — classify before editing

Tag every span. The tag sets both what's allowed and which STE cap applies. **Never edit a span before
it is tagged**; most bad edits apply rationale rules to a RULE span, or the reverse.

| register | may use | hard limits | STE cap |
|---|---|---|---|
| **RULE** | imperative mood, bold, `never`/`must`/`don't` | must name an observable trigger **and** a concrete action | **20 words**, active, one instruction |
| **RATIONALE** | plain declarative | ≤2 sentences, no bold, no em dash; exists only to stop one predictable misapplication | **25 words**, passive only where the actor is unknown |
| **REFERENCE** | verbatim | **untouched** — examples, code, quoted output, provenance, incident records | **exempt, never counted** |

This mapping is not an analogy. STE caps a procedure tighter than a description because a procedure is
read while acting. A RULE is the procedural register, so it takes the procedural cap.

Most inflation lives in RATIONALE. Cutting there cannot weaken enforcement, by construction. **Start
there and stop there** unless a RULE is genuinely unclear.

## Step 2 — the six patterns

Count with `.claude/skills/write-goodbehavior/scripts/patterns.py` (per 1000 words). **Counts are a yardstick, not a verdict.**

1. **Em dash as default connector.** The biggest and most reliable win. An em dash appends without
   committing to a relation. **Replace it with the mark that names the relation.** Comma for an aside, colon for "this is what I
   mean", parens for genuinely optional, a period to end the thought. Keep the em dash for a real
   interruption.
   Budget: **RATIONALE ≤5 per 1000 words.** RULE spans are exempt.
2. **Negative parallelism** ("Not X. Not Y." / "it isn't A, it's B"). Cheap to emit, delays the claim.
   **Cut it in RATIONALE. Keep it in a RULE** where it names specific cheatable proxies, which is a real
   list rather than a rhythm. Check before hunting: a pass that "fixes" an absent pattern is waste.
3. **Aphoristic bolded rules.** *In direct tension with "bold the rules", and the tension is real:*
   bolding a rule mechanically produces a short bolded declarative. **Resolution: bold the rule, not the
   moral.** A bolded span must carry a trigger and an action someone can perform. `**Marking done and
   archiving are one action.**` states a rule. `**Writing "done" is only half an edit.**` states a moral:
   demote it to plain, and let the rule beneath it carry the bold. **Expect aphorism
   density to rise during a de-inflation pass**, and check each bolded span against the
   trigger-and-action test rather than against the count.
4. **Rule of three.** Once "A, B" is written, a third item arrives whether or not it exists. **Count the
   real items and write that many.** A two-item list is finished at two.
5. **Inflated abstraction.** Prefer the concrete noun. **Exception that is not optional: a term the
   project has DEFINED is vocabulary, not inflation.** Synonym-cycling a defined term is the real error.
   Under STE such terms register as Technical Names, which the spec permits beyond its dictionary.
6. **Corrective reversal** (state the naive view, then overturn it). **Lead with the claim.**

## Step 3 — structure, measured

```sh
python3 .claude/skills/write-goodbehavior/scripts/ste.py <file.md> [more.md ...]
```

Reports compliance per rule against the caps in Step 1, with REFERENCE excluded from every count.
**Target the structural rules at 80–90%, never 100%.** The last stretch costs more in precision than it
returns in clarity. A rule rewritten to fit a word count has been damaged, not improved.

When a sentence exceeds its cap, **split it at the clause that carries the second instruction.** Never
reach the cap by deleting a qualifier that was doing work.

**What this does not measure:** the approved dictionary, one-word-one-meaning, approved part-of-speech,
and noun clusters. **Never report a structural score as STE compliance** — four rules of fifty-three.

## Step 4 — the fingerprint gate

```sh
python3 .claude/skills/write-goodbehavior/scripts/fingerprint.py --diff <before-file-or-dir> <after-file-or-dir>
python3 .claude/skills/write-goodbehavior/scripts/patterns.py "label" '{"before":["<path>"],"after":["<path>"]}'
```

`fingerprint.py` extracts every obligation a document imposes, normalises to content words, and fuzzy-matches
before against after. **It fails loudly; it does not prove anything.** A flag means *a human must look at
this*, not *a rule was lost*.

**Adjudicate every flag by grepping the rewritten file for the obligation.** Never adjudicate by reading
the score. Each flag resolves to exactly one of:
- **present, reworded or sentence-split** → confirmed by grep, no action. Splitting one sentence into two
  is the commonest resolution once the caps are applied, and it is not a loss.
- **deliberate de-emphasis** (text kept, bold removed) → allowed only if the span is RATIONALE. Record it.
- **lost** → **restore it.** A dropped obligation is never an acceptable cost of style.

**Never retune the extractor, the budgets or the caps after seeing a result you don't like.** Freeze first.

## Never touch

- Imperative verbs in rules.
- The negation inside a prohibition (`never`, `don't`).
- Named failure modes and counterexamples.
- Operational definitions and their test.
- Provenance and dated incident records.
- Index hook lines.
- Deliberate asymmetries, and the parentheticals that explain them.
- Defined project vocabulary.

## Report

State before/after pattern counts, structural compliance, and the gate result as **numbers**. Report
units checked, flagged, confirmed present, deliberately de-emphasised, and **lost (must be 0)**. Name the
structural rules that moved, and the ones that did not. **Do not narrate that the prose "reads better."**

> **This skill governs documents, not the agent.** An agent's own register is set by an explicit rule,
> never by the style of the files it reads, so never rewrite an instruction file in order to change what
> an agent produces.
