# TWRP Upstream Research — twrp-12.1

**Task:** TASK 15 — Official TWRP 12.1 upstream research and source plan
**Device:** Infinix Note 11 X663 (MT6768)
**Date:** 2026-11-28
**Status:** research complete; source plan in `docs/SOURCE_MANIFEST_PLAN.md`

## 0. Scope and method

This document records what was verified directly from the official TWRP sources
during TASK 15, and what could not yet be verified from this environment. The
method was read-only: shallow clones, `git ls-remote`, GitHub REST API reads and
web reads. No source tree was initialised, no device tree was created, no image
was built.

## 1. Official starting references — verified live during TASK 15

| # | Reference | State during TASK 15 |
|---|---|---|
| 1 | `https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp/tree/twrp-12.1` | VERIFIED LIVE |
| 2 | `https://github.com/minimal-manifest-twrp/READ_ME_FIRST` | VERIFIED LIVE (via clone of the branch) |
| 3 | `https://twrp.me/faq/howtocompiletwrp.html` | VERIFIED LIVE (web read; content JS-rendered, only intro text captured) |
| 4 | `https://github.com/TeamWin` | VERIFIED LIVE (org read) |

### 1.1 The `twrp-12.1` manifest branch — verified contents

| Field | Value |
|---|---|
| Repository | `https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git` |
| Branch | `twrp-12.1` |
| Branch HEAD | `6dc117d9cbd08430daa16db2013560e1c4017fa8` |
| Branch tip commit | `Update twrp-default.xml` — "Add system_extras" |
| Branch tip author | DarthJabba9 (author date 2025-01-29T21:55:56Z) |
| Branch tip committer date | 2025-02-01T11:09:39+01:00 |
| Default platform revision | `refs/tags/android-12.1.0_r4` |
| `sync-j` | 4 |
| Superproject revision | `android-12.1.0_r4` |
| Branch file set | `README.md`, `default.xml`, `remove-minimal.xml`, `twrp-default.xml` (4 files) |

The branch was freshly cloned with `git clone --depth 1 -b twrp-12.1`; no cached
content was used.

### 1.1.1 Current branch set — verified during TASK 15

The platform manifest repository currently exposes four recovery branches:

| Branch | HEAD | Default platform revision | Tip subject | Tip date |
|---|---|---|---|---|
| `twrp-11` | `48a1ac925fb112f09cfa6313922726b20125170d` | `refs/tags/android-11.0.0_r29` | Add python3 repo | 2022-07-03 |
| `twrp-12.1` | `6dc117d9cbd08430daa16db2013560e1c4017fa8` | `refs/tags/android-12.1.0_r4` | Update twrp-default.xml — Add system_extras | 2025-02-01 |
| `twrp-14` | `489c29282b8bc6ecd512c71c3db9680e37cc1279` | `refs/tags/android-14.0.0_r17` | Fix unexistant branch in some TeamWin repositories | 2025-04-05 |
| `twrp-14.1` | `cb31ddec08f495d3f70631b22140642d0045ba0d` | `refs/tags/android-14.0.0_r67` | add gflags | 2025-05-19 |

Deviation from the TASK 15 starting assumption: the branch is not renamed or
deleted, but it is no longer the only recovery branch and is no longer the newest.
Whether `twrp-12.1` counts as *superseded* is a judgement that the task mandate
(`Target: TWRP 12.1`) resolves in favour of keeping it as the selected target;
the newer branches are recorded here so the source plan can state the reason
explicitly and recommend commit-level pinning.

### 1.2 The branch README — verified contents

The `README.md` on `twrp-12.1` states:

```text
To initialize your local repository using the AOSP trees to build TWRP, you will
need to get familiar with [Git and Repo](https://source.android.com/source/using-repo.html).

    repo init -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-12.1
    repo init --depth=1 -u https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-12.1
    repo sync

    cd <source-dir>; export ALLOW_MISSING_DEPENDENCIES=true; . build/envsetup.sh; lunch twrp_<device>-eng
```

Corrected from the rendered page: the init URL is
`https://github.com/minimal-manifest-twrp/platform_manifest_twrp_aosp.git -b twrp-12.1`.

Build targets named by the README:

```text
- Recovery partition:            mka recoveryimage
- Boot image ramdisk:            mka bootimage
- Vendor_boot image ramdisk:    mka vendorbootimage
```

Special notes on this branch:

```text
- Device makefile in the device tree and dependencies file should use the "twrp" prefix.
- FDE decryption is not presently supported in this branch.
```

## 2. Why the branch is named and pinned this way

The branch exists to give TWRP a stable integration surface against AOSP
Android 12.1 (`android-12.1.0_r4`). All platform projects the recovery does not
need are removed via `remove-minimal.xml`; the recovery-specific sources come from
TeamWin forks; the remaining projects come from LineageOS forks where TWRP
consumes them.

## 3. Sources consulted during this research

| Source | Branch / ref | Access | Used for |
|---|---|---|---|
| `TeamWin/Team-Win-Recovery-Project` | `android-9.0` (default) | shallow clone | TWRP recovery C++ source, `etc/init*.rc`, `crypto/vold_decrypt`, sepolicy — consulted during TASK 14 |
| `TeamWin/android_vendor_twrp` | `android-12.1` | shallow clone | TWRP vendor overlay hooks — consulted during TASK 14 |
| `TeamWin/android_build` | `android-12.1` | `git ls-remote` only | build system contents for TASK 15 source plan |
| `TeamWin/android_bootable_recovery` | `android-12.1` | `git ls-remote` only | recovery source contents for TASK 15 source plan |
| `ALBINsRAJ2025/recovery_device_infinix_Infinix-X663` | `twrp12.1-fw-v670` | shallow clone | X663 TWRP 12.1 device tree — consulted during TASK 14 and TASK 15 |
| `TeamWin/twrpme` | `master` | web | TWRP documentation surface |

## 4. Findings relevant to the TASK 14 architecture

1. **Recovery-in-boot is an explicitly supported build shape.** The branch README
   distinguishes three image targets, and instructs that the build command
   "should reflect the location of stock recovery on the device". For the X663,
   stock recovery is inside `boot.img`, so the TASK 14 architecture (recovery in
   `boot.img`, custom EXT4 on the physical `vendor_boot` partition) selects the
   **`mka bootimage`** target.

2. **`mka recoveryimage` is not the target this architecture needs.** It produces
   a standalone `recovery.img`, which corresponds to a device whose stock recovery
   lives in its own recovery partition. The X663 does not.

3. **`mka vendorbootimage` is not the target this architecture needs.** It builds
   a vendor_boot ramdisk image; the TASK 14 design rejects a standard Android
   vendor_boot image and uses a raw EXT4 filesystem instead.

4. **FDE decryption is not supported in `twrp-12.1`.** The branch special note
   states: "FDE decryption is not presently supported in this branch." The X663
   uses file-based encryption (`ro.crypto.type=file`) with a Trustonic gatekeeper,
   so this does not by itself block the design, but it means the TWRP decryption
   path must be the file-based one the branch already ships (see
   `crypto/vold_decrypt`).

5. **The recovery init mechanism the design now relies on was found in the sources.**
   TWRP recovery init sets `LD_LIBRARY_PATH=/sbin` and `LD_CONFIG_FILE=/sbin/ld.config.txt`,
   and runs a oneshot `ldconfigtxt` service that touches `/sbin/ld.config.txt`.
   The X663 device tree additionally exports
   `LD_LIBRARY_PATH=/system/lib64:/vendor/lib64:/vendor/lib64/hw:/system/lib64/hw`
   from `on init`.

6. **The HAL start gate and keyring steps were found.** TWRP runs HALs under
   `u:r:recovery:s0` behind `property:hwservicemanager.ready=true`, and runs
   `install_keyring` in `on fs`.

## 5. Not yet verified from this environment

| # | Item | State |
|---|---|---|
| N-1 | Execution of `repo init --depth=1 -u … -b twrp-12.1 && repo sync` | BLOCKED — `repo` tool unavailable; binary downloads failed; `apt-get install repo` blocked |
| N-2 | Full source tree initialisation and `lunch twrp_X663-eng` | BLOCKED — depends on N-1 |
| N-3 | Build environment and host toolchain requirements | BLOCKED — full tree not present |
| N-4 | Successful `mka bootimage` build | BLOCKED — depends on N-2/N-3 |
| N-5 | Reading the *built* TWRP 12.1 ramdisk for the two-section `ld.config.txt` question | BLOCKED — source-level finding recorded only |

The shallow-clone route used during TASK 14 already supplied the source-level
answers that N-5 would have needed; the built-artifact question is unchanged.

## 6. Evidence ledger additions

- Manifest branch HEAD: `6dc117d9cbd08430daa16db2013560e1c4017fa8` —
  `docs/EVIDENCE_LEDGER.md` claim row to be added in TASK 16.
- FDE unsupported: `docs/EVIDENCE_LEDGER.md` claim row to be added in TASK 16.

## 7. Conclusion of this research

The official `twrp-12.1` upstream source is reachable, current at the time of
research, and supplies a recovery-in-boot build story (`mka bootimage`),
a file-based decryption story, and a linker/keyring mechanism story that the
TASK 14 design can build on. The remaining gate is the build itself, which this
environment cannot perform.
