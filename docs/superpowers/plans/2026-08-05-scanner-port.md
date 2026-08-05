# Shell Scanner Port Implementation Plan (Extraction Phase 3)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the doc-lattice shell scanner (source, tests, scripts, frozen corpus) verbatim into
this repo as package `doc_lattice_shell_lint`, with a thin CLI, its own CI gates, and seeded docs.

**Architecture:** The three scanner modules land flat under `src/doc_lattice_shell_lint/` (one
level shallower than `src/doc_lattice/github_ci/`; the sweep's path-to-dotted-name derivation is
self-adjusting, verified). All moves are mechanical: only import roots, module dotted names, and
filesystem path constants change, per the rewrite table in the Appendix. New code is limited to:
a run-body extractor, an argparse CLI, a frozen CLI-grammar fixture replacing two live-lockstep
tests, and a rewritten self-certification test.

**Tech Stack:** Python (uv, hatchling), ruff, ty (the maintainer already swapped the scaffold's
pyright for ty in dev deps, pre-commit, and ci.yml), pytest, ruamel.yaml (only runtime dep),
GitHub Actions with SHA-pinned steps.

**Source of truth:** doc-lattice checkout at `/home/guardantix/workspace/repos/tooling/doc-lattice`,
pinned at extraction SHA `38f00d6` (main, 2026-08-05). If doc-lattice main has moved when a task
runs, STOP and re-pin with the maintainer. The extraction decision record is
`~/.claude/LCARS/decisions/2026-08-02-doc-lattice-scanner-extraction.md`.

## Global Constraints

- **Verbatim rule.** Moved code gets NO functional changes. Only the Appendix rewrite table's
  substitutions are allowed in moved files. No refactoring, no new corner-case fixes, no marker
  generalization (extraction decision, Scope guards).
- **Marker immutability.** The `doc[-_.]+lattice` regex, `scan_doc_lattice_invocations`,
  `direct_doc_lattice_invocations`, `analyze_marker_taint`, guard origin identifiers
  (`scanner.*` strings), witness scripts in `guard_witnesses.py`, and the fuzz baseline TSV
  header `# doc-lattice shell taint fuzzer baseline` stay byte-identical.
- **Frozen artifacts stay byte-identical:** `tests/fixtures/github_ci_checkpoint/` (entire tree
  including `MANIFEST.sha256`), `tests/fixtures/shell_guard_retirements.json`,
  `tests/fixtures/corpus_differential_acknowledgements.json`,
  `tests/fixtures/shell_taint_fuzz_baseline.tsv`. Never regenerate any of them in this port.
- **Amendment (Task 5 finding):** `tests/fixtures/shell_guard_debt.json` is NOT byte-portable
  across the package rename: origin fingerprints hash the guarded modules' import statements,
  which carry the dotted package root. It is regenerated EXACTLY ONCE, at Task 5, via
  `check_guard_inventory.py --emit-debt`, under this identity proof: the origin id set, record
  count, and every non-fingerprint field must be identical to the doc-lattice fixture, with only
  `fingerprint` values differing; the diff proving this is committed to the task report. This is
  the upstream-sanctioned "guard legitimately moves" case (every guard moved repos). Any later
  regeneration falls back under the never rule.
- **`src/doc_lattice_shell_lint/` still matches the marker regex** (`doc` + `_` + `lattice`).
  Every workflow workaround that binds such paths through env vars (the `REPLAYED_PATHS`
  binding with its AD-17 comment) must be preserved, not simplified away.
- Test filenames keep their historical `github_ci` names (`tests/test_github_ci_shell_scanner.py`
  etc.): `test_github_ci_checkpoint.py` subprocess-invokes that literal path, and the two files
  are sha256-coupled through `ACCEPTANCE_CASES[:78]` (do not reorder that list, ever).
- Python: `requires-python = ">=3.14"` (scaffold default stands; single CI leg). Ruff config is
  already identical to doc-lattice's; leave it.
- Every module needs a module docstring; public functions use Google-style docstrings; no em
  dashes in drafted content; 100-char lines.
- No Claude attribution in any commit message or PR body.
- Work on branch `port-scanner` in this repo; one commit per task; PR to `main` at the end.

---

### Task 0: Preflight

**Files:** none modified.

- [ ] **Step 1: Verify both repos are clean and the pin holds**

```bash
git -C /home/guardantix/workspace/repos/tooling/doc-lattice status --short   # must be empty
git -C /home/guardantix/workspace/repos/tooling/doc-lattice rev-parse --short HEAD  # must be 38f00d6
git -C /home/guardantix/workspace/repos/tooling/doc-lattice-shell-lint status --short  # must be empty
```

If doc-lattice HEAD is not `38f00d6`, stop and report; the maintainer re-pins.

- [ ] **Step 2: Create the working branch**

```bash
git -C /home/guardantix/workspace/repos/tooling/doc-lattice-shell-lint checkout -b port-scanner
```

---

### Task 1: Scaffold trim and dependency alignment

Remove gx-new placeholder modules the scanner does not need. The type checker is ALREADY ty:
the maintainer swapped pyright for ty in dev deps, `.pre-commit-config.yaml`, and ci.yml before
this plan executes (verified 2026-08-05). Do not touch those three surfaces for ty.

**Files:**
- Delete: `src/doc_lattice_shell_lint/constants.py`, `datetime_utils.py`, `io_boundary.py`,
  `path_utils.py`; `tests/test_constants.py`, `tests/test_datetime_utils.py`,
  `tests/test_io_boundary.py`, `tests/test_path_utils.py`
- Modify: `pyproject.toml`, `tests/test_conventions.py`
- Keep: `src/doc_lattice_shell_lint/error_types.py` (the vendored exception base; its
  `ProjectError(message, code)` / `ConfigError(message)` signatures already match doc-lattice's)

**Interfaces:**
- Produces: dev environment where `uv run --group dev ty check src` and
  `uv run --group dev pytest` both pass.

- [ ] **Step 1: Delete the placeholder modules and their tests** (git rm the eight files above).
- [ ] **Step 2: Edit `pyproject.toml` dependencies**

```toml
dependencies = [
    "ruamel.yaml>=0.18",
]

[dependency-groups]
dev = [
    "pytest>=8.0",
    "pytest-cov>=6.0",
    "ruff>=0.5",
    "ty>=0.0.26",
    "pre-commit>=3.0",
]
```

(Drop typer, rich, pydantic, pytest-mock, hypothesis: nothing in the ported set uses them. The
CLI in Task 7 is argparse. Keep ty exactly as the maintainer configured it.)

- [ ] **Step 3: In `tests/test_conventions.py`**, remove `test_no_raw_constant_strings` and the
  `VALID_STATUSES` import (its source module is gone). Keep the other three convention tests.
- [ ] **Step 4: Replace `src/doc_lattice_shell_lint/cli.py` with a minimal placeholder** (module
  docstring noting Task 7 replaces it; `def main(argv: list[str] | None = None) -> int` that
  prints nothing and returns 0; no typer/rich), and rewrite `tests/test_cli.py` to assert
  `main([]) == 0`. This keeps ty, pytest, and the coverage gate green through Tasks 2-6.
- [ ] **Step 5: `uv lock` then `uv sync --group dev`.** Then `uv run --group dev pytest`,
  `uv run --group dev ruff check src tests`, and `uv run --group dev ty check src` must all pass,
  coverage gate included.
- [ ] **Step 6: Commit** `chore: trim scaffold placeholders and set dependencies`

---

### Task 2: Port the three scanner modules

**Files:**
- Create: `src/doc_lattice_shell_lint/shell_guards.py`, `shell_taint.py`, `shell_scanner.py`
  (copied from `src/doc_lattice/github_ci/` in doc-lattice)

**Interfaces:**
- Produces: `doc_lattice_shell_lint.shell_scanner.scan_doc_lattice_invocations(script, *,
  limits=None) -> ShellScanResult`, `direct_doc_lattice_invocations(script, *, context=None)`,
  `doc_lattice_shell_lint.shell_guards.{ScanLimits, ScannerLimits, TaintLimits, GuardRefusal,
  Certified, MarkerDetected}`. Later tasks import these dotted names.

- [ ] **Step 1: Copy the three files byte-for-byte**, then apply ONLY these substitutions
  (Appendix rows M1, M2):
  - `from doc_lattice.error_types import` -> `from doc_lattice_shell_lint.error_types import`
  - `from doc_lattice.github_ci.shell_guards import` -> `from doc_lattice_shell_lint.shell_guards import`
  - `from doc_lattice.github_ci.shell_taint import` -> `from doc_lattice_shell_lint.shell_taint import`
  Do not touch docstring references to `scripts/check_guard_inventory.py` (still correct here) or
  any `doc-lattice` prose (marker-adjacent, stays).
- [ ] **Step 2: Verify the copy is otherwise identical**

```bash
for f in shell_guards shell_taint shell_scanner; do
  diff <(sed -E 's/doc_lattice\.github_ci\.|doc_lattice\./doc_lattice_shell_lint./g' \
    /home/guardantix/workspace/repos/tooling/doc-lattice/src/doc_lattice/github_ci/$f.py) \
    src/doc_lattice_shell_lint/$f.py
done
```

Expected: no output for each file. (If the sed over-matches somewhere, inspect and reconcile by
hand; the invariant is: the only diffs vs the originals are import roots.)

- [ ] **Step 3: Smoke the import and the entry point**

```bash
uv run python -c "
from doc_lattice_shell_lint.shell_scanner import scan_doc_lattice_invocations
r = scan_doc_lattice_invocations('doc-lattice check')
print(r.verdict, r.invocations)"
```

Expected: `Certified() (('check', False),)` shape (verdict `Certified`, one invocation).

- [ ] **Step 4: `uv run --group dev ty check src` and `ruff check src`** pass.
- [ ] **Step 5: Commit** `feat: port shell_guards, shell_taint, shell_scanner verbatim`

---

### Task 3: Port the verification scripts

**Files:**
- Create: `scripts/check_guard_inventory.py`, `scripts/guard_witness_sweep.py`,
  `scripts/corpus_differential.py`, `scripts/fuzz_shell_taint.py`, `scripts/worker_pool.py`,
  `scripts/checkpoint_manifest.py`, `scripts/checkpoint_derive_probe_spans.py`,
  `scripts/checkpoint_record_scanner_inputs.py` (all copied from doc-lattice `scripts/`)

**Interfaces:**
- Consumes: Task 2's package modules.
- Produces: `check_guard_inventory.GUARDED_MODULES`, `GUARD_MODULE_ROOT`, `DEBT_PATH`,
  `RETIREMENT_PATH`, `REGISTRY_PATH` constants that Task 4/5 fixtures and tests resolve against.

- [ ] **Step 1: Copy all eight scripts, then apply exactly these edits** (Appendix rows S1-S6):
  - `check_guard_inventory.py`: the three `GUARDED_MODULES` entries become
    `"src/doc_lattice_shell_lint/shell_taint.py"` etc.;
    `GUARD_MODULE_ROOT = "src/doc_lattice_shell_lint"`. Nothing else (the `DECLARED_TRANSPORTS`
    basenames, `VERDICT_FUNCTIONS`, fixture paths are all correct as-is).
  - `corpus_differential.py`: `SCANNER_MODULE = "doc_lattice_shell_lint.shell_scanner"`,
    `SCANNER_RELATIVE = "src/doc_lattice_shell_lint/shell_scanner.py"`. `SCANNER_ENTRY_POINT`
    stays `"scan_doc_lattice_invocations"`.
  - `guard_witness_sweep.py`: `SCANNER_MODULE = "src/doc_lattice_shell_lint/shell_scanner.py"`;
    the two package imports at lines 56-57 get the new root
    (`from doc_lattice_shell_lint.shell_guards import ...`).
  - `fuzz_shell_taint.py`: line 30 import root only. `_MARKER_COMMAND`, baseline header, and
    self-test corpus stay byte-identical.
  - `checkpoint_record_scanner_inputs.py`: the two import roots (lines 26-27) only.
  - `worker_pool.py`, `checkpoint_manifest.py`, `checkpoint_derive_probe_spans.py`: **zero
    edits**, byte-identical copies.
- [ ] **Step 2: Diff-verify** each script against its original the same way as Task 2 Step 2
  (byte-identical for the three zero-edit files; import/constant-only diffs for the rest).
- [ ] **Step 3: Run the fuzzer self-check** (validates the execution oracle end to end):

```bash
uv run python scripts/fuzz_shell_taint.py --self-check
```

Expected: exit 0.

- [ ] **Step 4: Commit** `feat: port verification scripts with rewritten layout constants`

---

### Task 4: Port frozen fixtures and data

**Files:**
- Create: `tests/fixtures/shell_guard_debt.json`, `tests/fixtures/shell_guard_retirements.json`,
  `tests/fixtures/corpus_differential_acknowledgements.json`,
  `tests/fixtures/shell_taint_fuzz_baseline.tsv`, `tests/fixtures/github_ci_checkpoint/`
  (entire tree), `docs/research/2026-07-bash-parser-benchmark/`,
  `docs/research/recognizer-benchmark/` (both dirs verbatim)

- [ ] **Step 1: Copy everything byte-for-byte** (`cp -a` from doc-lattice; these artifacts embed
  no package paths, verified 2026-08-05).
- [ ] **Step 2: Verify the checkpoint manifest from the repo root** (CWD-relative tool):

```bash
uv run python scripts/checkpoint_manifest.py --check
```

Expected: exit 0, no mismatches.

- [ ] **Step 3: Verify byte-identity wholesale**

```bash
diff -r /home/guardantix/workspace/repos/tooling/doc-lattice/tests/fixtures/github_ci_checkpoint \
        tests/fixtures/github_ci_checkpoint
```

Expected: no output. Same for the four single-file fixtures.

- [ ] **Step 4: Commit** `feat: port frozen corpus, guard debt, baselines, research artifacts`

---

### Task 5: Port the test suite (mechanical set)

Everything except the two CLI-lockstep tests (Task 6), the workflow-pinning tests (Task 9), and
the self-certification test (Task 8).

**Files:**
- Create: `tests/guard_witnesses.py`, `tests/test_github_ci_shell_taint.py`,
  `tests/test_github_ci_shell_scanner.py`, `tests/test_github_ci_shell_guards.py`,
  `tests/test_fuzz_shell_taint.py`, `tests/test_corpus_differential.py`,
  `tests/test_check_guard_inventory.py`, `tests/test_guard_witness_sweep.py`,
  `tests/test_github_ci_checkpoint.py`

**Interfaces:**
- Consumes: Task 2 modules, Task 3 scripts, Task 4 fixtures.
- Produces: `tests/test_github_ci_shell_scanner.py:ACCEPTANCE_CASES` (checkpoint test imports it;
  order-frozen, first 78 sha256-pinned).

- [ ] **Step 1: Copy the nine files, apply only import-root rewrites** (Appendix rows T1-T3):
  `from doc_lattice.github_ci import ...` / `from doc_lattice.github_ci.X import ...` ->
  `import doc_lattice_shell_lint ...` equivalents; `from doc_lattice.error_types import` ->
  `from doc_lattice_shell_lint.error_types import`. Path literals inside
  `test_corpus_differential.py` that name `src/doc_lattice/github_ci/shell_scanner.py` become
  `src/doc_lattice_shell_lint/shell_scanner.py`.
- [ ] **Step 2: In `tests/test_github_ci_shell_scanner.py`, excise the two lockstep tests**
  (`test_scanner_covers_every_typer_root_option`, near line 4116, and
  `test_scanner_reconcile_option_grammar_matches_typer_command`, near line 4131) and the
  `from doc_lattice.cli.application import create_app` / typer imports that only they use.
  Insert a placeholder comment `# CLI grammar lockstep tests replaced in Task 6; see
  tests/test_cli_grammar_snapshot.py` at the excision site. Touch NOTHING else in the file;
  `ACCEPTANCE_CASES` order is sacred.
- [ ] **Step 3: Run the ported suites file by file** (they are big; run in this order so
  failures localize):

```bash
env -u FORCE_COLOR uv run --group dev pytest tests/test_github_ci_shell_guards.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_github_ci_shell_taint.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_github_ci_shell_scanner.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_check_guard_inventory.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_fuzz_shell_taint.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_github_ci_checkpoint.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_corpus_differential.py -q
env -u FORCE_COLOR uv run --group dev pytest tests/test_guard_witness_sweep.py -q
```

Expected: all pass. Collected counts must match doc-lattice's for the same files (279, 608 minus
the 2 excised, 47, 13, 369, 14, 74, 106). If a count disagrees, run
`env -u FORCE_COLOR uv run --group dev pytest <same file> --collect-only -q` in the doc-lattice
checkout and diff the collected node ids to find the dropped or duplicated tests.

- [ ] **Step 4: Run the guard inventory gate against this tree**

```bash
uv run --group dev python scripts/check_guard_inventory.py --root .
uv run --group dev python scripts/check_guard_inventory.py --emit-debt | \
  diff - tests/fixtures/shell_guard_debt.json
```

Expected: exit 0 and an empty diff (the frozen debt snapshot is basename-keyed, so the ported
tree must reproduce it byte for byte; a non-empty diff means a port error, NOT a reason to
regenerate).

- [ ] **Step 5: Commit** `test: port scanner, guard, checkpoint, differential suites`

---

### Task 6: Frozen CLI-grammar fixture and snapshot tests

The two excised tests compared scanner option tables against doc-lattice's live Typer app, which
does not exist here. Freeze the grammar at the extraction SHA instead.

**Files:**
- Create: `tests/fixtures/doc_lattice_cli_grammar.json`, `tests/test_cli_grammar_snapshot.py`

**Interfaces:**
- Consumes: `shell_scanner._DOC_LATTICE_ROOT_OPTIONS`, `_DOC_LATTICE_NON_COMMAND_ROOT_OPTIONS`,
  `_RECONCILE_FLAGS`, `_RECONCILE_OPTIONS_WITH_ARGUMENTS` (private tables, imported the same way
  the original tests did).

- [ ] **Step 1: Read the two original test bodies** in doc-lattice
  `tests/test_github_ci_shell_scanner.py` (near lines 4116 and 4131) and lift their
  typer-tree-derivation logic verbatim into a capture snippet. Run it INSIDE the doc-lattice
  checkout:

```bash
cd /home/guardantix/workspace/repos/tooling/doc-lattice
uv run python - > /home/guardantix/workspace/repos/tooling/doc-lattice-shell-lint/tests/fixtures/doc_lattice_cli_grammar.json <<'EOF'
# Derivation lifted verbatim from the two lockstep tests; emits the expected sets they computed.
import json
<lifted derivation producing: root_options, non_command_root_options,
 reconcile_flags, reconcile_options_with_arguments as sorted lists>
print(json.dumps({
    "provenance": {
        "source": "doc-lattice tests/test_github_ci_shell_scanner.py lockstep derivations",
        "doc_lattice_commit": "38f00d6",
        "captured": "2026-08-05",
    },
    "root_options": root_options,
    "non_command_root_options": non_command_root_options,
    "reconcile_flags": reconcile_flags,
    "reconcile_options_with_arguments": reconcile_options_with_arguments,
}, indent=2, sort_keys=True))
EOF
```

(The `<lifted derivation>` placeholder is resolved at execution time by copying the original test
bodies; they are the specification. Do not re-derive by hand.)

- [ ] **Step 2: Write `tests/test_cli_grammar_snapshot.py`** with two tests mirroring the
  originals' assertions, sourcing expectations from the fixture:

```python
"""Pin the scanner's doc-lattice CLI grammar tables to the frozen extraction-time snapshot.

The scanner's option tables mirrored doc-lattice's Typer CLI and were verified in lockstep while
both lived in one repo. After extraction the grammar is frozen at the snapshot in
tests/fixtures/doc_lattice_cli_grammar.json (doc-lattice commit 38f00d6); drift in doc-lattice's
CLI is disclosed, not tracked. See ARCHITECTURE.md (SL-1).
"""

import json
from pathlib import Path

from doc_lattice_shell_lint import shell_scanner

_GRAMMAR = json.loads(
    (Path(__file__).parent / "fixtures" / "doc_lattice_cli_grammar.json").read_text()
)


def test_scanner_covers_every_snapshot_root_option():
    expected = set(_GRAMMAR["root_options"])
    covered = set(shell_scanner._DOC_LATTICE_ROOT_OPTIONS) | set(
        shell_scanner._DOC_LATTICE_NON_COMMAND_ROOT_OPTIONS
    )
    assert expected <= covered


def test_scanner_reconcile_grammar_matches_snapshot():
    assert set(_GRAMMAR["reconcile_flags"]) == set(shell_scanner._RECONCILE_FLAGS)
    assert set(_GRAMMAR["reconcile_options_with_arguments"]) == set(
        shell_scanner._RECONCILE_OPTIONS_WITH_ARGUMENTS
    )
```

Adjust the exact assertion shapes to match what the originals asserted (subset vs equality is
part of the lifted specification; mirror them precisely).

- [ ] **Step 3: Run** `env -u FORCE_COLOR uv run --group dev pytest tests/test_cli_grammar_snapshot.py -v`.
  Expected: 2 passed.
- [ ] **Step 4: Commit** `test: freeze doc-lattice CLI grammar as extraction-time snapshot`

---

### Task 7: Run-body extractor and CLI

The one genuinely new production surface. TDD it.

**Files:**
- Create: `src/doc_lattice_shell_lint/workflow_bodies.py`, `tests/test_workflow_bodies.py`
- Rewrite: `src/doc_lattice_shell_lint/cli.py`, `tests/test_cli.py`

**Interfaces:**
- Produces: `workflow_bodies.iter_run_bodies(path: Path, text: str) ->
  Iterator[RunBody]` where `RunBody` is a frozen dataclass with `path: str`, `job_id: str`,
  `step_index: int`, `run: str`. `cli.main(argv: list[str] | None = None) -> int` wired to the
  `doc-lattice-shell-lint` console script.
- Consumes: `scan_doc_lattice_invocations` from Task 2.

Contract decisions (record them in the module docstrings and README):
- The extractor is a deliberately minimal safe-YAML reader: it yields every `jobs.*.steps[*].run`
  scalar. It does NOT model shell resolution, defaults, or runner semantics; every run body is
  scanned as bash. That over-approximates (a `shell: python` step gets scanned too), which for an
  accident lint errs loud, and the limitation is disclosed. It is not doc-lattice's
  `workflow_parser` and must not grow toward it.
- CLI: `doc-lattice-shell-lint scan FILE...` treats each file as a shell script;
  `doc-lattice-shell-lint scan-workflow FILE...` extracts and scans run bodies. Exit 0 when every
  scanned body is `Certified`, exit 2 when any verdict is `MarkerDetected` or `GuardRefusal`
  (one line per finding: `path[:job:step]: verdict guard_id reason`), exit 1 on unreadable
  input/YAML. Plain `print`, no rich.

- [ ] **Step 1: Write failing tests** `tests/test_workflow_bodies.py`: a workflow with two jobs,
  three steps (one `run` with block scalar, one `uses:` step without `run`, one `run` plain
  scalar) yields exactly two `RunBody` records with correct job ids and step indexes; a
  non-mapping YAML document raises `ConfigError`; an empty `jobs:` yields nothing.
- [ ] **Step 2: Run them, verify failure** (`ModuleNotFoundError`).
- [ ] **Step 3: Implement `workflow_bodies.py`** (~50 lines, `ruamel.yaml` `YAML(typ="safe")`,
  matching the extractor sketch above; raise `ConfigError` with the offending path in the
  message for malformed documents).
- [ ] **Step 4: Tests pass.**
- [ ] **Step 5: Write failing CLI tests** `tests/test_cli.py`: `scan` on a file containing
  `echo hello` exits 0; on a file containing `doc-lattice reconcile` (marker, uncertified form
  chosen from an existing refusal case in the ported suite) exits 2 and prints the guard id;
  `scan-workflow` on a two-step workflow flags only the marker-bearing step; missing file exits
  1. Use `capsys` and call `cli.main([...])` directly.
- [ ] **Step 6: Run them, verify failure. Implement `cli.py`** (argparse, two subcommands, reads
  files, `-` for stdin on `scan`; no `typer`). **Tests pass.**
- [ ] **Step 7: Smoke the console script:** `uv run doc-lattice-shell-lint scan-workflow
  .github/workflows/ci.yml` (exit 0 expected once Task 9's workflow lands; at this point run it
  against the current ci.yml and expect exit 0 as well).
- [ ] **Step 8: ruff, ty, boundary check** (`uv run --group dev python
  scripts/check_typing_boundaries.py src/`; if `workflow_bodies.py` needs `Any` at the YAML
  boundary, register it as a boundary module the way doc-lattice's copy of the script registers
  its YAML readers; mirror doc-lattice's registration for the scanner modules too if the ported
  checker flags them).
- [ ] **Step 9: Commit** `feat: add run-body extractor and argparse CLI`

---

### Task 8: Self-certification test

The moving half of doc-lattice's `test_workflow_shell_certification.py`, rewritten to be
self-contained (the original used `audit.py` + `workflow_parser.py`, which stay behind).

**Files:**
- Create: `tests/test_workflow_shell_certification.py`

- [ ] **Step 1: Write the test** (this is new code with the old test's intent; keep the AD-17
  marker-policy docstring from the original):

```python
"""Every run body in this repository's own workflows must certify under the scanner.

Carried over from doc-lattice's workflow shell certification (AD-17): a repository that ships a
marker-detecting lint must keep its own workflows certifiable, so an uncertified form never
lands as an example.
"""

from pathlib import Path

from doc_lattice_shell_lint.shell_scanner import direct_doc_lattice_invocations
from doc_lattice_shell_lint.workflow_bodies import iter_run_bodies

_WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_all_workflow_run_bodies_certify():
    paths = sorted(_WORKFLOWS.glob("*.yml")) + sorted(_WORKFLOWS.glob("*.yaml"))
    assert paths, "no workflows found; the glob root is wrong"
    for path in paths:
        for body in iter_run_bodies(path, path.read_text(encoding="utf-8")):
            direct_doc_lattice_invocations(
                body.run, context=f"{body.path}:{body.job_id}:{body.step_index}"
            )
```

- [ ] **Step 2: Run it.** Expected: pass against the current ci.yml. If it raises, the workflow
  edit that caused it is the bug (an uncertifiable run body in our own CI), not the test.
- [ ] **Step 3: Commit** `test: certify this repo's own workflow run bodies`

---

### Task 9: CI gates (guard-debt, corpus-differential, release) and their pinning tests

**Files:**
- Modify: `.github/workflows/ci.yml`
- Create: `tests/test_workflow_guard_debt.py`, `tests/test_workflow_corpus_differential.py`
  (ported with rewritten literals), release workflow per doc-lattice's AD-7 pattern

- [ ] **Step 1: Port the `guard-debt` job** from doc-lattice `.github/workflows/ci.yml` lines
  64-140 into this repo's ci.yml, changes limited to: `uv run --python 3.13` -> `--python 3.14`.
  The three base-probe paths (`scripts/check_guard_inventory.py`,
  `tests/fixtures/shell_guard_debt.json`, `tests/guard_witnesses.py`) are unchanged (same
  relative locations here). Keep the force-push defense and skip semantics verbatim. Note: the
  gate is inert until this PR merges (the base predates it); that is designed behavior.
- [ ] **Step 2: Port the `corpus-differential` job** (doc-lattice ci.yml lines 141-311),
  changes limited to: job-level `UV_PYTHON: '3.14'`; `REPLAYED_PATHS` env value becomes

```
src/doc_lattice_shell_lint/
scripts/corpus_differential.py
scripts/fuzz_shell_taint.py
scripts/worker_pool.py
tests/fixtures/github_ci_checkpoint/replay_inventory.json
tests/fixtures/corpus_differential_acknowledgements.json
.github/workflows/ci.yml
```

(the separate `error_types.py` entry folds into the package directory, which now contains it);
`BASE_GATE_INPUTS` second entry becomes `src/doc_lattice_shell_lint/shell_scanner.py`. **Keep the
env-var binding and the AD-17 comment verbatim**: the package path still matches the marker, so
inlining it in a run body would make our own certification test (Task 8) fail. That comment is
load-bearing.
- [ ] **Step 3: Port the release pipeline.** Read doc-lattice's release job/workflow and
  RELEASING.md (AD-7 tag-gated PyPI pattern) and replicate for `doc-lattice-shell-lint`:
  tag-triggered, builds with `uv build`, publishes via PyPI trusted publishing, `release` job in
  ci.yml `needs: [guard-debt, ...]` as doc-lattice's does. Keep every action SHA-pinned. Note in
  the PR body: PyPI trusted-publisher registration and branch protection are manual maintainer
  steps.
- [ ] **Step 4: Port the two workflow-pinning tests** with literals rewritten to exactly what
  Steps 1-3 produced (job ids `guard-debt`, `corpus-differential` unchanged; path list matches
  the new `REPLAYED_PATHS`; `$RUNNER_TEMP/base/check_guard_inventory.py` unchanged;
  `guard-debt` in `jobs.release.needs`). Check doc-lattice for a workflow pin-contract test
  (e.g. `test_release_workflow.py`); port the assertions that apply to this repo's workflows.
- [ ] **Step 5: Run** the two pinning tests + Task 8's certification test + `scan-workflow` CLI
  smoke against the edited ci.yml. All pass.
- [ ] **Step 6: Commit** `ci: port guard-debt, corpus-differential, and release gates`

---

### Task 10: Documentation seeding

**Files:**
- Modify: `README.md`, `ARCHITECTURE.md`, `CHANGELOG.md`, `CLAUDE.md`, `AGENTS.md`, `roadmap.md`,
  `build-log.md`

- [ ] **Step 1: README.md.** Sections: what the tool is (conservative accident lint for
  `doc[-_.]+lattice` invocations in workflow run bodies; NOT a security boundary, AD-23
  language), install (`uvx doc-lattice-shell-lint`), CLI usage (both subcommands, exit codes,
  the scan-everything-as-bash disclosure), scanner semantics prose lifted from doc-lattice
  README lines 643-710 (adapted: "the audit checks" -> "the lint checks"), and a **Provenance**
  section: extracted verbatim from doc-lattice at `38f00d6` (2026-08-05), full history remains
  in the doc-lattice repo, marker intentionally hardcoded, grammar snapshot frozen at that SHA.
- [ ] **Step 2: ARCHITECTURE.md.** Two parts: (1) "Inherited decisions" carrying AD-17, AD-18,
  AD-19, AD-20, AD-22, AD-23 copied from doc-lattice ARCHITECTURE.md with original numbering and
  a pointer line each ("originated in doc-lattice ARCHITECTURE.md; authoritative history
  there"); (2) a new decision **SL-1: Extraction provenance and frozen scope** recording: full
  severance, the flat module layout, the grammar snapshot replacing live lockstep, the marker's
  immutability, the run-body extractor's deliberate minimalism, and that AD-23's three-class
  scope rule governs all future changes here.
- [ ] **Step 3: CLAUDE.md.** Replace scaffold boilerplate body with the contributor commands
  ported from doc-lattice CLAUDE.md (the fuzzer, guard inventory, witness sweep, corpus
  differential sections, paths and package names rewritten per the Appendix; keep the worktree
  path guard section). AGENTS.md points at CLAUDE.md (scaffold convention).
- [ ] **Step 4: CHANGELOG.md.** `## 0.1.0 - 2026-08-05`: extracted from doc-lattice at
  `38f00d6`; enumerate what moved; note the two lockstep tests became snapshot tests and why;
  note gates go live on the first post-merge PR.
- [ ] **Step 5: roadmap.md.** Near-empty by design: release cadence approximately never
  (AD-23 freeze); possible shfmt-based successor lives here if ever pursued; marker
  generalization out of scope (would be a rename, per the extraction decision).
- [ ] **Step 6: build-log.md.** One dated entry describing the port.
- [ ] **Step 7: Markdown checks:** relative links resolve, `git diff --check` clean, no em
  dashes introduced.
- [ ] **Step 8: Commit** `docs: seed README, ARCHITECTURE, CHANGELOG, contributor docs`

---

### Task 11: Full verification and handoff

- [ ] **Step 1: Full suite with coverage gate:**

```bash
env -u FORCE_COLOR uv run --group dev pytest
```

Expected: ~1540+ tests, 0 failures, coverage >= 80 percent.

- [ ] **Step 2: Static gates:**

```bash
uv run --group dev ruff check src tests scripts
uv run --group dev ruff format --check src tests scripts
uv run --group dev ty check src
uv run --group dev python scripts/check_typing_boundaries.py src
```

- [ ] **Step 3: Guard inventory + debt byte-identity** (same two commands as Task 5 Step 4).
- [ ] **Step 4: Witness sweep quick pass:**

```bash
uv run --group dev python scripts/guard_witness_sweep.py --seeds 2 --iterations 200
```

Expected: exits 0; printing no rows is success (search, not gate). Then one
`--trace "eval 'X=${Y=q}'; eval \"$X\"lattice"` smoke to confirm the trace path works.

- [ ] **Step 5: Fuzz gate at the pinned scale:**

```bash
uv run python scripts/fuzz_shell_taint.py --self-check
uv run python scripts/fuzz_shell_taint.py --iterations 1200 --seed 1 \
  --baseline tests/fixtures/shell_taint_fuzz_baseline.tsv
```

Expected: both exit 0 (the ported baseline covers seed 1 at 1200; a new signature here means a
port error).

- [ ] **Step 6: Corpus differential local smoke** (shrunk, self vs doc-lattice is meaningless;
  this validates the machinery, not a comparison): `record` against `--scanner-root .` with
  `--seeds 2 --iterations 50` to a scratch file; expect exit 0 and a well-formed record naming
  `src/doc_lattice_shell_lint/shell_scanner.py`.
- [ ] **Step 7: Pre-commit run on all files;** re-stage anything hooks reformat.
- [ ] **Step 8: Push branch, open PR** titled `Port the doc-lattice shell scanner (extraction
  phase 3)`. PR body: what moved, the four deliberate non-verbatim surfaces (layout constants,
  grammar snapshot, extractor+CLI, workflow-test literals), gates-inert-until-merge note,
  manual maintainer steps (PyPI trusted publisher, branch protection). No Claude attribution.

---

## Appendix: Authoritative rewrite table

Any occurrence in MOVED files, and nothing else:

| Row | Old | New |
|-----|-----|-----|
| M1 | `from doc_lattice.error_types import` | `from doc_lattice_shell_lint.error_types import` |
| M2 | `doc_lattice.github_ci.shell_guards` / `.shell_taint` / `.shell_scanner` (dotted) | `doc_lattice_shell_lint.shell_guards` / `.shell_taint` / `.shell_scanner` |
| T1 | `from doc_lattice.github_ci import shell_scanner` (etc.) | `from doc_lattice_shell_lint import shell_scanner` |
| S1 | `GUARDED_MODULES` entries `src/doc_lattice/github_ci/shell_*.py` | `src/doc_lattice_shell_lint/shell_*.py` |
| S2 | `GUARD_MODULE_ROOT = "src/doc_lattice/github_ci"` | `"src/doc_lattice_shell_lint"` |
| S3 | `SCANNER_MODULE = "doc_lattice.github_ci.shell_scanner"` (corpus_differential) | `"doc_lattice_shell_lint.shell_scanner"` |
| S4 | `SCANNER_RELATIVE = "src/doc_lattice/github_ci/shell_scanner.py"` | `"src/doc_lattice_shell_lint/shell_scanner.py"` |
| S5 | `SCANNER_MODULE = "src/doc_lattice/github_ci/shell_scanner.py"` (sweep) | `"src/doc_lattice_shell_lint/shell_scanner.py"` |
| S6 | test literals `src/doc_lattice/github_ci/...` | `src/doc_lattice_shell_lint/...` |
| W1 | ci.yml `REPLAYED_PATHS` / `BASE_GATE_INPUTS` package paths | per Task 9 Step 2 |

Forced consequences of the rows above are also permitted when enumerated in the task report and
audited in review: import reordering ruff I001 demands after a root rewrite (T1+M1), path-depth
index changes where the new layout is one directory shallower (S5), assertion updates on values
derived from rewritten constants (S2), and unused-import removals orphaned by the Task 5
excision. Task 5's report carries the eight instances that occurred.

NEVER rewritten (byte-identical): `doc[-_.]+lattice` regexes; `scan_doc_lattice_invocations`,
`direct_doc_lattice_invocations`, `analyze_marker_taint` names; guard origin identifier strings;
witness scripts; `DECLARED_TRANSPORTS` basenames; fixture paths (`tests/fixtures/...`,
`tests/guard_witnesses.py`, `scripts/...` cross-references); all frozen data artifacts; the fuzz
baseline TSV including its header; `# doc-lattice ...` prose in docstrings describing the marker.
