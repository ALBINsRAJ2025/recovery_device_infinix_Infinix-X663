# X663 AVB and Boot Chain Analysis

**Device:** Infinix X663 (MT6768), project `x663_h6915`
**Task:** TASK 09 — inspect the AVB metadata, reconstruct the live verification chain, and determine whether `vendor_boot` is protected.
**Layout evidence:** `docs/PARTITION_LAYOUT_ANALYSIS.md`
**Companion document:** `docs/VENDOR_BOOT_RESOURCE_PARTITION_FEASIBILITY.md`
**Date:** 2026-11-27

No AVB state was changed. No vbmeta image was patched or regenerated. No partition was written, formatted, or flashed.

---

## 0. Result summary

| Question | Result | Class |
|---|---|---|
| AVB metadata parses on all five packaged images | `avbtool 1.2.0` parses `vbmeta`, `vbmeta_system`, `vbmeta_vendor`, `boot`, `dtbo` | VERIFIED |
| Main vbmeta signature | Valid under its embedded public key | VERIFIED |
| Chain partition keys | All three chain keys match the chained images | VERIFIED |
| `boot` hash descriptor | Matches the packaged `boot.img` content | VERIFIED |
| `dtbo` hash descriptor | Matches the packaged `dtbo.img` content | VERIFIED |
| Hashtree descriptors | Present for `system`, `product`, `vendor`, `system_ext` | VERIFIED |
| Hashtree content | Full partition images are not in the package | BLOCKED |
| Live vbmeta set | Byte-identical to the packaged set | VERIFIED |
| `vendor_boot` descriptor | None in any packaged or live vbmeta | VERIFIED |
| `vendor_boot` hashtree | None | VERIFIED |
| `vendor_boot` chain relationship | None | VERIFIED |
| `vendor_boot` in the live vbmeta digest | No | VERIFIED |
| Bootloader non-AVB `vendor_boot` decode path | LK contains the code; branch condition not proven | UNKNOWN |
| Current raw `vendor_boot` contents | No dump exists | UNKNOWN |
| Physical write/mount/boot test | Not performed | BLOCKED |

**AVB verdict for `vendor_boot`:** no AVB descriptor, no hashtree requirement, no chained vbmeta relationship, and no coverage by the live vbmeta digest. The partition is outside the verified boot chain. Repurposing it as a raw EXT4 filesystem does not invalidate any AVB metadata.

The remaining risk is not AVB. It is the bootloader's separate `vendorbootimg_decap` path and the unknown current partition contents. Those require a physical test before the design can be called VERIFIED.

---

## 1. Scope and method

In scope:

- Inspect `vbmeta.img`, `vbmeta_system.img`, `vbmeta_vendor.img`, and the embedded vbmeta structs in `boot.img` and `dtbo.img`.
- Determine AVB version, algorithm, rollback index, authentication metadata, hash descriptors, hashtree descriptors, referenced partition names, chain descriptors, and boot verification relationships.
- Reconstruct the live vbmeta digest from the packaged images and compare it with `ro.boot.vbmeta.digest` and `ro.boot.vbmeta.size`.
- Cross-reference the scatter, GPT, fastboot variables, `getprop`, `dmesg`, and LK strings.
- Determine whether `vendor_boot` has any AVB or other integrity protection.

Not performed:

- Disabling AVB.
- Patching or regenerating vbmeta.
- Generating modified verification images.
- Writing, formatting, or flashing any partition.
- Reading the raw contents of `vendor_boot` from the device.

The main inspection used the vendored `avbtool 1.2.0` parser (`tools/aosp/avb/avbtool.py`) rather than a hand-written offset parser, so the field offsets match libavb exactly. A second script (`firmware_extracted/03_avb/inspect_avb.py`) calls the same parser, verifies signatures, recomputes hash descriptors, checks chain keys, and reconstructs the live digest.

---

## 2. Image inventory

| Image | File size | Footer | vbmeta offset | Struct size | Algorithm | Rollback index | Flags | Rollback index location | Public key SHA-1 | Signature |
|---|---:|---|---:|---:|---|---:|---:|---:|---|---|
| `vbmeta.img` | 4,096 | none | 0 | 3,904 | `SHA256_RSA2048` | 0 | 0 | 0 | `cdbb77177f731920bbe0a0f94f84d9038ae0617d` | valid |
| `vbmeta_system.img` | 4,096 | none | 0 | 2,240 | `SHA256_RSA2048` | 0 | 0 | 0 | `fa41159a5d696abdef93176a07d0b0d001263f01` | valid |
| `vbmeta_vendor.img` | 4,096 | none | 0 | 1,664 | `SHA256_RSA2048` | 0 | 0 | 0 | `9577bc6c0772975ecce93c4d8a178662c728dadf` | valid |
| `boot.img` | 33,554,432 | v1.0 at 33,554,368 | 27,185,152 | 1,600 | `SHA256_RSA2048` | 0 | 0 | 0 | `9d808b0995768d0677fccb1efcddb7cf9e153d99` | valid |
| `dtbo.img` | 8,388,608 | v1.0 at 8,388,544 | 53,248 | 640 | `NONE` | 0 | 0 | 0 | none | unsigned |

Notes:

- The three `vbmeta*.img` files are raw vbmeta structs at offset 0, zero-padded to 4,096 bytes. They have no AVB footer. The bootloader reads the struct size from the header, not the file size.
- `boot.img` and `dtbo.img` are full partition images with the AVB footer at the last 64 bytes of the partition.
- `dtbo.img` has an embedded vbmeta with `algorithm_type = 0` (`NONE`), a zero-length authentication block, and no public key. It is unsigned. The authoritative `dtbo` authentication is the hash descriptor in the main `vbmeta.img`.
- `avbtool` reports the `dtbo` embedded vbmeta as "verified" because an unsigned vbmeta is accepted. This document treats it as unsigned, not as a cryptographic verification.

### 2.1 AVB version

| Value | Source | Class |
|---|---|---|
| Image header `required_libavb_version_major/minor` = `1.0` | All five vbmeta headers | VERIFIED |
| Bootloader-reported `ro.boot.vbmeta.avb_version` = `1.2` | `getprop.txt` | VERIFIED |
| `avbtool` release string = `avbtool 1.2.0` | All five vbmeta headers | VERIFIED |

The images require libavb 1.0; the bootloader implements AVB 1.2.

---

## 3. Main `vbmeta.img`

### 3.1 Header

| Field | Value |
|---|---|
| Magic | `AVB0` |
| Required libavb version | 1.0 |
| Header block | 256 bytes |
| Authentication block | 320 bytes |
| Auxiliary block | 3,328 bytes |
| Algorithm type | 1 (`SHA256_RSA2048`) |
| Hash offset / size | 0 / 32 |
| Signature offset / size | 32 / 256 |
| Public key offset / size | 2,792 / 520 |
| Public key metadata offset / size | 3,312 / 0 |
| Descriptors offset / size | 0 / 2,792 |
| Rollback index | 0 |
| Flags | 0 |
| Rollback index location | 0 |
| Release string | `avbtool 1.2.0` |
| Public key SHA-1 | `cdbb77177f731920bbe0a0f94f84d9038ae0617d` |
| Struct size | 3,904 |
| File size | 4,096 |
| Zero padding after struct | 192 bytes |

Authentication block layout:

| Offset in auth block | Size | Content |
|---:|---:|---|
| 0 | 32 | SHA-256 digest of the header and auxiliary block |
| 32 | 256 | RSA-2048 signature |
| 288 | 32 | Zero padding |

The signature verifies with the embedded public key. `flags = 0` means neither `AVB_VBMETA_IMAGE_FLAGS_HASHTREE_DISABLED` nor `AVB_VBMETA_IMAGE_FLAGS_VERIFICATION_DISABLED` is set in the metadata.

### 3.2 Descriptors

| # | Type | Partition | Details |
|---:|---|---|---|
| 0 | Chain partition | `vbmeta_system` | rollback index location 2; key SHA-1 `fa41159a5d696abdef93176a07d0b0d001263f01` |
| 1 | Chain partition | `vbmeta_vendor` | rollback index location 4; key SHA-1 `9577bc6c0772975ecce93c4d8a178662c728dadf` |
| 2 | Chain partition | `boot` | rollback index location 3; key SHA-1 `9d808b0995768d0677fccb1efcddb7cf9e153d99` |
| 3 | Property | — | `com.android.build.system_ext.fingerprint` = `Infinix/TSSI/FULL-64:12/SP1A.210812.016/230916V428:user/release-keys` |
| 4 | Property | — | `com.android.build.system_ext.os_version` = `12` |
| 5 | Property | — | `com.android.build.system_ext.security_patch` = `2023-09-05` |
| 6 | Property | — | `com.android.build.dtbo.fingerprint` = `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` |
| 7 | Hash | `dtbo` | image size 49,472; SHA-256; salt `e0fe61ffcfaae7a1ddbd01245139a88a65b87a2d25e8fb4a9e44646bc66b228b`; digest `b69206ecc97ad3b077cc4bdf8bc16865436c9e161540ca0c338e45b8742bdd59`; flags 0 |
| 8 | Hashtree | `system_ext` | image size 2,064,056,320; tree offset 2,064,056,320; tree size 16,257,024; data block 4,096; hash block 4,096; FEC roots 2; FEC offset 2,080,313,344; FEC size 16,449,536; SHA-256; salt `aee74d5b80d0a4caa223df2d5d45a8883629b0f843078faffadf825293bca77b`; root digest `9114d0ce022b07b4eec3aeab50216e4f96c990ec6868f0539f08453a82f6e101`; flags 0 |

The `dtbo` hash descriptor was recomputed over `stock_firmware/dtbo.img[0:49,472]` with the descriptor salt. It matches the descriptor digest exactly.

The `system_ext` hashtree descriptor is metadata only in this task. The full `system_ext` logical image is not in the package, so the hashtree content is not recomputed. See section 10 for the live dm-verity cross-check.

### 3.3 Referenced partitions

The main vbmeta references:

- chained vbmeta: `vbmeta_system`, `vbmeta_vendor`, `boot`
- direct descriptors: `dtbo` (hash), `system_ext` (hashtree)

It does **not** reference `vendor_boot`.

---

## 4. `vbmeta_system.img`

### 4.1 Header

| Field | Value |
|---|---|
| Magic | `AVB0` |
| Required libavb version | 1.0 |
| Header block | 256 bytes |
| Authentication block | 320 bytes |
| Auxiliary block | 1,664 bytes |
| Algorithm type | 1 (`SHA256_RSA2048`) |
| Hash offset / size | 0 / 32 |
| Signature offset / size | 32 / 256 |
| Public key offset / size | 1,120 / 520 |
| Public key metadata offset / size | 1,640 / 0 |
| Descriptors offset / size | 0 / 1,120 |
| Rollback index | 0 |
| Flags | 0 |
| Rollback index location | 0 |
| Release string | `avbtool 1.2.0` |
| Public key SHA-1 | `fa41159a5d696abdef93176a07d0b0d001263f01` |
| Struct size | 2,240 |
| File size | 4,096 |
| Zero padding after struct | 1,856 bytes |

### 4.2 Descriptors

| # | Type | Partition | Details |
|---:|---|---|---|
| 0 | Property | — | `com.android.build.product.fingerprint` = `Infinix/TSSI/FULL-64:12/SP1A.210812.016/230916V428:user/release-keys` |
| 1 | Property | — | `com.android.build.product.os_version` = `12` |
| 2 | Property | — | `com.android.build.product.security_patch` = `2023-09-05` |
| 3 | Property | — | `com.android.build.system.fingerprint` = `Infinix/TSSI/FULL-64:12/SP1A.210812.016/230916V428:user/release-keys` |
| 4 | Property | — | `com.android.build.system.os_version` = `12` |
| 5 | Property | — | `com.android.build.system.security_patch` = `2023-09-05` |
| 6 | Hashtree | `product` | image size 3,292,041,216; tree offset 3,292,041,216; tree size 25,931,776; data block 4,096; hash block 4,096; FEC roots 2; FEC offset 3,317,972,992; FEC size 26,230,784; SHA-256; salt `aee74d5b80d0a4caa223df2d5d45a8883629b0f843078faffadf825293bca77b`; root digest `2514045f980380e6913d48aa2ef22feea5b282be74c6e7aea8c296d6f3f71ff2`; flags 0 |
| 7 | Hashtree | `system` | image size 1,064,783,872; tree offset 1,064,783,872; tree size 8,388,608; data block 4,096; hash block 4,096; FEC roots 2; FEC offset 1,073,172,480; FEC size 8,486,912; SHA-256; salt `3103eb8bbea9ec1858d02833600c263259cb1556483c0f29d9f196697905be86`; root digest `ad4bea36d81a8438011247a4019c22dad3e96389ba6299a31d3df8ab9b3ffa7d`; flags 0 |

The signature verifies with the embedded public key, and the embedded key matches the `vbmeta_system` chain descriptor in the main vbmeta.

---

## 5. `vbmeta_vendor.img`

### 5.1 Header

| Field | Value |
|---|---|
| Magic | `AVB0` |
| Required libavb version | 1.0 |
| Header block | 256 bytes |
| Authentication block | 320 bytes |
| Auxiliary block | 1,088 bytes |
| Algorithm type | 1 (`SHA256_RSA2048`) |
| Hash offset / size | 0 / 32 |
| Signature offset / size | 32 / 256 |
| Public key offset / size | 568 / 520 |
| Public key metadata offset / size | 1,088 / 0 |
| Descriptors offset / size | 0 / 568 |
| Rollback index | 0 |
| Flags | 0 |
| Rollback index location | 0 |
| Release string | `avbtool 1.2.0` |
| Public key SHA-1 | `9577bc6c0772975ecce93c4d8a178662c728dadf` |
| Struct size | 1,664 |
| File size | 4,096 |
| Zero padding after struct | 2,432 bytes |

### 5.2 Descriptors

| # | Type | Partition | Details |
|---:|---|---|---|
| 0 | Property | — | `com.android.build.vendor.fingerprint` = `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` |
| 1 | Property | — | `com.android.build.vendor.os_version` = `12` |
| 2 | Property | — | `com.android.build.vendor.security_patch` = `2023-09-05` |
| 3 | Hashtree | `vendor` | image size 965,390,336; tree offset 965,390,336; tree size 7,610,368; data block 4,096; hash block 4,096; FEC roots 2; FEC offset 973,000,704; FEC size 7,692,288; SHA-256; salt `cbba3002269c82c744df913ffeb75fdac6c44e580516aabb245f36b482bb78a0`; root digest `de54cdbc4bdcf50e84f942c5967135aa14153f07afd10a29c23ef3503e047173`; flags 0 |

The signature verifies with the embedded public key, and the embedded key matches the `vbmeta_vendor` chain descriptor in the main vbmeta.

---

## 6. `boot.img` embedded vbmeta

### 6.1 Footer

| Field | Value |
|---|---|
| Footer magic | `AVBf` |
| Footer version | 1.0 |
| Image size | 33,554,432 |
| Original image size | 27,183,104 |
| vbmeta offset | 27,185,152 |
| vbmeta size | 1,600 |
| Footer offset | 33,554,368 |

The vbmeta offset is 4,096-byte aligned after the original image. The region between the original image end (27,183,104) and the vbmeta offset (27,185,152) is 2,048 bytes of padding. The tail padding from 27,186,752 to 33,554,368 is 6,367,616 bytes. The footer occupies the last 64 bytes of the 32 MiB boot partition.

### 6.2 Header and descriptors

| Field | Value |
|---|---|
| Magic | `AVB0` |
| Required libavb version | 1.0 |
| Header block | 256 bytes |
| Authentication block | 320 bytes |
| Auxiliary block | 1,024 bytes |
| Algorithm type | 1 (`SHA256_RSA2048`) |
| Hash offset / size | 0 / 32 |
| Signature offset / size | 32 / 256 |
| Public key offset / size | 504 / 520 |
| Public key metadata offset / size | 1,024 / 0 |
| Descriptors offset / size | 0 / 504 |
| Rollback index | 0 |
| Flags | 0 |
| Rollback index location | 0 |
| Release string | `avbtool 1.2.0` |
| Public key SHA-1 | `9d808b0995768d0677fccb1efcddb7cf9e153d99` |
| Struct size | 1,600 |

Descriptors:

| # | Type | Partition | Details |
|---:|---|---|---|
| 0 | Hash | `boot` | image size 27,183,104; SHA-256; salt `768a0ac9afda0b4dd89908a0087239c34fce85bc3fcacea459abd288a4853152`; digest `efdc34d554d5ee814706c28aeade57d8864d642e326db3608b254fc5fd80e54e`; flags 0 |
| 1 | Property | — | `com.android.build.boot.fingerprint` = `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` |
| 2 | Property | — | `com.android.build.boot.os_version` = `12` |
| 3 | Property | — | `com.android.build.boot.security_patch` = `2019-06-06` |

The hash descriptor was recomputed over `stock_firmware/boot.img[0:27,183,104]` with the descriptor salt. It matches exactly.

### 6.3 Boot verification relationship

The main `vbmeta.img` contains a chain partition descriptor for `boot` at rollback index location 3 with public key SHA-1 `9d808b0995768d0677fccb1efcddb7cf9e153d99`. The `boot` partition contains an embedded vbmeta signed by that key, and that vbmeta contains the hash descriptor for the boot content. This is the standard two-level relationship:

```text
main vbmeta (key cdbb77...)
  -> chain boot (rollback location 3, key 9d808b...)
     -> boot embedded vbmeta (key 9d808b...)
        -> hash descriptor for boot content
```

Replacing the boot content changes the hash. Replacing the embedded vbmeta with a different key breaks the chain key match.

---

## 7. `dtbo.img` embedded vbmeta

### 7.1 Footer

| Field | Value |
|---|---|
| Footer magic | `AVBf` |
| Footer version | 1.0 |
| Image size | 8,388,608 |
| Original image size | 49,472 |
| vbmeta offset | 53,248 |
| vbmeta size | 640 |
| Footer offset | 8,388,544 |

The vbmeta offset is 4,096-byte aligned after the original image. The gap between the original image end (49,472) and the vbmeta offset (53,248) is 3,776 bytes. The tail padding from 53,888 to 8,388,544 is 8,334,656 bytes.

### 7.2 Header and descriptors

| Field | Value |
|---|---|
| Magic | `AVB0` |
| Required libavb version | 1.0 |
| Header block | 256 bytes |
| Authentication block | 0 bytes |
| Auxiliary block | 384 bytes |
| Algorithm type | 0 (`NONE`) |
| Hash offset / size | 0 / 0 |
| Signature offset / size | 0 / 0 |
| Public key offset / size | 344 / 0 |
| Public key metadata offset / size | 344 / 0 |
| Descriptors offset / size | 0 / 344 |
| Rollback index | 0 |
| Flags | 0 |
| Rollback index location | 0 |
| Release string | `avbtool 1.2.0` |
| Public key SHA-1 | none |
| Struct size | 640 |

Descriptors:

| # | Type | Partition | Details |
|---:|---|---|---|
| 0 | Hash | `dtbo` | image size 49,472; SHA-256; salt `e0fe61ffcfaae7a1ddbd01245139a88a65b87a2d25e8fb4a9e44646bc66b228b`; digest `b69206ecc97ad3b077cc4bdf8bc16865436c9e161540ca0c338e45b8742bdd59`; flags 0 |
| 1 | Property | — | `com.android.build.dtbo.fingerprint` = `Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys` |

The `dtbo` hash descriptor is also present in the main `vbmeta.img`, with the same salt and digest. The main vbmeta copy is the authoritative one because it is signed. The embedded `dtbo` vbmeta is unsigned and is not a chain partition.

---

## 8. Verification graph

```text
vbmeta (key cdbb77..., rollback location 0)
├── chain vbmeta_system (location 2, key fa4115...)
│   ├── hashtree product (root 2514045f...)
│   └── hashtree system (root ad4bea36...)
├── chain vbmeta_vendor (location 4, key 9577bc...)
│   └── hashtree vendor (root de54cdbc...)
├── chain boot (location 3, key 9d808b...)
│   └── hash boot (digest efdc34d5...)
├── hash dtbo (digest b69206ec...)
└── hashtree system_ext (root 9114d0ce...)
```

Verified partition set:

| Partition | Descriptor | Containing vbmeta | Content verification |
|---|---|---|---|
| `boot` | hash | `boot` embedded | PASS (packaged `boot.img`) |
| `dtbo` | hash | main `vbmeta` | PASS (packaged `dtbo.img`) |
| `system` | hashtree | `vbmeta_system` | BLOCKED (no `system.img`) |
| `product` | hashtree | `vbmeta_system` | BLOCKED (no `product.img`) |
| `vendor` | hashtree | `vbmeta_vendor` | BLOCKED (no `vendor.img`) |
| `system_ext` | hashtree | main `vbmeta` | BLOCKED (no `system_ext.img`) |
| `vendor_boot` | **none** | **none** | **not covered** |

`vendor_boot` does not appear anywhere in the graph.

---

## 9. Rollback index

| Image | Header rollback index | Rollback index location | Source of location |
|---|---:|---:|---|
| `vbmeta` | 0 | 0 | main header |
| `vbmeta_system` | 0 | 2 | chain descriptor in main vbmeta |
| `boot` | 0 | 3 | chain descriptor in main vbmeta |
| `vbmeta_vendor` | 0 | 4 | chain descriptor in main vbmeta |
| `dtbo` embedded | 0 | 0 | unsigned, not chained |

For chained vbmeta images, the header's `rollback_index_location` is 0 as required by AVB; the effective location is the one in the chain descriptor.

All declared rollback indices are 0. The persistent stored values are not readable from the dump. The device boots with these images, so the stored values are not greater than the declared values in the paths the bootloader enforces. The exact stored values and the bootloader's enforcement in the unlocked state are UNKNOWN.

Writing `vendor_boot` does not touch any rollback index location.

---

## 10. Live vbmeta reconstruction

### 10.1 Live properties

| Property | Value |
|---|---|
| `ro.boot.vbmeta.avb_version` | `1.2` |
| `ro.boot.vbmeta.device_state` | `unlocked` |
| `ro.boot.vbmeta.size` | `9408` |
| `ro.boot.vbmeta.hash_alg` | `sha256` |
| `ro.boot.vbmeta.digest` | `f65d8f58b4b83cc1a62c2c2f690a6fad742f50d390000c4a6d5267621715fe60` |
| `ro.boot.verifiedbootstate` | `orange` |
| `ro.boot.flash.locked` | `0` |
| `ro.boot.veritymode` | `enforcing` |
| `ro.boot.veritymode.managed` | `yes` |
| `ro.boot.slot` | `a` |

### 10.2 Reconstruction

The live digest is the SHA-256 of the concatenation of the four loaded vbmeta structs, in this order:

| Order | Component | Source | Offset | Size | SHA-256 |
|---:|---|---|---:|---:|---|
| 1 | main | `stock_firmware/vbmeta.img` | 0 | 3,904 | `4c0eef5d84bda302089e448bfe1a01bca0f25acb05dadfef1063dd799f97f74e` |
| 2 | system | `stock_firmware/vbmeta_system.img` | 0 | 2,240 | `d304a8f0b4dd593eca9053568c2ea9076417fe82c3c5cb9b305c13aa5b806ec6` |
| 3 | vendor | `stock_firmware/vbmeta_vendor.img` | 0 | 1,664 | `8aab1bda4e55dd422c2c93028e63079e256cd696b385890fd99b0386d13aa5a2` |
| 4 | boot | `stock_firmware/boot.img` | 27,185,152 | 1,600 | `dff041cc458c86146d1610653ec62261305879131ed17c1587815586815d6c03` |
| — | **combined** | — | — | **9,408** | **`f65d8f58b4b83cc1a62c2c2f690a6fad742f50d390000c4a6d5267621715fe60`** |

The combined size is 9,408 bytes, exactly `ro.boot.vbmeta.size`. The combined SHA-256 is exactly `ro.boot.vbmeta.digest`.

This is a cryptographic match, not an estimate. The live vbmeta set is byte-identical to the packaged set. The live descriptor set is therefore fully known, and it contains no `vendor_boot` descriptor.

Other orderings do not produce the live digest. The order above is the order the bootloader used.

### 10.3 Live dm-verity cross-check

The `dmesg` verity tables independently confirm that the live hashtree descriptors are the packaged ones:

| Partition | Descriptor image size | Data blocks (`image_size / 4096`) | Descriptor root digest | Descriptor salt | Live `dmesg` table |
|---|---:|---:|---|---|---|
| `system` | 1,064,783,872 | 259,957 | `ad4bea36d81a8438011247a4019c22dad3e96389ba6299a31d3df8ab9b3ffa7d` | `3103eb8bbea9ec1858d02833600c263259cb1556483c0f29d9f196697905be86` | matches |
| `vendor` | 965,390,336 | 235,691 | `de54cdbc4bdcf50e84f942c5967135aa14153f07afd10a29c23ef3503e047173` | `cbba3002269c82c744df913ffeb75fdac6c44e580516aabb245f36b482bb78a0` | matches |
| `product` | 3,292,041,216 | 803,721 | `2514045f980380e6913d48aa2ef22feea5b282be74c6e7aea8c296d6f3f71ff2` | `aee74d5b80d0a4caa223df2d5d45a8883629b0f843078faffadf825293bca77b` | matches |
| `system_ext` | 2,064,056,320 | 503,920 | `9114d0ce022b07b4eec3aeab50216e4f96c990ec6868f0539f08453a82f6e101` | `aee74d5b80d0a4caa223df2d5d45a8883629b0f843078faffadf825293bca77b` | matches |

The live verity tables use the same root digests, salts, block sizes, FEC roots, and data-block counts as the packaged hashtree descriptors. This is consistent with the digest match.

`libfs_avb` reports `OK_NOT_SIGNED` and "Found unknown public key used to sign /system" during userspace verification, then returns `VerificationError` for `/system`, but still builds the verity table and mounts the partition. That is consistent with the unlocked state and does not change the descriptor analysis. The kernel-side dm-verity tables are the ones that matter for the live partitions.

### 10.4 What the reconstruction proves and does not prove

Proves:

- The live main vbmeta is the packaged `vbmeta.img` struct.
- The live `vbmeta_system`, `vbmeta_vendor`, and `boot` embedded vbmeta are the packaged structs.
- The live chain descriptors, hashtree descriptors, hash descriptors, keys, and flags are the packaged ones.
- The live vbmeta set contains no `vendor_boot` descriptor.

Does not prove:

- That the bootloader's trust anchor accepts the main vbmeta key. The main vbmeta is self-consistent under its embedded key; the bootloader's embedded/device key is not in the packaged images.
- That the live `boot` kernel/ramdisk content matches the packaged `boot.img`. The digest covers the boot embedded vbmeta, not the boot content. The packaged boot content matches its hash descriptor, but the live content was not dumped.
- That the live `system`, `product`, `vendor`, and `system_ext` partition contents match their hashtree roots. The descriptors match, but the full logical images were not read.
- That the current `vendor_boot` contents are empty or safe.

### 10.5 Trust anchor search

The main vbmeta key is embedded in the image, so signature validity only proves internal consistency. To look for the bootloader trust anchor, the four descriptor public-key SHA-1 values were searched as byte strings in `lk.img` and `preloader.img`:

| Key SHA-1 | `lk.img` occurrences | `preloader.img` occurrences |
|---|---:|---:|
| `cdbb77177f731920bbe0a0f94f84d9038ae0617d` | 0 | 0 |
| `fa41159a5d696abdef93176a07d0b0d001263f01` | 0 | 0 |
| `9577bc6c0772975ecce93c4d8a178662c728dadf` | 0 | 0 |
| `9d808b0995768d0677fccb1efcddb7cf9e153d99` | 0 | 0 |

A SHA-1 digest search is not a complete trust-anchor search. The anchor may be stored as the full public key, inside a signed bootloader header, in a separate security partition, or in eFuse. The negative result means the trust anchor location and contents are not established by this task. The device is currently unlocked, so it does not prove that a locked bootloader would accept the main vbmeta key. **Class: UNKNOWN.**

---

## 11. `vendor_boot` coverage

### 11.1 AVB descriptor search

| Check | Result | Class |
|---|---|---|
| `vendor_boot` chain descriptor in `vbmeta` | none | VERIFIED |
| `vendor_boot` hash descriptor in any vbmeta | none | VERIFIED |
| `vendor_boot` hashtree descriptor in any vbmeta | none | VERIFIED |
| `vendor_boot` property or kernel-cmdline reference | none | VERIFIED |
| Byte string `vendor_boot` in the five vbmeta structs | 0 occurrences | VERIFIED |
| `vendor_boot` in the live vbmeta digest | excluded; the digest matches without it | VERIFIED |
| `vendor_boot` in the live dm-verity tables | none | VERIFIED |

The five structs searched were:

- `stock_firmware/vbmeta.img[0:3904]`
- `stock_firmware/vbmeta_system.img[0:2240]`
- `stock_firmware/vbmeta_vendor.img[0:1664]`
- `stock_firmware/boot.img[27185152:27185152+1600]`
- `stock_firmware/dtbo.img[53248:53248+640]`

None contains the string `vendor_boot` or `VNDRBOOT`.

### 11.2 Bootloader and partition evidence

| Evidence | Value | Class |
|---|---|---|
| Stock boot header version | 2 | VERIFIED |
| `vendor_boot.img` in stock package | absent | VERIFIED |
| Scatter `vendor_boot_a` / `_b` `file_name` | `NONE` | VERIFIED |
| Scatter `is_download` | `false` | VERIFIED |
| Scatter `is_upgradable` | `false` | VERIFIED |
| GPT partition | #29 / #42, 64 MiB each, code `0700` | VERIFIED |
| Block device | `mmcblk0p29` / `mmcblk0p42` | VERIFIED |
| fastboot type | `raw data` | VERIFIED |
| fastboot `is-logical` | `no` | VERIFIED |
| fastboot `has-slot` | `yes` | VERIFIED |
| Stock fstab entry | none | VERIFIED |
| Stock recovery fstab entry | none | VERIFIED |
| Stock init entry | none | VERIFIED |
| SELinux label | `/dev/block/by-name/vendor_boot(_[ab])?` -> `u:object_r:boot_block_device:s0` | VERIFIED |
| LK vendor_boot decode strings | present (`vendorbootimg_decap`, v3/v4 headers, work buffer) | VERIFIED |
| LK branch condition that calls the decode path | not proven | UNKNOWN |
| Current raw `vendor_boot` contents | no dump | UNKNOWN |
| GPT attribute flags | not present in the dump | UNKNOWN |

The LK strings show that the bootloader has code to decapsulate a standard Android `vendor_boot` image:

```text
vendor_boot image is NULL
invalid vendor_boot image version (vendorbootimg_decap)
invalid vendorboot image header v4
invalid vendorboot image header v3
vendorboot_work_buf_alloc
vendorboot_work_buf_free
vendorboot_work_buf
```

This is not AVB code. It is the MTK boot-image decoder. The stock boot header is version 2, the stock package has no `vendor_boot.img`, and the scatter marks both slots invisible. The device boots in that state. The vendor_boot decode path is therefore not required for the stock header-v2 boot flow.

The exact condition under which LK calls `vendorbootimg_decap` is not proven from the available static strings. It may be gated on the boot header version, on the presence of a valid `VNDRBOOT` magic, or on a partition-table flag. A physical test is required to confirm that a raw EXT4 image on `vendor_boot_a` does not disturb the boot flow.

### 11.3 Other integrity mechanisms

| Mechanism | Applies to `vendor_boot`? | Evidence |
|---|---|---|
| AVB hash | no | no hash descriptor |
| AVB hashtree / dm-verity | no | no hashtree descriptor; no verity table |
| AVB chain | no | no chain descriptor |
| AVB vbmeta digest | no | digest matches without `vendor_boot` |
| Android Verified Boot footer | no | partition is raw; no footer requirement |
| GPT read-only attribute | unknown | attribute flags not in the dump |
| SELinux | access control only | `boot_block_device` label; not an integrity measurement |
| Bootloader `vendorbootimg_decap` | possible non-AVB reader | LK strings; branch condition UNKNOWN |

**Conclusion:** no AVB protection covers `vendor_boot`. The only identified non-AVB reader is the LK vendor_boot decoder, whose branch condition is unknown.

---

## 12. Consequences for the dual-partition recovery architecture

The proposed architecture is:

- `boot.img` — TWRP recovery kernel and ramdisk.
- `vendor_boot` — custom raw EXT4 recovery-resource filesystem, mounted after storage init.

The AVB consequences are different for the two partitions.

### 12.1 Resource partition (`vendor_boot`)

- No AVB descriptor, hashtree, chain, or digest coverage. Writing a raw EXT4 image does not invalidate any AVB hash, signature, or chain relationship.
- No vbmeta re-signing or AVB flag change is required for the resource image itself.
- The live vbmeta digest does not change when `vendor_boot` changes. This is confirmed by the reconstruction: `vendor_boot` is not one of the four components.
- The image must be a raw EXT4 filesystem, no larger than 67,108,864 bytes (64 MiB). It must not contain a `VNDRBOOT` header, a vendor ramdisk, a vendor bootconfig, or an AVB footer.
- The recovery must boot without the resource partition and mount it read-only after storage init. The resource partition is an add-on, not a boot dependency.
- A full OTA or factory flash may rewrite `vendor_boot`. Re-flash the resource image after any such update.
- The remaining risk is the LK vendor_boot decoder and the unknown current contents. A physical test is required.

### 12.2 Boot partition (`boot.img`)

The boot partition is inside the AVB chain:

```text
main vbmeta (key cdbb77...)
  -> chain boot (location 3, key 9d808b...)
     -> boot embedded vbmeta (key 9d808b...)
        -> hash descriptor for the boot content
```

Replacing `boot.img` with a TWRP image changes the boot content. The stock hash descriptor no longer matches. The stock private key for `9d808b...` is not available, so the stock chain cannot be reproduced exactly.

The options are:

1. **Keep the stock vbmeta and rely on the unlocked bootloader.** The device is `verifiedbootstate=orange`, `flash.locked=0`, `device_state=unlocked`. The bootloader may boot an unverified boot image. This is the least invasive option, but it is not a verified boot and is not guaranteed across bootloader versions or after a re-lock. It must be tested on hardware.
2. **Replace the main vbmeta with a custom vbmeta that disables verification (and optionally hashtree), and sign the TWRP boot image with a custom key.** This is the standard TWRP approach for an unlocked device. It changes the live vbmeta digest, may break OTA verification, and must not be combined with a re-lock. It requires the bootloader to accept the custom vbmeta key and must be tested on hardware. It also requires generating a modified verification image, which is outside this task.
3. **Recover the stock AVB private key and sign the TWRP boot image with it.** The key is not in the repository or the stock package. Not available.

The resource partition work is independent of this choice. The resource image can be built, flashed, and tested without changing vbmeta or the boot AVB state. Only the boot image requires an AVB decision.

The 32 MiB boot partition limit still applies. If the custom boot image retains an AVB footer, the footer and embedded vbmeta must fit within 33,554,432 bytes. If verification is disabled, the footer is not required for verification, but the boot image must still fit.

### 12.3 dm-verity, OTA, and rollback

- The four logical partitions (`system`, `product`, `vendor`, `system_ext`) are dm-verity protected by the hashtree descriptors. The resource partition is not.
- `ro.boot.veritymode=enforcing` and `ro.boot.veritymode.managed=yes` mean dm-verity is enforcing at runtime. Modifying those logical partitions would fail verification. The resource partition does not touch them.
- A full OTA may rewrite `vbmeta`, `boot`, `vendor_boot`, and `super`. A custom vbmeta or boot image may cause the OTA to fail its preconditions. The resource image may be overwritten. Re-apply the custom images after the OTA.
- The declared rollback indices are 0 at locations 0, 2, 3, and 4. Writing `vendor_boot` does not change them. A custom vbmeta should not increment them unless the OTA requires it. The stored rollback values are UNKNOWN.
- Do not re-lock the bootloader while a custom boot image, a custom vbmeta, or a custom `vendor_boot` image is present. Re-locking would make the modified boot/vbmeta fail verification. The `vendor_boot` partition has no AVB descriptor, but the LK vendor_boot path and the current contents are UNKNOWN, so re-lock safety is not proven.

### 12.4 Summary table

| Component | AVB coverage | Effect of modification | Required action |
|---|---|---|---|
| `boot.img` | chain + hash | hash mismatch; chain key mismatch if re-signed with a different key | AVB decision required: rely on unlocked state, custom vbmeta, or stock key |
| `vendor_boot` | none | no AVB effect | raw EXT4, <= 64 MiB, no AVB footer; test LK path |
| `vbmeta` | root of chain | changes live digest and trust | only if the boot AVB option requires it |
| `vbmeta_system` | chained | not modified | none |
| `vbmeta_vendor` | chained | not modified | none |
| `dtbo` | hash in main vbmeta | hash mismatch if modified | not modified |
| `system`, `product`, `vendor`, `system_ext` | hashtree | dm-verity failure if modified | not modified |

---

## 13. Classification

### VERIFIED

- All five images parse with `avbtool 1.2.0`.
- AVB image header requires libavb 1.0; bootloader reports AVB 1.2.
- Algorithm is `SHA256_RSA2048` for the four signed vbmeta structs.
- Main vbmeta signature is valid under its embedded public key.
- All three chain keys match the chained images.
- `boot` hash descriptor matches the packaged `boot.img`.
- `dtbo` hash descriptor matches the packaged `dtbo.img`.
- Hashtree descriptors exist for `system`, `product`, `vendor`, `system_ext`.
- Live vbmeta digest and size reconstruct exactly from the four packaged structs.
- The live vbmeta set is byte-identical to the packaged set.
- No `vendor_boot` descriptor, hashtree, chain, or digest coverage exists.
- `vendor_boot` is a physical, non-logical, 64 MiB raw partition.
- Stock fstab, recovery fstab, and init do not mount or reference `vendor_boot` (only a SELinux label).
- LK contains vendor_boot v3/v4 decode strings.
- Device is unlocked: `verifiedbootstate=orange`, `flash.locked=0`, `device_state=unlocked`.

### INFERRED

- The header-v2 boot flow does not require the LK vendor_boot decode path.
- Writing a raw EXT4 image to `vendor_boot_a` should not disturb the stock boot flow, provided the LK vendor_boot decoder is not called on a header-v2 boot.

### UNKNOWN

- The exact LK branch condition that calls `vendorbootimg_decap`.
- The current raw contents of `vendor_boot_a` and `vendor_boot_b`.
- GPT attribute flags for `vendor_boot`.
- The bootloader's persistent rollback index values.
- The bootloader's trust anchor storage and whether it accepts the main vbmeta key.
- Whether the live `boot` kernel/ramdisk content matches the packaged `boot.img`.
- Whether the live logical partition contents match their hashtree roots.

### BLOCKED

- Full hashtree content verification for `system`, `product`, `vendor`, `system_ext`: the logical partition images are not in the stock package.
- Physical write/format/mount/boot test on `vendor_boot`: requires user authorization, device access, and a known recovery path.
- Definitive re-lock verdict: requires the stock boot/vbmeta restoration and a hardware test.

---

## 14. Open items

1. Dump the current `vendor_boot_a` and `vendor_boot_b` contents read-only and inspect the first bytes for `VNDRBOOT` or an EXT4 superblock. This determines whether a stock vendor_boot image is present.
2. Determine the exact LK condition for `vendorbootimg_decap` by disassembly or by a controlled hardware test.
3. Read the GPT attribute flags for partitions 29 and 42 (`sgdisk -i 29`, `sgdisk -i 42`).
4. Verify the hashtree content for `system`, `product`, `vendor`, and `system_ext` against the extracted logical partitions, if the storage and time budget allow.
5. Perform the physical test: write a known EXT4 image to `vendor_boot_a`, boot recovery, mount it, read a file, reboot, and confirm the stock system still boots.
6. Confirm the bootloader trust anchor for the main vbmeta key.
7. Decide the boot-image AVB strategy before building TWRP: rely on the unlocked state, replace vbmeta, or recover the stock key.

---

## 15. Artifacts and reproduction

Gitignored artifacts in `firmware_extracted/03_avb/`:

| File | Content |
|---|---|
| `avbtool_info_all.txt` | `avbtool info_image` output for all five images |
| `avb_inspection.txt` | Full parsed header, descriptors, signatures, chain and hash checks |
| `avb_inspection.json` | Machine-readable form of the same |
| `live_vbmeta_reconstruction.txt` | Exact component offsets, sizes, hashes, and live digest match |
| `lk_avb_strings.txt` | Relevant LK AVB, vendor_boot, and boot-header strings |
| `source_hashes.txt` | SHA-256 of inputs and generated artifacts |
| `inspect_avb.py` | Reproduction script |

Reproduction:

```bash
cd /storage/emulated/0/twrp_x663

# Per-image descriptor dump
for img in vbmeta vbmeta_system vbmeta_vendor boot dtbo; do
  python3 tools/aosp/avb/avbtool.py info_image --image stock_firmware/$img.img
done

# Full inspection, signature checks, chain checks, live digest reconstruction
python3 firmware_extracted/03_avb/inspect_avb.py

# Input and artifact hashes
sha256sum stock_firmware/vbmeta.img stock_firmware/vbmeta_system.img \
  stock_firmware/vbmeta_vendor.img stock_firmware/boot.img stock_firmware/dtbo.img
```

Source hashes:

| File | SHA-256 |
|---|---|
| `stock_firmware/vbmeta.img` | `0fd3b5a07cd7ac9d805924e62de619e979bc316b11a67bfa3bb9e797f31ce7f4` |
| `stock_firmware/vbmeta_system.img` | `dc6eb810bdec2a218badbf0148f86b1b9ccfb6897d9e82f2d84726574f67ebb0` |
| `stock_firmware/vbmeta_vendor.img` | `acd65fbed99ff030f2484e63dfa69994f58a1c90d074d8d72188444beaf29550` |
| `stock_firmware/boot.img` | `a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150` |
| `stock_firmware/dtbo.img` | `e43cf1596a94446da3e89f61f779a354b3eee9b53f18e414c897b022200cb20a` |
| `stock_firmware/lk.img` | `847d9a60d6925300e3254b4dc18d80f7ba966c9186d16535f15d93ad7defe10a` |

---

## 16. Validation summary

| Check | Result | Class |
|---|---|---|
| Parse all five images with `avbtool 1.2.0` | PASS | VERIFIED |
| Verify main vbmeta signature | PASS | VERIFIED |
| Verify chain keys and chained signatures | PASS | VERIFIED |
| Verify `boot` hash descriptor | PASS | VERIFIED |
| Verify `dtbo` hash descriptor | PASS | VERIFIED |
| Parse all hashtree descriptors | PASS | VERIFIED |
| Recompute hashtree content | not performed | BLOCKED |
| Reconstruct live vbmeta size and digest | PASS | VERIFIED |
| Search all vbmeta structs for `vendor_boot` | 0 occurrences | VERIFIED |
| Confirm `vendor_boot` is outside the digest | PASS | VERIFIED |
| Confirm stock fstab/init do not use `vendor_boot` | PASS | VERIFIED |
| Physical write/mount/boot test | not performed | BLOCKED |
| Re-lock safety | not proven | BLOCKED |

No AVB state was changed. No vbmeta image was patched. No partition was written, formatted, or flashed.
