# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-08-05

Extraction release. The CI shell scanner was lifted verbatim out of doc-lattice at commit
`38f00d6`, where it lived as `doc_lattice.github_ci`, into this standalone package. Full history
for the analysis remains in the doc-lattice repository. SL-1 in [ARCHITECTURE.md](ARCHITECTURE.md)
owns the extraction in full.

### Added

- `shell_scanner.py`, `shell_taint.py`, and `shell_guards.py`, extracted verbatim apart from the
  import roots the package rename forced, and flattened out of the `github_ci` subpackage into the
  distribution package.
- `workflow_bodies.py`, a new minimal safe-YAML reader that lifts `jobs.*.steps[*].run` bodies out
  of a workflow document and refuses a document with no jobs table.
- `cli.py`, a new argparse entry point exposing `scan` and `scan-workflow`, with exit code 0 for a
  clean scan, 1 for an input that could not be read or was refused, and 2 for at least one body
  that did not certify.
- The verification tooling, unchanged in substance: `scripts/check_guard_inventory.py`,
  `scripts/guard_witness_sweep.py`, `scripts/corpus_differential.py`,
  `scripts/fuzz_shell_taint.py`, `scripts/checkpoint_manifest.py`,
  `scripts/checkpoint_record_scanner_inputs.py`, `scripts/checkpoint_derive_probe_spans.py`, and
  `scripts/worker_pool.py`. Their layout constants were rewritten to this tree's paths.
- The frozen artifacts: the checkpoint corpus and its `MANIFEST.sha256`, the replay inventory, the
  guard debt and retirement snapshots, the corpus differential acknowledgements, the fuzz
  baseline, and the archived bash-parser benchmark evidence under `docs/research/`.
- The ported test suite, keeping its doc-lattice filenames, plus new suites for the CLI, the
  workflow reader, the CI gates, and this repository's own workflow certification.
- CI gates ported from doc-lattice: guard debt against the protected base revision, the corpus
  differential on pull requests, workflow pinning, and a self-certification test that scans this
  repository's own workflow run bodies with its own scanner.
- Decision records AD-17, AD-18, AD-19, AD-20, AD-22, and AD-23, copied from doc-lattice with
  their original numbering, and SL-1, this repository's own record of the extraction and the
  frozen scope.

### Changed

- The two tests that verified the scanner's option tables against doc-lattice's live Typer CLI
  became snapshot tests. Lockstep verification cannot survive severance; running it would rebuild
  the dependency the extraction removes. The tables are now pinned to
  `tests/fixtures/doc_lattice_cli_grammar.json`, derived from the live CLI at `38f00d6`. Drift in
  doc-lattice's CLI after that commit is disclosed rather than tracked, and the root-option half of
  the check is subset shaped, so it cannot see doc-lattice adding a new root option.
- `tests/fixtures/shell_guard_debt.json` was regenerated exactly once, at extraction. Each record
  carries a fingerprint hashing the guard's import shape, which spells the package root, so the
  rename moved 58 of the 65 by construction. The regeneration ran under an identity proof recorded
  in SL-1: same record count, same origin ids in the same order, zero mismatches on every
  non-fingerprint field, unchanged schema version, and byte-identical documents with the
  fingerprint column removed. That authorization is spent and licenses no further regeneration.
- The release pipeline is tag triggered rather than merge triggered, because doc-lattice's release
  gate scripts were not extracted. The release job asserts that the tagged commit is an ancestor
  of `main`, which the merge-triggered original got for free, and reconciles the tag against the
  packaged version before anything is built. The post-publication smoke step was dropped: its body
  would have to name this distribution, whose name is the marker the lint refuses under an
  unresolved command.

### Notes

- The guard debt and corpus differential gates compare a candidate against the revision it is
  proposed on. This release is the first revision, so both are inert until a base carrying them
  exists; they go live on the first pull request opened after the port merges.
