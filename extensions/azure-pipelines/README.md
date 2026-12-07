# Signed Release Verifier for Azure Pipelines

Verify an artifact against a GitHub build attestation and a release policy you supply. The task requires Python 3.11+ and a trusted GitHub CLI with `gh attestation verify` support on the Azure Pipelines agent. It expects a release artifact and its GitHub-issued signed Sigstore bundle under `$(Pipeline.Workspace)`. Configure the repository, workflow, ref, and commit from your approved release policy.

## Package and install

1. Set `publisher` in `vss-extension.json` to your Visual Studio Marketplace publisher ID.
2. From this directory, run `tfx extension create --manifest-globs vss-extension.json` using Microsoft's `tfx-cli`.
3. Upload the generated VSIX as a private Azure DevOps extension in Visual Studio Marketplace. Share it with your Azure DevOps organization, then install it there.

## Pipeline step

Place this after the step that downloads both files into the pipeline workspace. Set the approved values for your release.

```yaml
- task: VerifySignedRelease@0
  name: verifyRelease
  inputs:
    artifact: 'release/product.tar.gz'
    bundle: 'release/product.tar.gz.sigstore.json'
    sourceRepository: 'OWNER/REPO'
    signerWorkflow: 'OWNER/REPO/.github/workflows/release.yml'
    sourceRef: 'refs/tags/v1.0.0'
    sourceCommit: '$(ApprovedReleaseCommit)'
```

The step fails if verification fails. Its `$(verifyRelease.report)` output points to the JSON report on the current agent. Publish that file from the same job if you need to retain it.

The CircleCI AWF build on the base branch publishes a binary and a SHA-256 checksum. This task requires signed GitHub build provenance.
