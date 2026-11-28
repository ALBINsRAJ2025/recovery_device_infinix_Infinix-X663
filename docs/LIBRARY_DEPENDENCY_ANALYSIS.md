# X663 Library Dependency Analysis

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 11 — dependency graph, ELF compatibility, and kernel-module ABI for the recovery resource set.
**Companion document:** `docs/RECOVERY_RESOURCE_INVENTORY.md`
**Date:** 2026-11-28

No image was generated and no partition was written. Source images were read-only.

---

## 0. Verdict

| Question | Answer | Class |
|---|---|---|
| Are the selected objects the right architecture? | All 53 ELF objects are ELF64 / AArch64 | VERIFIED |
| Are they the right Android API level? | All 53 declare API 31 (Android 12) | VERIFIED |
| Is the selected set dependency-closed? | Yes: 54 internal edges, 0 unresolved, 0 pointing outside the set | VERIFIED |
| What does it need from TWRP? | 417 edges to 27 Bionic/recovery library names | INFERRED |
| Are there name collisions with TWRP? | 6 SONAME duplicates, all keymaster | VERIFIED |
| Will the libraries load in recovery? | Not tested | UNVERIFIED |
| Are the kernel modules ABI-compatible? | 19/19 vermagic match | VERIFIED |
| Are any modules required? | None for TWRP core functions | VERIFIED (config), INFERRED (optional paths) |

The set is internally complete and ABI-consistent with Android 12. Its correctness in recovery depends on one external assumption — that the TWRP 12.1 recovery ramdisk provides a compatible API-31 Bionic and the 27 library names listed in §4 — and one implementation step — a linker search path for `/resource` (§7).

---

## 1. Method

### 1.1 Inputs

| Input | Path | Use |
|---|---|---|
| Vendor ELF scan | `/tmp/opencode/task11/reports/vendor_elf.jsonl` | 1,370 vendor ELF records |
| Full vendor inventory | `/tmp/opencode/vendor_slt.txt` | 2,507 entries with mode/uid/gid/size/link |
| System inventory | `/tmp/opencode/system_a_slt.txt` | provider lookup |
| System_ext inventory | `/tmp/opencode/system_ext_a_slt.txt` | provider lookup |
| Product inventory | `/tmp/opencode/product_a_slt.txt` | provider lookup |
| Dependency resolution | `/tmp/opencode/task11/reports/dependency_resolution.json` | 13,459 edges over the full vendor tree |
| Selected ELF metadata | `firmware_extracted/07_resources/reports/elf_metadata.jsonl` | 53 records |
| Selected graph | `firmware_extracted/07_resources/reports/dependency_graph.json` | 101 nodes, 471 edges |

### 1.2 ELF parsing

`readelf` (binutils 2.42) provides the ELF header, program headers, dynamic section, and `.modinfo`. The pipeline parses `DT_NEEDED`, `DT_SONAME`, `DT_RPATH`, `DT_RUNPATH`, `PT_INTERP`, and the `.note.android.ident` API level directly, so no `pyelftools` is needed.

Every selected object was re-parsed from the extracted copy and cross-checked against the image by SHA-256 (97/97 match).

### 1.3 Provider resolution rules

A `DT_NEEDED` name is resolved in this order:

1. If the name is in the TWRP-provided set, the edge is closed as `twrp_provided`.
2. Otherwise the same partition is searched, matching bitness (`lib64` versus `lib`) and basename.
3. Otherwise `vendor`, `system_ext`, `system`, `product` are searched in that order, matching bitness.

Bitness matching matters: without it, a 64-bit object resolves to a 32-bit provider and the graph is wrong. The first version of the report did exactly that and produced false cross-bitness edges to 18 distinct 32-bit targets; the corrected graph has zero.

### 1.4 The TWRP-provided set

`TWRP_PROVIDED` is a list of library names that the TWRP 12.1 / AOSP 12 recovery build is expected to supply from its own ramdisk. It is **INFERRED** from the recovery build, not read from a built image. It must be validated against the actual recovery ramdisk before the resource image is relied on.

---

## 2. ELF compatibility summary

| Property | Value | Count |
|---|---|---:|
| ELF objects | ELF64, `DYN` or `EXEC` | 53 |
| Architecture | AArch64 | 53 |
| API level | 31 | 53 |
| `DT_RPATH` present | none | 0 |
| `DT_RUNPATH` present | none | 0 |
| Interpreter | `/system/bin/linker64` | 6 executables |
| Interpreter | none (shared objects) | 47 |
| Non-ELF data files | `mcRegistry` payloads | 44 |
| Symlinks | 4 | 4 |

No selected object is 32-bit, none is a kernel object, and every extracted copy is byte-identical to the image (SHA-256). The absence of `RPATH`/`RUNPATH` is the single most important finding: library discovery is entirely the linker namespace's job.

---

## 3. Dependency graph of the selected set

### 3.1 Edge counts

| Edge kind | Count |
|---|---:|
| Resolved inside the selected set | 54 |
| Resolved to a TWRP-provided library | 417 |
| Resolved outside the selected set | 0 |
| Unresolved | 0 |
| **Total** | **471** |

The graph has 101 nodes. 69 nodes have no dependency inside the set (they depend only on Bionic or on nothing); the 32 remaining nodes carry the 54 internal edges.

### 3.2 Executable dependency lists

The six executables are the entry points. Their `DT_NEEDED` lists, with TWRP-provided names marked `*`:

**`bin/hw/android.hardware.keymaster@4.1-service.trustonic`** (16)

```text
android.hardware.keymaster@4.0.so   android.hardware.keymaster@4.1.so
libbase.so*  libcutils.so*  libhardware.so*  libhidlbase.so*  libkeymaster4.so*
libkeymaster41.so  liblog.so*  libutils.so*  libMcClient.so  libcrypto.so*
libc++.so*  libc.so*  libm.so*  libdl.so*
```

**`bin/hw/android.hardware.gatekeeper@1.0-service`** (9)

```text
android.hardware.gatekeeper@1.0.so  libhardware.so*  libhidlbase.so*
libutils.so*  liblog.so*  libc++.so*  libc.so*  libm.so*  libdl.so*
```

**`bin/hw/vendor.mediatek.hardware.keymaster_attestation@1.1-service`** (12)

```text
liblog.so*  libcutils.so*  libbase.so*  libutils.so*  libhardware.so*
libhidlbase.so*  libhidltransport.so*  vendor.mediatek.hardware.keymaster_attestation@1.1.so
libc++.so*  libc.so*  libm.so*  libdl.so*
```

**`bin/hw/vendor.trustonic.tee@1.1-service`** (15)

```text
libbinder.so*  liblog.so*  libutils.so*  libhidlbase.so*  libhidlmemory.so
libcutils.so*  android.hidl.allocator@1.0.so  android.hidl.memory@1.0.so
vendor.trustonic.tee@1.0.so  vendor.trustonic.tee@1.1.so  vendor.trustonic.tee.tui@1.0.so
libc++.so*  libc.so*  libm.so*  libdl.so*
```

**`bin/kmsetkey_ca.trustonic`** (7)

```text
libMcClient.so  libcutils.so*  liblog.so*  libc++.so*  libc.so*  libm.so*  libdl.so*
```

**`bin/mcDriverDaemon`** (5)

```text
liblog.so*  libc++.so*  libc.so*  libm.so*  libdl.so*
```

`mcDriverDaemon` is unusually self-contained: it needs nothing but Bionic and logging. That is consistent with a daemon that speaks to `/dev/mobicore` directly and reads its payloads from `/vendor/app/mcRegistry`.

### 3.3 Why the TEE service pulls system libraries

`vendor.trustonic.tee@1.1-service` is the only executable that needs libraries from the `system` partition: `libhidlmemory.so`, `android.hidl.memory@1.0.so`, and `android.hidl.memory.token@1.0.so`. These are HIDL shared-memory primitives, not Bionic. They are staged from `system_a.img` because TWRP's recovery ramdisk does not ship them.

The display set pulls the other seven system libraries: `libunwindstack.so`, `libbacktrace.so`, `libutilscallstack.so`, `android.hardware.graphics.mapper@4.0.so`, and `android.hardware.graphics.common@1.0/1.1/1.2.so`.

---

## 4. TWRP-provided resolution

| Library | Dependents | Note |
|---|---:|---|
| `libc++.so` | 53 | Bionic libc++ |
| `libc.so` | 53 | Bionic C library |
| `libm.so` | 53 | Bionic math |
| `libdl.so` | 53 | Bionic dynamic linker API |
| `liblog.so` | 47 | logging |
| `libutils.so` | 34 | utils |
| `libcutils.so` | 33 | cutils |
| `libhidlbase.so` | 30 | HIDL base |
| `libbase.so` | 13 | libbase |
| `libcrypto.so` | 10 | BoringSSL |
| `libhardware.so` | 8 | hardware module loader |
| `libion.so` | 4 | ION |
| `libkeymaster_portable.so` | 4 | portable keymaster device |
| `libkeymaster_messages.so` | 3 | keymaster messages |
| `libkeymaster4support.so` | 3 | keymaster 4.0 support |
| `libkeymaster4.so` | 2 | keymaster 4.0 client |
| `libhidltransport.so` | 2 | HIDL transport |
| `libgatekeeper.so` | 2 | gatekeeper HAL interface |
| `libpuresoftkeymasterdevice.so` | 2 | software keymaster device |
| `liblzma.so` | 1 | LZMA |
| `libprocessgroup.so` | 1 | process groups |
| `libvndksupport.so` | 1 | VNDK namespace loader |
| `libbinder.so` | 1 | binder |
| `libsync.so` | 1 | sync |
| `libnativewindow.so` | 1 | native window |
| `libdmabufheap.so` | 1 | dmabuf heap |
| `libkeymaster4_1support.so` | 1 | keymaster 4.1 support |

`libc.so`, `libm.so`, `libdl.so`, and `libc++.so` appear in every ELF object, which is expected: they are the bionic ABI. `libhidlbase.so` and `libutils.so` dominate the vendor HALs. `libcrypto.so` is needed by the keymaster service and by `libSoftGatekeeper.so`.

All 27 names are plausible members of a TWRP 12.1 recovery ramdisk, but none has been verified against a built image. This is the largest single assumption in the analysis.

---

## 5. SONAME conflicts with TWRP

Six vendor libraries share a SONAME with a library TWRP builds:

| Vendor path | SONAME | Dependents in set |
|---|---|---:|
| `lib64/libkeymaster4.so` | `libkeymaster4.so` | 2 |
| `lib64/libkeymaster4support.so` | `libkeymaster4support.so` | 3 |
| `lib64/libkeymaster4_1support.so` | `libkeymaster4_1support.so` | 1 |
| `lib64/libkeymaster_messages.so` | `libkeymaster_messages.so` | 3 |
| `lib64/libkeymaster_portable.so` | `libkeymaster_portable.so` | 4 |
| `lib64/libpuresoftkeymasterdevice.so` | `libpuresoftkeymasterdevice.so` | 2 |

If both copies are present and the linker searches `/resource/lib64` before the recovery library directory, the vendor copy wins. That is not automatically wrong — the vendor copy is the one the vendor service was built against — but it is undefined until the namespace order is fixed.

Two resolutions are possible:

1. **Let TWRP provide them.** Drop the six vendor copies. The AOSP 12 keymaster support libraries implement the same interfaces, and the vendor service links `libkeymaster4.so` / `libkeymaster41.so` through stable HIDL, not through private symbols. This is the smaller image and the fewer moving parts.
2. **Let the vendor copies win.** Keep them and place `/resource/lib64` first in the namespace. This is closer to the stock environment but forces TWRP's own keymaster users onto the vendor build.

Recommendation: option 1 for the first image, because it removes 0.98 MiB and a class of subtle ABI mismatch. The manifest keeps the vendor copies so the decision can be reversed with evidence.

---

## 6. Closure comparison

| Category | Entries | Bytes | MiB | Decision |
|---|---:|---:|---:|---|
| `display_min` | 17 | 1,121,341 | 1.07 | staged as optional |
| `keymaster_client` | 21 | 2,057,477 | 1.96 | staged, 6 conditional |
| `keymaster_service` | 12 | 975,168 | 0.93 | staged |
| `tee` | 9 | 485,494 | 0.46 | staged |
| `tee_service` | 8 | 796,576 | 0.76 | staged |
| `tee_daemon` | 45 | 6,183,844 | 5.90 | staged |
| **Union (6 categories)** | **101** | **10,421,052** | **9.94** | |
| `display_full` (rejected) | 54 | 9,465,081 | 9.03 | rejected |
| Union including `display_full` | 135 | 18,543,576 | 17.68 | not used |

`display_full` was rejected for two reasons:

1. It adds `hwcomposer.mt6768.so`, `libdpframework.so`, `libpq_prot.so`, and 15 `vendor.mediatek.hardware.pq@2.x` interfaces — 8 MiB of hardware composer and picture-quality code that TWRP never calls.
2. It is not dependency-closed: `system/lib64/libxml2.so` needs `libandroidicu.so`, which lives in the i18n APEX and is absent from `system_a.img`. The closure cannot satisfy it from the four logical images.

The `display_min` set is closed and cheap, so it is kept as a fallback rather than deleted.

---

## 7. Linker namespace and search path

### 7.1 The problem

All 53 ELF objects have no `RPATH` and no `RUNPATH`. On Android 12 the linker resolves names through namespaces defined in `/linkerconfig/ld.config.txt`, which init generates at boot from APEX metadata and the `*.libraries.txt` files. `system_a.img` contains no `ld.config.txt`; the file is generated, not shipped.

A library placed at `/resource/lib64/libfoo.so` is therefore invisible to the linker unless a namespace lists `/resource/lib64`.

### 7.2 Options

| Option | Mechanism | Cost | Risk |
|---|---|---|---|
| A. Recovery linker config | add `/resource/lib64` and `/resource/lib64/hw` to the namespace used for the HAL services | one config fragment in the recovery ramdisk | must match the generated `ld.config.txt` format of the TWRP revision |
| B. Bind mount | mount the resource tree over a directory already in the vendor search path | one mount in recovery init | collides with TWRP's own `/vendor`; makes the resource partition non-optional |
| C. `LD_LIBRARY_PATH` | export the path before starting each service | none | Android's linker honours it only in namespaces that permit it; not reliable for vendor HALs |

Option A is the only one that preserves the "resource partition is optional" condition from `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md` §9.3. It is **UNVERIFIED**: the exact namespace name and the `search.paths` syntax depend on the TWRP 12.1 linker, which is not present in this workspace.

### 7.3 HAL module discovery

`lib64/hw/*.so` are loaded by `libhardware.so` through `hw_get_module()`, not by `DT_NEEDED`. The search path is a property (`ro.hardware`, `ro.board.platform`) plus the `hw` subdirectory of each library path. Five staged entries — two regular files and three symlinks — are HAL modules reached this way:

```text
lib64/hw/gralloc.default.so       regular file, gralloc implementation
lib64/hw/kmsetkey.trustonic.so    regular file, kmsetkey implementation
lib64/hw/kmsetkey.default.so      symlink -> kmsetkey.trustonic.so
lib64/hw/gatekeeper.trustonic.so  symlink -> libMcGatekeeper.so
lib64/hw/gatekeeper.default.so    symlink -> libSoftGatekeeper.so
```

The three symlinks are recreated with their recorded targets and verified in `reports/symlinks.csv`. `hw_get_module()` must be able to see `/resource/lib64/hw`, which is the same namespace requirement as §7.2.

---

## 8. Kernel module ABI

All 19 modules were parsed from `.modinfo`:

```text
vermagic=4.19.191-g20c2dd72f5fd-dirty SMP preempt mod_unload modversions aarch64
name=<module>
depends=
srcversion=<hash>
```

The kernel inside `stock_firmware/boot.img` is `4.19.191-g20c2dd72f5fd-dirty` (`docs/BOOT_IMAGE_FORENSICS.md`), and `dmesg` reports the same string with `#1`. Every module's vermagic prefix matches, so the `modversions` CRC check will be evaluated against the same symbol table. All 19 are AArch64 and none depends on another module.

The relevance classification and the kernel-config evidence are in `docs/RECOVERY_RESOURCE_INVENTORY.md` §8 and `reports/kernel_modules.{json,csv}`. Summary:

- **0 required** for TWRP's mount, USB, or display paths.
- **1 optional**: `f2fs_compress_ko.ko`, because it adds a Transsion compression whitelist on top of the built-in f2fs compression.
- **18 not needed**: connectivity, camera-adjacent, memory-tuning, and tracing modules.

Two naming traps are recorded:

1. `init.f2fs_compress_ko.rc` insmods `f2fs_compress.ko`; the shipped file is `f2fs_compress_ko.ko`. A recovery init must use the real name.
2. `udc_lib.ko` is not a USB driver. Its exported symbols are `deflate_*`, `crc32_combine_`, and `udcChecksum`; it is a compression helper.

---

## 9. Full-graph unresolved edges

The full vendor graph (13,459 edges) has 32 unresolved edges over 28 names. None is in the selected set.

| Group | Names | Edges | Why unresolved | Recovery relevance |
|---|---|---:|---|---|
| Trustonic L4Re / TA runtime | 23 names including `libld-l4.so`, `lib4re.so`, `libuT*.so`, `libuc_c.so` | 25 | 32-bit TEE-side payloads under `vendor/thh`; not host libraries | none |
| NNAPI NDK platform stubs | `android.hardware.gnss-V1-ndk_platform.so`, `android.hardware.light-V1-ndk_platform.so`, `android.hardware.power-V2-ndk_platform.so`, `android.hardware.vibrator-V2-ndk_platform.so` | 6 | platform-variant NDK stubs not shipped in this image | none |
| Neural networks | `libneuralnetworks.so` | 1 | NNAPI runtime | none |

The selected set has zero unresolved names because it avoids all three groups.

---

## 10. Subsystem verdicts

| Subsystem | Dependency verdict | Runtime verdict |
|---|---|---|
| Keymaster client and service | closed; 6 SONAME duplicates to resolve | UNVERIFIED |
| Gatekeeper | closed; `libgatekeeper.so` assumed from TWRP | UNVERIFIED |
| Attestation | closed; no TWRP equivalent, all vendor-provided | UNVERIFIED |
| kmsetkey | closed; needs `libMcClient.so` only | UNVERIFIED |
| Trustonic TEE service | closed; 3 system HIDL memory libs staged | UNVERIFIED |
| TEE driver daemon and registry | closed; Bionic only | UNVERIFIED |
| Display minimum | closed; gralloc optional | UNVERIFIED |
| Display full | rejected; unsatisfiable `libandroidicu.so` | not applicable |
| Kernel modules | 19/19 vermagic match; none required | VERIFIED |

---

## 11. Residual risk

1. **Bionic version drift.** The vendor objects are API 31. If the TWRP 12.1 build uses a different API-31 bionic revision, private-symbol use would fail. The selected objects import only public NDK/HIDL symbols, but this was not proven symbol-by-symbol.
2. **Namespace ordering.** See §5 and §7. Unresolved by design until the recovery linker config exists.
3. **`libMcClient` transport.** The client library and `mcDriverDaemon` must agree on a socket or device path. The daemon's strings show `/dev/mobicore` and `/vendor/app/mcRegistry`; the client's transport is not confirmed.
4. **Trusted-application coverage.** The registry has 44 payloads; which one implements keymaster is not identified. If the wrong subset is staged, decryption fails at the TEE, not at the linker.
5. **SELinux.** If the recovery policy is enforcing, the `*_exec` types and `/resource` access need explicit rules.

---

## 12. Validation status

| Check | Status |
|---|---|
| Architecture and API level of all selected ELF | PASS (53/53) |
| SHA-256 of extracted files versus images | PASS (97/97) |
| Dependency closure of the selected set | PASS (0 unresolved) |
| Cross-bitness resolution | PASS (0 false edges) |
| TWRP-provided list versus a built ramdisk | BLOCKED (no ramdisk) |
| Linker namespace for `/resource` | UNVERIFIED |
| Runtime load of vendor libraries in recovery | UNVERIFIED |
| FBE decryption in recovery | UNVERIFIED |
| Physical boot | BLOCKED |
