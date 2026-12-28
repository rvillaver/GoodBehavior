#!/usr/bin/env python3
"""Structural + drift lint for the bundle itself.

Structure: profiles are well-formed and indexed; skill frontmatter names match their dirs; JSON
artifacts parse; python artifacts compile.
Drift: the invariant layer (CLAUDE.md core, verify/audit/roadmap skills, the hook, generic
templates) must not re-acquire dev-only phrasing — the exact regression the profile layer fixed.
Dev phrasing is allowed only where the development instantiation legitimately lives.
Prose budget: the always-loaded layer stays under a stated ceiling, no skill restates CLAUDE.md,
and the distributed files carry no provenance narration (when a probe was run, with which version).
Working set: a working document must not be mostly finished work — the bundle's own archiving rule,
enforced instead of merely stated."""
import subprocess
import hashlib, json, os, py_compile, re, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROFILES = ("development", "analysis", "research", "creative", "devops")
SLOTS = ("**the-real-thing:**", "**verify:**", "**evidence:**")
# devops guides (templates/profiles/devops/<name>.md): every practice is a `**rule:**` paired with a `**probe:**`
DEVOPS_GUIDES = ("baseline", "terraform", "shell", "aws", "azure", "gcp", "digitalocean", "onprem", "kubernetes", "helm",
                 "docker", "ansible", "ci", "python", "observability")

# files that must stay artifact-agnostic (the invariant layer)
INVARIANT_FILES = [
    "CLAUDE.md",
    ".claude/skills/verify-goodbehavior/SKILL.md",
    ".claude/skills/audit-goodbehavior/SKILL.md",
    ".claude/skills/roadmap-goodbehavior/SKILL.md",
    ".claude/hooks/done-gate.py",
    "templates/MEMORY.md",
    "templates/UAT-PLAN.md",
    "templates/ROADMAP.md",
    "templates/PRODUCTION-BACKLOG.md",
]
# dev-only phrasing that must not reappear there as a UNIVERSAL claim. Lines that mention a
# profile ("per the profile", "for software", "development") are instantiations, not regressions.
DEV_CODED = re.compile(r"(UI \+ backend|the real UI|UI \*and\* (the real )?backend|run the app\b)", re.I)
PROFILE_SCOPED = re.compile(r"(profile|for software|development|dev app|dev project)", re.I)
# provider names belong in the devops guides, never in the invariant layer
PROVIDER_CODED = re.compile(r"\b(AWS|Amazon|Azure|GCP|Google Cloud|DigitalOcean|gcloud|doctl)\b")


def unpaired_rules(body):
    """Return rules (first 60 chars) with no `**probe:**` before the next rule or heading."""
    bad, rule = [], None
    for ln in body.splitlines():
        if "**rule:**" in ln or ln.startswith("#"):
            if rule:
                bad.append(rule)
            rule = ln.strip()[:60] if "**rule:**" in ln else None
        elif "**probe:**" in ln:
            rule = None
    return bad + ([rule] if rule else [])


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def main():
    failures = []

    def check(label, cond, detail=""):
        print(f"  {'PASS' if cond else 'FAIL'}  {label}" + (f" — {detail}" if not cond and detail else ""))
        if not cond:
            failures.append(label)

    # profiles well-formed
    for p in PROFILES:
        body = read(f"templates/profiles/{p}.md")
        check(f"profile {p}: three slots + use-when + truth-source",
              all(s in body for s in SLOTS) and "use-when:" in body and "truth-source:" in body)
    index = read("templates/profiles/INDEX.md")
    for p in PROFILES:
        check(f"INDEX links {p}.md", f"({p}.md)" in index)

    # devops guides: present, and every rule carries its live probe
    for g in DEVOPS_GUIDES:
        rel = f"templates/profiles/devops/{g}.md"
        if not os.path.isfile(os.path.join(ROOT, rel)):
            check(f"devops guide {g}: exists", False, rel)
            continue
        body = read(rel)
        bad = unpaired_rules(body)
        check(f"devops guide {g}: every rule has a probe", "**rule:**" in body and not bad,
              f"e.g. {bad[0]!r}" if bad else "no rules found")

    # the profile's own checklist command puts every rule in a batch, except sections the area batches own
    cmd = re.search(r"```sh\n\s*(awk .*?)\n\s*```", read("templates/profiles/devops.md"), re.S).group(1)
    cmd = cmd.replace(".claude/goodbehavior/profiles/devops/*.md", "templates/profiles/devops/*.md")
    rows = subprocess.run(cmd, shell=True, cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    batched = {(r.split("|")[2].strip().rsplit("-", 1)[0], r.split("|")[3].strip()) for r in rows}
    area_only = {"Backup and DR", "Observability", "Workloads", "Releases", "Cluster and upgrades",
                 "Namespaces and environments", "Before running a script", "Before running a playbook",
                 "Alerting", "Metrics", "Logs"}
    dropped = set()
    for g in DEVOPS_GUIDES:
        section = None
        for ln in read(f"templates/profiles/devops/{g}.md").splitlines():
            if ln.startswith("## "):
                section = ln[3:]
            elif ln.startswith("- **rule:**") and (g, section) not in batched and section not in area_only:
                dropped.add(f"{g}: {section}")
    check("checklist command puts every guide section in a batch", rows and not dropped,
          "missing: " + ", ".join(sorted(dropped)))

    # skill frontmatter name == dir name
    skills_dir = os.path.join(ROOT, ".claude", "skills")
    for d in sorted(os.listdir(skills_dir)):
        skill = os.path.join(skills_dir, d, "SKILL.md")
        if not os.path.isfile(skill):
            continue
        m = re.search(r"^name: (.+)$", read(f".claude/skills/{d}/SKILL.md"), re.M)
        check(f"skill {d}: frontmatter name matches dir", bool(m) and m.group(1).strip() == d)

    # JSON artifacts parse
    for rel in (".claude/settings.json", "templates/manifest.json"):
        try:
            json.loads(re.sub(r"^\s*//.*$", "", read(rel), flags=re.M))
            check(f"{rel} parses as JSON", True)
        except Exception as e:
            check(f"{rel} parses as JSON", False, str(e))

    # python artifacts compile
    with tempfile.TemporaryDirectory() as td:
        for rel in (".claude/hooks/done-gate.py", "scripts/install.py", "scripts/update.py",
                    "templates/profiles/devops/guard.py"):
            try:
                py_compile.compile(os.path.join(ROOT, rel), doraise=True,
                                   cfile=os.path.join(td, os.path.basename(rel) + "c"))
                check(f"{rel} compiles", True)
            except Exception as e:
                check(f"{rel} compiles", False, str(e))

    # drift: invariant layer must not re-acquire unscoped dev-only phrasing
    for rel in INVARIANT_FILES:
        offenders = [ln.strip() for ln in read(rel).splitlines()
                     if DEV_CODED.search(ln) and not PROFILE_SCOPED.search(ln)]
        check(f"{rel}: no unscoped dev-coded phrasing", not offenders,
              f"e.g. {offenders[0][:90]!r}" if offenders else "")
        named = [ln.strip() for ln in read(rel).splitlines() if PROVIDER_CODED.search(ln)]
        check(f"{rel}: provider-neutral", not named, f"e.g. {named[0][:90]!r}" if named else "")

    # every roadmap item names the objective it serves: an item serving none is not a NOW item. The
    # field is what makes that answerable from the document instead of from judgement in the moment.
    roadmap = read("templates/ROADMAP.md")
    items = [ln for ln in roadmap.splitlines() if re.match(r"^\s*- \[ \] \*\*R\d+\*\*", ln)]
    check("ROADMAP template: at least one item pattern", bool(items))
    missing = [ln.strip()[:60] for ln in items if "serves:" not in ln]
    check("ROADMAP template: every item pattern names the objective it serves", not missing,
          f"{len(missing)} without `serves:`, e.g. {missing[0]!r}" if missing else "")

    # the chat-agent port is a SEPARATE document, not a copy: it paraphrases the principles for an
    # assistant with no filesystem, hooks or skills, so nothing can prove the two agree (zero shared
    # 12-word runs). This only guarantees the question is asked in the change that moves CLAUDE.md.
    ported_rel = "chat-agents/ported-from.json"
    if os.path.isfile(os.path.join(ROOT, ported_rel)):
        rec = json.loads(read(ported_rel))
        actual = hashlib.sha256(open(os.path.join(ROOT, "CLAUDE.md"), "rb").read()).hexdigest()
        check("chat-agent port: reconciled against the current CLAUDE.md",
              rec.get("sha256") == actual,
              f"CLAUDE.md moved — re-read chat-agents/goodbehavior.md for what it now has to carry, "
              f"then set {ported_rel} sha256 to {actual}")

    # prose budget: the always-loaded layer is the scarce resource — CLAUDE.md plus every skill's
    # description line (bodies load on demand). A ceiling makes growth a decision, not a drift.
    ALWAYS_LOADED_MAX, SKILL_MAX, SHINGLE = 10_500, 15_000, 12
    desc_bytes, bodies = 0, {}
    for d in sorted(os.listdir(skills_dir)):
        rel = f".claude/skills/{d}/SKILL.md"
        if not os.path.isfile(os.path.join(ROOT, rel)):
            continue
        body = read(rel)
        bodies[d] = body
        front = re.search(r"^---\n(.*?)\n---\n", body, re.S)
        desc = re.search(r"^description:.*?(?=\n[a-z-]+:|\Z)", front.group(1) if front else "", re.S | re.M)
        desc_bytes += len(desc.group(0).encode()) if desc else 0
    always = len(read("CLAUDE.md").encode()) + desc_bytes
    check(f"budget: always-loaded layer <= {ALWAYS_LOADED_MAX} bytes", always <= ALWAYS_LOADED_MAX,
          f"{always} bytes (CLAUDE.md + skill descriptions) — trim, or raise the ceiling deliberately")
    over = {d: len(b.encode()) for d, b in bodies.items() if len(b.encode()) > SKILL_MAX}
    check(f"budget: every skill body <= {SKILL_MAX} bytes", not over, str(over))

    # no restatement: a skill that repeats CLAUDE.md creates a second copy that drifts on the next edit.
    def shingles(text):
        words = re.sub(r"[^a-z0-9 ]", " ", re.sub(r"`[^`]*`", " ", text.lower())).split()
        return {" ".join(words[i:i + SHINGLE]) for i in range(len(words) - SHINGLE + 1)}
    principles = shingles(read("CLAUDE.md"))
    for d, body in bodies.items():
        shared = sorted(shingles(body) & principles)
        check(f"skill {d}: does not restate CLAUDE.md", not shared,
              f"{len(shared)} shared {SHINGLE}-word runs, e.g. {shared[0][:70]!r} — point at the principles instead"
              if shared else "")

    # no provenance narration: a distributed rule states what to check, never when we last checked it.
    PROVENANCE = re.compile(
        r"\(tested\b|\btested (?:in|with|against|on)\b|(?:were|was) run (?:in|with|against)\b"
        r"|\bwe (?:tested|ran|checked)\b|\bas of 20\d\d\b"
        r"|\b(?:January|February|March|April|May|June|July|August|September|October|November|December) 20\d\d\b",
        re.I)
    narrated = []
    for base in ("templates", ".claude"):
        for dirpath, _, filenames in os.walk(os.path.join(ROOT, base)):
            for fn in filenames:
                if not fn.endswith(".md"):
                    continue
                rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
                narrated += [f"{rel}: {ln.strip()[:80]}" for ln in read(rel).splitlines()
                             if PROVENANCE.search(ln)]
    check("distributed prose: no provenance narration", not narrated,
          narrated[0] if narrated else "")

    # working set: "marking done and archiving are one action" (CLAUDE.md). A working document that is mostly
    # ticked boxes is the failure that rule names, so count them instead of trusting the discipline. An archive is
    # all-closed by definition; docs/ is gitignored self-dev scratch.
    CLOSED_MAX = 2 / 3
    stale = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", "__pycache__", "archive", "docs")]
        for fn in sorted(filenames):
            if not fn.endswith(".md"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
            body = read(rel)
            closed = len(re.findall(r"^\s*[-*] \[x\]", body, re.M | re.I))
            total = closed + len(re.findall(r"^\s*[-*] \[ \]", body, re.M))
            if total >= 5 and closed / total > CLOSED_MAX:
                stale.append(f"{rel}: {closed}/{total} items closed — archive them and leave a digest line")
    check("working set: no working document is mostly finished work", not stale, stale[0] if stale else "")

    # upward-infection guard: nothing machine-local may flow into the bundle. Promotions must be
    # identity-stripped, generic form (TODO.md's standing rule) — a /Users/... path is the most
    # reliable mechanical tell that a project-local detail leaked upstream.
    local_path = re.compile(r"(/Users/|/home/\w|[A-Z]:\\Users)")
    leaks = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", "__pycache__", "tests", "docs")]
        for fn in filenames:
            if not fn.endswith((".md", ".py", ".json")):
                continue
            rel = os.path.relpath(os.path.join(dirpath, fn), ROOT)
            hits = [ln.strip()[:90] for ln in read(rel).splitlines() if local_path.search(ln)]
            leaks += [f"{rel}: {h}" for h in hits]
    check("bundle: no machine-local absolute paths (upward-infection guard)", not leaks,
          leaks[0] if leaks else "")

    print(f"test_lint: {'FAILED: ' + '; '.join(failures) if failures else 'all passed'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
