"""Tests for the CLI."""

from doc_lattice_shell_lint.cli import main


def test_main_returns_zero():
    assert main([]) == 0
