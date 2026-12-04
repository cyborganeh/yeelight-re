# yeelight-re for iOS

A native SwiftUI iPhone app to control the **Yeelight YLDP06YL** directly on your
LAN — no account, no cloud, no official Yeelight app.

The result is an **unsigned IPA** that you sign yourself with Sideloadly or
AltStore using a regular Apple ID (no paid developer account required).

> This project is a port of the Windows toolkit in the parent folder. The
> protocol logic (`protocol.py`, `client.py`, `discovery.py`, `miio.py`) was
> translated to Swift, and the Tkinter GUI was replaced with SwiftUI.

---

## Features

| Feature | Status |
|---|:---:|
| Persistent TCP 55443 connection + state sync every 2.5 seconds | ✅ |
| **Network scan** (TCP 55443 + `get_prop` verification) for DHCP address changes | ✅ |
| Automatic scan on launch when the saved IP stops responding | ✅ |
| Power, brightness, color (picker + 10 swatches), HSV, color temperature 1700–6500 K | ✅ |
| 9 scene presets | ✅ |
| 5 flow animation presets + stop | ✅ |
| Automatic-off timer (5/15/30/60 quick buttons + cancel) | ✅ |
| **Daily schedule/alarm**: turn on or off at a chosen time, pick weekdays, fade-in | ✅ |
| Local notification when a schedule is due (even if the app is closed) | ✅ |
| Rename the bulb | ✅ |
| Raw JSON-RPC for reverse engineering | ✅ |
| miIO: handshake check + open LAN Control (`set_ps cfg_lan_ctrl=1`) | ✅ |
| SSDP / multicast discovery | ❌ (requires the multicast entitlement; the TCP scan is enough) |
| Music mode (UDP streaming) | ❌ not ported yet |

---

## Requirements

- **Mac** with **Xcode 15+** (free from the App Store). Xcode requires a recent
  macOS version; check compatibility in the App Store.
- **XcodeGen** — the build script installs it automatically through Homebrew
  if it is missing.
- **iPhone** running iOS 16 or newer.
- **Sideloadly** (Windows/Mac) *or* **AltStore** to install the IPA.
- A regular Apple ID. A paid developer account is **not required** for sideloading.

---

## Download the ready-built IPA

If you do not want to install Xcode, the automatically built IPA is available on
this repository's [**Releases**](https://github.com/cyborganeh/yeelight-re/releases)
page. Download `yeelight-ios-0.2.0.ipa` (590,932 bytes) and go straight to
[installing on iPhone](#installing-on-iphone-sideload).

```
sha256  2c06c03d7159c9789bde717a69ea4442c1454fc71f1cb3af1b34a353976b5088
```

Verify it on macOS/Linux with `shasum -a 256 yeelight-ios-0.2.0.ipa`, or on
Windows with `Get-FileHash .\yeelight-ios-0.2.0.ipa -Algorithm SHA256`.

---

## Building the IPA

On a Mac:

```bash
cd yeelight-re/ios
bash build.sh
```

The script will:

1. check for Xcode,
2. install `xcodegen` if needed,
3. generate `Yeelight.xcodeproj` from `project.yml`,
4. build `Release` for `iphoneos` **without code signing**,
5. package the result into an IPA.

Output:

```
yeelight-re/dist/yeelight-ios-0.2.0.ipa
```

### Without a Mac (GitHub Actions)

This repository includes the workflow `.github/workflows/ios.yml`. Every push
that touches the `ios/` folder (or a manual **Actions → iOS IPA → Run workflow**)
will:

1. check out the code on GitHub's macOS runner,
2. install XcodeGen,
3. run `ios/build.sh`,
4. upload the IPA as the `yeelight-ios-ipa` artifact (kept for 30 days).

Download the artifact from the **Actions** tab → pick the latest run →
**Artifacts**. This is handy when no Mac is available; the same runner also
proves that the Swift code really compiles.

### Opening the project in Xcode

```bash
cd yeelight-re/ios
xcodegen generate
open Yeelight.xcodeproj
```

Then select the **Yeelight** target → Signing & Capabilities → choose your Apple
ID team, and Run on your iPhone. This route also gives you a 7-day signature
(free) or 1 year (paid).

---

## Installing on iPhone (sideload)

### Sideloadly (easiest, available for Windows)

1. Download <https://sideloadly.io> and install it on your Mac/PC.
2. Connect the iPhone with a cable and trust the computer.
3. Drag `yeelight-ios-0.2.0.ipa` into the Sideloadly window.
4. Enter your **Apple ID** (used only to sign the app on the device).
5. Click **Start**. Enter your password / 2FA code when asked.
6. When it finishes, open the app on the iPhone. If "Untrusted Developer"
   appears: **Settings → General → VPN & Device Management → select your Apple
   ID → Trust**.

### AltStore

1. Install AltServer on a Mac, then AltStore on the iPhone.
2. Open AltStore → **+** → pick the IPA file.
3. Sign in with your Apple ID when prompted.

### Important notes about free signing

- A free Apple ID signature is valid for **7 days**; after that the app will not
  open until it is signed again (Sideloadly/AltStore can refresh it).
- A maximum of **3 apps** per Apple ID.
- If you get "bundle identifier already in use", change it first:
  `project.yml` → `PRODUCT_BUNDLE_IDENTIFIER`, for example
  `com.rizal.yeelight2`, then rebuild.

---

## Local Network permission (required)

iOS blocks access to LAN devices until you allow it.

The first time you press **Pindai lampu** ("scan for bulbs"), a dialog appears:
*"Yeelight would like to find and connect to devices on your local network"* →
choose **Allow**.

If you accidentally declined:

**Settings → Privacy & Security → Local Network → Yeelight = ON**

Without this permission the scan finishes empty and the log shows
"No host with TCP 55443".

---

## Usage

1. Make sure the iPhone and the bulb are on the **same 2.4 GHz Wi-Fi**
   (not a Guest Network that isolates clients).
2. Open the app. If a saved IP exists, the app tries it first; if that fails, it
   scans the network automatically.
3. Or press **Pindai lampu** ("scan for bulbs"):
   - one bulb → the IP is filled in and the app connects immediately,
   - several bulbs → pick an IP chip, then press **Hubungkan** ("connect").
4. The **Subnet** field can stay empty (scans every interface as `/24`).
   Fill it in manually if your network is not a `/24`, for example
   `192.168.0.0/24`.

### Schedules and timers

- **Schedules** are stored on the iPhone and evaluated with the device clock.
  The app checks them every 20 seconds while it is active, and catches up when
  it returns to the foreground.
- **Local notifications** (tab **Jadwal** → card *Notifikasi alarm*) fire at the
  scheduled time even when the app is closed, so you are reminded to open the
  app (or press **Jalankan** on the row) to actually change the light.
- The bulb firmware only supports a **countdown-off cron** (`cron_add` type 0).
  A scheduled *turn-on* is executed by the app, never by the bulb.
- The **timer** (`set_scene ["auto_delay_off", bright, minutes]`) runs inside
  the firmware, so it keeps working even if the app is closed. Press
  **Batalkan** ("cancel") to clear it with `cron_del 0`.

### If port 55443 refuses

That means **LAN Control** is off. Open the **miIO** tab:

- **Check miIO** — verifies that UDP 54321 responds and whether the token leaks.
- **Open LAN Control** — sends `set_ps ["cfg_lan_ctrl","1"]`.

Many YLDP06YL firmwares **do not leak the token** during the handshake. If that
is your case, enable LAN Control **once** with the official app (internet is
needed only at that moment). After it is on, this app works 100% locally.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Scan finds nothing | Local Network permission denied | Settings → Privacy & Security → Local Network → Yeelight = ON |
| | iPhone on 5 GHz Wi-Fi / different subnet | Use the same Wi-Fi as the bulb, or fill in the Subnet field |
| | Guest network isolates clients | Disable isolation / use the main SSID |
| An IP chip appears but says "not a Yeelight" | Not a bulb, or LAN Control is off | Try the miIO buttons |
| `connection refused` | LAN Control OFF | miIO tab → Open LAN Control |
| App closes right after sideloading | 7-day signature expired | Sign again with Sideloadly/AltStore |
| Build fails: "xcodegen not found" | Homebrew missing | Install <https://brew.sh> then `brew install xcodegen` |
| Build fails: SDK not found | Xcode not selected | `sudo xcode-select -s /Applications/Xcode.app` |

---

## Project layout

```text
ios/
├── build.sh                    # build + package the IPA
├── project.yml                 # XcodeGen project definition
└── YeelightApp/
    ├── YeelightApp.swift       # entry point
    ├── Info.plist              # Local Network permission, version
    ├── Assets.xcassets/        # icon & accent color
    ├── Core/
    │   ├── Protocol.swift      # constants, state, scene/flow presets
    │   ├── BulbClient.swift    # TCP 55443 + JSON-RPC + timeout
    │   ├── Discovery.swift     # NIC enumeration, TCP probe, scan, identify
    │   ├── Miio.swift          # UDP 54321: handshake, set_ps, verification
    │   ├── Crypto.swift        # MD5 + AES-128-CBC (CommonCrypto)
    │   ├── Schedule.swift      # schedule model, next-fire, commands
    │   ├── AlarmNotifications.swift # weekly local notifications
    │   ├── BulbError.swift     # errors + BulbHit
    │   └── Theme.swift         # palette & view components
    ├── Store/
    │   └── AppStore.swift      # app state, scan, polling, commands, schedules
    └── Views/
        ├── RootView.swift      # header + connection card + tabs
        ├── ControlView.swift   # power, brightness, color, CT
        ├── EffectsView.swift   # scenes, flows, timer
        ├── ScheduleView.swift  # schedule form + list + notifications
        ├── DiagnosticsView.swift # miIO + log
        └── InfoView.swift      # device info, rename, raw
```

---

## Technical notes

- **No external dependencies.** Only `Network`, `CommonCrypto`, and SwiftUI.
- **No multicast entitlement.** SSDP is therefore not used; discovery always
  goes through TCP 55443. This is actually more reliable on networks that block
  multicast — the same problem that motivated the "Scan subnet" feature in the
  Windows version.
- **A single TCP connection** is reused, because the firmware allows only four
  simultaneous connections.
- **The 60 commands/minute quota** is respected: sliders send a command when the
  finger is released, not on every pixel.
- **Schedules are executed by the app, not the firmware.** The `color2` firmware
  only accepts a countdown-off cron (`cron_add` type 0); `cron_add` type 1
  (turn-on schedule) is rejected with `-5001 invalid params`. The app therefore
  checks schedules every 20 seconds while active, and local notifications keep
  you reminded when iOS suspends it. The countdown timer still runs in the
  firmware even when the app is closed.
- All sensitive data (IP, port, subnet, miIO token, schedules) is stored in the
  device's `UserDefaults`. There is no telemetry.
