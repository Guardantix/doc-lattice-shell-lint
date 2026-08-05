# Build Log

## 2026-08-05 -- Scanner extracted from doc-lattice

The CI shell scanner was lifted whole out of doc-lattice at commit `38f00d6` into this repository,
in eleven tasks on branch `port-scanner`.

What moved: `shell_scanner.py`, `shell_taint.py`, and `shell_guards.py`, flattened out of the
`doc_lattice.github_ci` subpackage into a flat `doc_lattice_shell_lint` package; the eight
verification and checkpoint scripts; every frozen fixture, corpus, baseline, and research
artifact; and the test suite, which keeps its original filenames. The only rewrites in moved files
were import roots and layout constants, enumerated in the port plan's rewrite table under
`docs/superpowers/plans/`.

What is new here: `workflow_bodies.py`, a minimal safe-YAML run-body reader; `cli.py`, exposing
`scan` and `scan-workflow`; the CI gates rebuilt against this tree's paths; and a test that scans
this repository's own workflow run bodies with its own scanner, which is the reason those bodies
reach the package through `env:` indirection rather than by name.

Three things did not survive verbatim, each recorded in SL-1: the two CLI lockstep tests became a
frozen grammar snapshot, the guard debt snapshot's fingerprint column was regenerated once under
an identity proof, and the release pipeline became tag triggered with an ancestry gate standing in
for what the merge trigger gave doc-lattice for free.

Suite at the end of the port: 4123 tests passing.
