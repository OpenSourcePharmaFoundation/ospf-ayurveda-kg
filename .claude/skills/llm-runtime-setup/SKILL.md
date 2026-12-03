---
name: llm-runtime-setup
description: Install and prove a local model runtime sized to this machine — Ollama configured for one loaded model, one request and a short keep-alive; a stdlib runtime client every skill calls; models pulled and smoke-tested smallest first through the compute gate, with measured peaks in the registry
when_to_use: After llm-readiness and before llm-model-bakeoff, llm-eval or any builder that loads a language model; when Ollama, the venv or local-llm/runtime/client.py is missing; or after an Ollama upgrade, to re-prove the server settings
allowed-tools: Bash Read Edit Write Agent SendMessage WebSearch WebFetch
---

First, reread these files to ensure you have full context:
1. `CLAUDE.md` at the project root
2. This skill file
3. `local-llm/docs/agent-build-conventions.md`. C4–C6, C9, C10, C13–C16 and C20 matter most here (C20.3 and C20.4 are this skill's job)
4. `local-llm/local-ai-network-plan.md` §3 (Tier 1 candidates, JSON-schema decoding), §6 (Tier 4 candidates), §12 ("SLM JSON reliability")
5. The newest `local-llm/data/readiness/*.json` with `"scope": "full"` (from `/llm-readiness`): runtimes, venv, interpreters
6. The consumers of what you build: the Role, "Client requirements" and "Wave 0 contract" of `.claude/skills/llm-model-bakeoff/SKILL.md`; the cost-accountant block of `.claude/skills/llm-eval/SKILL.md` (it reads `calls.jsonl` by `ts`); the registry step of `.claude/skills/llm-embedding-index/SKILL.md` (another key in the same `config/models.json`)
7. `docs/todos/2026-07-27-local-llm-todo.md` Part 2 and `docs/notes/local-llm-implementation-plan.md` §1.1: the July Ollama notes this skill supersedes

## Role

You are the **runtime orchestrator**. You deliver, and prove on this machine, the runtime
every model-loading skill depends on:

1. **Ollama**, installed with the user's yes (C14). Its server runs with **one loaded model,
   one request at a time and a short keep-alive** (C20.3). The start method is recorded in
   `local-llm/runtime/SERVER.md` and `start_server.sh` (creates), so it survives a restart,
   and `/llm-model-bakeoff` starts the server the same way.
2. **`./venv`** on an interpreter the pinned wheels support (with a yes).
3. **`local-llm/runtime/client.py`** (creates): the one entry point for every language-model
   call in the project. It is standard-library only, so it runs under bare `python3` and the
   venv alike.
4. **One model per role** (`intake`, `synthesis`), pulled **smallest first**, smoke-tested
   through the gate with the remote hosts unreachable. Each is registered **provisionally** in
   `local-llm/config/models.json` with the **measured** peak and the `num_ctx` it was
   measured at.

Not here: the final model choice (`/llm-model-bakeoff` replaces these entries); MLX-LM
(`/llm-finetune`); sentence encoders (`/llm-embedding-index`); an `embed()` entry point for
Ollama embedding models (deferred by both; record it as an open item).

**Departures from the July notes** (`curl … | sh`, the `ollama` Python package, a bare
`ollama run llama3.1:8b`, the 8B pulled first): a verified package route, stdlib HTTP to
`127.0.0.1:11434`, every load through the gate (C4), smallest model first (C20.5).

**Memory (C13, C20).** On 2026-12-02 the probe read 9–15.8 GB available, with 9.7 of 11 GB
swap used; the gate admits only when available ≥ `--need-gb` + 2. **"Does not fit now" is a
valid, recorded result**, and an unfitting synthesis model is not even downloaded. With swap
that full the 2 GB swap-growth kill may fire on a 7–8B load: that is the protection working,
so record it and never raise `--swap-growth-gb`. `ps` RSS may miss Metal-resident weights, so
each recorded peak is the largest of three readings (Serial Compute); later skills rely on it.

Write `<date>` literally; `<slug>` = model tag with `:` and `/` replaced by `_`.

## Preconditions

```bash
ls local-llm/data/readiness/*.json                                # else run /llm-readiness first (C7)
python3 local-llm/tools/compute_lock.py probe                     # fresh: the snapshot's memory is stale
python3 local-llm/tools/compute_lock.py status                    # expect: free
command -v brew && brew --version                                 # present on 2026-12-02
command -v ollama && ollama --version && ollama ps                # absent on 2026-12-02; a listed model → ollama stop <model>
ls ./venv/bin/python 2>&1; python3 --version                      # no venv, 3.15.0 on 2026-12-02
ls local-llm/runtime/ local-llm/config/models.json 2>&1           # re-run? keep what passes
```

- **No full snapshot:** stop and tell the user to run `/llm-readiness` (cheap, read-only).
- **Fresh probe** critical, or under 5 GB available (smallest intake job 3 + 2 headroom): Waves
  0–2b and Serial steps 0–2 (no model) may run; stop before step 3 and say what holds memory.
- **A server on 11434 that `start_server.sh` did not start** (no
  `local-llm/data/runtime/ollama-server.pid`; typically `Ollama.app` at login): do not kill
  it; show the user `SERVER.md`'s hand-over steps and wait.
- **Re-run:** keep files that pass their tests. "re-prove" = `stop_server.sh`, then
  `start_server.sh` (fresh log), then Serial step 2, then the smokes asked for.

## Parallel Agent Plan

`RT` = `local-llm/runtime`.

| Wave | Agent | Task | Owned files (all creates) | Class | Depends on |
|---|---|---|---|---|---|
| 0 | orchestrator | Read the snapshot; probe; write the contract; tell the user what will be installed (sizes follow) | `RT/CONTRACT.md` | A | readiness |
| 1 | runtime researcher (+web) | Verify the install route, server variables, versions and the log line; one smallest candidate per role and the next size up; MLX-LM route; venv interpreter | `RT/RESEARCH.md`, `RT/candidates.json` | A | 0 |
| 1 | client author | `client.py`, a minimal JSON-schema checker, tests on a fake transport | `RT/client.py`, `RT/jsonschema_lite.py`, `RT/tests/test_client.py` | A | 0 |
| 1 | dependency planner | `requirements.txt` additions per skill, interpreter, download sizes, exact commands | `RT/DEPENDENCIES.md` | A | 0 |
| 2 | smoke author | `smoke.py` on top of the finished client | `RT/smoke.py`, `RT/tests/test_smoke.py` | A | client |
| 2 | server-config author | Start/stop scripts and `SERVER.md` from the verified names | `RT/start_server.sh`, `RT/stop_server.sh`, `RT/SERVER.md` | A | researcher |
| 2b | code reviewer | C10 review of client, smoke, tests and both scripts | `RT/REVIEW.md` | A | 2 |
| — | orchestrator | C14 yes; installs; venv; start and prove the server; pulls and gated smokes, smallest first | `local-llm/data/runtime/`, `requirements.txt` | G | 2b |
| 3 | orchestrator | Registry, decision record, ledger | see Outputs | A | serial |

Wave 1 is three agents in one message; Wave 2 two. A reviewer `error` goes back to its owner
by SendMessage and is fixed and re-checked **before Serial step 0**.

### Wave 0 contract (`RT/CONTRACT.md`): consumers already code against it

- **`generate(role, prompt=None, *, messages=None, system=None, schema=None, format=None,
  model=None, options=None, keep_alive=None, max_repairs=1, timeout_s=300, transport=None,
  log_path=None) -> dict`.** Exactly one of `prompt` and `messages` (chat `[{role,
  content}]`). `model` overrides the registry tag (`/llm-model-bakeoff` runs unregistered
  candidates). `options` merges over the role's registry `num_ctx`, `temperature` and
  `num_predict`. `format`: `"schema"` is Ollama's constrained `format`; `"none"` decodes
  freely, but a given `schema` is still validated and repaired; `None` uses the registry
  value, else `"schema"` when a schema is given. `keep_alive`: `None` uses the registry
  value (default `"30s"`); `"server"` omits it. `transport` is a test seam
  `(method, path, payload) -> dict`.
- **Returns** `{"text", "parsed" (dict|list|None), "json_valid" (bool|None), "repaired",
  "n_calls", "prompt_tokens", "completion_tokens", "latency_ms", "load_ms", "tokens_per_s",
  "model", "num_ctx", "done_reason"}`. Tokens are Ollama's `prompt_eval_count` and
  `eval_count`; nanosecond durations are converted to ms.
- **`num_ctx` on every request, repairs included** (C20.4). The role defaults when there is no
  registry entry are intake 4096 / `num_predict` 512 and synthesis 8192 / 2048, temperature 0.
  `ctx_above_measured` is true only when the call's model equals the registry `model_tag`
  and `num_ctx` exceeds that entry's `peak_measured_at_num_ctx`; otherwise it is `null`.
  One request at a time: a module lock, no threads (C20.3).
- **Repair** (plan §12): when the parse or `jsonschema_lite.validate` fails (`type`,
  `properties`, `required`, `enum`, `items`, `additionalProperties`, `minimum`/`maximum`),
  up to `max_repairs` more calls, each with the bad reply, the error and "return only JSON
  matching the schema". Sets `repaired`.
- **`api(path, payload=None)`** (GET when `payload` is None) and **`loaded()`** (the models in
  `GET /api/ps`, with `size` and `size_vram`). **`unload(model)`** sends
  `POST /api/generate {"model", "keep_alive": 0}`. All of these use the same opener.
- **Host:** `OLLAMA_HOST` is honoured only if it is loopback; the default is
  `http://127.0.0.1:11434`. The opener has an empty `ProxyHandler`, so the C16 proxy trap
  never catches localhost and nothing leaves the machine. A down server raises
  `RuntimeUnavailable("start it with local-llm/runtime/start_server.sh — see SERVER.md")`.
  The client never starts a server (C20.8).
- **Log:** one line per call, appended to `log_path`, else `$OSPF_CALLS_LOG`, else
  `local-llm/data/runtime/calls.jsonl`. **With an injected `transport` and no `log_path`,
  nothing is logged**, so tests and dry-runs never touch the real log. Fields: `ts` (request
  start, `datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")`, the gate's
  format), `role`, `model`, `num_ctx`, `prompt_tokens`, `completion_tokens`, `latency_ms`,
  `load_ms`, `tokens_per_s`, `json_valid`, `repaired`, `ctx_above_measured`, `error`,
  `caller` (`sys.argv[0]`). **No prompt or reply text.**
- **Smoke output** `local-llm/data/runtime/smoke/<slug>.json`: `{model, digest, role,
  num_ctx, checks: [{name, pass, detail}], tokens_per_s, load_ms, ps_size_gb,
  ps_size_vram_gb, keepalive_unloaded, pass}`.

## Agent Prompt Templates

Shared template:

```
You are the [ROLE] agent for the llm-runtime-setup skill in the OSPF Ayurveda
knowledge-graph repo (branch local-llm-subproject; work in place, no worktrees, no git).

Read first: CLAUDE.md; local-llm/docs/agent-build-conventions.md (C1, C4, C5, C9, C13,
C15, C16, C20); local-llm/local-ai-network-plan.md §3, §6, §12;
local-llm/runtime/CONTRACT.md (frozen: do not edit it); [EXTRA READING].

Task: [TASK BLOCK]

Owned files, the only paths you may create or edit: [OWNED FILES]
Forbidden: data/holdout/, data/processed-blinded-*/, any UNBLINDING file, writes to
data/ or local-llm/data/ (tests log to a temp dir), requirements.txt,
local-llm/config/models.json, every file another agent owns, git, brew/pip/venv
creation or any install, downloads (including ollama pull), starting or stopping
Ollama or any server, loading a model.
Tests use a fake transport, run bare with the system python3, standard library only, no
network. Put any command that would load a model in g_jobs_requested as a gate command:
python3 local-llm/tools/compute_lock.py run --name rt-<job> --class g --need-gb <N> --timeout <s> --also-measure ollama --on-exit "ollama stop <tag>" -- <command>
local-llm is not a package: import by path (importlib.util.spec_from_file_location).

Checks (class A, bare): python3 -m py_compile [YOUR .py FILES]; [CHECK COMMANDS]

End with exactly one JSON object:
{"agent": "[ROLE]", "files_written": [], "checks_run": [{"cmd": "", "exit": 0,
 "summary": ""}], "g_jobs_requested": [], "assumptions": [], "open_issues": []}
```

Task blocks:

- **runtime researcher** (+web; check: `python3 -m json.tool local-llm/runtime/candidates.json`).
  Verify on the official pages (ollama.com, the ollama GitHub docs and FAQ,
  formulae.brew.sh, PyPI), not from memory (C15); URLs in `findings`. Establish:
  (a) the macOS route that starts with explicit environment variables and no login item
  (Homebrew formula or app), and its download size; (b) current names and semantics of
  `OLLAMA_MAX_LOADED_MODELS`, `OLLAMA_NUM_PARALLEL`, `OLLAMA_KEEP_ALIVE`, `OLLAMA_HOST`, and
  whether `OLLAMA_CONTEXT_LENGTH`, `OLLAMA_FLASH_ATTENTION` and `OLLAMA_KV_CACHE_TYPE`
  exist and are safe on Metal (the last two cut memory per context token); (c) the server
  log line that prints its effective config at start; (d) minimum versions for JSON-schema
  `format`, per-request `keep_alive`, `ollama stop` and `/api/ps` with `size_vram`; (e) per
  role, the smallest current instruct model of the C13 class (intake 3–4B, synthesis 7–8B)
  and the next size up, starting from plan §3/§6 (`qwen2.5:3b-instruct`, `llama3.2:3b`,
  `phi4-mini`, `gemma3:4b`; `llama3.1:8b`, `mistral-nemo:12b`, `qwen2.5:14b`) and their
  successors: tag, parameters, default quantisation, download GB, context, licence, `format`
  support, and `est_need_gb` by C13 (4-bit 3–4B 3; 7–8B 7; +1 for synthesis at 8192; over 12
  is `excluded`), ascending by download GB; (f) the MLX-LM route and size, for
  `/llm-finetune` only; (g) which Python versions have wheels for the pins (`torch==2.14.0`,
  `torch-geometric==2.8.0.post1`, `rdkit==2026.09.1`, `scikit-learn==1.9.1`). System
  `python3` is 3.15.0; Homebrew had `python3.14` on 2026-12-02. Name the interpreter.
- **client author** (check: `python3 -m unittest local-llm/runtime/tests/test_client.py`):
  `client.py` and `jsonschema_lite.py`, exactly per the contract. Tests, all on a fake
  transport with `log_path` in a temp dir: `num_ctx` on every request, repairs included;
  `model`, `options`, `format` and `keep_alive` override as specified (`"server"` omits the
  field); invalid then valid → `repaired: true`, `n_calls: 2`; two invalid →
  `json_valid: false`, no exception; nanosecond conversion; the log line has `ts` in the
  gate's format and no prompt text, and nothing is logged without `log_path`; a
  non-loopback `OLLAMA_HOST` is refused; a refused connection raises `RuntimeUnavailable`;
  a missing `config/models.json` falls back to role defaults; `loaded()` parses `/api/ps`.
  Add a CLI, `client.py --role <r> [--model <tag>] [--num-ctx N] (--prompt TEXT |
  --messages FILE) [--schema FILE]`. It loads a model, so it only ever runs through the gate.
- **dependency planner** (check: each proposed line names the skill that needs it). Read
  `requirements.txt` (11 lines), plan §5 ("scikit-learn, rdkit, rapidfuzz, pydantic") and the
  Preconditions of every `.claude/skills/llm-*/SKILL.md`. Write `DEPENDENCIES.md`: the venv
  interpreter and why; the lines to add, each with its consumer (`rapidfuzz`, `pydantic`,
  `numpy`, `sentence-transformers`; `mlx-lm` is `/llm-finetune`'s, "install there"); versions
  current for that interpreter (`pip index versions <pkg>`, read-only); approximate download
  sizes (torch matters); the exact commands. The client adds no dependency. Propose only; never edit `requirements.txt`.
- **smoke author** (Wave 2; checks: `python3 -m unittest local-llm/runtime/tests/test_smoke.py`
  and `python3 local-llm/runtime/smoke.py --role intake --model fake --dry-run --out "$TMPDIR/s.json"`).
  Write `smoke.py --role <intake|synthesis> --model <tag> --num-ctx N --out <json>
  [--check-keepalive] [--dry-run]`. It imports `client.py` by path and calls only the
  contract functions, never its own HTTP. Checks: `plain` ("Reply with the single word
  OK."); `schema` ("Which IMPPAT phytochemicals target PTGS2 in oral mucositis?" against a
  mini `QueryPlan` schema: `intent` = the six plan §2 intents, `surfaces` = list of strings;
  passes if valid, `intent` in the enum and "PTGS2" in `surfaces`); `throughput` (synthesis:
  about 300 tokens from a fixed 6-line context of Curcumin, PTGS2, TNF, Oral mucositis).
  While the model is loaded, record `loaded()`'s `size` and `size_vram` as `ps_size_gb` and
  `ps_size_vram_gb`. With `--check-keepalive`, the **last** call uses `keep_alive="server"`;
  then poll `loaded()` every 5 s for up to 60 s. The check passes when the model is gone
  with no unload, which proves the server's `OLLAMA_KEEP_ALIVE` and not the client's
  (C20.3). Read `digest` via `api("/api/tags")`. Exit 0 only if all checks pass, 1 if any
  fails. `--dry-run` uses a fake transport and loads and logs nothing.
- **server-config author** (Wave 2; check: `bash -n` on both scripts). From `RESEARCH.md`,
  `start_server.sh`: refuses if 11434 is listening (prints who holds it); moves an old
  `local-llm/data/runtime/ollama-server.log` to `.prev`, so the log holds only this start;
  exports `OLLAMA_HOST=127.0.0.1:11434`, `OLLAMA_MAX_LOADED_MODELS=1`,
  `OLLAMA_NUM_PARALLEL=1`, `OLLAMA_KEEP_ALIVE=30s` and any memory-saving variable verified
  safe; starts the server with `nohup` into that log; writes `ollama-server.pid`; waits up to
  20 s for `/api/version`. `stop_server.sh` stops only that pid, after checking it is an
  `ollama` process (pids get reused). `SERVER.md`: route and version; each variable and why
  (C20.3); start, stop, re-prove (stop then start) and verify (the log line); hand-over from
  an `Ollama.app` login item; a placeholder for the orchestrator's RSS-versus-Metal note.
  The server loads no model at start; every load comes through the gate.
- **code reviewer** (Wave 2b, C10; owns only `REVIEW.md`). "You wrote none of
  `local-llm/runtime/`. Run every unit test and both `--dry-run`s, and confirm that
  `local-llm/data/runtime/calls.jsonl` did not change. Check in the code: `num_ctx` on every
  request; the proxy-free opener and loopback-only host; no prompt text in the log and no
  logging with an injected transport; `RuntimeUnavailable` without a server start; a
  bounded keep-alive poll whose last call omits `keep_alive`; no direct HTTP in `smoke.py`;
  `stop_server.sh`'s pid check and `start_server.sh`'s busy-port refusal; the client CLI
  nowhere outside a gate command. Write a table: item | severity (error|warn) | problem | evidence | fix. Add
  "findings": []."

## Serial Compute

Only you run these, one at a time. Nothing loads a model outside the gate (C4).

**Step 0: the C14 yes.** One list from `RESEARCH.md` and `DEPENDENCIES.md`: Ollama (route,
size); the interpreter, if Homebrew must install one; `./venv` and any packages wanted now;
the intake model (GB); the synthesis model (GB, "pulled only if the intake peak projects it
to fit"). One yes covers the list; a later addition needs its own. Nothing is installed or
downloaded before it.

**Step 1: install** (no model load, not gated). Run the verified route (e.g.
`brew install ollama`), then `ollama --version`. Create the venv with
`<interpreter> -m venv ./venv` and run `./venv/bin/pip install` only for the agreed lines.
You, not an agent, add those lines to `requirements.txt` (C5), skipping lines already there.

**Step 2: start and prove the server.**

```bash
local-llm/runtime/start_server.sh
grep -iE 'MAX_LOADED_MODELS|NUM_PARALLEL|KEEP_ALIVE' local-llm/data/runtime/ollama-server.log   # this start only (old log rotated)
curl -s -m 2 http://127.0.0.1:11434/api/version && ollama ps        # expect: no model listed
```

If the log does not show all three values set, the server is not the configured one. Run
`stop_server.sh`, fix `SERVER.md`, and load nothing.

**Step 3: pull and smoke, smallest first (C20.1, C20.5).** Intake before synthesis. Run
`python3 local-llm/tools/compute_lock.py probe` **immediately before each smoke** and note its
`available_gb` as that job's A0.

| Job | Class | Gate command | Expected | If refused (75) or killed (99) |
|---|---|---|---|---|
| pull `<tag>` | none: download, no load | `ollama pull <tag>`, then `ollama show <tag>` and `ollama list`; correct `candidates.json` if they differ | minutes | Tag missing: the next smallest in that role, once |
| rt-smoke-intake-`<slug>` | g | `python3 local-llm/tools/compute_lock.py run --name rt-smoke-intake-<slug> --class g --need-gb <est_need_gb> --timeout 900 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 python3 local-llm/runtime/smoke.py --role intake --model <tag> --num-ctx 4096 --check-keepalive --out local-llm/data/runtime/smoke/<slug>.json` | 1–4 min | Rules below |
| rt-smoke-synthesis-`<slug>` (only if projected to fit) | g | `python3 local-llm/tools/compute_lock.py run --name rt-smoke-synthesis-<slug> --class g --need-gb <projected> --timeout 1200 --admit-timeout 600 --also-measure ollama --on-exit "ollama stop <tag>" -- env -u ANTHROPIC_API_KEY -u OPENAI_API_KEY HTTPS_PROXY=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 NO_PROXY=localhost,127.0.0.1 python3 local-llm/runtime/smoke.py --role synthesis --model <tag> --num-ctx 8192 --out local-llm/data/runtime/smoke/<slug>.json` | 2–8 min | Rules below |

The env prefix makes each smoke the C16 offline proof too, so each model loads once, not twice.

**Measure after each smoke.** Take the **last non-refused** log line for that name:
`python3 -c "import json;[print(r['name'],r.get('peak_gb'),r.get('min_available_gb'),r.get('duration_s'),r.get('exit'),r.get('kill_reason')) for r in map(json.loads,open('local-llm/data/runtime/memory_log.jsonl')) if r['name'].startswith('rt-smoke-') and r.get('exit')!=75]"`.
P = max(`peak_gb`, A0 − `min_available_gb`, the smoke's `ps_size_gb`). If the second or third exceeds `peak_gb` by more than 1 GB, the gate's RSS misses Metal
memory, so its `--max-gb` kill may not fire and only the swap, pressure and low-memory kills
protect. Write that into `SERVER.md` and tell the user.

**Climb, do not leap (C20.5).** Pull and smoke the synthesis model only if
`projected = max(its est_need_gb, P_intake × synthesis download GB ÷ intake download GB + 0.5)`
is ≤ 12 **and** a fresh probe shows available ≥ projected + 2. Otherwise record
`does not fit now (projected X GB, available Y GB)`, **do not pull it**, and register no
synthesis entry.

**Exit codes (C20.2): never re-submit unchanged, never run bare.**
- **75:** on intake, even the smallest model does not fit now: record the probe and
  `largest_processes`, register nothing, stop. On synthesis: `does not fit now`, with figures.
- **99 footprint:** the logged peak was cut off at `--max-gb`, a lower bound. **One** re-smoke,
  only at half the `--num-ctx` (intake 2048, synthesis 4096), with `--need-gb` = that
  `--max-gb`, if ≤ 12 and the probe fits; the registry then records the smaller `num_ctx`.
  Else `killed (footprint)`, stop that role. **99 timeout:** read `ollama-server.log`, report, no loop. **99 swap,
  pressure or low memory:** stop the whole run and report.
- **1** (a check failed, memory was fine): record which. A failed intake `schema` check may
  smoke the next smallest candidate **once** (a different model; quality, not memory), and
  only if the same projection and probe check as for synthesis passes (C20.5).
  **127:** fix the path, re-run once. **Anything else:** report.

**Between and after jobs.** `--on-exit` unloads. Confirm `ollama ps` lists nothing before the
next pull or smoke. If it lists something, run `ollama stop <tag>` once and check again; if
it is still loaded, stop and report. **Never load the next model on top** (C20.3).

**Leave nothing behind (C20.9).**

```bash
python3 local-llm/tools/compute_lock.py status        # expect: free
ollama ps                                             # expect: no model listed
pgrep -fl 'local-llm/'                                # expect: nothing
```

The server may stay up (no model, small RSS). Ask the user; `stop_server.sh` stops it.

## Integration and Verification

```bash
python3 -m unittest discover -s local-llm/runtime/tests -v
python3 local-llm/runtime/smoke.py --role intake --model fake --dry-run --out "$TMPDIR/rt-dry.json"
bash -n local-llm/runtime/start_server.sh local-llm/runtime/stop_server.sh
ls local-llm/runtime/SERVER.md local-llm/data/runtime/smoke/      # smoke/ only after Serial step 3
python3 -m json.tool local-llm/config/models.json
```

1. `requirements.txt` holds only the lines the user agreed to, applied by you (C5).
2. Write `local-llm/docs/decisions/<date>-runtime-setup.md` (creates): route, versions,
   interpreter; the server variables and the log line that proved them; the keep-alive
   result; each smoke (tag, digest, P and its three readings, `num_ctx`, tokens/s, pass);
   what did not fit, with figures; open items (`embed()`; MLX-LM to `/llm-finetune`).
3. **Registry** `local-llm/config/models.json` (shared, C5). Create `{}` if missing. Write
   `intake`, and `synthesis` if its smoke passed, but **only if the key is absent or its
   `status` is `provisional`**. An entry with no `status` (from `/llm-model-bakeoff` or
   `/llm-finetune`) is not provisional and is never overwritten. Never touch `embedding`.
   Fields: `runtime: "ollama"`, `model_tag`, `digest`, `parameters`, `quantisation`,
   `num_ctx`, `num_predict`, `temperature: 0`, `keep_alive: "30s"`, `format` (`"schema"`
   intake, `"none"` synthesis), `tokens_per_s`, `load_ms`, `peak_gb` (= P; other skills read
   this key), `peak_measured_at_num_ctx`, `status: "provisional"`, `date_chosen`, `smoke`,
   `decision_record`.

**Exit criterion:** the server runs under the recorded settings (log line plus keep-alive
check); the intake smoke passed offline with a measured P; synthesis passed or is recorded
"does not fit now" with figures; the registry holds the provisional entries; `ollama ps` is
empty. If no intake smoke could run, the runtime is installed but **not proven**: say so, and point
to `/llm-readiness` once memory is freed.

## Local-Only Proof

```bash
grep -rnE 'anthropic|openai|generativelanguage|api\.(anthropic|openai|mistral|cohere)' local-llm/runtime/   # expect nothing
grep -nE 'ProxyHandler\(\{\}\)|127\.0\.0\.1' local-llm/runtime/client.py                                   # proxy-free, loopback
```

Each smoke ran with the API keys unset and remote hosts unreachable (C16.2). A passing smoke
file is the proof; record it in the ledger. Downloads happen at setup, never at run time.

## Outputs

- `local-llm/runtime/` (creates): `CONTRACT.md`, `client.py`, `jsonschema_lite.py`,
  `smoke.py`, `start_server.sh`, `stop_server.sh`, `SERVER.md`, `RESEARCH.md`,
  `candidates.json`, `DEPENDENCIES.md`, `REVIEW.md`, `tests/`.
- `local-llm/data/runtime/` (git-ignored): `smoke/<slug>.json`, `ollama-server.log`, `.pid`,
  the gate's `memory_log.jsonl`, and `calls.jsonl`.
- `local-llm/config/models.json`, the decision record, and the agreed `requirements.txt` lines.
- Ledger (C12): append `### <date> — llm-runtime-setup` to `local-llm/docs/build-status.md`
  (create it with the C12 table if missing). Include the versions, server settings, each P
  and its tokens/s, the largest peak, every refusal or kill, and the offline proof.
- Tell the user: what was installed, with sizes; the per-role table (tag, P, tokens/s,
  `num_ctx`); what did not fit and what would free room; how to start and stop the server;
  the files ready to stage (C19). Next: `/llm-gold-sets` if it has not run, then
  `/llm-model-bakeoff`.

## Guardrails

- Nothing is installed, created or downloaded without a yes and a stated size (C14). No
  `curl | sh`.
- Every model load goes through the gate with `--need-gb`, `--timeout`, `--also-measure
  ollama` and `--on-exit "ollama stop <tag>"`. Smallest first; the synthesis pull only on a
  projection that fits; a refusal or kill means reduce or report, never retry; `ollama ps`
  empty between jobs and at the end (C4, C20).
- Only you start or stop the server, and only with the recorded scripts. Never kill a server
  you did not start (C20.8). Tests never write `local-llm/data/`.
- Verify tags, sizes and variable names at run time (C15). Agents load no model and edit no
  shared file (C5). Skills do not commit (C19).

Use the text that follows this command as the scope of this run — "full" (default), "client only" (Waves 0–2b, no installs), "re-prove" (stop, start, server check and smokes for registered roles), or extra candidate tags:
