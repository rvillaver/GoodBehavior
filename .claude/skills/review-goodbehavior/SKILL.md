---
name: review-goodbehavior
description: Review the change itself — every changed unit accounted for, findings written so someone can act on them, and a finding dropped only when the change proves it wrong. Use on a diff, a pull request, or a set of edits before they are called done; verify proves the behavior, this examines the change.
---

**Loop position:** called per item by `/gate-build-goodbehavior`, beside `/verify-goodbehavior`; or on its own against
a diff or pull request.

Verify answers *does the real thing work*; this answers *is the change itself sound* — the question a passing run
cannot reach, because a verified behavior can still rest on a race, a contract no caller learned about, or a key
that went into the history.

**The active profile** (`.claude/goodbehavior/profiles/`) sets what a changed unit is and which dimensions matter: a
diff hunk for software and infrastructure, a changed claim and its source for research, a reworked section for a
delivered artifact. Where a profile states its own review procedure (devops: "Reviewing a change"), follow that for
its specifics and this for the discipline below.

## Scope and account

1. **Enumerate the changed units from the real change**, not from the summary of it — `git diff --name-status
   <base>..<head>` (or the profile's equivalent). Untracked additions are entirely new material; read them whole.
2. **Group by contract, not by convenience.** A unit belongs with the others it is only correct *together* with: an
   interface and its implementations, a caller and the signature it calls, a schema and the config that fills it, the
   variants of one resource, a behavior and its tests. Review a group in one pass so a missing counterpart is visible.
3. **Reviewing one member does not cover the rest.** Being the smaller, generated, or secondary file is not a reason
   to skip it — a config left behind by its schema is the defect.
4. **Account for every unit**, and report the counts: reviewed, or **skipped with a concrete reason** (no access,
   generated, binary, out of scope — say which). A unit you did not open and did not list is the failure this step
   exists to stop; silence reads as "covered".

Whatever the project already runs — linters, scanners, type checks, its test suite — run it and treat the output as
evidence feeding the review. It is not the review: a clean scanner has no opinion about a dropped contract.

## Dimensions

Default, where the profile names none: **correctness** (logic, boundaries, error and empty paths, concurrency) ·
**security** (injection, credentials, permission checks, what the change exposes) · **performance** (work per call,
resources released, what saturates first) · **maintainability** (does it read as the surrounding code; names that
mean what they do) · **test coverage** (does the changed path have a case, including its boundaries).

Run them as separate looks rather than one sweep: `/audit-goodbehavior`'s multi-lens rule applies here too, at the
scale of a single change.

## Each finding

- **Where:** `file:line` (or the unit's address), and the rule, scanner or test that caught it if one did.
- **What's wrong:** one plain sentence.
- **What happens if it stays:** a concrete case, not a category ("a reader with no roles set loses their last
  selection", not "may cause issues").
- **Fix:** the exact change, as a short diff or the replacement lines, and what it costs or breaks.
- **Evidence:** the line, the output, or the read that establishes it — tagged `✔` observed firsthand or `⚠` inferred.

Rank by what happens if it stays, worst first: **P0** breaks or loses something · **P1** real but contained ·
**P2** style and polish, last.

## Dropping a finding — the rule

The two mistakes are not equally bad. A wrong finding costs the reader a few seconds. A correct finding you deleted
reaches nobody, and nobody learns it was dropped. So the default is to keep, and **removal needs proof from the
change itself**, on one of two grounds:

- **A — it is about something that is not there.** The symbol, statement or construct it describes appears nowhere in
  the unit it names. The same construct in a sibling unit does not rescue it.
- **B — a line contradicts it outright.** One line in the group refutes its central claim in plain text, with no chain
  of reasoning: it calls an identifier unused and a line uses it; it says a check is missing and the check is there;
  it says a value is hardcoded and the line reads it from a variable.

If you cannot point to the line that establishes A or B, keep the finding.

**Never dropped, judged before correctness is considered at all:** data loss or a silent behavioral change (a value,
message, default, status or error path the old version produced and the new one does not) · concurrency, ordering and
idempotency · memory, bounds and null handling · a contract left inconsistent (a declaration disagreeing with its
definition, a caller not updated, a counterpart not regenerated) · credentials and permissions (a key added, a check
weakened, an access path widened) · an input the code accepts and never uses. These are where a wrongly dropped
finding is most expensive and your own confidence is least reliable. Here you do not get to be confident. Keep it.

**Not grounds for removal:** you cannot confirm it (unverifiable is not incorrect — label it `⚠` and keep it); it is
low value (low value is not incorrectness, and ranking is not deleting); you disagree with the fix; it quotes a
slightly wrong line while describing something the change does contain; it is imprecise in passing while its central
claim holds.

The `✔`/`⚠` rule governs what you may **assert**; this rule governs what you may **delete**. They pull the same way:
labeling an uncertain finding is honest, deleting it is not.

## Report

- The counts first: units changed, reviewed, skipped — each skip with its reason.
- Findings by rank, worst first, in the format above.
- **Material changes in behavior, separately from defects.** A change that alters what an existing consumer gets is
  worth naming even when it is intentional and nothing is wrong: name the affected path, what it did before, what it
  does now, and the line that shows it. Say it once — if it explains a finding, it belongs there instead.
- What you did not review, and why. Then stop: a review ends in findings, not in fixes, unless the user asked for both.

## Anti-patterns

- A clean scanner, a green suite, or a small diff presented as a completed review.
- Reviewing the interesting file and letting its test, schema or config counterpart go unlisted.
- Dropping a finding because it felt uncertain, minor, or awkward to explain — the one failure this skill exists to stop.
- A finding with no `file:line`, or whose consequence is a category instead of a case.
