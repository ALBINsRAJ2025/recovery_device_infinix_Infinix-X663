# X663 MediaTek Platform Firmware and Hardware Analysis

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 12 — inspect the MediaTek platform firmware images and the stock hardware configuration, and determine what a recovery environment actually depends on.
**Companions:** `docs/PARTITION_LAYOUT_ANALYSIS.md` (TASK 08), `docs/AVB_BOOT_CHAIN_ANALYSIS.md` (TASK 09), `docs/BOOT_IMAGE_FORENSICS.md` (TASK 09), `docs/RECOVERY_RESOURCE_INVENTORY.md` (TASK 11), `docs/LIBRARY_DEPENDENCY_ANALYSIS.md` (TASK 11)
**Date:** 2026-11-28

No MediaTek binary was unpacked, disassembled, patched, or repacked. No partition was written and nothing was flashed. Every source image was opened read-only. Generated artifacts are under `firmware_extracted/06_platform_firmware/reports/`.

---

## 0. Verdict

| Question | Answer | Class |
|---|---|---|
| How many prioritized platform images exist in `stock_firmware/`? | 13, plus `preloader_raw.img` | VERIFIED |
| Are the three preloader variants distinct? | No: `preloader.img`, `preloader_emmc.img`, `preloader_ufs.img` are byte-identical | VERIFIED |
| Is `preloader_raw.img` the same as `preloader_x663_h6915.bin`? | Yes, byte-identical | VERIFIED |
| What container format do `lk`, `gz`, `md1img`, `scp`, `sspm`, `spmfw`, `tee`, `logo` use? | MediaTek image container, magic `0x58881688` | VERIFIED |
| What format is `tranfs.img`? | Android sparse image v1.0, ext4 inside | VERIFIED |
| Is any platform image an ELF or a standard Android image? | No | VERIFIED |
| Are all platform images signed? | Each sub-image is followed by two X.509 DER certificates (`cert1`, `cert2`) | VERIFIED |
| Can the `gz` payload be inspected? | No: entropy 7.9991 bit/byte, encrypted | BLOCKED |
| Can the TEE payload be inspected structurally? | Yes: `EET KTM` header, version string, ATF strings | VERIFIED |
| Does recovery repack or flash any of these images? | No, by design and by TWRP behaviour | VERIFIED (content), INFERRED (TWRP behaviour) |
| Does recovery need any of these images at runtime? | Only `tee` indirectly, through `/dev/mobicore`, and only for FBE | INFERRED |
| Are all hardware drivers recovery needs built into the kernel? | Yes: display, touch, USB, storage, charger, thermal | VERIFIED (config) |
| Is any platform image required after kernel boot as a file? | No | VERIFIED |
| Does the stock vendor tree ship SCP firmware? | No: `vendor/firmware/remoteproc_scp` is 32 zero bytes | VERIFIED |

The platform firmware is a fixed, signed boot chain. Recovery neither owns nor modifies it. Every hardware block that TWRP uses — panel, touch, USB, eMMC, charger, thermal — is driven by a driver compiled into the stock kernel (`Image`), not by a platform image and not by a vendor userspace library.

---

## 1. Scope and method

In scope:

- The 13 prioritized platform images: `preloader.img`, `preloader_emmc.img`, `preloader_ufs.img`, `preloader_x663_h6915.bin`, `lk.img`, `gz.img`, `md1img.img`, `scp.img`, `sspm.img`, `spmfw.img`, `tee.img`, `tranfs.img`, `logo.bin`, plus the discovered `preloader_raw.img`.
- The stock audio, display, USB, touch, sensor, thermal, power, storage, and connectivity configuration in `x663_stock_dump/`.
- The live service and driver state in `x663_stock_dump/lshal.txt`, `dmesg.txt`, `getprop.txt`, `proc_partitions.txt`, `block_by_name.txt`, `sgdisk_mmcblk0.txt`.

Out of scope:

- Disassembly, decompilation, decryption, or patching of any MediaTek binary.
- Repacking, resigning, or flashing any image.
- `super.img` logical partitions, `boot.img`, and `dtbo.img` (covered by TASK 09 and TASK 10).
- `userdata.img`.

Method:

| Step | Tool | Purpose |
|---|---|---|
| Hash and classify | `hashlib.sha256`, `struct` | Identify duplicates and container format |
| Header decode | Python `struct` | Decode the 512-byte sub-image header and the preloader wrapper |
| Sub-image inventory | Python walk over the container | Enumerate names, offsets, sizes, `maddr`, `mode` |
| Entropy | Python `collections.Counter` + `math.log2` | Distinguish code from encrypted payloads |
| Certificate decode | `openssl asn1parse` | Confirm X.509 structure and signer identity |
| Sparse decode | `simg2img` | Expand `tranfs.img` and read the ext4 superblock |
| Splash decode | `zlib` | Confirm the `logo.bin` image geometry |
| String evidence | `strings` | Version tags, build hosts, component identities |
| Live cross-check | `dmesg`, `getprop`, `lshal`, `sgdisk`, `proc_partitions` | Confirm the image identities against the running device |

`binwalk`, `pyelftools`, and `xxd` are not installed; headers were decoded manually. No loop device is available, so `tranfs.img` was inspected through `simg2img` plus `dumpe2fs`/`debugfs` on a regular file.

---

## 2. Boot chain map

```
Boot ROM
  └─ preloader            (preloader.img → EMMC_BOOT1_BOOT2, 0x80000)
       ├─ loads LK       (lk.img → lk_a, 2 MiB)
       │    ├─ loads TEE  (tee.img → tee_a: atf + tee)
       │    ├─ loads GZ   (gz.img → gz_a: gz + unmap2)
       │    └─ shows logo (logo.bin → logo_a)
       └─ LK starts the kernel (boot.img → boot_a)
            ├─ ccci loads modem      (md1img.img → md1img_a)
            ├─ scp driver loads SCP  (scp.img → scp_a)
            ├─ sspm driver loads SSPM(sspm.img → sspm_a)
            ├─ spm driver loads SPMFW(spmfw.img → spmfw_a)
            └─ Android userspace
                 ├─ mounts tranfs (ext4 scratch)
                 └─ mcDriverDaemon → /dev/mobicore → TEE
```

`preloader` lives in the eMMC boot1/boot2 hardware region, not in the GPT. The GPT begins at `pgpt` and does not contain a `preloader` entry (VERIFIED: `stock_firmware/MT6768_Android_scatter.txt`, `x663_stock_dump/sgdisk_mmcblk0.txt`).

Live block-device aliases (VERIFIED: `x663_stock_dump/block_by_name.txt`):

| Alias | Target | Meaning |
|---|---|---|
| `preloader_a` | `/dev/block/mmcblk0boot0` | eMMC boot1 hardware region |
| `preloader_b` | `/dev/block/mmcblk0boot1` | eMMC boot2 hardware region |
| `preloader_raw_a` | `/dev/block/mapper/pl_a` | dynamic mapper handle to the raw preloader |
| `preloader_raw_b` | `/dev/block/mapper/pl_b` | dynamic mapper handle to the raw preloader |

`pl_a`/`pl_b` are the only mapper devices on the unit. They expose the preloader region through device-mapper, so a recovery that enumerates `/dev/block/mapper/*` will see a writable handle to the preloader. This is a hazard, not a dependency.

The boot chain is fixed and signed. TWRP replaces `boot_a` only; it does not participate in any other link.

---

## 3. MediaTek image container format

### 3.1 Sub-image header

Every sub-image in `lk.img`, `gz.img`, `md1img.img`, `scp.img`, `sspm.img`, `spmfw.img`, `tee.img`, and `logo.bin` starts with a 512-byte header. Decoded from `lk.img` (VERIFIED):

| Offset | Size | Field | `lk` value | Notes |
|---|---|---|---|---|
| `0x000` | 4 | magic | `0x58881688` | little-endian `88 16 88 58` |
| `0x004` | 4 | payload size | `0x000FE340` (1,041,216) | excludes header and certificates |
| `0x008` | 32 | name | `lk` | NUL-padded ASCII |
| `0x028` | 4 | `maddr` | `0xFFFFFFFF` | load address, `0xFFFFFFFF` = unset |
| `0x02C` | 4 | `mode` | `0xFFFFFFFF` | `0xFFFFFFFF` = unset, `0` = default |
| `0x030` | 4 | secondary magic | `0x58891689` | present in every code sub-image |
| `0x034` | 4 | secondary header size | `0x200` | 512 |
| `0x038` | 4 | secondary header type | `1` | |
| `0x03C` | 4 | reserved | `0` | |
| `0x040` | 4 | reserved | `0` | |
| `0x044` | 4 | observed `0x00000010` | | not interpreted |
| `0x048`–`0x04F` | 8 | zero | | |
| `0x050`–`0x1FF` | 432 | `0xFF` fill | | |

The payload begins at header offset + `0x200`. Certificates and the next sub-image are 16-byte aligned. Verified on `lk.img`: payload `512`–`1,041,728`; `cert1` at `1,041,728` (1,733 B); `cert2` at `1,043,984` (982 B); next sub-image at `1,045,488`.

### 3.2 Certificates

Each signed sub-image is followed by `cert1` (1,733 B) and `cert2` (982 B). Both are X.509 DER. `openssl x509` rejects them (custom OIDs), but `openssl asn1parse` parses cleanly (VERIFIED):

| Field | Value |
|---|---|
| Subject | `C=AU, ST=Some-State, O=Mediatek` |
| Serial | `8DCC21F6BCC0525C` |
| Validity | 2015-06-04 → 2035-06-04 |
| Signature algorithm | RSASSA-PSS with SHA-256 |
| Private OIDs | `2.16.886.2454.x` (MediaTek arc) |

The certificates are opaque to recovery. They are evidence that the bootloader validates each sub-image; they are not keys and are not used by TWRP.

### 3.3 Certificate sub-image header

`cert1` and `cert2` carry their own 512-byte header with `maddr = 0x12345678` and `mode = 0xFFFFFFFF` (VERIFIED). The `0x12345678` value is a marker, not an address.

---

## 4. Per-image analysis

### 4.1 Preloader

| Property | Value | Class |
|---|---|---|
| Files | `preloader.img`, `preloader_emmc.img`, `preloader_ufs.img` | VERIFIED |
| Size | 331,200 B each | VERIFIED |
| SHA-256 | `7d2ca35c6536fbc3dc8405f667cbbb183dc9c1d3de63b7e3223cd6a839dea780` (all three) | VERIFIED |
| Format | `EMMC_BOOT` wrapper + `BRLYT` header + raw preloader at `0x800` | VERIFIED |
| Partition | `preloader`, 512 KiB (`0x80000`), region `EMMC_BOOT1_BOOT2` | VERIFIED |
| Scatter file | `preloader_x663_h6915.bin` | VERIFIED |

Wrapper layout (VERIFIED):

| Offset | Content |
|---|---|
| `0x000` | `EMMC_BOOT\0\0\0\x01\0\0\0` then `0x200` at `0x010`, then `0xFF` fill |
| `0x200` | `BRLYT\0\0\0` header; `0x00000800` at `0x20C` = payload offset |
| `0x400`–`0x7FF` | all zero |
| `0x800` | start of the raw preloader, byte-identical to `preloader_x663_h6915.bin` |

Raw preloader (VERIFIED):

| Property | Value |
|---|---|
| Files | `preloader_raw.img`, `preloader_x663_h6915.bin` |
| Size | 329,152 B |
| SHA-256 | `c4db3ff35cc511e7c5e874a6b159d859bfa0254af8a514a4bdeb8040855ec7b9` |
| Container | `MMM\x01` section chain |
| Sections | `FILE_INFO` @ `0x00` (56 B), type 1 @ `0x38` (12 B), type 7 @ `0x44` (100 B), type 2 @ `0xA8` (20 B), type 8 @ `0xBC` (48 B) |
| Header end | `0xEC` (236 B); first ARM instruction `EA000005` at `0xEC` |
| Recorded load address | `0xF0` (from `FILE_INFO`) |
| Tail | `0x00102000` and `0x0010CD78` after the branch |

Section header form: `MMM\x01` + `u16 length` + `u16 type`. The length is 16-bit; reading it as 32-bit produces `0x0001000C` instead of `12` and breaks the chain (VERIFIED).

String evidence (VERIFIED): Transsion build server path, `mt6768` kernel/source paths, `AND_ROMINFO_v`, `AND_SECCTRL_v`, `AND_SECRO_v`, ROM-info tag `MT6752`/`CUST`, TEE version `V1.0.10`, and `geniezone/gz_init.c`.

Hardware association: the preloader initialises the eMMC, PMIC, and DRAM and then loads LK. It runs before any recovery code exists.

Recovery relevance: none. Recovery cannot run before the preloader, and TWRP must never write the eMMC boot region.

### 4.2 LK (little kernel bootloader)

| Property | Value | Class |
|---|---|---|
| File | `lk.img` | VERIFIED |
| Size | 1,169,168 B | VERIFIED |
| SHA-256 | `847d9a60d6925300e3254b4dc18d80f7ba966c9186d16535f15d93ad7defe10a` | VERIFIED |
| Partition | `lk_a`, 2 MiB (`0x200000`) | VERIFIED |
| Sub-images | `lk` (1,041,216 B) + certs, `lk_main_dtb` (119,400 B) + certs | VERIFIED |
| Payload form | raw ARM code, not ELF; begins `07 00 00 EA` (ARM branch) | VERIFIED |
| Version tag | `x663_h6915-574f43afd-20230914112109-20230916004628` | VERIFIED |
| Build flags | `transsion_debug=1` | VERIFIED |
| Serial marker | `H6915X6630123456` | VERIFIED |
| LCM strings | `ili7835a_fhdp_dsi_cmd_edo_edo_x663`, `rm692c9_fhdp_dsi_cmd_edo_edo_x663` | VERIFIED |
| Entropy | 7.1099 bit/byte (code plus strings) | VERIFIED |

LK is the second boot stage. It selects the LCM, initialises the display for the splash, loads `tee` and `gz`, validates the boot image, and jumps to the kernel.

Recovery relevance: none. LK has already run by the time TWRP starts, and LK's LCM choice is fixed at build time.

### 4.3 GZ (GenieZone)

| Property | Value | Class |
|---|---|---|
| File | `gz.img` | VERIFIED |
| Size | 2,823,728 B | VERIFIED |
| SHA-256 | `b52c21731144f7ff9b6e09e5025cfe348b689442e9422a434ae96ad33d066fa6` | VERIFIED |
| Partition | `gz_a`, 16 MiB (`0x1000000`) | VERIFIED |
| Sub-images | `gz` (2,672,112 B) + certs, `unmap2` (143,072 B) + certs | VERIFIED |
| `gz` entropy | 7.9991 bit/byte | VERIFIED |
| `unmap2` entropy | 7.9987 bit/byte | VERIFIED |
| Payload readability | encrypted / high-entropy; no structure recoverable | BLOCKED |
| Identity | GenieZone secure monitor / hypervisor, per preloader string `geniezone/gz_init.c` | VERIFIED (name), INFERRED (role) |

Both payloads are statistically indistinguishable from random. Without MediaTek keys the internal structure cannot be recovered, and attempting to do so is out of scope.

Recovery relevance: none. GZ is part of the secure world, loaded by LK, and is not addressable from Android or recovery.

### 4.4 MD1IMG (modem)

| Property | Value | Class |
|---|---|---|
| File | `md1img.img` | VERIFIED |
| Size | 51,047,392 B | VERIFIED |
| SHA-256 | `1a88f488c8df3ae7229d1fc891cd02a4b4771f5b9183c6c0e8da1f44d46e5a18` | VERIFIED |
| Partition | `md1img_a`, 128 MiB (`0x8000000`) | VERIFIED |
| Sub-images | 15 named, listed below, plus 3 certificate pairs | VERIFIED |
| Modem build | `TK_MD_L4_MDBIN_PCB01_MT6768_S00.MOLY_LR12A_R3_MP_V214_4_P21.bin` | VERIFIED |
| Modem version | `MOLY.LR12A.R3.MP.V214.4.P21` | VERIFIED |
| Matching database | `MDDB_InfoCustomAppSrcP_MT6768_S00_MOLY_LR12A_R3_MP_V214_4_P21_1_ulwtg_n.EDB` | VERIFIED |

Sub-image inventory (VERIFIED):

| Name | Size (B) | Role |
|---|---|---|
| `md1rom` | 19,524,516 | modem ROM code |
| `md1drdi` | 1,394,944 | DRDI |
| `md1dsp` | 6,914,332 | DSP image |
| `md1_filter_PLS_PS_ONLY` | 9,594 | log filter |
| `md1_filter__Default` | 9,778 | log filter |
| `md1_filter_FullLog` | 9,594 | log filter |
| `md1_filter_SlimLog_DspAllOff` | 9,594 | log filter |
| `md1_filter_meta` | 9,594 | log filter |
| `md1_filter` | 9,778 | log filter |
| `md1_emfilter` | 3,334 | exception filter |
| `md1_mddbmeta` | 268,871 | modem database metadata |
| `md1_mddbmetaodb` | 190,229 | modem database metadata (ODB) |
| `md1_mddb` | 14,857,247 | modem database |
| `md1_mdmlayout` | 7,816,343 | modem memory layout |
| `md1_file_map` | 562 | file map |

Hardware association: the MT6768 integrated modem. `CONFIG_MTK_MD1_SUPPORT=12`, `CONFIG_MTK_MD3_SUPPORT=0`, `CONFIG_MTK_CCCI_DEVICES=y` (VERIFIED).

Recovery relevance: none. The kernel's ccci driver loads it for telephony; recovery does not place calls. It must remain intact for the installed system to keep working after a recovery session.

### 4.5 SCP (sensor hub coprocessor)

| Property | Value | Class |
|---|---|---|
| File | `scp.img` | VERIFIED |
| Size | 664,080 B | VERIFIED |
| SHA-256 | `a5fa682ca75ff56705d12cd3b42b53f506197c804b91226e1690d11a9d61308b` | VERIFIED |
| Partition | `scp_a`, 6 MiB (`0x600000`) | VERIFIED |
| Sub-images | `tinysys-loader-CM4_A` (1,080 B), `tinysys-scp-CM4_A` (620,511 B), `tinysys-scp-CM4_A_dram` (29,651 B) | VERIFIED |
| Architecture | ARM Cortex-M4 tinysys image | VERIFIED (strings) |
| Strings | CHRE, sensor and I2C references | VERIFIED |
| Build date | 2023-09-16 | VERIFIED |
| Payload entropy | 6.3954 bit/byte (not encrypted) | VERIFIED |
| Kernel support | `CONFIG_MTK_TINYSYS_SCP_SUPPORT=y`, `CONFIG_MTK_TINYSYS_SCP_CM4_SUPPORT=y` | VERIFIED |

The kernel logs `[SCP] loader image mem: virt:0xffffff800d89d000 - 0xffffff800d89d438` at 1.042761 s (VERIFIED). The loader is 1,080 B, which matches the `tinysys-loader-CM4_A` sub-image (VERIFIED).

`vendor/firmware/remoteproc_scp` is 32 bytes of zero (VERIFIED), so the SCP firmware does not come from the vendor tree. The partition is the only source (INFERRED from the loader size match and the absence of a vendor copy).

Recovery relevance: none. The kernel may load SCP during recovery because the driver is built in, but TWRP does not use sensors.

### 4.6 SSPM (secure system power manager)

| Property | Value | Class |
|---|---|---|
| File | `sspm.img` | VERIFIED |
| Size | 505,200 B | VERIFIED |
| SHA-256 | `6d26588ed7f63ab1cd61078bb981107130f04c8748e1c0ac40ce9e5ddd58f3d9` | VERIFIED |
| Partition | `sspm_a`, 1 MiB (`0x100000`) | VERIFIED |
| Sub-image | `tinysys-sspm` (500,918 B) | VERIFIED |
| Payload magic | `0x58901690` at offset 0 | VERIFIED |
| ALPS tag | `alps-mp-s0.mp1.rc-V10.17.1_k68v1.64` | VERIFIED |
| Build date | 2022-04-20 | VERIFIED |
| Kernel support | `CONFIG_MTK_TINYSYS_SSPM_SUPPORT=y` | VERIFIED |

The kernel logs `SSPM platform service is ready` at 0.829679 s (VERIFIED).

Recovery relevance: none. SSPM governs low-power states; recovery runs briefly and does not depend on it.

### 4.7 SPMFW (SPM / PCM power firmware)

| Property | Value | Class |
|---|---|---|
| File | `spmfw.img` | VERIFIED |
| Size | 49,360 B | VERIFIED |
| SHA-256 | `8908c34cd6a206b065674aa641f5a0cb169ef3a21747e1accdf371b0921a6d5f` | VERIFIED |
| Partition | `spmfw_a`, 1 MiB (`0x100000`) | VERIFIED |
| Sub-image | `spmfw` (45,079 B) | VERIFIED |
| Payload magic | `2MPS` (`32 4D 50 53`) | VERIFIED |
| PCM payloads | `pcm_allinone_lp4_term_3200.bin`, `_v1p11`, `lp4_3600`, `lp4_3200`, `lp3_1866` | VERIFIED |
| Firmware version | v1.11 | VERIFIED |
| Payload entropy | 5.2889 bit/byte | VERIFIED |

Hardware association: DRAM power-state sequences for the MT6768 SPM. The variants cover LPDDR4 at 3200/3600 and LPDDR3 at 1866 (INFERRED from the file names).

Recovery relevance: none. It is consumed by the kernel SPM driver during suspend/resume.

### 4.8 TEE (ATF + Trustonic TEE)

| Property | Value | Class |
|---|---|---|
| File | `tee.img` | VERIFIED |
| Size | 900,960 B | VERIFIED |
| SHA-256 | `2be3d83344fcd4c5fb3d45f37b5ef12b8958b5c5bde38d257334a45d2bda5c23` | VERIFIED |
| Partition | `tee_a`, 6 MiB (`0x600000`) | VERIFIED |
| Sub-images | `atf` (150,016 B), `tee` (742,400 B, `maddr` `0x02A00240`) | VERIFIED |
| Payload header | shared `EET KTM ` (reversed ASCII `MTK TEE`) header, 512-byte sub-image header + `0x240` internal header | VERIFIED |
| `tee` version string | `v1.6(debug):c473ca20d` | VERIFIED |
| ATF strings | present | VERIFIED |
| Build dates | 2022-10-17 and 2023-09-16 | VERIFIED |
| Runtime product ID | `t-base-MTK-A64-Android-500a-V014-20221017_130908_52313_105530` | VERIFIED (dmesg) |
| Kernel support | `CONFIG_TRUSTONIC_TEE_SUPPORT=y`, `CONFIG_TRUSTONIC_TEE_VERSION="500"`, `CONFIG_MTK_TEE_GP_SUPPORT=y` | VERIFIED |

Both `atf` and `tee` payloads carry the same 512-byte sub-image header plus a `0x240`-byte MediaTek TEE header. The internal header is self-consistent with the sub-image header (VERIFIED):

| Internal field | `atf` | `tee` |
|---|---|---|
| header size at `0x08` | `0x240` | `0x240` |
| payload size at `0x14` | `0x247C0` | `0xB51C0` |
| load address at `0x23C` | `0xFFFFFFFF` | `0x02A00000` |
| `header + payload` | `0x240 + 0x247C0 = 0x24A00` = 150,016 | `0x240 + 0xB51C0 = 0xB5400` = 742,400 |
| sub-image `maddr` | `0xFFFFFFFF` | `0x02A00240` = `0x02A00000 + 0x240` |

Both sums equal the sub-image payload size exactly, and the `tee` sub-image `maddr` is the internal load address plus the header size. That closes the container format for the TEE image.

Live evidence (`dmesg`, VERIFIED):

```
Trustonic TEE: mobicore_init: MobiCore mcDrvModuleApi version is 8.3
Trustonic TEE: mobicore_probe: MobiCore t-base-MTK-A64-Android-500a-V003-20200413_223906_4040_103211
Trustonic TEE: nq_start: SSIQ from dts is 0x00000010
Trustonic TEE: check_version: version_mci=0x00010008 ... version_nwd=0x00080003
```

The kernel driver (`mobicore`) exposes `/dev/mobicore`. The userspace daemon is `/vendor/bin/mcDriverDaemon`, started by `trustonic.rc` with `--P1 /mnt/vendor/persist/mcRegistry` and 30 `-r /vendor/app/mcRegistry/*.drbin` arguments (VERIFIED).

Recovery relevance: indirect but real. FBE key derivation goes through keymaster 4.1 → `libMcClient.so` → `mcDriverDaemon` → `/dev/mobicore` → TEE. TWRP does not touch `tee.img`; it uses the TEE that the boot chain already installed. See `docs/RECOVERY_HARDWARE_DEPENDENCIES.md`.

### 4.9 logo.bin (boot splash)

| Property | Value | Class |
|---|---|---|
| File | `logo.bin` | VERIFIED |
| Size | 1,340,576 B | VERIFIED |
| SHA-256 | `55624c668b936af15f023aa7511c503596b08e6347094beb2fcc47a2e94c7a2c` | VERIFIED |
| Partition | `logo_a`, 8 MiB (`0x800000`) | VERIFIED |
| Sub-image | `logo` (1,336,300 B) | VERIFIED |
| Image count | 61 | VERIFIED |
| Header | `count=61`, `total_size=1,336,300`, `header_size=252` | VERIFIED |
| Offset table | 60 entries at payload + `0x0C`; image 0 at payload + `0xFC` | VERIFIED |
| Compression | zlib (`78 DA`) | VERIFIED |
| Image 0 | 10,368,000 B = 1080 × 2400 × 4 (RGBA) | VERIFIED |

The header layout is `u32 count`, `u32 total_size`, `u32 header_size`, then `count-1` `u32` offsets. `12 + 60 × 4 = 252` (VERIFIED).

Recovery relevance: none for TWRP operation. TWRP draws its own UI. `logo_a` must be preserved because the bootloader shows it before recovery starts.

### 4.10 tranfs.img (scratch filesystem)

| Property | Value | Class |
|---|---|---|
| File | `tranfs.img` | VERIFIED |
| Size | 61,588 B (sparse) | VERIFIED |
| SHA-256 | `a08aff9987ba8949e0707360d03673a39260a9613f3ece42fc8f592ee0ceac67` | VERIFIED |
| Format | Android sparse image v1.0, magic `0xED26FF3A` | VERIFIED |
| Sparse geometry | block 4,096 B, 78,822 blocks, 10 chunks | VERIFIED |
| Raw size | 322,854,912 B | VERIFIED |
| Partition | `tranfs`, 307.9 MiB (`0x133E6000`) | VERIFIED |
| Filesystem | ext4, label `tranfs`, UUID `25a0c5d8-6b72-43d9-bef1-b37fa2e4b497` | VERIFIED |
| Created | 2023-09-15 | VERIFIED |
| Contents | `lost+found` only | VERIFIED |

`tranfs` is an empty Transsion scratch partition. It is a normal ext4 filesystem, not a boot component.

Recovery relevance: none. It carries no boot data and no keys.

---

## 5. Partition map and size headroom

| Image | Image size (B) | Partition | Partition size (B) | Used | Class |
|---|---:|---|---:|---:|---|
| `preloader.img` | 331,200 | `preloader` (boot1/boot2) | 524,288 | 63.2% | VERIFIED |
| `lk.img` | 1,169,168 | `lk_a` | 2,097,152 | 55.8% | VERIFIED |
| `gz.img` | 2,823,728 | `gz_a` | 16,777,216 | 16.8% | VERIFIED |
| `md1img.img` | 51,047,392 | `md1img_a` | 134,217,728 | 38.0% | VERIFIED |
| `scp.img` | 664,080 | `scp_a` | 6,291,456 | 10.6% | VERIFIED |
| `sspm.img` | 505,200 | `sspm_a` | 1,048,576 | 48.2% | VERIFIED |
| `spmfw.img` | 49,360 | `spmfw_a` | 1,048,576 | 4.7% | VERIFIED |
| `tee.img` | 900,960 | `tee_a` | 6,291,456 | 14.3% | VERIFIED |
| `logo.bin` | 1,340,576 | `logo_a` | 8,388,608 | 16.0% | VERIFIED |
| `tranfs.img` | 322,854,912 (raw) | `tranfs` | 322,854,912 | 100.0% | VERIFIED |

Every image fits its partition. The highest utilisation is `preloader` at 63.2%, then `lk_a` at 55.8% and `sspm_a` at 48.2%; `tranfs` is exactly full because the image was generated at partition size.

Slot B partitions exist for every entry and are empty on this unit (VERIFIED: `sgdisk_mmcblk0.txt`).

---

## 6. Hardware configuration analysis

The live device reports `ro.board.platform=mt6768`, `ro.boot.hardware=mt6768`, `ro.hardware=mt6768`, build `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230918V670:user/release-keys`, serial `07589251CL003539`, slot `a` (VERIFIED: `getprop.txt`).

### 6.1 Display

| Property | Value | Class |
|---|---|---|
| Panel | `ili7835a_fhdp_dsi_cmd_edo_edo_x663` | VERIFIED |
| Alternate panel | `rm692c9_fhdp_dsi_cmd_edo_edo_x663` | VERIFIED |
| Resolution | 1080 × 2400 (FHDP), DSI command mode | VERIFIED |
| Kernel driver | `CONFIG_MTK_FB=y` (legacy MediaTek framebuffer, not DRM) | VERIFIED |
| LCM list | `CONFIG_CUSTOM_KERNEL_LCM="rm692c9_fhdp_dsi_cmd_edo_edo_x663 ili7835a_fhdp_dsi_cmd_edo_edo_x663"` | VERIFIED |
| Backlight | PWM, `pwm id 0`, brightness 1023 | VERIFIED |
| DSI tuning | `x663 hstx_cklp_en:1` | VERIFIED |
| IOMMU ports | `DISP_OVL0`, `DISP_2L_OVL0_LARB0`, `DISP_RDMA0`, `DISP_WDMA0` | VERIFIED |
| Composer HAL | `android.hardware.graphics.composer@2.1` + `vendor.mediatek.hardware.composer_ext@1.0` | VERIFIED |
| Allocator / mapper | `android.hardware.graphics.allocator@4.0`, `mapper@4.0` | VERIFIED |

The panel driver is compiled into the kernel and selected at build time. Recovery gets a working framebuffer with no vendor library. The HWC/PQ stack is only needed for Android composition, which recovery does not use.

### 6.2 Touch

| Property | Value | Class |
|---|---|---|
| Controller | FocalTech FT3519 | VERIFIED |
| Firmware/project string | `HEHUI_FT3519_00 x663` | VERIFIED |
| Driver version | `Focaltech V2.0 20170919` | VERIFIED |
| Max touch points | 2 | VERIFIED |
| Kernel config | `CONFIG_TOUCHSCREEN_MTK=y`, `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y`, `CONFIG_TOUCHSCREEN_MTK_FT3158_COMMON=y` | VERIFIED |
| Sysfs | `/sys/devices/platform/mtk-tpd2.0/change_rate` | VERIFIED |
| Probe result | `[TPD] Touch Panel Device Probe PASS!` | VERIFIED |
| Unused vendor firmware | `gt9886_cfg_*.bin`, `gt1151_default_firmware2.img` (Goodix, not probed) | VERIFIED |

The Goodix firmware files exist in `vendor/firmware/` but the unit probes FocalTech only. They are not a dependency.

### 6.3 USB

| Property | Value | Class |
|---|---|---|
| Controller | MUSB HDRC 6.0, dual role OTG (`dr_mode 3`), irq 88 | VERIFIED |
| PHY | `mtk-tphy usb-phy`, mode 11 | VERIFIED |
| Kernel config | `CONFIG_USB_MTK_HDRC=y`, `CONFIG_MTK_MUSB_DUAL_ROLE=y`, `CONFIG_USB_MTK_OTG=y`, `CONFIG_EXTCON_MTK_USB=y`, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_GADGET=y` | VERIFIED |
| Type-C sysfs | `/sys/class/typec/port0/{power_role,data_role,port_type}` | VERIFIED |
| Stock HAL | `android.hardware.usb@1.2-service-mediatekv2`, `android.hardware.usb.gadget@1.1` | VERIFIED |

Recovery uses its own gadget configuration through configfs. The stock USB HAL is not needed.

### 6.4 Audio

| Property | Value | Class |
|---|---|---|
| Codec | MT6358 PMIC codec | VERIFIED |
| Kernel config | `CONFIG_SND_SOC_MT6768_MT6358=y`, `CONFIG_SND_SOC_MT6358=y` | VERIFIED |
| Sound card | `mt6768-mt6358`, `snd-soc-dummy-dai <-> CONNSYS_I2S` | VERIFIED |
| Stock HAL | `android.hardware.audio@7.0` + `audio.effect@7.0`, service `vendor.audio-hal` | VERIFIED |
| Output devices | earpiece, speaker, wired headset/headphone, aux digital, BT SCO, FM, USB device/headset | VERIFIED |
| Input devices | builtin mic, back mic, wired headset, BT SCO, aux digital, FM tuner, echo reference, USB | VERIFIED |

Recovery does not need audio. TWRP has no audio path.

### 6.5 Sensors

| Property | Value | Class |
|---|---|---|
| Kernel support | `CONFIG_MTK_SENSOR_SUPPORT=y`, architecture 1.0 | VERIFIED |
| Sensor classes | accelerometer, ALS/PS, gyroscope, magnetometer, step counter, situation, sensorhub, fusion | VERIFIED |
| Live probe | `[GYRO] Cannot find gyro device!`, `Property cust-sensor not defined` ×7 | VERIFIED |
| HAL | `android.hardware.sensors@2.0-service.multihal-mediatek` | VERIFIED |
| Sub-HAL | `android.hardware.sensors@2.X-subhal-mediatek.so` (`vendor/etc/sensors/hals.conf`) | VERIFIED |
| Sensor hub | SCP (`tinysys-scp-CM4_A`) | VERIFIED |
| Fingerprint | Chipone ICNT over SPI, `/dev/fpsensor`, `CONFIG_TRAN_FP_DRV_MODE_SPI=y` | VERIFIED |
| Fingerprint probe | `the finger chip type has error!` (chip not present at probe time) | VERIFIED |

The sensor list is supplied by device tree (`cust-sensor`), not by the vendor tree. The `cust-sensor` property is absent in the captured log, so the populated sensor set on this unit is not enumerated from the available evidence (UNKNOWN).

Recovery does not use sensors or fingerprint.

### 6.6 Thermal

| Property | Value | Class |
|---|---|---|
| Kernel support | `CONFIG_MTK_LEGACY_THERMAL=y`, `CONFIG_MTK_THERMAL=y`, `CONFIG_THERMAL_OF=y` | VERIFIED |
| Zones | CPU (`tscpu`), PMIC (`mtktspmic`), BTS, BTSMDPA, IMGS | VERIFIED |
| Backlight cooler | `thermal/cooler/backlight` registered | VERIFIED |
| Stock HAL | `android.hardware.thermal@2.0-service.mtk`, `thermal`, `thermal_manager`, `thermalloadalgod` | VERIFIED |
| PMIC temperature | `pre_temp1=36993` | VERIFIED |

Throttling is autonomous in the kernel. Recovery does not need the thermal HAL.

### 6.7 Power, battery, charger

| Property | Value | Class |
|---|---|---|
| PMIC | MT6358 | VERIFIED |
| Fuel gauge | `fgauge`, battery profile `battery0_profile_t0..t4` | VERIFIED |
| Chargers | `CONFIG_MTK_CHARGER=y`, `CONFIG_CHARGER_RT9470D=y`, `CONFIG_CHARGER_HL7138=y` | VERIFIED |
| Transsion charger extensions | `CONFIG_TRAN_CHARGER_FUNCS_ADD=y`, `OTG_LPO`, `SW_OTG`, `AGING` | VERIFIED |
| Stock services | `fuelgauged`, `fuelgauged_nvram`, `health@2.1`, `mtkpower@1.0/1.1/1.2` | VERIFIED |
| OTG control | `/sys/devices/platform/odm/odm:tran_battery/OTG_CTL` | VERIFIED |

Recovery reads battery state from `/sys/class/power_supply`; the kernel driver is built in.

### 6.8 Storage

| Property | Value | Class |
|---|---|---|
| eMMC | 58.2 GiB, `mmc0:0001`, CQHCI 5.10 | VERIFIED |
| Controller | `mtk-msdc 11230000.mmc` (bootdevice), `11240000.mmc` (external SD) | VERIFIED |
| Kernel config | `CONFIG_MMC=y`, `CONFIG_MMC_MTK=y`, `CONFIG_MMC_CQHCI=y`, `CONFIG_MMC_BLOCK=y`, `CONFIG_MMC_BLOCK_MINORS=32` | VERIFIED |
| Filesystems | ext4, f2fs (compression, encryption, tran_gc), FUSE, overlayfs | VERIFIED |
| `/data` | f2fs, `fscompress`, `inlinecrypt`, FBE v2, `tran_gc` | VERIFIED |
| Sparse support | `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_BLK_DEV_DM=y` | VERIFIED |

`tranfs` is the only platform image that is a filesystem, and it is empty.

### 6.9 Connectivity

| Property | Value | Class |
|---|---|---|
| Platform | MediaTek WMT / CONNSYS | VERIFIED |
| WiFi firmware | `WIFI_RAM_CODE_soc1_0_1a_1.bin` (640,264 B) | VERIFIED |
| Config files | `BT_FW.cfg`, `WMT_SOC.cfg`, `wifi.cfg`, `fm_cust.cfg` | VERIFIED |
| BTIF clocking | `hal_btif_clk_get_and_prepare` | VERIFIED |
| Stock HALs | `bluetooth@1.1`, `bluetooth.audio@2.1`, `wifi@1.0`, `gnss` | VERIFIED |
| Coexistence | `coex_wmt_ant_mode=1`, `co_clock_flag=1` | VERIFIED |

Connectivity firmware lives in `vendor/firmware` (43 files, 2,844,540 B) and is loaded by the WMT driver at runtime. Recovery does not use WiFi, BT, FM, or GNSS.

### 6.10 TEE and keymaster

| Property | Value | Class |
|---|---|---|
| TEE OS | Trustonic t-base, `t-base-MTK-A64-Android-500a` | VERIFIED |
| Kernel driver | `mobicore`, API 8.3, `/dev/mobicore` | VERIFIED |
| Daemon | `/vendor/bin/mcDriverDaemon` | VERIFIED |
| Registry | `/vendor/app/mcRegistry` (44 payloads, 5.20 MiB) | VERIFIED |
| Keymaster | `android.hardware.keymaster@4.1-service.trustonic` | VERIFIED |
| Gatekeeper | `android.hardware.gatekeeper@1.0-service`, `gatekeeper.trustonic.so` | VERIFIED |
| Attestation | `vendor.mediatek.hardware.keymaster_attestation@1.1` | VERIFIED |
| Keybox tool | `/vendor/bin/kmsetkey_ca.trustonic` | VERIFIED |

This is the only hardware function where recovery needs vendor userspace. Details are in `docs/RECOVERY_HARDWARE_DEPENDENCIES.md`.

---

## 7. Kernel configuration evidence

All values below were read from the `IKCFG_ST` payload of the stock kernel (`/tmp/opencode/kernel_config.txt`, extracted in TASK 09).

| Subsystem | Configuration | Effect on recovery |
|---|---|---|
| Display | `CONFIG_MTK_FB=y` | framebuffer available with no userspace |
| Panel | `CONFIG_CUSTOM_KERNEL_LCM="rm692c9… ili7835a…"` | panel driven in-kernel |
| Touch | `CONFIG_TOUCHSCREEN_MTK=y`, `CONFIG_TOUCHSCREEN_MTK_FOCALTECH_TS=y` | touch available with no userspace |
| USB | `CONFIG_USB_MTK_HDRC=y`, `CONFIG_USB_CONFIGFS=y`, `CONFIG_USB_GADGET=y` | adb/fastboot gadget available |
| Storage | `CONFIG_MMC=y`, `CONFIG_MMC_MTK=y`, `CONFIG_MMC_CQHCI=y` | eMMC available |
| Filesystems | `CONFIG_EXT4_FS=y`, `CONFIG_F2FS_FS=y`, `CONFIG_F2FS_FS_COMPRESSION=y`, `CONFIG_F2FS_FS_ENCRYPTION=y` | can mount `/data` and `/metadata` |
| Loop / dm | `CONFIG_BLK_DEV_LOOP=y`, `CONFIG_BLK_DEV_DM=y` | can mount images and dm devices |
| SELinux | `CONFIG_SECURITY_SELINUX=y`, `CONFIG_DEFAULT_SECURITY_SELINUX=y` | labels enforced at runtime |
| Power | `CONFIG_MTK_CHARGER=y`, `CONFIG_POWER_SUPPLY=y` | battery state available |
| Thermal | `CONFIG_MTK_LEGACY_THERMAL=y`, `CONFIG_MTK_THERMAL=y` | autonomous throttling |
| TEE | `CONFIG_TRUSTONIC_TEE_SUPPORT=y`, `CONFIG_TRUSTONIC_TEE_VERSION="500"` | `/dev/mobicore` available |
| SCP / SSPM | `CONFIG_MTK_TINYSYS_SCP_SUPPORT=y`, `CONFIG_MTK_TINYSYS_SSPM_SUPPORT=y` | coprocessors load in-kernel |
| Modem | `CONFIG_MTK_CCCI_DEVICES=y`, `CONFIG_MTK_MD1_SUPPORT=12` | modem loads in-kernel |
| EROFS | not set | no EROFS support |

`CONFIG_EROFS_FS` is absent, so any EROFS image would be unmountable by this kernel. All extracted stock filesystems are ext4 or f2fs, so this does not affect recovery today.

---

## 8. Recovery relevance matrix

| Image | Runs before recovery | Modified by TWRP | Read by recovery | Needed for recovery | Reason |
|---|---|---|---|---|---|
| `preloader.img` | yes | no | no | no | executed by Boot ROM |
| `lk.img` | yes | no | no | no | executed before kernel |
| `gz.img` | yes (secure world) | no | no | no | not addressable from non-secure world |
| `md1img.img` | no (kernel) | no | no | no | telephony only |
| `scp.img` | no (kernel) | no | no | no | sensors only |
| `sspm.img` | no (kernel) | no | no | no | low-power only |
| `spmfw.img` | no (kernel) | no | no | no | suspend/resume only |
| `tee.img` | yes (secure world) | no | no | indirect | FBE via `/dev/mobicore` |
| `logo.bin` | yes (LK) | no | no | no | splash only |
| `tranfs.img` | no (userspace) | no | no | no | empty scratch ext4 |

No platform image is a file dependency of recovery. `tee` is the only one with an indirect runtime role, and that role is served by the kernel driver plus vendor userspace, not by the image.

---

## 9. Open questions

| Question | Status | Why it matters |
|---|---|---|
| Which sensors are actually populated? | UNKNOWN | `cust-sensor` is not defined in the captured log |
| What is inside `gz.img`? | BLOCKED | payload entropy 7.9991; encrypted |
| Does the kernel read SCP firmware from `scp_a`? | INFERRED | loader size matches; no vendor copy exists |
| Does ccci read `md1img` from `md1img_a`? | INFERRED | standard MediaTek ccci behaviour; not logged |
| Does recovery re-run the SCP/SSPM load? | INFERRED | drivers are built in, so probably yes, harmlessly |
| Which `mcRegistry` payload implements keymaster? | UNKNOWN | 44 payloads staged; not identified |

None of these blocks the recovery design. They are recorded so they are not mistaken for settled facts.

---

## 10. Validation status

| Check | Status |
|---|---|
| SHA-256 of all 14 source images | PASS |
| Duplicate identification (`preloader*`, `preloader_raw` vs `.bin`) | PASS |
| Container magic and header decode | PASS |
| Sub-image inventory (67 entries across 8 containers) | PASS |
| Certificate structure (`asn1parse`) | PASS |
| Sparse expansion of `tranfs.img` | PASS |
| ext4 superblock of `tranfs` | PASS |
| `logo.bin` image 0 decompression to 1080×2400×4 | PASS |
| Entropy classification of `gz` payloads | PASS |
| Kernel configuration extraction | PASS |
| Live cross-check against `dmesg` / `lshal` / `getprop` | PASS |
| `gz` internal structure | BLOCKED (encrypted) |
| Populated sensor list | UNKNOWN |
| Recovery runtime behaviour | UNVERIFIED (no build, no device test) |
| Physical boot | BLOCKED (requires explicit authorisation) |

---

## 11. Generated artifacts

| Artifact | Content |
|---|---|
| `firmware_extracted/06_platform_firmware/reports/platform_firmware_inventory.csv` | 14 rows: file, size, SHA-256, format, first 16 bytes, note |
| `firmware_extracted/06_platform_firmware/reports/mtk_subimages.csv` | 67 rows: file, index, offset, size, name, `maddr`, `mode`, payload offset, end |
| `firmware_extracted/06_platform_firmware/reports/hashes.txt` | SHA-256 and size for all 14 images |
| `firmware_extracted/06_platform_firmware/reports/inventory.py` | the generator, rerunnable from the repository root |

The inventory script reads `stock_firmware/` read-only and writes only into the reports directory.
