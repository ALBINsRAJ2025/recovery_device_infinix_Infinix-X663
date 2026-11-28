# X663 TWRP 12.1 Architecture Design

**Device:** Infinix Note 11 X663, MediaTek MT6768 (reported MT6769H), Android 12 / SDK 31,
virtual A/B, slot A active
**Task:** TASK 14 — independent architecture review
**Date:** 2026-11-28
**Reviewer role:** principal recovery architect, read-only over Tasks 01–13 evidence

This document reviews the proposed two-partition architecture (minimal recovery in
`boot.img`, optional payload on the `vendor_boot` physical partition) against the
actual firmware and live-device evidence. Every major decision is classified
APPROVED, APPROVED WITH CONDITIONS, REJECTED or UNVERIFIED.

**Delegation note.** The independent reviewers requested for this task
(`firmware-forensics`, `twrp-device-auditor`, `boot-image-specialist`,
`recovery-resource-auditor`) could not run: each subagent terminated with
`Free usage limit reached`. The review below is therefore performed by the
primary agent. It is evidence-based but **not** independently countersigned, and
that gap is itself recorded in `docs/ARCHITECTURE_RISK_REGISTER.md` (R-19).

No file outside `docs/` was modified. No image was built, no partition written,
nothing mounted on a device.

---

## 0. Verdict summary

| # | Proposed element | Decision |
|---:|---|---|
| 1 | Stock-compatible boot header v2 in `boot.img` | **APPROVED** |
| 2 | "Minimal recovery kernel" | **REJECTED** — no kernel source exists; the stock kernel must be reused verbatim |
| 3 | TWRP bootstrap and all of its own shared libraries inside the ramdisk | **APPROVED** — this is the only design that survives a missing resource partition |
| 4 | "Early storage initialization" in the boot image | **APPROVED** — not required; the kernel and `ueventd` already do it before init reaches `fs` |
| 5 | Custom raw EXT4 filesystem on the `vendor_boot` physical partition | **APPROVED WITH CONDITIONS** |
| 6 | Recovery-compatible libraries staged on that partition and loaded by TWRP at runtime | **REJECTED as stated** — the recovery linker searches only `/system/${LIB}`; a namespace change is mandatory, and TWRP's own dependencies must never live there |
| 7 | Hardware data staged on that partition (`app/mcRegistry`, TEE registry) | **APPROVED WITH CONDITIONS** |
| 7a | Configuration files staged on that partition | **REJECTED** — every one of the 17 config references is `not_staged` |
| 8 | "Additional TWRP tools and utilities" staged on that partition | **APPROVED WITH CONDITIONS** — only as non-bootstrap binaries in their own linker namespace |
| 9 | Bootloader does not load the partition | **APPROVED** — verified from header v2, the empty scatter entry and the absence of any AVB descriptor |
| 10 | Recovery must start without the resource partition | **APPROVED and made mandatory** — it is the fault-isolation boundary |

The architecture is viable, but not in the form proposed. Three corrections are
load-bearing: the kernel cannot be minimal, the resource partition cannot serve
TWRP's own bootstrap dependencies, and it cannot own its own device-node rules.

---

## 1. Evidence base

Discovered and read for this review (not assumed):

| Evidence | What it settles |
|---|---|
| `firmware_extracted/01_boot/metadata/*` | header v2 fields, component offsets, sizes |
| `firmware_extracted/01_boot/ramdisk/system/etc/ld.config.txt` | the recovery linker namespace, 6 lines |
| `firmware_extracted/01_boot/ramdisk/system/etc/init/hw/init.rc` | init phases, `service recovery`, the `ld.config.txt` copy |
| `firmware_extracted/01_boot/ramdisk/init.recovery.mt6768.rc` | recovery-specific `init`/`fs`/`post-fs` actions |
| `firmware_extracted/01_boot/ramdisk/system/bin/recovery` | 26 `DT_NEEDED` entries, no `RPATH`/`RUNPATH` |
| `firmware_extracted/01_boot/ramdisk/system/lib64/*` | all 26 dependencies present |
| `firmware_extracted/07_resources/reports/dependency_graph.json` | 471 edges, 6 SONAME conflicts |
| `firmware_extracted/07_resources/reports/resource_manifest.csv` | 101 entries, placement, reasons |
| `firmware_extracted/07_resources/reports/elf_metadata.jsonl` | per-binary `NEEDED` lists |
| `firmware_extracted/07_resources/reports/config_references.csv` | 17 config files, all `not_staged`, with the TWRP action for each |
| `firmware_extracted/07_resources/reports/selinux_xattrs.csv` | source label, mode, uid/gid for all 101 entries |
| `x663_stock_dump/dmesg.txt` | mmc0 enumeration at 0.95 s, `magiskinit` present |
| `x663_stock_dump/proc_mounts.txt`, `ps_all.txt` | Magisk is installed and active |
| `x663_stock_dump/logcat_all.txt` | 1,564 AVC denials, every one `permissive=0` |
| `x663_stock_dump/fastboot_bootloader_vars.txt` | `slot-count: 2`, `slot-successful:a: yes`, `b: no` |
| `firmware_extracted/04_super/reports/layout_summary.txt` | `_b` logical partitions are zero-size |
| `docs/EVIDENCE_LEDGER.md`, `docs/BOOT_ARCHITECTURE.md`, `docs/PARTITION_LAYOUT.md` | consolidated prior findings |

Three facts discovered in this review were not in the Task 13 record and change
the risk picture:

1. **The live device is running Magisk.** `dmesg` shows `magiskinit` performing
   first- and second-stage init, `proc_mounts` shows `magisk` tmpfs overlays on
   `/debug_ramdisk` and `/system_ext/bin`, and `ps_all` shows `magiskd`. The
   device's current `boot_a` is therefore **not** `stock_firmware/boot.img`. The
   stock image remains the correct build base, but it does not describe the
   partition currently on the device, and any backup taken from the device will
   capture a Magisk-patched ramdisk.
2. **SELinux is enforcing.** All 1,564 `avc:` records in `logcat_all.txt` carry
   `permissive=0`. Recovery policy is therefore a real constraint, not a
   formality.
3. **The recovery linker has exactly one search path.** The stock ramdisk ships
   a 6-line `ld.config.txt` whose only namespace searches `/system/${LIB}`. Task
   12 flagged the namespace as an open question; the answer is now concrete and
   it invalidates the "libraries on the resource partition" proposal as written
   (§5).

---

## 2. Element 1 — boot image with header v2

| Check | Result | Class |
|---|---|---|
| Header version is 2 | `header_version 2`, v2-only fields present, no v3/v4 field | VERIFIED |
| Page size | 2,048 | VERIFIED |
| Kernel / ramdisk / DTB offsets | 2,048 / 10,858,496 / 27,062,272 | VERIFIED |
| Load addresses | `0x40080000`, `0x47c80000`, `0x4bc80000` | VERIFIED |
| Partition capacity | 33,554,432 B, five sources agree | VERIFIED |
| Stock image occupancy | 27,183,104 B, headroom 6,371,328 B | VERIFIED |

**Decision: APPROVED.** The recovery image must be a v2 image that reproduces the
verified addresses exactly.

---

## 3. Element 2 — "minimal recovery kernel"

**Decision: REJECTED.**

There is no kernel source tree for `4.19.191-g20c2dd72f5fd-dirty` in this
repository, so a kernel cannot be configured, built, reproduced or verified. A
"minimal" kernel is not a smaller configuration of an available source; it is an
unavailable artifact. The stock kernel is 25,264,128 B decompressed, gzip
compressed to 10,855,427 B, and every driver recovery needs is built in:
framebuffer, MTK keypad, MTK vibrator, FOCALTECH touch, MMC and MMC block, ext4,
f2fs, exFAT, VFAT, loop, dm-verity, dm-crypt, USB gadget, configfs, FunctionFS,
mass storage, Trustonic TEE, and FBE.

The correct statement of the design is: **stock kernel, minimal ramdisk.** The
kernel is copied byte-for-byte from `stock_firmware/boot.img` at offset 2,048,
length 10,855,427.

If a future stage obtains the vendor kernel source, this decision may be
revisited. Until then, "minimal kernel" is not achievable and must not appear in
the implementation specification.

---

## 4. Element 3 — TWRP bootstrap and libraries inside the ramdisk

**Decision: APPROVED, and mandatory.**

The requirement that recovery must start without the resource partition forces
this. The evidence that it is achievable:

| Check | Result | Class |
|---|---|---|
| `recovery` has 26 `DT_NEEDED` entries | listed in §5.1 | VERIFIED |
| All 26 are present in the stock ramdisk's `/system/lib64` | 26 of 26 | VERIFIED |
| `recovery` has no `RPATH` and no `RUNPATH` | `readelf -d` shows neither | VERIFIED |
| The recovery linker searches only `/system/${LIB}` | `ld.config.txt`, §5.2 | VERIFIED |

A TWRP build ships its own superset of those libraries. The consequence is that
TWRP's bootstrap closure must be satisfied entirely inside the ramdisk, and the
resource partition may contain **no library that TWRP itself links against**.

---

## 5. Element 4 — the dynamic linker model (the load-bearing correction)

### 5.1 TWRP's own dependency closure

`system/bin/recovery` requires, in order:

```text
android.hardware.health@2.0.so   android.hardware.boot@1.0.so
android.hardware.boot@1.1.so     libcutils.so        liblp.so
libstdc++.so                     libprotobuf-cpp-lite.so
libbase.so                       libbootloader_message.so
libcrypto.so                     libext4_utils.so    libfs_mgr.so
libfusesideload.so               libhidl-gen-utils.so
libhidlbase.so                   liblog.so           libselinux.so
libtinyxml2.so                   libutils.so         libz.so
libziparchive.so                 librecovery_ui.so   libc++.so
libc.so                          libm.so             libdl.so
```

All 26 resolve inside `/system/lib64` in the stock ramdisk. None requires
`/vendor` or any other partition.

### 5.2 What the recovery linker actually permits

The stock recovery ramdisk ships its own linker configuration, and init copies it
into place in `early-init`:

```text
# system/etc/ld.config.txt, 6 lines, verified content
dir.recovery = /system/bin
[recovery]
namespace.default.isolated = false
namespace.default.search.paths = /system/${LIB}
namespace.default.asan.search.paths = /data/asan/system/${LIB}
namespace.default.asan.search.paths += /system/${LIB}
```

`init.rc` early-init: `copy /system/etc/ld.config.txt /linkerconfig/ld.config.txt`.

| Consequence | Class |
|---|---|
| Exactly one namespace exists, named `recovery` | VERIFIED |
| Its only search path is `/system/${LIB}` (`lib64` for 64-bit processes) | VERIFIED |
| `/vendor/lib64` is **not** searched | VERIFIED |
| `/resource/lib64` is **not** searched | VERIFIED |
| A binary under `/system/bin` selects the `[recovery]` section by directory prefix | INFERRED (from `dir.recovery` and linker behaviour) |
| A library at `/resource/lib64/libfoo.so` is therefore invisible to `DT_NEEDED` resolution | VERIFIED (follows directly) |
| `dlopen()` of an absolute path outside the namespace is refused | INFERRED (bionic permitted-path model) |

This is the correction the proposal needs. "Additional libraries on the resource
partition" does not work by itself. It works only if the linker is told to look
there, and only if the search order is controlled per process family.

### 5.3 The SONAME conflict that decides the search order

Six libraries in the resource set share a SONAME with a library TWRP provides:

| Vendor library | SONAME |
|---|---|
| `lib64/libkeymaster4.so` | `libkeymaster4.so` |
| `lib64/libkeymaster4_1support.so` | `libkeymaster4_1support.so` |
| `lib64/libkeymaster4support.so` | `libkeymaster4support.so` |
| `lib64/libkeymaster_messages.so` | `libkeymaster_messages.so` |
| `lib64/libkeymaster_portable.so` | `libkeymaster_portable.so` |
| `lib64/libpuresoftkeymasterdevice.so` | `libpuresoftkeymasterdevice.so` |

A single flat search path cannot serve both families: whichever copy comes first
wins for everybody. Putting `/resource/${LIB}` first hands TWRP the vendor builds
of the keymaster client libraries; putting it second hands the vendor HAL service
TWRP's builds. Both are undefined behaviour against a vendor ABI.

**Resolution: two namespaces, selected by executable directory.**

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

| Process family | Section | Library order |
|---|---|---|
| `/system/bin/recovery`, `adbd`, `fastbootd`, TWRP tools | `[recovery]` | `/system/lib64` only |
| `/resource/bin/hw/*` vendor HAL services | `[resource]` | `/resource/lib64`, then `/system/lib64` |

This resolves all six conflicts: each family gets the build it was linked
against, and neither can shadow the other. It also preserves fault isolation,
because TWRP's own namespace never references `/resource`.

| Claim | Class |
|---|---|
| Section selection by `dir.` prefix is how bionic chooses a namespace set | INFERRED — must be verified against the TWRP 12.1 `linker64` |
| The two-section configuration is syntactically valid for that linker | INFERRED |
| TWRP 12.1's recovery ramdisk ships an equivalent 6-line `ld.config.txt` | INFERRED — must be read from the built ramdisk |

If section selection does not behave as inferred, the fallback is to place every
ELF object in the ramdisk and keep the resource partition data-only. That
fallback costs roughly 3.9 MiB of uncompressed ramdisk and needs no linker work.

---

## 6. Element 5 — custom EXT4 filesystem on `vendor_boot`

**Decision: APPROVED WITH CONDITIONS.**

| Support | Class |
|---|---|
| Real, kernel-enumerated 64 MiB block device (`mmcblk0p29`, `p42`) | VERIFIED |
| `CONFIG_EXT4_FS=y` | VERIFIED |
| Nothing in the stock system mounts or updates it | VERIFIED |
| No AVB descriptor, absent from the live vbmeta digest | VERIFIED |
| Header v2 does not consume `vendor_boot` | VERIFIED |
| Current contents read as 64 MiB of zeros (`vendor_boot.bin`, provenance unrecorded) | INFERRED |
| LK `vendorbootimg_decap` branch unproven | UNKNOWN |

Conditions (all binding):

1. Slot A only; `vendor_boot_b` is never written in the same operation.
2. The payload is a raw ext4 filesystem, never an Android `vendor_boot` image.
3. Mounted read-only.
4. Mounted by init before `class_start default`, not by TWRP's own fstab.
5. Every ELF object on it is reachable only through the `[resource]` namespace.
6. No object on it is required by `recovery`, `init`, `adbd` or `fastbootd`.
7. Missing or corrupt partition degrades features, never prevents boot.
8. No configuration file is placed on it (§6.1).

### 6.1 What may and may not live on the partition

The resource manifest records `not_staged` for **all 17 configuration files** it
inventoried (`config_references.csv`). That is not an oversight, and it decides
the contents of the partition:

| Item | Bytes | Placement | Reason |
|---|---:|---|---|
| `app/mcRegistry` (44 TEE trusted-application files) | 5,451,468 | partition | data, read by `mcDriverDaemon` after mount |
| vendor `lib64/*` (41 entries: 37 files, 4 symlinks) | 2,894,168 | partition | vendor ELF closure, `[resource]` namespace |
| vendor `bin/*` (6 files: `mcDriverDaemon`, 4 HAL services, `kmsetkey_ca.trustonic`) | 945,472 | partition | vendor executables, `[resource]` namespace |
| system `lib64/*` (10 files) | 1,129,944 | partition | HAL client libraries, `[resource]` namespace |
| `etc/ueventd.rc` | 6,038 | **ramdisk** | read by `ueventd` in `early-init`, before `/resource` exists |
| `etc/init/*.rc` (8 files) | — | **device tree** | init parses them before `/resource`; must be redeclared |
| `etc/fstab.mt6768`, `etc/vintf/*`, `odm/etc/*` | — | **nowhere** | reference only; TWRP supplies its own |

The `ueventd` row is another load-bearing correction in this review. The
resource partition cannot own the device-node rules for the hardware it ships
drivers for, because `ueventd` consumes its rules in `early-init`, long before
`/resource` is mounted, and it cannot re-read them afterwards. `/dev/mobicore`,
`/dev/mobicore-user` and `/dev/t-base-tui` must therefore be created from the
**ramdisk** `ueventd.rc`, or `mcDriverDaemon` will start and immediately fail to
open its character device.

| Claim | Class |
|---|---|
| `ueventd.rc` is read in `early-init`, before `post-fs` | VERIFIED (`init.rc` `start ueventd`) |
| `/dev/mobicore*` rules exist only in the vendor `ueventd.rc` | VERIFIED (`config_references.csv`, 6,038 B, `not_staged`) |
| The rules must be duplicated into the ramdisk | INFERRED (follows directly) |

---

## 7. Element 6 — storage initialisation timing

**Decision: NOT REQUIRED as a boot-image feature.**

The kernel enumerates the eMMC before init runs:

| Event | Time |
|---|---:|
| `mmc0: CQHCI version 5.10` | 0.948 s |
| bus width 8, HS timing, 200 MHz | 1.036 s |
| tuning complete | 1.038 s |
| `init: Opening SELinux policy` | 1.892 s |

`ueventd` starts in `early-init` and coldboots `/sys`, which creates
`/dev/block/by-name/*` (58 entries, verified live). By the time init reaches
`fs` and `post-fs`, `vendor_boot_a` is addressable.

There is nothing for the boot image to initialise early. The only ordering
requirement is that the resource mount happens after `ueventd` and before
`class_start default`, which `post-fs` satisfies.

---

## 8. Element 7 — AVB and partition protection

| Item | Value | Class |
|---|---|---|
| Device state | unlocked, `verifiedbootstate=orange`, `flash.locked=0` | VERIFIED |
| `boot` hash descriptor | 27,183,104 B, in the embedded vbmeta | VERIFIED |
| `dtbo` descriptor | hash over 49,472 B, in the main vbmeta | VERIFIED |
| `vendor_boot` coverage | none, anywhere | VERIFIED |
| Live vbmeta digest | `f65d8f58…` over 9,408 B, reproduced exactly | VERIFIED |
| `veritymode` | `enforcing`, `managed=yes` | VERIFIED |

Repacking `boot.img` invalidates the `boot` hash descriptor. Because the device
is orange, the bootloader does not refuse it, but `ro.boot.vbmeta.digest` no
longer describes the flashed set. The resource partition is outside AVB
entirely, so its contents are unauthenticated: this is a trust boundary, not a
verification path, and must be documented as such.

**Decision: APPROVED WITH CONDITIONS.** The AVB option (re-sign with a test key,
or accept a stale descriptor) must be chosen explicitly and recorded; verity must
never be reported as passing when it is not.

---

## 9. Element 8 — resource filesystem mounting

| Requirement | Value | Class |
|---|---|---|
| Device | `/dev/block/by-name/vendor_boot_a` | VERIFIED |
| Type | ext4 | VERIFIED (kernel) |
| Mount point | `/resource` — no stock consumer | INFERRED (choice) |
| Mounted by | init, in `post-fs` | INFERRED (design) |
| Options | `ro`, no verity, no checkpoint | INFERRED |
| Before | `late-init` → `boot` → `class_start default` | VERIFIED (init order) |
| If mount fails | continue without it | INFERRED (design requirement) |

TWRP's own `recovery.fstab` must **not** auto-mount `/resource`: a second mount
of the same block device after init has mounted it is a conflict, and TWRP must
not gain the ability to unmount its own library source.

---

## 10. Element 9 — SELinux implications

| Item | Value | Class |
|---|---|---|
| Live device | enforcing, 1,564 denials, all `permissive=0` | VERIFIED |
| Recovery policy | contains `recovery` domain + 10 `recovery_*` types | VERIFIED |
| Stock `/resource` label | no rule exists; no `resource_file` type either | VERIFIED |
| Vendor types in the recovery policy | `mobicore`, `mobicore_vendor_file`, `hal_keymaster_default`, `hal_gatekeeper_default_exec`, `hal_tee_default`, `trustonic_kmsetkey_ca`, `same_process_hal_file`, `vendor_file` all present | VERIFIED |
| Label to assign | must be set at image creation; the workspace cannot set xattrs | BLOCKED (apply) |
| Allow rules for `/resource` | absent; must be added | INFERRED |
| TWRP policy content | not in this repository | UNVERIFIED |
| Vendor HAL services under TWRP policy | unproven | UNVERIFIED |

The stock recovery `/sepolicy` is a 1,134,993-byte SELinux policy v30 that
already defines every vendor type the resource set is labelled with. That
removes one suspected blocker: the recorded labels can be applied as they are,
and the exec types that `init` needs for a domain transition already exist. A
new `resource_file` type is therefore optional, not required — `vendor_file` is
present and is the cheaper choice.

What is still missing is narrower than "no policy": a `file_contexts` entry for
`/resource(/.*)?`, and the allow rules that let `recovery` (and the domains the
services run in) read and execute from it. Those rules are not in the stock
policy because the tree does not exist in stock.

This remains the largest unquantified area of the design and is recorded as a
condition, not a solved problem.

---

## 11. Element 10 — kernel modules

| Check | Result | Class |
|---|---|---|
| Modules shipped in `vendor` | 19 | VERIFIED |
| Vermagic | all `4.19.191-g20c2dd72f5fd-dirty` | VERIFIED |
| Modules required by recovery | none | INFERRED |
| `udc_lib.ko` | zlib helper, not a USB driver | VERIFIED |
| `f2fs_compress` rc/file mismatch | rc names `f2fs_compress.ko`, file is `f2fs_compress_ko.ko` | VERIFIED |

**Decision: APPROVED — stage no kernel modules.** Recovery must not depend on
`/vendor/lib/modules` being mounted, and the one module the stock rc tries to
load cannot load because of a stock packaging defect.

---

## 12. Element 11 — RAM staging

| Model | RAM cost | Status |
|---|---:|---|
| Loop-mount the ext4 image directly | page cache | preferred; `CONFIG_BLK_DEV_LOOP=y`, 31 live loop devices |
| Mount the raw partition directly | page cache | simplest; no loop needed |
| Copy into tmpfs | ≥ 9.94 MiB | fallback; `MemTotal` 3,853,760 kB |

**Decision: APPROVED — no RAM staging is required.** The partition is mounted
directly; the ext4 payload is read from flash on demand. A 10 MiB tmpfs copy is
affordable but unnecessary.

---

## 13. Element 12 — recovery fstab and partition mapping

TWRP must not inherit the stock `recovery.fstab`. That file is the unmodified
MediaTek `fstab.in.mt6768` template: 40 mount entries, 24 of which resolve and 16
of which do not — 13 slotted partitions named without `slotselect` (`lk`, `lk2`,
`logo`, `tee1`, `tee2`, `scp1`, `scp2`, `sspm_1`, `sspm_2`, `md1img`, `gz1`,
`gz2`, `spmfw`) and 3 names that exist nowhere (`md1dsp`, `dtbo`, `vbmeta`). Two
further lines are vold-managed wildcard devices (`/devices/platform/externdevice*`,
`/devices/platform/mt_usb*`), not partitions.

**Decision: APPROVED WITH CONDITIONS.** The fstab is written from the live
58-name namespace, `/cache` is not declared (it does not exist; `/tmp` is the
tmpfs the stock init already mounts), and the preloader and bootloader aliases are
hard exclusions.

---

## 14. Element 13 — encryption and userdata

| Item | Value | Class |
|---|---|---|
| Crypto state | encrypted, `file` (FBE) | VERIFIED |
| Algorithm | `aes-256-xts:aes-256-cts`, v2 | VERIFIED |
| Metadata encryption | `ro.crypto.metadata.enabled=true`, keys under `/metadata` | VERIFIED |
| Key type | `FS_IOC_ADD_ENCRYPTION_KEY` | VERIFIED |
| Gatekeeper | Trustonic | VERIFIED |
| TWRP FBE support for this vendor stack | not in this repository | UNVERIFIED |
| Vendor keymaster service under recovery SELinux | unproven | UNVERIFIED |

**Decision: UNVERIFIED.** Decryption is a feature of the design, not a
foundation of it. TWRP must start, display, mount `/data` when it is not
encrypted, and back up partitions, whether or not decryption works.

---

## 15. Element 14 — normal Android boot preservation

This is the weakest part of the proposal and needs a clear answer.

| Fact | Value | Class |
|---|---|---|
| Active slot | A | VERIFIED |
| `boot_b` exists at full size | 33,554,432 B | VERIFIED |
| `slot-successful:a` / `b` | yes / no | VERIFIED |
| `super` `_b` logical partitions | declared size 0, no extents | VERIFIED |
| Device runs Magisk | `magiskinit`, `magiskd`, tmpfs overlays | VERIFIED |
| `fastboot boot` support | not evidenced | UNVERIFIED |

Three consequences:

1. **Slot B is not an Android fallback.** `boot_b` is a full-size partition, but
   `system_b`, `vendor_b`, `product_b` and `system_ext_b` are zero-size, so a slot
   B Android boot cannot mount a system. Slot B is usable for recovery only.
2. **Flashing TWRP to `boot_a` ends normal boot from that slot.** Recovery-in-boot
   is exactly that: the slot boots recovery. Restoring Android means reflashing
   `stock_firmware/boot.img` through LK fastboot, which also removes Magisk.
3. **The device's current `boot_a` is Magisk-patched**, so the stock image is the
   correct restore source but not a copy of what is on the device now.

**Decision: APPROVED WITH CONDITIONS.** The design must state that normal boot is
replaced, that the restore path is LK fastboot plus the stock image, and that
Magisk will be removed by that restore. Temporary booting of TWRP without
flashing is UNVERIFIED and must not be promised.

---

## 16. Element 15 — TWRP 12.1 upstream requirements

| Requirement | Status |
|---|---|
| TWRP 12.1 branch exists and targets SDK 31 | UNVERIFIED — no TWRP source in this repository |
| Its recovery ramdisk ships `ld.config.txt` of the same shape | UNVERIFIED |
| Its `recovery` binary links the keymaster client libraries | UNVERIFIED |
| Its fstab v2 syntax matches the plan | UNVERIFIED |
| Its SELinux policy can host the vendor HAL services | UNVERIFIED |

The specification in `docs/IMPLEMENTATION_SPECIFICATION.md` states the required
behaviour and leaves the exact TWRP-side variable and file names to be confirmed
against the selected revision, rather than inventing them.

---

## 17. Element 16 — failure when the resource partition is missing or corrupt

The design rule: **the resource partition is optional at boot.**

| Failure | Required behaviour |
|---|---|
| Partition erased | TWRP starts; TEE/decryption unavailable; an error is shown |
| Partition contains garbage | `mount` fails; TWRP starts; no ELF is loaded from it |
| Filesystem corrupt | mount fails or reads fail; TWRP starts |
| Mount succeeds but a library is truncated | only the vendor service that loads it fails |
| `vendor_boot_b` also damaged | slot A still boots recovery; Android is unaffected |

This works only because §4 holds: nothing TWRP needs at startup lives there.

---

## 18. Boot-to-TWRP initialisation sequence

Every step is marked with its evidence class. Steps marked **[new]** do not exist
in the stock boot and are added by this design.

```text
 1. LK reads boot_a, header v2                                      VERIFIED
 2. LK loads kernel @ 0x40080000, ramdisk @ 0x47c80000,
    dtb @ 0x4bc80000                                                VERIFIED
 3. LK applies the dtbo_a overlay (57 fragments)                    VERIFIED
 4. LK detects the panel and writes atag,videolfb-lcmname            INFERRED
 5. LK sets androidboot.*: slot_suffix=_a, verifiedbootstate=orange,
    veritymode=enforcing, force_normal_boot                          VERIFIED
 6. LK verifies the boot hash descriptor; orange state, not enforced VERIFIED
 7. Kernel starts; mmc0 enumerated and tuned by 1.04 s               VERIFIED
 8. init starts
 9. early-init: restorecon /postinstall; copy ld.config.txt to
    /linkerconfig/ld.config.txt; start ueventd;
    setprop sys.usb.configfs 0                                      VERIFIED
10. ueventd coldboots /sys and creates /dev/block/by-name/* (58),
    applying ueventd.rc ownership rules                             VERIFIED
11. init: export ANDROID_ROOT/DATA/EXTERNAL_STORAGE; symlink /bin,
    /etc; mkdir /sdcard /system /data /cache /sideload /mnt/system;
    mount tmpfs /tmp; setprop sys.usb.configfs 1                    VERIFIED
12. fs: mount configfs /config; create usb_gadget/g1; mkdir
    /dev/usb-ffs/{adb,fastboot}; mount functionfs for both           VERIFIED
13. post-fs: create preloader_a/b symlinks; exec mtk_plpath_utils
    (fails 255, harmless)                                           VERIFIED
14. post-fs [new]: mkdir /resource; mount -t ext4 -o ro
    /dev/block/by-name/vendor_boot_a /resource
    on failure: log, continue without it                            INFERRED
15. late-init: trigger early-fs, fs, post-fs, post-fs-data,
    firmware_mounts_complete, early-boot, boot                      VERIFIED
16. boot: class_start default                                       VERIFIED
17. service recovery starts /system/bin/recovery with
    seclabel u:r:recovery:s0                                        VERIFIED
18. TWRP reads its own recovery.fstab; does not mount /resource      INFERRED
19. TWRP UI on the legacy framebuffer, 1080x2400                     INFERRED
20. adbd / fastbootd start on request via sys.usb.config             VERIFIED
21. on decrypt request [new]: init starts the vendor keymaster
    service from /resource/bin/hw under the [resource] namespace     INFERRED
22. TWRP mounts /data (f2fs) and /metadata (ext4) as required        VERIFIED
```

Ordering constraints, stated as requirements:

| Constraint | Reason |
|---|---|
| `ld.config.txt` in place before any service starts | it is read at process start |
| `/resource` mounted before `class_start default` | vendor services and TWRP must see it |
| `/resource` mounted after `ueventd` coldboot | the by-name node must exist |
| `recovery` never links against `/resource` | fault isolation |
| `/resource` never in TWRP's auto-mounted fstab | single mount owner |

---

## 19. Decision register

| # | Decision | Class | Condition or reason |
|---:|---|---|---|
| 1 | Boot header v2, verified addresses | APPROVED | — |
| 2 | Stock kernel reused verbatim | APPROVED | replaces "minimal kernel" |
| 3 | TWRP bootstrap fully in ramdisk | APPROVED | mandatory |
| 4 | No custom early storage init | APPROVED | kernel + ueventd suffice |
| 5 | Raw ext4 on `vendor_boot_a` | APPROVED WITH CONDITIONS | 8 conditions, §6 |
| 6 | Libraries loaded from resource partition | REJECTED as stated | linker searches `/system/${LIB}` only |
| 7 | Two-namespace linker configuration | APPROVED WITH CONDITIONS | section selection must be verified |
| 8 | Data-only fallback for the resource partition | APPROVED | if namespaces fail |
| 9 | Vendor HAL services from `/resource/bin` | APPROVED WITH CONDITIONS | needs SELinux policy |
| 9a | Configuration files on the resource partition | REJECTED | all 17 are `not_staged`; init reads them first |
| 9b | `/dev/mobicore*` rules carried in the ramdisk `ueventd.rc` | APPROVED and mandatory | `ueventd` runs before `/resource` exists |
| 10 | No kernel modules staged | APPROVED | — |
| 11 | Direct mount, no RAM staging | APPROVED | — |
| 12 | fstab written from live namespace | APPROVED WITH CONDITIONS | no `/cache`, hard exclusions |
| 13 | `/resource` mounted by init, read-only | APPROVED WITH CONDITIONS | not by TWRP fstab |
| 14 | Recovery starts without resource partition | APPROVED | mandatory fault-isolation rule |
| 15 | FBE decryption support | UNVERIFIED | vendor stack + policy unproven |
| 16 | Normal Android boot preservation | APPROVED WITH CONDITIONS | replaced, not preserved; restore via fastboot |
| 17 | Slot B as Android fallback | REJECTED | `super` `_b` is zero-size |
| 18 | `fastboot boot` temporary recovery | UNVERIFIED | no evidence of support |
| 19 | AVB handling | APPROVED WITH CONDITIONS | option must be chosen and recorded |
| 20 | Independent subagent review completed | REJECTED | subagents failed on usage limit |

---

## 20. Non-actions

```text
No device tree created.      No build configuration created.
No boot.img built.           No EXT4 image built.
No partition written.        No vbmeta patched.
No device booted.            No stock file modified.
```

The only files changed by this task are under `docs/`.
