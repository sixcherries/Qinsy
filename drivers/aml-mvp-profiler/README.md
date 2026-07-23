# AML Oceanographic MVP Profiler — Qinsy 9.9 Input Driver

A generic input driver for QPS **Qinsy 9.9** that decodes the real-time fish data
telegram from an **AML Oceanographic MVP** (Moving Vessel Profiler) system —
MVP30 / MVP100 / MVP200 / MVP300 (X-series).

Decoded systems (observations):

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
fields separated by spaces, terminated by `<CR><LF>`:

```
<depth> <sound_velocity> <salinity> <temperature><CR><LF>
```

Example:

```
24.712 1481.552 31.245 7.201
```

* Leading/repeated spaces between fields are tolerated.
* No header characters, no checksum, no embedded time tag — observations are
  time-stamped by Qinsy on receipt.
* Update rate: typically 10–25 Hz from the MVP fish.

### Configuring the MVP to output this order

X-series (X2) instruments let you choose which parameters are displayed in a
scan and in which order. Configure the fish/controller so the real-time scan
outputs **pressure/depth, sound velocity, salinity, temperature — in that
order** (`DISPLAY SCAN` shows the current selection; use the `SET SCAN` /
display options in the MVP Controller software to adjust). If your system
outputs a different order or extra columns, edit the field numbers in the
driver definition accordingly (Section 4).

---

## 2. Installation

1. Copy `Generic - AML MVP Profiler.xml` to the Qinsy **user driver
   definitions** folder on the acquisition PC:

   ```
   C:\Users\Public\Documents\QPS\Qinsy\Drivers\Definitions\Input
   ```

2. Restart Database Setup. The driver appears in the driver list as
   **“Generic - AML MVP Profiler”**.

QPS does not publish a formal schema for driver definition files, so if your
specific 9.9 build refuses to load the file, recreate it in the
**I/O Driver Editor** in two minutes using the tables in Section 4 — the XML
maps field-for-field onto the editor wizard.

---

## 3. Database Setup

1. In **Database Setup**, add a new system:
   * **Type:** `Underwater Sensor` (use `Miscellaneous System` if your template
     prefers generic observations)
   * **Driver:** `Generic - AML MVP Profiler`
2. **I/O parameters** — match the MVP controller output:
   * Serial: `9600` baud (or as configured on the MVP deck unit), `8` data
     bits, parity `None`, `1` stop bit, no flow control, **or**
   * Network: `UDP`, listen port `4001` (or the port the MVP Controller
     transmits to)
3. Locate the sensor at the towfish node (or the vessel node if you only need
   scalar monitoring).
4. The four observations (`MVP Depth`, `MVP Sound Velocity`, `MVP Salinity`,
   `MVP Temperature`) become available in the template. Add them to an
   **Observation Display** online for real-time QC, and set alerts (e.g. SV
   outside 1350–1650 m/s) as required.

---

## 4. I/O Driver Editor values (manual recreation / editing)

Open **Console → Tools → I/O Driver Editor**, create a new input driver, and
enter:

**General**

| Field        | Value                                                        |
|--------------|--------------------------------------------------------------|
| Name         | `AML MVP Profiler`                                           |
| Description  | AML MVP real-time fish data: Depth, SV, Salinity, Temp       |
| Interface    | Serial / UDP                                                 |
| System type  | Underwater Sensor (or Miscellaneous)                         |

**Decoding parameters**

| Field                  | Value            |
|------------------------|------------------|
| Start characters       | *(none)*         |
| Termination character  | `LF`             |
| Separation character   | `SPACE`          |
| Minimum length         | `7`              |
| Maximum length         | `128`            |
| Checksum               | None             |
| Time tag               | None (time of receipt) |

**Observations** (encoding `ASCII` for all)

| Name               | Type           | Field | Factor | Min    | Max    |
|--------------------|----------------|-------|--------|--------|--------|
| MVP Depth          | Depth          | 1     | 1.0    | 0.0    | 1000.0 |
| MVP Sound Velocity | Sound Velocity | 2     | 1.0    | 1350.0 | 1650.0 |
| MVP Salinity       | Salinity       | 3     | 1.0    | 0.0    | 50.0   |
| MVP Temperature    | Temperature    | 4     | 1.0    | −5.0   | 45.0   |

Notes:

* If the MVP outputs **pressure in dbar** and you want strict metres, set the
  depth *multiplication factor* to `0.99` (shallow-water approximation) or
  keep `1.0` (dbar ≈ m) — survey-standard practice for QC monitoring.
* If your telegram is comma-separated, change the separation character to `,`.
* If the scan contains extra leading columns (e.g. date/time), shift the field
  numbers accordingly.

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
├── Generic - AML MVP Profiler.xml   # driver definition (install this)
├── README.md                        # this file
└── test/
    └── mvp_simulator.py             # telegram simulator for bench testing
```
