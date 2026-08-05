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
    # Mirrors the excised lockstep guard: every root option the CLI exposed at the extraction
    # commit must be classified by the scanner, or an unclassified option would fail closed on
    # real repository workflows.
    option_names = set(_GRAMMAR["root_options"])
    covered = (
        shell_scanner._DOC_LATTICE_ROOT_OPTIONS
        | shell_scanner._DOC_LATTICE_NON_COMMAND_ROOT_OPTIONS
    )

    assert option_names, "expected the snapshot to record at least one Typer root option"
    assert option_names <= covered


def test_scanner_reconcile_grammar_matches_snapshot():
    # Mirrors the excised lockstep guard: the reconcile grammar was pinned by equality in both
    # directions, so a table that gains or loses an option against the snapshot fails.
    assert set(_GRAMMAR["reconcile_options_with_arguments"]) == (
        shell_scanner._RECONCILE_OPTIONS_WITH_ARGUMENTS
    )
    assert set(_GRAMMAR["reconcile_flags"]) == shell_scanner._RECONCILE_FLAGS
