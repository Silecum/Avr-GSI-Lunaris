# Modifications

Every change made to the images distributed here (GSI for the Lenovo Legion Y70 2026 / `avr`), file by file.

This fork builds on the upstream `avr` GSI patch set by **Rakkashin**, applied on top of Doze-off's base GSI (Lunaris). All upstream work is credited in Section 1; changes introduced by this fork are listed separately in Section 2.

[1. Upstream Modifications (Rakkashin)](#1-upstream-modifications-rakkashin) | [2. Fork Modifications](#2-fork-modifications) | [3. Appendix: Appended Content](#3-appendix-appended-content)

---

## 1. Upstream Modifications (Rakkashin)

Everything in this section is the work of **Rakkashin** for the Lenovo Legion Y70 2026 (`avr`), reproduced from the upstream patch set without altering its scope unless explicitly noted in [Section 2](#2-fork-modifications).

### 1.1 Principles
- Only the `system` image (`system` / `system_ext` / `product`) is changed; `vendor`, `odm`, `boot`, and other partitions are untouched
- No root needed. Everything added runs as system services (classes added to `services.jar`), system apps, RROs (resource overlays), init scripts, and SELinux rules
- SELinux stays enforcing. Added rules are rules that exist on the stock CN firmware, or permissions lost through changes in the GSI (each build compiles the full policy together with the device's `vendor` / `odm` policy via `secilc`)
- No blanket permissive domains or blanket signature-check bypasses *(narrow vendor-only exception added by this fork for `com.qualcomm.qti.cne` is documented in [Section 2.2](#22-changes-to-existing-files))*
- The output image gets its AVB hashtree footer re-added (flash it to `system` from `fastbootd`)

### 1.2 Changes to Existing Files

#### `/system/framework/services.jar` (13 upstream hooks)
Hooks inserted at the smali level, plus the added classes `org.avr.gsi.*` (fingerprint bridge, display, battery, network fix, repair) and the transplanted CN services (`moto_services.dex` / `avr-moto-services.dex`). The build verifies that each hook is inserted exactly once.
- `FingerprintService$1.onPointerDown` / `onPointerUp`: under-display fingerprint; the bridge decides when the HAL gets the finger (local HBM → 20 ms → Motorola FOD event → HAL)
- `FingerprintService$1.onUdfpsUiEvent`: `UI_READY` is not sent (as on stock `avr`)
- `PhoneWindowManager.interceptKeyBeforeQueueing`: FOD keys (281/280) of the Goodix panel and the AI key (`KEYCODE_SEARCH`)
- `PhoneWindowManager.systemBooted`: starts the bridge (screen-off fingerprint, display control, battery control, transplanted services)
- `PhoneWindowManager.checkAddPermission`: lets the Motorola game apps add the game toolbar overlay window
- `PhoneWindowManager.updateKeyAssignments`: LineageOS default "double-tap recents = last app" changed to "none" (removes the 300 ms wait on every single press; can be set again in settings)
- `PowerManagerService$BinderService.setPowerSaveModeEnabled`: MAXE / Game Assistant may switch battery saver (stock grants `DEVICE_POWER` through the CN platform signature)
- `WindowManagerService.addWindow` / `relayoutWindow`: Motorola window type `2943` becomes `TYPE_APPLICATION_OVERLAY` (AOSP rejects the unknown type)
- `ActivityManagerService.checkComponentPermission`: grants only the Motorola game apps (Game Assistant, TeAssistant, MAXE) the permissions they hold on stock: `DUMP`, `DEVICE_POWER`, `MANAGE_MEDIA_PROJECTION`, SystemUI `SCREEN_RECORDING`, `REAL_GET_TASKS`, `com.motorola.permission.WRITE_SECURE_SETTINGS` (MAXE mode switch)
- `ActivityManagerService.bindServiceInstance`: the Motorola SystemUI service used by the game toolbar screenshot is redirected to the bundled stand-in (`org.avr.motosettings`), game apps only
- `ActivityManagerService.startService`: when a game app starts the SystemUI screen recorder, the audio source (`extra_useAudio`, default internal audio) is added

#### `/system/bin/phh-on-boot.sh`, `/system/bin/phh-prop-handler.sh` (phh GSI scripts)
- BT A2DP: `sysbta` off; vendor A2DP offload properties are restored from vendor/odm `build.prop` instead of deleted
- Backup start for `/system/bin/devfix-sms-version.sh` in `phh-on-boot.sh`

#### Appended Files (full text in [Appendix](#3-appendix-appended-content))
- `/system/product/etc/build.prop`: display tuning, `ro.vendor.qti.va_aosp.support=1` for the camera HAL, and `ro.telephony.default_network=26,26`
- `/system/system_ext/etc/selinux/system_ext_sepolicy.cil`: SELinux rules
- `/system/system_ext/etc/selinux/system_ext_property_contexts`, `system_ext_seapp_contexts`, `system_ext_service_contexts`: property, app domain, and service labels

#### Settings Changed at Runtime (device data)
- The bypass charging tile is added to Quick Settings (`sysui_qs_tiles`) once on first boot (`avr_bypass_tile_added`)
- All settings of the added features are `Settings.Global` keys named `avr_*`

### 1.3 Upstream Files Included in the System Image (82 files)

<details>
<summary>Show full list of 82 upstream files (80 added + 2 patched phh scripts)</summary>

- `/system/app/MotoSignatureApp/MotoSignatureApp.apk`
- `/system/bin/devfix-sms-reg.sh`
- `/system/bin/devfix-sms-version.sh`
- `/system/bin/phh-on-boot.sh`
- `/system/bin/phh-prop-handler.sh`
- `/system/bin/qti_audioext_service`
- `/system/etc/devfix-sms-version.dex`
- `/system/etc/init/devfix_bt_a2dp.rc`
- `/system/etc/init/devfix_cngame.rc`
- `/system/etc/init/devfix_display_tuning.rc`
- `/system/etc/init/devfix_motcamera.rc`
- `/system/etc/init/devfix_smsreg.rc`
- `/system/etc/init/devfix_smsver.rc`
- `/system/etc/init/devfix_ui_timing.rc`
- `/system/etc/init/qti_audioext.rc`
- `/system/etc/permissions/com.motorola.motosignature.xml`
- `/system/etc/permissions/moto-core_services.xml`
- `/system/etc/permissions/moto-settings.xml`
- `/system/framework/QPerformance.jar`
- `/system/framework/QXPerformance.jar`
- `/system/framework/UxPerformance.jar`
- `/system/framework/com.motorola.motosignature.jar`
- `/system/framework/moto-core_services.jar`
- `/system/framework/moto-settings.jar`
- `/system/lib64/android.hardware.camera.common-V1-ndk.so`
- `/system/lib64/android.hardware.camera.device-V1-ndk.so`
- `/system/lib64/android.hardware.camera.metadata-V1-ndk.so`
- `/system/lib64/android.hardware.camera.provider-V1-ndk.so`
- `/system/lib64/android.hardware.graphics.common-V6-ndk.so`
- `/system/lib64/com.motorola.hardware.camera.postprocess-V1-ndk.so`
- `/system/lib64/vendor.qti.hardware.perf2-V1-ndk.so`
- `/system/product/etc/app_opt_config-avr.xml`
- `/system/product/etc/app_opt_config-avr_cn.xml`
- `/system/product/etc/app_opt_config-common.xml`
- `/system/product/etc/default-permissions/default-permissions-com.motorola.camera.ai.colortone.xml`
- `/system/product/etc/displayconfig/display_id_4630947043778501779.xml`
- `/system/product/etc/game_opt_config-avr.xml`
- `/system/product/etc/game_opt_config-common.xml`
- `/system/product/etc/init/init.motcamera5.lens.rc`
- `/system/product/etc/permissions/com.motorola.camera.ai.colortone.xml`
- `/system/product/etc/permissions/com.motorola.camera5.adobe_scan.xml`
- `/system/product/etc/permissions/com.motorola.camera5.avr.xml`
- `/system/product/etc/permissions/com.motorola.camera5.lens.xml`
- `/system/product/etc/permissions/com.motorola.camera5.xml`
- `/system/product/etc/permissions/com.motorola.game.service.xml`
- `/system/product/etc/permissions/privapp-permissions-com.motorola.camera5.xml`
- `/system/product/etc/permissions/privapp-permissions-com.motorola.game.service.xml`
- `/system/product/etc/permissions/privapp-permissions-com.motorola.tassistent.xml`
- `/system/product/etc/sysconfig/avr-game-assistant-powersave.xml`
- `/system/product/etc/sysconfig/com.motorola.tassistent.powersave.xml`
- `/system/product/etc/sysconfig/hiddenapi-whitelist-com.motorola.camera5.xml`
- `/system/product/etc/sysconfig/hiddenapi-whitelist-com.motorola.game.service.xml`
- `/system/product/etc/sysconfig/hiddenapi-whitelist-com.motorola.tassistent.xml`
- `/system/product/overlay/AvrBrightnessOverlay.apk`
- `/system/product/overlay/AvrJaGameAssistant.apk`
- `/system/product/overlay/AvrJaGameAssistantCore.apk`
- `/system/product/overlay/AvrJaMaxe.apk`
- `/system/product/overlay/treble-overlay-motorola-avr-systemui.apk`
- `/system/product/overlay/treble-overlay-motorola-avr.apk`
- `/system/product/priv-app/GameAssistant/GameAssistant.apk`
- `/system/product/priv-app/LegionTeAssistant/LegionTeAssistant.apk`
- `/system/product/priv-app/MotCamera5/MotCamera5.apk`
- `/system/product/priv-app/MotColorTone/MotColorTone.apk`
- `/system/system_ext/etc/permissions/privapp-permissions-com.motorola.maxesetting.xml`
- `/system/system_ext/etc/permissions/privapp-permissions-org.avr.battery.xml`
- `/system/system_ext/etc/public.libraries-moto.txt`
- `/system/system_ext/framework/avratel.jar`
- `/system/system_ext/lib64/libaudiohalvendorextn.so`
- `/system/system_ext/lib64/libenginepostproc.moto.so`
- `/system/system_ext/lib64/libmotopostprocaidlclient.so`
- `/system/system_ext/lib64/libqti-perfd-client_system.so`
- `/system/system_ext/lib64/libqti_performance.so`
- `/system/system_ext/lib64/qti-audio-types-aidl-V1-ndk.so`
- `/system/system_ext/lib64/vendor.qti.hardware.iop@2.0.so`
- `/system/system_ext/lib64/vendor.qti.hardware.perf@2.0.so`
- `/system/system_ext/lib64/vendor.qti.hardware.perf@2.1.so`
- `/system/system_ext/lib64/vendor.qti.hardware.perf@2.2.so`
- `/system/system_ext/lib64/vendor.qti.hardware.perf@2.3.so`
- `/system/system_ext/overlay/DevfixAtelRRO.apk`
- `/system/system_ext/priv-app/AvrBatterySettings/AvrBatterySettings.apk`
- `/system/system_ext/priv-app/AvrMotoSettings/AvrMotoSettings.apk`
- `/system/system_ext/priv-app/MaxeApp/MaxeApp.apk`

</details>

### 1.4 Upstream Changes by Feature

#### Under-display fingerprint (`org.avr.gsi.AvrFingerprintBridge`)
- Reproduces the stock `avr` flow: panel FOD key / ring touch → local HBM (`IDisplayPanel.setMode 4`) → 20 ms → `IMotoFingerPrint.sendFodEvent` → finger down to the HAL → reversed on finger up
- Screen-off unlock: `IMotTouch.setGesture(0x11)` and the `dt-gesture` sensor wake the device → authentication. The sensor stays armed until the finger is lifted; a screen-off press ends after 2.5 s at the latest
- Local HBM off is resent up to 5 times until the panel accepts it, plus one confirming resend
- Lockscreen fingerprint icon: SystemUI `pixel_pitch` was unset (`-1`) on the GSI; set to the stock `38.0` by an RRO
- Device RRO (framework): fingerprint sensor location, status bar height, punch-hole cutout

#### Game features (ported from stock CN firmware `W3WWL36.65-48-7`)
- Apps: Game Assistant (`com.motorola.game.service`), TeAssistant (`com.motorola.tassistent`, patched for the Android 16 `MediaProjection` call), MAXE (`com.motorola.maxesetting`), `MotoSignatureApp`
- `system_server`: Motorola performance / throttling / game mode services (`MotoPerfManagerService`, `ZuiModeManagerService`, `MotoExtendService`, `MotoInputManagerProxyService`, `MaxeSensingService`, and others) transplanted from the CN `services.jar` with the classes they depend on. CN-only APIs missing on the GSI are replaced through `org.avr.moto.Shim` / `ShimImpl` (resources, system services, receiver registration, native calls, etc.)
  - Motorola SurfaceFlinger codes: `30000` (game mode state) is recorded only; `30003` (FPS) is answered with the FPS of the front task from `WindowManager.registerTaskFpsCallback` (Android 16 SurfaceFlinger has no page-flip counter)
  - A newly installed app that declares itself a game (`appCategory=game`) is added to the game list (the CN app-type database and QTI BoostFramework used by stock are missing on the GSI)
  - The transplanted services are started by their own loader (`AvrMotoBoot`), which writes its state to `/data/system/avr_moto_boot.txt`
- `moto-core_services.jar`, `moto-settings.jar`: CN framework-side jars, ported the same way
- Settings provider stand-in (`AvrMotoSettings`, `org.avr.motosettings`): MotorolaSettings provider, brightness info, DeviceGuard, game toolbar screenshot
- QTI performance libraries (`QPerformance` / `UxPerformance` / `libqti_performance`, etc.) and performance configs (`app_opt_config` / `game_opt_config`)
- Japanese translation RROs (Game Assistant, MAXE)
- Refresh rate: Motorola setting keys (game rate, overheat caps, per-app limits, etc.) are turned into `DisplayModeDirector` votes with the stock CN priority order (`org.avr.gsi.AvrDisplay`). A Game Assistant rate locks both the physical and the render rate
- SELinux: game assistant domain (`moto_gamemode_app`) and service label of the transplanted services (`mot_system_service`) as on stock; `system_server` may write CPU frequency caps (stock rule)
- Start guard: `persist.sys.avr.moto.bootfail` counts starts where `system_server` ended within 3 minutes of boot; at 2 the game features stay off. A normal power off / reboot (`ACTION_SHUTDOWN`) resets it to 0

#### Repair tool ("AVR repair tool" in `AvrBatterySettings` + `org.avr.gsi.AvrRepair`)
- Own launcher icon. Shows the state of the system side of the fixes, game features (services, apps), current refresh rate, LTPO, current burn-in offsets, battery protection, bypass charging, NFC, camera (ultra-wide setting), fingerprint, and `gpuservice`, with the number of items that need attention
- Repairs: clear the game feature start guard (`persist.sys.avr.moto.bootfail` / `persist.sys.avr.moto.disable` to 0), reset display settings (remove `avr_ltpo_idle` / `avr_bar_burnin`), reboot
- The app writes a command to `Settings.Global` `avr_repair_cmd`; `system_server` runs it and writes the result to `avr_repair_status`. No root
- Japanese on a Japanese system, English for every other language

#### Battery (`AvrBatterySettings` + `org.avr.gsi.AvrBypassCharge`)
- Settings → Battery → Battery protection: charge limit (50–95%) through the stock HAL `motorola.hardware.health.IMotoHealth.setChgLimits` (all the time / scheduled)
- Settings → Battery → Bypass charging: request to the stock arbiter `moto_extend_service.setDirectPowerSupplyStatus` (same path as Game Assistant). Includes a Quick Settings tile
- Bypass charging on the hardware side: the charger node `direct_power_supply` written by `hal_mothealth_default` has no label in the vendor policy (on stock the CN product policy that a GSI replaces labels it). A `genfscon` rule assigns it `vendor_sysfs_battery_supply`, which the HAL already has rw access to
- Both pages in 22 languages

#### Display
- LTPO: AOSP 24–120 Hz VRR as is; only when the screen is completely still for 2 s (SDE driver `retire_frame_event`) the panel's special idle mode is used (the panel runs at 1 Hz; kernel log `actual=1`). A new frame or a touch goes straight back. The GSI SurfaceFlinger treats that mode as 120 Hz, so the refresh rate overlay keeps showing 120
- Brightness: `DisplayDeviceConfig` (manual 3–600 nit, HBM 1850 nit) and a brightness RRO, no HLG double gamma, FOSS/CABC off
- SurfaceFlinger: vendor VSYNC work durations, client composition cache, HWC composition strategy prediction, unsignaled latch
- Burn-in protection: AOSP `config_enableBurnInProtection` set to `true` in the device RRO (framework). SystemUI slowly shifts the status bar, navigation bar, and AOD / lock screen elements, and the whole screen is shifted while dozing (no stock parts involved)
- Status bar / navigation bar / lock screen burn-in protection (`org.avr.gsi.AvrBurnIn`, independent of the ROM's SystemUI): `system_server` moves the window surfaces (`WindowState` `SurfaceControl`, through the window's pending transaction, in order with WindowManager's own updates) of the status bar and the navigation bar (gesture handle included) a little every minute: `x ±3 px`, `y 2 px` towards the screen edge. While the lock screen is showing, the notification shade window moves the same way and goes back on unlock. Layout, insets, and touch areas do not change. `settings put global avr_bar_burnin 0` turns it off

#### Camera
- Motorola camera (`MotCamera5`, AI color tone, post-processing libraries) as a privileged app in the Motorola camera domain (`moto_camera_app`), as on stock
- Ultra-wide camera: the camera HAL picks a CTS configuration (no ultra-wide) when it detects a GSI; `ro.vendor.qti.va_aosp.support=1` is set as on stock

#### NFC
- SELinux fix so the NXP NFC HAL can read its chip config name (`persist.vendor.nfc.config_file_name`); the GSI platform policy gives that property another label

#### Audio and telephony
- QTI audio extension (`IHalAdapterVendorExtension`) hosted on the system side
- IMS SMS version (`devfix_smsver`), forced post-boot IMS re-registration (`devfix_smsreg` — disabled by default in this fork, see [Section 2.3](#23-changes-by-feature)), and `qcril` ATEL SMS receive (`avratel.jar` and `DevfixAtelRRO.apk` for `com.android.phone`)
- BT A2DP offload settings
- Mobile network: `ro.telephony.default_network=26,26` (NR/LTE/GSM/WCDMA, as on stock) and `org.avr.gsi.AvrNetFix` (restores LTE in the `POWER` allowed network mask only if LTE is missing). Both are kept intact in this fork: `26,26` is still required so the default user network mode (`REASON_USER`) does not fall back to 3G (`WCDMA_PREF`) on a clean flash, while `AvrNetFix` acts as a no-op on Doze-off bases that already include the `Smart5gService` / `Phone.java` LTE mask fixes

### 1.5 Parts Taken from Stock Firmware
The apps, jars, libraries, and configuration files listed above are taken from the `system` / `system_ext` / `product` partitions of the stock CN firmware `W3WWL36.65-48-7` (Motorola camera: `W3WW36.65-25-3-4`). This repository does not point to where those files are distributed.

---

## 2. Fork Modifications

Changes added on top of Rakkashin's patch set in this fork: **4 added files**, **1 additional smali hook** in `services.jar` (14 hooks total), and **1 appended property** in `product/etc/build.prop` (87 verified files in total including `services.jar`). No extra SELinux rules or root privileges are required.

### 2.1 Added Files (4 files)
- `/system/product/overlay/AvrIwlanOverlay.apk`
- `/system/product/etc/sysconfig/hiddenapi-whitelist-qtidataservices.xml`
- `/system/product/etc/sysconfig/powersave-whitelist-qtidataservices.xml`
- `/system/product/overlay/AvrWifiHotspotOverlay.apk`

### 2.2 Changes to Existing Files
- **`/system/framework/services.jar`** (hook 14/14):
  - `com.android.server.permission.access.permission.AppIdPermissionPolicy.shouldGrantPermissionBySignature`: returns `true` exclusively when `PackageState.isVendor()` is `true`, `packageName` is `com.qualcomm.qti.cne`, and the requested permission is one of the 6 signature/privileged permissions required by vendor CNE on GSI (where `/vendor` and `/system` have different platform signing keys):
    - `android.permission.MAINLINE_NETWORK_STACK`
    - `android.permission.CONNECTIVITY_USE_RESTRICTED_NETWORKS`
    - `android.permission.READ_PRIVILEGED_PHONE_STATE`
    - `android.permission.INTERACT_ACROSS_USERS`
    - `android.permission.PACKET_KEEPALIVE_OFFLOAD`
    - `android.permission.PACKAGE_USAGE_STATS`
- **`/system/product/etc/build.prop`**:
  - Appends `persist.sys.devfix_smsreg.disable=true`

### 2.3 Changes by Feature

#### Native Qualcomm VoWiFi (IWLAN / CNE)
- **`AvrIwlanOverlay.apk`** (`android.overlay.AvrIwlan`, static RRO targeting `android`, priority `700`): points AOSP telephony IWLAN and Qualified Networks Service bindings to the vendor Qualcomm IWLAN service (`vendor.qti.iwlan`) instead of the AOSP fallback:
  - `config_wlan_data_service_package` = `vendor.qti.iwlan`
  - `config_wlan_network_service_package` = `vendor.qti.iwlan`
  - `config_qualified_networks_service_package` = `vendor.qti.iwlan`
- **`hiddenapi-whitelist-qtidataservices.xml`**: grants non-SDK (hidden API) access to `com.qualcomm.qti.cne` and `vendor.qti.iwlan`, required by the vendor Qualcomm IWLAN/CNE stack on Android 16 GSI.
- **`powersave-whitelist-qtidataservices.xml`**: adds `vendor.qti.iwlan`, `com.qualcomm.qti.cne`, and `org.codeaurora.ims` to the Doze power-save (`allow-in-power-save`) and background data (`allow-in-data-usage-save`) whitelists so Deep Doze does not block IMS/IWLAN reconnection after tunnel rekey drops.
- **`AppIdPermissionPolicy.shouldGrantPermissionBySignature` hook**: grants the 6 vendor CNE signature permissions listed in [Section 2.2](#22-changes-to-existing-files) so `com.qualcomm.qti.cne` can manage restricted networks and NAT-T keepalive offload for VoWiFi.

#### Wi-Fi 6E (6 GHz) & WPA3 Hotspot
- **`AvrWifiHotspotOverlay.apk`** (`com.android.wifi.resources.overlay.AvrHotspot`, static RRO targeting `com.android.wifi.resources` / `WifiCustomization`, priority `700`): enables WPA3-Personal (SAE) SoftAP and 6 GHz / Wi-Fi 6E support in the Wi-Fi framework resources:
  - `config_wifi_softap_sae_supported` = `true`
  - `config_wifi6ghzSupport` = `true`
  - `config_wifiSoftap6ghzSupported` = `true`
  - `config_wifiSoftap6gChannelList` = `1-233`

#### Adjustment to Upstream IMS SMS Fix (`devfix_smsreg`)
- **`persist.sys.devfix_smsreg.disable=true`** in `/system/product/etc/build.prop`:
  - Disables upstream `devfix_smsreg` (`/system/bin/devfix-sms-reg.sh`), which otherwise forces `ctl.restart vendor.imsdaemon` at `sys.boot_completed=1`.
  - Reason: the early `devfix_smsver` service (`/system/bin/devfix-sms-version.sh`) already starts as soon as `vendor.imsdaemon` comes up and sets the SMS version before the first IMS registration; forcing a later `vendor.imsdaemon` restart tears down active native Qualcomm IWLAN (VoWiFi) tunnels.
  - `devfix_smsver`, `avratel.jar`, and `DevfixAtelRRO.apk` remain enabled untouched.
  - To re-enable `devfix_smsreg` at runtime if a specific carrier fails to receive incoming SMS (requires root):
```sh
adb shell su -c 'setprop persist.sys.devfix_smsreg.disable false' && adb reboot
```

---

## 3. Appendix: Appended Content

### `/system/system_ext/etc/selinux/system_ext_sepolicy.cil` *(upstream — Rakkashin)*
```lisp
;; devfix: vendor imsdaemon -> IMS SMS fix listener (devfix_smsver, phhsu_daemon)
(allow vendor_ims_service phhsu_daemon (binder (call transfer)))
(allow vendor_ims_service phhsu_daemon (fd (use)))
;; devfix: let the IMS app (org.codeaurora.ims, radio domain) read the
;; vendor IMS properties. A boot log shows an ENFORCING denial
;;   radio -> vendor_ims_prop : file { read }   at org.codeaurora.ims start,
;; so the IMS app falls back to defaults for some IMS config - a likely
;; reason the MmTel SMS implementation is never wired up (the framework
;; never calls getSmsImplementation -> no MT-SMS over IMS). Both types are
;; proven to exist by that very denial, so this compiles. avr/Qualcomm.
(allow radio vendor_ims_prop (file (read open getattr map ioctl)))
;; devfix: Motorola camera domain, reproduced from stock AVR
;;   product  motorola/security/sepolicy/product/private/moto_camera_app.te
;;   system_ext motoappdomain rules (service lookup, gpuservice)
;; The vendor policy already grants moto_camera_app_202504: hal_camera_client,
;; hal_motopp_client (post-processing HAL), dspmanager/perf clients, xdsp device.
;; Rules that name stock-only Motorola system types (mot_radio_service,
;; mot_system_service, moto_df_prop) are left out: those types do not exist here.
(type moto_camera_app)
(roletype object_r moto_camera_app)
(typeattributeset moto_camera_app_202504 (moto_camera_app))
(typeattributeset domain (moto_camera_app))
(typeattributeset appdomain (moto_camera_app))
(typeattributeset netdomain (moto_camera_app))
(typeattributeset bluetoothdomain (moto_camera_app))
(typeattributeset coredomain (moto_camera_app))
(type moto_camera_app_userfaultfd)
(roletype object_r moto_camera_app_userfaultfd)
(typetransition moto_camera_app tmpfs file appdomain_tmpfs)
(allow moto_camera_app moto_camera_app_userfaultfd (anon_inode (ioctl read create)))
(allow moto_camera_app appdomain_tmpfs (file (ioctl read write getattr map execute)))
(allowx moto_camera_app appdomain_tmpfs (ioctl file ((range 0x7701 0x770b))))
(typetransition moto_camera_app moto_camera_app anon_inode "[userfaultfd]" moto_camera_app_userfaultfd)
(allow moto_camera_app app_api_service (service_manager (find)))
(allow moto_camera_app system_api_service (service_manager (find)))
(allow moto_camera_app audioserver_service (service_manager (find)))
(allow moto_camera_app cameraserver_service (service_manager (find)))
(allow moto_camera_app drmserver_service (service_manager (find)))
(allow moto_camera_app mediadrmserver_service (service_manager (find)))
(allow moto_camera_app mediaextractor_service (service_manager (find)))
(allow moto_camera_app mediametrics_service (service_manager (find)))
(allow moto_camera_app mediaserver_service (service_manager (find)))
(allow moto_camera_app network_watchlist_service (service_manager (find)))
(allow moto_camera_app nfc_service (service_manager (find)))
(allow moto_camera_app oem_lock_service (service_manager (find)))
(allow moto_camera_app persistent_data_block_service (service_manager (find)))
(allow moto_camera_app radio_service (service_manager (find)))
(allow moto_camera_app recovery_service (service_manager (find)))
(allow moto_camera_app thermal_service (service_manager (find)))
(allow moto_camera_app vr_manager_service (service_manager (find)))
(allow moto_camera_app gpu_service (service_manager (find)))
(allow moto_camera_app system_app_data_file (file (read write getattr)))
(allow moto_camera_app gpuservice (binder (call transfer)))
(allow gpuservice moto_camera_app (binder (transfer)))
(allow moto_camera_app gpuservice (fd (use)))
(allow moto_camera_app privapp_data_file (file (execute)))
;; devfix: Motorola game assistant domain moto_gamemode_app (stock CN product/system_ext policy)
(typeattributeset moto_gamemode_app_202504 (moto_gamemode_app))
(typeattributeset domain (moto_gamemode_app))
(typeattributeset appdomain (moto_gamemode_app))
(typeattributeset netdomain (moto_gamemode_app))
(typeattributeset bluetoothdomain (moto_gamemode_app))
(typeattributeset coredomain (moto_gamemode_app))
(type moto_gamemode_app)
(roletype object_r moto_gamemode_app)
(type moto_gamemode_app_userfaultfd)
(roletype object_r moto_gamemode_app_userfaultfd)
(typetransition moto_gamemode_app tmpfs file appdomain_tmpfs)
(allow moto_gamemode_app moto_gamemode_app_userfaultfd (anon_inode (ioctl read create)))
(allow moto_gamemode_app appdomain_tmpfs (file (ioctl read write getattr map execute)))
(allowx moto_gamemode_app appdomain_tmpfs (ioctl file ((range 0x7701 0x770b))))
(allow moto_gamemode_app proc_stat (file (ioctl read getattr lock map open watch watch_reads)))
(typetransition moto_gamemode_app moto_gamemode_app anon_inode "[userfaultfd]" moto_gamemode_app_userfaultfd)
(allow moto_gamemode_app app_api_service (service_manager (find)))
(allow moto_gamemode_app system_api_service (service_manager (find)))
(allow moto_gamemode_app audioserver_service (service_manager (find)))
(allow moto_gamemode_app cameraserver_service (service_manager (find)))
(allow moto_gamemode_app drmserver_service (service_manager (find)))
(allow moto_gamemode_app mediadrmserver_service (service_manager (find)))
(allow moto_gamemode_app mediaextractor_service (service_manager (find)))
(allow moto_gamemode_app mediametrics_service (service_manager (find)))
(allow moto_gamemode_app mediaserver_service (service_manager (find)))
(allow moto_gamemode_app network_watchlist_service (service_manager (find)))
(allow moto_gamemode_app nfc_service (service_manager (find)))
(allow moto_gamemode_app oem_lock_service (service_manager (find)))
(allow moto_gamemode_app persistent_data_block_service (service_manager (find)))
(allow moto_gamemode_app radio_service (service_manager (find)))
(allow moto_gamemode_app recovery_service (service_manager (find)))
(allow moto_gamemode_app thermal_service (service_manager (find)))
(allow moto_gamemode_app vr_manager_service (service_manager (find)))
(allow moto_gamemode_app gpu_service (service_manager (find)))
(allow moto_gamemode_app system_app_data_file (file (read write getattr)))
(allow moto_gamemode_app gpuservice (binder (call transfer)))
(allow moto_gamemode_app gpuservice (fd (use)))
(allow moto_gamemode_app privapp_data_file (file (execute)))
(allow gpuservice moto_gamemode_app (binder (transfer)))
;; devfix: Motorola system services (stock label mot_system_service) published by the transplanted CN services
(type mot_system_service)
(roletype object_r mot_system_service)
(typeattributeset mot_system_service_202504 (mot_system_service))
(typeattributeset system_server_service (mot_system_service))
(typeattributeset service_manager_type (mot_system_service))
(allow priv_app mot_system_service (service_manager (find)))
(allow platform_app mot_system_service (service_manager (find)))
(allow system_app mot_system_service (service_manager (find)))
(allow audioserver mot_system_service (service_manager (find)))
(allow cameraserver mot_system_service (service_manager (find)))
(allow radio mot_system_service (service_manager (find)))
(allow permissioncontroller_app mot_system_service (service_manager (find)))
(allow moto_gamemode_app mot_system_service (service_manager (find)))
(allow moto_camera_app mot_system_service (service_manager (find)))
(allow system_server mot_system_service (service_manager (find)))
(allow shell mot_system_service (service_manager (find)))
(allow system_server mot_system_service (service_manager (add find)))
;; devfix: the CN perf services (PerfHelper) cap CPU frequencies by writing scaling_max/min_freq (stock CN system_ext rule)
(allow system_server sysfs_devices_system_cpu (file (write)))
;; devfix: the GSI plat policy labels persist.vendor.nfc.config_file_name vendor_persist_nfc_prop (stock: the vendor
;; vendor_mot_nfc_prop prefix); the NXP HAL then cannot read which chip config to load (no RF tuning: cards never detected)
(allow hal_nfc_server vendor_persist_nfc_prop (file (read getattr map open)))
;; devfix: bypass charging. The Moto health HAL (setDPSEnabled) writes the charger's direct_power_supply node, which the
;; avr vendor policy leaves as plain sysfs (stock labels it in the CN product policy that a GSI replaces). Give it the
;; battery supply label the HAL already has rw on (vendor_sysfs_battery_supply), so bypass from settings / the game
;; assistant reaches the hardware again.
(genfscon sysfs "/devices/platform/soc/soc:pmic-glink/soc:pmic-glink:battery-charger/direct_power_supply" (u object_r vendor_sysfs_battery_supply ((s0) (s0))))
```

### `/system/system_ext/etc/selinux/system_ext_property_contexts` *(upstream — Rakkashin)*
```text
ro.product.device.canonical u:object_r:build_prop:s0 exact string
ro.camera.cfa.packagelist u:object_r:build_prop:s0 exact string
ro.product.name.canonical u:object_r:build_prop:s0 exact string
```

### `/system/system_ext/etc/selinux/system_ext_seapp_contexts` *(upstream — Rakkashin)*
```text
user=_app isPrivApp=true seinfo=common2 domain=moto_camera_app name=com.motorola.camera5 type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common2 domain=moto_camera_app name=com.motorola.camera5:* type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common domain=moto_gamemode_app name=com.motorola.game.service type=app_data_file levelFrom=user
user=_app isPrivApp=true seinfo=common2 domain=moto_gamemode_app name=com.motorola.game.service type=app_data_file levelFrom=user
```

### `/system/system_ext/etc/selinux/system_ext_service_contexts` *(upstream — Rakkashin)*
```text
android.media.audio.IHalAdapterVendorExtension/default   u:object_r:audioserver_service:s0
moto_perf                                 u:object_r:mot_system_service:s0
moto_extend_service                       u:object_r:mot_system_service:s0
moto_input_manager_proxy_service          u:object_r:mot_system_service:s0
zuimode                                   u:object_r:mot_system_service:s0
moto_maxe_sensing                         u:object_r:mot_system_service:s0
avr_moto                                  u:object_r:mot_system_service:s0
```

### `/system/product/etc/build.prop` *(upstream — Rakkashin + fork)*
```ini
# --- Upstream (Rakkashin) ---
# devfix: AVR display tuning (avr-brightness-fix / SF Frame Timing Only modules)
sys.brightness.disable_gamma_conversion=true
ro.vendor.display.foss=0
vendor.display.foss.config=0
debug.sf.use_phase_offsets_as_durations=1
debug.sf.disable_client_composition_cache=0
debug.sf.predict_hwc_composition_strategy=1
debug.sf.latch_unsignaled=1
# stock system build.prop: Qualcomm value-add framework present. The camera HAL (chi override,
# isRunningWithVendorEnhancedFramework) otherwise picks avr_mot_cam_cts.xml and hides the ultra-wide camera
ro.vendor.qti.va_aosp.support=1
# devfix: default network mode NR/LTE/GSM/WCDMA (stock). Unset, the fallback is WCDMA_PREF (3G); a smart-5G
# service then stores a POWER network mask without LTE and the modem stays on 3G / H+
ro.telephony.default_network=26,26

# --- Fork ---
# custom (avr): disable devfix_smsreg forced vendor.imsdaemon restart at boot_completed.
# Early devfix_smsver already sets SMS version before first IMS registration;
# forcing ctl.restart vendor.imsdaemon tears down active native Qualcomm IWLAN
# (VoWiFi) tunnels. Re-enable if a carrier fails to receive SMS:
#   adb shell su -c 'setprop persist.sys.devfix_smsreg.disable false' && adb reboot
persist.sys.devfix_smsreg.disable=true
```

### `/system/product/etc/sysconfig/hiddenapi-whitelist-qtidataservices.xml` *(fork)*
```xml
<?xml version="1.0" encoding="utf-8"?>
<config>
    <hidden-api-whitelisted-app package="com.qualcomm.qti.cne" />
    <hidden-api-whitelisted-app package="vendor.qti.iwlan" />
</config>
```

### `/system/product/etc/sysconfig/powersave-whitelist-qtidataservices.xml` *(fork)*
```xml
<?xml version="1.0" encoding="utf-8"?>
<config>
    <allow-in-power-save package="vendor.qti.iwlan" />
    <allow-in-data-usage-save package="vendor.qti.iwlan" />
    <allow-in-power-save package="com.qualcomm.qti.cne" />
    <allow-in-data-usage-save package="com.qualcomm.qti.cne" />
    <allow-in-power-save package="org.codeaurora.ims" />
    <allow-in-data-usage-save package="org.codeaurora.ims" />
</config>
```
