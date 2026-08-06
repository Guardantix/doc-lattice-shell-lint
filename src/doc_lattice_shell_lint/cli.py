"""Command-line interface for the shell lint.

Two subcommands, both taking one or more paths:

- `scan FILE...` treats each file as a shell script. A single `-` reads the script from stdin and
  reports it as `<stdin>`.
- `scan-workflow FILE...` lifts every `jobs.*.steps[*].run` body out of each workflow and scans
  each one. Every body is scanned as Bash, which over-approximates for the reason
  `workflow_bodies` discloses.

Exit codes are the contract:

- `0`: every scanned body certified.
- `2`: at least one body did not certify, either because a guard stopped the scan or because
  authored marker flow reached an execution sink.
- `1`: an input could not be read, was not UTF-8 text, or was refused as a workflow document,
  which includes a document carrying no jobs table. Nothing was scanned, so a clean exit was
  never available. Usage errors exit with argparse's own status.

Each finding is one line on stdout, `LOCATION: VERDICT GUARD REASON`, where `LOCATION` is the
path for `scan` and `path:job:step` for `scan-workflow`, and `GUARD` is `-` when the verdict
carries no guard identity. Input errors go to stderr. Output is plain text written with `print`,
deliberately unformatted, so a CI log or a pipeline consumer reads the same bytes a terminal does.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from doc_lattice_shell_lint.error_types import ConfigError
from doc_lattice_shell_lint.shell_scanner import scan_doc_lattice_invocations
from doc_lattice_shell_lint.workflow_bodies import iter_run_bodies

_EXIT_OK = 0
_EXIT_INPUT_ERROR = 1
_EXIT_FINDINGS = 2

_STDIN_ARGUMENT = "-"
_STDIN_LOCATION = "<stdin>"

_REFUSAL_LABEL = "guard-refusal"
_MARKER_LABEL = "marker-detected"
_NO_GUARD = "-"


def main(argv: list[str] | None = None) -> int:
    """Run the lint and return the process exit status.

    Args:
        argv: Command-line arguments, or None to read `sys.argv`.

    Returns:
        The exit status this module's docstring defines.
    """
    arguments = _build_parser().parse_args(argv)
    if arguments.command == "scan":
        return _scan_scripts(arguments.paths)
    return _scan_workflows(arguments.paths)


def _build_parser() -> argparse.ArgumentParser:
    """Return the argument parser for both subcommands.

    Returns:
        A parser whose namespace carries `command` and `paths`.
    """
    parser = argparse.ArgumentParser(
        prog="doc-lattice-shell-lint",
        description="Report doc-lattice invocations a bounded Bash scan cannot certify.",
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    scan = subcommands.add_parser("scan", help="Scan each file as a shell script.")
    scan.add_argument(
        "paths",
        nargs="+",
        metavar="FILE",
        help="Shell script paths. A single - reads the script from stdin.",
    )
    workflow = subcommands.add_parser("scan-workflow", help="Scan every run body in each workflow.")
    workflow.add_argument("paths", nargs="+", metavar="FILE", help="Workflow paths.")
    return parser


def _scan_scripts(paths: list[str]) -> int:
    """Scan each path as one shell script.

    Args:
        paths: Script paths, where a single `-` names stdin.

    Returns:
        The exit status this module's docstring defines.
    """
    found = False
    for raw in paths:
        try:
            script = _read_script(raw)
        except (OSError, UnicodeDecodeError) as error:
            return _report_input_error(raw, error)
        location = _STDIN_LOCATION if raw == _STDIN_ARGUMENT else raw
        found = _report_finding(location, script) or found
    return _EXIT_FINDINGS if found else _EXIT_OK


def _scan_workflows(paths: list[str]) -> int:
    """Scan every run body each workflow carries.

    Args:
        paths: Workflow paths.

    Returns:
        The exit status this module's docstring defines.
    """
    found = False
    for raw in paths:
        try:
            bodies = list(iter_run_bodies(Path(raw), Path(raw).read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError) as error:
            return _report_input_error(raw, error)
        except ConfigError as error:
            print(str(error), file=sys.stderr)
            return _EXIT_INPUT_ERROR
        for body in bodies:
            location = f"{body.path}:{body.job_id}:{body.step_index}"
            found = _report_finding(location, body.run) or found
    return _EXIT_FINDINGS if found else _EXIT_OK


def _read_script(raw: str) -> str:
    """Return the script text one argument names.

    Args:
        raw: A path, or `-` for stdin.

    Returns:
        The script text.

    Raises:
        OSError: The path could not be read.
        UnicodeDecodeError: The file's bytes are not UTF-8 text.
    """
    if raw == _STDIN_ARGUMENT:
        return sys.stdin.read()
    return Path(raw).read_text(encoding="utf-8")


def _report_finding(location: str, script: str) -> bool:
    """Scan one body and print its finding line when it did not certify.

    Args:
        location: The position to name in the finding line.
        script: The shell source to scan.

    Returns:
        Whether the body produced a finding.
    """
    result = scan_doc_lattice_invocations(script)
    reason = result.incomplete_reason
    if reason is None:
        return False
    identifier = result.guard_id
    if identifier is None:
        print(f"{location}: {_MARKER_LABEL} {_NO_GUARD} {reason}")
    else:
        print(f"{location}: {_REFUSAL_LABEL} {identifier} {reason}")
    return True


def _report_input_error(raw: str, error: OSError | UnicodeDecodeError) -> int:
    """Print an unreadable input to stderr and return the input-error status.

    Args:
        raw: The argument that could not be read.
        error: The failure the read raised, either a filesystem error or undecodable bytes.

    Returns:
        The input-error exit status.
    """
    print(f"cannot read {raw}: {error}", file=sys.stderr)
    return _EXIT_INPUT_ERROR
