# X663 Architecture Risk Register

**Device:** Infinix Note 11 X663, MediaTek MT6768, Android 12 / SDK 31
**Task:** TASK 14 — independent architecture review
**Date:** 2026-11-28
**Companion documents:** `docs/TWRP_ARCHITECTURE_DESIGN.md`, `docs/DUAL_PARTITION_DESIGN.md`,
`docs/BOOT_RESOURCE_DEPENDENCY_MAP.md`, `docs/IMPLEMENTATION_SPECIFICATION.md`

Severity is the consequence if the risk materialises. Likelihood is the chance it
materialises with the design as written. Class is the evidence class of the risk
itself: VERIFIED means the condition is observed, INFERRED means it follows from
observed facts, UNKNOWN means the evidence does not settle it.

---

## 0. Summary

| ID | Risk | Sev | Likelihood | Class |
|---|---|---|---|---|
| R-01 | No kernel source; "minimal kernel" is unachievable | High | Certain | VERIFIED |
| R-02 | Resource libraries invisible to the linker as proposed | Critical | Certain | VERIFIED |
| R-03 | Two-section `ld.config.txt` behaviour unverified on TWRP's linker | High | Medium | UNKNOWN |
| R-04 | Six keymaster SONAMEs contested between TWRP and vendor | High | High | VERIFIED |
| R-05 | `orphan_file` makes the resource filesystem unmountable | High | High | VERIFIED |
| R-06 | `/dev/mobicore` absent in recovery; TEE daemon dead | High | Certain | VERIFIED |
| R-07 | No SELinux policy for `/resource`; services denied | Critical | Certain | VERIFIED |
| R-08 | Vendor HALs expect `servicemanager`; recovery has none | High | High | INFERRED |
| R-09 | FBE decryption unproven on this vendor stack | Medium | High | UNKNOWN |
| R-10 | Normal Android boot is replaced, not preserved | High | Certain | VERIFIED |
| R-11 | Slot B cannot boot Android; no slot fallback | High | Certain | VERIFIED |
| R-12 | Device runs Magisk; on-device `boot_a` is not the stock image | Medium | Certain | VERIFIED |
| R-13 | Repacked `boot.img` invalidates the AVB hash descriptor | Medium | Certain | VERIFIED |
| R-14 | Writing both `vendor_boot` slots doubles the blast radius | High | Low | VERIFIED |
| R-15 | LK `vendorbootimg_decap` path unproven | Low | Low | UNKNOWN |
| R-16 | `vendor_boot_a` reads as all zeros; dump provenance unrecorded | Low | Certain | INFERRED |
| R-17 | `fastboot boot` (temporary recovery) unproven | Medium | Medium | UNKNOWN |
| R-18 | Preloader partitions are a hard-brick hazard | Critical | Low | VERIFIED |
| R-19 | No independent subagent review was possible | Medium | Certain | VERIFIED |
| R-20 | An RSA private key sits untracked in the worktree | High | Certain | VERIFIED |
| R-21 | Display only via legacy framebuffer; no DRM/KMS | Low | Certain | VERIFIED |
| R-22 | Boot image size ceiling is tight | Medium | Medium | VERIFIED |
| R-23 | Stock `recovery.fstab` names 16 partitions that do not exist | Medium | Certain | VERIFIED |
| R-24 | Data-only fallback costs ~5 MB of ramdisk | Medium | Low | INFERRED |
| R-25 | Resource image write is unvalidated by fastboot | Low | Certain | VERIFIED |
| R-26 | Four symlink targets unverified | Low | Medium | UNKNOWN |
| R-27 | TWRP 12.1 upstream assumptions unverified | High | Medium | UNKNOWN |
| R-28 | Boot/vendor/system build fingerprints disagree | Medium | Certain | VERIFIED |

---

## 1. Blocking and design-invalidating risks

### R-01 — No kernel source; "minimal kernel" is unachievable

| | |
|---|---|
| Severity | High |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | No kernel tree in the repository; kernel is `4.19.191-g20c2dd72f5fd-dirty`, 10,855,427 B compressed, 25,264,128 B decompressed |

The proposal calls for a "minimal recovery kernel". No source exists for that
kernel, so no configuration, build or reproduction is possible. The only kernel
available is the stock one, and it is already the right one: every driver recovery
needs is built in.

**Mitigation:** reuse the stock kernel byte-for-byte. Restate the design as
"stock kernel, minimal ramdisk". **Residual:** none. **Verification:** SHA-256 of
the kernel region in the built image equals the stock region.

### R-02 — Resource libraries are invisible to the linker as proposed

| | |
|---|---|
| Severity | Critical |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `system/etc/ld.config.txt`, 6 lines, `namespace.default.search.paths = /system/${LIB}` |

The stock recovery linker has exactly one namespace with exactly one search path.
A library placed at `/resource/lib64` cannot satisfy any `DT_NEEDED` of a binary
in `/system/bin`. The proposal as written would produce a resource partition that
mounts correctly and does nothing.

**Mitigation:** two-section `ld.config.txt` (§2.6 of the dependency map).
**Residual:** R-03, R-04. **Verification:** `linker64 --list` on device.

### R-07 — No SELinux policy for `/resource`

| | |
|---|---|
| Severity | Critical |
| Likelihood | Certain |
| Class | VERIFIED (gap) |
| Evidence | Live device enforcing, 1,564 AVC records all `permissive=0`; recovery policy contains `recovery` and 10 `recovery_*` types; no `resource` type exists |

A mounted `/resource` with no `file_contexts` entry and no domain rules gives the
staged services a label nobody may read. The stock policy has no notion of this
tree.

**Mitigation:** add a file context and a domain rule to the recovery policy,
compiled into the ramdisk. **Residual:** policy content is unknown until written;
the choice of label type is still open. **Verification:** boot with the policy and
confirm zero `avc: denied` for the resource services.

---

## 2. High-severity implementation risks

### R-03 — Two-section `ld.config.txt` behaviour unverified

| | |
|---|---|
| Severity | High |
| Likelihood | Medium |
| Class | UNKNOWN |
| Evidence | No TWRP source in this repository; the stock ramdisk's linker is the only one available for inspection |

The design depends on `dir.<name> = <path>` selecting a section by executable
directory. That is the documented bionic mechanism, but it is not verified against
the linker TWRP 12.1 will ship, and a binary matching no `dir.` entry falls into
behaviour that is not specified by the config file.

**Mitigation:** verify with `linker64 --list` on the built ramdisk before relying
on it; keep the data-only fallback (R-24) designed and costed.
**Verification:** steps 3–5 of §2.7 of the dependency map.

### R-04 — Six keymaster SONAMEs contested

| | |
|---|---|
| Severity | High |
| Likelihood | High |
| Class | VERIFIED |
| Evidence | `dependency_graph.json` `soname_conflicts`: `libkeymaster4`, `libkeymaster4_1support`, `libkeymaster4support`, `libkeymaster_messages`, `libkeymaster_portable`, `libpuresoftkeymasterdevice` |

With one flat search path, one family silently gets the other's build. The failure
mode is not a missing library but a wrong-ABI library, which can load and then
misbehave.

**Mitigation:** separate namespaces so each family resolves its own build.
**Verification:** `LD_DEBUG=linker` on a vendor service, confirming the opened
path for each of the six names.

### R-05 — `orphan_file` makes the resource filesystem unmountable

| | |
|---|---|
| Severity | High |
| Likelihood | High |
| Class | VERIFIED |
| Evidence | e2fsprogs 1.47.0 release notes: `mke2fs` enables `orphan_file` by default; `orphan_file` needs Linux 5.15; the X663 kernel is 4.19.191 |

A resource image built with a modern `mke2fs` and default options is rejected by
the kernel with `unknown filesystem feature`. The partition then behaves exactly
like a corrupt one — which the design tolerates, so the failure is silent and
looks like "the resource partition does not work".

**Mitigation:** pin the feature set, reject `orphan_file` explicitly, and fail the
build if `dumpe2fs -h` reports a forbidden feature.
**Verification:** `dumpe2fs -h` gate in the build, plus a mount on the device.

### R-06 — `/dev/mobicore` absent in recovery

| | |
|---|---|
| Severity | High |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `system/etc/ueventd.rc` imports `/vendor/etc/ueventd.rc`; `/vendor` in the ramdisk is an empty directory; the mobicore rules exist only in the vendor `ueventd.rc` (6,038 B, `not_staged`) |

`ueventd` runs in `early-init` and never re-reads its rules. The TEE character
devices do not exist in recovery, so `mcDriverDaemon` opens nothing and exits.

**Mitigation:** duplicate the three rules into the ramdisk `system/etc/ueventd.rc`.
**Verification:** `ls -l /dev/mobicore*` in recovery.

### R-08 — Vendor HALs expect `servicemanager`

| | |
|---|---|
| Severity | High |
| Likelihood | High |
| Class | INFERRED |
| Evidence | `vendor.trustonic.tee@1.1-service` needs `libbinder`; recovery `init.rc` starts no `servicemanager` |

A HIDL service registers with `defaultServiceManager()` at startup. Recovery has
no binder context for it. The TEE service will fail to register even if every
library resolves.

**Mitigation:** treat the TEE HIDL service as optional; drive the keymaster path
through the client libraries and `mcDriverDaemon` directly if possible.
**Verification:** run the service in recovery and read its stderr and the AVC log.

### R-10 — Normal Android boot is replaced, not preserved

| | |
|---|---|
| Severity | High |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | Recovery is booted from `boot.img`; flashing TWRP to `boot_a` replaces the Android kernel+ramdisk for that slot |

There is no separate recovery partition on this device. Any recovery-in-boot
design trades normal boot for recovery boot on the active slot.

**Mitigation:** document the restore path (`fastboot flash boot_a stock_boot.img`)
and require a verified backup of the current `boot_a` before the first flash.
**Residual:** the current `boot_a` is Magisk-patched (R-12), so the backup is not
a stock image and the restore removes Magisk.

### R-11 — Slot B cannot boot Android

| | |
|---|---|
| Severity | High |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `super` `_b` logical partitions are declared zero-size in `layout_summary.txt`; `slot-successful:b: no` |

Slot B has a full-size `boot_b` but no system to boot. It is not a fallback for
Android and must not be presented as one.

**Mitigation:** state plainly that recovery replaces Android boot and that slot B
is not a safety net. **Verification:** none possible without a slot switch, which
is not authorised.

---

## 3. Medium-severity risks

### R-09 — FBE decryption unproven

| | |
|---|---|
| Severity | Medium |
| Likelihood | High |
| Class | UNKNOWN |
| Evidence | `ro.crypto.state=encrypted`, `ro.crypto.type=file`, `aes-256-xts:aes-256-cts`, keydirectory `/metadata/vold/metadata_encryption`, gatekeeper `trustonic` |

The decryption path needs the keymaster client libraries, the TEE, and a policy
that lets recovery talk to both. Three unproven layers.

**Mitigation:** make decryption a feature, not a foundation. TWRP must start,
display, and back up partitions without it.
**Verification:** on-device decryption attempt with the resource partition present.

### R-12 — Device runs Magisk

| | |
|---|---|
| Severity | Medium |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `magiskinit` in `dmesg`, `magisk` tmpfs overlays in `proc_mounts`, `magiskd` in `ps_all` |

The on-device `boot_a` is not `stock_firmware/boot.img`. Any backup taken from the
device captures a Magisk-patched ramdisk, and any assumption that the device is
running stock Android is wrong.

**Mitigation:** build from `stock_firmware/boot.img`; record that the first flash
also removes Magisk.

### R-13 — AVB hash descriptor invalidated

| | |
|---|---|
| Severity | Medium |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `boot` hash descriptor covers 27,183,104 B inside the embedded vbmeta |

A repacked `boot.img` no longer matches its descriptor. On an orange device the
bootloader does not refuse it, but `ro.boot.vbmeta.digest` stops describing the
flashed set.

**Mitigation:** choose explicitly between re-signing with a test key and accepting
a stale descriptor, and record the choice. Never report verity as passing.

### R-14 — Writing both `vendor_boot` slots

| | |
|---|---|
| Severity | High |
| Likelihood | Low |
| Class | VERIFIED |
| Evidence | `vendor_boot_a` p29, `vendor_boot_b` p42, 64 MiB each |

A script that writes both slots turns a bad resource image into two bad slots.

**Mitigation:** hard-code slot A; refuse to write `vendor_boot_b`.

### R-17 — `fastboot boot` unproven

| | |
|---|---|
| Severity | Medium |
| Likelihood | Medium |
| Class | UNKNOWN |
| Evidence | `fastboot getvar` shows `is-userspace: no`, `slot-count: 2`; no record of a successful `fastboot boot` |

If `fastboot boot` worked, recovery could be tested without flashing. It is not
evidenced, so it must not be promised as the test path.

**Mitigation:** plan for flash-based testing with a known restore path.

### R-19 — No independent subagent review

| | |
|---|---|
| Severity | Medium |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | All four requested reviewers failed with `Free usage limit reached`; two in TASK 13 and two in TASK 14 |

This review is evidence-based but single-authored. A single reviewer can miss a
class of error that a second reader catches, and this document is the only place
that limitation is recorded.

Since the last update, all four reviewers have now failed the same way, including
the two new launches made during this TASK 14 pass (boot-image-specialist and
twrp-device-auditor). The independent review therefore remains unavailable, and
the upstream source inspection performed directly during this task substitutes for
the parts of the review that required TWRP source access.

**Mitigation:** run the independent review when subagents are available, before
the device tree is written; treat this document as provisional until then.

### R-20 — RSA private key in the worktree

| | |
|---|---|
| Severity | High |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `albinsraj_key438.pem` in the repository root, untracked, not covered by `.gitignore`, begins `-----BEGIN RSA PRIVATE KEY-----` |

A private key sitting in the working tree is one `git add -A` away from being
committed, and this repository has no remote today but may gain one.

**Mitigation:** move the key outside the repository, or add it to `.gitignore`
before any `git add -A`. It was not created by this task and was not deleted.

### R-22 — Boot image size ceiling

| | |
|---|---|
| Severity | Medium |
| Likelihood | Medium |
| Class | VERIFIED |
| Evidence | Partition 33,554,432 B; stock image 27,183,104 B; headroom 6,371,328 B; kernel 10,855,427 B; DTB 119,464 B |

The conservative ramdisk cap is 21,526,528 B, and `original_image_size` must not
exceed 32,505,856 B; both include alignment and AVB packaging as derived in
`docs/BOOT_IMAGE_SIZE_BUDGET.md`. A TWRP ramdisk with its own library set is
large, and a v2 header has no separate vendor ramdisk to spill into.

**Mitigation:** measure the built ramdisk before adding anything optional; keep
the resource partition for everything non-essential.

### R-23 — Stock `recovery.fstab` is wrong for this device

| | |
|---|---|
| Severity | Medium |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | 42 non-comment lines: 40 mount entries plus 2 vold-managed wildcard devices. Of the 40, 24 resolve against the live 58-name namespace and 16 do not — 13 slotted names without `slotselect` (`lk`, `lk2`, `logo`, `tee1`, `tee2`, `scp1`, `scp2`, `sspm_1`, `sspm_2`, `md1img`, `gz1`, `gz2`, `spmfw`) and 3 names absent from the GPT (`md1dsp`, `dtbo`, `vbmeta`) |

Inheriting it produces a recovery that reports missing partitions and may attempt
mounts against names that resolve to nothing.

**Mitigation:** write the fstab from the live namespace.

### R-24 — Data-only fallback costs ramdisk space

| | |
|---|---|
| Severity | Medium |
| Likelihood | Low |
| Class | INFERRED |
| Evidence | vendor `lib64` 2,894,168 B + `bin` 945,472 B + system `lib64` 1,129,944 B |

If namespaces fail, every ELF object moves into the ramdisk: ≈ 4.97 MB
uncompressed, against 6,371,328 B of headroom that also has to absorb TWRP's own
growth.

**Mitigation:** keep the fallback as a design, not as a plan; measure TWRP's
ramdisk first.

### R-27 — TWRP 12.1 upstream assumptions unverified

| | |
|---|---|
| Severity | High |
| Likelihood | Medium |
| Class | UNKNOWN |
| Evidence | No TWRP source tree in this repository (source now reached via the VM at `172.198.68.86` and GitHub, 2026-11-28) |

Five things are assumed about the selected TWRP revision: its `ld.config.txt`
shape, that its `recovery` links the keymaster client libraries, its fstab v2
syntax, its policy's ability to host vendor HALs, and its ramdisk layout.

Progress since TASK 14 opened:

- TWRP core recovery source located (`TeamWin/Team-Win-Recovery-Project`, default
  branch `android-9.0`).
- TWRP vendor recovery overlays located (`TeamWin/android_vendor_twrp`, default
  branch `android-12.1`).
- The X663's own TWRP 12.1 device tree located and inspected
  (`ALBINsRAJ2025/recovery_device_infinix_Infinix-X663`, branch
  `twrp12.1-fw-v670`, 153 files).

That resolves the source-availability sub-question. The remaining sub-questions are
answered partially and must not be conflated: TWRP's own init sets
`LD_LIBRARY_PATH=/sbin` and `LD_CONFIG_FILE=/sbin/ld.config.txt`; the device tree
further exports
`LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/vendor/lib64/hw:/system/lib64/hw`.

So the design question is no longer "where does the TWRP 12.1 source live" but "does
the build of `twrp12.1-fw-v670` use that export for the binaries it stages" — which
is INFERRED from the device tree content and must be confirmed from the built
ramdisk.

**Mitigation:** read the built ramdisk from the first successful TWRP build before
committing to the resource design.

### R-28 — Build fingerprints disagree

| | |
|---|---|
| Severity | Medium |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | boot/vendor `230916V454`, system `230916V428`, running build `230918V670` |

The vendor blobs and the system image on the device come from different builds.
A vendor library selected from this firmware may not match the system image that
is actually running.

**Mitigation:** treat the extracted set as "the firmware in `stock_firmware/`",
not "the device's current state", and re-extract if a different build is flashed.

---

## 4. Low-severity risks

### R-15 — LK `vendorbootimg_decap` unproven

The LK image contains a `vendorbootimg_decap` code path. It has never been
exercised on this device, and the design does not use it. Risk only if a future
change attempts a real `vendor_boot` image.

### R-16 — Contents of the stock `vendor_boot` partition

| | |
|---|---|
| Severity | Low |
| Likelihood | Certain |
| Class | VERIFIED |
| Evidence | `vendor_boot.bin` in the worktree root, 67,108,864 B, byte-identical to 64 MiB of zeros (`md5 7f614da9329cd3aebf59b91aadc30bf0`); the user reports it was taken with `mtkclient` as a backup from the stock ROM |

The backup is therefore the stock ROM's `vendor_boot` content: 67,108,864 zero
bytes and not one non-zero byte. The design target is blank by stock definition.

This differs from the device's live partition, whose current content is unknown;
a restore path should still back up the live `vendor_boot_a` before any write.

Two consequences, neither harmful:

1. The first write destroys nothing, so no stock `vendor_boot` image needs to be
   preserved before the resource image is flashed.
2. The partition already reads as the "erased" row of the degradation matrix, so
   the first TWRP boot on the untouched device exercises the degraded path
   automatically and must still reach the UI. That is a free acceptance test.

The file is a device dump and must not be committed.

### R-18 — Preloader partitions are a hard-brick hazard

`preloader_a` → `mmcblk0boot0`, `preloader_b` → `mmcblk0boot1`, and
`preloader_raw_a/b` → `dm-25`/`dm-26`. Opening or writing any of them bricks the
device. `mtk_plpath_utils` in the stock `post-fs` already exits 255 and is
harmless. Any script that iterates `/dev/block/by-name/*` must exclude these
names explicitly.

### R-21 — Display only via legacy framebuffer

`CONFIG_MTK_FB=y`, no DRM/KMS. TWRP must use the framebuffer path. The effective
panel is `ili7835a_fhdp_dsi_cmd_edo_edo_x663` (written by LK), not the `dtbo`
panel node. This is a configuration constraint, not a design risk.

### R-25 — Resource image write is unvalidated

`fastboot flash vendor_boot_a` writes bytes with no header check. A wrong file
size silently truncates or overruns. Mitigation: verify size and the `53 ef` magic
at offset 0x438 after the write.

### R-26 — Four symlink targets unverified

`gatekeeper.default.so`, `gatekeeper.trustonic.so`, `kmsetkey.default.so` and
`libmtk_drvb.so` are symlinks whose targets the manifest does not record. A
dangling link breaks one HAL, not the boot.

---

## 5. Risk ownership and gates

| Gate | Risks that must be closed or explicitly accepted |
|---|---|
| Before writing the device tree | R-01, R-19, R-20, R-27 |
| Before building the resource image | R-05, R-26 |
| Before the first flash | R-10, R-12, R-13, R-14, R-17, R-18, R-22 |
| Before claiming decryption works | R-02, R-03, R-04, R-06, R-07, R-08, R-09 |
| Before claiming the design is complete | all |

No risk in this register is closed by compilation success.
