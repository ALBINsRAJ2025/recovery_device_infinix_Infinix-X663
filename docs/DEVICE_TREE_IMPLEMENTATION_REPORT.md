# X663 TWRP 12.1 Device-Tree Implementation Report

**Task:** TASK 17 — implement the X663 TWRP 12.1 device tree
**Device:** Infinix Note 11 X663, MT6768 family, Android 12 / SDK 31
**Implementation host:** VM `172.198.68.86`, user `albinsraj`
**Implementation through:** `075393cd75164121760fd7adaa048156c6a8d9f0`
**Remote:** `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663`, branch `12.1-new`
**Date:** 2026-11-30

## 1. Scope and status

The approved device tree was created at `device/infinix/X663` with product
`PRODUCT_NAME=twrp_X663` and `PRODUCT_DEVICE=X663`. The TWRP 12.1 source was
initialized and synced successfully on the VM. Product discovery and static
validation pass. No full boot build was started, no image was flashed and no
physical-device test was performed.

The image is **not** claimed flashable. Actual boot-image validation and all
hardware tests remain BLOCKED.

## 2. Implemented files

| File | Commit | Purpose |
|---|---|---|
| `AndroidProducts.mk` | `fd7ec7c` | Registers `twrp_X663.mk` and user/userdebug/eng lunch choices |
| `device.mk` | `ad0c8c7` | A/B, dynamic partitions, VNDK 31, shipping API 30 and a restricted OTA partition set |
| `twrp_X663.mk` | `7757249` | Product inheritance and verified Infinix identity |
| `sepolicy/x663_resource.te` | `60adac0` | Declares `mobicore_vendor_file` and minimal read-only recovery access |
| `sepolicy/file_contexts` | `f327f5e` | Labels the registry and manifest/fallback resource tree |
| `system.prop` | `f60f1cb` | Supplies only `ro.hardware=mt6768` and the stock FBE filename mode |
| `prebuilt/kernel` | `f5de02c` | Installs the exact stock compressed kernel |
| `prebuilt/dtb/x663.dtb` | `140af44` | Installs the exact stock boot DTB-field payload |
| `recovery/root/system/etc/recovery.fstab` | `1511625` | Defines the 12-entry TWRP-owned partition map |
| `recovery/root/ueventd.mt6768.rc` | `abb95ba` | Adds the three exact Trustonic device rules |
| `recovery/root/init.recovery.mt6768.rc` | `8e9b5e6` | Configures USB, keyring, read-only resource mount and verification |
| `BoardConfig.mk` | `d7a498a` | Configures stock-compatible boot, recovery, display, AVB and policy inputs |
| `scripts/validate_x663_device.py` | `f8069af` | Implements the repeatable static validator |
| `scripts/build_x663_resource.py` | `f8b3b6a` | Builds and verifies the reproducible data-only EXT4 image |
| `BoardConfig.mk` fastboot guard | `c295953` | Adds `TW_NO_FASTBOOT_BOOT=true` to suppress `twrpfastboot=1` |
| `scripts/validate_x663_device.py` guard | `90d62ac` | Makes removal of the fastboot guard fail validation |
| `recovery/root/system/bin/x663-resource-verify` | `075393c` | Fixes schema-version validation and quoted numeric parsing |

The local manifest at `/home/albinsraj/twrp-12.1/.repo/local_manifests/x663.xml`
pins `device/infinix/X663` to `12.1-new`. `repo manifest -r` resolves it to
`075393cd75164121760fd7adaa048156c6a8d9f0`.

No `Android.mk`, `vendorsetup.sh`, `bootctrl/`, `mtk_plpath_utils/`, `tee.rc`,
`first_stage_ramdisk/`, `ld.config.txt`, `init.recovery.usb.rc`, or vendor-elf
profile was added because none is required by the approved baseline.

## 3. Source and product verification

The official manifest was initialized at:

```text
6dc117d9cbd08430daa16db2013560e1c4017fa8
refs/tags/android-12.1.0_r4
```

`repo sync -j4` completed successfully and produced a 33 GB TWRP source tree.
`lunch twrp_X663-user` then reported:

```text
PRODUCT_NAME=twrp_X663
PRODUCT_DEVICE=X663
TARGET_DEVICE=X663
TARGET_BUILD_VARIANT=user
BOARD_USES_RECOVERY_AS_BOOT=true
BOARD_KERNEL_BASE=0x00000000
BOARD_KERNEL_CMDLINE=bootopt=64S3,32N2,64N2
BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE=21526528
TARGET_PREBUILT_KERNEL=device/infinix/X663/prebuilt/kernel
BOARD_PREBUILT_DTBIMAGE_DIR=device/infinix/X663/prebuilt/dtb
TARGET_RECOVERY_FSTAB=device/infinix/X663/recovery/root/system/etc/recovery.fstab
BOOT_SECURITY_PATCH=2019-06-06
```

`TW_NO_FASTBOOT_BOOT=true` evaluates to true and
`INTERNAL_KERNEL_CMDLINE` no longer contains `twrpfastboot=1`. The selected
`android_build/core/Makefile` still appends `buildvariant=user` when emitting
the image command line. A usable Soong dry-run was not available in this
checkout, so no emitted-image claim is made from that inspection alone.

## 4. Payload verification

| Payload | Size | SHA-256 |
|---|---:|---|
| Stock compressed kernel | 10,855,427 B | `2a9dc96352c99a9462935f0024b53696a3f087320596a412125a41a997be72c5` |
| Stock boot DTB-field payload | 119,464 B | `6265c98f0439f053e1b27358d937b9e432f2f38fad93fcae8b2846861a750815` |

Both match `out/kernel` and `out/dtb` byte-for-byte and match their regions in
`stock_firmware/boot.img`. The separate `dtbo_a` partition was not modified.

## 5. Static device-tree validation

`python3 scripts/validate_x663_device.py` passes all 13 device-tree files.
Negative checks also pass:

| Negative fixture | Result |
|---|---|
| Wrong boot offset | Rejected |
| `/dev/block/by-name/preloader_a` added to fstab | Rejected |
| `TW_NO_FASTBOOT_BOOT` removed | Rejected with a variable mismatch |
| `vendor-elf` profile requested | Rejected as not enabled for this stage |
| Existing builder output directory reused | Rejected without overwriting |
| Journal-enabled EXT4 image | Rejected by the feature gate |
| Resource schema changed to 2 | Rejected with `schema-version` |
| Invalid resource profile | Rejected with `profile` |
| Resource manifest digest mismatch | Rejected with `manifest-digest` |
| Resource SELinux label mismatch | Rejected with `selinux` |

The validator also checks source cleanliness, exact product identity, board
values, payload hashes, fstab paths and flags, init actions, ueventd rules,
properties, contexts and verifier executable mode.

## 6. Resource image validation

Two independent `data-only` builds were generated on the VM and verified with
`e2fsck -fn` and `debugfs` read-back checks for all 44 registry files, modes,
uid/gid, labels, hashes and `manifest.json`.

Both images have the same SHA-256:

```text
893b19b9176b06162dd2a16d62fef596ac3914fb3c534a6bdc4dabd8a869249e
```

The images are 67,108,864 B, use 4096-byte blocks and 2048 inodes, have no
journal, use label `X663RES`, and carry the pinned UUID, directory hash seed
and timestamps. VM `mke2fs 1.46.5` does not recognize `orphan_file`; the
builder omits that unknown option on older versions while retaining the output
rejection if the feature appears. `mke2fs` 1.47+ receives the explicit
`^orphan_file` option.

The baseline resource image was generated only in temporary VM directories. It
was not committed and was not written to a partition.

## 7. Source cleanliness and safety

- No comments, documentation blocks, TODOs, commented-out flags or README files
  were added under `device/infinix/X663`.
- No `permissive` statement, `androidboot.selinux`, preloader/raw-preloader
  path, `mtk_plpath_utils`, vendor_boot v3/v4 flag or kernel-module loading flag
  was added.
- OTA partitions are limited to `boot dtbo product system system_ext vendor`.
  Preloader, LK, TEE, GZ, modem/coprocessor images, vbmeta and vendor_boot are
  excluded.
- The AVB boot descriptor uses only the public AOSP RSA2048 test key and never
  implies an OEM-trusted chain.
- `vendor_boot_b` is not written by any implemented operation.

## 8. Independent review status

`twrp-device-auditor` and `boot-image-specialist` were both launched as
read-only reviewers. Both failed with:

```text
Can't reach integrate.api.nvidia.com. Check the network connection.
(getaddrinfo EAI_AGAIN integrate.api.nvidia.com)
```

No independent countersignature exists for this implementation. The primary
agent completed a direct static review against the synced TWRP source. That
review found and fixed the resource schema-validation defect recorded in
`075393c`. No reviewer finding remains unaddressed because no reviewer report
was returned.

## 9. Remaining blockers

| Item | Status |
|---|---|
| Full `mka bootimage` build and emitted-header validation | BLOCKED — not run by task scope |
| `original_image_size` and final-image checks | BLOCKED — no boot image generated |
| Recovery boot, display, touch, ADB, mounts and dynamic partitions on hardware | BLOCKED — requires authorised device testing |
| FBE decryption and Trustonic service validation | UNVERIFIED |
| `vendor-elf` resource profile | BLOCKED — intentionally disabled pending linker/policy/service proof |
| Full independent device-tree countersignature | BLOCKED — both reviewers failed on network/DNS |
| Physical write or restore of `vendor_boot_a` | BLOCKED — requires a fresh backup and explicit user approval |

The next permitted step after approval is the focused `mka bootimage` build and
its static header, size, dependency and AVB checks. Flashing remains a separate
user-authorised operation with a demonstrated restore path.
