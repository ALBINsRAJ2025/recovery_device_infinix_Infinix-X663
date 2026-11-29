# X663 Recovery Resource Filesystem Blueprint

**Task:** TASK 16 — implementation blueprint
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Date:** 2026-11-29
**Status:** raw EXT4 design APPROVED WITH CONDITIONS by Task 14; no image built

This is a custom read-only recovery-resource filesystem, **not** an Android
`vendor_boot` image and not a ramdisk consumed by the bootloader. TWRP must boot,
draw its UI, expose ADB, and perform basic backup operations when this filesystem
is absent or invalid.

## 1. Approval boundary and profiles

Task 14 approved the raw EXT4 partition with conditions. It rejected the idea that
TWRP could simply load its own libraries from the mounted directory. Therefore
this blueprint has two profiles:

| Profile | Contents | Status |
|---|---|---|
| **Baseline: `data-only`** | 44 Trustonic registry payloads plus a generated manifest | Approved for implementation; no ELF execution and no custom linker namespace required |
| **Conditional expansion: `vendor-elf`** | baseline plus 6 vendor executables, 41 vendor `lib64` entries, and 10 system libraries | BLOCKED until linker namespace, SELinux, ABI and service tests pass |

The safe alternative if `vendor-elf` validation fails is to keep `/resource`
data-only and place required ELF objects in the boot ramdisk, subject to the
21,526,528 B compressed-ramdisk cap. It must never be claimed that resource-hosted
libraries work before their runtime tests pass.

## 2. Verified physical mapping

| Property | Value | Evidence |
|---|---|---|
| Partition | `vendor_boot_a` | `x663_stock_dump/block_by_name.txt` |
| Kernel node | `/dev/block/mmcblk0p29` | same |
| Mount source | `/dev/block/by-name/vendor_boot_a` | same |
| GPT index / sectors | 29 / 1,069,056–1,200,127 inclusive | `x663_stock_dump/sgdisk_mmcblk0.txt` |
| Exact capacity | **67,108,864 B** | `(1,200,127 − 1,069,056 + 1) × 512` |
| Fastboot size | `0x4000000` | both fastboot captures |
| `vendor_boot_b` | GPT 42, `/dev/block/mmcblk0p42`; never written | GPT and by-name captures |
| AVB coverage | none | `docs/AVB_BOOT_CHAIN_ANALYSIS.md`; live vbmeta reconstruction |
| Stock contents | 64 MiB of zeros in the user-supplied mtkclient backup | `vendor_boot.bin`; do not commit the dump |

The stock backup is not proof of the current live partition. A fresh, hashed
read-only backup of `vendor_boot_a` is required immediately before any authorised
write.

## 3. EXT4 format

| Parameter | Required value |
|---|---|
| Format | raw ext4, no Android boot/vendor_boot header |
| Image size | exactly 67,108,864 B |
| Block size | 4096 B |
| Inode size / count | 256 B / 2048 |
| Label | `X663RES` |
| Reserved blocks | 0 |
| Journal | none |
| Root ownership / mode | `0:0`, `0755` |
| Mount | `/resource`, read-only |

Enabled features are limited to:

```text
sparse_super large_file filetype dir_index ext_attr extent huge_file
flex_bg metadata_csum 64bit dir_nlink extra_isize
```

`metadata_csum_seed` is permitted because the stock 4.19 kernel supports it.
`resize_inode` is disabled for this fixed-size image. The following are forbidden:

```text
has_journal orphan_file resize_inode bigalloc inline_data ea_inode
casefold encrypt verity project
```

`orphan_file` requires Linux 5.15 and would make the image unmountable by the
verified 4.19.191 stock kernel. Host defaults are not trusted: record the
`mke2fs` version and fail on any unexpected feature from `dumpe2fs -h`.

The ext4 superblock magic is `53 ef` at byte offset `0x438`. The image must not
begin with `ANDROID!` or a vendor_boot v3/v4 header.

## 4. Directory trees

### 4.1 Baseline `data-only`

```text
/
├── manifest.json
└── app/
    └── mcRegistry/       44 regular files, 5,451,468 B
```

All 44 registry files are `0644`, uid/gid `0:0`, labelled
`u:object_r:mobicore_vendor_file:s0`. They are read by the optional Trustonic
daemon after mount. The baseline contains 45 entries including the manifest.

No `bin/`, `lib64/`, `etc/init/`, `etc/fstab*`, `ueventd.rc`, `sepolicy`,
property context, linker configuration, kernel module, TWRP library, or TWRP theme
is present in this profile.

### 4.2 Conditional `vendor-elf` expansion

```text
/
├── manifest.json
├── app/mcRegistry/                  44 files, 5,451,468 B
├── bin/
│   ├── mcDriverDaemon
│   ├── kmsetkey_ca.trustonic
│   └── hw/                          4 HAL service executables
└── lib64/                           41 vendor entries + 10 system libraries
    ├── mt6768/libmtk_drvb.so
    └── hw/                          HAL modules and three symlinks
```

The complete payload remains 101 entries / 97 regular files + 4 symlinks /
10,421,052 B, plus `manifest.json` (102 entries total). Source:
`firmware_extracted/07_resources/reports/{resource_manifest.csv,verification.txt}`.

Library basenames are preserved in one `/resource/lib64` search directory;
`lib64/hw/` is retained for HAL lookup and `lib64/mt6768/` for the recorded
`libmtk_drvb.so` target. No `/system` or `/vendor` prefix is recreated.

### 4.3 Exact symlink records

`resource_manifest.csv`, `symlinks.csv`, and `verification.txt` agree on all four:

| Link | Target |
|---|---|
| `lib64/hw/gatekeeper.default.so` | `libSoftGatekeeper.so` |
| `lib64/hw/gatekeeper.trustonic.so` | `libMcGatekeeper.so` |
| `lib64/hw/kmsetkey.default.so` | `kmsetkey.trustonic.so` |
| `lib64/libmtk_drvb.so` | `mt6768/libmtk_drvb.so` |

They are created as symlinks, never copied as regular files. All targets exist in
the selected payload. This closes the Task 14 R-26 evidence gap.

## 5. Manifest and compatibility contract

`/manifest.json` is generated at image build time. It is metadata, not an init or
runtime configuration file. It contains no private keys or device secrets.

| Field | Required content / source |
|---|---|
| `schema_version` | integer `1` |
| `profile` | `data-only` or `vendor-elf` |
| `device_assert` | `["Infinix-X663", "X663-GL"]`, from `getprop.txt` |
| `platform` | `mt6768`, from live properties |
| `android_sdk` | `31`, from live properties |
| `payload_abi` | `arm64-v8a`, from live ABI properties and ELF inspection |
| `kernel_release` | `4.19.191-g20c2dd72f5fd-dirty`, from `kernel_info.txt` |
| `source_boot_sha256` | `a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150`, from stock evidence |
| `payload_entry_count` | 44 baseline or 101 expansion |
| `payload_bytes` | 5,451,468 baseline or 10,421,052 expansion |
| `linker_schema` | `none` baseline; `x663-resource-v1` expansion |
| `selinux_policy_sha256` | computed from the built recovery `/sepolicy` |
| `entries` | sorted path, type, size, SHA-256, mode, uid, gid, SELinux label and symlink target for every payload entry |

The manifest does not list itself. Its SHA-256 is written to a ramdisk file
`/system/etc/x663-resource.expected` by the same reproducible build. The ramdisk
is the trust anchor; a standalone hash stored only on `/resource` would not
authenticate the partition.

## 6. Ownership, modes and SELinux

`selinux_xattrs.csv` is the authoritative source, not a host `chown` or runtime
`restorecon`.

| Source property | Count / rule |
|---|---|
| Regular non-executable files | 91, mode `0644` |
| Executables | 6, mode `0755`, uid `0`, gid `2000` |
| Symlinks | 4, recorded target and label |
| Other regular entries | uid/gid `0:0` |
| Labels | preserve each row in `selinux_xattrs.csv`; all ten distinct labels must exist in the built policy |

The image builder applies uid/gid/mode/xattrs while creating the filesystem. The
build host's FUSE limitation is irrelevant to the final image and is not a reason
to omit them.

`sepolicy/file_contexts` covers `/resource` and the registry subtree. The policy
is compiled into the boot ramdisk. Runtime `restorecon` is not used: it cannot
rewrite a read-only mount. `vendor_file` is the fallback tree label only where no
more specific source label applies; source labels are not flattened globally.

## 7. Mount and dependency ordering

1. The stock kernel supplies MMC, MMC block and ext4 built in. No module is loaded
   from `/resource`.
2. `ueventd` cold-boot creates by-name nodes before `post-fs`.
3. The ramdisk `init.recovery.mt6768.rc` creates `/resource` and mounts
   `/dev/block/by-name/vendor_boot_a` read-only in `post-fs`.
4. The mount occurs before `class_start default` and before any optional resource
   consumer starts.
5. `/resource` never appears in TWRP's `recovery.fstab`; init is the only mount
   owner and TWRP cannot unmount its own resource source.
6. A ramdisk-resident verifier checks the block size, ext4 identity, manifest
   digest, compatibility fields and every payload hash/link before any optional
   service is enabled.
7. Verification failure is logged and the optional consumer remains disabled. It
   never prevents the TWRP UI.

For `vendor-elf`, `/system/etc/ld.config.txt` must additionally provide a separate
`/resource/bin` namespace. TWRP's own namespace never searches `/resource`.
`LD_LIBRARY_PATH` and absolute-path `dlopen` are not substitutes for this gate.

## 8. RAM policy

No payload is staged into tmpfs. The block device is mounted directly and read on
demand. Only the manifest and small verification/status logs may be read into
memory. There is no 10 MiB registry copy and no loop device requirement.

The complete boot closure remains in the boot ramdisk: init, ueventd rules,
linker configuration, SELinux policy/contexts, recovery fstab, TWRP and its
libraries, storage/USB tools and UI resources. This prevents a circular
dependency on the resource partition.

## 9. Integrity validation

### 9.1 Build-time gates

1. `stat -c %s resource.img` equals 67,108,864.
2. `dumpe2fs -h resource.img` has no forbidden feature and no journal.
3. `e2fsck -fn resource.img` exits 0 and performs no write.
4. `debugfs` inventory has exactly the selected profile's entries.
5. Baseline: all 44 registry hashes match. Expansion: all 97 regular-file hashes
   and all four symlink targets match `resource_manifest.csv`.
6. `debugfs stat` / `ea_get` matches every mode, uid/gid and SELinux label.
7. `/manifest.json` and ramdisk `/system/etc/x663-resource.expected` agree.
8. Rebuilding the same inputs produces the same payload hashes and manifest; any
   image-level UUID/timestamp policy is explicitly recorded.

### 9.2 Runtime gates

1. Read-only mount reports ext4 on `/dev/block/by-name/vendor_boot_a`.
2. Manifest identity, ABI, profile and policy digest match the ramdisk.
3. Payload verification completes before optional services start.
4. `vendor-elf` additionally passes `linker64 --list`, `LD_DEBUG=linker`, zero
   relevant AVC denials, and per-service startup tests.
5. `mcDriverDaemon` is tested before keymaster/gatekeeper; its dependencies are
   the smallest verified set.

## 10. Missing, corrupt or incompatible fallback

| Condition | Required result |
|---|---|
| Zeroed/erased partition | mount fails, one error is logged, TWRP reaches UI |
| Non-ext4 or Android vendor_boot bytes | same |
| Forbidden ext4 feature such as `orphan_file` | same; no retry with relaxed feature checks |
| Manifest missing/wrong schema/wrong digest | do not start optional consumers; TWRP reaches UI |
| Payload hash or symlink mismatch | same; report the first mismatching path |
| Truncated library or unreadable subtree | only the affected optional service fails |
| `vendor_boot_b` damaged | no effect on slot-A recovery; never used as a fallback |

The degraded state does not expose decryption as working. Basic recovery remains
available without the resource partition.

## 11. Backup, write and restore plan (authorisation required)

1. Before the first write, read exactly 67,108,864 B from live `vendor_boot_a`,
   record SHA-256, and store the backup outside Git and outside build outputs.
2. Verify the new image's exact size, feature set, manifest and payload offline.
3. Write only `vendor_boot_a` by an explicitly approved command; never write
   `vendor_boot_b` in the same operation.
4. Read back and compare the complete partition hash with the image.
5. Removal/restoration is an approved erase of `vendor_boot_a` or a rewrite of its
   verified backup. TWRP must remain usable in that state.
6. Restoring normal Android boot is a separate operation: flash the verified stock
   `boot.img` to `boot_a`. This replaces TWRP and removes Magisk. A current-device
   backup is Magisk-patched and must not be mislabelled as stock.

No command in this section was executed for this blueprint.

## 12. Current status

| Item | Status |
|---|---|
| Physical mapping and capacity | PASS |
| Baseline payload hashes and symlink evidence | PASS |
| Raw EXT4 parameters and feature gate specified | PASS (design) |
| Baseline image generated and statically checked | BLOCKED |
| `vendor-elf` image and linker/SELinux runtime proof | BLOCKED |
| Read-only mount and all failure paths on hardware | BLOCKED |
| Backup/write/restore executed | BLOCKED — requires explicit user approval |
