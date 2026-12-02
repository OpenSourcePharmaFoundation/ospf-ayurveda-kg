# Local LLM skills

category: C
model: opus
effort: high
permissions: auto

Plan doc: `docs/todos/todo-local-llm-skills.md`. Builds sixteen `llm-*` Claude Code skills
under `.claude/skills/`, a shared conventions doc, a compute lock and a skill linter.

Run with `claude-chain docs/prompts/local-llm-skills-2026-12-02-prompt.md --stop-on-fail`.

Rules that apply to every step (restated in each step body, since agents cannot read this zone):
- Work directly on branch `local-llm-subproject`. No worktrees. No push, no PR.
- Commit your own files by explicit path. No AI attribution. Never touch the repo-root `README.md`.
- Never read `data/holdout/`, `data/processed-blinded-*/` or any `UNBLINDING*` file.
- Write skills; do not run them. No installs, no downloads, no model runs.
- Memory safety (convention C20): every heavy job in a skill goes through the compute gate with `--need-gb`.

## Step 1 Foundation

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first. You are carrying
out **Step 1 — Foundation**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. You are writing the foundation the other fifteen skills stand on, and the first
three skills. You write skills; you do not run them.

**Before you start,** check what is already done: read the plan doc's `## Status` sections,
run `git log --oneline -15`, `ls .claude/skills/ | grep '^llm-'`, `ls local-llm/docs local-llm/tools 2>/dev/null`.
If an earlier attempt at this step partly succeeded, continue from there.

**An earlier attempt at this step was stopped on purpose** so the plan could be revised
(see the "Revised" line at the top of the plan doc). It may have left
`local-llm/docs/agent-build-conventions.md`, `local-llm/tools/compute_lock.py`,
`scripts/check_llm_skills.py` and an edit to `local-llm/data/.gitignore` on disk,
uncommitted. Those were written against the *old* plan, in which the tool was a plain
lock. Keep what is still right, and bring each file up to the revised plan: conventions
C3, C4, C13 and the new C20; the gate specification and the linter's memory rules in
Design §4; the Serial Compute requirement in Design §2. Do not assume they are correct
because they exist.

**Read for context** (the plan doc's "Background a step needs" table lists these):
`local-llm/local-ai-network-plan.md` in full, `local-llm/README.md`,
`.claude/skills/drug-discovery-pipeline/SKILL.md` (house style for an orchestrator skill),
`.claude/skills/new-claude-command/SKILL.md` (frontmatter convention),
`src/holdout/README.md`, and the `ospf` dispatcher script at the repo root.

**What to deliver, in this order.**

1. `local-llm/docs/agent-build-conventions.md` — from plan doc Design §1 (rules C1–C19).
   Keep the rule numbers so skills can cite them. You may expand wording and add short
   examples; do not change the substance. 200–350 lines.
2. `local-llm/tools/compute_lock.py` — the memory-aware compute gate, plan doc Design §4:
   `probe`, `status`, `run` (admission, watchdog, cleanup hook, memory log) and
   `selftest`. Standard library only; it must run with the bare system `python3` (there is
   no venv and no third-party package is installed). This tool is what stands between the
   skills and a frozen machine, so implement every admission rule, every watchdog
   condition and both distinct exit codes (75 refused, 99 killed) exactly as specified,
   and make the self-test prove each one. Confirm the three macOS probes parse on this
   machine (`/usr/bin/memory_pressure`, `sysctl -n kern.memorystatus_vm_pressure_level`,
   `sysctl -n vm.swapusage`) and keep the `vm_stat` fallback. Add `.locks/` and `runtime/`
   to `local-llm/data/.gitignore`.
3. `scripts/check_llm_skills.py` — plan doc Design §4, including the rule about not
   mistaking `local-llm-subproject` and similar strings for skill names. Standard library
   only. Its first docstring line is the one-line description `./ospf help` prints.
4. Skills `.claude/skills/llm-readiness/SKILL.md`,
   `.claude/skills/llm-runtime-setup/SKILL.md`,
   `.claude/skills/llm-offload-audit/SKILL.md` — each following the skill contract in plan
   doc Design §2 and its own specification in Design §3. Make them specific to this
   project: real paths, real data files, real numbers. Check with `ls` every path you say
   exists today; mark paths the skill will create with "(creates)". The agent prompt
   templates must be written out in full, not sketched.
5. A cold-read test of each of the three skills, as the plan doc's "Steps" section
   describes. Launch the three cold-read subagents in one message so they run in
   parallel. Fix what they trip on.

**Checks that must pass before you commit:**

```bash
python3 local-llm/tools/compute_lock.py selftest
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status
python3 scripts/check_llm_skills.py --only llm-readiness,llm-runtime-setup,llm-offload-audit
./ospf help | grep check_llm_skills
```

Record the `probe` output in your status section. The self-test must stay under 0.5 GB; if
the machine is at critical pressure when you run it, wait a few minutes and retry rather
than loosening a threshold.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. The only gated jobs you run in this step are the tiny ones inside the gate's own
self-test.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model. The only programs you run are the two tools above, `git`, `./ospf help`, and
  read-only shell commands.
- Never read `data/holdout/`, `data/processed-blinded-*/`, or any file whose name contains
  `UNBLINDING`.
- Do not edit any existing skill, `CLAUDE.md`, `requirements.txt`, anything under `data/`
  or `src/`, or the repo-root `README.md` (it has the user's uncommitted changes — do not
  stage or commit it).
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.
- If a write under `.claude/skills/` is refused, do not work around it: record it in the
  status section and end with a `result:` line that says so.

**Commit** when the checks pass. Stage and commit only the files you created or changed, by
explicit path, plus the plan doc with your status section:

```bash
git add -- <paths>
git commit -m "feat: add local LLM skill conventions, compute lock, linter and first three llm skills" -- <paths>
```

Commit format is conventional lower-case (`feat: …`, `docs: …`), one line under 100
characters. **No AI attribution of any kind** in the message. Never `git add -A`, never a
bare `git commit`, never `--no-verify`. Do not commit the chain file under `docs/prompts/`
or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 2 Data and evaluation skills

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 2 — Data and
evaluation assets**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'`. If an earlier attempt at this step partly succeeded,
continue from there.

**Read for context:** `local-llm/docs/agent-build-conventions.md` (written by Step 1 — the
rules every skill cites), the three skills Step 1 wrote under `.claude/skills/llm-*/` (match
their structure, tone and level of detail), `local-llm/local-ai-network-plan.md` in full
(§2 data contracts, §3 entity linking, §5 "the label problem", §9 evaluation matter most
here), `local-llm/README.md`, `docs/notes/local-llm-implementation-plan.md` (the
`QUERY_PATTERNS` keyword rules), `src/holdout/README.md`. List `data/processed/` and the
directory names under `data/reports/` so the skills name real files — but do not open
anything under `data/holdout/`, `data/processed-blinded-*/`, or any `UNBLINDING*` file.

**What to deliver.** Three skills, each following the skill contract in plan doc Design §2
and its specification in Design §3:

- `.claude/skills/llm-gold-sets/SKILL.md`
- `.claude/skills/llm-distill-dataset/SKILL.md`
- `.claude/skills/llm-embedding-index/SKILL.md` (`allowed-tools` also lists `WebSearch WebFetch`)

Make them specific to this project: real paths, real data files, real row counts where
they help. Check with `ls` every path you say exists today; mark paths the skill will
create with "(creates)". Write the agent prompt templates out in full. Get the leakage
rules exactly right: gold items never enter training data, splits are by entity, holdout
material is never read.

Then run a cold-read test of each skill, as the plan doc's "Steps" section describes,
launching the three cold-read subagents in one message. Fix what they trip on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-gold-sets,llm-distill-dataset,llm-embedding-index
```

If the linter rejects something that is right, fix the skill to fit. Change the linter only
if its rule is wrong; then re-run it over every `llm-*` skill that exists and say so in your
status section.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the repo-root `README.md` (it has the user's uncommitted
  changes — do not stage or commit it).
- If you find an earlier `llm-*` skill contradicting the conventions doc, fix the skill,
  not the conventions, and record it.
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm skills for gold sets, distillation datasets and embedding index" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 3 Model building and evaluation skills

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 3 — Model building
and evaluation**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'`. If an earlier attempt at this step partly succeeded,
continue from there.

**Read for context:** `local-llm/docs/agent-build-conventions.md`, every existing
`.claude/skills/llm-*/SKILL.md` (match their structure and detail; these three skills
consume what `llm-gold-sets`, `llm-distill-dataset` and `llm-runtime-setup` produce, so use
the same file paths and formats those skills define), `local-llm/local-ai-network-plan.md`
in full (§3 and §6 model candidates, §9 evaluation, §10 exit criteria, §12 risks),
`local-llm/README.md` (the Phase A lesson about MRR versus AUC),
`docs/todos/2026-07-27-local-llm-todo.md` (the "RAG, not fine-tuning" decision). Do not
open anything under `data/holdout/`, `data/processed-blinded-*/`, or any `UNBLINDING*` file.

**What to deliver.** Three skills, each following the skill contract in plan doc Design §2
and its specification in Design §3:

- `.claude/skills/llm-model-bakeoff/SKILL.md` (`allowed-tools` also lists `WebSearch WebFetch`)
- `.claude/skills/llm-finetune/SKILL.md` (`allowed-tools` also lists `WebSearch WebFetch`)
- `.claude/skills/llm-eval/SKILL.md`

Two things to get right here:

- **The serial-compute discipline.** These are the skills that load models most. Every
  model-loading command goes through the compute gate with `--class g --need-gb <N>`, a
  timeout and an unload hook; the measured budget in conventions C13 and C20 governs
  which candidates are even eligible. Spell out the queue of gated jobs, smallest first,
  who runs each, and what happens when the gate refuses one — in a bake-off, "does not
  fit this machine" is a recorded result and peak memory is a scored column; in a
  fine-tune, the first run is always the smallest configuration, run to measure.
- **Verify, do not recall.** Do not write model tags, sizes or trainer flags as facts.
  Name candidates as starting points and make the skill instruct its reader to confirm
  current tags and flags at run time (convention C15). You yourself must not look these up
  or install anything in this step.

Write the agent prompt templates out in full. Check with `ls` every path you say exists
today; mark paths the skill will create with "(creates)".

Then run a cold-read test of each skill, as the plan doc's "Steps" section describes,
launching the three cold-read subagents in one message. Fix what they trip on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-model-bakeoff,llm-finetune,llm-eval
```

If the linter rejects something that is right, fix the skill to fit. Change the linter only
if its rule is wrong; then re-run it over every `llm-*` skill that exists and say so in your
status section.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the repo-root `README.md` (it has the user's uncommitted
  changes — do not stage or commit it).
- If you find an earlier `llm-*` skill contradicting the conventions doc, fix the skill,
  not the conventions, and record it.
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm skills for model bake-off, fine-tuning and evaluation" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 4 Tier builder skills part 1

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 4 — Tier builders,
part 1**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'`. If an earlier attempt at this step partly succeeded,
continue from there.

**Read for context:** `local-llm/docs/agent-build-conventions.md`, every existing
`.claude/skills/llm-*/SKILL.md` (match their structure and detail, and reuse the file paths
and formats they define for gold sets, the model registry, the runtime client and the
embedding index), `local-llm/local-ai-network-plan.md` in full (§2 data contracts, §3
Tier 1, §4 Tier 2, §5 Tier 3, §8 data readiness, §9, §10, §11 are what these skills
implement), `local-llm/README.md`, and the existing GNN code the Tier 2 and Tier 3 builders
extend: `local-llm/gnn/schema.py`, `export_graph.py`, `model.py`, `evaluate.py`,
`train_link_prediction.py`, `predict.py`. Also `docs/notes/local-llm-implementation-plan.md`
(Cypher templates that become expansion patterns; `QUERY_PATTERNS`). List `data/processed/`
so the skills name real input files. Do not open anything under `data/holdout/`,
`data/processed-blinded-*/`, or any `UNBLINDING*` file.

**What to deliver.** Three skills, each following the skill contract in plan doc Design §2
and its specification in Design §3:

- `.claude/skills/llm-intake-builder/SKILL.md` — Tier 1, roadmap Phase C
- `.claude/skills/llm-subgraph-builder/SKILL.md` — Tier 2, Phases B and G
- `.claude/skills/llm-analysis-builder/SKILL.md` — Tier 3, Phases D and H

What matters most in these three:

- **Wave 0 is the contract.** Each skill has its orchestrator write the slice's
  `schemas.py` (the pydantic models from network plan §2) before any agent is launched,
  and names which slice owns which model so two builders never define the same class.
- **File ownership is disjoint** inside each wave (convention C5), and the owned-files
  column in each Parallel Agent Plan table is complete.
- **Note the path decision of 2026-09-14** (network plan §11): the plan's `src/intake/`,
  `src/subgraph/`, `src/classical_ml/` are really `local-llm/intake/`, `local-llm/subgraph/`,
  `local-llm/classical_ml/`, with outputs under `local-llm/data/`. `local-llm` is not an
  importable package name, so scripts are run by path. The one exception is the PubChem
  descriptor fetcher, which is a scraper and belongs in `src/scrapers/pubchem/`.
- **Exit criteria and baselines** come from network plan §9 and §10, word for word where
  possible, and each skill says what ships if the criterion is missed.

Write the agent prompt templates out in full. Check with `ls` every path you say exists
today; mark paths the skill will create with "(creates)".

Then run a cold-read test of each skill, as the plan doc's "Steps" section describes,
launching the three cold-read subagents in one message. Fix what they trip on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-intake-builder,llm-subgraph-builder,llm-analysis-builder
```

If the linter rejects something that is right, fix the skill to fit. Change the linter only
if its rule is wrong; then re-run it over every `llm-*` skill that exists and say so in your
status section.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model. Do not write the tier code itself — only the skills that will build it.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, any file under `local-llm/gnn/`, or the repo-root `README.md`
  (it has the user's uncommitted changes — do not stage or commit it).
- If you find an earlier `llm-*` skill contradicting the conventions doc, fix the skill,
  not the conventions, and record it.
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm builder skills for intake, subgraph pruning and classical analysis" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 5 Tier builder skills part 2 and porting

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 5 — Tier builders,
part 2, and porting**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'`. If an earlier attempt at this step partly succeeded,
continue from there.

**Read for context:** `local-llm/docs/agent-build-conventions.md`, every existing
`.claude/skills/llm-*/SKILL.md` (match their structure and detail; reuse the schemas, file
paths and formats the tier builders from Step 4 define — the synthesis tier consumes
`AnalysisResult`, the pipeline imports from every slice), `local-llm/local-ai-network-plan.md`
in full (§6 Tier 4, §7 orchestration and the follow-up re-entry table, §9, §10, §11, §12),
`docs/notes/local-llm-implementation-plan.md` (the closed-world system prompt and prompt
templates that move into the synthesis slice). For the porting skill also read
`.claude/skills/drug-discovery-pipeline/SKILL.md` (the JSON schema each remote expert
returns), `.claude/skills/disease-explorer/SKILL.md`, and at least three expert skills that
differ in how computable they are — `.claude/skills/admet-predictor/SKILL.md`,
`.claude/skills/candidate-ranker/SKILL.md`, `.claude/skills/literature-reviewer/SKILL.md` —
and list the directory names under `data/reports/` to see where archived remote-agent
output lives. Do not open anything under `data/holdout/`, `data/processed-blinded-*/`, or
any `UNBLINDING*` file.

**What to deliver.** Three skills, each following the skill contract in plan doc Design §2
and its specification in Design §3:

- `.claude/skills/llm-synthesis-builder/SKILL.md` — Tier 4, roadmap Phase E
- `.claude/skills/llm-pipeline-builder/SKILL.md` — orchestrator and sessions, Phases F and I
- `.claude/skills/llm-expert-port/SKILL.md` — port a Claude expert skill to local code

What matters most in these three:

- **Synthesis:** the closed-world verifier is the point of the tier. The skill must make
  its reader build `verify.py` so that every entity, number and PMID in an answer is
  checked against the `AnalysisResult`, and must include a red-team agent whose fixtures
  try to make the model add unsupported facts.
- **Pipeline:** the exit criterion is that a follow-up question re-runs only the tiers
  whose inputs changed (network plan §7 table). The skill must have a test prove it, and
  must have tier stubs built so the pipeline is testable before every tier exists. Note
  the plan's `src/RAG/synthesis/` and `src/pipeline/` are really `local-llm/synthesis/`
  and `local-llm/pipeline/` (path decision of 2026-09-14, network plan §11).
- **Expert port:** one porter agent per expert skill, each owning
  `local-llm/experts/<name>/`, and a *different* agent checking parity against the
  archived remote output (convention C10). The local expert keeps the remote agent's JSON
  output schema so it is a drop-in. The skill proposes hybrid routing; it never edits the
  existing expert or pipeline skills without the user's approval. Include a short table
  classifying the sixteen expert skills by how portable they look (mostly computable /
  mixed / mostly judgement or literature), as a starting point the reader must confirm
  against the offload backlog.

Write the agent prompt templates out in full. Check with `ls` every path you say exists
today; mark paths the skill will create with "(creates)".

Then run a cold-read test of each skill, as the plan doc's "Steps" section describes,
launching the three cold-read subagents in one message. Fix what they trip on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-synthesis-builder,llm-pipeline-builder,llm-expert-port
```

If the linter rejects something that is right, fix the skill to fit. Change the linter only
if its rule is wrong; then re-run it over every `llm-*` skill that exists and say so in your
status section.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model. Do not write the tier code itself — only the skills that will build it.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the repo-root `README.md` (it has the user's uncommitted
  changes — do not stage or commit it).
- If you find an earlier `llm-*` skill contradicting the conventions doc, fix the skill,
  not the conventions, and record it.
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm skills for synthesis, pipeline orchestration and expert porting" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 6 Master orchestrator and index

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including the
`## Status` sections earlier steps appended. You are carrying out **Step 6 — Master
orchestrator and index**.

**What this chain is for.** The project wants to replace its remote-LLM analysis pipelines
with a local AI network (`local-llm/local-ai-network-plan.md`). This chain writes sixteen
Claude Code skills that will later *build* that network, each by launching subagents in
parallel. Fifteen exist; you write the sixteenth, which drives the others, and the index.
You write skills; you do not run them.

**Before you start,** check what is already done: `git log --oneline -15`,
`ls .claude/skills/ | grep '^llm-'` (expect fifteen, or sixteen if this step was partly
done). If fewer than fifteen exist, record which are missing in your status section and end
with a `result:` line saying the step could not proceed — do not write the missing skills
yourself.

**Read for context:** `local-llm/docs/agent-build-conventions.md`, **all fifteen**
`.claude/skills/llm-*/SKILL.md` in full, `local-llm/local-ai-network-plan.md` §10 (roadmap
and dependencies), `local-llm/README.md`, and `.claude/skills/drug-discovery-pipeline/SKILL.md`
(the project's model for an orchestrator that runs phases of parallel agents).

**What to deliver.**

1. `.claude/skills/llm-build/SKILL.md` — the master orchestrator, per the skill contract
   in plan doc Design §2 and its specification in Design §3. Specifics:
   - Modes `status`, `next`, `phase <letter>`, `all`, chosen from the text after the
     command.
   - It reads `local-llm/docs/build-status.md` and the newest
     `local-llm/data/readiness/*.json`, and applies a dependency graph. Build that graph
     from what the fifteen skills' `Preconditions` sections **actually say**, not only
     from the plan doc. Where they disagree with the plan doc's graph, the skills win;
     note the difference in your status section.
   - **Flattening** (convention C7): a spawned agent cannot be assumed able to spawn
     agents, so `llm-build` does not launch "an agent that runs a skill". For each
     unblocked skill it reads that skill's Parallel Agent Plan and Agent Prompt Templates
     and launches those workers itself, the workers of several skills in one message,
     then carries out each skill's Integration and Verification section. Say exactly how
     to keep file ownership disjoint across skills launched together, and include a table
     of which skills can safely run in the same wave.
   - All gated jobs from every skill go into one queue run through the compute gate,
     smallest first. It probes memory before each wave and between gated jobs, never
     launches more than six agents in a wave, and stops the build if the gate refuses or
     kills a job twice (convention C20).
   - **Chain mode** for builds too big for one session: use `/create-chain` to write a
     chain file with one step per skill for the user to launch with `claude-chain`. Each
     step is a full session and fans out by itself. The skill writes the chain file; it
     does not launch it.
   - It stops and reports rather than building past a failed exit criterion.
2. `local-llm/docs/skills-index.md` — one table of all sixteen skills (skill, what it
   builds, roadmap phase, number of parallel agents, G-class jobs, depends on, typical
   invocation), the dependency graph, and a "where to start" path for a fresh checkout
   (which begins with `/llm-readiness` or `/llm-build status`).
3. A short "Skills" section added to `local-llm/README.md` pointing at the index and the
   conventions doc. Add that section only; leave every other line of the file as it is.

Run a cold-read test of `llm-build` as the plan doc's "Steps" section describes: one fresh
subagent given only the skill path, asked what it would launch on a fresh checkout in
`next` mode, with which owned files, and what is ambiguous. Fix what it trips on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --expect-all
```

Fix any skill the full check flags (a cross-reference to a skill name that does not exist,
for instance). Change the linter only if its rule is wrong.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. You yourself run no gated job in this step.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the **repo-root** `README.md` (it has the user's uncommitted
  changes — do not stage or commit it; `local-llm/README.md` is a different file and is
  the one you edit).
- You cannot ask anyone a question. If the plan is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.

**Commit** when the check passes: only the files you created or changed, by explicit path,
plus the plan doc with your status section.

```bash
git add -- <paths>
git commit -m "feat: add llm-build orchestrator skill and local LLM skills index" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----

## Step 7 Final verification

model: sonnet
effort: high

<!-- BEGIN CHAIN-STEP-PREAMBLE -->
**Standard chain-step constraints — follow these before and during the task below:**

1. **Read `CLAUDE.md` and the plan doc first.** Read `CLAUDE.md` in full and
   obey it throughout. If this step (or the chain) references a plan, outline
   or to-do doc (usually under `docs/` or `data/`), read it in full before doing
   anything else. Follow what it establishes; do not rediscover or contradict it.
2. **Append a dated status section on completion.** When this step's work is
   done, append a status section to the referenced plan doc (e.g.
   `## Status — YYYY-MM-DD — step N: <name>`) recording what was done, what was
   verified, and anything the next step needs. Use today's real date. If the
   step has no plan doc, put the same summary in your final message instead.
3. **End your final message with a `result:` line.** The very last line must be
   `result: <one-line summary of what this step did>` — nothing after it, not a
   sign-off, not a question, not a tool tally. The chain reads that line to know
   the step finished. Without it the runner has to infer completion from how
   your closing sentence is phrased, which is what makes chains stall.
<!-- END CHAIN-STEP-PREAMBLE -->

**Plan doc:** `docs/todos/todo-local-llm-skills.md`. Read it in full first, including every
`## Status` section. You are carrying out **Step 7 — Final verification**.

**What this chain built.** Sixteen Claude Code skills under `.claude/skills/llm-*/`, a
shared conventions doc `local-llm/docs/agent-build-conventions.md`, a compute lock
`local-llm/tools/compute_lock.py`, a linter `scripts/check_llm_skills.py`, an index
`local-llm/docs/skills-index.md`, and a "Skills" section in `local-llm/README.md`. The
skills will later build a local AI network; they are not run in this chain. Your job is to
check the whole thing against the plan and say plainly what works and what does not.

**Before you start,** check what is already done: `git log --oneline -15` and the plan
doc's status sections. If an earlier attempt at this step partly succeeded, continue from
there.

**Run these and record the output of each in your status section:**

```bash
python3 scripts/check_llm_skills.py --expect-all
python3 local-llm/tools/compute_lock.py selftest
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status
grep -L 'C20' .claude/skills/llm-*/SKILL.md
grep -n 'compute_lock.py run' .claude/skills/llm-*/SKILL.md | grep -v -- '--need-gb'
ls -d .claude/skills/llm-*/ | wc -l
git status --short
git log --oneline -12
git diff --stat 5e3dbc3..HEAD
```

Expected: the linter exits 0; the self-test passes; `status` shows no gated job left
running; both `grep` commands print nothing (every skill cites C20, every gate command
carries `--need-gb`); sixteen skill directories;
`git status` shows nothing beyond the repo-root `README.md` (the user's own uncommitted
change) and the untracked chain file under `docs/prompts/`; the diff touches only
`.claude/skills/llm-*`, `local-llm/docs/`, `local-llm/tools/`, `local-llm/data/.gitignore`,
`local-llm/README.md`, `scripts/check_llm_skills.py` and `docs/todos/todo-local-llm-skills.md`.

**Then check by reading.** Read the conventions doc and all sixteen skills. To keep your
own context for judgement, you may hand the path-existence check to subagents — give each
a group of four skills and have it return every repo path the skill mentions, whether the
skill says it exists today or will be created, and whether `ls` agrees. Launch those
subagents in one message. Check yourself:

1. Every path a skill says exists today does exist.
2. File ownership is consistent across skills: no two skills create the same file with
   different contracts; each shared schema (`QueryPlan`, `ScoredSubgraph`,
   `AnalysisResult`, `Answer`) has exactly one owning skill and the others reference it.
3. The dependency graph in `llm-build`, the table in `local-llm/docs/skills-index.md`, and
   each skill's `Preconditions` agree.
4. The paths and formats one skill produces are the ones the consuming skills read
   (gold sets, `MANIFEST.json`, `config/models.json`, dataset cards, the runtime client,
   the status ledger).
5. No skill tells its reader to commit, to read holdout or `UNBLINDING` material, to run a
   C- or G-class job outside the compute gate, or to install or download without asking
   the user first.
5a. **Memory safety (convention C20) holds in every skill, and in the gate itself.** Read
   `local-llm/tools/compute_lock.py` against plan doc Design §4: every admission rule,
   every watchdog condition, the cleanup hook, the memory log and exit codes 75 and 99
   are implemented, and the self-test exercises each. In each skill: every gated command
   has `--class`, `--need-gb` and a timeout; Ollama jobs unload on exit; sizes climb
   smallest-first from measured peaks; a refusal or kill leads to "reduce or report",
   never a retry loop or a bare run; the skill probes first and ends by showing nothing
   is left loaded. Treat any gap here as a defect to fix, not a note.
6. Every skill has at least one wave with three or more agents in parallel, written-out
   prompt templates, and the C9 return format.
7. Each skill is specific to this project rather than generic advice.

**Fix small defects yourself** (a wrong path, a mismatched file name between two skills, a
missing guardrail line) and re-run the linter. Anything larger — a skill that needs
rewriting — do not attempt; record it precisely in the status section so it can be
reworked.

**Write the final status section** in the plan doc: the command outputs, what you checked,
what you fixed, what remains wrong, a one-line verdict per skill, and the first command the
user should run to start using the skills.

**Memory safety is a hard requirement (convention C20, plan doc assumption 6a).** This Mac
has 24 GB and was already at memory-pressure "warning" with 9 GB of swap in use before any
model was loaded. The owner's instruction is that memory use must not snowball and consume
the machine. In every skill you write: each C- or G-class command is shown as a full gate
command (`python3 local-llm/tools/compute_lock.py run --name <job> --class <g|c> --need-gb <N> --timeout <s> [--on-exit "ollama stop <model>"] -- <command…>`);
the skill probes memory (`compute_lock.py probe`) before its first gated job; model and
configuration sizes climb smallest-first using measured peaks from
`local-llm/data/runtime/memory_log.jsonl`; a refusal or kill by the gate leads to "reduce
or report", never to a retry loop or a bare run; one language model is resident at a time;
and the skill ends by showing nothing is left loaded. A skill with no heavy work says so in
its Serial Compute section and still cites C20. The only gated jobs you run in this step are the tiny ones inside the gate's own
self-test.

**Rules.**
- Work directly on branch `local-llm-subproject`. Do not create a branch. No worktrees
  (`CLAUDE.md` forbids them). Do not push, do not open a PR.
- Do not install anything, download anything, create a venv, start Ollama or Neo4j, or run
  any model. Do not invoke any of the `llm-*` skills.
- Never read `data/holdout/`, `data/processed-blinded-*/`, or any `UNBLINDING*` file.
- Do not edit any existing non-`llm-` skill, `CLAUDE.md`, `requirements.txt`, anything
  under `data/` or `src/`, or the repo-root `README.md` (do not stage or commit it).
- You cannot ask anyone a question. If something is unclear, choose the most reasonable
  reading, record the assumption in your status section, and carry on.
- Do not say the feature works unless the linter and the self-test passed and your reading
  found nothing left unfixed that would stop a skill being used.

**Commit** your fixes and the plan doc with its final status section, by explicit path:

```bash
git add -- <paths>
git commit -m "docs: record final verification of local LLM skills" -- <paths>
```

Use `fix: …` instead if you changed skills. Conventional lower-case message, one line under
100 characters. **No AI attribution of any kind.** Never `git add -A`, never a bare
`git commit`, never `--no-verify`. Do not commit the chain file under `docs/prompts/` or
anything under `tmp/`.
