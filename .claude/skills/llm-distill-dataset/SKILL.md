---
name: llm-distill-dataset
description: Turn the knowledge graph and archived remote-LLM reports into leakage-checked, entity-split training datasets for the local intake and synthesis models (teacher → student)
when_to_use: When llm-model-bakeoff shows prompting alone misses an exit criterion and llm-finetune needs data, or to refresh the datasets after the gold sets or project data change
allowed-tools: Bash Read Edit Write Agent SendMessage
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md` — C1, C2, C5, C6, C8–C10, C12, C17, C20 matter most here
4. `local-llm/local-ai-network-plan.md` §2 (data contracts), §3 (Tier 1 and entity linking), §6 (Tier 4 inputs and closed-world rule)
5. `local-llm/eval/gold/CONTRACT.md`, `goldlib.py` and `MANIFEST.json` (written by `llm-gold-sets`)
6. `docs/todos/2026-07-27-local-llm-todo.md` — "RAG, not fine-tuning": datasets teach format and register, never facts
7. `src/holdout/README.md`, and `local-llm/docs/build-status.md` if it exists

## Role

You are the **distillation-dataset orchestrator**. You freeze the record format and the
split helper (Wave 0), launch the builders and the validator and split authors (Wave 1),
then the paraphrase teacher (Wave 2), run validation and splitting through the compute
gate (Wave 3), and have the result reviewed by agents that built none of it (Wave 4). The
result feeds `llm-finetune`.

| Task | Input → target | Student |
|---|---|---|
| `intake_router` | question (+ previous plan) → `RouterOutput` JSON | Tier 1 SLM |
| `synthesis_style` | Tier 4 input (question, QueryPlan, evidence in `AnalysisResult` shape) → cited prose | Tier 4 LLM |
| `rubric_explain` | rubric excerpt + candidate fields **with scores already computed by code** → per-dimension explanation JSON | local expert narrative (`llm-expert-port`) |

You write no examples yourself. No agent does the analysis a local model will do (C1),
and no student learns to score (C2): `rubric_explain` scores come from code and are given
in the input; the student only explains them.

Run `DATE=$(date +%F)` once (or take a label from the user) and pass it as `--date` to
every script. With no argument, build all three tasks; if no
`local-llm/docs/decisions/*-model-selection-*.md` exists yet, say that no bake-off has
shown a gap, so the datasets are speculative.

## Preconditions

```bash
ls local-llm/eval/gold/MANIFEST.json local-llm/eval/gold/goldlib.py local-llm/eval/gold/CONTRACT.md   # else /llm-gold-sets
ls local-llm/data/graph/graph_node_index.csv data/processed/chembl_approved_drugs.csv \
   data/processed/drugbank_drug_targets.csv data/processed/ttd_drug_target_genes.csv \
   data/processed/disgenet__OM_biomarkers.csv data/processed/medicinal_plants_with_uses.csv \
   data/processed/pubchem_phytochem_target_interactions.csv \
   data/reports/disease-explorer/clostridioides-difficile/2026-08-17/agents/ \
   data/reports/drug-discovery-pipeline/2026-06-15/ \
   .claude/skills/candidate-ranker/SKILL.md .claude/skills/drug-repurposing-strategist/SKILL.md
python3 --version     # builders are stdlib-only; no venv, model or Neo4j is needed
```

## Parallel Agent Plan

`D` = `local-llm/data/datasets`; `<date>` = `$DATE`.

| Wave | Agent | Task | Owned files | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Probe; write the contract and `splitlib.py`; create `D/<task>/<date>/shards/` | `local-llm/distill/CONTRACT.md`, `local-llm/distill/splitlib.py` (creates) | A | gold sets |
| 1 | graph-templated | Templates × graph entities → `intake_router` | `local-llm/distill/build_graph_templated.py`, `D/intake_router/<date>/shards/graph_templated.jsonl` | A, then C | 0 |
| 1 | clarification | Unlinkable surfaces → `intake_router` targets that copy them verbatim | `local-llm/distill/build_clarification.py`, `D/intake_router/<date>/shards/clarification.jsonl` | A, then C | 0 |
| 1 | archived-report | Allowlisted report paragraphs → `synthesis_style` | `local-llm/distill/build_report_pairs.py`, `D/synthesis_style/<date>/shards/report_pairs.jsonl` | A, then C | 0 |
| 1 | rubric | Mechanical rubric dimensions → `rubric_explain` | `local-llm/distill/build_rubric_examples.py`, `D/rubric_explain/<date>/shards/rubric.jsonl` | A, then C | 0 |
| 1 | validator-author | Contract, dedupe, leakage, closed-world; `--recheck` | `local-llm/distill/validate_dataset.py`, `local-llm/distill/tests/test_validate.py` | A | 0 |
| 1 | split-author | Split, final files, card | `local-llm/distill/split.py`, `local-llm/distill/tests/test_split.py` | A | 0 |
| 2 | paraphrase-teacher | ≤ 300 paraphrases, ≤ 100 hard negatives of `graph_templated` train items | `D/intake_router/<date>/shards/teacher.jsonl` | A | 1 |
| 3 | orchestrator | Validate and split each task through the gate | `D/<task>/<date>/{validated,train,valid,test,drops}.jsonl`, `validation_report.json`, `dataset_card.json` | C | 2 |
| 4 | reviewer-intake | Judge `intake_router` | `D/intake_router/<date>/REVIEW.md` | A | 3 |
| 4 | reviewer-synthesis-rubric | Judge `synthesis_style` and `rubric_explain` | `D/synthesis_style/<date>/REVIEW.md`, `D/rubric_explain/<date>/REVIEW.md` | A | 3 |
| 4 | reviewer-leakage-code | Review `validate_dataset.py`, `split.py`, `splitlib.py`; try to slip a gold item through | `local-llm/distill/REVIEW.md` | A | 3 |

All files above are created by this skill. Wave 1 is six agents in one message. Fixes go
back to the owner by SendMessage; then Wave 3 re-runs for that task and the reviewer
re-checks the changed lines.

### Wave 0 contract (`local-llm/distill/CONTRACT.md`)

**Record** (shards and final files): `id` (`<task>-<builder>-NNNNNN`), `task`, `messages`
(`[{role, content}]`; system text fixed per task below; user content is the input as
compact JSON, or the question text for `intake_router`), `target_json` (parsed assistant
output, or null for prose), `entities` (`[{label, node_key, name}]`), `group_key`,
`provenance` (`data-derived` | `remote-authored`), `source` (`{builder, template_id |
file | parent_id}`); final files add `split`.

**`RouterOutput`** (the `intake_router` target): the gold QueryPlan without linking —
`intent`, `surfaces` (distinct seed surfaces in order of first mention, as written),
`constraints`, `analysis_task`, `is_follow_up`. The SLM never emits node keys (plan §3);
the deterministic linker does. Gold converts to it mechanically by the same rule.
`llm-intake-builder`'s `router.py` must emit this shape.

**System texts**: `intake_router` "Extract the intent, entity mentions and constraints of
the question as RouterOutput JSON. Copy entity mentions exactly as written."
`synthesis_style` "Write a cited answer using only the entities, numbers and PMIDs in the
input." `rubric_explain` "Explain each given score using only the cited fields."

**`splitlib.py`** (imports `goldlib` by path): `group_key(example)` = `"name/" +
goldlib.normalise(name)` of the first entity not in `goldlib.CONTEXT_KEYS` (so
`CHEMBL790` and `name:Chlorhexidine` share a group; salts are separate drugs); no such
entity → `"surface/" + normalise(first surface)` for `intake_router`, `"file/" + source
path` for report pairs, `"drug/" + node_key` for rubric. `split(group_key)` =
`goldlib.bucket(group_key, 10)`: 0 `test`, 1 `valid`, else `train`. No other code may
compute a split.

**Leakage rules** — the validator drops, and logs `{id, reason, source}` (never the
text) to `drops.jsonl`, an example when:
1. its user text's `goldlib.text_sha1` is in `MANIFEST.json` `items` or `retired`;
2. character-trigram Jaccard ≥ 0.8 with any gold `question` or `query` (read from the gold
   `.jsonl` files; compare in batches, never an all-pairs matrix, C20.6);
3. any entity's normalised name equals the name of a node in `test_split_keys`;
4. any entity is in a `held_out_entities` entry whose `applies_to` lists this task's name
   (today none: they apply to `rank` and `relevance`, which a later ranking dataset must
   honour);
5. `synthesis_style`: entity Jaccard ≥ 0.8 with a gold synthesis fixture's
   `allowed_entities`, or it names ≥ 3 candidates of any gold end-to-end `reference_top10`;
6. its source fails `goldlib.is_forbidden`, or is not on the allowlist.

Near-duplicates within a task (trigram Jaccard ≥ 0.9, compared only inside the same
`group_key` and intent) keep the first; a teacher paraphrase is never compared with its
own parent.

**Closed-world rule** (`synthesis_style`): every number and normalised PMID in the target
must be in the input; every sentence naming a candidate and a gene or protein must have
that pair as an evidence edge in the input; failing sentences are cut, and the example is
kept only if two or more sentences remain. Entity names outside the input cannot occur,
because the input is built from every index name found in the paragraph. Relational
claims beyond candidate–target pairs are not verified: say so in the card.

**Report allowlist** — the only report files any agent opens: C. difficile
`2026-08-17/agents/p1-*.md`, `agents/p2-*.md`, `agents/p2-literature.json`,
`agents/p2-repurposing.json`, `disease-model.md`, `round1-synthesis.md`; oral mucositis
`drug-discovery-pipeline/2026-06-15/2026-06-15_phase1_raw_transcripts.md` and
`…_phase2_raw_transcripts.md`. Excluded on purpose: every file holding a final ranking
(the end-to-end gold references: `p3-*`, `debate-*`, `round2-synthesis.md`,
`final-ranking.md`, `consensus-report*.md`, the phase-3 and debate transcripts), and the
whole diabetic-retinopathy run, a blinded benchmark whose directory holds held-out files.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-distill-dataset skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C2, C5, C9, C17,
C20); local-llm/local-ai-network-plan.md [PLAN SECTIONS]; local-llm/distill/CONTRACT.md,
splitlib.py and local-llm/eval/gold/goldlib.py (import by path; edit none).

Task: [TASK BLOCK]

You may edit only: [OWNED FILES]. Never open: data/holdout/, data/processed-blinded-*/,
any UNBLINDING file, any report file off the contract's allowlist, [GOLD RULE].
data/raw/ is read-only. No git, no installs, no servers.
Scripts are standard-library Python 3 with --date, --out and --seed 13, stream input
line by line, read CSVs keeping only needed columns, and write output incrementally. Run
each script through the gate, which records its peak (C4, C20):
python3 local-llm/tools/compute_lock.py run --name distill-[ROLE] --class c --need-gb 1 --timeout 900 -- python3 <script> --date [DATE]
Exit 75 or 99: make it leaner or report; never retry unchanged, never run bare.
Tag provenance honestly: generated from data or a template = data-derived; text you or
another model wrote = remote-authored.

Checks: python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": [],
 "counts": {"examples": 0, "by_provenance": {}}}
```

`[GOLD RULE]` for builders and the teacher: "local-llm/eval/gold/*/*.jsonl (you must not
see gold items, so you cannot paraphrase them)". The validator-author and reviewers may
read gold files but never copy their text into an output.

Task blocks (plan sections; extra checks):

- **graph-templated** (§2, §3; check: count per intent and template): 40–60 templates over
  all six intents and three constraints, plain and formal register, filled from node-index
  names, ChEMBL `synonyms` (`; `-separated; dedupe; drop codes such as `J01MA01`,
  `NSC-727071`, `HOE-280`), DrugBank and PubChem compound names, and BSI common names of
  the 13 graph plants. ≤ 150 per template, 3,000–6,000 in all, ~10 % follow-ups whose user
  content includes the previous RouterOutput. Targets come from the template, never by hand.
- **clarification** (§3): 300–500 examples whose surface has no exact or normalised name
  match: typos by a fixed edit rule, real names absent from the graph (Benzydamine and
  Curcumin today; confirm), vague mentions ("that mouthwash"). The target copies the
  surface verbatim; correcting it and the "Did you mean …?" reply are linker code.
- **archived-report** (§6): cut allowlisted paragraphs naming at least one index entity;
  build the input from **project data** for every index name found (rows from
  `data/processed/`, normalised PMIDs from DisGeNET and TTD) in the plan §6 shape: question
  "What is known about <entities> for <disease>?", a QueryPlan, evidence in
  `AnalysisResult` form. The C. difficile `p2-*.json` pair with their `.md` twins. Expect a
  few hundred pairs at most; report the closed-world pass rate. `remote-authored`.
- **rubric** (check: list of dimensions with the rubric line each threshold came from):
  read the rubric sections of `candidate-ranker` ("Scoring Rubric", "Disqualifying
  Criteria") and `drug-repurposing-strategist` ("Repurposing Feasibility Scoring").
  Implement only dimensions whose threshold the rubric **states** and a
  `chembl_approved_drugs.csv` column measures (e.g. "Molecular weight > 1000 Da" on
  `molecular_weight`); invent no threshold. List every other dimension as `not_computable`
  with the reason (for `llm-offload-audit`). Input: rubric lines + fields + the computed
  scores; target `[{dimension, score, cited_fields, sentence}]` with the sentence from a
  template. ≤ 1,000 examples. `data-derived`.
- **validator-author** (check: `python3 -m unittest local-llm/distill/tests/test_validate.py`):
  `validate_dataset.py --task <t> --date <d> [--batch 500] [--manifest <p>] [--gold-dir <p>]`
  reads every shard, applies the contract, the near-duplicate rule, leakage rules 1–6 and
  the closed-world rule, and writes `validated.jsonl`, `drops.jsonl` and
  `validation_report.json` (counts by reason, closed-world pass rate, manifest SHA-256,
  teacher count). `--recheck <file>…` applies rules 1–6 to final files and exits 1 on any
  hit. Tests must include a planted gold question, a planted retired item and a test-entity
  example, and show each is dropped.
- **split-author** (check: `python3 -m unittest local-llm/distill/tests/test_split.py`):
  `split.py --task <t> --date <d> [--dry-run]` reads only `validated.jsonl` and
  `validation_report.json`, splits with `splitlib`, writes `train/valid/test.jsonl` and
  `dataset_card.json` (sources with SHA-256, builder git revision, counts per split and
  provenance, the split rule, drops by reason, closed-world pass rate, teacher budget,
  `known_limits`), then calls `validate_dataset.py --recheck` on the three files and fails
  if it fails. `--dry-run` prints counts and writes nothing.
- **paraphrase-teacher** (Wave 2): from `graph_templated.jsonl`, take a seed-13 sample of
  examples whose `splitlib.split` is `train`; write **at most 300** paraphrases and **at
  most 100** hard negatives (a question that looks like one intent but is another, e.g.
  "is neem safe with cisplatin?" is `safety_check`). Each keeps its parent's `group_key`
  and `target_json` (corrected for a hard negative) and sets `source.parent_id`.
  `remote-authored`. Stop at the budget. Check: `wc -l` and a `splitlib` split count.

Reviewer template (Wave 4), same header with `[GOLD RULE]` empty, then:

```
You are an independent reviewer (C10) of [PATHS]; you built none of it. Draw a seed-13
sample of 50 lines per split. For each: is the target correct for the input; is every fact
in a prose target present in its input; is provenance right; could it be a gold item in
disguise (compare with local-llm/eval/gold/); does any group appear in two splits. Check
the card against the files. [Code reviewer: plant a gold question, a retired item and a
test-entity example in a temp copy and show the validator drops each.] Write [REVIEW PATH]
as a table: id | severity (error|warn) | problem | evidence | fix. Cite ids; never paste
gold text. Add "findings": [{"id": "", "severity": "", "fix": ""}] to your JSON.
```

## Serial Compute

**Probe first (C20.1)**: `python3 local-llm/tools/compute_lock.py probe`. If pressure is
critical or under 4 GB is available, stop and tell the user what holds memory.

Nothing here loads a model, so there is no G-class job. Builders run once each through
the gate (template above). Validation holds a whole task plus the gold files, so it is
class C too; the three may run together (the gate admits at most 3 C jobs); each split
follows its validation.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| validate-intake | c | `python3 local-llm/tools/compute_lock.py run --name distill-validate-intake --class c --need-gb 2 --timeout 1800 --admit-timeout 600 -- python3 local-llm/distill/validate_dataset.py --task intake_router --date <date>` | 2–6 min | 99 over its limit: one re-run with `--batch 200` and `--need-gb` = logged peak + 0.5. 75, or 99 for swap/pressure: report. Never retry unchanged |
| validate-synthesis | c | `python3 local-llm/tools/compute_lock.py run --name distill-validate-synthesis --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- python3 local-llm/distill/validate_dataset.py --task synthesis_style --date <date>` | < 2 min | Same |
| validate-rubric | c | `python3 local-llm/tools/compute_lock.py run --name distill-validate-rubric --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- python3 local-llm/distill/validate_dataset.py --task rubric_explain --date <date>` | < 2 min | Same |
| split-<task> | c | `python3 local-llm/tools/compute_lock.py run --name distill-split-<task> --class c --need-gb 1 --timeout 900 --admit-timeout 600 -- python3 local-llm/distill/split.py --task <task> --date <date>` | < 1 min | Report |

Later builds set `--need-gb` from the measured peaks, read by name:
`python3 -c "import json;[print(r['name'],r.get('peak_gb')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('distill-')]"`.

**Leave nothing behind (C20.9)**: `python3 local-llm/tools/compute_lock.py status` prints
`free`; `pgrep -fl 'local-llm/'` prints nothing. If Ollama is installed, `ollama ps` lists
nothing; a listed model is not this skill's, so report it and leave `ollama stop <model>`
to the user.

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/distill/tests -v
for t in intake_router synthesis_style rubric_explain; do
  d=local-llm/data/datasets/$t/$DATE
  wc -l $d/train.jsonl $d/valid.jsonl $d/test.jsonl
  python3 local-llm/tools/compute_lock.py run --name distill-recheck-$t --class c --need-gb 1 --timeout 900 -- python3 local-llm/distill/validate_dataset.py --task $t --date $DATE --recheck $d/train.jsonl $d/valid.jsonl $d/test.jsonl
  python3 -c "
import json,sys; d=sys.argv[1]
g=lambda s:{json.loads(l)['group_key'] for l in open(f'{d}/{s}.jsonl')}
print(d, 'train&test', len(g('train')&g('test')), 'train&valid', len(g('train')&g('valid')))" $d
done
```

**Exit criterion**: every task has `dataset_card.json`; `--recheck` exits 0 on every final
file (rules 1–6); zero group overlap between splits; every `synthesis_style` target
passed the closed-world rule; all three reviewers' `error` findings fixed and re-checked;
remote-authored examples under half of `intake_router` (`synthesis_style` is teacher prose
by nature, which its card states). Then delete `shards/` for each task: they hold the
dropped examples.

When it fails: a leak or contract error goes back to its owner (SendMessage) and that
task's Wave 3 re-runs; a closed-world pass rate under 20 % is reported, not padded.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/distill/   # expect nothing
python3 local-llm/tools/compute_lock.py run --name distill-offline-proof --class c --need-gb 1 --timeout 600 -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 python3 local-llm/distill/split.py --task rubric_explain --date <date> --dry-run
```

Teacher examples were written remotely once, at build time, and are tagged; rebuilding
the data-derived share needs no remote call.

## Outputs

- `local-llm/distill/` (creates): `CONTRACT.md`, `splitlib.py`, four builders,
  `validate_dataset.py`, `split.py`, `tests/`, `REVIEW.md`.
- `local-llm/data/datasets/<task>/<date>/` (creates) for the three tasks: `train.jsonl`,
  `valid.jsonl`, `test.jsonl`, `validated.jsonl`, `drops.jsonl`,
  `validation_report.json`, `dataset_card.json`, `REVIEW.md`.
- Ledger (C12): append `### <date> — llm-distill-dataset` to
  `local-llm/docs/build-status.md` (create it with the C12 phase table if missing): counts
  per task and split, provenance mix, drops by reason, closed-world pass rate, largest
  gated peak, any refusal or kill.
- Tell the user: the counts; remote-authored share and teacher budget used; the
  `not_computable` rubric dimensions; that `local-llm/data/datasets/` is not git-ignored,
  so they should decide whether to commit datasets; the files ready to stage (C19). Next:
  `/llm-finetune`.

## Guardrails

- **Gold never trains anything**: rules 1–6 run at validation and again on the final
  files; builders never open gold; `MANIFEST.json` is read, never edited.
- Splits come only from `splitlib`, by entity group, never by row (C17).
- Facts come from the graph at run time, not from weights: no target states a fact absent
  from its own input. No student is trained to score (C2).
- Teacher output is budgeted (≤ 300 paraphrases, ≤ 100 hard negatives per build) and
  tagged. Only allowlisted report files; nothing from the diabetic-retinopathy run,
  `data/holdout/`, `data/processed-blinded-*/` or `UNBLINDING*` files (C17).
- Every script runs through the gate with `--need-gb` and `--timeout`; a refusal means
  reduce or report (C20). No model, no install. Skills do not commit (C19).

Use the text that follows this command as the scope of this build — which tasks to build, a date label, or caps on example counts:
