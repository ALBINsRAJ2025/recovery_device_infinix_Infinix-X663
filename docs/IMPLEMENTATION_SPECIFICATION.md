# X663 Implementation Specification

**Device:** Infinix Note 11 X663, MediaTek MT6768, Android 12 / SDK 31
**Task:** TASK 14 — independent architecture review
**Date:** 2026-11-28
**Status:** specification for the device-tree stage. No device tree, build
configuration or image was created by this task.

**Companion documents:** `docs/TWRP_ARCHITECTURE_DESIGN.md`,
`docs/DUAL_PARTITION_DESIGN.md`, `docs/BOOT_RESOURCE_DEPENDENCY_MAP.md`,
`docs/ARCHITECTURE_RISK_REGISTER.md`

Every requirement has an acceptance criterion and a validation method. A
requirement is not satisfied because the build succeeds; it is satisfied when the
named check passes. Status values are PASS, FAIL, BLOCKED, UNVERIFIED.

---

## 1. Preconditions

| # | Precondition | Status |
|---:|---|---|
| P-01 | `stock_firmware/` integrity verified (36 files, `sha256sum -c`) | PASS |
| P-02 | Boot header v2 geometry, addresses and sizes extracted | PASS |
| P-03 | Resource set extracted byte-identically (101 entries, 0 problems) | PASS |
| P-04 | Partition layout and by-name namespace verified (49 GPT rows, 58 names) | PASS |
| P-05 | AVB graph verified; `vendor_boot` outside it | PASS |
| P-06 | TWRP 12.1 source tree available and its ramdisk inspected | BLOCKED |
| P-07 | Independent review of Tasks 13–14 by a second agent | BLOCKED (R-19) |
| P-08 | Verified backup of the device's current `boot_a` | BLOCKED (needs user) |
| P-09 | Explicit user authorisation to flash | BLOCKED (needs user) |

P-06 must be cleared before REQ-BOOT-05, REQ-RAM-01 and REQ-SEC-04 can be
validated. P-08 and P-09 must be cleared before anything is written to the device.

---

## 2. Boot image requirements

### REQ-BOOT-01 — header version 2

The image shall be an Android boot image with header version 2.

| | |
|---|---|
| Acceptance | `unpack_bootimg` reports `header_version 2` and the v2-only fields (`header_size 1660`, `dtb_size`, `dtb_addr`) |
| Validation | `tools/aosp/avb` unpack, or `unpack_bootimg --boot_img out/boot.img` |
| Status | UNVERIFIED (no image built) |

### REQ-BOOT-02 — geometry reproduced exactly

| Field | Required value | Source |
|---|---|---|
| page size | 2048 | stock header |
| kernel offset | `0x40080000` | stock header |
| ramdisk offset | `0x47c80000` | stock header |
| tags offset | `0x4bc80000` | stock header |
| dtb offset | `0x4bc80000` | stock header |
| board | `CY-X663-H6915` | stock header |
| os_version | `12.0.0` | stock header |
| os_patch_level | `2023-09` | stock header |

| | |
|---|---|
| Acceptance | every field equals the stock value |
| Validation | field-by-field diff of `mkbootimg_args.txt` against the built header |
| Status | UNVERIFIED |

### REQ-BOOT-03 — kernel reused byte-for-byte

The kernel region shall be copied from `stock_firmware/boot.img` at offset 2,048,
length 10,855,427, without recompression or modification.

| | |
|---|---|
| Acceptance | SHA-256 of the built kernel region equals the stock region |
| Validation | `dd` both regions, compare |
| Status | UNVERIFIED |
| Note | this replaces the proposal's "minimal kernel"; no kernel source exists (R-01) |

### REQ-BOOT-04 — DTB reused byte-for-byte

The DTB region shall be the stock 119,464-byte DTB, and `dtbo_a` shall not be
modified.

| | |
|---|---|
| Acceptance | DTB region SHA-256 equal; `dtbo_a` untouched |
| Validation | `dtc -I dtb -O dts` on both, diff |
| Status | UNVERIFIED |
| Note | the base DTB `memory` node reports 998.1 MiB; LK patches it to 4.0 GiB. This is stock behaviour and must not be "fixed" |

### REQ-BOOT-05 — command line preserved verbatim

The command line shall be `bootopt=64S3,32N2,64N2 buildvariant=user`, with no
`androidboot.selinux` override added unless REQ-SEC-05 explicitly requires one.

| | |
|---|---|
| Acceptance | exact string match |
| Validation | read back from the built header |
| Status | UNVERIFIED |
| Note | the stock cmdline carries no `androidboot.selinux`, so recovery runs **enforcing**; that is a constraint, not an oversight |

### REQ-BOOT-06 — size ceiling enforced

The built image shall not exceed 33,554,432 bytes.

| | |
|---|---|
| Acceptance | compressed ramdisk ≤ 21,526,528 B; `original_image_size` ≤ 32,505,856 B; fixed-partition AVB output exactly 33,554,432 B on success; the build fails rather than truncating or padding past the limit |
| Validation | early `BOARD_RECOVERYIMAGE_MAX_RAMDISK_SIZE` assertion, post-packaging `avbtool info_image` size check, and generated-copy generic-AVB boundary tests |
| Status | UNVERIFIED |
| Budget | exact formula and 1 MiB safety-margin derivation in `docs/BOOT_IMAGE_SIZE_BUDGET.md`; the physical 22,566,912 B ceiling and generic-AVB 22,505,472 B boundary are not implementation targets |

### REQ-BOOT-07 — AVB decision recorded

The build shall either re-sign with a recorded test key or leave the stock
vbmeta's boot descriptor stale, and shall record which.

| | |
|---|---|
| Acceptance | a documented choice in the build log and commit message |
| Validation | `avbtool verify_image` on the result, plus a statement of what the descriptor now covers |
| Status | BLOCKED |
| Note | never report verity as passing when the descriptor is stale |

---

## 3. Ramdisk requirements

### REQ-RAM-01 — TWRP's closure is entirely in the ramdisk

Every `DT_NEEDED` of every executable in `/system/bin` shall resolve inside
`/system/lib64` in the ramdisk.

| | |
|---|---|
| Acceptance | zero unresolved `DT_NEEDED` for `recovery`, `init`, `ueventd`, `adbd`, `fastbootd`, `toybox` |
| Validation | `readelf -d` on each binary, then a file-existence check per name; repeat on device with `linker64 --list` |
| Status | PASS for the stock ramdisk (26/26); UNVERIFIED for TWRP |

### REQ-RAM-02 — linker configuration has two sections

`/system/etc/ld.config.txt` shall contain:

```text
dir.recovery = /system/bin
dir.resource = /resource/bin

[recovery]
namespace.default.isolated = false
namespace.default.search.paths = /system/${LIB}

[resource]
namespace.default.isolated = false
namespace.default.search.paths = /resource/${LIB}
namespace.default.search.paths += /system/${LIB}
```

and `early-init` shall copy it to `/linkerconfig/ld.config.txt` and `chmod 444` it.

| | |
|---|---|
| Acceptance | `linker64 --list /system/bin/recovery` shows `/system/lib64` only; `linker64 --list /resource/bin/hw/<service>` shows `/resource/lib64` then `/system/lib64` |
| Validation | device-side `--list`, then `LD_DEBUG=linker` on one service |
| Status | BLOCKED (needs TWRP source and a device) |
| Note | no `[default]` section: a binary matching no `dir.` entry must not exist |

### REQ-RAM-03 — `ueventd` rules for the TEE devices

`/system/etc/ueventd.rc` shall create the Trustonic character devices, because
`ueventd` runs before `/resource` exists:

```text
/dev/mobicore          0600   root   root
/dev/mobicore-user     0666   root   root
/dev/t-base-tui        0666   root   root
```

The mode/uid/gid values are taken from the vendor `ueventd.rc` (6,038 B,
`not_staged`) and must be re-read from it at implementation time rather than
copied from this document.

| | |
|---|---|
| Acceptance | `ls -l /dev/mobicore* /dev/t-base-tui` in recovery shows the expected nodes |
| Validation | device-side `ls` after boot |
| Status | BLOCKED |
| Note | without this, `mcDriverDaemon` opens nothing (R-06) |

### REQ-RAM-04 — resource mount is non-fatal

`post-fs` shall mount the resource partition read-only, and a failure shall not
abort the action or the boot.

```text
on post-fs
    mkdir /resource 0755 root root
    mount ext4 /dev/block/by-name/vendor_boot_a /resource ro
```

| | |
|---|---|
| Acceptance | with the partition erased, zeroed, or holding a non-ext4 image, recovery still reaches the TWRP UI |
| Validation | three deliberate corruptions on hardware, each followed by a boot |
| Status | BLOCKED (needs device) |

### REQ-RAM-05 — fstab written from the live namespace

`recovery.fstab` shall be authored from the 58 live `/dev/block/by-name/` entries.

| | |
|---|---|
| Acceptance | no entry names a partition absent from the live namespace; `_a`/`_b` used explicitly or `slotselect` deliberately; no `/cache`; no `md1dsp` |
| Validation | script that extracts every device path from the fstab and checks it against `block_by_name.txt` |
| Status | BLOCKED (fstab not written) |

### REQ-RAM-06 — hard exclusions in the fstab and in every write path

`preloader_a`, `preloader_b`, `preloader_raw_a`, `preloader_raw_b`,
`mmcblk0boot0`, `mmcblk0boot1`, `lk_a`, `lk_b`, `seccfg` shall not appear in any
mount or write path.

| | |
|---|---|
| Acceptance | grep of the fstab, the device tree and any script returns nothing |
| Validation | static grep in CI |
| Status | PASS (nothing written yet); must remain PASS |

### REQ-RAM-07 — drop the stock preloader symlink action

The stock `on post-fs` block that creates `preloader_a`/`preloader_b` symlinks and
runs `mtk_plpath_utils` shall not be carried into the TWRP recovery rc.

| | |
|---|---|
| Acceptance | the TWRP `init.recovery.mt6768.rc` contains no `exec ... mtk_plpath_utils` |
| Validation | read the built ramdisk's rc |
| Status | UNVERIFIED |
| Note | `mtk_plpath_utils` exits 255 on this device and serves a slot-switch path recovery does not use; carrying it adds preloader-adjacent code for no benefit |

---

## 4. Resource image requirements

### REQ-RES-01 — ext4 with a pinned feature set

| Parameter | Value |
|---|---|
| type | ext4 |
| block size | 4096 |
| inode size | 256 |
| inode count | 2048 |
| size | 67,108,864 B (the whole partition) |
| label | `X663RES` |
| reserved blocks | 0 |
| journal | none |

Allowed features: `sparse_super, large_file, filetype, dir_index, ext_attr,
extent, huge_file, flex_bg, metadata_csum, 64bit, dir_nlink, extra_isize`.
Forbidden: `has_journal, orphan_file, bigalloc, inline_data, ea_inode, casefold,
encrypt, verity, project`.

| | |
|---|---|
| Acceptance | `dumpe2fs -h` reports no forbidden feature; `e2fsck -fn` exits 0 |
| Validation | build-time gate that fails the build |
| Status | BLOCKED |
| Note | `orphan_file` is on by default from e2fsprogs 1.47.0 and needs Linux 5.15; the kernel here is 4.19.191 (R-05) |

### REQ-RES-02 — payload is byte-identical to the source images

| | |
|---|---|
| Acceptance | 97 regular files match their source SHA-256; 4 symlinks match their recorded targets |
| Validation | re-run the TASK 13 verification against the built image with `debugfs` |
| Status | PASS for the extracted set; UNVERIFIED for the image |

### REQ-RES-03 — symlinks are symlinks

`lib64/hw/gatekeeper.default.so`, `lib64/hw/gatekeeper.trustonic.so`,
`lib64/hw/kmsetkey.default.so` and `lib64/libmtk_drvb.so` shall be created as
symlinks with their original targets.

| | |
|---|---|
| Acceptance | `debugfs stat` shows `Fast link dest:` with the original target |
| Validation | per-link check against the source image |
| Status | BLOCKED (targets not yet recorded) |

### REQ-RES-04 — modes and ownership applied at image build time

Each entry's mode, uid and gid from `selinux_xattrs.csv` shall be applied when the
image is populated, not at runtime.

| | |
|---|---|
| Acceptance | `debugfs stat` matches the CSV for all 101 entries |
| Validation | automated comparison |
| Status | BLOCKED |

### REQ-RES-05 — no configuration files on the partition

`etc/ueventd.rc`, `etc/init/*.rc`, `etc/fstab.mt6768`, `etc/vintf/*` and
`odm/etc/*` shall not be placed on the resource partition.

| | |
|---|---|
| Acceptance | the image contains only `app/`, `bin/`, `lib64/` and the 10 system libraries |
| Validation | `debugfs ls -l -p` walk of the built image |
| Status | PASS (design), UNVERIFIED (image) |

---

## 5. SELinux requirements

### REQ-SEC-01 — the policy is in the ramdisk

All policy for the resource tree shall be compiled into `/sepolicy` in the
ramdisk. No policy file shall be read from `/resource`.

| | |
|---|---|
| Acceptance | the resource image contains no `*.cil`, `*_contexts`, or `sepolicy` |
| Validation | image walk |
| Status | PASS (design) |

### REQ-SEC-02 — `/resource` has a label

A `file_contexts` entry shall cover `/resource(/.*)?` with a type the recovery
policy defines.

| | |
|---|---|
| Acceptance | `restorecon -R /resource` reports no failure in recovery |
| Validation | device-side `restorecon -Rn` |
| Status | BLOCKED |

### REQ-SEC-03 — the resource domains are usable

The policy shall allow `recovery` to read and execute the resource tree, and shall
define or remap the domains for the staged services.

| | |
|---|---|
| Acceptance | zero `avc: denied` for the resource paths and services during a boot that starts them |
| Validation | `dmesg`/`logcat` scan after a boot |
| Status | BLOCKED |

### REQ-SEC-04 — every label on the image must exist in the built policy

The source labels recorded in `selinux_xattrs.csv` are vendor-policy types
(`hal_keymaster_default_exec`, `hal_gatekeeper_default_exec`,
`hal_tee_default_exec`, `mobicore_exec`, `trustonic_kmsetkey_ca_exec`,
`mobicore_vendor_file`, `same_process_hal_file`, `vendor_file`). The stock
recovery `/sepolicy` already defines all of them, so they can be applied as
recorded. The built TWRP policy must still be checked, because a build that
replaces the policy can drop them.

| | |
|---|---|
| Acceptance | every label used on the image is a defined type in the built `/sepolicy` |
| Validation | extract the label set from the image (`debugfs ea_get ... security.selinux`) and check each against the built policy's type list |
| Status | PASS for the stock policy (all eight names present); UNVERIFIED for a TWRP build |
| Note | a label whose type the policy does not define yields an unknown-context file, which is denied at open time and looks like a missing library |

The stock policy evidence:

```text
$ file firmware_extracted/01_boot/ramdisk/sepolicy
sepolicy: SE Linux policy v30 8 symbols 7 ocons      (1,134,993 B)

$ strings sepolicy | grep gatekeeper
gatekeeper_data_file
hal_gatekeeper_client
hal_gatekeeper_default_exec
hal_gatekeeper_hwservice
gatekeeperd_exec
hal_gatekeeper
gatekeeper_service
hal_gatekeeper_server
```

`resource_file` is **not** in the stock policy, so REQ-SEC-02 must either add it
or reuse `vendor_file`, which is present.

### REQ-SEC-05 — enforcing, unless a documented decision says otherwise

Recovery shall run enforcing, matching the stock cmdline (no `androidboot.selinux`
override). Any move to permissive shall be a recorded decision with a stated
reason and a plan to remove it.

| | |
|---|---|
| Acceptance | `getenforce` in recovery returns `Enforcing`, or a recorded exception exists |
| Validation | device-side `getenforce` |
| Status | UNVERIFIED |

---

## 6. Runtime requirements

### REQ-RT-01 — boot order

The sequence in `docs/TWRP_ARCHITECTURE_DESIGN.md` §18 shall hold, in particular:

| Constraint | Reason |
|---|---|
| `ld.config.txt` in place before any service starts | read at process start |
| `/resource` mounted after `ueventd` coldboot | the by-name node must exist |
| `/resource` mounted before `class_start default` | services and TWRP must see it |
| `recovery` never resolves a `DT_NEEDED` from `/resource` | fault isolation |
| `/resource` never appears in TWRP's auto-mounted fstab | single mount owner |

| | |
|---|---|
| Acceptance | the ordering is observable in `dmesg` with init logging |
| Validation | annotated `dmesg` from a device boot |
| Status | BLOCKED |

### REQ-RT-02 — degradation

Each row of the degradation matrix in `docs/DUAL_PARTITION_DESIGN.md` §8 shall
produce the stated outcome, and none shall prevent the TWRP UI.

| | |
|---|---|
| Acceptance | all eight rows exercised |
| Validation | eight deliberate failures on hardware |
| Status | BLOCKED |

### REQ-RT-03 — no RAM staging

The resource filesystem shall be mounted directly from the partition; its contents
shall not be copied to tmpfs.

| | |
|---|---|
| Acceptance | `free` before and after a resource-using operation shows no ~10 MiB tmpfs growth |
| Validation | device-side `free`/`df` |
| Status | PASS (design); UNVERIFIED (device) |

### REQ-RT-04 — decryption is a feature, not a foundation

TWRP shall start, draw, mount unencrypted `/data`, and back up partitions with the
resource partition absent.

| | |
|---|---|
| Acceptance | full TWRP session with `vendor_boot_a` erased |
| Validation | device test |
| Status | BLOCKED |

---

## 7. Safety requirements

### REQ-SAFE-01 — slot A only

Only `vendor_boot_a` and `boot_a` may be written. `vendor_boot_b` and `boot_b`
shall be untouched.

| | |
|---|---|
| Acceptance | every flash command names `_a` or the active slot explicitly |
| Validation | review of every command before execution |
| Status | PASS (nothing written) |

### REQ-SAFE-02 — no automatic flashing

No script shall flash, erase, reboot or format without an explicit user action.

| | |
|---|---|
| Acceptance | every destructive command requires a typed confirmation or a documented manual step |
| Validation | review |
| Status | PASS |

### REQ-SAFE-03 — restore path documented before the first flash

The restore command (`fastboot flash boot_a <stock boot.img>`) and the location of
a verified copy of the current `boot_a` shall be recorded before flashing.

| | |
|---|---|
| Acceptance | both exist in the repository's operational notes |
| Validation | review |
| Status | BLOCKED |

### REQ-SAFE-04 — backup is not assumed to be stock

The device's current `boot_a` is Magisk-patched. A backup of it is a Magisk
backup, not a stock image.

| | |
|---|---|
| Acceptance | the restore instruction names `stock_firmware/boot.img`, and states that it removes Magisk |
| Validation | review |
| Status | PASS (documented), UNVERIFIED (not executed) |

---

## 8. Test matrix

| ID | Test | Method | Status |
|---|---|---|---|
| T-01 | Boot header round-trips | unpack and compare all fields | BLOCKED |
| T-02 | Kernel and DTB byte-identical | SHA-256 | BLOCKED |
| T-03 | Image within 33,554,432 B | `stat` | BLOCKED |
| T-04 | All ramdisk `DT_NEEDED` resolve | `readelf` + file check | PASS (stock) |
| T-05 | Two-namespace search paths | `linker64 --list` | BLOCKED |
| T-06 | SONAME conflicts resolved | `LD_DEBUG=linker` | BLOCKED |
| T-07 | `/dev/mobicore*` present | `ls -l` in recovery | BLOCKED |
| T-08 | Resource mount succeeds | `mount`/`df` in recovery | BLOCKED |
| T-09 | Resource mount failure is non-fatal | erase, zero, wrong-fs | BLOCKED |
| T-10 | TWRP UI at 1080×2400 | visual | BLOCKED |
| T-11 | Touch works | visual | BLOCKED |
| T-12 | adb and fastbootd reachable | host `adb devices` | BLOCKED |
| T-13 | `/data` mounts when unencrypted | TWRP mount | BLOCKED |
| T-14 | `/data` decrypts (FBE) | TWRP decrypt | BLOCKED |
| T-15 | Backup of `boot_a` restores Android | flash and boot | BLOCKED |
| T-16 | ext4 feature gate fails the build on `orphan_file` | inject the feature | BLOCKED |

T-15 is the only test that proves the device is recoverable. It must be run
before T-14 is attempted.

---

## 9. Non-goals

| Not in scope | Reason |
|---|---|
| A real Android `vendor_boot` image | header v2, no AVB coverage, LK path unproven |
| A custom or minimal kernel | no source |
| Slot B as a fallback | `super` `_b` is zero-size |
| Kernel module staging | no module is needed; vermagic ties them to the stock kernel |
| Mounting `/vendor` in recovery | the resource partition supersedes it; `/vendor` is empty in the ramdisk |
| Modifying `super` or any logical partition | AVB and `liblp` |
| `fastboot boot` as the test path | unproven |
| SELinux permissive as a shortcut | would hide the policy work, not remove it |

---

## 10. Open items requiring the TWRP source tree

| # | Item | Blocks |
|---:|---|---|
| O-01 | The shape of TWRP 12.1's `ld.config.txt` | REQ-RAM-02 |
| O-02 | Whether its `recovery` links the keymaster client libraries | REQ-RAM-02, decryption |
| O-03 | Its `recovery.fstab` v2 syntax and `slotselect` handling | REQ-RAM-05 |
| O-04 | Its policy's ability to host vendor HAL services | REQ-SEC-03, REQ-SEC-04 |
| O-05 | Its ramdisk layout and whether `system/etc/ueventd.rc` is the right file | REQ-RAM-03 |
| O-06 | Its actual compressed ramdisk size against the 21,526,528 B cap and its `original_image_size` against 32,505,856 B | REQ-BOOT-06 |

None of these can be answered from this repository, and none is answered by
guessing in the device tree.

---

## 11. Validation status summary

| Area | Status |
|---|---|
| Firmware evidence (Tasks 10–13) | PASS |
| Architecture review | PASS (single-authored, see R-19) |
| Boot image build | BLOCKED |
| Resource image build | BLOCKED |
| Device tree | BLOCKED (not started, by design) |
| Device tests | BLOCKED (needs authorisation) |
| TWRP upstream assumptions | UNVERIFIED |
| Decryption | UNVERIFIED |
