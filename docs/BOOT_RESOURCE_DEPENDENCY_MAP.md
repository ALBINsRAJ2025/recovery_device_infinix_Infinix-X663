# X663 Boot ↔ Resource Dependency Map

**Device:** Infinix Note 11 X663, MediaTek MT6768, Android 12 / SDK 31
**Task:** TASK 14 — independent architecture review
**Date:** 2026-11-28
**Companion documents:** `docs/TWRP_ARCHITECTURE_DESIGN.md`, `docs/DUAL_PARTITION_DESIGN.md`,
`docs/ARCHITECTURE_RISK_REGISTER.md`, `docs/IMPLEMENTATION_SPECIFICATION.md`

This document answers the two questions the architecture cannot proceed without:

1. What must the `boot.img` contain so that recovery starts and mounts the
   secondary filesystem **without depending on anything stored on it**?
2. Can shared libraries be loaded from a mounted directory after recovery starts,
   and what does the Android dynamic linker actually permit?

The second question is answered from the stock recovery ramdisk's own
`ld.config.txt`, not from assumption, and the answer changes the design.

---

## 0. The rule

> **The boot closure is mandatory. The resource closure is optional.**
> No edge may point from the boot closure into the resource closure.

Everything in §1 is loaded from the ramdisk or the kernel. Everything in §3 is
loaded from `/resource` after `post-fs`. If `/resource` is missing, corrupt, or
empty, the boot closure must still complete and TWRP must still reach its UI.

---

## 1. The boot closure — what the ramdisk must contain

Measured from `firmware_extracted/01_boot/ramdisk`:

| Path | Contents | Consumer |
|---|---|---|
| `/init` | init binary | kernel, as PID 1 |
| `/system/bin` | 23 files + 187 symlinks (toybox applets) | init, ueventd, recovery, adbd, fastbootd, charger |
| `/system/lib64` | 64 libraries | every ELF in the ramdisk |
| `/system/etc` | 8 files: `ld.config.txt`, `recovery.fstab`, `ueventd.rc`, `cgroups.json`, `mke2fs.conf`, `init.emmctest.rc`, `init.memtester.rc`, `memtester.fstab` | init, ueventd, recovery |
| `/system/etc/init/hw/init.rc` | 175 lines, the recovery init script | init |
| `/init.recovery.mt6768.rc` | imported as `/init.recovery.${ro.hardware}.rc` | init |
| `/sepolicy` | recovery SELinux policy | init |
| `/plat_file_contexts`, `/plat_property_contexts`, `/vendor_file_contexts`, `/vendor_property_contexts`, `/odm_*`, `/product_*`, `/system_ext_*` | label and property tables | init, ueventd |
| `/res/images` | 93 files — the stock recovery's UI images; TWRP ships its own set in the same location | recovery |
| `/linkerconfig/` | target for the `ld.config.txt` copy | linker |
| `/first_stage_ramdisk/system/bin` | `e2fsck`, `snapuserd` | first-stage init |
| `/prop.default`, `/default.prop` | initial properties | init |

### 1.1 The recovery binary's own dependency closure

`system/bin/recovery` has **26** `DT_NEEDED` entries and **no** `RPATH` or
`RUNPATH`:

```text
android.hardware.health@2.0.so   android.hardware.boot@1.0.so
android.hardware.boot@1.1.so     libcutils.so      liblp.so
libstdc++.so                     libprotobuf-cpp-lite.so
libbase.so                       libbootloader_message.so
libcrypto.so                     libext4_utils.so  libfs_mgr.so
libfusesideload.so               libhidl-gen-utils.so
libhidlbase.so                   liblog.so         libselinux.so
libtinyxml2.so                   libutils.so       libz.so
libziparchive.so                 librecovery_ui.so libc++.so
libc.so                          libm.so           libdl.so
```

All 26 resolve inside `/system/lib64` in the stock ramdisk (26 of 26, verified
with `readelf -d` and a file-existence test). None requires `/vendor`, and none
requires anything outside the ramdisk.

A TWRP build replaces this binary and ships a larger library set. The requirement
is unchanged: **TWRP's entire closure, including its own copies of the libraries
listed above, must live in the ramdisk.**

### 1.2 Why `recovery.fstab` must be in the ramdisk

TWRP reads its mount table at startup, before any partition is mounted. The stock
ramdisk carries `system/etc/recovery.fstab` (3,897 B), byte-identical to
`/vendor/etc/fstab.mt6768`. TWRP must ship its own replacement in the same
position.

### 1.3 What the kernel supplies, and what it does not

The kernel is self-contained: framebuffer (`CONFIG_MTK_FB=y`, no DRM), MTK keypad,
MTK vibrator, Focaltech touch (`CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y`), MMC and
MMC block, ext4, f2fs, exFAT, VFAT, loop, dm-verity, dm-crypt, USB gadget,
configfs, FunctionFS, mass storage, Trustonic TEE, FBE.

Touch and display are kernel-side and probe before any partition is mounted, in
normal Android boot as well. Recovery is therefore in the same position as
Android for those two subsystems, and needs nothing from `/resource` to draw or
to read touch. (`odm/firmware` exists in the ramdisk and is empty; the touch
driver requests no firmware blob.) — INFERRED from config and directory state.

---

## 2. The linker model — the load-bearing constraint

### 2.1 What happens at `exec`

1. The kernel executes `/system/bin/recovery` and sees `PT_INTERP` =
   `/system/bin/linker64`.
2. `linker64` starts, reads its own path from `AT_EXECFN`, and builds a
   `LinkerConfig`.
3. If `/linkerconfig/ld.config.txt` exists, it is parsed. Otherwise the linker
   falls back to a set of built-in paths, which appear as strings in `linker64`:
   `/system/etc/ld.config.txt`, `/system/etc/ld.config.arm64.txt`,
   `/system/etc/ld.config.vndk_lite.txt`, `/ld.config.txt`. The exact fallback
   order is not asserted here.
4. The config maps **directories to sections** with `dir.<name> = <path>` entries.
   The section for the running executable is chosen by matching its directory
   against those prefixes.
5. Each section defines one or more namespaces, each with `search.paths` used to
   resolve every `DT_NEEDED` name.

Step 5 is the whole problem. `DT_NEEDED` stores **basenames**. Resolution is
`search.paths` + basename, never an absolute path.

### 2.2 The stock recovery configuration

`firmware_extracted/01_boot/ramdisk/system/etc/ld.config.txt`, complete, 6 lines:

```text
dir.recovery = /system/bin
[recovery]
namespace.default.isolated = false
namespace.default.search.paths = /system/${LIB}
namespace.default.asan.search.paths = /data/asan/system/${LIB}
namespace.default.asan.search.paths += /system/${LIB}
```

`init.rc` `early-init` copies it into place and makes it read-only:

```text
copy /system/etc/ld.config.txt /linkerconfig/ld.config.txt
chmod 444 /linkerconfig/ld.config.txt
```

`${LIB}` expands to `lib64` for a 64-bit process.

| Consequence | Class |
|---|---|
| Exactly one section exists, `[recovery]` | VERIFIED |
| It maps the directory `/system/bin` | VERIFIED |
| Its only search path is `/system/lib64` | VERIFIED |
| `/vendor/lib64` is never searched | VERIFIED |
| `/resource/lib64` is never searched | VERIFIED |
| Therefore a library on `/resource` cannot satisfy any `DT_NEEDED` of a binary in `/system/bin` | VERIFIED (follows) |
| There is no `[default]` section, so a binary outside `/system/bin` matches no section | VERIFIED (file content) |
| What happens to such a binary is then implementation-defined | UNVERIFIED — see §2.6 |

**This is the correction the proposal needs.** "Recovery-compatible libraries
staged on the resource partition and loaded by TWRP" is not a matter of putting
files in a directory. With the stock configuration, those files are invisible.

### 2.3 Is `LD_LIBRARY_PATH` consulted?

`linker64` contains the strings `LD_LIBRARY_PATH` and
`[ LD_LIBRARY_PATH set to "%s" ]`, so the variable is read. It is **not** a way to
add a search path to a configured namespace:

- In bionic, `LD_LIBRARY_PATH` feeds the *legacy default namespace* that is built
  only when there is no linker configuration at all.
- Once a section is selected from `ld.config.txt`, the namespace's `search.paths`
  is the complete answer. An environment variable does not extend it.

| Claim | Class |
|---|---|
| `LD_LIBRARY_PATH` is read by `linker64` | VERIFIED (string in the binary) |
| It is ignored for a process whose section comes from `ld.config.txt` | INFERRED (bionic namespace model) |
| Setting it in `init.rc` would make `/resource/lib64` resolvable | REJECTED as a design |
| Verification | run `linker64 --list /system/bin/recovery` on device and read the printed search paths |

Even if it did work, `LD_LIBRARY_PATH` is process-global and would hand the
vendor keymaster libraries to TWRP itself — the exact shadowing problem in §2.5.

### 2.4 `dlopen()` with an absolute path is a different mechanism

`namespace.default.isolated = false` means the namespace is not isolated, and a
non-isolated namespace does not enforce `permitted.paths`. So
`dlopen("/resource/lib64/libfoo.so", ...)` may well succeed even though
`DT_NEEDED` resolution cannot find it.

That is not a rescue:

| Mechanism | Governed by | Result |
|---|---|---|
| `DT_NEEDED` at exec | `search.paths` | `/resource` invisible |
| `dlopen("libfoo.so")` | `search.paths` | `/resource` invisible |
| `dlopen("/resource/lib64/libfoo.so")` | `isolated` / `permitted.paths` | may load |
| that library's own `DT_NEEDED` | `search.paths` | resolved from `/system/lib64` — possibly the wrong ABI |

The last row is the trap. Loading a vendor library by absolute path and then
resolving *its* dependencies from TWRP's own copies produces a process built from
two different vendor trees. It may appear to work and fail later, or fail at
`dlopen` with a missing symbol.

| Claim | Class |
|---|---|
| Non-isolated namespaces skip `permitted.paths` | INFERRED (bionic model) |
| Absolute-path `dlopen` of `/resource/...` is therefore possible | INFERRED |
| Absolute-path `dlopen` is sufficient for the vendor HALs | **REJECTED** — their own dependencies would resolve to the wrong tree |
| Verification | `dlopen` probe binary run under recovery with `LD_DEBUG=linker` |

### 2.5 The SONAME conflict that forces two namespaces

Six libraries in the resource set share a SONAME with a library TWRP supplies:

| Resource library | SONAME |
|---|---|
| `lib64/libkeymaster4.so` | `libkeymaster4.so` |
| `lib64/libkeymaster4_1support.so` | `libkeymaster4_1support.so` |
| `lib64/libkeymaster4support.so` | `libkeymaster4support.so` |
| `lib64/libkeymaster_messages.so` | `libkeymaster_messages.so` |
| `lib64/libkeymaster_portable.so` | `libkeymaster_portable.so` |
| `lib64/libpuresoftkeymasterdevice.so` | `libpuresoftkeymasterdevice.so` |

With one flat search path, whichever directory comes first wins for every
process. Putting `/resource/lib64` first gives TWRP the vendor builds of the
keymaster client libraries; putting it second gives the vendor keymaster HAL
TWRP's builds. Both are undefined behaviour across a vendor ABI boundary, and the
second one is guaranteed to break the HAL that the whole resource partition
exists to provide.

### 2.6 The required configuration

Two sections, selected by executable directory:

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

| Process family | Section | Search order |
|---|---|---|
| `/system/bin/recovery`, `adbd`, `fastbootd`, toybox | `[recovery]` | `/system/lib64` only |
| `/resource/bin/mcDriverDaemon`, `/resource/bin/hw/*` | `[resource]` | `/resource/lib64`, then `/system/lib64` |

Why this resolves everything:

- Each family gets the build it was linked against. No SONAME is contested.
- TWRP's namespace never mentions `/resource`, so the fault-isolation rule in §0
  is preserved by construction.
- The `[resource]` section's second search path is a fallback for libc, liblog,
  libc++ and the HIDL base, which are supplied by TWRP in the ramdisk and are
  ABI-stable for SDK 31. Without it, the vendor binaries would need copies of
  those too.

| Claim | Class |
|---|---|
| `dir.` prefix matching selects the section | INFERRED (bionic `linker_config`) — must be confirmed against the TWRP 12.1 `linker64` |
| A two-section config is syntactically valid | INFERRED |
| A binary matching no `dir.` entry falls back to legacy behaviour | UNVERIFIED — this is why `dir.resource` must be explicit |
| TWRP 12.1 ships a `ld.config.txt` of the same shape | UNVERIFIED — no TWRP source in this repository |
| `/resource/bin/hw/*` inherits `dir.resource` | INFERRED (prefix match on `/resource/bin`) |

### 2.7 Verification, in order of cost

| Step | Command | What it proves |
|---|---|---|
| 1 | `readelf -d /system/bin/recovery \| grep -E 'RPATH\|RUNPATH'` on the built ramdisk | no absolute-path escape hatch |
| 2 | `strings /system/bin/linker64 \| grep -c ld.config` | the linker honours a config file |
| 3 | `linker64 --list /system/bin/recovery` (device) | the effective search paths for TWRP |
| 4 | `linker64 --list /resource/bin/hw/...` (device) | the effective search paths for a vendor service |
| 5 | `LD_DEBUG=linker` on one vendor service (device) | which copy of each contested SONAME was opened |
| 6 | corrupt `/resource` and boot (device) | the boot closure really is independent |

Step 5 is the only one that proves the SONAME conflicts are resolved in practice.

### 2.8 The fallback if namespaces do not work

If step 3 or 4 shows the section model does not behave as inferred, the fallback
is to make the resource partition **data-only**:

- keep `app/mcRegistry` and any future data on the partition;
- move all ELF objects into the ramdisk;
- accept the ramdisk growth.

That costs the vendor `lib64` (2,894,168 B) + `bin` (945,472 B) + system `lib64`
(1,129,944 B) ≈ 4.97 MB uncompressed. It must be measured against the
conservative **21,526,528 B compressed-ramdisk cap** and the 32,505,856 B
`original_image_size` cap derived in `docs/BOOT_IMAGE_SIZE_BUDGET.md`; fit is not
claimed until the built compression result is measured. This is the reason the
two-namespace design is worth attempting first.

### 2.9 TWRP source findings (2026-11-28, VM `172.198.68.86` and GitHub)

TWRP source was located and read. Findings change the shape of §2 but not the
conclusion:

| Source | Location | Relevant content |
|---|---|---|
| TWRP core recovery | `TeamWin/Team-Win-Recovery-Project` (default branch `android-9.0`) | `etc/init.rc`, `etc/init.recovery.*.rc`, `etc/init.recovery.vold_decrypt.*` |
| TWRP vendor overlays | `TeamWin/android_vendor_twrp` (default branch `android-12.1`) | overlay hooks for vendor recovery components |
| TWRP device tree | `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663` (branch `twrp12.1-fw-v670`) | the X663's own TWRP 12.1 ramdisk content, fstab and HAL services |

Findings:

1. TWRP's recovery init sets `export LD_LIBRARY_PATH /sbin` and
   `export LD_CONFIG_FILE /sbin/ld.config.txt`, and runs a oneshot service
   `ldconfigtxt /sbin/touch /sbin/ld.config.txt`. So the effective linker
   configuration for TWRP is TWRP-controlled (`/sbin/ld.config.txt`) rather than
   the AOSP stock path used by the MediaTek recovery.
2. The X663 device tree additionally exports in `on init`:
   `LD_LIBRARY_PATH /system/lib64:/vendor/lib64:/vendor/lib64/hw:/system/lib64/hw`.
   This is the mechanism by which the vendor TEE libraries at
   `/vendor/lib64` resolve for this device's TWRP build.
3. TWRP implements its own FBE decryption machinery:
   `crypto/vold_decrypt/init.recovery.vold_decrypt.{rc,keymaster-3-0.rc,qseecomd.rc}`
   plus HAL services under `u:r:recovery:s0` started on
   `property:hwservicemanager.ready=true`.
4. TWRP starts HALs through a host-side `hwservicemanager`-style
   `property:hwservicemanager.ready=true` gate, and manages storage/log state
   via `tw.storage.path` / `tw.log.path`, with a `/metadata/twrp` staging
   directory.

Design consequence: the two-section `ld.config.txt` design (§2.6) is not yet
proved against the TWRP 12.1 revision this device will actually build, because
the effective configuration lives in TWRP sources rather than only in the stock
ramdisk. The alternative — keeping ELF objects in the ramdisk and exporting
`LD_LIBRARY_PATH` from `init` — is demonstrably the mechanism the user's own
device tree uses, and it is the cheaper fix for the SONAME problem
(`/vendor/lib64/hw` keeps implementations separated from the clients).

Classification: VERIFIED (source read) for the existence of TWRP's export and
service; INFERRED (that the built recovery for this device uses them) — the device
tree confirms it.

---

## 3. The resource closure — what may live on the partition

### 3.1 Edge accounting

`firmware_extracted/07_resources/reports/dependency_graph.json`:

| Metric | Count |
|---|---:|
| Nodes | 101 |
| Edges | 471 |
| Edges resolved inside the set | 54 |
| Edges resolved by a TWRP-provided library | 417 |
| Unresolved edges | **0** |

The 417 edges are the design's cost: every one of them is a name the vendor
binaries expect to find, and the plan is to satisfy them from the ramdisk through
the `[resource]` section's second search path.

### 3.2 Entry points and their splits

| Entry point | Internal deps | TWRP-provided deps |
|---|---:|---:|
| `/resource/bin/mcDriverDaemon` | 0 | 6 |
| `/resource/bin/hw/vendor.trustonic.tee@1.1-service` | 6 | 9 |
| `/resource/bin/hw/android.hardware.keymaster@4.1-service.trustonic` | 4 | 12 |
| `/resource/bin/hw/vendor.mediatek.hardware.keymaster_attestation@1.1-service` | 1 | 11 |
| `/resource/bin/hw/android.hardware.gatekeeper@1.0-service` | 1 | 8 |
| `/resource/bin/kmsetkey_ca.trustonic` | 1 | 6 |

`mcDriverDaemon` is the cleanest case: it needs only `liblog`, `libc++`, `libc`,
`libm`, `libdl` — all of which TWRP supplies. It is therefore the first thing to
test on hardware, because it exercises the `[resource]` namespace without any
vendor library at all.

The TEE service is the worst case: six internal dependencies
(`vendor.trustonic.tee@1.0`, `@1.1`, `vendor.trustonic.tee.tui@1.0`,
`android.hidl.allocator@1.0`, `android.hidl.memory@1.0`, `libhidlmemory`), and a
`libbinder`-based HIDL service that needs `servicemanager` to register with —
which recovery does not run.

### 3.3 The consequence for the TEE services

A HIDL service that calls `defaultServiceManager()` will block or fail if
`/dev/binder` has no `servicemanager` behind it. Recovery has no
`servicemanager`.

| Claim | Class |
|---|---|
| `vendor.trustonic.tee@1.1-service` needs `libbinder` | VERIFIED (`elf_metadata.jsonl`) |
| Recovery runs no `servicemanager` | VERIFIED (no such service in `init.rc`) |
| Therefore the TEE HIDL service cannot register in recovery as-is | INFERRED |
| `mcDriverDaemon` and the keymaster client libraries do not need `libbinder` | VERIFIED for `mcDriverDaemon`; UNVERIFIED for the keymaster client path |

This is why the decryption path is marked UNVERIFIED in the architecture review:
the part of the stack that is easiest to bring up (`mcDriverDaemon`) is not the
part that TWRP needs for FBE, and the part TWRP needs is the part that expects a
binder world recovery does not provide.

---

## 4. Cross-boundary items that must stay in the ramdisk

These are the inversions that look reasonable and are wrong. Each one is a
dependency from the boot closure into the resource closure.

### 4.1 `ueventd` rules — verified chain

| Step | Evidence | Class |
|---|---|---|
| 1 | `system/etc/ueventd.rc` line 1: `import /vendor/etc/ueventd.rc` | VERIFIED |
| 2 | `/vendor` in the ramdisk is an empty directory, 0 files | VERIFIED |
| 3 | The import therefore yields nothing in recovery | VERIFIED |
| 4 | `/dev/mobicore`, `/dev/mobicore-user`, `/dev/t-base-tui` are created only by the vendor `ueventd.rc` (6,038 B, `not_staged`) | VERIFIED (`config_references.csv`) |
| 5 | `ueventd` runs in `early-init`, before `/resource` exists, and never re-reads its rules | VERIFIED (`init.rc`) |
| 6 | Therefore the three rules must be duplicated into the ramdisk `system/etc/ueventd.rc` | INFERRED (follows) |

Without step 6, `mcDriverDaemon` starts, opens nothing, and exits. The resource
partition would look correct and the TEE would still be dead.

### 4.2 SELinux policy

Policy is loaded by `init` from `/sepolicy` before any service starts. The
domains, `exec_type`s, file contexts and `type_transition`s for everything on
`/resource` must therefore be compiled into the ramdisk policy, not shipped on the
partition. A policy file on `/resource` is unreadable at the moment it would be
needed.

### 4.3 `init` service definitions

`init` parses every `.rc` before `post-fs`. The four `.rc` files that define the
vendor HAL services (`android.hardware.keymaster@4.1-service.trustonic.rc`,
`gatekeeper@1.0-service.rc`, `vendor.trustonic.tee@1.1-service.rc`,
`trustonic.mc_kmsetkey_ca.rc`) must be redeclared in the device tree, pointing at
`/resource/bin/...`. The executable path may live on the partition; the service
definition may not.

### 4.4 Property contexts

`plat_property_contexts` and the vendor/odm equivalents are read at init start.
Any property the vendor services set must be declared there, in the ramdisk.

### 4.5 `ld.config.txt` itself

The linker config is read at process start. It must be in the ramdisk and copied
to `/linkerconfig/` in `early-init`, exactly as the stock init does.

---

## 5. Failure impact per category

| Absent or broken | Effect on TWRP | Effect on features |
|---|---|---|
| `/resource` unmounted | none | TEE, keymaster, gatekeeper, attestation, decryption |
| `app/mcRegistry` missing | none | TEE daemon has no trusted apps |
| `bin/mcDriverDaemon` missing | none | TEE unusable |
| `bin/hw/*` missing | none | no HAL services to talk to |
| `lib64/*` missing | none | every vendor service fails to start |
| system `lib64` 10 files missing | none | HAL client libraries unresolved |
| `lib64/hw/` symlinks dangling | none | `libhardware` cannot load the module |
| `ueventd` rules missing (ramdisk) | none | `/dev/mobicore` absent, TEE dead |
| policy for `/resource` missing (ramdisk) | none | every vendor service denied |
| `ld.config.txt` `[resource]` section missing | none | vendor services fall back to undefined behaviour |

Every row is contained. That is the point of the split.

---

## 6. Forbidden inversions

| Tempting placement | Why it fails |
|---|---|
| TWRP's `libc.so` / `libc++.so` on `/resource` | the linker never searches there; TWRP does not start |
| `libkeymaster4.so` from `/resource` for TWRP's own use | SONAME conflict; the vendor build wins or loses unpredictably |
| `ueventd.rc` on `/resource` | read in `early-init` |
| `sepolicy` on `/resource` | loaded before `/resource` exists |
| `recovery.fstab` on `/resource` | read before any mount |
| `init.recovery.mt6768.rc` on `/resource` | parsed before `/resource` exists |
| kernel modules on `/resource` | not needed; vermagic ties them to the stock kernel; loading them needs `insmod` after mount for no benefit |
| TWRP theme/images on `/resource` | TWRP draws its UI before any optional mount; a missing theme is not an acceptable failure mode |

---

## 7. Validation status

| Check | Status |
|---|---|
| Recovery's 26 `DT_NEEDED` resolve in the ramdisk | PASS |
| No `RPATH`/`RUNPATH` in `recovery` | PASS |
| `ld.config.txt` content and single search path | PASS |
| `/vendor` empty in the ramdisk | PASS |
| `ueventd.rc` import chain | PASS |
| 471 edges, 0 unresolved | PASS |
| Two-namespace config valid for TWRP 12.1's linker | UNVERIFIED |
| Section selection by `dir.` prefix | UNVERIFIED (needs device) |
| SONAME conflicts resolved in practice | BLOCKED (needs device) |
| Vendor HAL services start under recovery policy | BLOCKED (needs policy and device) |
| TEE HIDL service without `servicemanager` | UNVERIFIED — likely fails |

---

## 8. Decision register

| # | Decision | Class |
|---:|---|---|
| 1 | TWRP's full closure lives in the ramdisk | APPROVED, mandatory |
| 2 | No `DT_NEEDED` of any `/system/bin` binary points at `/resource` | APPROVED, mandatory |
| 3 | `/resource` is never added to TWRP's own search path | APPROVED, mandatory |
| 4 | `LD_LIBRARY_PATH` is not used to reach `/resource` | APPROVED |
| 5 | Absolute-path `dlopen` is not used for the vendor HALs | APPROVED |
| 6 | Two-section `ld.config.txt` with `dir.resource` | APPROVED WITH CONDITIONS (device verification) |
| 7 | Data-only fallback if namespaces fail | APPROVED |
| 8 | `ueventd` rules for `/dev/mobicore*` in the ramdisk | APPROVED, mandatory |
| 9 | SELinux policy in the ramdisk | APPROVED, mandatory |
| 10 | `init` service definitions in the device tree | APPROVED, mandatory |
| 11 | TEE HIDL service usable in recovery | UNVERIFIED |
| 12 | FBE decryption end-to-end | UNVERIFIED |
