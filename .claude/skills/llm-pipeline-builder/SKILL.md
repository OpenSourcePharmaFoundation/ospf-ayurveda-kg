---
name: llm-pipeline-builder
description: Build the orchestrator that chains the four local tiers into answer(), with an on-disk session store and re-entry logic so a follow-up re-runs only the tiers whose inputs changed, tier stubs so it is testable before every tier exists, a self-gating CLI, and an optional localhost API (roadmap Phases F and I)
when_to_use: For Phase F as soon as any tier is built (stub mode needs none), and again when C, D and E are done for the real end-to-end; for Phase I when the frontend should drive a session; or when llm-eval reports a re-entry or C20 defect in the pipeline
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C3–C6, C8–C10, C12, C13, C16, C17 and C20 matter most here. C20 binds the pipeline at **run time**, not only while it is being built
4. `local-llm/local-ai-network-plan.md` §2 (contracts and session store), §7 (orchestration, the follow-up re-entry table, interfaces), §10 (Phases F and I), §11 (module layout)
5. Each built slice's `CONTRACT.md` (and `schemas.py` where it has one): `local-llm/intake/`, `subgraph/`, `classical_ml/`, `synthesis/`, `runtime/`, and `embeddings/` (from `/llm-intake-builder`, `/llm-subgraph-builder`, `/llm-analysis-builder`, `/llm-synthesis-builder`, `/llm-runtime-setup`, `/llm-embedding-index`). Missing ones are expected; stubs stand in
6. If they exist: `local-llm/config/models.json`, `local-llm/runtime/SERVER.md`, `local-llm/eval/gold/CONTRACT.md` (QueryPlan shape), `local-llm/docs/build-status.md`
7. The e2e-runner block and "End-to-end declaration" of `.claude/skills/llm-eval/SKILL.md`: it calls this slice's CLI from inside its own gated job

## Role

You are the **pipeline orchestrator**. You deliver `local-llm/pipeline/` (creates; plan §7 and
§11 say `src/pipeline/`, moved by the 2026-09-14 path decision). It runs the plan's
`answer()`, Tier 1 → 2 → 3 → 4, over a session directory. A follow-up re-enters at the lowest
tier whose inputs changed. The pipeline is **the only module that imports from more than one
slice** (plan §11). It calls each slice's code through a runner shim of its own, in a child
process, and never edits a slice. The one exception is the stdlib runtime client, which
`guard.py` imports directly for `loaded()` and `unload()`. Agents write the code, an
independent agent writes the exit test, and **you** run the gated end-to-end job.

**Exit criteria.**
- **Phase F:** a test proves that a follow-up re-runs only the changed tiers, and C16 holds for
  the whole pipeline.
- **Phase I:** "Vercel frontend can drive a session". This skill builds the localhost API; the
  frontend change is the frontend owner's, so I stays `in progress` until one drives a session.

**Plan §7's follow-ups, re-based on real graph nodes.** Measured 2026-12-02 in
`local-llm/data/graph/graph_node_index.csv`:
- **Curcumin is not a node.** Only `(-)-beta-Curcumene` and other curcumenes are, so a real
  linker that links "curcumin" to a curcumene is an intake defect.
- The only `Formulation` nodes are `Panchathikthaka Ghrita` and `Sapthachadadi Kashayam`, so
  **Triphala is not a node**.
- Chlorhexidine is `Drug/CHEMBL790` and `Drug/name:Chlorhexidine`. `Drug/CHEMBL4297088`
  (CHLORHEXIDINE GLUCONATE) is a salt, which counts as a separate entity, as in the gold sets.

| Plan §7 follow-up | Test question | Stub plan change (real keys) | Re-runs |
|---|---|---|---|
| "Only natural products" | same | no seeds; `natural_product_only` true | T1, T3, T4 |
| "Why is curcumin ranked third?" | "Why is chlorhexidine ranked third?" | seeds `Drug/CHEMBL790`, `Drug/name:Chlorhexidine`, already candidates | T1, T4 |
| "What about stomatitis instead?" | same | `Disease/Oral mucositis` → `Indication/name:stomatitis`, `Therapeutic_Area/Stomatitis` | T1, T2, T3, T4 |
| "Which of these are in Triphala?" | "Which of these are in Panchathikthaka Ghrita?" | + `Formulation/Panchathikthaka Ghrita` | T1, T2, T3, T4 |
| (the curcumin wording itself) | "Why is curcumin ranked third?" | unlinked → clarification | T1 only |

**Run-time memory (C20 inside the product).**
- Each real tier stage runs in **its own child process**, through a runner shim with a
  per-stage timeout. The parent holds only JSON, so a finished stage's torch, scikit-learn or
  encoder memory goes back to the OS.
- **A language model lives in the Ollama server, not in the child.** After every
  model-using stage, the guard calls `unload(tag)` and confirms that `loaded()` is empty before
  the next stage starts.
  - So the intake model is gone before the linker's encoder loads (Tier 1 runs route and link
    as separate stages), before T2 and T3, and before the synthesis model loads.
  - **One language model at a time, always.** The plan's "unless both are measured to fit"
    exception is dropped. The server is configured `OLLAMA_MAX_LOADED_MODELS=1`, and the gate
    admits only the largest model.
- Before each model stage, `guard.py` probes memory. It refuses the stage, returning a clear
  message rather than loading, when pressure is critical or available memory is below the
  model's registry `peak_gb` + 1. It never retries. `num_ctx` comes from the registry on every
  call.
- **The CLI gates itself; callers already inside a gate say so.**
  - Without `OSPF_PIPELINE_GATED=1`, the CLI prints, then runs, its own gate command.
  - With it set, the CLI trusts the enclosing gate. `pipe-e2e` below and `/llm-eval`'s
    `eval-e2e` set it; a nested `--class g` gate would wait and be refused (75).
  - The API server runs bare and loads nothing; each request's CLI child gates itself.
  - With all tiers stubbed, the CLI loads nothing and runs bare.

Write `<date>` literally. `P` = `local-llm/pipeline`; `E` = `local-llm/data/eval/<date>-pipeline-build` (creates).

## Preconditions

```bash
ls local-llm/data/graph/graph_node_index.csv local-llm/tools/compute_lock.py      # exist today
ls -d local-llm/intake local-llm/subgraph local-llm/classical_ml local-llm/synthesis local-llm/runtime local-llm/embeddings 2>&1   # which tiers are real
ls local-llm/config/models.json local-llm/eval/gold/goldlib.py 2>&1
ls -d local-llm/pipeline 2>&1                                    # re-run: see below
grep -nE '^\| [A-J] ' local-llm/docs/build-status.md 2>&1        # are C, D, E done?
./venv/bin/python --version 2>&1                                 # real tiers need the venv; stub mode does not
command -v ollama && ollama ps                                   # a listed model → ollama stop <model>, check again
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                   # expect: free
```

- **No tier built:** build everything in stub mode. Phase F's test runs on stubs, and the real
  end-to-end job waits until C, D and E are `done`.
- **Some tiers built:** `auto` mode binds them and stubs the rest. A turn with a stub is marked
  `stub_tiers: [...]` and is never reported as a real answer.
- **Server down** (real tiers): start it only with `local-llm/runtime/start_server.sh` (C20.8).
- **Re-run:** keep every file whose tests pass. When a slice is newly built or its
  `CONTRACT.md` changed, rewrite `BINDINGS.md` (Wave 0). Then relaunch only the tiers-and-stubs
  agent (shims) and the memory reviewer, and re-run the whole test suite.
- **API (Phase I) needs FastAPI and uvicorn.** Ask before installing them (C14). If the answer
  is no, `api_core.py` and its tests are still built, and `api.py` waits.

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; read built slices' contracts; write the contract, schemas, loader, bindings, fixtures | `P/CONTRACT.md`, `P/schemas.py`, `P/loader.py`, `P/BINDINGS.md`, `P/fixtures/stub_plans.json`, `P/fixtures/followup_script.json` | A | — |
| 1 | session store | Session directory, atomic writes, per-session lock, content-addressed cache | `P/session.py`, `P/tests/test_session.py` | A | 0 |
| 1 | re-entry | Normalisation, versions and cache keys; the follow-up rules | `P/cachekeys.py`, `P/reentry.py`, `P/tests/test_reentry_rules.py`, `P/tests/test_cachekeys.py` | A | 0 |
| 1 | tiers and stubs | Child-process runner shims for each real stage; deterministic stubs that log calls | `P/tiers.py`, `P/stubs.py`, `P/runners/t1_route.py`, `P/runners/t1_link.py`, `P/runners/t2_subgraph.py`, `P/runners/t3_analyze.py`, `P/runners/t4_write.py`, `P/tests/test_tiers.py` | A | 0 |
| 1 | answer, guard and meter | `answer()`; the run-time memory guard; per-tier cost | `P/answer.py`, `P/guard.py`, `P/meter.py`, `P/tests/test_answer.py`, `P/tests/test_guard.py` | A | 0 |
| 1 | CLI | `ask`, `script`, `show`, `--print-gate-command`; self-gating | `P/cli.py`, `P/tests/test_cli.py` | A | 0 |
| 1 | API | FastAPI-free core plus a thin FastAPI app; localhost only | `P/api_core.py`, `P/api.py`, `P/API.md`, `P/tests/test_api.py` | A | 0 |
| 2 | re-entry test author | C10: the Phase F exit test, from the contract and fixtures only | `P/tests/test_followups_reentry.py` | A | 1 |
| 2 | memory reviewer | C10: C20 at run time, checked by fault injection | `P/MEMORY_REVIEW.md` | A | 1 |
| 2 | code reviewer | C10: the rest, plus the C16 grep | `P/REVIEW.md` | A | 1 |
| 3 | Wave 1 owners (SendMessage), then the same reviewers | Fix every `error` and every cross-module test failure; reviewers re-check only what changed | as Waves 1–2 | A | 2 |
| — | orchestrator | Serial Compute: stub runs bare; real end-to-end through the gate | `E/` | G | 3 |
| 4 | orchestrator | Ledger, outputs | `local-llm/docs/build-status.md` | A | serial |

Wave 1 is six agents in one message; Wave 2 three. **Wave 1 agents build in parallel against
the frozen signatures in `CONTRACT.md`.** Each agent's own tests import only its own modules
and `loader.py`, and fake the other Wave 1 modules. The cross-module suite, the CLI tests that
call `answer()`, and the API tests that call the CLI run in Wave 2 and 3 integration.

### Wave 0 contract (`P/CONTRACT.md`; `P/schemas.py` as stdlib dataclasses, so stub mode and every test run under bare `python3`)

- **`loader.load(relpath)`** imports a repo file by path once and caches it in `sys.modules`
  under a stable name, so every module (and the test) sees the same `stubs` object. Every
  module uses it; nothing calls `spec_from_file_location` directly.
- **`answer(question, session_id=None, *, sessions_dir="local-llm/data/sessions", tiers="auto",
  probe=None, client=None, versions=None) -> PipelineResult`**. `probe`, `client` and
  `versions` (a `{v2, v3, v4}` override) are test seams. `PipelineResult` has:
  - `session_id`, `turn`, `paths`, `stub_tiers`, `message`
  - `status`: `ok`, `clarify`, `refused_memory` or `error`
  - `answer`: the synthesis `Answer` dict, or a stub's
  - `trace`: per tier `T1`–`T4`, `ran`, `reused`, `stub` or `skipped`, with `key`, `wall_s`,
    tokens, `model`, `num_ctx`, `avail_before_gb`, `avail_after_gb`, `child_max_rss_gb`
    (from `os.wait4` of that child) and `ollama_size_gb` (from `loaded()`).
- **Flow.**
  1. Open the session and take its lock.
  2. Tier 1, with `context_plan` = the previous turn's **effective** plan. If the router marks
     the question a follow-up and the session has a previous turn, the pipeline sets
     `follow_up_of = "<session>/<n>"`.
  3. On `needs_clarification`, save only `question.txt`, `query_plan.json`, `answer.json`
     (status `clarify`) and `trace.json`. Return without an effective plan, `reentry.json` or
     cache entry.
  4. Otherwise run `reentry.decide`, compute the keys, then for T2–T4 reuse on a hit, or else
     guard, run, and `put_cache`.
  5. Save and return.
- **Session layout** under `local-llm/data/sessions/<id>/` (id `<YYYYMMDD>-<6 hex>`):
  `session.json` (id, created, tier mode, turns); `turns/<n>/` (`question.txt`,
  `query_plan.json`, `effective_plan.json`, `reentry.json`, `answer.json`, `answer.md`,
  `trace.json`); `cache/t2/<k2>/subgraph.json` (+ `subgraph.pt` if Tier 2 writes one),
  `cache/t3/<k3>/analysis.json`, `cache/t4/<k4>/answer.json`; a `.lock/` mkdir mutex freed if
  its pid is dead. Writes are atomic (temp file, then rename); turns point to cache entries
  by key and never copy them.
- **Normalisation:** `cachekeys.normalise` and `cachekeys.text_sha1` copy `goldlib`'s rule
  (NFKC, lower-case, non-alphanumerics to spaces, whitespace collapsed), so stub mode needs no
  gold set. `test_cachekeys.py` asserts equality with `goldlib` when that file exists.
- **Keys:** the SHA-1 of canonical JSON (`sort_keys`, no spaces).
  - `k2` = sorted seed `label/node_key`, intent, budget, `v2`
  - `k3` = `k2`, constraints, `analysis_task`, `v3`
  - `k4` = `k3`, `text_sha1(question)`, `v4`.

  Budget is not a QueryPlan field: it is the subgraph slice's per-intent default named in
  `BINDINGS.md` (500 for stubs). **A stage runs exactly when its key has no cache entry**, and
  downstream keys embed upstream ones. T1 always runs.
- **Versions:** `cachekeys.versions(mode)` returns `{v2, v3, v4}`: `v2` = SHA-1 of
  `subgraph/*.py`, `subgraph/intent_config.json` and `gnn/*.py` plus the size and mtime of `graph_node_index.csv` and `graph_t2_edges.csv`; `v3` =
  `classical_ml/*.py` plus the model-card paths; `v4` = `synthesis/*.py` plus the registry
  `synthesis` tag, digest and `num_ctx`. Each is `"stub"` in stub mode; the seam overrides.
- **Re-entry** (`reentry.decide(prev_turn, new_plan, prev_analysis) -> Decision {effective_plan,
  rule, focus}`).
  - "Previous" means the previous turn's effective plan and its analysis.
  - "New seeds" means all seeds of the linked Tier 1 plan.
  - Seeds are grouped into **entities** by `normalise(name)`, so `CHEMBL790` "CHLORHEXIDINE"
    and `name:Chlorhexidine` are one entity, and the gluconate salt is another.
  - The rules, applied in order:
    - **R0:** no previous turn, or `follow_up_of` is null. Use the new plan.
    - **R1, explain in place:** new seeds non-empty; every entity among the previous seeds or
      candidates; constraints and `analysis_task` unchanged. Keep the previous plan;
      `focus` = the new seeds.
    - **R2, refine:** no new seeds. Use the previous plan with the new constraints and
      `analysis_task`.
    - **R3, add:** some new entity is a `Formulation` or `Plant` that is not a previous
      candidate. Use the previous seeds plus the new ones, and the new constraints.
    - **R4, replace:** anything else. Use the new plan.

  The rules choose the effective plan; the keys decide what runs.
- **Bindings** (`P/BINDINGS.md`, from each built slice's `CONTRACT.md`): per stage, the
  module path, function, input and output JSON, whether it loads a model (and which registry
  role), and its timeout (route 300 s, link 300 s, T2 900 s, T3 900 s, T4 1800 s). `stub`
  where not built. Expected entry points:
  - `intake/router.py` and `linker.py`, as separate stages
  - `subgraph/expand.py` and `prune.py`
  - `classical_ml/features.py` and `rank.py`, plus Phase H models by intent
  - `synthesis/generate.py` `write()`.

  A shim imports one slice through `loader`, reads `--in <json>`, writes `--out <json>`
  (including tokens and model tag) and exits.
- **Stubs** are deterministic and load nothing.
  - T1 maps `normalise(question)` through `fixtures/stub_plans.json`; an unknown question
    becomes `needs_clarification`.
  - T2 keeps the seeds.
  - T3 ranks `Drug/name:Palifermin` 1, two other real `Drug` nodes 2, and Chlorhexidine
    (`CHEMBL790` and `name:Chlorhexidine`, tied) 3, then two real `Compound` nodes. A
    `natural_product_only` filter keeps the Compounds.
  - T4 lists the candidates in five sections.
  - Each stub call appends `{"tier": "T1"|"T2"|"T3"|"T4", "key": <key or null for T1>}` to
    `stubs.CALLS`, and to the file `$OSPF_STUB_CALL_LOG` when it is set.
- **`fixtures/stub_plans.json`** maps normalised question → linked QueryPlan (seeds with `label`/`node_key`, plus
  `is_follow_up`). It holds the base question "Which existing drugs or Ayurvedic compounds
  could be repurposed for oral mucositis?", every Role-table question, and "What about oral
  mucositis again?" (the base plan exactly, marked follow-up). The curcumin question is absent
  on purpose.
- **`fixtures/followup_script.json`**: `{"sessions": [{"name", "turns": [{"question",
  "expect_tiers": ["T1", …]}]}]}`. Each Role-table row is its own session, after the base turn.
  There are also: base asked twice (`["T1"]`), and base → stomatitis → "oral mucositis again"
  (`["T1", "T4"]`: k2 and k3 hit turn 1's cache).

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-pipeline-builder skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C3, C4, C5, C9, C10,
C16, C17, C20); local-llm/local-ai-network-plan.md §2, §7, §11; the frozen contract
local-llm/pipeline/CONTRACT.md, schemas.py, loader.py, BINDINGS.md and fixtures/ (edit
none); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory, writes to data/, every other slice under local-llm/
(read their CONTRACT.md and schemas.py; report needed changes in open_issues),
local-llm/config/models.json, requirements.txt, frontend-demo/, every file another agent
owns, git, installs, starting or stopping Ollama, Neo4j or a server, loading a model.
Code against the contract's signatures; another Wave 1 agent is writing the modules you
call, so your tests fake them. Code is standard-library Python 3, except api.py (FastAPI,
imported only there). Import repo files only through loader.load, lazily, so stub mode
imports no slice, no torch and no runtime client. Tests run bare under the system python3
with tiers="stub", a temp sessions dir and an injected probe; never set any
COMPUTE_LOCK_* variable. Anything that would load a model goes in g_jobs_requested as a
full gate command:
python3 local-llm/tools/compute_lock.py run --name pipe-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest [YOUR TEST FILES]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **session store**: the layout, atomic writes, the lock, `get_cache`, `put_cache`,
  `last_turn()`, `turns()`. Test crash-safety mid-write and that two turns serialise.
- **re-entry**: `cachekeys.py` (`normalise`, `text_sha1`, canonical JSON, `versions`, `k2`–`k4`)
  and `reentry.py` (R0–R4 exactly as the contract says). Tests: one per rule, with the Role
  table's real keys; the entity grouping; the `goldlib` equality test.
- **tiers and stubs**: `tiers.run(stage, payload, mode)` executes the shim with
  `[sys.executable, shim, --in, --out]` in a new process group. It kills the group at the
  BINDINGS timeout and takes max RSS from `os.wait4`.
  - Write one shim per BINDINGS row. The link stage, if it uses the encoder, gets
    `HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false`. T2 and T3 get
    `OMP_NUM_THREADS=4`, `--device cpu` and `n_jobs` ≤ 2 where the slice takes them (C20.7).
  - Write the stubs as the contract says. A stage absent from BINDINGS in `real` mode is an
    `error` naming the builder skill.
- **answer, guard and meter**: `answer()` per the contract's flow.
  - `guard.admit(stage, need_gb, probe)` runs `python3 local-llm/tools/compute_lock.py probe` as
    a subprocess and parses its JSON (`available_gb`, `pressure_level`, `largest_processes`).
    It refuses on critical pressure or available < need + 1, with a message naming the stage,
    the need, the available memory and the three largest processes.
  - `guard.after_model(tag)` unloads the model and confirms `loaded()` is empty. Otherwise it
    sets status `error: model still resident` and stops the turn; it never loads on top.
  - `meter.py` writes `trace.json` and a session total.
  - Tests inject probes (1 GB available; critical pressure) and a fake client that still
    reports a model after unload.
- **CLI**: `cli.py ask "<q>" [--session <id>]`, `cli.py script <json>`, and `cli.py show <id>`.
  `ask` and `script` take `[--sessions-dir <d>] [--tiers stub|real|auto] [--print-gate-command]`.
  `script` stops a session at a `refused_memory` turn and marks the rest `not run`.
  - **Self-gating:** if a real model stage may run and `OSPF_PIPELINE_GATED` is unset,
    re-execute through the gate. Use `--class g --need-gb <D> --timeout 1800
    --admit-timeout 300 --also-measure ollama`, an `--on-exit` that stops both registered
    tags, and `env OSPF_PIPELINE_GATED=1` before the interpreter.
  - `<D>` = max(`p_intake`, `p_synthesis`, `p_embedding`) + `<T23>` + 0.5 (as `/llm-eval`). `<T23>` is
    the largest `eval-t2-*`, `eval-t3-*`, `subgraph-*` or `analysis-*` `peak_gb` in the log, else 2.
  - Real T2 or T3 with no model stage runs `--class c --need-gb <T23 + 0.5>`; all-stub runs bare.
    T2 is a model stage when `subgraph/intent_config.json` sets `relevance_model` (the GNN loads):
    take the class `g` self-gate above, never the `c` row. `<D>` > 12 or gate exit 75: print the
    reason, exit 75, never loop. Print `STUB` in the header when any tier is a stub.
- **API**: `api_core.py` holds plain functions. `ask(session_id, question)` runs `cli.py ask`
  as a subprocess without `OSPF_PIPELINE_GATED`, so each request gates itself and the server
  loads no model. Also `create_session()`, `get_session()`, and `get_artifact()` with path
  traversal blocked.
  - Gate exit 75 maps to 503 with the message; a request in flight maps to 429.
  - `api.py` is FastAPI on `127.0.0.1:8765`, with CORS for the frontend dev origin only; the
    server itself runs bare.
  - `API.md` gives endpoints and JSON. Tests cover `api_core` on stubs; FastAPI tests are
    skipped with a reason if it is not importable.

Wave 2 template: the same header, then one of:
- **re-entry test author**: "You wrote none of `local-llm/pipeline/`. Read only
  `CONTRACT.md`, `schemas.py`, `loader.py`, `stubs.py`, `fixtures/` and plan §7, not the other
  implementations. Write `test_followups_reentry.py`. Use `tiers='stub'`, a temp sessions dir,
  `$OSPF_STUB_CALL_LOG` set to a temp file, and `loader.load` for every import.
  - For each script session, truncate the log after the base turn, run the follow-up, and
    assert the set of tiers logged equals `expect_tiers`.
  - Also, with the `versions` seam: changing only `v4` gives `{T1, T4}`; only `v3` gives
    `{T1, T3, T4}`.
  - After any T2 run, T3 and T4 also ran.
  - The curcumin question gives `{T1}`, status `clarify`, and no `effective_plan.json`, no
    `reentry.json` and no new cache directory.

  Assert on the log and the files, never on message text. Add `"findings": []`."
- **memory reviewer**: "Check C20 at run time by fault injection, never with a real model: a
  probe with 1 GB available is refused with a message and no child starts; critical pressure
  is refused; a fake client still reporting the intake model after route stops the turn before
  link; `num_ctx` reaches every model call in the shims; `--print-gate-command` shows
  `--need-gb` and `--on-exit`; `<D>` uses the largest model, not the sum;
  `OSPF_PIPELINE_GATED=1` suppresses re-gating and its absence triggers it; the API process
  imports no slice and no runtime client; every child has a timeout. Write `MEMORY_REVIEW.md` as a table: item | severity | evidence | fix. Add `"findings": []`."
- **code reviewer**: "Run every test, including the cross-module ones. Check atomicity, lock
  recovery, path traversal in `api_core`, lazy imports (stub mode imports no slice: check
  `sys.modules`), keys built only from the contract's fields, and the C16 grep over
  `local-llm/pipeline/`. Table as above."

## Serial Compute

**Probe first (C20.1):** `python3 local-llm/tools/compute_lock.py probe`. Record available GB,
pressure and swap. `ollama ps` must list no model.

**Stub mode runs bare.** It loads nothing and stays under 1 GB:

```bash
python3 -m unittest discover -s local-llm/pipeline/tests -v
python3 local-llm/pipeline/cli.py script local-llm/pipeline/fixtures/followup_script.json --tiers stub --sessions-dir "$TMPDIR/pipe-stub"
python3 local-llm/pipeline/cli.py ask "Which existing drugs or Ayurvedic compounds could be repurposed for oral mucositis?" --tiers real --print-gate-command   # loads nothing
```

**Real end-to-end: only when C, D and E are `done`.** Run one gated job for the whole script;
it sets `OSPF_PIPELINE_GATED=1`, so the CLI inside does not gate again, and models load and
unload inside it, one at a time:

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| pipe-e2e | g | `python3 local-llm/tools/compute_lock.py run --name pipe-e2e --class g --need-gb <D> --timeout 3600 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <intake tag>; ollama stop <synthesis tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OSPF_PIPELINE_GATED=1 ./venv/bin/python local-llm/pipeline/cli.py script local-llm/pipeline/fixtures/followup_script.json --tiers real --sessions-dir local-llm/data/eval/<date>-pipeline-build/sessions` | 10–40 min | Rules below |

- **`<D>`**: as the CLI computes it (`--print-gate-command` shows it). Over 12: record `not
  run: over C13 ceiling`. Submit only if the probe shows available ≥ `<D>` + 2; else record
  `not run: memory (available X GB)`.
- **After it ends, compare each turn's tier set with `expect_tiers`.** A mismatch is triaged
  from `reentry.json` and the plans:
  - a different linked seed (a curcumene for "curcumin", the gluconate salt) →
    `/llm-intake-builder`
  - a candidate missing from the real ranking → `/llm-analysis-builder`
  - the right inputs but the wrong decision → the re-entry owner.
- **Peak check:** `peak_gb` ≥ `p_intake + p_synthesis − 0.5` means two models were resident:
  a C20 defect for the answer-and-guard owner, even if the job passed.
- **75:** record `gate refused (available X GB)` and say what holds memory. **99 footprint:**
  in that two-model band, the same C20 defect; otherwise stale registry peaks, so report and
  run `/llm-model-bakeoff` (as `/llm-eval` rules).
- **99 timeout:** take per-turn wall-clock from `trace.json`, then one re-run with a measured
  timeout, or report.
- **99 swap, pressure or low memory:** stop and report.
- Never re-submit unchanged; never run bare.

**Leave nothing behind (C20.9).**

```bash
ollama ps                                             # expect: no model listed
python3 local-llm/tools/compute_lock.py status        # expect: free
pgrep -fl 'local-llm/'                                # expect: nothing (no shim, no uvicorn)
[ -f local-llm/data/runtime/memory_log.jsonl ] && python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('pipe-')]"
```

**The API (Phase I)** runs bare, `./venv/bin/python local-llm/pipeline/api.py`: it loads
nothing, and each request's CLI child gates itself. Start it only at the user's request, stop it
after, and confirm `pgrep -fl uvicorn` shows nothing.

## Integration and Verification

```bash
python3 -m unittest local-llm/pipeline/tests/test_followups_reentry.py -v        # the Phase F exit test
python3 -m unittest discover -s local-llm/pipeline/tests -v                      # incl. cross-module tests
python3 -c "import json,glob;[print(f, json.load(open(f))['rule']) for f in sorted(glob.glob('$TMPDIR/pipe-stub/*/turns/*/reentry.json'))]"
```

Then:
1. Apply the shared-file changes the agents asked for in `open_issues`: only `requirements.txt`
   lines (FastAPI and uvicorn, after the user's yes). A slice defect goes to its builder skill
   as a named open issue.
2. **Exit criterion, Phase F:** `test_followups_reentry.py` passes in stub mode. It is written by
   an agent that wrote none of the code. When C, D and E are done, `pipe-e2e` also matches
   `expect_tiers` with real tiers, and Local-Only Proof holds. Until then, record "F: re-entry
   proven on stubs; real end-to-end pending C/D/E" and keep F `in progress`.
3. **Phase I:** `test_api.py` passes and `API.md` exists. It stays `in progress` until a frontend
   drives a session.

**When it fails:** a failing re-entry assertion goes to the re-entry owner (SendMessage). Fix
the code, never the test. If the test contradicts the contract, the test author changes it and
the reviewer re-checks. A C20 finding blocks `pipe-e2e` until it is fixed.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/pipeline/ local-llm/intake/ local-llm/embeddings/ local-llm/subgraph/ local-llm/classical_ml/ local-llm/synthesis/ local-llm/runtime/ local-llm/gnn/ 2>/dev/null   # expect nothing
```

`pipe-e2e` runs the whole pipeline with remote keys unset and remote hosts unreachable (C16).
Its success, plus the clean grep over every slice the pipeline imports, is the proof for the
whole pipeline. Record it in the ledger. Stub runs prove orchestration only, not locality.

## Outputs

- `local-llm/pipeline/` (creates): `CONTRACT.md`, `schemas.py`, `loader.py`, `BINDINGS.md`,
  `session.py`, `cachekeys.py`, `reentry.py`, `tiers.py`, `stubs.py`, `runners/`, `answer.py`,
  `guard.py`, `meter.py`, `cli.py`, `api_core.py`, `api.py`, `API.md`, `fixtures/`, `tests/`,
  and the two review files.
- `local-llm/data/eval/<date>-pipeline-build/` (creates): `sessions/`, `summary.md` (tier sets
  per turn, wall-clock and tokens per tier, peak GB, local-only result).
- `local-llm/data/sessions/` is created at run time; suggest the user git-ignores it.
- Ledger (C12; create `build-status.md` with the C12 table if missing):
  - F is `done` only after the stub test **and** `pipe-e2e` with C16 pass; otherwise
    `in progress`. I stays `in progress`.
  - Append `### <date> — llm-pipeline-builder` with the test result, the bindings, the largest
    peak GB, every refusal or kill, and the local-only result.
- Tell the user: which tiers are real; the re-entry table as measured; how to ask
  (`./venv/bin/python local-llm/pipeline/cli.py ask "…"`, which gates itself); whether FastAPI was
  installed; next, `/llm-eval` (its e2e runner sets `OSPF_PIPELINE_GATED=1`) and the frontend
  hookup with the user's approval; the files ready to stage (C19).

## Guardrails

- Slice code runs only through the runner shims; only the stdlib runtime client is imported
  directly (by the guard). Edit no slice, schema or registry, and define no tier's classes (C5).
- Phase F is proven by an independent test in stub mode, then confirmed with real tiers. A
  stubbed answer is never presented as a real one.
- At run time: one language model at a time, unloaded after every model stage; never an
  encoder beside a language model; each stage in a timed child process; `num_ctx` on every
  call; a probe before every model stage; refusal with a message, never a retry. The CLI
  gates itself unless already inside a gate; the API server loads nothing (C20).
- Builders run no model and start no server. You start the API only at the user's request and
  stop it after (C20.8). Ask before installing FastAPI (C14). Never read held-out data (C17).
  Skills do not commit (C19).

Use the text that follows this command as the scope of this run — `full` (default), `stub` (build and prove re-entry without any real tier), `e2e` (only the gated real end-to-end), or `api` (Phase I only):
