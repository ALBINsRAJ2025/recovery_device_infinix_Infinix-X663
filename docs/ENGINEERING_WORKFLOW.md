# X663 Engineering Workflow

This workflow is the controlled path from stock evidence to a physically validated TWRP 12.1 recovery. A stage may not start until its entry criteria are met. A successful compile does not satisfy a hardware stage.

## Status Vocabulary

- **PASS**: the stated check was executed and met its criteria.
- **FAIL**: the stated check was executed and did not meet its criteria.
- **BLOCKED**: the stage cannot proceed because a required input, access, or decision is missing.
- **UNVERIFIED**: evidence is insufficient or the check has not been performed.

## Stage 00 - Workspace Initialization

**Entry:** Project directory exists; original firmware and dump are available.

**Work:** Establish repository rules, OpenCode agents and skills, secret exclusions, local identity, documentation, and evidence boundaries.

**Completion:** Required configuration is committed; stock evidence is unmodified; secret handling is verified; no device-tree or firmware extraction has begun.

**Current status:** PASS for repository/configuration initialization. Secret file remains ignored and untracked.

## Stage 01 - Evidence Inventory and Integrity

**Entry:** Stage 00 complete.

**Work:**

- Inventory every stock and dump file with byte size and SHA-256.
- Cross-check scatter entries against local payloads.
- Evaluate the MediaTek checksum manifest where practical.
- Establish firmware provenance and whether it matches the captured build.
- Record missing, empty, or contradictory evidence.

**Completion:** Evidence ledger covers all source images and key files; integrity status is explicit; provenance is VERIFIED or recorded as UNKNOWN/BLOCKED.

**Current status:** Partial. Sizes and structure are recorded; stock image hashes, checksum validation, and exact provenance remain pending.

## Stage 02 - Firmware Extraction and Image Analysis

**Entry:** Stage 01 has identified the inputs and established read-only copies.

**Work:**

- Parse boot header v2, kernel, ramdisk, DTB, and command line.
- Parse DTBO tables and hardware identifiers.
- Dump super metadata and extract logical partitions to a generated directory.
- Inspect vendor, ODM, system, system_ext, and product contents.
- Record offsets, formats, compression, and hashes.

**Completion:** Every extracted artifact is traceable to a source image and offset; original files remain unchanged; boot and partition facts are entered in the evidence ledger.

## Stage 03 - Live-Device Evidence Verification

**Entry:** Stage 01 evidence is available; device access and user authorization exist.

**Work:**

- Capture properties, GPT, block mappings, fstab, mounts, slots, AVB state, and boot logs.
- Compare live values with the stock firmware and dump.
- Confirm the active slot and current boot/recovery state.
- Capture pstore or ramoops evidence if a failure occurred.

**Completion:** Device state and stock evidence agree, or every difference is documented. No value is copied from another device.

## Stage 04 - Boot and Partition Architecture

**Entry:** Stages 02 and 03 provide boot, partition, and slot evidence.

**Work:**

- Confirm boot header v2 and exact packing parameters.
- Confirm the 32 MiB boot partition limit.
- Define recovery-in-boot packaging and the boot-ramdisk bootstrap.
- Confirm the 64 MiB vendor_boot partition and custom EXT4 resource design.
- Define AVB implications and rollback behavior.

**Completion:** Architecture decisions are documented with evidence; unsupported assumptions are marked BLOCKED; no speculative addresses or flags are introduced.

## Stage 05 - Kernel and Hardware Analysis

**Entry:** Stage 02 has extracted kernel/DTB and Stage 03 has live hardware evidence.

**Work:**

- Identify kernel version, configuration, modules, and required cmdline values.
- Map display, touch, storage, USB, keys, and other recovery-critical hardware.
- Inspect vendor HALs, firmware, permissions, and VINTF requirements.
- Determine what must remain in boot versus the resource image.

**Completion:** Recovery-critical hardware has evidence-backed configuration; unsupported hardware remains explicitly UNKNOWN.

## Stage 06 - TWRP 12.1 Upstream Research

**Entry:** Stages 04 and 05 establish the target architecture.

**Work:**

- Select the exact TWRP 12.1 branch and Android 12 source baseline.
- Verify current recovery fstab, init, BoardConfig, and build interfaces.
- Review upstream documentation and compatible implementations.
- Record every borrowed pattern and why it applies to X663.

**Completion:** Upstream revision and interfaces are pinned; no unrelated-device configuration is copied without compatibility evidence.

## Stage 07 - Device-Tree Implementation

**Entry:** Stage 06 complete; implementation plan reviewed.

**Work:**

- Add only the required device-tree files.
- Keep makefiles and implementation files free of comments and documentation blocks.
- Use only evidence-backed flags, paths, sizes, and properties.
- Commit each atomic change with the required explanation template.

**Completion:** Device tree is complete enough for static validation; every configuration value has a commit explanation and evidence source.

## Stage 08 - Custom EXT4 Resource Filesystem

**Entry:** Stages 04 and 05 define resource contents and boot bootstrap.

**Work:**

- Build a controlled EXT4 image within the verified vendor_boot size.
- Inventory binaries, libraries, firmware, configuration, and SELinux requirements.
- Implement mount, staging, cleanup, and failure behavior.
- Validate filesystem consistency, paths, links, modes, and dependency resolution.

**Completion:** Resource image passes static and filesystem checks; its size is within 64 MiB; RAM staging is measured; no standard vendor_boot semantics are assumed.

## Stage 09 - GitHub Actions Implementation

**Entry:** Stages 07 and 08 provide a buildable device tree and resource image.

**Work:**

- Implement a pinned, reproducible build workflow.
- Synchronize the exact TWRP source and device tree revisions.
- Install only required dependencies and size the runner.
- Enforce the 32 MiB boot-image limit.
- Package the correct recovery image with checksums and a manifest.
- Protect secrets and restrict untrusted pull requests.

**Completion:** CI succeeds from a clean checkout, artifacts are identifiable and checksummed, and no secret or stock evidence is published.

## Stage 10 - Static Validation

**Entry:** Stages 07-09 complete.

**Work:**

- Run `twrp-device-auditor`, `recovery-resource-auditor`, `build-ci-reviewer`, and `git-change-reviewer`.
- Check shell syntax, makefile references, fstab syntax, init services, partition names, and image size rules.
- Confirm no forbidden comments or documentation exist in device-tree sources.
- Confirm no stock firmware, dump, secret, cache, or build output is staged.

**Completion:** All blocker/high findings are resolved or explicitly accepted; validation evidence is recorded.

## Stage 11 - Build and Image Validation

**Entry:** Stage 10 passes.

**Work:**

- Build the intended TWRP target from the pinned sources.
- Verify the recovery image is the actual output, not a stale artifact.
- Parse the generated boot image and compare it with stock.
- Verify boot image size, resource filesystem, kernel, ramdisk, and checksums.
- Preserve the build log and artifact manifest.

**Completion:** Structural and packaging checks pass; status remains UNVERIFIED for boot until Stage 12.

## Stage 12 - Physical Device Testing

**Entry:** Stage 11 passes; user authorizes testing; a known recovery/rollback path exists; the device is backed up as far as practical.

**Work:**

- Record the exact artifact hash and flashing method.
- Flash only with explicit approval; never automate a destructive operation.
- Verify boot to recovery, display, touch, keys, USB, storage, mounts, and log access.
- Capture logs and compare observed behavior with expected behavior.
- Record failures at the first causal error.

**Completion:** Required recovery functions pass on the physical X663; every failure is documented; no untested feature is claimed as working.

## Stage 13 - Stability and Maintenance

**Entry:** Stage 12 has a usable recovery.

**Work:**

- Repeat cold boots, mount/unmount cycles, storage tests, and recovery actions.
- Test failure paths: missing resource image, corrupt filesystem, low memory, and slot changes.
- Re-run static and image validation after every change.
- Update the evidence ledger, status, and decisions.
- Publish only validated, checksummed artifacts with known limitations.

**Completion:** Stability results and residual risks are documented; maintenance changes continue through the same gates.

## Global Gates

- No original firmware or dump is modified at any stage.
- No partition is flashed automatically.
- No speculative flag, property, address, or hardware value enters the device tree.
- No compile result is presented as physical verification.
- Every completed atomic change is committed immediately with its explanation and validation.
- Push only after remote, branch, authentication, and local validation are verified.
