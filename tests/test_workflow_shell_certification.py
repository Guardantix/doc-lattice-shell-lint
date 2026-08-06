"""Every run body in this repository's own workflows must certify under the scanner.

Carried over from doc-lattice's workflow shell certification (AD-17): a repository that ships a
marker-detecting lint must keep its own workflows certifiable, so an uncertified form never
lands as an example.
"""

from pathlib import Path

from doc_lattice_shell_lint.shell_scanner import direct_doc_lattice_invocations
from doc_lattice_shell_lint.workflow_bodies import iter_run_bodies

_WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def test_all_workflow_run_bodies_certify():
    paths = sorted(_WORKFLOWS.glob("*.yml")) + sorted(_WORKFLOWS.glob("*.yaml"))
    assert paths, "no workflows found; the glob root is wrong"
    for path in paths:
        for body in iter_run_bodies(path, path.read_text(encoding="utf-8")):
            direct_doc_lattice_invocations(
                body.run, context=f"{body.path}:{body.job_id}:{body.step_index}"
            )
