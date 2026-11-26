---
name: X663 TWRP Engineering
description: Build and review device-specific TWRP 12.1 configurations for the X663 using verified evidence
---

# X663 TWRP Engineering

Use this skill when implementing or reviewing the X663 TWRP 12.1 device tree, recovery configuration, or integration.

## Preconditions

- The stock boot header, partition layout, kernel, and ramdisk have been inspected.
- The selected TWRP 12.1 revision and Android 12 build branch are recorded.
- Every hardware, partition, and boot value has an evidence source.
- The working tree is clean except for the intended atomic change.

If a precondition is missing, stop and report it as BLOCKED or UNKNOWN.

## Device Tree Discipline

- Keep only implementation files in the device-tree source directory.
- Do not add README files, design notes, or verbose documentation there.
- Do not put comments in `BoardConfig.mk`, `device.mk`, product makefiles, `AndroidProducts.mk`, or device-specific implementation files.
- Put explanations in the commit message and `docs/`.
- Do not add a flag because another MT6768 device uses it.
- Remove or reject values that cannot be traced to X663 evidence.

## Configuration Review

For every changed value, identify:

- The exact source (scatter, GPT, fstab, property, boot header, or upstream interface).
- The consumer of the value.
- The failure mode if it is wrong.
- The validation that proves it is correct.

Verify partition names, slot suffixes, logical-partition behavior, filesystem types, AVB mode, and recovery fstab syntax against the selected TWRP revision.

## Boot and Recovery Architecture

- Preserve stock boot header v2 after confirming it from the image.
- Recovery is inside `boot.img`; essential bootstrap files remain in the boot ramdisk.
- The custom EXT4 resource filesystem is placed on `vendor_boot` and is not a standard Android vendor_boot image.
- Enforce the verified 32 MiB boot partition limit. Reject oversized output.
- Keep the bootloader architecture and AVB model unchanged unless evidence and approval justify a change.

## Init and Mounting

- Verify init services, permissions, mount points, and timing against the actual ramdisk.
- Do not assume `/dev/block/by-name` names without checking the captured mapping.
- Define behavior for missing, corrupt, or incompatible resource storage.
- Keep recovery functional enough to mount and stage resources before depending on them.

## Build Integration

- Use the verified lunch target and TWRP branch.
- Do not mix vendor blobs or device trees from different Android releases.
- Fail the build on missing critical inputs instead of silently continuing.
- Treat compile success as UNVERIFIED until image structure and device behavior are tested.

## Validation Checklist

```text
[ ] Boot header version matches stock
[ ] Boot image size <= verified partition limit
[ ] Kernel and ramdisk packaged with evidence-backed flags
[ ] Recovery fstab uses verified partitions and filesystems
[ ] Init services reference existing binaries and paths
[ ] Custom EXT4 resource image is not treated as standard vendor_boot
[ ] AVB changes, if any, are explicit and reviewed
[ ] Static checks pass
[ ] Physical boot test status recorded separately
```
