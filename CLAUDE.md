# CLAUDE.md

doc-lattice-shell-lint is a conservative accident lint for `doc-lattice` invocations in shell,
extracted verbatim from doc-lattice at commit `38f00d6` on 2026-08-05.

## Authoritative sources

- [README.md](README.md) owns supported user behavior, the CLI contract, provenance, and the
  release procedure.
- [ARCHITECTURE.md](ARCHITECTURE.md) owns durable decisions: AD-17 through AD-23 inherited from
  doc-lattice, SL-1, which owns the extraction, and SL-2, which owns the frozen scope and the
  triage disposition that follows from it.
- [CHANGELOG.md](CHANGELOG.md) owns release history.
- [roadmap.md](roadmap.md) owns future direction.

When behavior or policy changes, update its owner and link to it. Do not restate the same contract
in another maintained document.

`docs/` holds dated research artifacts and the extraction plan. Nothing under it is authoritative
or maintained; update the owner documents above instead.

## Read SL-1 before changing anything

SL-1 in [ARCHITECTURE.md](ARCHITECTURE.md) records what the extraction froze and why. Three of its
consequences bite immediately:

- The package is flat, and `scripts/check_guard_inventory.py` discovers guarded modules by walking
  the whole package. Any module added under `src/doc_lattice_shell_lint/` enters guard discovery.
  `cli.py` and `workflow_bodies.py` deliberately do not spell guard-protocol names such as the
  `GuardRefusal` constructor; they read `ShellScanResult.incomplete_reason` and
  `ShellScanResult.guard_id` instead.
- This distribution's own name matches the marker it hunts, so a workflow run body here cannot
  spell `doc-lattice-shell-lint`, `doc_lattice_shell_lint`, or `src/doc_lattice_shell_lint/` and
  still certify. Reach those paths from a run body through a job-level or step-level `env:`
  binding and dereference the variable in the body. Only `run` scalars are extracted, so an `env:`
  value is not scanned. `tests/test_workflow_shell_certification.py` holds every run body in this
  repository to certifying under its own scanner.
- AD-23's three-class scope rule governs new scanner work: a false negative a non-adversarial
  author plausibly writes by accident, an over-refusal that blocks a legitimate real-world
  workflow, and a crash or regression the frozen corpus, the fuzz baseline, or the suite catches.
  Adversarial completeness is out of scope whatever severity a report assigns.

## Contributor commands

Use Python 3.14 or later and run dependency management and project commands through `uv`.

```bash
uv sync --group dev
uv run doc-lattice-shell-lint --help

uv run --group dev pytest
uv run --group dev pytest tests/test_workflow_bodies.py -v
uv run --group dev pytest tests/test_github_ci_shell_scanner.py -x

uv run --group dev ruff check src tests
uv run --group dev ruff format --check src tests
uv run --group dev ty check src
uv run --group dev python scripts/check_typing_boundaries.py src

uv run --group dev python scripts/checkpoint_manifest.py --check

uv run --group dev python scripts/check_guard_inventory.py
uv run --group dev python scripts/check_guard_inventory.py --emit-debt \
  > tests/fixtures/shell_guard_debt.json
uv run --group dev python scripts/guard_witness_sweep.py
uv run --group dev python scripts/guard_witness_sweep.py \
  --trace "eval 'X=\${Y=q}'; eval \"\$X\"lattice"

uv run --group dev python scripts/corpus_differential.py record \
  --scanner-root . --out /tmp/candidate-verdicts.json
uv run --group dev python scripts/corpus_differential.py compare \
  --base /tmp/base-verdicts.json --candidate /tmp/candidate-verdicts.json \
  --base-inventory /tmp/base-revision/tests/fixtures/github_ci_checkpoint/replay_inventory.json \
  --acknowledged tests/fixtures/corpus_differential_acknowledgements.json

uv run python scripts/fuzz_shell_taint.py --self-check
uv run python scripts/fuzz_shell_taint.py \
  --iterations 1200 --seed 1 --baseline tests/fixtures/shell_taint_fuzz_baseline.tsv
```

Nothing here renders color: the CLI writes plain text with `print`, and the suite asserts on exact
bytes. A `FORCE_COLOR` in your shell therefore does not affect this repository, unlike doc-lattice,
whose human output is formatted. Keep it that way; a formatted CLI would make those assertions
environment-dependent.

Pre-commit runs formatting, linting, type and boundary checks, secret detection, and repository
hygiene checks. If a hook changes a file, re-stage it before committing.

### The taint fuzzer

`scripts/fuzz_shell_taint.py` differentially tests the shell taint analysis against real Bash.
It generates run bodies from a compositional grammar, executes each one, and reports every body
Bash runs the authored marker in that the scanner certified. Run `--self-check` first: it validates
the execution oracle in both directions, and a fuzz result means nothing if that fails. The
baseline records the known-failing recipes accepted as disclosed behavior under AD-23 in
[ARCHITECTURE.md](ARCHITECTURE.md), so a run exits non-zero only for a signature outside it.
Unlike the guard inventory and the corpus differential, no CI job or commit hook runs this tool;
it is a contributor-run control, so a scanner or taint change is only checked against it if you
run it.

The baseline is specific to the seed and iteration count it was captured at, which is the seed 1
run above. Other seeds surface further signatures, most of them the same known families, so a clean
gate run is evidence about that seed rather than proof that no unbaselined signature exists. Widen
the search with another seed when a change is broad, and triage what it finds against AD-23's
scope classes. Regenerate the baseline with `--write-baseline` only after that triage, either
because a recorded behavior legitimately changed or because a new signature was accepted as out of
scope; never to silence an untriaged finding and never to absorb another seed's signatures.

To score a hand-written body instead of a generated one, import `Case`, `Recipe`, and `execute`
from that script and pair `execute` with `scan_doc_lattice_invocations`. That is how a suspected
false certification and its control get confirmed before AD-23 triage.

Changes to the taint analysis or the scanner should be checked against this tool as well as
pytest, since the suite pins known behavior while the fuzzer searches for behavior nobody has
pinned yet.

### The guard inventory gate

`scripts/check_guard_inventory.py` gates fail-closed guard identity, described by AD-20 in
[ARCHITECTURE.md](ARCHITECTURE.md). Every guard origin constructs a `GuardRefusal` with a literal
identifier and literal reason, and `tests/guard_witnesses.py` classifies each one by carrying
executable evidence: a script that reaches it through the public scan path, or a rationale plus a
boundary script. Anything unclassified is frozen in `tests/fixtures/shell_guard_debt.json`, which
may only shrink.

A guard must also sit in a function some public entry point of its own module reaches, and its
record covers the controls at its function's call sites, so withdrawing a guard by orphaning or
diverting around its function fails the gate rather than passing silently.

A boundary witness carries a predicate over the evidence its script builds, and that predicate must
read a leaf attribute of the layer that decides the guard's refusal. The gate derives which
attributes those are from the guarded module, so a predicate over unrelated evidence is rejected
however plausible it reads.

When you add or move a guard, add its classification to `tests/guard_witnesses.py`; when adding its
module, add that module to `GUARDED_MODULES` too, and give it
`from __future__ import annotations`. Deferring annotations stores a constructor named as a type
as text, so it cannot be read back out of `__annotations__` or `dataclasses.fields(...)` and
called without naming it. The base-owned comparison discovers guarded modules recursively from the
candidate tree, so an older base checker can validate the new origin.

Regenerate the debt snapshot only when a guard legitimately moves, never to silence a new one: CI
runs the base revision's copy of the checker against your tree and rejects any record the base did
not carry. Regenerate it with `check_guard_inventory.py --emit-debt`, redirected over
`tests/fixtures/shell_guard_debt.json` as the command block above shows; that derives the snapshot
from source rather than editing it, and the suite pins the checked-in file to that output byte for
byte. When you remove a guard, record the identifier and the reason in
`tests/fixtures/shell_guard_retirements.json`; that same base-owned run rejects an origin the base
classified or froze that your tree no longer constructs.

The snapshot was regenerated once, at extraction, because the fingerprints hash import shapes and
the package rename moved 58 of the 65 records by construction. SL-1 records the identity proof for
that run, and that authorization is spent: it licenses no further regeneration, and the rule above
stands unchanged.

### The witness sweep

`scripts/guard_witness_sweep.py` searches for the inputs that classification needs. Its default
sweep drives the replay corpus and fuzzer grammar through the public scan path once per shrunk
cap and prints paste-ready witness rows for the guards still frozen as debt. When a sweep finds
nothing, `--trace SCRIPT` reports which guard-holding functions one candidate reaches at all, so
the next candidate can be aimed one level deeper; add `--trace-all` for the wider view that keeps
the functions between the guards. It classifies nothing on its own: a row it prints is a
candidate, and the suite then holds it to returning that exact identifier.

Classifying a row is two edits, not one. Every row a default sweep prints names a guard that is
currently frozen, so pasting it into `tests/guard_witnesses.py` also means deleting that origin's
record from `tests/fixtures/shell_guard_debt.json`. Leave the record and the gate refuses the
guard as both classified and frozen.

It is a search, not a gate. The default sweep drives thousands of scripts through every
configuration, which is a couple of minutes on an eight-core machine, and printing no rows means
the corpus reached nothing new rather than that anything failed. Configurations are independent, so
the grid is split across one worker process per available CPU; `--jobs` sizes that split and does
not change which reach the merge prefers, with `--jobs 1` running the whole grid in one process.
The split is not quite free of the result: a worker enters the scan from the pool's own call stack,
so a script that only just fits within the interpreter's recursion limit can be scanned under one
split and counted as unparseable under another. A guard you expected a row for and did not get is
worth one `--jobs 1` pass before concluding the corpus cannot reach it.
Ctrl-C stops a split run within a second or two wherever in the run it lands, including while the
grid is still being handed to the workers, and still prints the rows it had. Shrink `--seeds`
and `--iterations` for a quick pass, and use `--all-guards` to see what the corpus reaches at all.
Hand-authored candidates go through `--extra FILE`, a JSON list of scripts added to the corpus,
which refuses rather than drops a candidate longer than `--max-length`, so a shape you aimed with
`--trace` can be swept for the identifier it actually returns.

### The corpus differential

`scripts/corpus_differential.py` replays one fixed corpus through the public scan path once per
revision and reports every script whose verdict differs, in either direction. It is the dynamic
control for the residual AD-20 leaves open, and AD-22 in [ARCHITECTURE.md](ARCHITECTURE.md) owns
what it gates, what a verdict label carries and the four limits it discloses.

Two revisions of one package cannot be imported side by side, so a run is two `record` processes
and one `compare`. The CI job replays the base from a worktree of the protected base revision and
the candidate from the checkout; locally, materialize the other revision anywhere and point
`--scanner-root` at it. Shrink `--seeds` and `--iterations` while iterating, since a full run
replays roughly twenty thousand scripts per side, and pass `--allow-shrunk-corpus` to `compare`,
which otherwise refuses records drawn below the pinned scale. `compare` refuses to run without a
corpus floor. Pass `--base-inventory` with the base revision's replay inventory, or
`--no-corpus-floor` to say out loud that this run has none.
Two records naming the same scanner file are refused as one revision replayed twice.

`record` splits the corpus across one worker process per available CPU, capped at the number of
units it holds. `--jobs` sizes that split and does not change a verdict: the scored rows come back
in corpus order and the record is byte for byte what a serial run writes. `--jobs 1` replays in the
calling process, which is what a profiler or a debugger wants.

The fuzzer builds the corpus for both recordings and imports the scanner at module scope, so a
change that adds a scanner name and draws on it in the same pull request refuses rather than
reports: the base does not carry the name. Land the scanner name first and draw on it in a later
pull request, whose base then carries it. No acknowledgement covers this, since no records were
produced to compare.

Acknowledge an intentional change in `tests/fixtures/corpus_differential_acknowledgements.json`
rather than restoring a verdict you meant to move: an entry names the script digest, both verdicts
and a reason a reviewer can read. Run `compare --acknowledged FILE --write-acknowledgements FILE`
to have the entries written for you, then write each reason, since an entry with an empty reason is
refused. Name the same file on both flags: the written document carries only the reasons the
comparison was handed, so a rewrite of a file the run did not read blanks every reason on it, and
`compare` refuses that rather than doing it.

AD-22 in [ARCHITECTURE.md](ARCHITECTURE.md) owns when an entry is spent, standing, or
unjudgeable, and what each state does to the run.

## Enforced repository rules

- Keep production code compatible with the supported Python version and use `uv`, not ad hoc
  environment or dependency tooling.
- `typing.Any` and `typing.cast` are limited to boundary modules recognized by
  `scripts/check_typing_boundaries.py`. Validate untyped YAML and JSON at those boundaries, then
  pass typed models through the rest of the package.
- Custom exceptions extend `ProjectError`, carry a code, and give actionable context. Do not add
  bare `except Exception` or `except BaseException` catches.
- `cli.py` is the only module that touches the filesystem or the process streams, and
  `shell_taint.py` is pure. Moving an effect across that line is an architecture change; consult
  [ARCHITECTURE.md](ARCHITECTURE.md) first.
- Keep `src/doc_lattice_shell_lint/__init__.py`, `pyproject.toml`, and the first versioned
  CHANGELOG heading synchronized. The release job refuses a tag that disagrees with the packaged
  version, so a mismatch fails the release rather than publishing under it.
- Every frozen artifact under `tests/fixtures/` is a record, not a convenience. The checkpoint
  corpus is pinned byte for byte by `MANIFEST.sha256`, which
  `scripts/checkpoint_manifest.py --check` enforces.
- Ruff uses a 100-character line length. Every module needs a module docstring, and public
  functions use Google-style docstrings. Do not use em dashes in drafted content.

## Testing expectations

- Mirror source modules in tests: `src/doc_lattice_shell_lint/foo.py` maps to `tests/test_foo.py`.
  The ported suites keep their doc-lattice filenames, `tests/test_github_ci_shell_scanner.py` and
  its siblings, because renaming them would make every diff against the source repository
  unreadable for no gain.
- Use `tmp_path` for filesystem tests and keep pure logic testable with synthetic inputs.
- Run a focused test while iterating, then run the complete verification set before handoff.
  The full pytest suite enforces coverage of at least 80 percent.

Two families of stale-looking string literals in the suite are deliberate. Do not "fix" them:

- `tests/test_check_guard_inventory.py` carries 32 synthetic source strings spelling
  `doc_lattice.github_ci`, such as `"from doc_lattice.github_ci import shell_guards\n"`. They are
  AST inputs to the checker, never real imports. The checker matches the guard protocol module by
  its last dotted component, so those strings and this package's real module name resolve
  identically; rewriting them would change nothing except the diff against the source repository.
- `tests/test_guard_witness_sweep.py` lines 1317 and 1639 carry
  `site-packages/doc_lattice/github_ci/...` path literals. They drive refusal paths, and both the
  old and the new spelling refuse, so the literal is inert. It is left as extracted.

For Markdown-only changes, at minimum check that relative links resolve and that
`git diff --check` is clean. For production changes, the complete handoff verification is pytest,
Ruff check and format check, `ty`, typing boundaries, `scripts/check_guard_inventory.py` for any
change under `src/doc_lattice_shell_lint/` or to `tests/guard_witnesses.py` and the guard debt and
retirement fixtures, and the taint fuzzer for any change to the scanner or the taint analysis.

## Style

- No em dashes in drafted content.
- Markdown: one sentence per line where the surrounding document does that.
- Python: ruff and `ty`, configured in `pyproject.toml`.

## Worktree Path Guard

`.claude/settings.json` wires a `PreToolUse` hook (`.claude/hooks/worktree_path_guard.sh`)
that denies Edit/Write/Read/NotebookEdit calls targeting the main checkout while the
session works inside `.claude/worktrees/`. This prevents writes from landing on main and
reads from using the wrong tree. The denial message includes the corrected
worktree-prefixed path; re-issue the call with it. Both files are committed.
`.claude/settings.local.json` stays personal, machine-local territory (gitignored).
