# Local LLM skills final

category: C
model: opus
effort: high
permissions: auto

Plan doc: `docs/todos/todo-local-llm-skills.md`. Last part of the work started in
`docs/prompts/local-llm-skills-2026-12-02-prompt.md`: step 4's three tier-builder skills,
one per step, then the master orchestrator and the final verification.

Run with `claude-chain docs/prompts/local-llm-skills-final-2026-12-07-prompt.md --stop-on-fail`.

## Step 4a Intake builder skill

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
`## Status` sections earlier steps appended. You are carrying out one third of
**Step 4 — Tier builders, part 1**: the skill `llm-intake-builder` only.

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

**What to deliver.** One skill, following the skill contract in plan doc Design §2 and its
specification in Design §3. Step 4 was split into three single-skill steps; write only this
one, and leave the other two tier builders to their own steps (if they already exist, read
them and stay consistent with them):

- `.claude/skills/llm-intake-builder/SKILL.md` — Tier 1, roadmap Phase C

Twelve or more `llm-*` skills already exist, including the three written after this one was
due (`llm-synthesis-builder`, `llm-pipeline-builder`, `llm-expert-port`) and `llm-eval`.
They already refer to what this skill builds, so honour what they expect:
`grep -n 'llm-intake-builder' .claude/skills/llm-*/SKILL.md` and read the "For later steps" notes in
the plan doc's status sections before fixing file paths, schema owners and entry points.
Where an existing skill and the plan disagree, follow the existing skill and note it.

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

Then run a cold-read test of the skill, as the plan doc's "Steps" section describes. Fix
what it trips on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-intake-builder
python3 scripts/check_llm_skills.py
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
git commit -m "feat: add llm-intake-builder skill for the tier 1 query intake" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----
## Step 4b Subgraph builder skill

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
`## Status` sections earlier steps appended. You are carrying out one third of
**Step 4 — Tier builders, part 1**: the skill `llm-subgraph-builder` only.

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

**What to deliver.** One skill, following the skill contract in plan doc Design §2 and its
specification in Design §3. Step 4 was split into three single-skill steps; write only this
one, and leave the other two tier builders to their own steps (if they already exist, read
them and stay consistent with them):

- `.claude/skills/llm-subgraph-builder/SKILL.md` — Tier 2, Phases B and G

Twelve or more `llm-*` skills already exist, including the three written after this one was
due (`llm-synthesis-builder`, `llm-pipeline-builder`, `llm-expert-port`) and `llm-eval`.
They already refer to what this skill builds, so honour what they expect:
`grep -n 'llm-subgraph-builder' .claude/skills/llm-*/SKILL.md` and read the "For later steps" notes in
the plan doc's status sections before fixing file paths, schema owners and entry points.
Where an existing skill and the plan disagree, follow the existing skill and note it.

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

Then run a cold-read test of the skill, as the plan doc's "Steps" section describes. Fix
what it trips on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-subgraph-builder
python3 scripts/check_llm_skills.py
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
git commit -m "feat: add llm-subgraph-builder skill for tier 2 expansion and pruning" -- <paths>
```

Conventional lower-case message, one line under 100 characters. **No AI attribution of any
kind.** Never `git add -A`, never a bare `git commit`, never `--no-verify`. Do not commit
the chain file under `docs/prompts/` or anything under `tmp/`.

-----[NEXT_PROMPT]-----
## Step 4c Analysis builder skill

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
`## Status` sections earlier steps appended. You are carrying out one third of
**Step 4 — Tier builders, part 1**: the skill `llm-analysis-builder` only.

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

**What to deliver.** One skill, following the skill contract in plan doc Design §2 and its
specification in Design §3. Step 4 was split into three single-skill steps; write only this
one, and leave the other two tier builders to their own steps (if they already exist, read
them and stay consistent with them):

- `.claude/skills/llm-analysis-builder/SKILL.md` — Tier 3, Phases D and H

Twelve or more `llm-*` skills already exist, including the three written after this one was
due (`llm-synthesis-builder`, `llm-pipeline-builder`, `llm-expert-port`) and `llm-eval`.
They already refer to what this skill builds, so honour what they expect:
`grep -n 'llm-analysis-builder' .claude/skills/llm-*/SKILL.md` and read the "For later steps" notes in
the plan doc's status sections before fixing file paths, schema owners and entry points.
Where an existing skill and the plan disagree, follow the existing skill and note it.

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

Then run a cold-read test of the skill, as the plan doc's "Steps" section describes. Fix
what it trips on.

**Check that must pass before you commit:**

```bash
python3 scripts/check_llm_skills.py --only llm-analysis-builder
python3 scripts/check_llm_skills.py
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
git commit -m "feat: add llm-analysis-builder skill for tier 3 classical analysis" -- <paths>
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
done; the plan doc's coordinator notes explain why the steps ran out of order). If fewer than fifteen exist, record which are missing in your status section and end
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
`git status` shows nothing beyond untracked chain files under `docs/prompts/` (and the
repo-root `README.md` if the owner has changed it again); the diff touches only the two
commits the owner made alongside this work (`aa989cc`, repo-root `README.md`; `2a97387`,
the chain prompt under `docs/prompts/`) and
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
