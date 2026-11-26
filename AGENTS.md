# X663 TWRP 12.1 Engineering Instructions

These instructions apply to the entire repository. OpenCode remains the primary implementation agent; subagents are used for independent investigation and review.

## Evidence-First Engineering

- Base every technical decision on X663 firmware or live-device evidence, or on official Android, AOSP, TWRP, or MediaTek documentation.
- Record the source path, command, and verification status for important findings.
- Classify findings as VERIFIED, INFERRED, UNKNOWN, or BLOCKED.
- Prefer live-device evidence over assumptions. Never present an inference as verified.
- If evidence is missing, stop and identify the missing input instead of filling the gap with a plausible value.

## Root-Cause Debugging

- Diagnose the first causal failure, not the last visible symptom.
- Do not suppress errors, add retries, or relax validation to make a failure disappear.
- When fixing an error, record the original error text, why it occurred, the actual root cause, the fix, and the validation performed.
- Do not claim a fix is successful without a test that exercises the failure path.

## Original Source Preservation

- Never modify, overwrite, move, or delete files in `stock_firmware/` or `x663_stock_dump/`.
- Never delete user-created files without explicit approval.
- Perform extraction and generated work on copies in a separate generated-artifact area.
- Keep original evidence immutable and separate from build outputs.
- Never commit stock firmware, personal device dumps, credentials, caches, temporary logs, or build outputs.

## Device-Specific Configuration

- Use only configurations supported by X663 evidence.
- Never copy board flags, addresses, partition paths, properties, or hardware values from another device without compatibility verification.
- Never invent properties, kernel command-line arguments, block-device paths, partition sizes, or hardware capabilities.
- No speculative flags or fabricated hardware values.
- Every configuration value must have a documented source or a stated reason.

## TWRP 12.1 Compatibility

- Target the TWRP 12.1 branch and its matching Android 12 / SDK 31 expectations.
- Verify upstream interfaces, makefile variables, recovery fstab syntax, and init behavior against the actual selected TWRP revision.
- Do not mix Android versions, TWRP branches, device trees, or vendor blobs without explicit compatibility evidence.
- Keep recovery bootstrap dependencies self-contained and traceable.

## Boot Architecture

- Preserve the stock boot header version 2 format; verify the actual header before repacking.
- Recovery is booted from `boot.img`.
- The unused `vendor_boot` partition is repurposed as a custom EXT4 recovery-resource filesystem.
- Never treat the custom EXT4 resource image as a standard Android `vendor_boot` image.
- Keep essential recovery bootstrap dependencies inside the boot ramdisk.
- Enforce the verified boot partition limit. The X663 boot partition is 32 MiB unless new evidence proves otherwise; reject an image that exceeds it rather than truncating or padding beyond the limit.
- Do not change the bootloader architecture or AVB model without explicit evidence and approval.

## Source Discipline

Never insert comments, explanatory text, or documentation blocks into device-tree implementation files or Android Makefiles.

No comments in:

- `BoardConfig.mk`
- `device.mk`
- Product makefiles
- `AndroidProducts.mk`
- Device-specific implementation files

Keep explanations in commit messages and `docs/`. Do not put README files or verbose documentation inside the device-tree source directory.

## Git Policy

1. Commit every completed independently meaningful edit immediately.
2. Never accumulate unrelated edits for a later bulk commit.
3. Make one commit per atomic change.
4. Explain every changed flag, property, variable, and configuration value.
5. For an error fix, include the original error, cause, fix, and validation.
6. Use concise technical commit subjects.
7. Push only after the repository, branch, and authentication are verified and local validation succeeds.
8. Never force-push or rewrite shared history without explicit authorization.

Use this commit body template:

```text
Change:
Purpose:
Configuration/flag explanation:
Original error, if applicable:
Root cause, if applicable:
Fix:
Validation:
```

## Testing and Status

- Compilation success is not hardware verification.
- Never claim untested functionality works.
- Use PASS, FAIL, BLOCKED, and UNVERIFIED for validation status.
- Physical-device testing requires explicit user involvement and a known recovery path.
- Never flash partitions automatically. Never trigger a flash, reboot, or destructive operation without explicit approval.

## Subagents

- Use `firmware-forensics` and `boot-image-specialist` for bounded investigation.
- Use `twrp-device-auditor`, `recovery-resource-auditor`, `build-ci-reviewer`, and `git-change-reviewer` for independent read-only review.
- Reviewer findings must include severity and file/line references where possible.
- The primary agent owns implementation and final decisions.

## Workflow

Follow `docs/ENGINEERING_WORKFLOW.md`. Do not skip evidence, static-validation, or physical-verification gates.
