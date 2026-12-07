import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

PREDICATE = "https://slsa.dev/provenance/v1"


def workspace_file(workspace, value):
    path = (workspace / value).resolve()
    if not value or Path(value).is_absolute() or not path.is_relative_to(workspace) or not path.is_file():
        raise ValueError("Expected a workspace-relative regular file.")
    return path


def verify(report):
    workspace = Path(os.environ["VERIFY_WORKSPACE"]).resolve()
    artifact = workspace_file(workspace, os.environ["ARTIFACT"])
    bundle = workspace_file(workspace, os.environ["BUNDLE"])

    repo = os.environ["SOURCE_REPOSITORY"]
    workflow = os.environ["SIGNER_WORKFLOW"]
    ref = os.environ["SOURCE_REF"]
    commit = os.environ["SOURCE_COMMIT"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Expected an approved repository in owner/repo form.")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/\.github/workflows/[A-Za-z0-9_.-]+\.ya?ml", workflow):
        raise ValueError("Expected an approved workflow path.")
    if not ref.startswith(("refs/heads/", "refs/tags/")) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected a full branch or tag ref and a full source commit SHA.")

    with artifact.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    report.update(
        artifact=artifact.relative_to(workspace).as_posix(),
        sha256=digest,
        policy={
            "source_repository": repo,
            "signer_workflow": workflow,
            "source_ref": ref,
            "source_commit": commit,
            "predicate_type": PREDICATE,
            "github_hosted_runner_required": True,
        },
    )

    result = subprocess.run(
        [
            "gh", "attestation", "verify", str(artifact),
            "--hostname", "github.com",
            "--bundle", str(bundle),
            "--repo", repo,
            "--signer-workflow", workflow,
            "--source-ref", ref,
            "--source-digest", commit,
            "--predicate-type", PREDICATE,
            "--deny-self-hosted-runners",
            "--format", "json",
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    report["verifier_exit_code"] = result.returncode
    if result.returncode:
        report["status"] = "verification_failed"
        return
    evidence = json.loads(result.stdout)
    if not isinstance(evidence, list) or not evidence:
        raise ValueError("Verifier returned no attestation evidence.")
    report.update(status="verified", verification=evidence)


def main():
    report = {"schema_version": 1, "status": "error"}
    try:
        verify(report)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        report["error"] = type(error).__name__

    path = Path(os.environ["VERIFY_REPORT"])
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"Release verification: {report['status']}")
    return 0 if report["status"] == "verified" else 1


if __name__ == "__main__":
    raise SystemExit(main())
