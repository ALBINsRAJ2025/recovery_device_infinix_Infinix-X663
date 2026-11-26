---
name: X663 GitHub Actions
description: Design and review reproducible TWRP 12.1 GitHub Actions builds for the X663 without exposing secrets
---

# X663 GitHub Actions

Use this skill when planning or reviewing CI for the X663 TWRP build. Do not create the final pipeline until the device tree and build target are validated.

## Required Inputs

- Verified TWRP 12.1 source repository and branch.
- Verified device-tree repository and branch.
- Confirmed lunch target and build variant.
- Known runner disk, RAM, CPU, and time requirements.
- Exact artifact name and checksum policy.
- Confirmed repository permissions and secret scope.

Never invent a repository URL, branch, target, or build command.

## Workflow Design

- Pin the runner image and external actions.
- Check out only required repositories.
- Verify each checkout resolves to an expected commit.
- Install only required build dependencies.
- Keep source synchronization deterministic.
- Use cache keys derived from the manifest, branch, and tool versions.
- Make every critical command fail the job on error.
- Preserve the build log and upload only intended artifacts.
- Compute and publish image checksums.
- Set a timeout that reflects measured build time.
- Reserve enough disk for source, ccache, and output.

## Secret Handling

- Store tokens in GitHub Actions secrets, never in workflow text, URLs, docs, or command arguments.
- Do not expose secrets to untrusted pull requests.
- Do not print environment dumps.
- Do not upload credentials, stock firmware, personal dumps, or full home directories.
- Use least-privilege token permissions.
- Avoid `pull_request_target` unless the trust boundary is explicitly reviewed.
- Do not configure plaintext Git credential storage on the runner.

## Build Validation

Separate these outcomes:

1. Dependency/source synchronization succeeded.
2. Build completed.
3. Expected image was produced.
4. Image size is within the 32 MiB boot limit.
5. Image structure matches the verified boot header.
6. Resource image is a valid custom EXT4 filesystem.
7. Physical boot and recovery functionality were tested.

CI can prove outcomes 1-6. Only a device test can prove outcome 7.

## Artifact Rules

- Use a stable, versioned artifact name.
- Record commit SHAs and build command.
- Include checksums and a build manifest.
- Do not overwrite a prior release artifact silently.
- Do not publish a boot image that exceeded the size check.
- Do not claim a build is stable from one successful run.

## Review Report

```text
[BLOCKER|HIGH|MEDIUM|LOW] file:line
Finding:
Failure mode:
Required correction:
Evidence or test:
Status: VERIFIED | INFERRED | UNKNOWN | BLOCKED
```
