---
name: llm-intake-builder
description: Build Tier 1 — a question becomes a linked QueryPlan. The small local model extracts intent, entity surfaces and constraints as RouterOutput JSON, and a deterministic three-stage linker (exact/normalised name index → rapidfuzz → embedding nearest-neighbour) attaches graph node keys or asks for clarification; measured on the intake gold set against the keyword baseline (roadmap Phase C)
when_to_use: For Phase C, after llm-gold-sets, llm-runtime-setup and the name index from llm-embedding-index (best after llm-model-bakeoff registers an intake model); again after a new intake model, prompt or fine-tune, a name-index rebuild, or when llm-eval triages "bad linking" or a wrong intent to this skill
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C1, C2, C4–C6, C8–C10, C14–C18 and C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (`QueryPlan`), §3 (Tier 1, linking rules 1–4, clarification), §7 (follow-ups), §9 (Tier 1 row), §10 (Phase C), §12 ("SLM JSON reliability")
5. `docs/notes/local-llm-implementation-plan.md`, the `QUERY_PATTERNS` block (line 148): the Tier 1 baseline (plan §13)
6. From `/llm-gold-sets`: `local-llm/eval/gold/CONTRACT.md` (intake shape), `goldlib.py`, `MANIFEST.json`, `local-llm/eval/baselines/keyword_router.py`
7. The Wave 0 contracts of `.claude/skills/llm-distill-dataset/SKILL.md` (`RouterOutput`, the `intake_router` system text, the clarification shard) and `.claude/skills/llm-model-bakeoff/SKILL.md` (strategy interface, `gold_to_router`, field whitelist)
8. From `/llm-runtime-setup`, `/llm-model-bakeoff`, `/llm-finetune` and `/llm-embedding-index`: `local-llm/runtime/CONTRACT.md`, `client.py`, `SERVER.md`; `local-llm/config/models.json` (`intake`, `embedding`); the newest `local-llm/docs/decisions/*-model-selection-intake.md`; `local-llm/embeddings/CONTRACT.md` and `search.py`
9. What calls this slice: the t1-runner block of `.claude/skills/llm-eval/SKILL.md`; the Bindings and stub plans of `.claude/skills/llm-pipeline-builder/SKILL.md`

## Role

You are the **intake-tier orchestrator**. You deliver `local-llm/intake/` (creates; plan §3 says
`src/intake/`, moved by the 2026-09-14 path decision in plan §11; scripts run by path). It turns a
question into a linked `QueryPlan`. **The model never sees or emits a node key** (plan §3): it
extracts surfaces and code links them. Agents write code, tests and reviews; **you** run every
gated job, one model at a time.

| File (all creates) | Does | Rung (C2) |
|---|---|---|
| `schemas.py` | `QueryPlan`, `SeedEntity`, `Constraints`, `RouterOutput`, `RouteResult` (stdlib dataclasses) | — |
| `prompts.py` | The registered intake prompt, ported from its `prompt_module` (bake-off strategy interface) | 4 (text) |
| `router.py` | `route()`: the strategy's calls (one, or two for `decomposed`, plus repairs) → `RouterOutput` | 4 |
| `linker.py` | `link()`: stage 1 exact/normalised, stage 2 rapidfuzz, stage 3 embedding; clarification | 1, 2 |
| `baseline_rules.py` | Wraps `keyword_router.py` as a `RouterOutput` source; the opt-in no-model fallback | 1 |
| `evaluate.py` | Stages `router`, `link`, `link-gold`, `score` | 1 |

**Who owns which class.** This slice owns `QueryPlan`, `SeedEntity`, `Constraints` (plan §2)
and the `RouterOutput` class, whose JSON shape is `/llm-distill-dataset`'s (`intent`, `surfaces`,
`constraints`, `analysis_task`, `is_follow_up`). On `surfaces` the bake-off's `gold_to_router`
rule wins: unlinked surfaces are included, as distill's clarification shard does, or clarification
could never trigger. `/llm-model-bakeoff` owns only that converter; gold shapes belong to
`local-llm/eval/gold/CONTRACT.md`; `Hit` to `local-llm/embeddings/CONTRACT.md`. Synthesis
follow-ups and pipeline stub plans validate against this `schemas.py` once it exists.
**Plan §2 says pydantic; this slice uses stdlib dataclasses** with `from_dict()`/`to_dict()`
validation, as `synthesis/`, `pipeline/` and `bakeoff/` do, so tests run under bare `python3`.

**Facts the linker must handle** (measured 2026-12-07 in `local-llm/data/graph/graph_node_index.csv`,
which exists and holds 25,200 nodes):
- **Multi-label (930 names), all kept (plan §3 rule 4):** "melatonin" → `Compound/Melatonin`, `Drug/CHEMBL45`; "oral mucositis" → `Disease/Oral mucositis`, `Indication/name:oral mucositis`; "stomatitis" → `Indication/name:stomatitis`, `Therapeutic_Area/Stomatitis`.
- **Repeated within a label (152):** "chlorhexidine" → `Drug/CHEMBL790` and `Drug/name:Chlorhexidine`, both kept; never `Drug/CHEMBL4297088` (the gluconate salt, a separate entity).
- **Short neighbours:** `Gene/IL6`, `IL16`, `IL6R`: fuzzy matching must never turn "IL6" into IL16.
- **Not nodes:** Curcumin (only curcumenes), Benzydamine, Triphala → `unlinked` with suggestions. A curcumene from "curcumin" is the defect `/llm-pipeline-builder` triages here.
- **Spellings:** the graph has `Plant/Tinspora cordifolia`, so the correct spelling should reach it at stage 2. BSI's common name for `Azadirachta indica` is "Nim" (`data/processed/medicinal_plants_with_uses.csv`, exists): "nim" is a stage-1 alias, "neem" is not.

**Placeholders.** Write today's date for `<date>` (shell variables do not persist). `I` =
`local-llm/intake`; `E` = `local-llm/data/eval/<date>-intake-build` (creates); `<tag>` = registry
`intake.model_tag`; `<p_i>` = `intake.peak_gb` (else C13's 3); `<p_e>` = `embedding.peak_gb` (else 2).

## Preconditions

```bash
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/gold/CONTRACT.md local-llm/eval/gold/intake/ local-llm/eval/baselines/keyword_router.py   # else /llm-gold-sets
ls local-llm/runtime/client.py local-llm/runtime/CONTRACT.md local-llm/runtime/SERVER.md local-llm/config/models.json   # else /llm-runtime-setup
python3 -c "import json;r=json.load(open('local-llm/config/models.json'));print('intake',r.get('intake'));print('embedding',r.get('embedding'))"
ls local-llm/data/embeddings/name_index.jsonl local-llm/embeddings/CONTRACT.md 2>&1   # else /llm-embedding-index ("index only" is enough)
ls local-llm/embeddings/search.py local-llm/eval/gold/retrieval/queries.jsonl 2>&1     # stage 3 only
ls local-llm/bakeoff/schemas.py local-llm/bakeoff/prompts/ local-llm/docs/decisions/ local-llm/distill/CONTRACT.md 2>&1   # optional
ls local-llm/data/graph/graph_node_index.csv data/processed/medicinal_plants_with_uses.csv docs/notes/local-llm-implementation-plan.md
ls -d local-llm/intake local-llm/data/eval/*-intake-build 2>&1   # re-run: keep files whose tests pass
./venv/bin/python -c "import rapidfuzz; print('rapidfuzz ok')"  # linker stage 2
command -v ollama && ollama ps
python3 local-llm/tools/compute_lock.py probe
python3 local-llm/tools/compute_lock.py status                  # expect: free
```

- **No `./venv`, or no `rapidfuzz`:** stop and ask before creating or installing (C14), as
  `/llm-embedding-index` does; agents' venv checks and every gated job need it.
- **No `intake` entry:** run `/llm-runtime-setup`. A `provisional` entry with no bake-off yet is
  enough to build. Port `local-llm/bakeoff/prompts/intake_schema_only.py` if it exists, else
  write a schema-only prompt from the distill system text, and record "prompt and model not
  selected by measurement". **But if a `*-model-selection-intake.md` exists while the entry is
  still `provisional`,** the bake-off found no candidate above the keyword baseline. Stop; next
  is `/llm-distill-dataset` → `/llm-finetune`.
- **No `embedding` entry** (its exit failed, or it was not run): build stages 1–2 only, as
  `/llm-embedding-index` says. Stage 3 stays in the code, off in `linker_config.json`.
- **`ollama ps` lists a model:** ask the user before `ollama stop <model>`. **Server down:** start it only as `SERVER.md` records (C20.8).
- **Scope `linker-only`:** relaunch only the linker author and attacker; re-link the newest `local-llm/data/eval/*-intake-build/router-r*/router.jsonl` (no language model).

## Parallel Agent Plan

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; inventory; write the contract, schemas and linker config | `I/CONTRACT.md`, `I/schemas.py`, `I/linker_config.json` | A | gold, runtime, name index |
| 1 | router author | Port the registered prompt; `route()` and its CLI with `--dry-run` | `I/prompts.py`, `I/router.py`, `I/tests/test_router.py`, `I/tests/test_prompt_parity.py` | A | 0 |
| 1 | linker author | Three stages, multi-label seeds, clarification, calibration CLI | `I/linker.py`, `I/tests/test_linker.py`, `I/tests/fixtures/linker_index.jsonl` | A | 0 |
| 1 | baseline author | `keyword_router.py` as a `RouterOutput` source; fallback | `I/baseline_rules.py`, `I/tests/test_baseline_rules.py` | A | 0 |
| 1 | evaluator author | Stages and metrics; agreement with `score_intake.py` | `I/evaluate.py`, `I/tests/test_evaluate.py` | A | 0 |
| 1 | contract tester | Black-box tests from `CONTRACT.md`; gold and schema agreement | `I/tests/test_contract.py`, `I/tests/fixtures/mini_index.jsonl`, `I/tests/fixtures/README.md` | A | 0 |
| 2 | linker attacker | C10: read `linker.py`, hunt for wrong links | `I/tests/fixtures/attacks.jsonl`, `I/LINKER_REVIEW.md` | A | 1 |
| 2 | router reviewer | C10: port parity, whitelist, schema, follow-up context, gold text | `I/ROUTER_REVIEW.md` | A | 1 |
| 2 | code reviewer | C10: evaluator, baseline, tests, dry runs, C20 imports | `I/REVIEW.md` | A | 1 |
| 3 | Wave 1 owners (SendMessage; a fresh agent with the same prompt if one is gone), then the same reviewers | Fix every `error` and cross-module failure; reviewers re-check only what changed | as Waves 1–2 | A | 2 |
| — | orchestrator | Serial Compute: router dev, calibration, link rounds, freeze, test | `E/router-r<m>/`, `E/calibrate/`, `E/link-r<n>/`, `E/link-gold-dev/`, `E/test/`, `E/link-gold-test/`; `tau` and the freeze into `I/linker_config.json` | G, C | 3 |
| 4 | error analyst | Failure taxonomy on dev, test counts only | `E/ANALYSIS.md` | A | serial |
| 5 | orchestrator | Card and ledger (the frozen config is recorded, not changed) | `I/CARD.md`, `local-llm/docs/build-status.md` | A | 4 |

Wave 1 is five agents in one message; Wave 2 three. The linker attacker wrote no linker code (C10).

### Wave 0 contract (`I/CONTRACT.md`; `I/schemas.py` holds the classes, stdlib only)

- **`Constraints`**: `natural_product_only` (bool, false), `min_max_phase` (int 0–4 or null),
  `exclude_withdrawn` (bool, false). No other keys (gold contract). Tier 3 applies them with
  `chembl_approved_drugs.csv` `natural_product`, `max_phase`, `withdrawn_flag`.
- **`SeedEntity`**: `label`, `node_key`, `surface` (as written), `name` (the node's index name;
  the pipeline groups seeds by `normalise(name)`), `stage` (`exact` | `normalised` | `fuzzy` |
  `embedding`), `score`.
- **`QueryPlan`**: `intent` (plan §2's six); `seeds` in order of mention; `constraints`;
  `analysis_task` = `TASK_BY_INTENT[intent]` (`find_candidates`/`find_formulations` → `rank`,
  `predict_targets` → `classify`, `explain_mechanism` → `cluster`, `compare`/`safety_check` →
  `none`); `follow_up_of` (set by the caller, e.g. the pipeline's `"<session>/<n>"`; not scored);
  `is_follow_up` (scored against gold `follow_up_of is not None`); `needs_clarification`;
  `unlinked`; `suggestions` (surface → up to 3 `{label, node_key, name, score, stage}`); `router`
  (`source` `slm` | `keyword`, `model`, `prompt_sha1`, `json_valid`, `repaired`, `latency_ms`,
  `warnings` such as `prompt_drift`). Scoring uses only gold fields.
- **`RouterOutput`**: the five fields above. `ROUTER_JSON_SCHEMA` uses only keywords
  `jsonschema_lite` supports (`type`, `properties`, `required`, `enum`, `items`,
  `additionalProperties`, `minimum`, `maximum`). If it rejects the nullable `min_max_phase`,
  raise that with `/llm-runtime-setup`; do not change the shape.
- **`plan_to_router(plan, question=None)`**: the bake-off's `gold_to_router` rule, copied.
  Surfaces are the distinct `seeds[].surface` and `unlinked` strings, ordered by first
  case-insensitive position in `question`. Not found (or no question) → last, in plan order.
  The other fields map directly. Follow-up context reaches the model only through this, so node
  keys never do.
- **`route(question, *, context_plan=None, model=None, num_ctx=None, client=None) -> RouteResult`**:
  `{output: RouterOutput | null, meta, error: null | invalid_json | runtime_unavailable | timeout}`.
  - `client` is the runtime client, imported lazily; tests inject a fake.
  - The strategy gets only `{id, question, context_plan}` (the bake-off whitelist), with
    `context_plan` through `plan_to_router`.
  - `call(messages, schema=None)` forwards the strategy's own schema (`decomposed` sends
    partial ones) to `client.generate("intake", messages=…, schema=…, options={"num_ctx": …})`.
    `num_ctx` is the argument, else the registry value, else 4096, on every call, repairs
    included (C20.4). Format and temperature come from the registry.
  - The final output must pass `RouterOutput.from_dict`, else `invalid_json`.
  - The router never unloads: the gate's `--on-exit` or the pipeline's guard does (C20.3).
  - CLI: `router.py (--question TEXT | --in <json>) [--context-plan <json>] [--fallback keyword] --out <json> [--dry-run]`.
    It writes `{question, context_plan, router_output, meta, error}`.
- **`link(router_output, question, *, context_plan=None, follow_up_of=None, config=None,
  index=None, search=None) -> QueryPlan`**.
  - A null `router_output` raises `RouterFailed`; the CLI writes `{error}` and exits 3.
  - Surfaces absent from the question (after `goldlib.normalise`) are dropped and counted as
    `not_in_question`: that is the router hallucinating an entity.
  - **Stage 1:** `goldlib.normalise(surface)` equals an alias's `normalised` in
    `local-llm/data/embeddings/name_index.jsonl`, streamed once into a dict. Keep **every** node
    of every label behind that alias. `stage` is `exact` when the raw lower-cased strings are
    equal, else `normalised`.
  - **Stage 2** (only if stage 1 found nothing): rapidfuzz `token_set_ratio` ≥ `fuzzy_min`.
    Surfaces under `min_surface_len` and aliases under `min_alias_len` are skipped (IL6/IL16).
    One best alias wins, with every node sharing its normalised alias. **A tie at the top score
    between different normalised aliases → `unlinked`** with the tied aliases as suggestions
    (`token_set_ratio` gives 100 whenever one token set contains the other).
  - **Stage 3** (only if 1–2 found nothing and `stage3` is on): `search([surface], k=5,
    model_dir=config.model_dir)` from `local-llm/embeddings/search.py`, imported by path and
    lazily. Top hit only, if `score ≥ tau`. This is the slice's one cross-slice import: the
    embeddings slice exists to be this stage's library (assumption recorded).
  - What is left goes to `unlinked`, with `suggestions` from the stage 2–3 near-misses.
  - `needs_clarification` = `unlinked` is non-empty, or there are no seeds and no `context_plan`.
  - `is_follow_up` = the router's flag, and a `context_plan` is given. Plans are never merged
    here: the pipeline's `reentry` does that.
  - CLI: `linker.py --in <route json> [--question TEXT] [--context-plan <json>] [--follow-up-of ID] --out <plan json> [--no-embedding]`.
    `--question` and `--context-plan` default to the route JSON's. Also
    `linker.py --calibrate --gold <retrieval jsonl> --split dev --out <dir>`.
- **`linker_config.json`**: `fuzzy_min` (90, or the registry `embedding` entry's cascade
  threshold if it records one), `min_surface_len` 5, `min_alias_len` 6, `stage3` (true only with
  a registry `embedding` entry), `model_dir` (`embedding.index_dir`), `tau` (null until
  calibrated), `name_index` path and SHA-256 (a mismatched index is refused), `frozen` (date
  or null).
- **`evaluate.py --stage <router|link|link-gold|score> [--gold '<glob>'] --split <dev|test|all>
  --out <dir> [--router-out <jsonl>] [--no-embedding] [--fallback keyword] [--limit N] [--resume] [--dry-run]`**.
  `/llm-eval`'s t1 adapter calls these stages. Gold defaults to
  `local-llm/eval/gold/intake/*.jsonl`, read line by line; `--router-out` defaults to
  `<out>/router.jsonl`.
  - `router` appends `{id, router_output, meta, error}` to `<out>/router.jsonl` per item.
  - `link` writes `<out>/link.jsonl` (`{id, plan}` or `{id, error}`), plus `link_meta.json`
    with the router-out path and the config SHA-1.
  - `link-gold` links each item's `plan_to_router(expected, question)` surfaces with stages
    1–2, so the linker is measured without the router. It writes `<out>/link_gold.jsonl` and
    `<out>/link_gold.json`: `seeds` P/R/F1, plus `gold_rule`, which is stage 1 restricted to
    `alias_type` `name` and the `synonym` aliases of `Drug/CHEMBL*` keys (how gold seeds were
    defined), with `differences` `[{id, surface, missing, extra}]`.
  - `score` writes `<out>/metrics.json`: `n`, `split`, `intent_accuracy`, `per_intent`,
    `constraints_exact`, `is_follow_up_accuracy`, `task_agreement`, `surfaces`
    {precision, recall, f1}, `seeds` {precision, recall, f1, by_stage}, `clarification`
    {precision, recall}, `not_in_question`, `json_valid` {before_repair, after_repair},
    `latency_ms` {p50, p95}, and `baseline` (the same keys, from `keyword_router.py` on the
    same split, written under `<out>/baseline/`).
  - With no `link.jsonl` in `<out>`, only router metrics are written. A router error counts as
    wrong on every metric.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-intake-builder skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C5, C9, C10,
C16, C17, C20); local-llm/local-ai-network-plan.md §2, §3, §7, §9, §12; the frozen
contract local-llm/intake/CONTRACT.md, schemas.py and linker_config.json (edit none);
local-llm/eval/gold/CONTRACT.md and goldlib.py (import goldlib by path); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, the
diabetic-retinopathy report directory, writes to data/ and local-llm/eval/,
local-llm/config/models.json, local-llm/runtime/, local-llm/bakeoff/, local-llm/embeddings/,
other slices' schemas, requirements.txt, [GOLD RULE], every file another agent owns, git,
installs, starting or stopping Ollama or Neo4j, pulling a model.
Load no model: no Ollama generation, no sentence encoder. local-llm is not a package:
import by path (importlib.util.spec_from_file_location). Import the runtime client,
rapidfuzz and embeddings/search.py lazily, only on the path that needs them. Tests use
fakes (client, search) and small index fixtures copied from real rows. Bare
`python3 -m unittest` passes with rapidfuzz tests skipped with a reason;
./venv/bin/python passes with none skipped. Stream files line by line (C20.6).
A real-model or encoder check goes in g_jobs_requested as a full gate command:
python3 local-llm/tools/compute_lock.py run --name intake-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>
Never invent a node key: each comes from local-llm/data/graph/graph_node_index.csv or
name_index.jsonl, with the row cited.

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; python3 -m unittest [YOUR TEST FILES]; ./venv/bin/python -m unittest [YOUR TEST FILES]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

`[GOLD RULE]`, for the router author, baseline author and linker attacker: "the text of
local-llm/eval/gold/*/*.jsonl (MANIFEST.json, with hashes and keys, is allowed). A prompt, rule
or attack fitted to the items it is scored on is leakage." For the others it is empty.

Task blocks:

- **router author** (`[EXTRA READING]`: `local-llm/runtime/CONTRACT.md`; the registry `intake`
  entry; the module its `prompt_module` names, a repo path, or `local-llm/bakeoff/prompts/intake_<name>.py`
  if it is a bare strategy name; the newest intake decision record; the bake-off and distill contracts).
  - `prompts.py` ports that module and keeps `answer(item, call)`, so the measured prompt runs
    unchanged. It records `PORTED_FROM = {path, sha1, model_tag, date}`.
  - For a fine-tuned `ospf-intake:<date>`, send the distill system text verbatim, with the
    question (plus the previous `RouterOutput` for follow-ups) as the user turn, as
    `/llm-finetune` trained it.
  - `router.py` implements the contract. A `PORTED_FROM` hash that differs from the registry
    module's current SHA-1 adds `prompt_drift` to `meta.warnings`. `--fallback keyword` calls
    `baseline_rules.route_keyword`, imported lazily.
  - `--dry-run` uses a fake client with three replies: valid; invalid then repaired; and
    invalid twice.
  - `test_prompt_parity.py`: with a recording fake `call`, the port and the original send
    byte-identical messages for 10 synthetic questions, follow-ups included. It skips with a
    reason if the original is absent.
- **linker author** (`[EXTRA READING]`: `local-llm/embeddings/CONTRACT.md`; the Facts list from
  this skill's Role, pasted in by the orchestrator).
  - `linker.py` implements the contract: a dict from normalised alias to nodes, plus an alias
    list for rapidfuzz `process.extract` with `score_cutoff`.
  - `--calibrate` runs stages 1–2 on the retrieval dev queries and keeps the ones they miss.
    On those, `tau` = the lowest `search` score at which top-1 precision stays ≥ 0.90. It
    writes `<out>/tau.json` and never edits the config.
  - `linker_index.jsonl`: real `name_index.jsonl` lines (or lines in the same shape from
    `graph_node_index.csv` if the index is absent) for every Fact and its neighbours (`IL16`,
    `IL6R`, the curcumenes, `CHEMBL4297088`).
  - `test_linker.py` tests every Fact, a surface not in the question, a stage-2 tie, the
    index-hash refusal and a fake stage 3. It also runs every line of `fixtures/attacks.jsonl`
    when that file exists.
- **baseline author** (`[EXTRA READING]`: `keyword_router.py`; the July `QUERY_PATTERNS`).
  - `baseline_rules.py` imports `keyword_router.py` by path and calls its per-question
    function (read the file for the name). Map its prediction to a `RouterOutput`: seed
    surfaces become `surfaces`, `is_follow_up` false.
  - It re-implements nothing, so there is one baseline (the `/llm-gold-sets` guardrail). If the
    file has no per-question function, say so in `open_issues` for `/llm-gold-sets`.
  - `route_keyword(question) -> RouteResult` with `meta.source = "keyword"`. It is the opt-in
    fallback, never silent, and never scored as the router.
- **evaluator author** (`[EXTRA READING]`: `local-llm/bakeoff/score_intake.py` if it exists; the
  `/llm-eval` t1-runner block).
  - `evaluate.py` implements the contract: per-item appends, `--resume` skips done ids,
    `--dry-run` uses fake router and search, and gold is converted with `schemas.plan_to_router`.
  - If `score_intake.py` exists, a test feeds both the same `router.jsonl` and asserts equal
    intent accuracy and surface P/R.
- **contract tester** (reads only `CONTRACT.md`, `schemas.py`, `linker_config.json`, the index and gold at run time).
  - `mini_index.jsonl` holds 40–80 real index lines; `fixtures/README.md` cites each source row.
  - `test_contract.py`: `QueryPlan` round-trips; the three-key constraint rule; `TASK_BY_INTENT`;
    `plan_to_router` order with no node keys, and equal to `local-llm/bakeoff/schemas.py`'s
    `gold_to_router` on every gold intake item (skipped with a reason if absent);
    `ROUTER_JSON_SCHEMA` and a valid output pass `local-llm/runtime/jsonschema_lite.py`; route →
    link on fakes fills every field; `num_ctx` reaches every call, repairs included; an unknown
    surface gives a clarification; the CLIs' `--dry-run` exit 0.
  - Tests that need parallel modules `skipTest` while those are missing, and must pass,
    unskipped, at Wave 3.

Wave 2 template: the same header (read anything in `I/`; edit only your files), then one of:
- **linker attacker**: "You wrote none of `linker.py`. Find surfaces it links wrongly or misses.
  Try Unicode look-alikes, `IL-6`/`Il6`/`interleukin 6`, plurals and possessives, salts and
  hydrates, brand names in ChEMBL `synonyms`, binomials with authority strings, hub genes in
  longer phrases, a 4-letter typo, a common word that is a gene symbol, and a surface stage 3
  would pull onto a hub. Write each as an `attacks.jsonl` line `{surface, question,
  expected_seeds, expected_unlinked, why}` with keys from the index. In `LINKER_REVIEW.md` mark
  each `error` (wrong today) or `ok`, and list each known limit no rule can close, with its
  reason. Add `"findings": []`."
- **router reviewer**: "Check the port against its source (parity test, `PORTED_FROM` hash) and
  the whitelist: no node key can reach the model, including through `context_plan`. Check
  `num_ctx` on every call, repair, `decomposed` schemas, and the schema against `jsonschema_lite`.
  Check `prompts.py` holds no gold text: `goldlib.text_sha1` of every literal against
  `MANIFEST.json`, and character-trigram Jaccard ≥ 0.8 with any gold question is an error.
  Write a table: item | severity | problem | evidence | fix. Add `"findings": []`."
- **code reviewer**: "Run every test bare and under `./venv/bin/python`. Run
  `evaluate.py --stage router --split dev --limit 5 --dry-run --out <tmp>`, then `link` and
  `score` on its output. Check the metric keys against the contract and `score_intake.py`,
  per-item appends, lazy imports (a stage 1–2 run imports neither torch nor the client: check
  `sys.modules`), the index-hash check and the C16 grep. Table as above."

Wave 4 (**error analyst**, report only): "From `E/router-r*/`, `E/link-r*/` and `E/link-gold-dev/`,
classify every dev failure: wrong intent (confusion pair), missed or extra surface, surface not
in question, wrong constraint, invalid JSON, linker miss by stage, wrong link, false or missed
clarification. Give counts and three ids per class; `E/test/` counts only. Recommend one fix
per class: a linker rule (this skill, `linker-only`), the name index (`/llm-embedding-index`),
the prompt or model (`/llm-model-bakeoff`), or format (`/llm-finetune`; never facts). Write `E/ANALYSIS.md`."

## Serial Compute

**Probe first (C20.1).** Run `python3 local-llm/tools/compute_lock.py probe` and record available
GB, pressure and swap. Stop and say what holds memory if pressure is critical or available <
`<p_i>` + 2.5, the router job's need plus headroom (for `linker-only`, < 3). Before each G job,
probe again. Submit only if available ≥ its `--need-gb` + 2, else record `not run: memory
(available X GB)`; `ollama ps` must list no model. Before the first job, run the dry runs bare
(each well under 1 GB):
`python3 local-llm/intake/evaluate.py --stage router --split dev --limit 5 --dry-run --out "$TMPDIR/intake-dry"`,
then the same with `--stage link` and `--stage score`. Scoring always runs bare (stdlib, < 1 GB):
`python3 local-llm/intake/evaluate.py --stage score --split <split> --out <dir>` after every job.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| intake-router-r`<m>` (dev) | g | `python3 local-llm/tools/compute_lock.py run --name intake-router-r<m> --class g --need-gb <p_i + 0.5> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/intake/evaluate.py --stage router --split dev --out local-llm/data/eval/<date>-intake-build/router-r<m>` | 2–15 min | Rules below |
| intake-calibrate (stage 3 only) | g | `python3 local-llm/tools/compute_lock.py run --name intake-calibrate --class g --need-gb <p_e + 0.5> --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/intake/linker.py --calibrate --gold local-llm/eval/gold/retrieval/queries.jsonl --split dev --out local-llm/data/eval/<date>-intake-build/calibrate` | 2–10 min | Rules below |
| intake-link-r`<n>` (stages 1–2) | c | `python3 local-llm/tools/compute_lock.py run --name intake-link-r<n> --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/intake/evaluate.py --stage link --no-embedding --router-out local-llm/data/eval/<date>-intake-build/router-r<m>/router.jsonl --split dev --out local-llm/data/eval/<date>-intake-build/link-r<n>` | < 2 min | Rules below |
| intake-link-r`<n>` (stage 3 on) | g | `python3 local-llm/tools/compute_lock.py run --name intake-link-r<n> --class g --need-gb <p_e + 0.5> --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 HF_HUB_OFFLINE=1 OMP_NUM_THREADS=4 TOKENIZERS_PARALLELISM=false ./venv/bin/python local-llm/intake/evaluate.py --stage link --router-out local-llm/data/eval/<date>-intake-build/router-r<m>/router.jsonl --split dev --out local-llm/data/eval/<date>-intake-build/link-r<n>` | 2–10 min | Rules below |
| intake-link-gold-dev | c | `python3 local-llm/tools/compute_lock.py run --name intake-link-gold-dev --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 OMP_NUM_THREADS=4 ./venv/bin/python local-llm/intake/evaluate.py --stage link-gold --split dev --out local-llm/data/eval/<date>-intake-build/link-gold-dev` | < 2 min | Rules below |
| intake-router-test (once) | g | `python3 local-llm/tools/compute_lock.py run --name intake-router-test --class g --need-gb <max(p_i, router-r1 peak) + 0.5> --timeout 1800 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 ./venv/bin/python local-llm/intake/evaluate.py --stage router --split test --out local-llm/data/eval/<date>-intake-build/test` | 2–15 min | Rules below |
| intake-link-test, intake-link-gold-test (once each) | c or g | the matching link row (stage 3 on or off, as frozen), with `--name intake-link-test` / `intake-link-gold-test`, `--split test`, and `--out …/test` / `--out …/link-gold-test`; link reads the default `--router-out` `<out>/router.jsonl` | as above | Rules below |

**Order.** (1) `router-r1`, scored; then `ollama ps` empty. Link rounds re-link the newest
`router-r<m>/router.jsonl`, so linker work never reloads the model (C2, C20.3). (2) **Port check:**
at temperature 0, `router-r1` intent accuracy is within one item of registry
`intake.dev_metrics` (the model card's dev metrics for `ospf-intake:*`; skipped when
`provisional`). A larger gap is a port defect: router author fixes, then one `router-r2`. No
other router dev job: the bake-off chose the prompt. (3) `intake-calibrate` (stage 3 only); copy
`tau` into `linker_config.json` yourself (C5). (4) At most three link rounds, each after a
linker-author fix for dev failures, with `intake-link-gold-dev` re-run; stop when dev seed F1
stops improving. (5) Set `frozen`, then the three test jobs once each. Never tune after them.

**Refusal and kill (C20.2).** Never re-submit unchanged, never run bare.
- **75:** record `not run: gate refused (available X GB)`, stop the queue, say what holds
  memory. For the router, the user may choose `--fallback keyword` (bare, no model) for a
  plan-only check. It is reported as the baseline, never as Phase C.
- **99 footprint:** the registry peak is stale. Record it and stop; next is `/llm-model-bakeoff`
  (or `/llm-embedding-index` for the encoder). A 1 GB link job killed this way is a streaming
  bug: send it to the linker author; do not raise `--need-gb`.
- **99 timeout:** one `--resume` re-run sized from `local-llm/data/runtime/calls.jsonl` latency
  (router) or the logged `duration_s` and items done (link), or report.
- **99 swap, pressure or low memory:** stop all gated work and report.

**Between jobs and at the end (C20.3, C20.9).**

```bash
ollama ps                                             # expect: no model listed; else ollama stop <tag> once, then stop the queue if still loaded
python3 local-llm/tools/compute_lock.py status        # expect: free
pgrep -fl 'local-llm/'                                # expect: nothing
python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason') or r.get('refused_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('intake-')]"
```

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/intake/tests -v            # bare: rapidfuzz tests skip with a reason
./venv/bin/python -m unittest discover -s local-llm/intake/tests -v  # venv: skips only for an absent bake-off original
python3 -c "import json;m=json.load(open('local-llm/data/eval/<date>-intake-build/test/metrics.json'));print('intent',m['intent_accuracy'],'baseline',m['baseline']['intent_accuracy'],'seeds P/R',m['seeds']['precision'],m['seeds']['recall'],'clarify P/R',m['clarification']['precision'],m['clarification']['recall'])"
python3 -c "import json;g=json.load(open('local-llm/data/eval/<date>-intake-build/link-gold-test/link_gold.json'));print('gold-rule differences',len(g['gold_rule']['differences']))"
```

**Exit criterion (Phase C).** Plan §10: "≥ 90% intent accuracy on gold set". Plan §9: entity
linking precision/recall, baseline "Keyword rules from `QUERY_PATTERNS`". Made exact as
`/llm-eval` does: on the **test split only**, `intent_accuracy` ≥ 0.90 **and** above
`baseline.intent_accuracy`. Seed and clarification P/R are reported; dev numbers go in their
own column. The builder's own gates:
- **Gold rule:** zero unexplained `gold_rule.differences` in `link-gold-test` and
  `link-gold-dev`. Each difference has a cause in `CARD.md` (a name-index join, a normalisation
  case, a gold slip). Gold slips are raised with `/llm-gold-sets`; no gold item is edited here.
- No `attacks.jsonl` line is `error` after Wave 3, unless it is listed as a known limit with a
  reason.
- No `Drug/CHEMBL4297088` from "chlorhexidine", no curcumene from "curcumin", and no `IL16`
  from "IL6" in any dev or test plan.
- JSON validity after repair is reported. An invalid item already counts as a wrong intent.

**When it fails:** ship the slice anyway; schemas, linker, baseline and evaluator need no model,
and the pipeline can bind them. Set Phase C to `in progress` with the numbers and name the next
step from `ANALYSIS.md`: intent misses the bake-off's dev figures already showed →
`/llm-distill-dataset` → `/llm-finetune` (format, never facts); a dev-to-test drop → report a
generalisation gap; linker misses → this skill with `linker-only`, or `/llm-embedding-index` for
paraphrases. Never loosen a gate, tune on test or edit gold.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/intake/   # expect nothing
```

Every gated job runs with remote keys unset and remote hosts unreachable (C16); the client
bypasses proxies only for loopback, and `HF_HUB_OFFLINE=1` stops the encoder fetching. Successful
`intake-router-test` and `intake-link-test` jobs are the proof, recorded in the ledger.

## Outputs

- `local-llm/intake/` (creates): `CONTRACT.md`, `schemas.py`, `prompts.py`, `router.py`,
  `linker.py`, `linker_config.json`, `baseline_rules.py`, `evaluate.py`, `tests/` (with
  `fixtures/`), `LINKER_REVIEW.md`, `ROUTER_REVIEW.md`, `REVIEW.md`, `CARD.md`. The card holds the
  model tag and digest, `num_ctx`, `PORTED_FROM` and port check, the frozen `linker_config`, dev
  and test metrics beside the baseline, per-stage link counts, gold-rule differences, each job's
  peak GB, and known limits: "neem" and "giloe" need stage 3 (BSI says "Nim", and its *Tinospora*
  misses the graph's spelling); common words that are gene symbols.
- `local-llm/data/eval/<date>-intake-build/` (creates): `router-r<m>/`, `calibrate/`, `link-r<n>/`,
  `link-gold-dev/`, `test/`, `link-gold-test/`, `ANALYSIS.md`. Suggest git-ignoring
  `local-llm/data/eval/`.
- Ledger (C12): if `build-status.md` is missing, create it with the C12 table. Set Phase C to
  `done` only if the exit passed, with evidence `E/test/metrics.json` and the numbers; else
  `in progress`. Append `### <date> — llm-intake-builder`: intent accuracy against the baseline,
  seed P/R, the largest peak GB, every refusal or kill, and the local-only result.
- Tell the user: the test table against the baseline; linker P/R by stage; the attacks closed and
  limits left; whether Phase C passed, on which model; next, `/llm-eval` to confirm C, then
  `/llm-pipeline-builder` (route and link bind as separate stages); the files ready to stage (C19).

## Guardrails

- The model extracts surfaces; code assigns node keys, none reaching the model or invented (plan §3, C1, C2).
- Select on dev, test once; no gold text in a prompt or rule; never edit gold (C17, C18). Never
  read `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files.
- One model at a time through the gate with `--need-gb` and `--timeout`; Ollama jobs add
  `--also-measure ollama` and `--on-exit "ollama stop <tag>"`. Never an encoder and a language
  model together; `num_ctx` on every call. Refusal or kill: reduce or report, never a retry loop
  or a bare run. Nothing loaded at the end (C20).
- Leave `config/models.json` to bake-off and fine-tune; define no class another slice owns.
  Agents load no model and start no server (C20.8). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — `full` (default), `linker-only` (rebuild and re-test the linker and re-link stored router output, no language-model job), `port` (re-port the prompt after a new registry entry, then router dev and test), or `dev` (stop before the test jobs):
