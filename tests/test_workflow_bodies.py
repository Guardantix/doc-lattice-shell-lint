"""Tests for the workflow run-body extractor."""

from pathlib import Path

import pytest

from doc_lattice_shell_lint.error_types import ConfigError
from doc_lattice_shell_lint.workflow_bodies import RunBody, iter_run_bodies

TWO_JOBS = """\
name: CI
on: [push]
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Block scalar
        run: |
          echo one
          echo two
      - uses: actions/checkout@v4
      - run: echo three
  reusable:
    uses: ./.github/workflows/other.yml
"""


def test_yields_one_record_per_run_scalar():
    bodies = list(iter_run_bodies(Path("ci.yml"), TWO_JOBS))

    assert bodies == [
        RunBody(path="ci.yml", job_id="build", step_index=0, run="echo one\necho two\n"),
        RunBody(path="ci.yml", job_id="build", step_index=2, run="echo three"),
    ]


def test_step_index_counts_steps_without_a_run_body():
    bodies = list(iter_run_bodies(Path("ci.yml"), TWO_JOBS))

    assert [body.step_index for body in bodies] == [0, 2]


def test_record_is_frozen():
    # Asserted through the dataclass parameters rather than an assignment, so the type checker
    # the pre-commit hook runs over this suite reads the same guarantee the test does.
    assert RunBody.__dataclass_params__.frozen


def test_record_carries_the_path_it_was_read_from():
    bodies = list(iter_run_bodies(Path("workflows/release.yml"), TWO_JOBS))

    assert {body.path for body in bodies} == {"workflows/release.yml"}


def test_empty_jobs_mapping_yields_nothing():
    assert list(iter_run_bodies(Path("ci.yml"), "name: CI\njobs: {}\n")) == []


def test_missing_jobs_raises_config_error():
    # A mapping document with no jobs table is not a workflow, so it is refused rather than
    # certified vacuously. An action.yml or a compose file handed to the lint lands here.
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("action.yml"), "name: Composite\nruns:\n  using: composite\n"))

    assert "action.yml" in str(excinfo.value)
    assert "jobs" in str(excinfo.value)


def test_null_jobs_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "name: CI\njobs:\n"))

    assert "ci.yml" in str(excinfo.value)
    assert "jobs" in str(excinfo.value)


def test_job_without_steps_yields_nothing():
    document = "jobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n"

    assert list(iter_run_bodies(Path("ci.yml"), document)) == []


def test_non_mapping_document_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "- one\n- two\n"))

    assert "ci.yml" in str(excinfo.value)
    assert excinfo.value.code == "CONFIG_ERROR"


def test_empty_document_raises_config_error():
    with pytest.raises(ConfigError):
        list(iter_run_bodies(Path("ci.yml"), ""))


def test_unparseable_yaml_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs: [unterminated\n"))

    assert "ci.yml" in str(excinfo.value)


def test_non_mapping_jobs_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs: [build]\n"))

    assert "jobs" in str(excinfo.value)


def test_non_mapping_job_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs:\n  build: ubuntu\n"))

    assert "build" in str(excinfo.value)


def test_non_sequence_steps_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs:\n  build:\n    steps: echo one\n"))

    assert "build" in str(excinfo.value)


def test_non_mapping_step_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs:\n  build:\n    steps:\n      - echo one\n"))

    assert "build" in str(excinfo.value)


def test_non_string_run_raises_config_error():
    with pytest.raises(ConfigError) as excinfo:
        list(iter_run_bodies(Path("ci.yml"), "jobs:\n  build:\n    steps:\n      - run: 12\n"))

    assert "build" in str(excinfo.value)
