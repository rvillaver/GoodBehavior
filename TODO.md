# GoodBehavior — TODO

Open work on the bundle itself, and the log of what has been promoted into the method. Keep everything here
**generic** — GoodBehavior is a portable method, not a record of any one project. Project-specific instances are
where these lessons are *learned*; this file is where the **generic** form gets baked back into the loop, and
`/update-goodbehavior`'s 3-way merge is the carrier that takes it back out to every copy.

## Open

### The devops guard treats a `function` keyword segment as safe

**P0, confirmed on the current file, not fixed.** In `check_segment_words`, a segment whose binary is the shell
keyword `function` returns `None` — nothing here needs checking — so every command in that segment is unchecked.
The parenthesis form of a definition is handled; the keyword form is not. This skips the secret denies and the
load-generator rule too, both of which the profile states no answer can lift.

Fix direction: a definition must not short-circuit the segment. Strip the keyword and the wrapper, keep checking
what remains, so the body is judged where it appears. `test_guard` needs the keyword form beside its existing
parenthesis-form cases — its decisions all pass today with the hole, which is itself a coverage finding.

## Promoted into the loop (log)

- **2026-07-08 — generalize beyond dev + shrink the trust surface** (from three non-dev adoption attempts — a
  presentation, a research project, data processing — where adopt balked with "not meant for this"). (1) **Profiles**:
  the discipline is invariant; only *the-real-thing / verify / evidence* change by project type (truth source). Four
  composable cores (development · analysis · research · creative) + custom fallback; adopt now **elicits intent before
  surveying files** and must never decline a project. (2) **Behavioral done-gate**: verification vocabulary is honored
  only if something was actually run/observed after the last file change that turn — proof-words alone no longer pass.
  (3) **Deterministic mechanics**: install/update mechanics moved to `scripts/`; skills keep the judgment. (4)
  **Self-test**: `tests/run_all.py` — the bundle held to its own standard (hook behavior, install round-trip, update
  merge paths, drift lint).
- **2026-06-28 — four promotions distilled from an adopter survey** (a real project running the bundle; identity stripped,
  generic form only). (1) **Standing-proceed** — an earned escalation of trust: once the user has seen the gates hold,
  the loop may run a plan unattended, pausing only for a genuine design decision / real failure / irreversible step; it
  removes the pause *between* items, never a guardrail. Baked into `CLAUDE.md` (new "Standing-proceed" section + "Don't
  sidetrack") and `gate-build-`. (2) **Verified-vs-unverified labeling** — tag claims/findings `✔` firsthand vs `⚠`
  relayed; never let a `⚠` drive a build; re-read load-bearing state. Baked into `CLAUDE.md` "Honesty under pressure" +
  `audit-`/`gate-build-`. (3) **Adversarial, multi-lens audit** — run independent lenses (security / coverage-vs-journeys
  / completeness-wiring / flow-UX / coherence) and surface contradictions; into `audit-`. (4) **UAT plan** — a living
  manual user-test map (feature set → how to test → pass/fail close-out); new `/uatplan-goodbehavior` skill +
  `templates/UAT-PLAN.md`, wired into `verify-`/`gate-build-`/`audit-`.
- **2026-06-23 — adopt: separate run-locally from deploy-trigger and verify-target.** Surfaced while adopting a real
  push-to-deploy project (a managed host watching a branch + a managed backend): adopt had recorded the *local* run
  commands as "the dev approach" and missed that deploy was push-to-branch (host + CI auto-deploy) and that **verify runs
  against the deployed URL, not localhost** — and that a build-only pipeline catches no logic bugs. Baked generically into
  `/adopt-goodbehavior` Phase 1 (probe deploy/hosting config; analyze three facets) + Phase 2 (confirm the three facets
  separately; flag push=deploy; capture the verify URL).

## Archive

- [2026-06 → 2026-07 — the install/update thread, the promotion path, and the "report verified state" coverage
  gap](archive/TODO-2026.md) — closed and verified; kept whole, out of the working file.
