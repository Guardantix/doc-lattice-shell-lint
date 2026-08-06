"""Tests for the CLI."""

from pathlib import Path

import pytest

from doc_lattice_shell_lint import cli

# A marker-bearing command the scanner cannot certify as a doc-lattice invocation. Taken from the
# ported guard suite's refusal case, so the guard identifier it prints is a pinned one.
REFUSED_SCRIPT = 'X="doc-lattice reconcile"; eval "$X"\n'
REFUSED_GUARD_ID = "scanner.marker.non-invocation-command"

# Authored marker flow reaching an execution sink. This verdict carries no guard identity.
MARKER_SCRIPT = "X=safe; eval 'if true; then X=doc-; fi'; eval \"$X\"lattice\n"

CLEAN_WORKFLOW = """\
name: CI
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: echo hello
"""

MARKER_WORKFLOW = """\
name: CI
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo hello
      - run: X="doc-lattice reconcile"; eval "$X"
"""


def write(tmp_path: Path, name: str, text: str) -> str:
    """Write a file under tmp_path and return its path as the CLI would receive it."""
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_scan_certified_script_exits_zero(tmp_path, capsys):
    target = write(tmp_path, "clean.sh", "echo hello\n")

    assert cli.main(["scan", target]) == 0
    assert capsys.readouterr().out == ""


def test_scan_certified_doc_lattice_invocation_exits_zero(tmp_path):
    target = write(tmp_path, "invoke.sh", "uv run doc-lattice reconcile --dry-run\n")

    assert cli.main(["scan", target]) == 0


def test_scan_refused_script_exits_two_and_prints_the_guard_id(tmp_path, capsys):
    target = write(tmp_path, "refused.sh", REFUSED_SCRIPT)

    assert cli.main(["scan", target]) == 2

    out = capsys.readouterr().out
    assert out.startswith(f"{target}: guard-refusal {REFUSED_GUARD_ID} ")
    assert out.endswith("\n")
    assert len(out.splitlines()) == 1


def test_scan_marker_flow_exits_two_without_a_guard_id(tmp_path, capsys):
    target = write(tmp_path, "marker.sh", MARKER_SCRIPT)

    assert cli.main(["scan", target]) == 2

    out = capsys.readouterr().out
    assert out.startswith(f"{target}: marker-detected - ")
    assert REFUSED_GUARD_ID not in out


def test_scan_reports_every_file_it_was_given(tmp_path, capsys):
    clean = write(tmp_path, "clean.sh", "echo hello\n")
    refused = write(tmp_path, "refused.sh", REFUSED_SCRIPT)
    marker = write(tmp_path, "marker.sh", MARKER_SCRIPT)

    assert cli.main(["scan", clean, refused, marker]) == 2

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    assert lines[0].startswith(f"{refused}: ")
    assert lines[1].startswith(f"{marker}: ")


def test_scan_reads_stdin_for_a_dash(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", _FakeStdin(REFUSED_SCRIPT))

    assert cli.main(["scan", "-"]) == 2
    assert capsys.readouterr().out.startswith("<stdin>: guard-refusal ")


def test_scan_missing_file_exits_one(tmp_path, capsys):
    missing = str(tmp_path / "absent.sh")

    assert cli.main(["scan", missing]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert missing in captured.err


def test_scan_undecodable_file_exits_one(tmp_path, capsys):
    target = tmp_path / "binary.sh"
    target.write_bytes(b"\xff\xfe\x00echo hello\n")

    assert cli.main(["scan", str(target)]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert str(target) in captured.err


def test_scan_workflow_undecodable_file_exits_one(tmp_path, capsys):
    target = tmp_path / "binary.yml"
    target.write_bytes(b"\xff\xfe\x00jobs:\n")

    assert cli.main(["scan-workflow", str(target)]) == 1
    assert str(target) in capsys.readouterr().err


def test_scan_workflow_clean_exits_zero(tmp_path, capsys):
    target = write(tmp_path, "ci.yml", CLEAN_WORKFLOW)

    assert cli.main(["scan-workflow", target]) == 0
    assert capsys.readouterr().out == ""


def test_scan_workflow_flags_only_the_marker_bearing_step(tmp_path, capsys):
    target = write(tmp_path, "ci.yml", MARKER_WORKFLOW)

    assert cli.main(["scan-workflow", target]) == 2

    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith(f"{target}:build:1: guard-refusal {REFUSED_GUARD_ID} ")


def test_scan_workflow_missing_file_exits_one(tmp_path, capsys):
    missing = str(tmp_path / "absent.yml")

    assert cli.main(["scan-workflow", missing]) == 1
    assert missing in capsys.readouterr().err


def test_scan_workflow_malformed_yaml_exits_one(tmp_path, capsys):
    target = write(tmp_path, "broken.yml", "jobs: [unterminated\n")

    assert cli.main(["scan-workflow", target]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert target in captured.err


def test_scan_workflow_document_without_jobs_exits_one(tmp_path, capsys):
    target = write(tmp_path, "action.yml", "name: Composite\nruns:\n  using: composite\n")

    assert cli.main(["scan-workflow", target]) == 1

    captured = capsys.readouterr()
    assert captured.out == ""
    assert target in captured.err


def test_scan_workflow_empty_jobs_mapping_exits_zero(tmp_path, capsys):
    target = write(tmp_path, "ci.yml", "name: CI\njobs: {}\n")

    assert cli.main(["scan-workflow", target]) == 0

    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_scan_workflow_non_mapping_document_exits_one(tmp_path, capsys):
    target = write(tmp_path, "list.yml", "- one\n- two\n")

    assert cli.main(["scan-workflow", target]) == 1
    assert target in capsys.readouterr().err


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as excinfo:
        cli.main(["--help"])

    assert excinfo.value.code == 0
    assert "scan-workflow" in capsys.readouterr().out


def test_missing_subcommand_is_a_usage_error():
    with pytest.raises(SystemExit) as excinfo:
        cli.main([])

    assert excinfo.value.code == 2


class _FakeStdin:
    """A stdin stand-in that returns one canned script."""

    def __init__(self, text: str) -> None:
        self._text = text

    def read(self) -> str:
        return self._text
