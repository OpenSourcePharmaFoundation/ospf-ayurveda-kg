# Skills index: the `llm-*` skills

_Created 2026-12-07 · source: `docs/todos/todo-local-llm-skills.md` and the skills' own
`SKILL.md` files_

Sixteen Claude Code skills, `.claude/skills/llm-*/SKILL.md`, build the local AI network in
[`local-ai-network-plan.md`](../local-ai-network-plan.md). Each one is an orchestrator: it
launches agents in parallel to write code, data and reviews, and runs every memory-heavy job
one at a time through the compute gate (`local-llm/tools/compute_lock.py`). The rules they all
follow are in [`agent-build-conventions.md`](agent-build-conventions.md) (C1–C20). Progress is
recorded in `local-llm/docs/build-status.md`, which `/llm-readiness` creates.

Fifteen skills exist. `llm-analysis-builder` is not built, so roadmap phases D and H have no
builder and are blocked. `/llm-build` reports them as `BLOCKED — no builder skill`.

## The skills

"Agents" is the largest wave (never more than six, C3) and the total over all waves. A G-class job
loads a model (language model, encoder or GNN) and runs alone through the gate. "Depends on" gives
the hard needs from each skill's Preconditions, with soft needs in brackets.

| Skill | What it builds | Phase | Agents (largest / total) | G-class jobs | Depends on | Typical invocation |
|---|---|---|---|---|---|---|
| `llm-readiness` | Dated readiness snapshot (hardware, memory verdict, venv, data, graph, phase deliverables); creates and refreshes the status ledger | all (reports) | 6 / 6 | none | — | `/llm-readiness` · `/llm-readiness memory only` |
| `llm-offload-audit` | `local-llm/docs/offload-backlog.md`: every remote-LLM task on the C2 ladder, ranked, plus a "keep remote" list | — (feeds expert-port, eval scorecard) | 6 / 9 | none | — | `/llm-offload-audit` |
| `llm-runtime-setup` | Ollama configured for one model and a short keep-alive; `./venv`; `local-llm/runtime/client.py`; provisional `intake`/`synthesis` registry entries with measured peaks | enables C, E | 3 / 6 | `rt-smoke-intake-<slug>`, `rt-smoke-synthesis-<slug>` (only if projected to fit) | readiness snapshot; user's yes for installs | `/llm-runtime-setup` · `client only` · `re-prove` |
| `llm-gold-sets` | Gold sets per tier, keyword-router baseline, `MANIFEST.json` | evaluation for B–E and end-to-end | 6 / 10 | none (class C builders, 1 GB) | — | `/llm-gold-sets` · `refresh` |
| `llm-distill-dataset` | Leakage-checked, entity-split training sets: `intake_router`, `synthesis_style`, `rubric_explain` | feeds finetune (C, E) | 6 / 10 | none (class C validation) | gold-sets (`/llm-build` runs it only after a bake-off `meets_exit: false`; the skill alone just warns the data is speculative) | `/llm-distill-dataset intake_router` |
| `llm-embedding-index` | Node name index, chosen sentence encoder, `search.py`, `embedding` registry entry | C (linker stages 1 and 3) | 5 / 7 | `embed-encode-<slug>`, `embed-eval-dev-<slug>`, `embed-cascade-dev`, `embed-test-final`, `embed-offline-proof` | gold-sets; venv packages (yes) | `/llm-embedding-index` · `index only` |
| `llm-model-bakeoff` | Model, prompt and decoding choice per role, by measurement; decision records with `meets_exit` | C, E (model) | 6 / 10–11 | `bakeoff-intake-<slug>`, `bakeoff-synthesis-<slug>`, `bakeoff-<role>-test` | gold-sets, runtime-setup | `/llm-model-bakeoff intake` |
| `llm-finetune` | LoRA adapter for format or register, exported to Ollama, registered only if it wins | C, E (format) | 5 / 9 | `ft-train-<role>-c0…c3`, `ft-dev-*`, `ft-export-*`, `ft-ollama-dev-*`, `ft-test-*` | bake-off `meets_exit: false`; distill dataset; MLX-LM (yes) | `/llm-finetune intake` |
| `llm-eval` | Each built phase's exit result in the ledger; end-to-end comparison; regressions; triage | A–H exits, end-to-end | 6 / 13 | `eval-t1-router`, `eval-t1-link`, `eval-t2-G`, `eval-t4-generate`, `eval-e2e` | gold-sets; registry; ≥ 1 built tier; venv | `/llm-eval` · `/llm-eval phase B` |
| `llm-intake-builder` | `local-llm/intake/`: router (small model → `RouterOutput`) and deterministic three-stage linker → `QueryPlan` | C | 5 / 9 | `intake-router-r<m>`, `intake-calibrate`, `intake-link-r<n>` (stage 3), `intake-router-test`, `intake-link-test` | gold-sets, runtime-setup, name index (bake-off, embedding entry) | `/llm-intake-builder` · `linker-only` |
| `llm-subgraph-builder` | `local-llm/subgraph/`: per-intent expansion, PPR, pruning rules with traces; GNN relevance head and explainer | B, G | 5 / 8 (B), 13 (B+G) | `subgraph-relevance-c0…c2`, `subgraph-g-eval`, `subgraph-g-explain` (G scope only) | gold-sets; venv (G: B and D done) | `/llm-subgraph-builder classical` |
| `llm-analysis-builder` | **not built** | — | — | — | — | — |
| `llm-synthesis-builder` | `local-llm/synthesis/`: section-by-section cited prose and the closed-world verifier | E | 6 / 10 | `synth-dev-r<n>`, `synth-redteam-r<n>`, `synth-final`, `synth-bio-<slug>` (optional) | gold-sets, runtime-setup `synthesis` entry (bake-off) | `/llm-synthesis-builder` · `verify-only` |
| `llm-pipeline-builder` | `local-llm/pipeline/`: `answer()`, session store, re-entry, stubs, self-gating CLI, localhost API | F, I | 6 / 9 | `pipe-e2e` (needs C, D, E done) | — (stub mode); real tiers when built | `/llm-pipeline-builder stub` · `full` · `api` |
| `llm-expert-port` | `local-llm/experts/<name>/`: expert skills as local calculators plus a verified narrative; parity reports; routing proposal | — (backlog rows) | 6 / 12 | `expert-narrative-small`, `expert-narrative-synth` | offload-audit (synthesis-builder, runtime-setup for narratives) | `/llm-expert-port top 5` |
| `llm-build` | Nothing of its own: runs the other skills' waves and gated jobs together, or writes a chain file | all | 6 per wave | the launched skills' jobs, one queue | readiness snapshot | `/llm-build status` · `next` · `phase C` · `all` |

## Dependency graph

Taken from the skills' Preconditions (`→` = must come first; `⇢` = better first, not required):

```
llm-readiness ─────────────→ llm-runtime-setup            (cheap; run first on any fresh checkout)
llm-gold-sets ─────────────→ llm-embedding-index, llm-subgraph-builder (B), llm-model-bakeoff,
                             llm-distill-dataset, llm-intake-builder, llm-synthesis-builder, llm-eval
llm-runtime-setup ─────────→ llm-model-bakeoff, llm-intake-builder, llm-synthesis-builder,
                             llm-eval (registry);  ⇢ llm-expert-port (narratives)
llm-embedding-index ───────→ llm-intake-builder (name index; stage 3 only with an `embedding` entry)
llm-model-bakeoff ─────────⇢ llm-intake-builder, llm-synthesis-builder
   └─ meets_exit: false ───→ llm-distill-dataset ─→ llm-finetune ─⇢ that role's builder
llm-offload-audit ─────────→ llm-expert-port
llm-synthesis-builder ─────⇢ llm-expert-port (verify.py for narratives)
llm-pipeline-builder ──────  stub mode any time; ⇢ after the tier builders, so it binds real tiers
any built tier + registry ─→ llm-eval

Blocked today (no builder skill for Phase D):
  Phase D, Phase H ─────────── BLOCKED — no builder skill
  Phase G  (subgraph relevance) needs B and D done ──→ blocked
  pipe-e2e, Phase F "done"      need C, D and E done ──→ F stays "in progress" (re-entry proven on stubs)
  Phase J  (expert review)      needs E and F ─────────→ blocked
  llm-eval phases D, H, G and end-to-end ──────────────→ not run
```

Where this differs from the plan doc's original graph:
- `llm-embedding-index` needs no runtime: it loads no Ollama model.
- Subgraph Phase B needs the gold sets.
- Synthesis (E) builds on the gold fixtures and does not wait for D.
- The pipeline's stub mode needs nothing.
- Fine-tuning needs a `meets_exit: false`, not just a bake-off.

Skills that may run together, and the reasons, are in `/llm-build`'s "Which skills may share a round"
table.

## Where to start on a fresh checkout

1. **`/llm-build status`**: read-only. It lists which skills exist, shows the phase table with D and
   H blocked, and names the next round. (Or `/llm-readiness` directly.)
2. **`/llm-build next`**: with no readiness snapshot, it runs `/llm-readiness` (six read-only probes;
   it writes the snapshot and creates `build-status.md`).
3. **`/llm-build next`** again: round 1 is `llm-gold-sets`, `llm-offload-audit` and
   `llm-runtime-setup`. It asks before installing Ollama, the venv or any model, and states sizes.
4. Further `/llm-build next` rounds follow, typically:
   - embedding index, subgraph Phase B and the bake-off
   - the intake and synthesis builders, after distill and fine-tune if the bake-off missed an exit
   - the pipeline and expert ports
   - `llm-eval` on the built phases.
5. For a long unattended run, use `/llm-build all chain`. It writes
   `docs/prompts/llm-build-<date>-prompt.md` for `claude-chain … --stop-on-fail`, after asking every
   install question up front. It does not launch it.

Running the skills one by one works too, in the order of the graph above. Every skill checks its own
Preconditions and names the skill to run if one is missing. No skill commits: each ends by listing
the files ready to stage (C19).

**Memory.** The machine has 24 GB, but much of it is often in use. Every skill probes first,
declares each heavy job's size to the gate, climbs model sizes smallest first, unloads after each
job, and stops or reports when the gate refuses. It never retries in a loop (C20). Check the current
headroom at any time with `python3 local-llm/tools/compute_lock.py probe`.
