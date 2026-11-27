# DTBO and Embedded Device Tree Forensics

TASK 07. Forensic analysis of `stock_firmware/dtbo.img` and every device tree
blob found in the X663 stock package, with a comparison against live-device
evidence.

Status: COMPLETE for static analysis. Physical verification: UNVERIFIED.

All work was read-only against `stock_firmware/`. No DTB was rebuilt, no
overlay was modified, and `dtbo.img` was not altered.

---

## 0. Status summary

| Item | Result | Class |
|---|---|---|
| DTBO container parsed | 1 header, 1 entry, entry id 0 / rev 0 | VERIFIED |
| Base DTB located | boot.img entry 0 and lk.img FDT, byte-identical | VERIFIED |
| Base DTB identity | `MT6768` / `mediatek,MT6768` | VERIFIED |
| Overlay relationship | 57 fragments, all `target = <0xffffffff>` resolved through `__fixups__` | VERIFIED |
| Overlay applied on the live unit | accdet and clkbuf values match dmesg exactly | VERIFIED |
| Panel name | dtbo says `hx83112b…`, live dmesg says `ili7835a…` | VERIFIED difference |
| Reason for panel difference | LK overwrites the videolfb LCM name | INFERRED |
| Memory size | base DTB 998 MiB, live DRAM ~4 GiB | VERIFIED difference |
| Reason for memory difference | LK patches the memory node | INFERRED |
| Recovery-relevant fragments identified | 22 of 57 | VERIFIED (mapping), INFERRED (relevance) |
| Physical boot test | not performed | UNVERIFIED |

---

## 1. Scope and constraints

In scope:

- `stock_firmware/dtbo.img`
- the DTB section of `stock_firmware/boot.img`
- the FDT embedded in `stock_firmware/lk.img`
- a full magic scan of every other file in `stock_firmware/`
- live-device evidence already captured under `x663_stock_dump/`

Out of scope by instruction:

- building or repacking a DTB
- modifying `dtbo.img` or any stock image
- assuming that every overlay entry belongs to this device
- committing extracted binaries

`firmware_extracted/` is excluded by `.gitignore` except `00_inventory/`, so
only this report is committed for TASK 07.

---

## 2. Sources and integrity

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `stock_firmware/dtbo.img` | 8,388,608 | `e43cf1596a94446da3e89f61f779a354b3eee9b53f18e414c897b022200cb20a` |
| `stock_firmware/boot.img` | 33,554,432 | `a4d6e3b7393304c7886ff12c29db63bf76e6198827c8c9933876454d973dc150` |
| `stock_firmware/lk.img` | 1,169,168 | `847d9a60d6925300e3254b4dc18d80f7ba966c9186d16535f15d93ad7defe10a` |

The scatter file declares both DTBO slots as 8 MiB:

```
dtbo_a  0x800000
dtbo_b  0x800000   (is_download: false)
```

`dtbo.img` is exactly 8 MiB, which matches the `dtbo_a` partition size. The
live unit is on slot A (`ro.boot.slot=a`, `ro.boot.slot_suffix=_a`).

Live partition mapping from `x663_stock_dump/block_by_name.txt`:

```
dtbo_a -> /dev/block/mmcblk0p30
dtbo_b -> /dev/block/mmcblk0p43
```

The content actually flashed to `mmcblk0p30` on the live unit could not be read
from the dump, so identity between `stock_firmware/dtbo.img` and the flashed
partition is UNKNOWN. All comparisons below use the static image plus the
runtime behaviour that the image predicts.

---

## 3. Complete DTB inventory

Every file in `stock_firmware/` was scanned for the FDT magic `d0 0d fe ed`
and the DTBO magic `d7 b7 ab 1e`. Files above 64 MiB (`super.img`,
`userdata.img`) were streamed in 8 MiB chunks with an 8-byte overlap.

| Location | Offset | Size | Type | SHA-256 |
|---|---|---|---|---|
| `boot.img` DTB section | 27,062,272 | 119,464 (DTBO table) | base DTB table, header v2 | entry hash below |
| `boot.img` entry 0 | +64 | 119,400 | base DTB | `5dbaf472e07ee93c527404a4c5d8964f17a2f639d196ccf81eb7729f007d2d2c` |
| `lk.img` FDT | 1,046,000 | 119,400 | base DTB | `5dbaf472e07ee93c527404a4c5d8964f17a2f639d196ccf81eb7729f007d2d2c` |
| `dtbo.img` table | 0 | 45,708 | overlay DTB table | `8fa251f5a5f2fd49173dfa2df252783aaa68ddd8cfdf352ee46362882b41c4b6` |
| `dtbo.img` entry 0 | +64 | 45,644 | overlay DTB | `3db7006f2efca61db44bbfb6cff29a46a8eab3604cb4fda1e7f2cb4adc00bf2a` |
| `super.img` | 3,864,175,508 | — | false positive | rejected |
| `userdata.img` | — | — | none | — |

The `super.img` hit has the FDT magic but fails header validation: it reports
`totalsize = 140,003,813`, `version = 137,984,605`, and
`off_dt_struct = 1,459,889,682`, all outside valid ranges. It is a coincidental
byte pattern, not a DTB.

The base DTB is byte-identical in `boot.img` and `lk.img`. This is expected on
MediaTek: the same DTB is compiled into LK and into the kernel image, and LK
passes its copy to the kernel.

Metadata written by this task:

```
firmware_extracted/02_dtbo/metadata/dtb_inventory.txt
firmware_extracted/02_dtbo/metadata/boot_dtb_layout.json
firmware_extracted/02_dtbo/metadata/sha256sums.txt
```

---

## 4. DTBO container format

### 4.1 Header

Parsed with the AOSP `mkdtboimg.py dump` and cross-checked by a manual
`struct.unpack` of the first 32 bytes.

```
dt_table_header:
               magic = d7b7ab1e
          total_size = 45708
         header_size = 32
       dt_entry_size = 32
      dt_entry_count = 1
   dt_entries_offset = 32
           page_size = 2048
             version = 0
```

The magic `0xd7b7ab1e` is the standard Android DTBO table magic. `version = 0`
means the table has no version-specific extension fields.

### 4.2 Entry table

```
dt_table_entry[0]:
             dt_size = 45644
           dt_offset = 64
                  id = 00000000
                 rev = 00000000
           custom[0] = 00000000
           custom[1] = 00000000
           custom[2] = 00000000
           custom[3] = 00000000
```

There is exactly one entry.

- `id = 0` matches `ro.boot.dtbo_idx = 0` and `ro.boot.dtb_idx = 0`.
- `rev = 0` and all four `custom` words are zero. This image carries no board
  revision or hardware-variant discriminator. The bootloader therefore cannot
  select between overlays; it applies entry 0 unconditionally.
- `dt_offset = 64` is the first byte after the header and the single entry,
  which is the minimum legal offset.

The entry begins with the FDT magic `d00dfeed` and decompiles cleanly with
`dtc` (exit 0, no errors).

### 4.3 Image layout

| Range | Size | Content |
|---|---|---|
| `[0, 45,708)` | 45,708 | DTBO table (header + entry + overlay DTB) |
| `[45,708, 49,472)` | 3,764 | MediaTek certificate block |
| `[49,472, 53,248)` | 3,776 | zero padding |
| `[53,248, 53,888)` | 640 | embedded vbmeta |
| `[53,888, 8,388,544)` | 8,334,656 | zero padding |
| `[8,388,544, 8,388,608)` | 64 | AVB footer |

### 4.4 MediaTek certificate block

`firmware_extracted/02_dtbo/avb/mtk_cert_block.bin`, 3,764 bytes, SHA-256
`8f3ba5d71e8cbd5f8c185ebd9b2de9bec58e06dfe9df1e0f668992e148228945`.

- MediaTek certificate container magic `0x58881688`.
- Tags `cert1` and `cert2`.
- X.509 subjects `Some-State` and `Mediatek`.
- Validity 2015-06-04 to 2035-06-04.

This is the MediaTek image authentication container used by the bootloader.
It is not part of the DTBO table and is not interpreted by the kernel.

### 4.5 AVB footer and embedded vbmeta

`avbtool info_image --image stock_firmware/dtbo.img`:

```
Footer version:           1.0
Image size:               8388608 bytes
Original image size:      49472 bytes
VBMeta offset:            53248
VBMeta size:              640 bytes
Algorithm:                NONE
Descriptors:
    Hash descriptor:
      Image Size:            49472 bytes
      Hash Algorithm:        sha256
      Partition Name:        dtbo
      Salt:                  e0fe61ffcfaae7a1ddbd01245139a88a65b87a2d25e8fb4a9e44646bc66b228b
      Digest:                b69206ecc97ad3b077cc4bdf8bc16865436c9e161540ca0c338e45b8742bdd59
    Prop: com.android.build.dtbo.fingerprint ->
          Infinix/X663-GL/Infinix-X663:12/SP1A.210812.016/230916V454:user/release-keys
```

Key points:

- `Original image size = 49,472` is the table plus the MediaTek certificate
  block, not the 45,708-byte table alone. The hash descriptor covers exactly
  that range.
- Recomputed `sha256(salt || dtbo[0:49472])` equals the descriptor digest, so
  the covered range is intact.
- `Algorithm: NONE` means the embedded vbmeta is not signed. Integrity on this
  image comes from the MediaTek certificate and the outer `vbmeta.img`, not
  from this footer.
- The build fingerprint is `230916V454`, matching the boot and vendor images,
  while the installed system build in the dump is `V670`. The DTBO image is
  therefore from the same V454 build as boot/vendor.

`firmware_extracted/02_dtbo/metadata/vbmeta_info.txt` holds the top-level
`vbmeta.img` descriptor set for cross-reference.

---

## 5. Base device tree

### 5.1 Provenance

Two independent copies were extracted:

- `boot.img` DTB section at 27,062,272. The offset is derived from the boot
  header v2 (`page_size`, `kernel_size`, `ramdisk_size`, `second_size`), and
  the section is itself a DTBO table with one entry.
- `lk.img` FDT at 1,046,000, located by scanning for `d00dfeed` and reading the
  declared `totalsize` (119,400).

Both copies hash to `5dbaf472…2d2c`. The LK copy is followed by 3,768 bytes of
non-zero data; it is not part of the FDT and was not extracted.

Decompiled with `dtc 1.7.0`, 4,990 lines, 255 symbols.

### 5.2 Identity

```
model      = "MT6768"
compatible = "mediatek,MT6768"
#address-cells = <2>
#size-cells    = <2>
```

There is no `infinix`, `x663`, `transsion`, or `h6915` string in the base DTB.
Board identity at the SoC level is `MT6768`; the product identity lives in the
overlay (`tran_*` nodes) and in the boot image properties, not in the base DTB.

### 5.3 CPU

Eight CPU nodes:

| Node | reg | compatible | capacity-dmips-mhz | clock-frequency |
|---|---|---|---|---|
| `cpu@000` | 0x0 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@001` | 0x1 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@002` | 0x2 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@003` | 0x3 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@100` | 0x400 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@101` | 0x500 | `arm,cortex-a55` | 0x1ef | 1,701,000,000 |
| `cpu@102` | 0x600 | `arm,cortex-a75` | 0x400 | 2,171,000,000 |
| `cpu@103` | 0x700 | `arm,cortex-a75` | 0x400 | 2,171,000,000 |

`cpu-map` groups them as `cluster0` = core0..core5 (six A55) and `cluster1` =
core0..core1 (two A75), with a `doe` node per cluster. `enable-method = "psci"`
on every CPU.

Two OPP tables:

- `opp_table0` (A55): 16 OPPs from 500 MHz to 1,700 MHz.
- `opp_table1` (A75): 16 OPPs from 850 MHz to 2,000 MHz.

Live match: `x663_stock_dump/proc_cpuinfo.txt` reports 8 processors, CPU part
`0xd05` on CPUs 0-5 and `0xd0a` on CPUs 6-7. `0xd05` is Cortex-A55, `0xd0a` is
Cortex-A75. VERIFIED match.

### 5.4 Memory and reserved memory

Base `memory` node:

```
memory {
    device_type = "memory";
    reg = <0x00 0x40000000 0x00 0x3e605000>;
};
```

That is 1,046,499,328 bytes (~998 MiB), which is not the physical DRAM of this
unit. Live dmesg:

```
[BLOCK_TAG] DRAM: 0x0000000040000000 - 0x000000013fff6000, size: 0xffff6000
```

and `proc_meminfo.txt` reports `MemTotal: 3,853,760 kB` (~3.67 GiB). The base
DTB memory node is a build placeholder; LK patches the real map before boot.
INFERRED (the runtime map is observed, the patching step itself is not).

Base reserved-memory regions:

| Node | Size | Notes |
|---|---|---|
| `ssmr-reserved-cma_memory` | 0x10000000 (256 MiB) | shared-dma-pool, reusable, at 0xc0000000 |
| `reserve-memory-sspm_share` | 0x510000 | no-map |
| `reserve-memory-scp_share` | 0x300000 | no-map, overlay raises to 0xd00000 |
| `ion-carveout-heap` | 0x9000 | no-map |
| `consys-reserve-memory` | 0x400000 | no-map |
| `wifi-reserve-memory` | 0x300000 | shared-dma-pool, no-map |

### 5.5 Display

- `mtkfb@0` — `compatible = "mediatek,mtkfb"`, minimal node.
- `dispsys` — display clock tree (`MMSYS_*`, `TOP_MUX_DISP_PWM`, etc.).
- `dsi_te` — `compatible = "mediatek, dsi_te-eint"`, `status = "disabled"` in
  the base DTB. The overlay enables it.
- The base DTB has no LCM driver node and no panel timing node. Panel selection
  is passed through `chosen` by LK, not by a base-DTB panel node.

### 5.6 Touchscreen

Base `/touch`:

```
touch {
    compatible = "goodix,touch";
    phandle = <0xf6>;
};
```

The base DTB names a Goodix controller and carries no resolution, no interrupt,
and no pinctrl. Everything that makes touch usable is added by the overlay.
Live dmesg shows the MediaTek TPD framework plus the FocalTech FTS driver, not
a Goodix driver.

### 5.7 Storage

| Node | compatible | reg | Bus | Notes |
|---|---|---|---|---|
| `mmc@11230000` | `mediatek,mt6768-mmc` | 0x11230000 | eMMC | `bus-width = 8`, `max-frequency = 200 MHz`, `mmc-hs400-1_8v`, `hs400-ds-delay = 0x12814` |
| `mmc@11240000` | `mediatek,mt6768-mmc` | 0x11240000 | SD | `bus-width = 4`, `cd-gpios = <&pio 4 0>` |

Interrupts are `<0 0x64 8>` for eMMC and `<0 0x65 8>` for SD. There is no UFS
node.

Live match: `mtk-msdc bootdevice` becomes `mmc0` with `CQHCI version 5.10`, and
`mmc1` is the external card. VERIFIED match.

### 5.8 USB

```
usb0@11200000 {
    compatible = "mediatek,mt6768-usb20";
    reg = <0 0x11200000 0 0x10000  0 0x11cc0000 0 0x10000>;
    interrupts = <0 0x61 8>;
    phys = <&u3phy 3>;
    dr_mode = "otg";
};
```

`u3phy` is `mediatek,generic-tphy-v1` at 0x11cc0000. Live dmesg:

```
musb-hdrc: version 6.0, ?dma?, otg (peripheral+host)
musb_probe mac=..., phy=..., irq=88
get dr_mode: 3
```

IRQ 88 = 0x58, which is the GIC SPI for this controller after the standard
32-interrupt offset. VERIFIED match on driver, mode, and controller model.

### 5.9 I2C

Nine controllers, all `mediatek,i2c`:

| Node | Base | Extra register window | Interrupt |
|---|---|---|---|
| `i2c0@11007000` | 0x11007000 | 0x11000080 / 0x80 | `<0 0x69 8>` |
| `i2c1@11008000` | 0x11008000 | 0x11000100 / 0x80 | — |
| `i2c2@11009000` | 0x11009000 | 0x11000180 / 0x180 | — |
| `i2c3@1100f000` | 0x1100f000 | 0x11000300 / 0x100 | — |
| `i2c4@11011000` | 0x11011000 | 0x11000400 / 0x180 | — |
| `i2c5@11016000` | 0x11016000 | 0x11000580 / 0x80 | — |
| `i2c6@1100d000` | 0x1100d000 | 0x11000600 / 0x80 | — |
| `i2c7@11004000` | 0x11004000 | 0x11000680 / 0x180 | — |
| `i2c8@11005000` | 0x11005000 | — | — |

Live dmesg shows `mt-i2c 11007000.i2c0` and the other buses registering at the
same addresses. VERIFIED match.

### 5.10 SPI

`spi0@1100a000` (`mediatek,spi`). The base node has no children. The overlay
adds the fingerprint device on `spi0`. Live dmesg shows
`mtk-spi 1100a000.spi0` and `tran_fp spi0.0`. VERIFIED match.

### 5.11 Regulators

`pwrap@1000d000` / `mt6358-pmic` / `mt6358regulator`, compatible
`mediatek,mt6358-regulator`. The base DTB declares 48 `regulator-name` values:
9 bucks (`vdram1`, `vcore`, `vpa`, `vproc11`, `vproc12`, `vgpu`, `vs2`,
`vmodem`, `vs1`) and 39 LDOs.

Recovery-relevant regulator from the base DTB:

```
ldo_vldo28 {
    regulator-name = "vldo28";
    regulator-min-microvolt = <0x2ab980>;   /* 2,800,000 uV */
    regulator-max-microvolt = <0x2dc6c0>;   /* 3,000,000 uV */
    regulator-enable-ramp-delay = <0x10e>;
    phandle = <0x70>;
};
```

`vldo28` is the supply referenced by `fragment@49` (`vtouch-supply`), so it is
part of the touch power path in recovery.

Other base LDO values used by the overlay:

| LDO | min | max |
|---|---|---|
| `ldo_vcamio` | 1,800,000 | 1,800,000 |
| `ldo_vcamd` | 900,000 | — |
| `ldo_vcama1` | — | — |
| `ldo_vcama2` | — | — |
| `ldo_vsim1` | — | — |
| `ldo_vsim2` | — | — |

Live dmesg shows the mt6358 regulator and thermal drivers probing normally, and
the touch driver linking to a regulator (`regulator.39`). VERIFIED that the
PMIC model matches; the exact regulator index behind `regulator.39` is not
printed and is UNKNOWN.

### 5.12 GPIO and pinctrl

- `gpio@10005000` — `compatible = "mediatek,gpio", "syscon"`, reg
  `<0 0x10005000 0 0x1000>`. This is the syscon used by the pin controller.
- `pinctrl` — `compatible = "mediatek,mt6768-pinctrl"`, `gpio-controller`,
  `interrupt-controller`, `#gpio-cells = <2>`, `#interrupt-cells = <4>`,
  `gpio-ranges = <&pio 0 0 0xba>`. That is 186 GPIO lines, matching the MT6768
  pin count.
- EINT interrupts are routed through `interrupts = <0 0xba 4>`.

### 5.13 Interrupt controllers

- `interrupt-controller` — `arm,gic-v3`, `#interrupt-cells = <3>`,
  reg `<0 0xc000000 0 0x40000  0 0xc040000 0 0x200000  0 0xc53a650 0 0x50>`.
- `intpol-controller@0` — `mediatek,mt6577-sysirq` at 0xc53a650.
- `gic500@0c000000` and `gic_cpu@0c400000` — MediaTek GIC power nodes.

### 5.14 Keypad and recovery mode

```
kp@10010000 {
    compatible = "mediatek,kp";
    reg = <0 0x10010000 0 0x1000>;
    interrupts = <0 0x49 2>;
    clocks = <&clk26m>;
    clock-names = "kpd";
    mediatek,boot_mode = <1>;
};
```

`0x49 = 73`, so the keypad uses GIC SPI 73-32 = 41. Live dmesg reports
`mtk-kpd` on `10010000.kp` with IRQ 29, which is the Linux virtual IRQ, not the
GIC SPI; the controller address and driver match. VERIFIED match.

Recovery mode is also encoded in the top reset controller:

```
reboot-mode {
    compatible = "syscon-reboot-mode";
    offset = <0x24>;
    mask = <0x0f>;
    mode-charger  = <0x01>;
    mode-recovery = <0x02>;
    mode-bootloader = <0x03>;
    mode-dm-verity-dev-corrupt = <0x04>;
    mode-kpoc = <0x05>;
    mode-ddr-reserve = <0x06>;
    mode-meta = <0x07>;
    mode-rpmbpk = <0x08>;
};
```

This is the standard MediaTek `toprgu` reboot-mode block. Writing `0x02` to
offset `0x24` (mask `0x0f`) selects recovery on the next boot. This is a
confirmed static fact and is directly relevant to any recovery-entry design.

---

## 6. Overlay device tree

### 6.1 Structure

- 57 fragments, `fragment@0` through `fragment@56`.
- Every fragment has `target = <0xffffffff>` and a single `__overlay__` child.
- All 57 targets are resolved through `__fixups__` against the base DTB
  `__symbols__`. There are 43 fixup properties and 41 distinct target symbols.
- The overlay has no `model`, no `compatible`, and no `__symbols__` of its own
  that matters to the target selection. It is a pure overlay and cannot be
  booted on its own.
- It also contains a `__local_fixups__` section for internal phandle
  references (pinctrl states, supplies).

Because the overlay carries no `id`/`rev`/`custom` discriminator at the DTBO
level and no product-compatible at the FDT level, the bootloader cannot reject
it for a mismatched board variant. It is applied unconditionally to entry 0 of
the base DTB.

### 6.2 Fragment map

The full map is in `firmware_extracted/02_dtbo/metadata/fragment_map.txt` and
`fragment_map.json`. Per-fragment DTS text is in
`firmware_extracted/02_dtbo/metadata/fragments/fragment_NN.txt`.

Target symbols:

```
accdet, auxadc, chosen, consys, dsi_te, extcon_usb, flashlights_aw36515,
flashlights_ocp81375, gpio, gpio_usage_mapping, i2c0..i2c8, irtx_pwm,
kd_camera_hw1, keypad, main_pmic, md1_sim1_hot_plug_eint, md_auxadc,
mt_pmic_vcama1_ldo_reg, mt_pmic_vcama2_ldo_reg, mt_pmic_vcamd_ldo_reg,
mt_pmic_vcamio_ldo_reg, mt_pmic_vldo28_ldo_reg, mt_pmic_vsim1_ldo_reg,
mt_pmic_vsim2_ldo_reg, mtkfb, odm, otg_iddig, pio, pmic_clock_buffer_ctrl,
reserved_memory, smart_pa, spi0, touch
```

### 6.3 Recovery-relevant fragments

The following values are quoted verbatim from
`firmware_extracted/02_dtbo/entries/entry_0.dts`.

#### Display

`fragment@1` (target `/chosen`):

```
atag,videolfb-fb_base_l   = "~`P";
atag,videolfb-fb_base_h   = <0x00>;
atag,videolfb-islcmfound  = <0x01>;
atag,videolfb-islcm_inited= <0x00>;
atag,videolfb-fps         = <0x1770>;      /* 6000 -> 60.00 fps */
atag,videolfb-vramSize    = <0x17e8000>;   /* 25,067,520 bytes */
atag,videolfb-lcmname     = "hx83112b_fhdp_dsi_cmd_auo_rt5081_drv";
```

`fragment@14` (target `/pinctrl`) adds the LCD pin states:

| State | pinmux | Action |
|---|---|---|
| `lcd_bias_vci1_gpio` | `0x9e00` (GPIO 158) | output-high |
| `lcd_bias_vci0_gpio` | `0x9e00` (GPIO 158) | output-low |
| `lcm_rst_out1_gpio` | `0x2d00` (GPIO 45) | output-high |
| `lcm_rst_out0_gpio` | `0x2d00` (GPIO 45) | output-low |
| `lcm_dsi_te` | `0x2c01` (GPIO 44) | TE input |

`fragment@15` (target `/mtkfb@0`) binds those states and sets
`status = "okay"`.

`fragment@38` (target `/dsi_te`) enables the base-disabled TE node:

```
interrupt-parent = <&pio>;
interrupts = <0x2c 0x01 0x2c 0x01>;
status = "okay";
```

`fragment@23` (target `/pmic_clock_buffer_ctrl`) sets
`clkbuf-config = <2 1 1 2 2 2 2>` and `clkbuf-driving-current = <1 1 1 1 1 1 1>`.
The base DTB has `<2 1 1 2 0 0 0>`, so the overlay enables three additional
buffers. Display and camera peripherals need these clocks.

#### Touch

`fragment@18` (target `/touch`):

```
compatible          = "mediatek,touch";
tpd-resolution      = <0x438 0x960>;      /* 1080 x 2400 */
use-tpd-button      = <0x00>;
tpd-key-num         = <0x03>;
tpd-key-local       = <0x8b 0xac 0x9e 0x00>;
tpd-key-dim-local   = <...>;
tpd-max-touch-num   = <0x0a>;             /* 10 */
tpd-filter-enable   = <0x00>;
tpd-filter-pixel-density = <0xa8>;        /* 168 */
pinctrl-names       = "default\0state_eint_as_int\0state_eint_output0\0"
                      "state_eint_output1\0state_rst_output0\0"
                      "state_rst_output1\0state_vdd_disable\0state_vdd_enable";
status              = "okay";
```

`fragment@19` (target `/pinctrl`) defines the matching pin states:

- `eint0default` — default EINT state
- `ctpeint@0` — EINT input on GPIO 1 (`pinmux = <0x100>`), no slew, bias disabled
- `eintoutput0`, `eintoutput1` — GPIO 1 driven low / high
- `rstoutput0`, `rstoutput1` — reset line on GPIO 0 (`pinmux = <0x00>`)
- `vddoff`, `vddon` — touch rail gate on GPIO 153 (`pinmux = <0x9900>`)

`fragment@35` (target `/touch`):

```
interrupt-parent = <&pio>;
interrupts = <0x01 0x02 0x01 0x00>;   /* GPIO 1 */
status = "okay";
```

The live dmesg reports `tpd_gpio_output pin = 0` for the reset line, matching
the `rstoutput` pinmux of 0. VERIFIED match for the reset GPIO; the EINT GPIO 1
binding is VERIFIED from the DTS and consistent with the interrupt cell.

`fragment@49` (target `/touch`):

```
vtouch-supply = <&mt_pmic_vldo28_ldo_reg>;
status = "okay";
```

`fragment@24` (target `/i2c0@11007000`) sets `clock-frequency = <0x61a80>`
(400 kHz), `mediatek,use-open-drain`, and adds:

```
cap_touch@38 {
    compatible = "mediatek,cap_touch";
    reg = <0x38>;
    status = "okay";
};
```

This is the I2C anchor for the MediaTek TPD framework on bus 0 at address 0x38.
The live dmesg confirms the TPD framework and the FTS driver are active but does
not print the I2C address, so the address binding is INFERRED from the standard
MediaTek touch binding plus the overlay content.

#### Keypad and recovery key

`fragment@50` (target `/kp@10010000`):

```
mediatek,kpd-key-debounce   = <0x400>;
mediatek,kpd-sw-pwrkey      = <0x74>;   /* 116 = KEY_POWER */
mediatek,kpd-hw-pwrkey      = <0x08>;
mediatek,kpd-use-extend-type= <0x00>;
mediatek,kpd-hw-map-num     = <0x48>;   /* 72 */
mediatek,kpd-hw-init-map    = <0x73 0x72 0x00 ... 0x00>;  /* 72 cells */
mediatek,kpd-pwrkey-eint-gpio = <0x00>;
mediatek,kpd-pwkey-gpio-din   = <0x00>;
mediatek,kpd-hw-dl-key0     = <0x00>;
mediatek,kpd-hw-dl-key1     = <0x01>;
mediatek,kpd-hw-dl-key2     = <0x08>;
mediatek,kpd-hw-recovery-key= <0x00>;
mediatek,kpd-hw-factory-key = <0x01>;
status                      = "okay";
```

Raw facts:

- The hardware init map has 72 entries; only the first two are non-zero:
  index 0 -> `0x73` (115, `KEY_VOLUMEUP`), index 1 -> `0x72` (114,
  `KEY_VOLUMEDOWN`).
- The recovery key index is 0 and the factory key index is 1.

Interpretation (INFERRED, standard MediaTek kpd binding): the recovery-key and
factory-key properties select indices into the hardware init map, so recovery
corresponds to VOLUME_UP and factory to VOLUME_DOWN. The property values are
verified; the index-to-key mapping is inferred from the binding, not observed.

`fragment@8` and `fragment@9` supply the keypad pin state:

```
kpdgpiodefault {
    pins_cmd_dat {
        pinmux = <0x5d01>;      /* GPIO 0x5d = 93, function 1 */
        bias-pull-up = <0x66>;
        input-enable;
        input-schmitt-enable;
    };
};
```

#### USB and OTG

`fragment@6` (target `/i2c2@11009000`):

```
clock-frequency = <0x61a80>;    /* 400 kHz */
mtk-usb@60 {
    compatible = "mediatek,mtk-usb";
    reg = <0x60>;
    status = "okay";
};
```

`fragment@16` (target `/extcon_usb`):

```
charger = <&mt_charger>;
id-gpios = <&pio 0x29 0>;      /* GPIO 41 */
fake_typec_otg_detect;
io-channels = <&auxadc 4>;
io-channel-names = "AUX_CHG";
```

`fragment@17` (target `/pinctrl`) adds `otg_init`, `otg_low`, `otg_high`
(pinmux `0xb200`, GPIO 178) and `meta_init`, `meta_low`, `meta_high`.

`fragment@37` (target `/otg_iddig`):

```
interrupt-parent = <&pio>;
interrupts = <0x29 0x08 0x29 0x00>;   /* GPIO 41 */
status = "okay";
```

#### Storage

No overlay fragment targets the MMC controllers. Storage is fully described by
the base DTB and is not modified at runtime by the DTBO overlay. This is a
confirmed negative result.

#### I2C and SPI bus configuration

`fragment@24` to `fragment@32` set 400 kHz and open-drain on every I2C bus and
add the devices listed in section 6.4. `fragment@4` adds the fingerprint device
on `spi0`.

#### GPIO

`fragment@33` (target `/gpio`, the `gpio_usage_mapping` node) declares the SIM
and band-detect pin usage. `fragment@34` (target `/gpio@10005000`) writes a
186-entry `gpio_init_default` array that sets the reset state of every pin.
Both are recovery-relevant only indirectly: a wrong initial pin state can hold
a peripheral in reset, but neither is specific to recovery.

#### PMIC interrupts and regulators

`fragment@39` (target `/pwrap@1000d000/mt6358-pmic`):

```
interrupt-parent = <&pio>;
interrupts = <0x90 0x04 0xb4 0x00>;
status = "okay";
```

`fragment@41` to `fragment@47` enable and rename LDOs:

| Fragment | Target LDO | `regulator-name` | `regulator-default-on` |
|---|---|---|---|
| 41 | `ldo_vcama1` | `vcama1` | 1 |
| 42 | `ldo_vcama2` | `vcama2` | 0 |
| 43 | `ldo_vsim1` | `vsim1` | 1 |
| 44 | `ldo_vsim2` | `vsim2` | 1 |
| 45 | `ldo_vcamd` | `vcamd` | 1 |
| 46 | `ldo_vcamio` | `vcamio` | 1 |
| 47 | `ldo_vldo28` | `vldo28` | 1 |

All seven set `status = "okay"`. `vldo28` is the touch supply (`fragment@49`),
so fragment 47 is recovery-relevant. The camera and SIM rails are not.

#### Reserved memory

`fragment@0` (target `/reserved-memory`) resizes the SCP share region:

```
reserve-memory-scp_share {
    compatible = "mediatek,reserve-memory-scp_share";
    no-map;
    size = <0x00 0xd00000>;        /* 13 MiB, base had 3 MiB */
    alignment = <0x00 0x1000000>;
    alloc-ranges = <0x00 0x40000000 0x00 0x50000000>;
};
```

This changes the reserved-memory layout, not the usable memory size in a way
that matters to recovery. It is listed for completeness.

### 6.4 Non-recovery fragments

| Fragment(s) | Target | Content | Why not recovery |
|---|---|---|---|
| 2, 26, 28, 48, 51, 52 | `kd_camera_hw1`, `i2c2`, `i2c4`, `pinctrl` | camera sensors, EEPROMs, AF, MCLK/reset/PDN pins, supplies | camera only |
| 27 | `i2c3` | `nfc@08`, `camera_sub_two@40` | NFC/camera |
| 3 | `odm` | LEDs, vibrator, `tran_audio`, fingerprint, battery/charging | product features |
| 4, 5 | `spi0`, `pinctrl` | fingerprint device and pins | fingerprint |
| 7 | `accdet` | headset detection thresholds | audio accessory |
| 10, 11 | `pinctrl`, `consys` | WiFi/BT/FM pins and status | connectivity |
| 12, 13 | `irtx_pwm`, `pinctrl` | IR LED | IR blaster |
| 20 | `i2c8` | `rfc_ta@1b` Richtek charger | charging |
| 21, 22 | `auxadc`, `md_auxadc` | ADC channels | thermal/charger/modem |
| 25, 29, 31, 32 | `i2c1`, `i2c5`, `i2c7`, `i2c8` | 400 kHz + open-drain only | no recovery device |
| 30 | `i2c6` | `strobe_main@63` | camera flash |
| 36 | `smart_pa` | speaker amplifier interrupt | audio |
| 40 | `md1_sim1_hot_plug_eint` | SIM hot-plug EINT | modem |
| 41, 42, 43, 44, 45, 46 | `mt_pmic_vcama1/vcama2/vsim1/vsim2/vcamd/vcamio` | camera and SIM LDO enable | camera/modem |
| 53, 54, 55, 56 | `pinctrl`, `flashlights_*` | AW36515 and OCP81375 flash drivers | camera flash |

Fragments 25, 29, 31, 32 carry only bus timing and open-drain settings. They
are not "unused"; they configure buses that recovery may touch, but they add no
device and no recovery-specific behaviour.

---

## 7. Live-device comparison

### 7.1 Proof that the overlay is applied

Two independent overlay-only values appear verbatim in the live dmesg.

`fragment@7` (accdet):

```
overlay: accdet-mic-vol=6, accdet-plugout-debounce=1, accdet-mic-mode=1,
         headset-eint-level-pol=8,
         headset-mode-setting=<0x500 0x500 0x01 0x1f0 0x800 0x800 0x20 0x44>,
         headset-three-key-threshold=<0x00 0x50 0xdc 0x190>
dmesg:   accdet mic_vol=6, plugout_deb=1 mic_mode=1 eint_pol=8
         accdet key thresh mid=80, up=220, down=400
         accdet pwm_width=0x500, thresh=0x500, fall=0x1, rise=0x1f0
         deb0=0x800, deb1=0x800, deb3=0x20, deb4=0x44
```

All eight `headset-mode-setting` cells and all three key thresholds agree.
VERIFIED.

`fragment@23` (PMIC clock buffer):

```
overlay: clkbuf-config = <2 1 1 2 2 2 2>
base:    clkbuf-config = <2 1 1 2 0 0 0>
dmesg:   PMIC_CLK_BUF?_STATUS=2 1 1 2 2 2 2
```

The runtime value matches the overlay and differs from the base. VERIFIED.

Together these prove that `dtbo.img` entry 0 is applied to this unit's base DTB,
regardless of the panel-name discrepancy.

### 7.2 Confirmed matches

| Subsystem | Static DTB | Live evidence | Class |
|---|---|---|---|
| CPU count/type | 6x A55 + 2x A75 | 8 CPUs, parts 0xd05 x6, 0xd0a x2 | VERIFIED |
| Display size | 1080x2400 | `dumpsys_display` 1080x2400 | VERIFIED |
| Display refresh | fps `0x1770` (6000) | 60.0 Hz | INFERRED (unit convention) |
| Touch resolution | `0x438 0x960` = 1080x2400 | `TPD_RES_X=1080, TPD_RES_Y=2400` | VERIFIED |
| Touch framework | `mediatek,touch` | `mtk-tpd` probe | VERIFIED |
| Storage | mmc0 eMMC HS400, mmc1 SD | `mmc0` bootdevice, `mmc1` externdevice | VERIFIED |
| USB | mt6768-usb20, otg | `musb-hdrc` v6.0, otg | VERIFIED |
| I2C | 9 buses at listed bases | same bases in dmesg | VERIFIED |
| SPI | `spi0@1100a000` | `mtk-spi 1100a000.spi0` | VERIFIED |
| PMIC | mt6358 | mt6358 regulator/thermal probes | VERIFIED |
| Keypad | `kp@10010000` | `mtk-kpd 10010000.kp` | VERIFIED |
| GIC | arm,gic-v3 | kernel uses GIC-v3 | VERIFIED |
| GPIO count | 186 lines (`0xba`) | MT6768 pin count | VERIFIED |

### 7.3 Confirmed differences

#### Panel name

```
dtbo chosen: atag,videolfb-lcmname = "hx83112b_fhdp_dsi_cmd_auo_rt5081_drv"
dmesg:       disp_helper_option_init lcm_name:ili7835a_fhdp_dsi_cmd_edo_edo_x663
dmesg:       [FTS][Info] lcm_name = ili7835a_fhdp_dsi_cmd_edo_edo_x663
lk.img:      contains the string ili7835a_fhdp_dsi_cmd_edo_edo_x663
```

The static overlay names an AUO panel with an HX83112B touch controller. The
running unit reports an EDO panel with an ILI7835A driver, and the same driver
name is embedded in LK.

Interpretation (INFERRED): LK detects the panel at boot and overwrites the
`atag,videolfb-lcmname` value before passing the device tree to the kernel. The
static overlay value is a build default that does not describe this unit.

This matters for recovery: a recovery image that trusts the DTBO panel name
would select the wrong LCM driver. A recovery build must not hard-code
`hx83112b_...` from this DTBO. The safe source is the runtime LCM name, or the
panel detection that LK already performs.

#### Touch maximum touch count

```
dtbo:  tpd-max-touch-num = <0x0a>   (10)
dmesg: [FTS] tpd max touch num:2
```

The FTS driver reports 2. The DT property is not the value the driver uses on
this unit. Recorded as a difference with no interpretation. If recovery relies
on multi-touch count, it must not read this property.

#### Memory size

```
base DTB: memory = <0 0x40000000 0 0x3e605000>   (998 MiB)
dmesg:    DRAM 0x40000000 - 0x13fff6000, size 0xffff6000   (~4 GiB)
meminfo:  MemTotal 3,853,760 kB
```

The base DTB memory node is a placeholder; LK patches the real map. INFERRED
(runtime map observed, patching not directly observed).

#### `atag,videolfb-fb_base_l`

The static value ``"~`P"`` does not decode to an address inside the observed DRAM
range (which starts at 0x40000000), so it is a placeholder that LK replaces.
INFERRED.

#### Boot/vendor vs system build

`getprop.txt` shows boot and vendor at `V454` while the system build is `V670`.
The DTBO AVB fingerprint is `230916V454`, consistent with boot/vendor. The DTBO
image and the running system are therefore from different OTA levels. This does
not invalidate the hardware analysis, but it means the flashed `dtbo` partition
could differ from `stock_firmware/dtbo.img` if an OTA updated it independently.
UNKNOWN without a live `dtbo` dump.

---

## 8. Confirmed vs inferred vs unknown

### VERIFIED

- DTBO header, entry count, entry size, offsets, id, rev, custom words.
- DTBO image layout and the AVB-covered range.
- AVB hash descriptor recomputation.
- MediaTek certificate block presence and structure.
- Base DTB identity, byte-identical in `boot.img` and `lk.img`.
- CPU topology, OPP tables, memory node, reserved-memory regions.
- Display, touch, storage, USB, I2C, SPI, regulator, GPIO, GIC, keypad nodes.
- 57 overlay fragments and their target symbols.
- All quoted overlay property values.
- Overlay is applied at runtime (accdet and clkbuf proof).
- Panel name difference, touch max-count difference, memory size difference.
- No valid DTB in `super.img` or `userdata.img`.

### INFERRED

- LK overwrites the videolfb LCM name (supported by the LK string and dmesg,
  not directly observed).
- LK patches the memory node.
- The framebuffer base is a placeholder patched by LK.
- `kpd-hw-recovery-key = 0` selects VOLUME_UP and `kpd-hw-factory-key = 1`
  selects VOLUME_DOWN, via the hardware init map.
- `cap_touch@38` on i2c0 is the I2C anchor for the MTK TPD/FTS touch driver.
- `fps = 6000` means 60.00 fps (MTK videolfb unit convention).

### UNKNOWN

- Whether the flashed `dtbo` partition on the live unit is byte-identical to
  `stock_firmware/dtbo.img`.
- Which regulator is `regulator.39` in the touch power path.
- Whether any recovery build already in use consumes these DTBO values.
- The exact panel and touch controller on units other than the dumped one.

### BLOCKED

- Reading `/proc/device-tree` or the raw `dtbo` partition from the dump. The
  dump does not contain either, so runtime device-tree comparison is limited to
  driver log output.

---

## 9. Recovery relevance

### What recovery actually needs from the device tree

1. **Keypad and recovery key** — `fragment@50`, `fragment@8`, `fragment@9`, and
   the base `reboot-mode` block. This is how the user enters recovery.
2. **Display** — `fragment@1`, `fragment@14`, `fragment@15`, `fragment@38`.
   Without these, recovery has no panel, no backlight bias, no reset, and no TE.
3. **Touch** — `fragment@18`, `fragment@19`, `fragment@24`, `fragment@35`,
   `fragment@49`, and `fragment@47` (vldo28 supply). Without these, recovery has
   no usable touch input.
4. **USB** — `fragment@6`, `fragment@16`, `fragment@17`, `fragment@37`. This is
   adb/fastboot and sideload.
5. **Storage** — base `mmc@11230000` only. No overlay fragment. Recovery must
   carry the eMMC controller description from the base DTB.
6. **PMIC and clocks** — `fragment@23`, `fragment@39`, and the base
   `mt6358regulator` tree. Peripherals do not clock or power up without these.
7. **GPIO initial state** — `fragment@34` and `fragment@33`. Wrong defaults can
   hold panel, touch, or USB in reset.
8. **Reserved memory** — `fragment@0`. Only relevant if the recovery kernel
   keeps SCP/SSPM reservations; otherwise harmless.

### What recovery does not need

Camera, NFC, fingerprint, flashlights, IR, WiFi/BT/FM, SIM hot-plug, speaker
amplifier, headset detection, charger type detection, and the ODM LED/vibrator
nodes. These are 35 of the 57 fragments and can be dropped from a
recovery-specific overlay without losing recovery function.

### The critical warning

The DTBO panel name is wrong for this unit. Any recovery device tree derived
from this overlay must not copy `hx83112b_fhdp_dsi_cmd_auo_rt5081_drv`. The
live unit runs `ili7835a_fhdp_dsi_cmd_edo_edo_x663`, and LK is what supplies
that name. Recovery should either inherit the LK-provided value or detect the
panel, not hard-code the DTBO string.

---

## 10. Open questions

1. Is the flashed `dtbo_a` (`mmcblk0p30`) identical to `stock_firmware/dtbo.img`?
   Requires a live partition dump.
2. Does LK really overwrite `atag,videolfb-lcmname`, or does the kernel ignore
   the DTBO value for another reason? Requires LK disassembly or an LK log.
3. Which physical panel and touch IC do other X663 units use? The overlay and
   LK contain multiple panel drivers; the dumped unit is one sample.
4. Does the `V670` system update ship a different `dtbo.img`? The stock package
   is `V454`.

None of these block the static analysis, but each would change a recovery
design decision.

---

## 11. Reproduction

Tools: `dtc 1.7.0`, AOSP `mkdtboimg.py`, AOSP `avbtool`, Python 3 `struct`.

```sh
# DTBO header and entries
python3 tools/aosp/libufdt/mkdtboimg.py dump stock_firmware/dtbo.img

# AVB footer and embedded vbmeta
python3 tools/aosp/avb/avbtool.py info_image --image stock_firmware/dtbo.img

# Extract the table and each entry by its declared dt_offset/dt_size
# (see firmware_extracted/02_dtbo/metadata/dtbo_layout.json)

# Decompile
dtc -I dtb -O dts -o entry_0.dts entry_0.dtb

# Base DTB from boot.img
#   section offset = align(page_size + kernel + ramdisk + second, page_size)
#   = 27062272 for this image; parse the section as a DTBO table

# Base DTB from lk.img
#   scan for d00dfeed at 1046000; totalsize = 119400

# Integrity
sha256sum stock_firmware/dtbo.img stock_firmware/boot.img stock_firmware/lk.img
```

All outputs are under `firmware_extracted/02_dtbo/`, which is gitignored except
for the inventory directory. Only this report is committed.

---

## 12. Verification status

| Gate | Result |
|---|---|
| Static DTBO parse | PASS |
| Base DTB extraction and decompilation | PASS |
| Overlay decompilation | PASS |
| Fragment resolution (57/57) | PASS |
| AVB digest recomputation | PASS |
| Live comparison (accdet, clkbuf, touch resolution, storage, USB) | PASS |
| Panel-name reconciliation | BLOCKED (needs LK trace) |
| Flashed-partition identity | BLOCKED (needs live dump) |
| Recovery build using these values | NOT STARTED |
| Physical boot of a recovery image | UNVERIFIED |
