# doc-lattice-shell-lint Roadmap

This document is near empty by design.

SL-2 in [ARCHITECTURE.md](ARCHITECTURE.md) owns this scanner's frozen scope, adopting the freeze
AD-23 first recorded in doc-lattice; SL-1 records that the extraction did not reopen it. There is
no feature backlog, and there is not meant to be one.

## Release cadence

Approximately never. A release happens when one of SL-2's three classes forces a change: a false
negative a non-adversarial author plausibly writes by accident, an over-refusal that blocks a
legitimate real-world workflow, or a crash or regression the frozen corpus, the fuzz baseline, or
the suite catches. Dependency and interpreter maintenance is the other reason, and it is the more
likely one.

## Out of scope, permanently

- **Deeper shell modeling for adversarial completeness.** SL-2 owns this. The scanner is an
  accident lint; soundness against an author who can edit workflows is a non-goal, and no amount
  of shell modeling reaches it.
- **Generalizing the marker.** `doc[-_.]+lattice` is hardcoded. The frozen corpus, the fuzz
  baseline, the guard debt snapshot, and every guard witness are keyed to it. A configurable
  subject would invalidate the artifacts that make the freeze checkable, so it would be a rename
  into a different tool rather than a feature here. SL-1 records that as part of the extraction
  decision.
- **Tracking doc-lattice's CLI.** The grammar snapshot is frozen at `38f00d6` and drift is
  disclosed, not followed. A maintainer re-deriving the fixture against a newer doc-lattice is a
  deliberate act, not a gate.

## If a successor is ever wanted

The recorded alternative is a scanner built on an external Bash parser such as `shfmt`. The
evidence is archived in `docs/research/2026-07-bash-parser-benchmark/`, and the evaluation, which
was doc-lattice issue #100, concluded in favor of retaining this implementation. The checkpoint
corpus under `tests/fixtures/github_ci_checkpoint/` is that evaluation's frozen predeclaration
record and is preserved as history. If a successor is ever revisited, it belongs here rather than
in doc-lattice, which is part of why this package was extracted. Nothing about that is planned.
