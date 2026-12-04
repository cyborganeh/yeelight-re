# Yeelight-re

A 100% local, fully offline reverse-engineering and control toolkit for the **Yeelight Smart LED Bulb (Color) Generation 2 — model `YLDP06YL`** (known in the smart-home ecosystem as `color2`).

This tool never logs in to a Yeelight, Mi Home, or any other cloud account. All communication stays directly on your LAN: SSDP discovery over UDP `1982`, JSON-RPC control over TCP `55443`, and the emergency miIO protocol over UDP `54321`.

> [!NOTE]
> **Key characteristics:**
> - **Zero dependencies**: Uses only the Python standard library (Python 3.9+). Even the AES-128-CBC module is implemented in pure Python, without `cryptography` or `pycryptodome`.
> - **Ready to use**: Standalone Windows applications (`.exe`) are available for both the desktop GUI and CLI.
> - **Fully local (no cloud)**: Supports Wi-Fi provisioning without a phone app and opens LAN control locally.

---

## Table of Contents
- [Download and Quick Start (Windows)](#download-and-quick-start-windows)
- [iPhone Version (iOS)](#iphone-version-ios)
- [Feature Status](#feature-status)
- [Usage Guide](#usage-guide)
  - [1. Desktop GUI (Easiest)](#1-desktop-gui-easiest)
  - [2. Command Line (CLI)](#2-command-line-cli)
  - [3. Pairing a New or Reset Bulb (No Phone App)](#3-pairing-a-new-or-reset-bulb-no-phone-app)
  - [4. Local Web Dashboard](#4-local-web-dashboard)
  - [5. Interactive REPL](#5-interactive-repl)
- [Using it as a Python Library](#using-it-as-a-python-library)
- [Emulator (Test Without Hardware)](#emulator-test-without-hardware)
- [Troubleshooting](#troubleshooting)
- [Repository Structure](#repository-structure)
- [Build from Source (PyInstaller)](#build-from-source-pyinstaller)
- [License and Disclaimer](#license-and-disclaimer)

---

## Download and Quick Start (Windows)

Download the latest Windows desktop GUI and CLI builds from the
[**GitHub Releases page**](https://github.com/cyborganeh/yeelight-re/releases).

Direct download links (always the newest release):

| File | Description |
|---|---|
| [`yeelight-re-gui.exe`](https://github.com/cyborganeh/yeelight-re/releases/latest/download/yeelight-re-gui.exe) | **Desktop GUI application** (double-click, modern dark theme, no console) |
| [`yeelight-re.exe`](https://github.com/cyborganeh/yeelight-re/releases/latest/download/yeelight-re.exe) | Single-file **CLI tool** (approximately 6.5 MB, runs directly in CMD/PowerShell) |
| [`yeelight-re-0.5.0-win64.zip`](https://github.com/cyborganeh/yeelight-re/releases/latest/download/yeelight-re-0.5.0-win64.zip) | Complete ZIP package containing the GUI, CLI, and usage instructions |

After cloning, `build_exe.ps1` produces the same files in the local `dist\` directory.

These executables do not require Python installation, an account, or an internet connection.

> [!TIP]
> Because the executable was built locally and is not signed with a paid certificate, Windows SmartScreen may show a warning the first time it is run. Click **More info** → **Run anyway**.

---

## iPhone Version (iOS)

A **native SwiftUI** iPhone application is available in the [`ios/`](ios/README.md) directory.
The protocol logic in `protocol.py`, `client.py`, `discovery.py`, and `miio.py`
was ported directly to Swift without third-party dependencies.

| Aspect | Description |
|---|---|
| Minimum iOS | 16.0 |
| Features | Power/color/CT control, 9 scenes, 5 flows, **daily schedule/alarm**, timer, rename, raw commands, **TCP 55443 subnet scan**, miIO LAN control |
| Not included | Login, cloud, telemetry, ads, subscriptions |
| Distribution | **Unsigned IPA** signed manually with a free Apple ID through Sideloadly or AltStore |

### Schedules and timers

- **Schedules** live in the app, because the `color2` firmware only accepts a
  countdown-off cron (`cron_add` type 0). The app evaluates them every 20
  seconds while active, and catches up when it returns to the foreground.
- **Local notifications** fire at the scheduled time even when the app is
  closed, so you are reminded to open the app (or press **Jalankan** on the row)
  to actually change the light.
- The **automatic-off timer** runs inside the firmware and keeps working even
  if the app is closed; press **Batalkan** to clear it with `cron_del 0`.

### Download the ready-built IPA

The automatically built IPA is available on this repository's
[**Releases**](https://github.com/cyborganeh/yeelight-re/releases) page
(asset `yeelight-ios-0.2.0.ipa`). A Mac is not required; Sideloadly or AltStore
is sufficient.

### Build on macOS

```bash
cd yeelight-re/ios
bash build.sh
```

Result: `dist/yeelight-ios-0.2.0.ipa`, which can then be installed with Sideloadly or
AltStore. A free Apple ID is sufficient; a paid developer account is not required.

> [!IMPORTANT]
> - The IPA is **not committed** to this repository, but the ready-made build is
>   attached to the Releases page; the build script prepares everything
>   automatically, including `xcodegen` if it is missing.
> - A free Apple ID signature is valid for **7 days**, after which the app must be signed again.
>   Sideloadly or AltStore can update it automatically.
> - On the first scan, iOS asks for **Local Network** permission. This is required;
>   if you do not allow it, the bulb cannot be discovered.

Full details, including permission troubleshooting and AltStore alternatives, are available in
[`ios/README.md`](ios/README.md).

---

## Feature Status

| Area | Status | Description |
|---|:---:|---|
| **Desktop GUI** | ✅ Works | 5 tabs: Control, Effects, Schedule, miIO & Diagnostics, and Info & Raw (power, color, CT, scenes, flow, music, timers, alarms, raw commands) |
| **Automatic-Off Timer** | ✅ Works | `set_scene ["auto_delay_off", bright, minutes]` from the GUI (Effects tab) or as a raw command; quick 5/15/30/60 buttons, live countdown, and cancel via `cron_del 0` |
| **Daily Schedule / Alarm** | ✅ Works | Turn the bulb on (brightness, color temperature, fade-in) or off at a chosen time, repeat on any set of weekdays; stored in `%APPDATA%\yeelight-re\schedules.json` |
| **SSDP Discovery** | ✅ Works | UDP 1982 multicast detection (fast, but may be blocked by routers) |
| **Subnet Scan (Dynamic IP)** | ✅ Works | Scans TCP 55443 across the subnet, then identifies each bulb (name/model/power/brightness); the GUI automatically uses this if the saved IP stops responding |
| **Persistent Local Control** | ✅ Works | JSON-RPC over TCP 55443 with asynchronous event handling |
| **Music Mode** | ✅ Works | Low-latency UDP streaming (bypasses the 60 commands/minute limit) |
| **Wi-Fi Provisioning (No App)** | ✅ Works | Connect a new or reset bulb to your home Wi-Fi with miIO (`wifi-setup`) |
| **Unlock LAN Control (miIO)** | ✅ Works | Opens TCP 55443 with `set_ps cfg_lan_ctrl=1` without the official app |
| **Local Web Dashboard** | ✅ Works | Standalone browser dashboard at `http://127.0.0.1:8765/` |
| **In-Process Bulb Emulator** | ✅ Works | Simulates a complete bulb for development without physical hardware |
| **Unit and Integration Tests** | ✅ Passing | 70 test scenarios covering AES, protocol, client, discovery (including scanning), miIO, CLI, and schedules |

---

## Usage Guide

### 1. Desktop GUI (Easiest)

Double-click `yeelight-re-gui.exe` (from the ZIP or the Releases page).

![yeelight-re GUI](docs/gui.png)

```text
+------------------------------------------------------------------------+
|  yeelight-re                        YLDP06YL · local control           |
|  no cloud                                             [Connected]      |
+------------------------------------------------------------------------+
| Bulb IP [192.168.1.8] Port [55443] [Find bulb] [Scan subnet]           |
|                         [Connect] [Unlock LAN (miIO)] [Wi-Fi Pairing]  |
+------------------------------------------------------------------------+
| Subnet [192.168.1.0/24]  leave blank = all local networks              |
|                            IP changed? click Scan subnet                |
+------------------------------------------------------------------------+
| [ Control ] [ Effects ] [ Schedule ] [ miIO & Diagnostics ] [ Info & Raw ] |
|                                                                         |
|  Control          power, brightness 1–100%, color picker, swatches,     |
|                   CT slider, live HSV/status                           |
|  Effects          9 scenes, flow animations, music mode, off timer      |
|  Schedule         daily alarms: on/off, weekdays, brightness/CT/fade    |
|  miIO & Diagnostics miIO handshake, LAN Control unlock, full diagnostics|
|  Info & Raw       IP/model/firmware/name, rename, raw command           |
+------------------------------------------------------------------------+
| Activity log (timestamp + level, Clear button)                         |
+------------------------------------------------------------------------+
```

**What you can do in the GUI:**

| Tab | Features |
|---|---|
| **Control** | Power button, brightness slider, color picker, 10 color swatches, CT slider (1700–6500 K), hue/saturation sliders |
| **Effects** | 9 scene presets (Reading, Relax, Night, Focus, Movie, Sunset, Forest, Ocean, Candlelight), flow animations with loop count, music mode demos (rainbow/pulse/white), automatic-off timer with quick presets and cancel |
| **Schedule** | Daily alarms: turn on (brightness, color temperature, fade-in) or off at a chosen time on selected weekdays; enable/disable, delete, run now, and next-run preview |
| **miIO & Diagnostics** | miIO handshake check, LAN Control unlock, complete network diagnostics, manual token field |
| **Info & Raw** | Device details from SSDP and the LAN API, rename the bulb, send raw JSON-RPC commands for reverse engineering |

1. Click **Find bulb** to detect the bulb IP automatically, or enter it manually.
2. Click **Connect**.
3. If LAN control is still locked, the GUI detects this and offers **unlock through miIO**. After success, it reconnects automatically.
4. The last IP, port, and subnet settings are saved in `%APPDATA%\yeelight-re\gui.json`;
   schedules live in `%APPDATA%\yeelight-re\schedules.json`.

#### Bulb IP changing (DHCP)? Use **Scan subnet**

SSDP only works when the router forwards multicast. For dynamic IP addresses, the
**Scan subnet** button is more reliable: the GUI scans the entire subnet over TCP
55443 and identifies every host that responds as a Yeelight (name, model, power,
and brightness).

- **One bulb found** → the IP is filled automatically and the GUI connects immediately.
- **Multiple bulbs found** → all IP addresses are placed in the dropdown; select one and click Connect.
- **Fill in the Subnet field** if your network is not a standard `/24` (for example, `192.168.0.0/24`).
  Leave it blank to scan all local network interfaces on the PC (`/24` per interface),
  so it also works if you have Wi-Fi, Ethernet, and VPN connected simultaneously.
- **On GUI startup**, if the saved IP does not respond, the GUI automatically scans
  the subnet and connects to a discovered bulb. After a bulb receives a new IP,
  simply reopen the app.
- When the connection drops during use, the log reminds you to click
  **Scan subnet**.

> [!TIP]
> For a permanent solution, set a **DHCP reservation/static lease** for the bulb's MAC address
> in the router so its IP does not change. Scanning remains useful when changing
> networks or resetting the router.

#### Daily alarms (Schedule tab)

The **Schedule** tab turns the bulb into a wake-up light: pick a time, choose
**Turn on** (brightness, color temperature, fade duration) or **Turn off**, tick
the weekdays, and click **Add schedule**. Every row shows the next run, and can
be disabled, run immediately, or deleted.

- **Fade-in** uses the bulb's `smooth` transitions (`set_power`, `set_bright`,
  `set_ct_abx`), so the light ramps up instead of snapping on.
- The scheduler ticks every 10 seconds and fires a schedule within a 2-minute
  grace window, so a slightly late tick still works.
- The bulb firmware only supports a **countdown-off** cron (`cron_add` type 0).
  A scheduled *turn-on* is therefore executed by the app: the GUI must be
  running (it may be minimized) and the PC must be awake at that time.
- Schedules are stored in `%APPDATA%\yeelight-re\schedules.json`, so they
  survive restarts and are shared by every GUI session.
- If the app was closed at the exact minute, the alarm is skipped rather than
  fired hours late. Use **Run** on the row to trigger it manually.

The GUI can also be opened from the CLI:

```powershell
yeelight-re gui --ip 192.168.1.8
python -m yeelight_re.gui --ip 192.168.1.8
```

> [!NOTE]
> Tkinter is excluded from the `yeelight-re.exe` build to keep the file small. The
> `yeelight-re.exe gui` command automatically launches `yeelight-re-gui.exe` from
> the same directory.

---

### 2. Command Line (CLI)

All commands can be run with `.\dist\yeelight-re.exe` or through Python:

```powershell
# Run from source:
python -m yeelight_re [command]

# Or install into the local environment:
pip install -e .
yeelight-re [command]
```

#### A. Find a Bulb (including when its IP changes)

```powershell
# Quick multicast SSDP search (may fail if the router blocks multicast)
yeelight-re discover

# Dynamic IP / SSDP unavailable: scan the subnet and identify each bulb
yeelight-re scan
# Output:
#   Found 1 Yeelight bulb:
#     192.168.1.3:55443 | unnamed | on | 100%
#     model color | power on | bright 100% | name (empty)
#   Usage: yeelight-re status --ip 192.168.1.3

# Specify a subnet (if the network is not a standard /24)
yeelight-re scan --subnet 192.168.1.0/24

# JSON output for scripts and integrations
yeelight-re scan --json

# SSDP plus subnet scan
yeelight-re discover --scan --subnet 192.168.1.0/24
```

`scan` checks every host on TCP 55443 and sends `get_prop` to verify that the
host is actually a Yeelight bulb (rather than another device that happens to
open the port). The result includes the latest IP, name, power state, and
brightness.

Without `--subnet`, every PC network interface is scanned (`/24` per interface).
This matters for laptops with Wi-Fi, Ethernet, and VPN, because the default
route is not necessarily on the network where the bulb is located. CGNAT networks
(`100.64.0.0/10`, used by Tailscale) are skipped. Subnets larger than `/20` are
rejected to keep the scan fast (normally 2–5 seconds for several `/24` networks).

#### B. Diagnose the Network and Bulb
```powershell
yeelight-re doctor --ip 192.168.1.8
```

#### C. Basic Control
```powershell
# Check status
yeelight-re status --ip 192.168.1.8

# Power
yeelight-re on --ip 192.168.1.8
yeelight-re off --ip 192.168.1.8
yeelight-re toggle --ip 192.168.1.8

# Brightness (1–100%)
yeelight-re bright 60 --ip 192.168.1.8

# RGB color (#HEX, r,g,b, or decimal)
yeelight-re color "#ff6600" --ip 192.168.1.8
yeelight-re color "0,200,255" --bright 80 --ip 192.168.1.8

# White color temperature (1700 K–6500 K)
yeelight-re ct 3200 --ip 192.168.1.8

# Hue and saturation (HSV)
yeelight-re hsv 200 80 --ip 192.168.1.8
```

#### D. Scene Presets and Flow Animations
```powershell
# Show preset lists
yeelight-re scene --list
yeelight-re flow --list

# Apply a scene
yeelight-re scene movie --ip 192.168.1.8

# Run a flow animation
yeelight-re flow party --ip 192.168.1.8
yeelight-re flow candle --ip 192.168.1.8
```

---

### 3. Pairing a New or Reset Bulb (No Phone App)

If the bulb switch is turned off and on five times in succession, the bulb resets
to factory settings and broadcasts its own Wi-Fi hotspot (for example,
`yeelink-light-color2_miapXXXX`).

**You do not need to install the official Yeelight or Mi Home app!**

1. Connect your laptop or PC Wi-Fi to the bulb's hotspot (`yeelink-light-...`).
2. Use one of the methods below:

**Through the GUI:**
- Open `yeelight-re-gui.exe`.
- Click **`Wi-Fi Pairing (Reset)`**.
- Enter your home Wi-Fi name (2.4 GHz) and password.

**Through the CLI:**
```powershell
yeelight-re wifi-setup --ssid "HomeWiFiName" --password "WiFiPassword"
```

3. The bulb receives the configuration, enables LAN Control, shuts down its hotspot,
   and joins your home Wi-Fi router.
4. Reconnect the laptop to the home Wi-Fi, then run `yeelight-re scan`.

---

### 4. Local Web Dashboard

Open the lightweight browser-based bulb control panel with no internet access:

```powershell
yeelight-re web --ip 192.168.1.8 --open
```

Access it in a browser at `http://127.0.0.1:8765/`.

---

### 5. Interactive REPL

For an interactive quick-control session:

```powershell
yeelight-re repl --ip 192.168.1.8
```
```text
yeelight> on
yeelight> bright 80
yeelight> color #00e5ff
yeelight> ct 4000
yeelight> status
yeelight> quit
```

---

## Using it as a Python Library

The library can be integrated directly into your Python scripts or automation:

```python
from yeelight_re import YeelightClient, discover

# Find the first device on the LAN
devices = discover()
if not devices:
    raise SystemExit("Bulb not found!")

bulb_ip = devices[0].ip

with YeelightClient(bulb_ip) as bulb:
    print("Status:", bulb.status())
    bulb.set_power(True)
    bulb.set_bright(75)
    bulb.set_rgb(0x00FF99)
```

A complete example is available in [examples/control.py](examples/control.py).

**Finding the bulb when its IP changes (subnet scan):**

```python
from yeelight_re import YeelightClient, scan_lan

for hit in scan_lan():            # default: all local NICs, /24 each
    if hit.is_bulb:
        print(hit.ip, hit.name or "(unnamed)", hit.power, f"{hit.bright}%")
        with YeelightClient(hit.ip) as bulb:
            bulb.set_power(True)

# Specific subnet, returning only the IPs:
bulbs = [hit.ip for hit in scan_lan("192.168.1.0/24") if hit.is_bulb]
```

`scan_lan()` returns `BulbHit` (`ip`, `port`, `name`, `model`, `power`,
`bright`, `status`, `is_bulb`). Hosts that open the port but are not Yeelight
bulbs are still returned with `is_bulb=False`, which is useful for diagnosing
firewall issues.

---

## Emulator (Test Without Hardware)

You can test all features without a physical bulb:

**Run the emulator in terminal 1:**
```powershell
python -m yeelight_re.fake_bulb --port 55443 --ssdp --miio
```

**Run commands in terminal 2:**
```powershell
yeelight-re status --ip 127.0.0.1
yeelight-re color "#ff0055" --ip 127.0.0.1
yeelight-re gui --ip 127.0.0.1
```

---

## Troubleshooting

| Symptom | Possible Cause | Solution |
|---|---|---|
| **Bulb IP changes / cannot connect** | DHCP assigned a new address | In the GUI: click **Scan subnet** (or simply reopen the GUI — automatic scanning runs if the saved IP is unresponsive). In the CLI: `yeelight-re scan`. Permanent solution: DHCP Reservation in the router. |
| `TCP 55443: connection refused` | Bulb in hotspot (AP) mode or LAN Control not ON | If the bulb is broadcasting Wi-Fi `_miap`, perform [Wi-Fi Pairing](#3-pairing-a-new-or-reset-bulb-no-phone-app). If already connected to the router, run `yeelight-re miio --ip IP --enable`. |
| `timed out` during connection | IP changed due to DHCP or different subnet | Run `yeelight-re scan` to find the bulb's latest IP, or set *DHCP Reservation* in the router. |
| SSDP not finding the bulb | Router blocking multicast UDP | Use subnet scan: `yeelight-re scan --subnet 192.168.1.0/24` or `yeelight-re discover --scan`. |
| `scan` not finding anything | Bulb on a different subnet / LAN Control off | Check the PC's IP (`ipconfig`), then adjust `--subnet`. `scan` only sees hosts with TCP 55443 open, so LAN Control must be active. |
| Command rejected / bulb unresponsive | Maximum connection limit reached | Yeelight firmware limits to 4 active TCP connections. Close hanging GUI instances or scripts. |
| SmartScreen blocking `.exe` | Binary not digitally signed | Click **More info** → **Run anyway**. Full source code is available in this repository for verification. |

Detailed architectural information and deeper troubleshooting are available in:
- [docs/TANPA-LOGIN.md](docs/TANPA-LOGIN.md) — Guide to bypassing account requirements and cloud liberation scenarios.
- [docs/PROTOCOL.md](docs/PROTOCOL.md) — Detailed specifications of the Yeelight LAN & miIO protocols.
- [docs/HARDWARE.md](docs/HARDWARE.md) — Teardown, UART, and third-party firmware guidance.

---

## Repository Structure

```text
yeelight-re/
├── yeelight_re/             # Core library
│   ├── protocol.py          # LAN protocol definitions & JSON-RPC parser
│   ├── client.py            # Persistent TCP connection client & music mode
│   ├── discovery.py         # SSDP discovery, port probe & subnet scanner (scan_lan)
│   ├── miio.py              # miIO protocol (handshake, unlock, & wifi-setup)
│   ├── _aes.py              # Pure Python AES-128 implementation (zero-dependency)
│   ├── fake_bulb.py         # In-process bulb emulator
│   ├── presets.py           # Scene presets & flow animations
│   ├── schedule.py          # Daily schedule/alarm model, engine & JSON store
│   ├── cli.py               # Command Line interface & REPL
│   ├── web.py               # Local web dashboard
│   └── gui.py               # Desktop GUI application (pure Tkinter)
├── tests/                   # 70 unit & integration test scenarios
├── docs/                    # In-depth research documentation
│   ├── PROTOCOL.md          # Technical protocol specification
│   ├── TANPA-LOGIN.md       # Account-free and cloud analysis
│   └── HARDWARE.md          # Teardown, UART, and hardware modifications
├── packaging/               # PyInstaller assets, icon, and launcher
├── ios/                     # iPhone application (SwiftUI) — see ios/README.md
│   ├── project.yml          # XcodeGen project definition
│   ├── build.sh             # Build unsigned package and IPA
│   └── YeelightApp/         # Swift source (Core, Store, Views)
├── dist/                    # Ready-to-use executables (.exe & .zip) and IPA build
└── build_exe.ps1            # Automated Windows build script
```

---

## Build from Source (PyInstaller)

If you want to rebuild the `.exe` files from source:

```powershell
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

The script automatically:
1. Prepares a virtual environment in `%TEMP%`.
2. Generates the application icon (`tools/make_icon.py`).
3. Compiles `yeelight-re.exe` (CLI) and `yeelight-re-gui.exe` (GUI).
4. Packages everything into a ready-to-use ZIP file in the `dist\` directory.

---

## License and Disclaimer

- Licensed under **MIT**.
- This is an independent project and is not affiliated with Yeelight or Xiaomi. Reverse engineering is performed solely for interoperability and local control of personal devices.
