# X663 Device-Tree and Image Validation Plan

**Task:** TASK 16 — implementation blueprint
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Date:** 2026-11-29
**Status:** plan defined; build and hardware tests BLOCKED

Compilation is not hardware verification. Status values are PASS, FAIL, BLOCKED
and UNVERIFIED. No destructive test is run without explicit user involvement, a
verified backup and a demonstrated restoration path.

## 1. Validation assets

| Asset | Owner | Purpose |
|---|---|---|
| `scripts/validate_x663_device.py` | build workspace | source cleanliness, identity, prebuilt hashes, budget, fstab and hard-exclusion gates |
| `scripts/build_x663_resource.py` | build workspace | reproducible EXT4 generation and its negative feature tests |
| `recovery/root/system/bin/x663-resource-verify` | device tree | runtime manifest/payload verification without preventing TWRP startup |
| `docs/BOOT_IMAGE_SIZE_BUDGET.md` | documentation | exact size formulas and acceptance limits |
| `docs/HARDWARE_FEATURE_TEST_MATRIX.md` | documentation | per-feature prerequisites and physical tests |
| Host tools | build workspace | `unpack_bootimg.py`, `avbtool.py`, `readelf`, `sha256sum`, `e2fsck`, `dumpe2fs`, `debugfs`, `dtc` |

Every checker has at least one negative fixture. A checker that has only seen a
valid artifact is UNVERIFIED.

## 2. Gate V0 — evidence and source cleanliness

### Checks

1. The device tree contains only paths allowed by
   `docs/DEVICE_TREE_IMPLEMENTATION_BLUEPRINT.md`.
2. No comments, documentation blocks, TODO/FIXME or commented-out configuration
   appear in any implementation file or `.mk` file.
3. No `permissive` statement, `androidboot.selinux`, speculative property or
   preloader/raw-preloader path appears.
4. No `mtk_plpath_utils`, broad third-party policy, stock fstab, or Android-9
   linker configuration is inherited.
5. `git diff --check` reports no whitespace error; implementation files contain
   no README or documentation block.

### Illustrative static commands

```text
git diff --check
find device/infinix/X663 -type f -print | sort
grep -RInE 'TODO|FIXME|permissive|androidboot\.selinux|mtk_plpath_utils' device/infinix/X663
grep -RInE 'mmcblk0boot[01]|mapper/pl_[ab]|preloader(_raw)?_[ab]|bootloader[12]' device/infinix/X663
```

Expected: file whitelist matches; all prohibition greps return no match.

Current status: **PASS** for the blueprint's exclusions; **BLOCKED** for a future
implementation tree.

## 3. Gate V1 — naming and product discovery

| Check | Acceptance |
|---|---|
| Path and case | `device/infinix/X663`, not `device/transsion/x663` or an unverified lowercase fork |
| Product | `PRODUCT_NAME=twrp_X663`, `PRODUCT_DEVICE=X663` |
| Identity | brand Infinix, manufacturer `INFINIX MOBILITY LIMITED`, model `Infinix X663` |
| Platform | `mt6768`; OTA assert `Infinix-X663,X663-GL` |
| Release variant | `lunch twrp_X663-user` |
| Development variants | userdebug/eng permitted only with an explicitly different cmdline expectation |

Validation: `lunch twrp_X663-user`, then `get_build_var` for all identity values
and compare with `x663_stock_dump/getprop.txt`.

Current status: **PASS** for evidence mapping; **BLOCKED** for build execution.

## 4. Gate V2 — prebuilt payload identity

| Artifact | Required size and SHA-256 |
|---|---|
| Kernel | 10,855,427 B; `2a9dc96352c99a9462935f0024b53696a3f087320596a412125a41a997be72c5` |
| Boot DTB-field payload | 119,464 B; `6265c98f0439f053e1b27358d937b9e432f2f38fad93fcae8b2846861a750815` |

Validation:

1. `stat` and `sha256sum` match exactly.
2. The kernel equals `stock_firmware/boot.img[2048:2048+10855427]`.
3. The DTB payload equals the stock boot DTB region.
4. The DTB payload has DTBO magic, total size 119,464 and one 119,400 B entry.
5. `stock_firmware/dtbo.img` and `x663_stock_dump/` are unchanged.
6. No vendor `.ko` is present in the recovery ramdisk.

Current status: **PASS** for stock payloads; **BLOCKED** for the built image.

## 5. Gate V3 — build configuration

Verify effective values rather than merely reading `BoardConfig.mk`:

```text
get_build_var TARGET_PREBUILT_KERNEL
get_build_var BOARD_PREBUILT_DTBIMAGE_DIR
get_build_var BOARD_KERNEL_BASE
get_build_var BOARD_KERNEL_CMDLINE
get_build_var BOARD_MKBOOTIMG_ARGS
get_build_var BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE
get_build_var BOARD_AVB_BOOT_KEY_PATH
get_build_var TARGET_BUILD_VARIANT
```

Acceptance:

1. Base is zero and all five stock offsets are explicit.
2. Board cmdline has no `buildvariant`; the selected user variant supplies it.
3. Header version is 2, page size 2048, partition size 33,554,432 and ramdisk cap
   21,526,528.
4. `BOARD_USES_RECOVERY_AS_BOOT=true`; no vendor_boot build variable is enabled.
5. No module-loading flag, no non-stock AVB key, and no vbmeta_system/vendor build
   is introduced.
6. Only documented TWRP/display/crypto flags are present.

Negative test: replace one offset or use `twrp_X663-eng`; validation must reject
the result as non-stock-header-identical.

Current status: **BLOCKED**.

## 6. Gate V4 — boot image static validation

Run after `mka bootimage`, without flashing:

```text
stat -c %s out/target/product/X663/ramdisk-recovery.img
stat -c %s out/target/product/X663/boot.img
mkdir -p work/boot-image-validation
python3 tools/aosp/mkbootimg/unpack_bootimg.py \
  --boot_img out/target/product/X663/boot.img \
  --out work/boot-image-validation
python3 tools/aosp/avb/avbtool.py info_image --image out/target/product/X663/boot.img
python3 tools/aosp/avb/avbtool.py verify_image --image out/target/product/X663/boot.img --key <test-public-key>
```

| Check | Acceptance |
|---|---|
| Compressed ramdisk | ≤ **21,526,528 B** |
| `original_image_size` | ≤ **32,505,856 B** |
| Final file | exactly **33,554,432 B** on successful fixed-partition AVB packaging, never larger |
| Header | v2, header_size 1660, page 2048, board `CY-X663-H6915` |
| Addresses | kernel `0x40080000`, ramdisk `0x47c80000`, tags/DTB `0x4bc80000` |
| Cmdline | exactly `bootopt=64S3,32N2,64N2 buildvariant=user`; no SELinux override |
| OS fields | `12.0.0`, `2023-09` |
| Kernel / DTB | hashes in Gate V2 |
| Ramdisk closure | every `/system/bin` `DT_NEEDED` resolves in the ramdisk; no `/resource` dependency |
| Recovery config | fstab, ueventd rules, policy/contexts, init rc, UI resources and USB support present |
| AVB | selected test-key verification passes; no OEM-key claim; fingerprint and OS-version properties occur exactly once, `BOOT_SECURITY_PATCH` supplies only the AVB-only `2019-06-06` property, and actual vbmeta size is recorded |
| Footer | `AVBf` at final `image_size − 64` |

Negative tests:

1. Inject one byte beyond the ramdisk cap; the build/check must fail before AVB.
2. Force `original_image_size` above 32,505,856; post-packaging check must fail.
3. Prove that 22,505,472 B passes the generic AVB acceptance gate and
   22,505,473 B fails before packaging. Do not substitute the larger physical
   zero-slack ceiling for this tool-acceptance boundary.
4. Inject a bad offset, cmdline, duplicate AVB property or payload hash; the
   corresponding comparison must fail.
5. Ensure no failure is "fixed" by truncation or component removal.

Current status: arithmetic **PASS**; built image **BLOCKED**.

## 7. Gate V5 — resource image static validation

### Baseline and expansion

1. File size is exactly 67,108,864 B; ext4 magic is at `0x438`.
2. `dumpe2fs -h` has the pinned feature set, no journal and no `orphan_file`.
3. `e2fsck -fn` exits 0 and does not modify the image.
4. Baseline has 44 registry files plus `manifest.json`; expansion has 101 payload
   entries plus `manifest.json`.
5. All source SHA-256 values, four symlink targets, modes, uid/gid and labels match
   `resource_manifest.csv` and `selinux_xattrs.csv`.
6. No init rc, fstab, ueventd config, policy, kernel module, TWRP library or theme
   is present.
7. Manifest and ramdisk expected digest agree; a mismatched digest is rejected.
8. Rebuild reproducibility is checked and UUID/timestamp policy is logged.

### Required negative tests

| Fixture | Expected result |
|---|---|
| `orphan_file` enabled | feature gate fails; no image is offered |
| journal enabled | feature gate fails |
| one payload bit changed | hash gate names that path |
| one symlink copied as a regular file | type/target gate fails |
| wrong manifest device/ABI/profile | compatibility gate fails |
| expected digest differs | optional consumers remain disabled |

Current status: payload evidence **PASS**; generated image **BLOCKED**.

## 8. Gate V6 — first authorised recovery boot

Preconditions:

1. Verified current `boot_a` backup (which may be Magisk-patched), stock
   `boot.img`, and current `vendor_boot_a` backup exist outside Git.
2. Stock restore command and physical fastboot access are demonstrated.
3. User explicitly approves the exact slot-A write and recovery path.

Test sequence:

1. Boot the validated image on slot A only.
2. Confirm TWRP reaches its UI with the resource partition in its current blank
   state.
3. Capture `dmesg`, `getprop`, `getenforce`, mounts and `/tmp/recovery.log`.
4. Confirm eMMC/by-name discovery, framebuffer, touch, ADB and basic log access as
   described in the hardware matrix.
5. Do not test decryption, formatting, restore or MTP before these basics pass.

Failure action: stop, collect the first causal error, and restore the verified
boot image through the approved path. No repeated blind flash.

Current status: **BLOCKED** — authorisation and physical test required.

## 9. Gate V7 — resource mount and fault isolation

Each case is independently restored afterwards:

| Case | Acceptance |
|---|---|
| Blank/zeroed partition | TWRP UI and ADB still work; one mount/verification error is logged |
| Wrong filesystem | same |
| `orphan_file` image | same; no feature relaxation |
| Wrong manifest schema/device/ABI | optional consumers stay disabled |
| Wrong expected digest | same |
| One bad payload hash/symlink | first bad path is reported; TWRP unaffected |
| Valid baseline | `/resource` is ext4, read-only and mounted once by init; not in TWRP fstab |
| Removed resource | no TWRP boot dependency is observed |

For conditional `vendor-elf`, additionally require `linker64 --list`,
`LD_DEBUG=linker`, zero relevant AVC denials, and per-service process/library
inspection. Failure returns the profile to `data-only`; it does not trigger a
retry loop.

Current status: **BLOCKED**.

## 10. Gate V8 — storage, dynamic partitions and backup/restore

1. `lpdump`/`lptools` shows the stock `main_a` logical set and zero-size `main_b`
   set without modifying metadata.
2. `system_a`, `vendor_a`, `product_a`, `system_ext_a` resolve through
   `slotselect,logical` and mount read-only.
3. `/data` and `/metadata` are addressed only as `userdata` and `md_udc`.
4. A read-only backup of a non-prohibited partition is hashed against its source.
5. Backup enumeration contains none of the hard-excluded preloader, mapper,
   bootloader, `lk`, `seccfg`, `nvram`, `otp` or raw-super paths.
6. Restore testing occurs only after the stock boot restoration path has been
   demonstrated. No preloader/raw-preloader/slot-B write is ever part of a test.
7. Normal Android boot is confirmed only after restoring the verified stock boot
   image; that restoration removes TWRP and Magisk from slot A.

Current status: **BLOCKED**.

## 11. Gate V9 — optional feature tests

Execute `docs/HARDWARE_FEATURE_TEST_MATRIX.md` row by row. MTP, OTG, microSD,
sideload transfer and FBE each have separate prerequisites and negative tests.
No row changes to PASS from source inspection alone.

Current status: **BLOCKED**.

## 12. Gate V10 — final evidence and release decision

A release candidate requires:

1. Every static gate PASS, including its negative fixture.
2. Every baseline hardware gate PASS.
3. Every optional feature not tested is labelled UNVERIFIED or BLOCKED in the
   release notes, never "working".
4. `repo manifest -r` records exact source revisions.
5. Image hashes, sizes, tool versions, AVB key identity and validation logs are
   recorded.
6. No stock dump, credential, VM key, build output or temporary log is committed.
7. Restore evidence exists and the user has approved the final image.

Current status: **BLOCKED**.

## 13. Independent blueprint review

`twrp-device-auditor` timed out without a report. `boot-image-specialist`
completed an independent read-only audit: arithmetic **PASS**, documentation
**PASS WITH CORRECTIONS**. The primary agent had already completed a separate
evidence review; the completed specialist audit supplies an independent boot
countersignature, not a full device-tree countersignature.

| Finding | Evidence | Result |
|---|---|---|
| Boot layout and exact/conservative limits were recomputed independently | `header_fields.txt`, `offsets_and_signatures.txt`, `avb_info.txt`, `avbtool.py` lines 3477–3513 | PASS: physical ramdisk ceiling 22,566,912 B; engineering cap 21,526,528 B; earlier 22,575,829 B value overflows by 12,288 B |
| Physical ceiling was distinguished from tool acceptance | `avbtool.py` lines 2180–2181, 3380–3388 and 3422–3426; selected `get-hash-image-max-size` | CORRECTED: generic AVB acceptance is `original_image_size ≤ 33,484,800 B`, largest accepted ramdisk 22,505,472 B; the physical ceiling remains context only |
| Selected build output name was initially wrong in Gate V4 | `android_build/core/Makefile` line 1940 | CORRECTED to `ramdisk-recovery.img`; the document no longer uses `recovery_ramdisk.img` |
| Base/offset and command-line mechanics | stock `mkbootimg_args.txt`; `android_build/core/{Makefile,board_config.mk}`; `mkbootimg.py` | PASS: base zero is the canonical reconstruction emitted by `unpack_bootimg.py`, with the OEM base/offset split unknown; `twrp_X663-user` supplies `buildvariant=user` |
| AVB properties could have been duplicated | `android_build/core/Makefile` lines 3614–3616 and 3649–3652 | CORRECTED: automatic fingerprint/OS version are not added again; `BOOT_SECURITY_PATCH=2019-06-06` supplies only the third property; actual values and vbmeta size must be inspected |
| Older Task 14/15 specifications retained the unsafe value | corrected arithmetic and cross-document grep | CORRECTED separately in each affected document and replaced with the Task 16 limits |
| Metadata bind mount had been lost | `firmware_extracted/01_boot/metadata` was empty; `/tmp/opencode/01_boot` survived | CORRECTED: bind mount restored and all four cited metadata files verified present |
| Unpack command could overwrite generated stock payloads | `unpack_bootimg.py` defaults to `--out out` | CORRECTED: both documents use `--out work/boot-image-validation` |
| DTB installation interface | `android_build/core/Makefile` lines 776–781; stock DTB layout | PASS: one `prebuilt/dtb/*.dtb` file preserves the 119,464 B payload and is dependency-tracked |
| `recovery/root` staging | `android_build/core/Makefile` lines 2073–2080 and 2258–2263 | PASS: automatic copy confirmed; no redundant `PRODUCT_COPY_FILES` rule |
| Manifest and symlink consistency | `resource_manifest.csv`, `selinux_xattrs.csv`, `symlinks.csv` | PASS: 101 rows, 10,421,052 B, four links, zero cross-check problems |
| Document structure and repository scope | table-pipe check, `git diff --check`, file/status inspection | PASS: all five documents present, no implementation tree or image created |
| Full device-tree independent review | `twrp-device-auditor` timeout | BLOCKED; build and all physical tests also remain BLOCKED |

No implementation proceeds until the user's approval. Any later finding must
cite the affected section and be corrected in a separate commit before
implementation.
