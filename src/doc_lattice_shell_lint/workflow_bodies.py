"""Minimal reader that lifts `jobs.*.steps[*].run` bodies out of a workflow document.

This is a deliberately small safe-YAML reader, not a workflow model. It yields every `run` scalar
it finds under `jobs.*.steps[*]` and nothing else. It does not resolve `shell:`, workflow or job
defaults, matrices, expressions, or any other runner semantics, so every body it yields is handed
to the scanner as Bash.

That over-approximates: a `shell: python` step is extracted and scanned as Bash too. For an
accident lint the loud direction is the safe one, and the limitation is disclosed rather than
fixed. Growing this module toward a full workflow model is out of scope; if a caller needs runner
semantics, it needs a different reader, not a larger one here.

Malformed input is refused rather than skipped. Anything that is not a mapping where the workflow
schema requires one raises `ConfigError` naming the offending path, so a file handed to the lint
by mistake reports itself instead of certifying vacuously.

A workflow has to have a jobs table, so a document carrying no `jobs` key is not a workflow and is
refused too. Without that rule an `action.yml`, a compose file or any other mapping document would
scan clean, which is exactly the vacuous certification the paragraph above disclaims. An explicit
`jobs:` with a null value is refused on the same ground: a null jobs table is no more scannable
than an absent one, and reading it as "no jobs" would let a truncated or half-edited workflow
certify. A `jobs` that is a mapping with no entries is a different statement, a table that is
present and empty, and yields nothing.

The shapes that legitimately carry no run body, an empty `jobs` mapping and a job without `steps`,
yield nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ruamel.yaml import YAML, YAMLError

from doc_lattice_shell_lint.error_types import ConfigError

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path


@dataclass(frozen=True, slots=True)
class RunBody:
    """One `run` scalar together with the position it was read from.

    Attributes:
        path: The workflow path the body was read from, as the caller spelled it.
        job_id: The key under `jobs` that owns the step.
        step_index: The step's position in its job's `steps` sequence, counting steps that carry
            no `run` body.
        run: The run body verbatim, with the block scalar's own trailing newline preserved.
    """

    path: str
    job_id: str
    step_index: int
    run: str


def iter_run_bodies(path: Path, text: str) -> Iterator[RunBody]:
    """Yield every `jobs.*.steps[*].run` body in one workflow document.

    Args:
        path: The workflow path, recorded on each record and named in refusals. The file is not
            read here; the caller supplies its text.
        text: The workflow document's text.

    Yields:
        One record per `run` scalar, in document order.

    Raises:
        ConfigError: The document does not parse, carries no jobs table, or its `jobs`, a job, a
            step, or a `run` value is not the shape the workflow schema requires.
    """
    location = str(path)
    document = _load_document(location, text)
    if not isinstance(document, dict):
        raise ConfigError(f"{location}: workflow document is not a mapping")
    jobs = document.get("jobs")
    if jobs is None:
        raise ConfigError(f"{location}: workflow document carries no 'jobs' table")
    if not isinstance(jobs, dict):
        raise ConfigError(f"{location}: 'jobs' is not a mapping")
    for job_id, job in jobs.items():
        yield from _iter_job_bodies(location, str(job_id), job)


def _load_document(location: str, text: str) -> object:
    """Parse one workflow document with the safe loader.

    The result is deliberately typed as `object`. Every shape this module depends on is checked
    with `isinstance` by the caller, so no untyped value flows past this boundary.

    Args:
        location: The workflow path, named in refusals.
        text: The workflow document's text.

    Returns:
        The parsed document, of whatever shape the text carried.

    Raises:
        ConfigError: The text does not parse as YAML.
    """
    yaml = YAML(typ="safe")
    try:
        return yaml.load(text)
    except YAMLError as error:
        raise ConfigError(f"{location}: cannot parse workflow YAML: {error}") from error


def _iter_job_bodies(location: str, job_id: str, job: object) -> Iterator[RunBody]:
    """Yield every run body one job's steps carry.

    Args:
        location: The workflow path, recorded on each record and named in refusals.
        job_id: The key under `jobs` that owns these steps.
        job: The job's parsed value, validated here rather than by the caller.

    Yields:
        One record per `run` scalar in the job, in step order.

    Raises:
        ConfigError: The job, its `steps`, one step, or one `run` value is not the shape the
            workflow schema requires.
    """
    if not isinstance(job, dict):
        raise ConfigError(f"{location}: job '{job_id}' is not a mapping")
    steps = job.get("steps")
    if steps is None:
        return
    if not isinstance(steps, list):
        raise ConfigError(f"{location}: job '{job_id}' has a non-sequence 'steps'")
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ConfigError(f"{location}: job '{job_id}' step {index} is not a mapping")
        run = step.get("run")
        if run is None:
            continue
        if not isinstance(run, str):
            raise ConfigError(f"{location}: job '{job_id}' step {index} has a non-string 'run'")
        yield RunBody(path=location, job_id=job_id, step_index=index, run=run)
