# AML Oceanographic MVP Profiler — Qinsy 9.9 Input Driver

A **Generic Serial Input** driver definition (`*.ini`, decoded by Qinsy's
`DrvInputSerial.exe`) for QPS **Qinsy 9.9** that decodes the real-time fish
data telegram from an **AML Oceanographic MVP** (Moving Vessel Profiler)
system — MVP30 / MVP100 / MVP200 / MVP300 (X-series).

Decoded systems (observations), interfaced as **Underwater Sensor**
(Qinsy system type 31):

| # | Observation        | Unit | Valid range     |
|---|--------------------|------|-----------------|
| 1 | MVP Depth          | m    | 0 – 1000        |
| 2 | MVP Sound Velocity | m/s  | 1350 – 1650     |
| 3 | MVP Salinity       | PSU  | 0 – 50          |
| 4 | MVP Temperature    | °C   | −5 – 45         |

> **Scope note:** this driver provides *real-time monitoring/QC* of the four fish
> channels while profiling (Observation Displays, alerts, logging in the .db).
> Applying a completed cast as a **sound velocity profile** for refraction
> correction remains a separate step (MVP Controller export → Qinsy Velocity
> Profile Editor / Sound Speed Manager transmission).

---

## 1. Telegram format

The driver expects the MVP fish scan as a plain ASCII line, one scan per line,
fields separated by spaces (decimal ASCII 32), terminated by `<LF>`
(decimal ASCII 10; a preceding `<CR>` is ignored):

```
<depth> <sound_velocity> <salinity> <temperature><CR><LF>
```

Example:

```
24.712 1481.552 31.245 7.201
```

* No header characters, no checksum, no embedded time tag — observations are
  time-stamped by Qinsy on receipt.
* Update rate: typically 10–25 Hz from the MVP fish.

### Configuring the MVP to output this order

X-series (X2) instruments let you choose which parameters are output in a
scan and in which order. Configure the fish/controller so the real-time scan
outputs **pressure/depth, sound velocity, salinity, temperature — in that
order** (`DISPLAY SCAN` shows the current selection; use the `SET SCAN` /
display options in the MVP Controller software to adjust). If your system
outputs a different order or extra columns, edit `Position=` in the
`[Item N]` sections accordingly.

---

## 2. Installation

1. Copy `Generic - AML MVP Profiler.ini` to the Qinsy **user driver
   definitions** folder on the acquisition PC:

   ```
   C:\Users\Public\Documents\QPS\Qinsy\Drivers\Definitions\Input
   ```

   (QPS-shipped definitions live in `<Qinsy install folder>\Drivers\Definitions\Input`;
   user files belong in the Public Documents path above.)

2. Open the file once in the **I/O Driver Editor** (Console → Tools →
   I/O Driver Editor) and re-save it. The editor validates the definition and
   regenerates the auto-managed keys (`Record`, `Field`, `Slotnumber`,
   `Revision`/`Version`) for your exact Qinsy build.

3. Restart Database Setup. The driver appears in the driver list as
   **"Generic - AML MVP Profiler"** under system type *Underwater Sensor*.

---

## 3. Database Setup

1. In **Database Setup**, add a new system:
   * **Type:** `Underwater Sensor` (change `Type=31` to `Type=23` in the ini
     if you prefer a `Miscellaneous System` with generic observations)
   * **Driver:** `Generic - AML MVP Profiler`
2. **I/O parameters** — match the MVP controller output (port settings are
   always chosen in Database Setup, not in the ini):
   * Serial: `9600` baud (or as configured on the MVP deck unit), `8` data
     bits, parity `None`, `1` stop bit, no flow control, **or**
   * Network: `UDP`, listen port matching the MVP Controller transmit port
     (the generic driver supports UDP as well as serial)
3. Locate the sensor at the towfish node (or the vessel node if you only need
   scalar monitoring).
4. The four observations (`MVP Depth`, `MVP Sound Velocity`, `MVP Salinity`,
   `MVP Temperature`) become available in the template. Add them to an
   **Observation Display** online for real-time QC, and set alerts (e.g. SV
   outside 1350–1650 m/s) as required.

Multiple generic definitions may be attached to a single COM/UDP port, so
this driver can coexist with other generic drivers decoding the same line.

---

## 4. INI file reference

The file follows the QPS *Generic Serial Input* layout
(sections `[General]`, `[String]`, `[Checksum]`, `[Time tag]`, `[Item N]`):

**`[General]`**

| Key         | Value                 | Meaning                                    |
|-------------|-----------------------|--------------------------------------------|
| Description | `AML MVP Profiler`    | Driver name as displayed in Database Setup |
| Name        | `AmlMvpProfiler`      | Internal name (no spaces)                  |
| Type        | `31`                  | Underwater Sensor (23 = Miscellaneous)     |
| Executable  | `DrvInputSerial.exe`  | Generic serial input decoder               |
| Slots       | `4`                   | Observation slot count                     |

**`[String]`**

| Key             | Value | Meaning                        |
|-----------------|-------|--------------------------------|
| StartChars      | *(empty)* | No fixed telegram header   |
| TerminationChar | `10`  | LF (decimal ASCII)             |
| SeparationChar  | `32`  | Space (decimal ASCII)          |
| MinimumLength   | `7`   | Reject shorter updates         |
| MaximumLength   | `128` | Reject longer updates          |
| NumberOfItems   | `4`   | Fields decoded from the string |

**`[Item 1..4]`** — one section per observation:

| Key      | Item 1 | Item 2 | Item 3 | Item 4 |
|----------|--------|--------|--------|--------|
| Position | 1      | 2      | 3      | 4      |
| Factor   | 1.0    | 1.0    | 1.0    | 1.0    |
| Min      | 0.0    | 1350.0 | 0.0    | −5.0   |
| Max      | 1000.0 | 1650.0 | 50.0   | 45.0   |
| Obsname  | MVP Depth | MVP Sound Velocity | MVP Salinity | MVP Temperature |

Notes:

* `Record`, `Field` and `Slotnumber` are IPC bookkeeping values that the
  I/O Driver Editor generates automatically — hence the "open once and
  re-save" step in Section 2.
* If the MVP outputs **pressure in dbar** and you want strict metres, set
  `Factor=0.99` on Item 1 (shallow-water approximation); `1.0` (dbar ≈ m) is
  standard practice for QC monitoring.
* If your telegram is comma-separated, set `SeparationChar=44`.
* If the scan contains extra leading columns (e.g. date/time), shift the
  `Position=` values accordingly.

---

## 5. Bench testing

`test/mvp_simulator.py` generates a realistic profiling cycle (fish descending
and recovering, with depth-dependent SV/temperature/salinity) and transmits it
over UDP or a serial port:

```bash
# UDP to the Qinsy PC, 10 Hz
python3 test/mvp_simulator.py --udp 192.168.1.50:4001 --rate 10

# Local serial port
python3 test/mvp_simulator.py --serial /dev/ttyUSB0 --baud 9600

# Print to stdout only
python3 test/mvp_simulator.py --stdout
```

Bring the Qinsy database online and verify all four observations update in an
Observation Display and that out-of-range values are rejected.

---

## 6. Files

```
drivers/aml-mvp-profiler/
├── Generic - AML MVP Profiler.ini   # driver definition (install this)
├── README.md                        # this file
└── test/
    └── mvp_simulator.py             # telegram simulator for bench testing
```
