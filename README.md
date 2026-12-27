# Lunaris-AOSP GSI for AVR

Android 16 **Lunaris-AOSP** GSI images patched for the **Lenovo Legion Y70 2026** (Motorola codename **avr**), with stock CN game features (Game Assistant, MAXE, Motorola performance / throttling services from `W3WWL36.65-48-7`) and additional connectivity fixes.

This repository is a Lunaris-only fork built on top of **Rakkashin's** [`Gsi-Go-AVR`](https://github.com/Goubata/Gsi-Go-AVR) patch set and **Doze-off's** base Lunaris-AOSP GSI.

## Base GSI & Credits

| Project | Author | Source |
|---|---|---|
| Base ROM (Lunaris-AOSP GSI) | Doze-off | https://github.com/Doze-off/Lunaris-AOSP_gsi |
| Upstream `avr` patch set | Rakkashin | https://github.com/Goubata/Gsi-Go-AVR |

Please report issues with the base ROM to **Doze-off**, upstream `avr` patch issues to **Rakkashin**, and fork-specific issues (VoWiFi, Wi-Fi 6E / WPA3 hotspot, SMS/IMS changes) here.

## Download

Get the latest release from [Releases](../../releases):

- `lunaris-a16-gsi-gapps-avr.img.xz` — patched Lunaris-AOSP GSI image (xz compressed)
- `checksums.txt` — SHA-256 of the compressed and decompressed images

## Flashing

Flash from `fastbootd`:

```sh
xz -d lunaris-a16-gsi-gapps-avr.img.xz
fastboot reboot fastboot
fastboot flash system <rom>.img
```

## What is fixed / added (highlights)

### Fork additions
- **Native Qualcomm VoWiFi (IWLAN / CNE):** vendor `vendor.qti.iwlan` bindings via RRO, hidden API whitelist for `com.qualcomm.qti.cne` / `vendor.qti.iwlan`, and vendor-scoped signature permissions for `com.qualcomm.qti.cne`
- **Wi-Fi 6E (6 GHz) & WPA3 hotspot:** WPA3-Personal (SAE) SoftAP and 6 GHz support enabled via RRO
- **VoWiFi-safe IMS SMS fix:** upstream `devfix_smsreg` forced `vendor.imsdaemon` restart is disabled by default so active VoWiFi tunnels are not torn down after boot (`devfix_smsver` and ATEL SMS receive remain active)

### Upstream `avr` fixes (Rakkashin)
- Under-display fingerprint (local HBM, screen-off unlock), lockscreen icon size
- Game Assistant with game toolbar (screenshot, screen / shadow recording with sound, cleaner, FPS, temperature), MAXE performance modes, per-game refresh rate, new games added automatically
- Ultra-wide camera, NFC
- Settings > Battery: **Battery protection** (charge limit 50–95%) and **Bypass charging** (with a Quick Settings tile)
- LTPO: the panel drops to 1 Hz when the screen is completely still, normal 24–120 Hz VRR otherwise
- Brightness curve and HDR boost, SurfaceFlinger frame timing, faster recents button
- OLED burn-in protection: the whole status bar, the navigation bar, and the lock screen move a few pixels over time (plus the Android standard AOD / lock screen shift)
- **AVR repair tool** (app list): shows whether every fix is running and repairs common issues (game features stopped by the start guard, display settings left off), no root

See each release note for release-specific changes, and [MODIFICATIONS.md](MODIFICATIONS.md) for every file and patch applied to the image.

> **Note on the LTPO display (1 Hz):** the GSI ROM reports the panel's 1 Hz mode as 120 Hz, but the panel actually runs at 1 Hz, so there is no problem. Even if the refresh rate overlay shows 120 while idle, the display is still running at 1 Hz.

## Notes

- **avr only.** Do not flash on other devices.
- Flash at your own risk.
