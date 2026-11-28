# X663 Dual-Partition Design

**Device:** Infinix Note 11 X663, MediaTek MT6768 (reported MT6769H), Android 12 / SDK 31
**Task:** TASK 14 — independent architecture review
**Date:** 2026-11-28
**Companion documents:** `docs/TWRP_ARCHITECTURE_DESIGN.md` (element-by-element review),
`docs/BOOT_RESOURCE_DEPENDENCY_MAP.md` (what must be in the ramdisk),
`docs/ARCHITECTURE_RISK_REGISTER.md`, `docs/IMPLEMENTATION_SPECIFICATION.md`

This document specifies the two-partition split: recovery in `boot.img`, an optional
resource filesystem on the physical `vendor_boot` partition. It states the geometry,
the filesystem parameters, the mount model, the slot policy and the degradation
behaviour. Everything here is either read from firmware/live-device evidence or
marked as a design decision that still needs verification.

---

## 1. The two partitions

| | Recovery partition | Resource partition |
|---|---|---|
| Physical partition | `boot_a` | `vendor_boot_a` |
| Block device | `/dev/block/mmcblk0p28` | `/dev/block/mmcblk0p29` |
| GPT index | 28 | 29 |
| Sectors | 1,003,520 – 1,069,055 | 1,069,056 – 1,200,127 |
| Size | 33,554,432 B (32 MiB) | 67,108,864 B (64 MiB) |
| Contents | Android boot image, header v2 | raw ext4 filesystem, no boot header |
| Written by | LK fastboot, `flash boot_a` | TWRP `dd`, or fastboot `flash vendor_boot_a` |
| Read by bootloader | yes, always | **no** |
| AVB coverage | hash descriptor inside the boot vbmeta | none |
| Required to boot | yes | **no** |

Both rows are verified from `x663_stock_dump/sgdisk_mmcblk0.txt` and
`x663_stock_dump/block_by_name.txt`:

```text
28  1003520  1069055   32.0 MiB  boot_a
29  1069056  1200127   64.0 MiB  vendor_boot_a
```

### 1.1 Why `vendor_boot` and not another partition

| Candidate | Verdict | Evidence |
|---|---|---|
| `vendor_boot_a/b` | **chosen** | 64 MiB each, real block device, no AVB descriptor, nothing in the stock system mounts it, boot header v2 does not consume it |
| `cache` | unavailable | no `cache` partition exists in the 49-row GPT |
| `metadata` | rejected | 32 MiB, holds `vold` metadata encryption keys; corrupting it destroys `/data` access |
| `super` free space | rejected | dynamic partitions are AVB-verified and managed by `liblp`; carving space would break the metadata |
| `userdata` tail | rejected | FBE-encrypted, reformatted by every factory reset |
| `tranfs` | rejected | 32 MiB, MTK use unknown (`tranfs_block_device` label exists in the live policy) |
| `otp`, `flashinfo` | rejected | 0-byte / vendor-provisioned; hard-brick risk |
| `md1img_a`, `lk_a`, `tee_a` | rejected | boot-critical; corrupting them bricks the device |

`vendor_boot_b` (GPT 42, sectors 1,773,568 – 1,904,639, 64 MiB) is left untouched.
It is **not** a spare: writing it doubles the blast radius of a bad image with no
benefit, because slot B cannot boot Android anyway (`super` `_b` logical partitions
are declared zero-size — `firmware_extracted/04_super/reports/layout_summary.txt`).

---

## 2. Why the payload is not a `vendor_boot` image

An Android `vendor_boot` image is a boot image with header version 3 or 4. It is
consumed by the bootloader, which parses the header, loads the vendor ramdisk and
the DTB into fixed addresses, and passes the vendor ramdisk to the kernel. None of
that applies here:

| Requirement of a real `vendor_boot` image | Status on X663 |
|---|---|
| Header version 3 or 4 | The stock `boot.img` is version **2**; v3/v4 requires the boot ramdisk to be empty and recovery to live elsewhere |
| Bootloader parses and loads it | The scatter entry is `INVISIBLE`, `is_download false`, `is_upgradable false`; the bootloader has no reason to load it |
| AVB descriptor over it | None exists; it is absent from the live vbmeta digest set |
| MTK `vendorbootimg_decap` / `decap` handling in LK | Present in the LK image as a code path, never exercised on this device — UNKNOWN |
| `vendor_ramdisk` containing `first_stage_ramdisk/`, fstab, modules | Would duplicate and contradict the recovery ramdisk |

Writing a v3/v4 header there would ask LK to do something it has never done on
this hardware, and would make the partition a boot dependency — the opposite of
the fault-isolation goal.

**Decision: REJECTED as a `vendor_boot` image. The partition carries a bare ext4
filesystem with no header of any kind.** The first four bytes are the ext4
superblock magic `53 EF`, not `ANDROID!`.

Consequence: `fastboot flash vendor_boot_a resource.img` writes bytes blindly and
succeeds. That is acceptable and expected, but it means fastboot cannot validate
the payload, and `fastboot getvar` will never report anything about it.

---

## 3. Filesystem specification

### 3.1 Geometry

| Parameter | Value | Reason |
|---|---|---|
| Type | ext4 | `CONFIG_EXT4_FS=y` in the stock kernel, verified |
| Block size | 4,096 B | matches the eMMC logical block and the page size |
| Inode size | 256 B | required for `security.selinux` xattrs and nanosecond timestamps |
| Inode count | 2,048 | 101 files now; 20× headroom for later additions |
| Image size | 67,108,864 B (64 MiB) | the whole partition; see §3.3 |
| Reserved blocks | 0 | written only by root at build time |
| Label | `X663RES` | identifies the filesystem in `blkid` and in TWRP's mount log |
| Journal | **none** | see §3.2 |
| Owner of `/` | `0:0`, mode `0755` | consistent with the source partitions |

### 3.2 No journal — and the reason it is a correctness requirement, not an optimisation

The filesystem is written exactly once, at build time, and mounted read-only on the
device. A journal on a read-only mount can only ever be *replayed*, and replay is a
write. On a read-only mount of a dirty journal, ext4 either refuses the mount or
performs a write the design forbids. Removing the journal removes that failure mode
entirely and saves 4 MiB.

| Claim | Class |
|---|---|
| ext4 mounts read-only without a journal | VERIFIED (ext4 supports `^has_journal`) |
| The payload is never written on device | DESIGN RULE |
| If a writable mount is ever required, the image must be rebuilt with a journal | CONDITION |

### 3.3 Size budget

Arithmetic from the 4,096-byte block geometry. The exact figures must be confirmed
with `dumpe2fs` on the built image before flashing; they are not measured yet.

| Item | Blocks | Bytes |
|---|---:|---:|
| Payload (10,421,052 B, 101 entries) | 2,545 | 10,424,320 |
| Inode table (2,048 × 256 B) | 128 | 524,288 |
| Block bitmap (16,384 blocks, one group) | 1 | 4,096 |
| Inode bitmap | 1 | 4,096 |
| Superblock, group descriptors, reserved GDT | 3 | 12,288 |
| Backup superblock and GDT (`sparse_super`) | 2 | 8,192 |
| **Total used** | **2,680** | **10,977,280** |
| **Image total** | **16,384** | **67,108,864** |
| **Utilisation** | | **16.4 %** |

The image is sized to the whole partition rather than to the payload. Three
reasons:

1. An image equal in size to the partition overwrites every byte, so no
   unaccounted residue survives on a partition the design claims to own.
2. A single size cannot drift out of sync with the GPT. A smaller image would
   make "image size" and "partition size" two independent values, and a mismatch
   between them is a silent class of error on a blind `fastboot flash`.
3. The unused space costs nothing: the payload is 16.4 % of the filesystem and the
   remaining blocks are never read.

A 32 MiB image would also work on capacity grounds (the payload plus metadata is
10.98 MB). It is rejected for reasons 1 and 2, not for space.

### 3.4 The feature-set trap

`mke2fs` 1.47.0 and later **enables `orphan_file` and `metadata_csum_seed` by
default**. `orphan_file` was first supported in Linux 5.15; the X663 kernel is
4.19.191. A filesystem carrying `orphan_file` is rejected by that kernel with
`unknown filesystem feature`, and the resource partition silently fails to mount.

`metadata_csum_seed` is safe (kernel 4.4+), so it may stay.

Required feature set:

```text
sparse_super, large_file, filetype, dir_index, ext_attr,
extent, huge_file, flex_bg, metadata_csum, 64bit, dir_nlink, extra_isize
```

Forbidden: `has_journal`, `orphan_file`, `bigalloc`, `inline_data`, `ea_inode`,
`casefold`, `encrypt`, `verity`, `project`.

The build must not trust host defaults. It must pin the list and then **fail the
build** if `dumpe2fs -h` reports any feature outside the allowed set:

```text
dumpe2fs -h resource.img | sed -n 's/^Filesystem features: *//p'
```

| Claim | Class |
|---|---|
| `orphan_file` is on by default from e2fsprogs 1.47.0 | VERIFIED (e2fsprogs release notes, 1.47.0) |
| `orphan_file` needs Linux 5.15 | VERIFIED (same source) |
| The X663 kernel is 4.19.191 | VERIFIED (`kernel_info.txt`) |
| Therefore a default `mke2fs` image would not mount | VERIFIED (follows) |
| The CI host's `mke2fs` version | UNVERIFIED — must be printed in the build log |

This is the single most likely way for the resource partition to fail silently,
and it fails at mount time with a message that looks like a hardware fault.

---

## 4. Layout on the partition

```text
/resource/
├── app/
│   └── mcRegistry/            44 files, 5,451,468 B   Trustonic trusted-app registry
├── bin/
│   ├── mcDriverDaemon         732,376 B               TEE driver daemon
│   ├── kmsetkey_ca.trustonic   19,440 B               keymaster CA helper
│   └── hw/
│       ├── android.hardware.gatekeeper@1.0-service                    11,160 B
│       ├── android.hardware.keymaster@4.1-service.trustonic           97,824 B
│       ├── vendor.mediatek.hardware.keymaster_attestation@1.1-service 11,128 B
│       └── vendor.trustonic.tee@1.1-service                           73,544 B
└── lib64/                     41 entries, 2,894,168 B
    ├── 32 regular libraries
    ├── libmtk_drvb.so         symlink
    └── hw/                    8 entries
        ├── android.hardware.gatekeeper@1.0-impl.so   15,960 B
        ├── gralloc.default.so                        20,080 B
        ├── kmsetkey.trustonic.so                     19,600 B
        ├── libMcGatekeeper.so                        19,800 B
        ├── libSoftGatekeeper.so                      28,496 B
        ├── gatekeeper.default.so   symlink
        ├── gatekeeper.trustonic.so symlink
        └── kmsetkey.default.so     symlink
```

Plus 10 files from the system partition under `system/lib64/`, staged at the same
relative path so the vendor binaries' `DT_NEEDED` names resolve:

```text
android.hardware.graphics.common@1.0.so   @1.1.so   @1.2.so
android.hardware.graphics.mapper@4.0.so
android.hidl.memory@1.0.so   android.hidl.memory.token@1.0.so
libbacktrace.so   libhidlmemory.so   libunwindstack.so   libutilscallstack.so
```

Total: 101 entries, 10,421,052 B.

### 4.1 Path mapping rule

The layout preserves the *basename* of every library, because `DT_NEEDED` stores
basenames and the linker resolves them against `search.paths`. It does not need to
preserve the original `vendor/` or `system/` prefix. Flattening both source
partitions into one `/resource/lib64` is deliberate: the `[resource]` namespace has
a single search path, so a second directory would need a second `search.paths` line
for no benefit.

The one place the prefix must be preserved is `lib64/hw/`, because HAL modules are
looked up as `<libdir>/hw/<module>.default.so` by `libhardware`, not by the linker.

### 4.2 The four symlinks

`lib64/hw/gatekeeper.default.so`, `lib64/hw/gatekeeper.trustonic.so`,
`lib64/hw/kmsetkey.default.so` and `lib64/libmtk_drvb.so` are symlinks in the
source partitions (18–21 bytes). Their targets are resolved by `libhardware` at
`dlopen` time. They must be recreated as symlinks, not as copies of their targets,
or the HAL will load the wrong implementation when a `.default` module is meant to
select a vendor module.

| Claim | Class |
|---|---|
| All four are symlinks in the source | VERIFIED (`resource_manifest.csv`) |
| Their targets exist in the resource set | UNVERIFIED — the manifest does not record targets; must be checked before build |

If a target is not in the set, the link is dangling and the corresponding HAL
fails to load. That is a contained failure, not a boot failure.

---

## 5. Slot policy

| Rule | Reason |
|---|---|
| Only `vendor_boot_a` is ever written | slot A is the active slot; slot B is not a usable Android fallback |
| `vendor_boot_b` is never written by the same operation | a bad image would remove both slots at once |
| The resource image is slot-independent | it contains no `androidboot.slot_suffix` dependency |
| Recovery checks `ro.boot.slot_suffix` before flashing anything | guards against a future slot change |

Because the payload contains no slot-specific content, a slot switch would not
require a new resource image. Nothing in the payload reads `slot_suffix`.

---

## 6. Mount model

### 6.1 Who mounts, and when

`init`, in `post-fs`, before `late-init` reaches `boot` and `class_start default`.

| Requirement | Why |
|---|---|
| After `ueventd` coldboot | `/dev/block/by-name/vendor_boot_a` must exist |
| Before `class_start default` | the vendor HAL services and TWRP must both see `/resource` |
| Never in TWRP's `recovery.fstab` | one mount owner; TWRP must not be able to unmount its own library source |
| Read-only | the payload is immutable on device |
| Failure is non-fatal | the partition is optional |

The stock ramdisk already proves that `by-name` exists at `post-fs`: its own
`on post-fs` block creates `/dev/block/by-name/preloader_a`, which requires that
directory to exist. That is direct evidence for the ordering, not an assumption.

### 6.2 The directive

```text
on post-fs
    mkdir /resource 0755 root root
    mount ext4 /dev/block/by-name/vendor_boot_a /resource ro
```

`init`'s `mount` builtin logs a failure and lets the action continue, which is the
required behaviour. The alternative — a oneshot service running
`/system/bin/mount` — is equally acceptable and easier to observe in `dmesg`, but
it must be sequenced explicitly rather than left to `class_start default`.

| Claim | Class |
|---|---|
| `by-name` exists at `post-fs` | VERIFIED (stock `init.recovery.mt6768.rc`) |
| `mount` failure does not abort the action | INFERRED (init builtin semantics) — must be tested by deliberately corrupting the partition |
| `mount ext4` accepts a device path, not only an fstab entry | VERIFIED (`mount` builtin signature) |

### 6.3 Mount options

| Option | Reason |
|---|---|
| `ro` | payload is immutable; prevents accidental writes |
| no `noatime` | irrelevant on a read-only mount |
| no `errors=` | no writes can fail |
| no `discard` | the partition is never rewritten on device |
| no `check`/`fsck` | a mount-time fsck could write; never run it |

### 6.4 Why not mount it earlier or later

- **Earlier than `post-fs`** (e.g. `early-init`): the block device node does not
  exist yet.
- **Later than `class_start default`**: TWRP and the vendor services would start
  before their libraries are reachable.
- **From TWRP's fstab**: TWRP would gain an unmount path and a second mount would
  race `init`.

---

## 7. Ownership and labels

The workspace cannot set `security.selinux` or change ownership (the FUSE mount
rejects `chmod`/`symlink`, and `chown` is a silent no-op). Every entry's intended
mode, uid, gid and label is recorded in
`firmware_extracted/07_resources/reports/selinux_xattrs.csv` and must be applied by
the image builder.

Source labels, as recorded:

| Label | Entries | Meaning |
|---|---:|---|
| `u:object_r:mobicore_vendor_file:s0` | 44 | Trustonic TA registry |
| `u:object_r:vendor_file:s0` | 33 | vendor libraries and data |
| `u:object_r:system_lib_file:s0` | 10 | system libraries |
| `u:object_r:same_process_hal_file:s0` | 8 | HAL implementations loaded in-process |
| `u:object_r:hal_*_exec:s0` | 5 | HAL executables |
| `u:object_r:mobicore_exec:s0` | 1 | `mcDriverDaemon` |

The label on `/resource` itself has no stock precedent and must be chosen at
implementation time. Two options:

1. Reuse `u:object_r:vendor_file:s0` for the tree and grant `recovery` read/execute
   on `vendor_file`. Lowest policy cost, but conflates the resource tree with the
   (absent) `/vendor` mount.
2. Define a new `resource_file` type. Cleaner, but needs a `file_contexts` entry, a
   domain rule, and a `type_transition` for anything init creates there.

**Decision: APPROVED WITH CONDITIONS.** Either is acceptable; the choice must be
recorded in the commit that adds the policy, and the label must be applied to the
image, not to the mounted tree at runtime (a runtime `restorecon` on a read-only
filesystem cannot work).

---

## 8. Degradation matrix

The partition is optional. Each failure has a defined, contained outcome.

| Failure | Detection | Outcome |
|---|---|---|
| Partition erased / all zeros | `mount` fails (`bad magic number`) | TWRP boots; TEE and decryption unavailable; one log line |
| Partition holds a stock `vendor_boot` image | `mount` fails (no ext4 magic) | same |
| ext4 superblock valid, `orphan_file` set | `mount` fails (`unknown filesystem feature`) | same — this is the §3.4 trap |
| Filesystem corrupt mid-tree | `mount` succeeds, reads fail | the affected HAL fails to load; TWRP unaffected |
| Library truncated | `dlopen` fails | the one service fails; TWRP unaffected |
| Symlink target missing | `dlopen` of the module fails | the one HAL falls back or fails |
| Mount succeeds but `/resource` is empty | directory exists, no files | all vendor services fail; TWRP unaffected |
| `vendor_boot_b` also damaged | — | slot A recovery still boots; Android unaffected |

**Invariant:** no row in this table can prevent TWRP from reaching its UI. That
invariant is the acceptance test for the whole design, and it must be exercised by
deliberately writing a corrupt image to the partition on hardware, with a known
restore path.

### 8.1 The current state is the first row

A file `vendor_boot.bin` appeared in the worktree during this task: 67,108,864 B,
byte-identical to 64 MiB of zeros (`md5 7f614da9329cd3aebf59b91aadc30bf0`), no
non-zero byte. If it is a dump of `vendor_boot_a`, the partition is empty and the
first TWRP boot on the untouched device exercises the "partition erased" row
without any deliberate corruption.

Its provenance is unrecorded — this task neither created it nor can confirm which
partition was read — so this is INFERRED, not verified. It is a device dump and
must not be committed.

---

## 9. Update and restore procedure

| Operation | Command | Notes |
|---|---|---|
| Write the resource image (fastboot) | `fastboot flash vendor_boot_a resource.img` | blind write, no validation |
| Write from TWRP | `dd if=/resource.img of=/dev/block/by-name/vendor_boot_a bs=4096` | never to `vendor_boot_b` |
| Verify after write | `dd if=/dev/block/by-name/vendor_boot_a bs=4096 count=1 \| xxd \| head` | expect `53 ef` at offset 0x438 |
| Remove the resource partition | `fastboot erase vendor_boot_a` | must leave TWRP fully functional |
| Restore Android | `fastboot flash boot_a stock_boot.img` | removes Magisk and TWRP from slot A |

The resource image is never required to restore the device. That is the property
that makes this design safe to iterate on.

---

## 10. What is explicitly not on the partition

| Excluded | Where it goes instead | Reason |
|---|---|---|
| `etc/ueventd.rc` | ramdisk | read in `early-init` |
| `etc/init/*.rc` | device tree | parsed before `/resource` exists |
| `etc/fstab.mt6768` | nowhere — TWRP has its own | conflicting mount table |
| `etc/vintf/*` | nowhere | no servicemanager in recovery |
| `odm/etc/*` | nowhere | properties are set by the boot cmdline |
| kernel modules | nowhere | no module is needed; vermagic ties them to the stock kernel |
| TWRP's own libraries | ramdisk | must survive a missing partition |
| `/data`, `/metadata` mount points | TWRP fstab | not part of this design |

---

## 11. Decision register

| # | Decision | Class |
|---:|---|---|
| 1 | Use `vendor_boot_a` as the resource partition | APPROVED |
| 2 | Leave `vendor_boot_b` untouched | APPROVED |
| 3 | Raw ext4, no boot header | APPROVED |
| 4 | 64 MiB image covering the whole partition, 4,096-byte blocks, 2,048 inodes | APPROVED WITH CONDITIONS (dumpe2fs confirmation) |
| 5 | No journal | APPROVED WITH CONDITIONS (never mount rw) |
| 6 | Pin the ext4 feature set; reject `orphan_file` | APPROVED and mandatory |
| 7 | Mount from `init` `post-fs`, read-only | APPROVED WITH CONDITIONS (failure-path test) |
| 8 | Never mount from TWRP's fstab | APPROVED |
| 9 | Preserve basenames; flatten to one `lib64` | APPROVED |
| 10 | Recreate the four symlinks as symlinks | APPROVED WITH CONDITIONS (targets unverified) |
| 11 | Labels applied at build time | APPROVED WITH CONDITIONS (policy choice pending) |
| 12 | `/resource` label type | UNVERIFIED |
| 13 | Degradation matrix holds on hardware | UNVERIFIED (requires device test) |

---

## 12. Validation status

| Check | Status |
|---|---|
| Partition geometry cross-checked against GPT and by-name | PASS |
| `vendor_boot` absent from AVB | PASS |
| `CONFIG_EXT4_FS=y` in the stock kernel | PASS |
| Payload byte-for-byte identical to source images | PASS (0 problems, 97 files) |
| Feature set buildable and mountable on 4.19 | BLOCKED (no image built, no device test) |
| Mount failure is non-fatal | BLOCKED (needs device) |
| Symlink targets present | UNVERIFIED |
| SELinux label accepted by the recovery policy | BLOCKED (policy not written) |

No image was built and no partition was written for this review.
