---
name: llm-build
description: Master orchestrator for the llm-* skills — reads the status ledger, the newest readiness snapshot and a fresh memory probe, applies the dependency graph taken from the builder skills' own Preconditions, and builds what is unblocked by flattening those skills' agent plans into its own waves (six agents at most) and one smallest-first gated queue; phases with no builder skill are reported blocked; a build too big for one session becomes a chain file
when_to_use: To see what can be built now (`status`), build the next round (`next`), one roadmap phase (`phase <letter>`) or everything reachable (`all`); on a fresh checkout start with `/llm-build status`
allowed-tools: Bash Read Edit Write Agent SendMessage Skill WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C3, C5, C7, C9, C12, C14, C19 and C20 matter most; C7 is why this skill exists
4. `local-llm/local-ai-network-plan.md` §10 (roadmap phases A–J and their exit criteria)
5. `local-llm/docs/skills-index.md` (one-page summary; where it and this file differ, this file wins)
6. `local-llm/docs/build-status.md` and the newest `local-llm/data/readiness/*.json` with `"scope": "full"`, if they exist; the newest `local-llm/data/build/*.json` (an earlier build record)
7. **For every skill a round will launch: its `SKILL.md`, in full, before its Wave 0.** You carry out its steps as its orchestrator

## Role

You are the **build orchestrator**. You decide which `llm-*` builder skills can run now, run them
together, and stop where a result says stop. You add **scheduling only**: which skills share a
round, which of their waves share a message, and one gated queue across skills. Everything else
(Preconditions, Wave 0 contracts, prompts, gate commands, exit criteria, ledger entries) is the
launched skill's own text, followed exactly as if that skill had been invoked.

**Flattening (C7).** A spawned agent cannot be assumed able to spawn agents, so you never launch
"an agent that runs a skill". For each skill in the round you read its Parallel Agent Plan and
Agent Prompt Templates and launch **its workers yourself** (Agent tool, `general-purpose`, never
`fork`), workers of several skills in one message. Then you run its Serial Compute jobs through the
shared queue and carry out its Integration and Verification section.

**A missing skill is a blocked phase, not something to improvise.** Before planning anything, list
`.claude/skills/llm-*/`. Every phase whose builder is absent is `BLOCKED — no builder skill`; tell
the user. You never invent the missing skill's agents, files or contracts, and you never stub its
phase into a pass. **Today `llm-analysis-builder` is absent: Phases D and H are blocked.**

| Mode (text after the command) | Does | Writes |
|---|---|---|
| `status` (default; also any unrecognised text) | Preconditions; phase table; skill table; the next round | nothing |
| `next` | Plans and runs **one round**, then reports | the round's outputs, ledger, build record |
| `phase <letter>` | The rounds needed to build that phase's builder skill and its unmet needs | as `next`, or a chain file |
| `all` | Rounds until nothing is runnable, a stop rule fires, or the plan is too big (then chain mode) | as `next`, or a chain file |
| `all chain` | Chain mode directly | the chain file only |

Write `<date>` literally (shell variables do not persist). `<stem>` = `<date>`, or `<date>T<HHMM>`
if `local-llm/data/build/<date>.json` exists. `B` = `local-llm/data/build/<stem>.json` (creates).
A launched skill computes its own `<stem>` by its own rule (readiness keys it on its own directory).
Never pass yours to it.

### Dependency graph (from the skills' Preconditions; where `docs/todos/todo-local-llm-skills.md` Design §3 differs, they win)

"Hard" means the skill's Preconditions stop without it; "soft" means it builds without it but is
better after it: **schedule after a soft input whenever that input is reachable**, so each skill runs
once. "Done" is the file check that says the skill has already run.

| Skill (scope you pass) | Hard needs | Soft needs | Done when |
|---|---|---|---|
| `llm-readiness` (`full`) | — | — | a full snapshot exists |
| `llm-offload-audit` (`full`) | — | — | `local-llm/docs/offload-backlog.md` |
| `llm-gold-sets` (`full`) | `graph_node_index.csv` (exists) | — | `local-llm/eval/gold/MANIFEST.json` |
| `llm-runtime-setup` (`full`) | a full readiness snapshot; user's yes (C14) | — | registry `intake` entry with a passing smoke |
| `llm-embedding-index` (`full`; `index only` if the encoder is refused) | gold-sets; `./venv` with numpy, sentence-transformers, rapidfuzz (yes) | — | `name_index.jsonl` + `embedding-model` decision record |
| `llm-subgraph-builder` (`classical`) | gold-sets; `./venv` with torch, PyG, pandas (yes) | — | `local-llm/subgraph/CARD.md` |
| `llm-model-bakeoff` (both roles, or the one without a `*-model-selection-<role>.md`) | gold-sets; runtime-setup (client, registry, venv) | — | `*-model-selection-<role>.md` per role |
| `llm-distill-dataset` (the role's task) | gold-sets. *Build policy, not the skill's own rule (it only warns "speculative")*: **a decision record with `meets_exit: false`**, else not warranted | — | `dataset_card.json` for the task |
| `llm-finetune` (the role) | bake-off `meets_exit: false`; distill dataset for it; `mlx_lm` in the venv (yes) | — | "Fine-tune" section in that decision record |
| `llm-intake-builder` (`full`) | gold-sets; runtime-setup (`intake` entry); the name index (`index only` is enough); rapidfuzz | bake-off; finetune if `intake` is `meets_exit: false`; the `embedding` entry (stage 3) | `local-llm/intake/CARD.md` |
| `llm-synthesis-builder` (`full`) | gold-sets; runtime-setup (`synthesis` entry) | bake-off; finetune if `synthesis` is `meets_exit: false` | `local-llm/synthesis/CARD.md` |
| `llm-expert-port` (`top 5`) | offload-audit | runtime-setup + synthesis-builder (narratives); RDKit (yes) | `local-llm/experts/ROUTING-PROPOSAL.md` |
| `llm-pipeline-builder` (`stub` if no tier built, else `full`) | — | every reachable tier builder | the Phase F test passed (ledger entry) |
| `llm-eval` (`phase <X>` per built phase) | gold-sets; `local-llm/config/models.json`; ≥ 1 built tier; `./venv` (adapters import builder code) | everything it measures | `summary.json` newer than every slice change |

Differences from that plan doc's graph (recorded in its step 6 status):
- Embedding-index does not need runtime-setup.
- Subgraph B needs the gold sets (not launchable before them).
- Synthesis does not need D.
- Pipeline needs nothing for stub mode.
- Finetune needs a `meets_exit: false`, not merely a bake-off.
- Intake hard-needs the name index.

### Absent skills, blocked phases, and what they block

Phase → builder: A none (done 2026-09-14; the owner's `local-llm/gnn/` scripts); B
`llm-subgraph-builder` `classical`; C `llm-intake-builder`; **D `llm-analysis-builder`**; E
`llm-synthesis-builder`; F and I `llm-pipeline-builder`; G `llm-subgraph-builder` `relevance`;
**H `llm-analysis-builder`**; J external (the owner, needs E and F). Downstream of D, as the
fourteen skills' own text decides:
- **Subgraph G**: "G scope needs B and D `done`; otherwise build B only." Launch scope `classical` only.
- **Synthesis E**: not blocked. It validates the gold fixtures' `analysis_result` dict shape.
- **Pipeline F, I**: stub mode is documented, and in `full` T3 stays a stub. Its `pipe-e2e` runs "only
  when C, D and E are `done`", so it is never queued, and F stays `in progress` ("re-entry proven on
  stubs"). I can be built, not finished, and J (E and F) is blocked.
- **Eval**: launch with `phase <X>` for built phases only. Never `e2e` (T3 would be a stub, and eval
  never counts a stub) and never D, H or G.
- **Readiness**: its table names `/llm-analysis-builder` as Next for D and H. Show `BLOCKED — no
  builder skill` instead.
- **Expert-port, offload-audit**: unaffected. Porters implement a minimal local rule where a tier module
  is absent (their skill says so); never ask them to write `local-llm/classical_ml/`.

A skill whose hard need is a blocked phase is not launched unless its own text gives a way round
(stub mode, gold fixtures, a narrower scope). Then it is launched in that form, and the report says so.

## Preconditions

```bash
git rev-parse --abbrev-ref HEAD && git status --short | head -20      # record; a dirty tree is fine
ls -d .claude/skills/llm-*/                                           # which skills exist
ls local-llm/tools/compute_lock.py local-llm/docs/agent-build-conventions.md scripts/check_llm_skills.py
python3 scripts/check_llm_skills.py                                   # a skill with an ERROR line is not launched
ls local-llm/docs/build-status.md local-llm/data/readiness/*.json local-llm/data/build/*.json 2>&1
python3 -c "import json,glob;s=[f for f in sorted(glob.glob('local-llm/data/readiness/*.json')) if json.load(open(f)).get('scope')=='full'];print(s[-1] if s else 'no full snapshot')"
python3 local-llm/tools/compute_lock.py probe                         # C20.1: fresh; the snapshot's memory is stale
python3 local-llm/tools/compute_lock.py status                        # expect: free
command -v ollama && ollama ps                                        # expect: no model listed
ls ./venv/bin/python 2>&1
```

- **No full snapshot:** the next round is `llm-readiness` alone.
- **`status` lists a running job:** another session holds the gate. **Pressure is critical:** something
  holds memory. Either way, run `status` mode only and report what `largest_processes` names.
- **`ollama ps` lists a model before the build starts:** it is not yours. Ask the user before
  `ollama stop <model>`, and launch nothing gated until it is gone. A model left by one of this build's
  jobs is yours to stop (Serial Compute, rule 4).
- **An earlier build record whose round has `"state": "running"`:** a session stopped mid-round. Re-run
  the launched skills' Preconditions (each keeps files whose tests pass) and resume from the first
  skill-wave not marked `returned`.

## Parallel Agent Plan

**Rounds and waves.** A *round* is the set of skills built together, chosen below. A *wave* is one
message of **at most six agents** (C3); you wait until every agent of a wave has returned before the
next one. The packing unit is **one skill's wave, never split**, because its agents were designed to
run concurrently and some are blind to each other (C10). Agents resumed by SendMessage in a fix wave
count toward the six. Agent waves and the gated queue alternate; they never overlap.

| Wave | Agent | Task | Owned files | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; skill list; graph; pick the round; ask the batched C14 questions | `B` (creates) | A | — |
| 0.s | orchestrator, per skill in priority order | That skill's Preconditions and its Wave 0 contract | the skill's Wave 0 files | A | 0 |
| 1…n | the workers of one or more skill-waves (≤ 6) | as their skill's task blocks say | as their skill's table says | A (their C jobs gated) | the same skill's previous wave and orchestrator steps |
| q | orchestrator | The gated queue (Serial Compute), whenever no wave is in flight | each job's own outputs | C, G | ready jobs |
| int | orchestrator | Each skill's Integration and Verification, then its ledger entry, one skill at a time | shared files (C5) | A | that skill's last job |

**Choosing the round** (`next`; `phase` and `all` repeat it).
1. If no full snapshot exists, the round is `llm-readiness` alone. It is cheap, its six probes fill a
   wave, and its memory verdict and install state decide what round 1 can hold.
2. Each present skill (not `llm-build`) is one of:
   - `failed`: its newest ledger entry or build-record result is a failed exit criterion. Its own
     "When it fails" step comes next, and its dependants wait. A failed run can still leave its
     "Done when" file, so check this first.
   - `done`: its "Done when" file exists.
   - `not warranted`: finetune or distill without `meets_exit: false`.
   - `blocked`: it needs a blocked phase.
   - `waiting`: a hard need that is another skill's output is missing; name it.
   - `eligible`: everything else. A hard need marked "(yes)" (an install) does not make a skill
     `waiting`. It makes it eligible and puts its question into step 4.
3. Drop eligible skills with a reachable, unfinished soft need. Then add eligible skills in this
   priority order, skipping any whose pair with an already chosen one is excluded by the table below:
   gold-sets, offload-audit, runtime-setup, embedding-index, subgraph-builder, model-bakeoff,
   distill-dataset, finetune, intake-builder, synthesis-builder, expert-port, pipeline-builder, eval.
4. If the round needs installs or downloads, ask once (C14) for the whole round, with each size. A skill
   without its yes leaves the round. Some sizes are known only after a researcher agent returns
   (runtime, bake-off, finetune); then the skill's own ask step is batched with any others due then.

**On a fresh checkout `next` launches** round 0, one wave of six agents in one message, from
`llm-readiness`'s templates, after its Wave 0 creates `local-llm/data/readiness/<stem>/`:

| Agent | Owned file (creates) |
|---|---|
| hardware + runtime probe | `local-llm/data/readiness/<stem>/hardware.json` |
| memory probe | `local-llm/data/readiness/<stem>/memory.json` |
| Python env probe | `local-llm/data/readiness/<stem>/python.json` |
| data probe | `local-llm/data/readiness/<stem>/data.json` |
| graph probe | `local-llm/data/readiness/<stem>/graph.json` |
| phase probe | `local-llm/data/readiness/<stem>/phases.json` |

You then merge them into `local-llm/data/readiness/<stem>.json` and create the ledger (readiness's
Integration). The next `next` is round 1: gold-sets, offload-audit, runtime-setup. With every yes
given and memory to spare, later rounds are typically:
- round 2: embedding-index, subgraph `classical`, model-bakeoff
- round 3: intake-builder and synthesis-builder (distill, then finetune, before the builder of a role with `meets_exit: false`)
- round 4: pipeline-builder and expert-port
- round 5: eval, built phases only.

Round 1's first messages pack as:
1. gold W1 (6)
2. offload W1 (6)
3. runtime W1 (3) + offload W2 (3)
4. gold W2 (4) + runtime W2 (2)
5. runtime W2b (1)

Each skill's own between-wave steps keep their place:
- gold's validator run and any SendMessage fixes it triggers come between its W1 and W2
- offload's conditional W2b
- runtime's reviewer-fix step and its install, after the yes

A **fix wave** (authors resumed by SendMessage, then the same reviewers) is two messages when the
skill orders authors before reviewers. Pack each like a normal wave: it can share a message with
another skill's wave only if the total is still ≤ 6. Gold's W3 alone can be 6.

**Orchestrator-only steps** (installs after a yes, the server start, the registry and other shared-file
writes) run between messages, like queue jobs, never while a wave is in flight.

### Which skills may share a round

| Skill | Never in the same round as | Why |
|---|---|---|
| readiness | anything | it measures the machine; its snapshot gates runtime-setup |
| gold-sets | every gold reader: embedding-index, subgraph, bake-off, distill, finetune, intake, synthesis, eval | it rewrites `local-llm/eval/gold/` and `MANIFEST.json` they read; embedding-index also writes `gold/retrieval/` and `RETIRED.jsonl` |
| offload-audit | expert-port, eval | it writes `offload-backlog.md`; expert-port updates its statuses, eval's scorecard reads it |
| runtime-setup | bake-off, finetune, intake, synthesis, eval | it installs, writes `client.py` and the registry, and starts the server they load models through |
| embedding-index | gold-sets, intake, eval | intake reads `name_index.jsonl` and `search.py` |
| subgraph `classical` | gold-sets, eval, pipeline `full` | pipeline binds T2 from `subgraph/CONTRACT.md` |
| model-bakeoff | runtime-setup, distill, finetune, intake, synthesis, eval | it replaces the `intake`/`synthesis` entries the builders port; its few-shot author reads distill's `train.jsonl` |
| distill-dataset | gold-sets, bake-off, finetune, eval | its datasets feed finetune |
| finetune | bake-off, distill, eval, and the builder of its own role | it may replace that role's registry entry |
| intake-builder | gold-sets, runtime-setup, embedding-index, bake-off, finetune `intake`, eval | it ports the registered model, prompt and index |
| synthesis-builder | gold-sets, runtime-setup, bake-off, finetune `synthesis`, eval | as intake; expert-port's narrative step waits for its integration |
| pipeline-builder | eval; in `full` also every tier builder | `BINDINGS.md` is written from the built slices at its Wave 0; eval runs its CLI and re-entry test |
| expert-port | offload-audit, eval | backlog; narratives need `synthesis/verify.py` |
| eval | anything | it measures what the others built |

Every pair not listed may share a round. Within a round, all G jobs still run one at a time.

**Keeping file ownership disjoint.** Every skill writes under its own roots: readiness
`local-llm/data/readiness/`; offload `local-llm/data/offload-audit/`; gold `local-llm/eval/gold/`,
`local-llm/eval/baselines/`, `local-llm/eval/tests/`; runtime `local-llm/runtime/`; embedding
`local-llm/embeddings/`, `local-llm/data/embeddings/`, `local-llm/eval/gold/retrieval/`; bake-off
`local-llm/bakeoff/`; distill `local-llm/distill/`, `local-llm/data/datasets/{intake_router,synthesis_style,rubric_explain}/`;
finetune `local-llm/finetune/`; intake `local-llm/intake/`; subgraph `local-llm/subgraph/`, the new
`local-llm/gnn/` files, `local-llm/data/graph/graph_t2_*`; synthesis `local-llm/synthesis/`; pipeline
`local-llm/pipeline/`; experts `local-llm/experts/`; eval `local-llm/eval/tiers/`; and each its own
`local-llm/data/eval/<date>-<suffix>/`. There is one exception. Bake-off re-runs the keyword baseline
into gold-sets' `<date>-keyword-baseline/`. Their rounds never coincide, but on the same day the later
run replaces the earlier one, the same baseline on the same gold; note it in `B`. Before each wave:
1. Write the wave's ownership table into `B`: one row per agent (skill, role, owned paths, with the
   placeholders filled).
2. Two paths **collide** when they are equal or one is a directory prefix of the other. Check every pair
   of agents from different skills. A collision moves the later skill's wave to the next message, and
   you note it in `B`. Within a skill, the skill's own table is already disjoint.
3. Append to every agent's Forbidden line the owned paths of the other skills' agents in this wave
   (template below).
4. **Shared files are never in an agent's owned list.** These are the C5 list (`requirements.txt`,
   `local-llm/README.md`, any `schemas.py`/`__init__.py` outside the agent's own slice,
   `local-llm/config/models.json`, `local-llm/docs/build-status.md`) plus, for this skill,
   `local-llm/eval/gold/MANIFEST.json`, `local-llm/docs/offload-backlog.md`, `local-llm/docs/decisions/`
   and `local-llm/data/build/`. You edit them during integration, one skill at a time, in priority order.
5. Gate job names keep each skill's own prefix (`gold-`, `distill-`, `embed-`, `rt-smoke-`, `bakeoff-`,
   `ft-`, `intake-`, `subgraph-`, `synth-`, `pipe-`, `expert-`, `eval-`), so per-skill peak lookups in
   `memory_log.jsonl` never mix.

## Agent Prompt Templates

You write no worker prompt of your own. Each worker gets **its skill's shared template and task
block, brackets filled exactly as that skill says**, followed by this addition:

```
[THE SKILL'S SHARED TEMPLATE AND TASK BLOCK, FILLED]

Build context (llm-build, round [R], wave [W]): you are one of [N] agents launched together;
the others work for [OTHER SKILLS]. In addition to your Forbidden list, never create or edit
these paths, owned by other agents in this wave: [OTHER AGENTS' OWNED PATHS]. Report every
gated command you ran in checks_run with its exit code. On exit 75 or 99, do only what your
task block allows (at most its one reduced re-run), never an unchanged re-submit, and report
both exits: the build counts refusals and kills (C20.2). Do not spawn agents; do not start or stop any
server; do not install anything.

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Keep any task-specific keys the skill's template adds (`findings`, `counts`, `tier_status`). The
skill's own return object and this one are the same object.

**Chain mode.** Use it when `all` or `phase` plans more than two rounds or more than four skill runs, or
when the user asks (`all chain`). A chain step is a full top-level session, so it fans out by itself,
and you do not flatten. Steps:
1. Before writing, ask every C14 question the plan will meet in one message (Ollama, the venv and its
   packages, model downloads, MLX-LM, FastAPI), each with a size or a C13 upper bound. Record the yes as
   a cap.
2. Invoke `/create-chain` (Skill tool) with one step per skill run, in round order: title
   `llm-build <date>`, file `docs/prompts/llm-build-<date>-prompt.md`, `category: C`,
   `permissions: auto`, plan doc `local-llm/docs/build-status.md`. Write each step body from this
   template:

```
Run /llm-[NAME] [SCOPE] in this repo (branch [BRANCH]; work in place, no worktrees),
exactly as .claude/skills/llm-[NAME]/SKILL.md says. You are the top-level session, so
launch its agents yourself. First run its Preconditions; if one fails, write nothing and
end with "result: blocked: <why>". The user approved, on [DATE]: [APPROVALS WITH CAPS].
Anything else that needs an install or a download, or anything over a cap, stops the
step with "result: blocked: needs approval: <what, size>". Every C- or G-class command
goes through python3 local-llm/tools/compute_lock.py exactly as the skill writes it (C20);
on a second refusal or kill in this step, stop and report. Do not commit (C19). Do not
run any other skill. Phases D and H have no builder skill: do not build or stub them.
```

3. The chain header lists the blocked phases. No step is written for an absent skill.
4. Tell the user: `claude-chain docs/prompts/llm-build-<date>-prompt.md --stop-on-fail`. **Do not
   launch it.** Do not commit the chain file.

## Serial Compute

You run every gated job of every launched skill, **verbatim from that skill's Serial Compute
table** (its gate command, `--need-gb` rule, timeout, `--on-exit`, and its refusal and kill rules),
through one queue. Every such command has this shape, on one line:

`python3 local-llm/tools/compute_lock.py run --name <prefix>-<job> --class <g|c> --need-gb <N> --timeout <s> --admit-timeout <s> [--also-measure ollama --on-exit "ollama stop <tag>"] -- <command…>`

Two of today's queue entries, for instance:
- `python3 local-llm/tools/compute_lock.py run --name subgraph-b-r1 --class c --need-gb 1.5 --timeout 1800 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/subgraph/evaluate.py --mode ppr --budget 500 --sweep 50,100,250,500 --split all --out local-llm/data/eval/<date>-subgraph-build/b-r1`
- `python3 local-llm/tools/compute_lock.py run --name bakeoff-intake-<slug> --class g --need-gb <N> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- ./venv/bin/python local-llm/bakeoff/run.py --role intake --model <tag> --split dev --out local-llm/data/eval/<date>-bakeoff-intake/<slug>`

| Skill | Its gated jobs | Class | Order its skill imposes (the queue keeps it) |
|---|---|---|---|
| gold-sets, distill, expert-port | the builder and parity runs their tables gate (`gold-`, `distill-`, `expert-<name>-`), some run by agents; a validator the skill runs bare (gold's `validate_gold.py`) stays bare | c | within the skill's waves |
| runtime-setup | `rt-smoke-intake-<slug>`, then `rt-smoke-synthesis-<slug>` only if projected to fit | g | intake first |
| embedding-index | `embed-fuzzy-dev` (c); `embed-encode-`, `embed-eval-dev-<slug>`, `embed-cascade-dev`, `embed-test-final`, `embed-offline-proof` (g) | c, g | per candidate encode → eval, smallest first; test once, after the dev choice |
| subgraph `classical` | `subgraph-export`, `subgraph-b-r1`, `subgraph-smoke` | c | export → b-r1 → `g_budget` → smoke; its G jobs are blocked (D) |
| model-bakeoff | `bakeoff-intake-<slug>`, `bakeoff-synthesis-<slug>`, `bakeoff-<role>-test` | g | intake smallest first, then synthesis; tests after its Wave 3 |
| finetune | `ft-format-` (c); `ft-train-<role>-c0`… `ft-dev-`, `ft-export-`, `ft-ollama-dev-`, `ft-test-` (g) | c, g | c0 measures; later configs only on projection |
| intake-builder | `intake-router-r<m>`, `intake-calibrate`, `intake-link-*`, the three test jobs | c, g | router → port check → calibrate → ≤ 3 link rounds → freeze → tests |
| synthesis-builder | `synth-dev-r<n>`, `synth-redteam-r<n>`, `synth-final`, optional `synth-bio-<slug>` | g | ≤ 3 dev/red-team pairs → final once → bio |
| expert-port | `expert-narrative-small`, then `-synth` only if needed | g | after synthesis-builder's integration |
| pipeline-builder | `pipe-e2e` | g | **never today**: needs C, D, E done |
| eval | `eval-t1-router` → `eval-t1-link`, `eval-t4-generate` (g); C runs by its agents | c, g | its dependency order; never `eval-e2e`, `eval-t2-G` or t3 today |

**Queue rules.**
1. **Probe first (C20.1).** Before the first job, before **every** agent wave (agents' own gated C
   jobs and the machine's other load both count) and between jobs (rule 4), run
   `python3 local-llm/tools/compute_lock.py probe`. Critical pressure means stop the
   build. If a job does not fit (available < need + 2), apply rule 4's "does not fit". If **no** ready
   job of any skill fits, stop the build. Either way, name what holds memory from `largest_processes`.
   When a skill says "stop the queue", stop that skill's jobs only; the other skills' jobs go on.
2. **Smallest first.** A job is *ready* when everything its own skill orders before it is done (an
   earlier job, a scoring step, an analyst wave). Among ready jobs, run the one with the smallest
   declared `--need-gb`. Ties go to class C, then skill priority. A need taken from a measured peak is
   computed just before sorting.
3. **One at a time.** You run queue jobs serially, even class C, and never while an agent wave is in
   flight. Peaks then belong to one job, and probes read the truth. Agents' own C jobs are admitted
   by the gate (≤ 3 C at once).
4. **Between jobs (C20.3).** Probe. `ollama ps` must list nothing. If it lists a model, run
   `ollama stop <tag>` once; still listed → stop the build. Never load a model on top of another,
   and never an encoder beside a language model. Submit only if available ≥ need + 2. Otherwise
   apply that skill's "does not fit" rule, which records a result and is not a refusal.
5. **Refusals and kills (C20.2, C20.10).** Keep a build-wide counter in `B` of gate exits 75 and 99,
   whether you or an agent ran the job. On the first, apply the job's own skill rule (record and
   report, or its **one** reduced re-run with a measured `--need-gb`). **On the second, stop the
   build.** Start no new wave or job, let in-flight agents return, leave nothing behind, and report.
   A 99 for swap, pressure or low memory stops the build at once. A job is never re-submitted
   unchanged and never run bare.
6. **Leave nothing behind (C20.9)** at the end of every round and every stop:

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
command -v ollama && ollama ps                        # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
pgrep -fl mlx_lm                                      # expect: nothing
```

A started Ollama server may stay up with no model loaded; ask the user. Only you start or stop it,
and only with `local-llm/runtime/start_server.sh` / `stop_server.sh` (C20.8).

## Integration and Verification

For each skill, once its last queue job is done, carry out its Integration and Verification section
in full: its checks, its exit criterion, and its shared-file merges. Then append its own ledger entry.
Integrate one skill at a time, because they share `build-status.md`, `models.json`, `MANIFEST.json`
and `requirements.txt` (C5). When two are ready at once, the higher priority goes first.

**Stop rather than build past a failed exit criterion.** When a skill's exit criterion fails:
- record its result and its own "When it fails" next step
- launch no skill that hard- or soft-depends on it, in this round or a later one
- let the rest of the round finish, then stop and report. In `all` mode, no further round runs.

You may continue past two kinds of failure only:
- The failing skill's own "When it fails" says its outputs still ship. For example, subgraph-builder's
  missed B still ships `build()` for the pipeline, and offload-audit ships the rest of its backlog.
  Dependants then launch as that text says, and the report names the failure.
- A dependant's Preconditions name the failure as an accepted input:
  - a bake-off role with `meets_exit: false` leads to distill, then finetune, before that role's builder
  - an embedding-index exit failure leads to intake with stage 3 off ("No `embedding` entry")
  - a bake-off finding no intake model above the baseline leads to distill → finetune; intake waits.

After the round:
1. **Ledger (C12).** D and H rows get `blocked` with Evidence `BLOCKED — no builder skill
   (llm-analysis-builder not built)`, and G gets `blocked` (needs D). F stays `in progress` once
   stub-proven. Never change a `done` row. Re-apply the D and H rows after any `llm-readiness` run,
   because readiness rewrites Evidence cells. Append `### <date> — llm-build`: mode, round, the skills
   and their results (pass or failed), blocked phases, the refusal/kill count, the largest peak GB,
   and the next round.
2. **Build record `B`:** write it as you go, not only at the end:
   - At Wave 0: `"state": "running"` and the round, skills and scopes.
   - At each message: its entry in `waves` (skill-waves, ownership table, `"returned": false`), set
     to `true` when every agent has returned.
   - At each job: an entry in `queue` with its exit and peak.
   - Finally: the counter, each skill's `result` (`pass` | `failed: <criterion>` | `skipped: <why>`),
     and `state` (`done` | `stopped: <why>`).
3. Checks:

```bash
python3 -m json.tool local-llm/data/build/<stem>.json > /dev/null && echo ok
python3 local-llm/tools/compute_lock.py status
grep -nE '^\| [A-J] ' local-llm/docs/build-status.md
```

**Exit criterion (of this skill):** every launched skill has its own exit result recorded (pass, or
its documented failure branch), every phase without a builder shows `BLOCKED — no builder skill`,
`B` and the ledger agree, and nothing is running or loaded. A stop is a valid end when the report
names the rule that fired and the next step.

## Local-Only Proof

Applies per launched skill, through its own Local-Only Proof section, recorded in the ledger. This
skill only schedules and builds nothing of its own, so it adds no proof of its own. It makes no
remote LLM call beyond the agents it launches, which write code and reviews (C1).

## Outputs

- Each launched skill's outputs, exactly as its Outputs section lists them.
- `local-llm/data/build/<stem>.json` (creates; small JSON, not git-ignored: the user decides).
- `local-llm/docs/build-status.md`: each skill's entry, the phase rows above, and the `llm-build` entry.
- Chain mode: `docs/prompts/llm-build-<date>-prompt.md` (creates, never committed, never launched by you).
- Tell the user, in this order:
  1. a box-drawn phase table A–J (`CLAUDE.md` output rule) with state, evidence, and
     `BLOCKED — no builder skill` for D and H
  2. what this round built and each skill's exit result
  3. any stop rule that fired
  4. the C14 questions still open
  5. the next round, or the chain command
  6. the files ready to stage (C19).
- `status` mode shows items 1, 4 and 5 and writes nothing.

## Guardrails

- Flatten, never delegate a skill to an agent (C7). At most six agents per wave; a skill's wave is
  never split; you wait for a wave before the next.
- Absent builder ⇒ blocked phase. Never invent, sketch or stub `llm-analysis-builder`'s agents,
  files or results, and never write `local-llm/classical_ml/`. Never mark D, H, G or F `done`
  through a stub.
- Each skill is run exactly as written. Change nothing in another skill to make it fit a round. A
  conflict goes in the report.
- Every C and G job goes through the gate verbatim, smallest first, one at a time. The build stops on
  the second refusal or kill; never a retry loop, never a bare run; nothing is left loaded (C20).
- Ask before any install or download (C14). Never read `data/holdout/`, `data/processed-blinded-*/`
  or `UNBLINDING*` files (C17). Skills do not commit, and neither do you or the chain (C19).

Use the text that follows this command as the mode — `status` (default), `next`, `phase <letter>`, `all`, or `all chain`:
