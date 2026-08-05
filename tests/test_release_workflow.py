"""Contract tests for release and PyPI publishing automation.

Ported from doc-lattice, whose AD-7 splits a release into a privileged job that fixes the source
identity, an unprivileged job that builds from it, and a credentialed job that runs no repository
code. The trigger differs here: doc-lattice cuts a tag from a merge, while this package is
released by pushing the tag itself, so the job below reconciles the tag it was given with the
packaged version instead of deriving one, and asserts the ancestry a merge-triggered run had for
free.
"""

from pathlib import Path
from typing import Any

from ruamel.yaml import YAML

_ROOT = Path(__file__).resolve().parents[1]
_WORKFLOW = YAML(typ="safe").load((_ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))
_CHECKOUT = "actions/checkout@11d5960a326750d5838078e36cf38b85af677262"
_UPLOAD_ARTIFACT = "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02"
_DOWNLOAD_ARTIFACT = "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093"
_PYPI_PUBLISH = "pypa/gh-action-pypi-publish@cef221092ed1bacb1cc03d23a2d87d1d172e277b"
_ARTIFACT_NAME = "release-distributions"
_ANCESTRY = "Refuse a tag that names a commit never merged to main"
_RECONCILE = "Reconcile the tag with the packaged version"


def _named_step(job: dict[str, Any], name: str) -> dict[str, Any]:
    return next(step for step in job["steps"] if step.get("name") == name)


def _step_index(job: dict[str, Any], name: str) -> int:
    return next(index for index, step in enumerate(job["steps"]) if step.get("name") == name)


def test_the_workflow_runs_on_the_tag_that_triggers_a_release() -> None:
    # The release chain is gated on `refs/tags/v`, which never arrives if the workflow itself does
    # not subscribe to tag pushes. Dropping the filter would leave every job below unreachable
    # while every test here still passed.
    assert _WORKFLOW["on"]["push"]["tags"] == ["v*"]


def test_release_runs_only_for_a_version_tag() -> None:
    release = _WORKFLOW["jobs"]["release"]

    assert release["if"] == "startsWith(github.ref, 'refs/tags/v')"


def test_release_waits_for_every_gate_that_runs_on_a_push() -> None:
    # A tag push runs the same gates a branch push does, and the release is what they are for.
    # `corpus-differential` is deliberately absent: it is skipped outside a pull request, and a
    # skipped job in `needs` skips its dependents with it.
    release = _WORKFLOW["jobs"]["release"]

    assert set(release["needs"]) == {
        "code-quality",
        "tests",
        "security-scan",
        "secret-scan",
        "guard-debt",
    }


def test_release_exposes_publish_coordination_outputs() -> None:
    release = _WORKFLOW["jobs"]["release"]

    assert release["permissions"] == {"contents": "write"}
    assert release["outputs"] == {
        "tag": "${{ steps.target.outputs.tag }}",
        "version": "${{ steps.target.outputs.version }}",
    }


def test_a_tag_that_never_merged_to_main_is_refused() -> None:
    # The gates in `needs` all report on the tree the tag points at, and none of them establishes
    # that the tree ever merged. `guard-debt` in particular resolves an empty base for a newly
    # created ref and goes green having compared nothing, so its slot is satisfied by a no-op.
    # Without this step anyone able to push a tag could release a branch that never merged.
    ancestry = _named_step(_WORKFLOW["jobs"]["release"], _ANCESTRY)

    assert "set -euo pipefail" in ancestry["run"]
    assert 'git merge-base --is-ancestor "$GITHUB_SHA" origin/main' in ancestry["run"]
    assert "refusing to release" in ancestry["run"]


def test_the_ancestry_check_fetches_the_branch_it_compares_against() -> None:
    # `origin/main` is only a resolvable ref if it was fetched. Left to whatever the checkout
    # happened to bring down, a missing remote-tracking ref would fail this step for the wrong
    # reason on a good tag, and any change to the checkout's depth would silently decide it.
    ancestry = _named_step(_WORKFLOW["jobs"]["release"], _ANCESTRY)

    assert "git fetch --no-tags origin +refs/heads/main:refs/remotes/origin/main" in ancestry["run"]


def test_the_ancestry_check_runs_before_the_release_spends_anything() -> None:
    # Every step after it acts on the tag: the version reconciliation, the GitHub Release, and
    # through the outputs, the build and the publish. A tag this refuses must reach none of them.
    release = _WORKFLOW["jobs"]["release"]

    assert _step_index(release, _ANCESTRY) < _step_index(release, _RECONCILE)


def test_the_tag_is_reconciled_with_the_packaged_version_before_anything_is_built() -> None:
    # Nothing else compares the two. A tag that disagrees with the packaged version would publish
    # a distribution under a number no tag in this repository points at, and the tag is the whole
    # source identity the build below is pinned to.
    target = _named_step(_WORKFLOW["jobs"]["release"], _RECONCILE)

    assert target["id"] == "target"
    assert target["env"] == {"TAG": "${{ github.ref_name }}"}
    assert "set -euo pipefail" in target["run"]
    assert 'if [ "$TAG" != "v$version" ]; then' in target["run"]
    assert "refusing to release" in target["run"]
    assert 'echo "tag=$TAG" >> "$GITHUB_OUTPUT"' in target["run"]


def test_the_reconciliation_reads_the_version_the_build_will_publish() -> None:
    # Read from the packaging metadata the build itself reads rather than from a mirror of it,
    # so the two cannot disagree while the check passes.
    target = _named_step(_WORKFLOW["jobs"]["release"], _RECONCILE)

    assert "pyproject.toml" in target["run"]
    assert '["project"]["version"]' in target["run"]


def test_github_release_creation_is_idempotent() -> None:
    # A re-run of an already released tag must neither fail on the release it created a moment
    # ago nor overwrite notes somebody has edited since.
    notes = _named_step(_WORKFLOW["jobs"]["release"], "Publish release notes")["run"]

    assert 'gh release view "${TAG}"' in notes
    assert 'gh release create "${TAG}"' in notes
    assert "--verify-tag" in notes


def test_build_job_uses_exact_tag_without_oidc() -> None:
    build = _WORKFLOW["jobs"]["build-release"]

    assert build["needs"] == "release"
    assert build["permissions"] == {"contents": "read"}
    assert "id-token" not in build["permissions"]
    checkout = build["steps"][0]
    assert checkout["uses"] == _CHECKOUT
    assert checkout["with"]["ref"] == "${{ needs.release.outputs.tag }}"


def test_build_job_builds_validates_and_uploads_one_artifact() -> None:
    build = _WORKFLOW["jobs"]["build-release"]

    assert _named_step(build, "Build distributions")["run"] == "uv build"
    assert _named_step(build, "Validate distributions")["run"] == (
        "uvx --from twine twine check dist/*"
    )
    upload = _named_step(build, "Upload distributions")
    assert sum(step.get("uses") == _UPLOAD_ARTIFACT for step in build["steps"]) == 1
    assert upload["uses"] == _UPLOAD_ARTIFACT
    assert upload["with"] == {
        "name": _ARTIFACT_NAME,
        "path": "dist/",
        "if-no-files-found": "error",
    }


def test_publish_job_is_oidc_only_and_waits_for_build() -> None:
    publish = _WORKFLOW["jobs"]["publish"]

    assert publish["needs"] == ["release", "build-release"]
    assert publish["environment"] == "pypi"
    assert publish["permissions"] == {"id-token": "write"}


def test_publish_job_only_downloads_and_publishes_pinned_artifact() -> None:
    publish = _WORKFLOW["jobs"]["publish"]

    assert len(publish["steps"]) == 2
    download, upload = publish["steps"]
    assert download["name"] == "Download distributions"
    assert download["uses"] == _DOWNLOAD_ARTIFACT
    assert download["with"] == {"name": _ARTIFACT_NAME, "path": "dist/"}
    assert upload["name"] == "Publish distributions to PyPI"
    assert upload["uses"] == _PYPI_PUBLISH
    assert upload["with"]["skip-existing"] is True
    assert all("run" not in step for step in publish["steps"])
