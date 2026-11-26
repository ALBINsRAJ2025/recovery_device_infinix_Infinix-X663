---
name: X663 Resource Storage
description: Design and audit the custom EXT4 recovery-resource image, dependency staging, mount model, and RAM use
---

# X663 Resource Storage

Use this skill for the custom EXT4 recovery-resource partition placed on the X663 `vendor_boot` partition.

## Architecture Boundary

- The resource partition is a custom EXT4 filesystem image.
- It is not a standard Android `vendor_boot` image and must never be parsed or packed as one.
- The verified partition is 67,108,864 bytes (64 MiB); treat this as a hard limit unless new evidence is recorded.
- Keep essential recovery bootstrap dependencies in `boot.img`.
- Do not assume the bootloader, kernel, or AVB layer understands the custom content.

## Dependency Inventory

For every staged recovery artifact, record:

- Path inside the resource image.
- Source and SHA-256.
- Executable mode and ownership.
- Required shared libraries and their SONAMEs.
- Interpreter or linker path.
- Configuration, firmware, and data dependencies.
- SELinux label requirements.
- Whether it must exist before or after the resource mount.

Use read-only dependency inspection. Do not add a library unless a binary or configuration proves it is required.

## Mount Model

Define and verify:

- Mount point and mount timing.
- Filesystem type and mount options.
- Read-only versus writable behavior.
- Slot behavior and partition path.
- Missing, corrupt, or incompatible-image handling.
- Unmount and cleanup behavior.
- Whether recovery can operate without the resource partition.

Do not assume `/dev/block/by-name/vendor_boot` is the final path until the captured mapping and slot behavior are confirmed.

## RAM Staging

- Measure the resource image size and expected extracted footprint.
- Copy only required files when direct execution from the mounted image is unsafe.
- Preserve symlinks, modes, and ownership during staging.
- Define the staging root and cleanup rules.
- Avoid duplicating large libraries in both ramdisk and RAM.
- Account for the phone environment's limited available memory.
- Test failure when staging space is insufficient.

## Image Validation

1. Build the EXT4 image from a controlled directory.
2. Run filesystem consistency checks.
3. List the image contents and compare them with the manifest.
4. Mount a copy read-only and verify paths, links, and modes.
5. Verify every binary resolves its dependencies in the staged layout.
6. Record image size and free space.
7. Reject an image larger than the partition limit.

A valid EXT4 filesystem is not proof that recovery can mount or use it.

## Evidence Record

```text
Resource image:
SHA-256:
Bytes:
Partition limit:
Mount point/options:
Staged files:
Missing dependencies:
SELinux requirements:
RAM peak estimate:
Status: PASS | FAIL | BLOCKED | UNVERIFIED
```
