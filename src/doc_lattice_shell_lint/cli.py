"""Placeholder command-line interface.

Task 7 of the scanner port plan replaces this module with the real argparse CLI. It exists only
so the package keeps a working console-script entry point, and it depends on nothing outside the
standard library.
"""


def main(argv: list[str] | None = None) -> int:
    """Do nothing and report success.

    Args:
        argv: Command-line arguments. The placeholder ignores them; the ported CLI parses them.

    Returns:
        Zero, always.
    """
    del argv
    return 0
