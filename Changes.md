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
- `FingerprintService$1.onUdfpsUiEvent`: `UI_READY` is not sent (as on stock `avr`) - `PhoneWindowManager.interceptKeyBeforeQueueing`: FOD keys (281/280) of the Goodix panel and the AI key (`KEYCODE_SEARCH`) - `PhoneWindowManager.systemBooted`: starts the bridge (screen-off fingerprint, display control, battery control, transplanted services) - `PhoneWindowManager.checkAddPermission`: lets the Motorola game apps add the game toolbar overlay window - `PhoneWindowManager.updateKeyAssignments`: LineageOS default "double-tap recents = last app" changed to "none" (removes the 300 ms wait on every single press; can be set again in settings) - `PowerManagerService$BinderService.setPowerSaveModeEnabled`: MAXE / Game Assistant may switch battery saver (stock grants `DEVICE_POWER` through the CN platform signature)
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
- `/system/system_
