#!/usr/bin/env python3
"""Build a read-only inventory of the X663 stock firmware directory.

Writes four files under <out>/00_inventory:
  firmware_manifest.csv
  firmware_manifest.json
  sha256_checksums.txt
  inventory_facts.json   (machine facts used to write the classification doc)

The script never writes to the source tree, never extracts payloads, and
never reads more of a file than the signature probes require, except when
computing SHA-256.

Usage:
  python3 scripts/inventory_firmware.py [--root stock_firmware] [--out firmware_extracted]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import struct
import sys
from pathlib import Path

CHUNK = 1 << 20

# Signatures that are checked before any extension-based guess.
SPARSE_MAGIC = 0xED26FF3A
BOOT_MAGIC = b"ANDROID!"
DTBO_MAGIC = b"\xd7\xb7\xab\x1e"
AVB_MAGIC = b"AVB0"
LP_GEOMETRY_MAGIC = 0x616C4467
MTK_MAGIC = 0x58881688
EXT4_MAGIC = 0xEF53
EROFS_MAGIC = 0xE0F5E1E2


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(CHUNK)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def read_head(path: Path, size: int = 4096) -> bytes:
    with path.open("rb") as f:
        return f.read(size)


def read_at(path: Path, offset: int, size: int) -> bytes:
    with path.open("rb") as f:
        f.seek(offset)
        return f.read(size)


def u32le(b: bytes, off: int = 0) -> int:
    return struct.unpack_from("<I", b, off)[0]


def u32be(b: bytes, off: int = 0) -> int:
    return struct.unpack_from(">I", b, off)[0]


def text_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    printable = sum(1 for c in data if c in (9, 10, 13) or 32 <= c < 127)
    return printable / len(data)


def sparse_head(path: Path, need: int = 0x1100) -> bytes:
    """Reconstruct the first bytes of a sparse image without writing it out."""
    raw, fill, dont, crc = 0xCAC1, 0xCAC2, 0xCAC3, 0xCAC4
    out = bytearray()
    with path.open("rb") as f:
        header = f.read(28)
        (magic, _major, _minor, file_hdr, chunk_hdr,
         blk, _total, chunks, _csum) = struct.unpack("<IHHHHIIII", header)
        if magic != SPARSE_MAGIC:
            return b""
        f.seek(file_hdr)
        for _ in range(chunks):
            if len(out) >= need:
                break
            chunk = f.read(chunk_hdr)
            if len(chunk) < chunk_hdr:
                break
            ctype, _res, blocks, total_sz = struct.unpack("<HHII", chunk)
            body_len = 4 if ctype == crc else total_sz - chunk_hdr
            body = f.read(body_len)
            room = need - len(out)
            span = min(blocks * blk, room)
            if ctype == raw:
                out += body[:span]
            elif ctype == fill:
                out += (body[:4] * ((span + 3) // 4))[:span]
            elif ctype == dont:
                out += b"\0" * span
    return bytes(out[:need])


def fs_payload(data: bytes) -> str | None:
    if len(data) >= 4 and u32le(data) == LP_GEOMETRY_MAGIC:
        return "lp_metadata"
    if len(data) >= 4100 and u32le(data, 4096) == LP_GEOMETRY_MAGIC:
        return "lp_metadata"
    if len(data) >= 0x43A and struct.unpack_from("<H", data, 0x438)[0] == EXT4_MAGIC:
        return "ext4"
    if len(data) >= 1028 and u32le(data, 1024) == 0xF2F52010:
        return "f2fs"
    if len(data) >= 1028 and u32le(data, 1024) == EROFS_MAGIC:
        return "erofs"
    return None


def detect(path: Path) -> dict:
    """Return format facts derived from file content."""
    size = path.stat().st_size
    head = read_head(path)
    facts: dict = {"size": size}

    if len(head) >= 4 and u32le(head) == SPARSE_MAGIC:
        (_, major, minor, file_hdr, chunk_hdr,
         blk, total_blk, total_chunks, _csum) = struct.unpack_from("<IHHHHIIII", head)
        payload = fs_payload(sparse_head(path))
        detail = (f"sparse v{major}.{minor}, block {blk} B, "
                  f"{total_blk} blocks, {total_chunks} chunks")
        if payload:
            detail += f", payload {payload}"
        facts.update({
            "format": "android_sparse",
            "detail": detail,
            "payload_format": payload,
            "sparse": {
                "major": major, "minor": minor,
                "file_header_size": file_hdr, "chunk_header_size": chunk_hdr,
                "block_size": blk, "total_blocks": total_blk,
                "total_chunks": total_chunks, "raw_size": total_blk * blk,
            },
        })
        return facts

    if head.startswith(BOOT_MAGIC):
        hdr = read_head(path, 4096)
        fields = struct.unpack_from("<10I", hdr, 8)
        (kernel_size, kernel_addr, ramdisk_size, ramdisk_addr, second_size,
         second_addr, tags_addr, page_size, header_version, os_word) = fields
        os_version = os_word >> 11
        patch = os_word & 0x7FF
        product = hdr[48:64].split(b"\0", 1)[0].decode("ascii", "replace")
        cmdline = hdr[64:576].split(b"\0", 1)[0].decode("ascii", "replace")
        dtb_size = None
        header_size = None
        if header_version >= 2:
            dtb_size = u32le(hdr, 1648)
        if header_version >= 1:
            header_size = u32le(hdr, 1644)
        facts.update({
            "format": "android_boot",
            "detail": f"boot header v{header_version}, page {page_size}, "
                      f"kernel {kernel_size} B, ramdisk {ramdisk_size} B",
            "boot": {
                "header_version": header_version, "page_size": page_size,
                "kernel_size": kernel_size, "kernel_addr": kernel_addr,
                "ramdisk_size": ramdisk_size, "ramdisk_addr": ramdisk_addr,
                "second_size": second_size, "second_addr": second_addr,
                "tags_addr": tags_addr,
                "os_version": f"{os_version >> 14}.{(os_version >> 7) & 0x7F}.{os_version & 0x7F}",
                "os_patch_level": f"{2000 + (patch >> 4):04d}-{patch & 0xF:02d}",
                "product_name": product, "cmdline": cmdline,
                "header_size": header_size, "dtb_size": dtb_size,
            },
        })
        return facts

    if head.startswith(DTBO_MAGIC):
        total, hdr_size, entry_size, count, entries_off, page, version = struct.unpack_from(
            ">7I", head, 4)
        facts.update({
            "format": "dtbo_table",
            "detail": f"DTBO table, total {total} B, {count} entries, page {page}",
            "dtbo": {
                "total_size": total, "header_size": hdr_size,
                "entry_size": entry_size, "entry_count": count,
                "entries_offset": entries_off, "page_size": page, "version": version,
            },
        })
        return facts

    if head.startswith(AVB_MAGIC):
        auth = u32be(head, 12)
        aux = u32be(head, 16)
        algo = u32be(head, 24)
        facts.update({
            "format": "avb_vbmeta",
            "detail": f"AVB0 vbmeta, auth {auth} B, aux {aux} B",
            "avb": {"auth_block": auth, "aux_block": aux, "algorithm_type": algo},
        })
        return facts

    if len(head) >= 4 and u32le(head) == LP_GEOMETRY_MAGIC:
        metadata_max = u32le(head, 40)
        slots = u32le(head, 44)
        facts.update({
            "format": "lp_metadata",
            "detail": f"LP geometry magic, metadata_max {metadata_max} B, {slots} slots",
            "lp": {"metadata_max_size": metadata_max, "slot_count": slots},
        })
        return facts

    if len(head) >= 20 and u32le(head) == MTK_MAGIC:
        declared = u32le(head, 4)
        name = head[8:20].split(b"\0", 1)[0].decode("ascii", "replace")
        facts.update({
            "format": "mtk_firmware",
            "detail": f"MTK container 0x58881688, name '{name}', declared {declared} B",
            "mtk": {"name": name, "declared_size": declared},
        })
        return facts

    if head.startswith(b"EMMC_BOOT") or head.startswith(b"UFS_BOOT"):
        tag = head[:9].decode("ascii", "replace")
        facts.update({
            "format": "mtk_preloader_wrapped",
            "detail": f"MediaTek preloader wrapper '{tag}'",
        })
        return facts

    if head.startswith(b"MMM\x01"):
        facts.update({
            "format": "mtk_preloader_raw",
            "detail": "MediaTek preloader raw header 'MMM', FILE_INFO section",
        })
        return facts

    if head.startswith(b"CATD"):
        facts.update({
            "format": "mtk_catd_database",
            "detail": "MediaTek CATD database container",
        })
        return facts

    sb = read_at(path, 0x438, 2) if size > 0x43A else b""
    if len(sb) == 2 and struct.unpack("<H", sb)[0] == EXT4_MAGIC:
        facts.update({"format": "ext4", "detail": "ext4 superblock magic 0xEF53 at 0x438"})
        return facts

    if size > 1028:
        erofs = read_at(path, 1024, 4)
        if len(erofs) == 4 and u32le(erofs) == EROFS_MAGIC:
            facts.update({"format": "erofs", "detail": "EROFS superblock magic at 1024"})
            return facts

    if head.startswith(b"\x7fELF"):
        facts.update({"format": "elf", "detail": "ELF executable"})
        return facts

    if head.startswith(b"\x1f\x8b"):
        facts.update({"format": "gzip", "detail": "gzip stream"})
        return facts
    if head.startswith(b"\xfd7zXZ\x00"):
        facts.update({"format": "xz", "detail": "xz stream"})
        return facts
    if head.startswith(b"\x04\x22\x4d\x18"):
        facts.update({"format": "lz4", "detail": "lz4 frame"})
        return facts
    if head.startswith(b"\x28\xb5\x2f\xfd"):
        facts.update({"format": "zstd", "detail": "zstd frame"})
        return facts

    if size >= 520 and read_at(path, 512, 8) == b"EFI PART":
        facts.update({"format": "gpt", "detail": "GPT header at LBA 1"})
        return facts

    ratio = text_ratio(head)
    if ratio > 0.95:
        facts.update({"format": "text", "detail": f"printable ASCII ({ratio:.2%} of head)"})
        return facts

    facts.update({"format": "unknown", "detail": "no known signature matched"})
    return facts


def parse_scatter(path: Path) -> dict:
    """Map file_name -> partition record from the MTK scatter file."""
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8", errors="replace")
    mapping: dict = {}
    for block in re.split(r"\n(?=- partition_index:)", text):
        def get(key: str) -> str:
            m = re.search(rf"^\s*{key}:\s*(\S+)\s*$", block, re.M)
            return m.group(1) if m else ""
        name = get("partition_name")
        file_name = get("file_name")
        if not name or file_name in ("", "NONE"):
            continue
        mapping[file_name] = {
            "partition": name,
            "partition_size_hex": get("partition_size"),
            "partition_size": int(get("partition_size"), 16) if get("partition_size") else None,
            "type": get("type"),
            "region": get("region"),
        }
    return mapping


EXTRACTION = {
    "android_boot": "unpack_bootimg (vendored); ramdisk needs gzip/lz4/xz plus cpio",
    "dtbo_table": "mkdtboimg.py dump for the table; dtc to decompile each entry",
    "avb_vbmeta": "avbtool info_image (vendored)",
    "android_sparse": "simg2img to raw; then inspect by payload type",
    "lp_metadata": "lpdump (raw LP metadata, no conversion needed)",
    "ext4": "debugfs/dumpe2fs read-only; no extraction required",
    "erofs": "dump.erofs/fsck.erofs read-only",
    "mtk_firmware": "none available; MediaTek proprietary container, not needed",
    "mtk_preloader_wrapped": "none; proprietary bootloader stage, never flash from recovery",
    "mtk_preloader_raw": "none; proprietary bootloader stage, never flash from recovery",
    "mtk_catd_database": "none; proprietary calibration database",
    "text": "none",
    "elf": "readelf/objdump if needed",
    "gpt": "fdisk/parted",
    "unknown": "investigate before use",
}

RELEVANCE = {
    "boot": "critical - recovery is booted from boot.img; header v2 must be preserved",
    "dtbo": "critical - DT overlay must match the device; used by the bootloader",
    "vbmeta": "critical - AVB chain covers boot and the dynamic partitions",
    "vbmeta_system": "critical - AVB chain for system/product",
    "vbmeta_vendor": "critical - AVB chain for vendor",
    "super": "critical - system, system_ext, product, vendor payloads for blobs",
    "super_empty": "reference - authoritative dynamic partition layout and groups",
    "lk": "informational - bootloader stage; never flashed by recovery",
    "preloader": "informational - bootloader stage; flashing it can hard-brick",
    "md1img": "informational - modem firmware, not used by recovery",
    "scp": "informational - sensor coprocessor firmware",
    "sspm": "informational - low-power coprocessor firmware",
    "spmfw": "informational - suspend firmware",
    "gz": "informational - graphics firmware",
    "tee": "informational - ARM Trusted Firmware",
    "logo": "informational - boot logo",
    "tranfs": "informational - EXT4 transfer partition",
    "userdata": "do not extract - may contain personal data; inventory only",
    "metadata": "informational",
    "APDB": "reference - modem calibration database",
    "MDDB": "reference - modem calibration database",
}


CATEGORY = {
    "android_boot": "Android boot image",
    "android_sparse": "Sparse image",
    "dtbo_table": "Raw image (DTBO table)",
    "avb_vbmeta": "AVB image",
    "lp_metadata": "Dynamic partition image (raw metadata)",
    "ext4": "EXT4 filesystem",
    "erofs": "EROFS filesystem",
    "mtk_firmware": "Proprietary MediaTek binary",
    "mtk_preloader_wrapped": "Proprietary MediaTek binary",
    "mtk_preloader_raw": "Proprietary MediaTek binary",
    "mtk_catd_database": "Proprietary MediaTek binary",
    "text": "Text metadata",
    "elf": "Raw image (ELF)",
    "gzip": "Compressed stream",
    "xz": "Compressed stream",
    "lz4": "Compressed stream",
    "zstd": "Compressed stream",
    "gpt": "Raw image (GPT)",
    "unknown": "Unknown",
}


def relevance_for(partition: str | None, name: str) -> str:
    if partition:
        base = re.sub(r"_[ab]$", "", partition)
        if base in RELEVANCE:
            return RELEVANCE[base]
        return f"informational - partition {partition}"
    for key, value in RELEVANCE.items():
        if name.lower().startswith(key.lower()):
            return value
    return "reference - build metadata"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="stock_firmware")
    ap.add_argument("--out", default="firmware_extracted")
    args = ap.parse_args()

    root = Path(args.root)
    out = Path(args.out) / "00_inventory"
    if not root.is_dir():
        print(f"missing root: {root}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)

    scatter = parse_scatter(root / "MT6768_Android_scatter.txt")

    rows = []
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        rel = path.relative_to(root).as_posix()
        facts = detect(path)
        digest = sha256(path)
        mapping = scatter.get(path.name, {})
        partition = mapping.get("partition")
        row = {
            "relative_path": rel,
            "name": path.name,
            "extension": path.suffix.lower() or "(none)",
            "size_bytes": facts["size"],
            "sha256": digest,
            "detected_format": facts["format"],
            "category": CATEGORY.get(facts["format"], "Unknown"),
            "format_evidence": facts["detail"],
            "partition": partition or "",
            "partition_size_bytes": mapping.get("partition_size") or "",
            "scatter_type": mapping.get("type") or "",
            "extraction_requirements": EXTRACTION.get(facts["format"], "investigate"),
            "recovery_relevance": relevance_for(partition, path.name),
            "classification": facts["format"],
        }
        for key in ("sparse", "boot", "dtbo", "avb", "lp", "mtk", "payload_format"):
            if key in facts:
                row[key] = facts[key]
        rows.append(row)

    csv_fields = [
        "relative_path", "name", "extension", "size_bytes", "sha256",
        "detected_format", "category", "payload_format", "format_evidence", "partition",
        "partition_size_bytes", "scatter_type", "extraction_requirements",
        "recovery_relevance", "classification",
    ]
    with (out / "firmware_manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=csv_fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    with (out / "firmware_manifest.json").open("w", encoding="utf-8") as f:
        json.dump({
            "root": root.as_posix(),
            "file_count": len(rows),
            "total_bytes": sum(r["size_bytes"] for r in rows),
            "files": rows,
        }, f, indent=2, sort_keys=False)
        f.write("\n")

    with (out / "sha256_checksums.txt").open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(f"{r['sha256']}  {r['relative_path']}\n")

    counts: dict = {}
    sizes: dict = {}
    for r in rows:
        counts[r["classification"]] = counts.get(r["classification"], 0) + 1
        sizes[r["classification"]] = sizes.get(r["classification"], 0) + r["size_bytes"]

    with (out / "inventory_facts.json").open("w", encoding="utf-8") as f:
        json.dump({
            "file_count": len(rows),
            "total_bytes": sum(r["size_bytes"] for r in rows),
            "by_classification": {
                k: {"count": counts[k], "bytes": sizes[k]} for k in sorted(counts)
            },
        }, f, indent=2)
        f.write("\n")

    print(f"files: {len(rows)}")
    print(f"bytes: {sum(r['size_bytes'] for r in rows)}")
    for k in sorted(counts):
        print(f"  {k:24} {counts[k]:3}  {sizes[k]:>14} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
