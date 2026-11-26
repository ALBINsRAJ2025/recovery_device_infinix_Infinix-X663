---
name: X663 Firmware Forensics
description: Inspect, extract, and trace X663 stock firmware and partition evidence without altering originals
---

# X663 Firmware Forensics

Use this skill for stock firmware inventory, image identification, extraction planning, and evidence traceability.

## Evidence Roots

- `stock_firmware/` is immutable stock payload evidence.
- `x663_stock_dump/` is immutable live-device evidence.
- Generated extraction belongs under a separate `work/` directory and is never treated as stock evidence.

## Safety Rules

- Never write to an original image.
- Never mount a stock image read-write.
- Never flash, erase, format, or reboot a device.
- Never place credentials, serial numbers, or personal data in reports or commits.
- Do not delete an apparent duplicate until provenance is understood.

## Inspection Order

1. Record path, byte size, mtime, and SHA-256 for every input used.
2. Identify the format from magic and headers, not only the filename.
3. Compare the file with `MT6768_Android_scatter.txt`, GPT, fstab, and fastboot evidence.
4. Record partition name, physical offset, declared size, payload size, and slot behavior.
5. Extract only to a generated directory.
6. Re-hash generated files and record the transformation applied.

## Image-Specific Checks

### Boot and vendor_boot

- Read the header version, page size, kernel/ramdisk/second/DTB sizes, and command line.
- Verify whether a vendor_boot image is a standard Android header or a custom filesystem image.
- Never assume compression or ramdisk layout.

### Super

- Dump metadata before extracting logical partitions.
- Record metadata version, slot count, group sizes, extents, and logical partition sizes.
- Use the declared super size and verify free space before extraction.

### DTBO

- Inspect the DTBO table and each appended DTB independently.
- Record compatible strings, model data, and panel or hardware identifiers.
- Do not infer a hardware value from a similar device.

### Vendor and ODM

- Identify HALs, firmware, permissions, VINTF fragments, and hardware resources.
- Distinguish copied configuration from a complete filesystem extraction.

## Evidence Ledger Entry

```text
Finding:
Source path:
Command or offset:
Observed value:
Status: VERIFIED | INFERRED | UNKNOWN | BLOCKED
Cross-checks:
Impact:
```

## Completion Criteria

An investigation is complete only when each claim has a source and each missing input is explicitly listed. A successful extraction is not proof that the image boots.
