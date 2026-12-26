import os, re, glob, sys

smali_root = sys.argv[1]

def find_file(rel):
    hits = glob.glob(os.path.join(smali_root, 'classes*', rel))
    assert len(hits) == 1, f'Expected 1 file for {rel}, found {hits}'
    return hits[0]

def patch_method(path, method_sig, transform, label):
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    pattern = re.compile(
        r'(^' + re.escape(method_sig) + r'\n.*?\n\.end method)',
        re.MULTILINE | re.DOTALL
    )
    matches = list(pattern.finditer(text))
    assert len(matches) == 1, f'[{label}] Expected 1 match for {method_sig} in {path}, found {len(matches)}'
    old_block = matches[0].group(1)
    new_block = transform(old_block)
    assert new_block != old_block, f'[{label}] Patch produced no change!'
    new_text = text[:matches[0].start(1)] + new_block + text[matches[0].end(1):]
    with open(path, 'w', encoding='utf-8') as f:
        f.write(new_text)
    print(f'OK [{label}] -> {os.path.relpath(path, smali_root)}')

def insert_after_registers(block, snippet):
    m = re.search(r'^(\s*\.registers\s+)(\d+)\s*$', block, re.MULTILINE)
    assert m, 'Could not find .registers directive'
    return block[:m.end()] + '\n\n' + snippet.strip('\n') + block[m.end():]

def bump_and_insert_after(anchor, snippet):
    def _tr(block):
        m = re.search(r'^(\s*\.registers\s+)(\d+)\s*$', block, re.MULTILINE)
        assert m, 'No .registers'
        block = block[:m.start()] + f'{m.group(1)}{int(m.group(2))+1}' + block[m.end():]
        cnt = block.count(anchor)
        assert cnt == 1, f'Expected 1 anchor {anchor!r}, found {cnt}'
        return block.replace(anchor, anchor + '\n\n' + snippet.strip('\n'), 1)
    return _tr

# 1-3. FingerprintService$1
fp = find_file('com/android/server/biometrics/sensors/fingerprint/FingerprintService$1.smali')

patch_method(
    fp,
    '.method public onPointerDown(JILandroid/hardware/biometrics/fingerprint/PointerContext;)V',
    bump_and_insert_after(
        '    invoke-super {p0}, Landroid/hardware/fingerprint/IFingerprintService$Stub;->onPointerDown_enforcePermission()V',
        '''    invoke-static/range {p0 .. p4}, Lorg/avr/gsi/AvrFingerprintBridge;->onPointerDown(Ljava/lang/Object;JILjava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_avr_down

    return-void

    :cond_avr_down'''
    ),
    '1/13 FingerprintService$1.onPointerDown'
)

patch_method(
    fp,
    '.method public onPointerUp(JILandroid/hardware/biometrics/fingerprint/PointerContext;)V',
    bump_and_insert_after(
        '    invoke-super {p0}, Landroid/hardware/fingerprint/IFingerprintService$Stub;->onPointerUp_enforcePermission()V',
        '''    invoke-static/range {p0 .. p4}, Lorg/avr/gsi/AvrFingerprintBridge;->onPointerUp(Ljava/lang/Object;JILjava/lang/Object;)Z

    move-result v0

    if-eqz v0, :cond_avr_up

    return-void

    :cond_avr_up'''
    ),
    '2/13 FingerprintService$1.onPointerUp'
)

patch_method(
    fp,
    '.method public onUdfpsUiEvent(IJI)V',
    bump_and_insert_after(
        '    invoke-super {p0}, Landroid/hardware/fingerprint/IFingerprintService$Stub;->onUdfpsUiEvent_enforcePermission()V',
        '''    invoke-static {p0, p1, p4}, Lorg/avr/gsi/AvrFingerprintBridge;->suppressUiReady(Ljava/lang/Object;II)Z

    move-result v0

    if-eqz v0, :cond_avr_ui

    return-void

    :cond_avr_ui'''
    ),
    '3/13 FingerprintService$1.onUdfpsUiEvent'
)

# 4-6. ActivityManagerService
ams = find_file('com/android/server/am/ActivityManagerService.smali')

patch_method(
    ams,
    '.method public static checkComponentPermission(Ljava/lang/String;IIIIZ)I',
    lambda b: insert_after_registers(b, '''    invoke-static {p0, p2}, Lorg/avr/gsi/AvrFingerprintBridge;->grantedFor(Ljava/lang/String;I)Z

    move-result v0

    if-eqz v0, :cond_avr_perm

    const/4 v0, 0x0

    return v0

    :cond_avr_perm'''),
    '4/13 AMS.checkComponentPermission'
)

patch_method(
    ams,
    '.method public final bindServiceInstance(Landroid/app/IApplicationThread;Landroid/os/IBinder;Landroid/content/Intent;Ljava/lang/String;Landroid/app/IServiceConnection;JLjava/lang/String;ZILjava/lang/String;Landroid/app/IApplicationThread;Ljava/lang/String;I)I',
    lambda b: insert_after_registers(b, '    invoke-static/range {p3 .. p3}, Lorg/avr/gsi/AvrFingerprintBridge;->redirectService(Ljava/lang/Object;)V'),
    '5/13 AMS.bindServiceInstance'
)

patch_method(
    ams,
    '.method public startService(Landroid/app/IApplicationThread;Landroid/content/Intent;Ljava/lang/String;ZLjava/lang/String;Ljava/lang/String;I)Landroid/content/ComponentName;',
    lambda b: insert_after_registers(b, '    invoke-static/range {p2 .. p2}, Lorg/avr/gsi/AvrFingerprintBridge;->fixServiceIntent(Ljava/lang/Object;)V'),
    '6/13 AMS.startService'
)

# 7. PowerManagerService$BinderService
pms = find_file('com/android/server/power/PowerManagerService$BinderService.smali')

def patch_pms(block):
    pat = re.compile(
        r'(invoke-virtual \{v0, v1\}, Landroid/content/Context;->checkCallingOrSelfPermission\(Ljava/lang/String;\)I\s+move-result v0\s+)(if-eqz v0, (:cond_[0-9a-f]+))'
    )
    ms = list(pat.finditer(block))
    assert len(ms) == 1, f'PMS pattern matches: {len(ms)}'
    lbl = ms[0].group(3)
    rep = (
        ms[0].group(1)
        + 'invoke-static {}, Lorg/avr/gsi/AvrFingerprintBridge;->allowPowerSaverCaller()Z\n\n'
        + '    move-result v2\n\n'
        + f'    if-nez v2, {lbl}\n\n'
        + '    ' + ms[0].group(2)
    )
    return block[:ms[0].start()] + rep + block[ms[0].end():]

patch_method(
    pms,
    '.method public setPowerSaveModeEnabled(Z)Z',
    patch_pms,
    '7/13 PowerManagerService$BinderService.setPowerSaveModeEnabled'
)

# 8-11. PhoneWindowManager
pwm = find_file('com/android/server/policy/PhoneWindowManager.smali')

patch_method(
    pwm,
    '.method public checkAddPermission(IZLjava/lang/String;[II)I',
    lambda b: insert_after_registers(b, '''    invoke-static/range {p1 .. p3}, Lorg/avr/gsi/AvrFingerprintBridge;->allowGameWindow(IZLjava/lang/String;)Z

    move-result v0

    if-eqz v0, :cond_avr_win

    const/4 v0, -0x1

    const/4 v1, 0x0

    aput v0, p4, v1

    const/4 v0, 0x0

    return v0

    :cond_avr_win'''),
    '8/13 PhoneWindowManager.checkAddPermission'
)

patch_method(
    pwm,
    '.method public interceptKeyBeforeQueueing(Landroid/view/KeyEvent;I)I',
    lambda b: insert_after_registers(b, '''    invoke-static/range {p1 .. p1}, Lorg/avr/gsi/AvrFingerprintBridge;->onFodKey(Landroid/view/KeyEvent;)Z

    move-result v0

    if-eqz v0, :cond_avr_fod

    const/4 v0, 0x0

    return v0

    :cond_avr_fod'''),
    '9/13 PhoneWindowManager.interceptKeyBeforeQueueing'
)

patch_method(
    pwm,
    '.method public systemBooted()V',
    lambda b: insert_after_registers(b, '    invoke-static/range {p0 .. p0}, Lorg/avr/gsi/AvrFingerprintBridge;->start(Ljava/lang/Object;)V'),
    '10/13 PhoneWindowManager.systemBooted'
)

def patch_recents(block):
    pat = re.compile(
        r'(sget-object (v\d+), Lorg/lineageos/internal/util/DeviceKeysConstants\$Action;->)LAST_APP(:Lorg/lineageos/internal/util/DeviceKeysConstants\$Action;\s+iput-object \2, p0, Lcom/android/server/policy/PhoneWindowManager;->mAppSwitchDoubleTapAction:Lorg/lineageos/internal/util/DeviceKeysConstants\$Action;)'
    )
    ms = list(pat.finditer(block))
    assert len(ms) == 1, f'Recents pattern matches: {len(ms)}'
    return block[:ms[0].start()] + ms[0].group(1) + 'NOTHING' + ms[0].group(3) + block[ms[0].end():]

patch_method(
    pwm,
    '.method public final updateKeyAssignments()V',
    patch_recents,
    '11/13 PhoneWindowManager.updateKeyAssignments'
)

# 12-13. WindowManagerService
wms = find_file('com/android/server/wm/WindowManagerService.smali')

patch_method(
    wms,
    '.method public addWindow(Lcom/android/server/wm/Session;Landroid/view/IWindow;Landroid/view/WindowManager$LayoutParams;IIIILandroid/view/InputChannel;Landroid/view/WindowRelayoutResult;)I',
    lambda b: insert_after_registers(b, '    invoke-static/range {p3 .. p3}, Lorg/avr/gsi/AvrFingerprintBridge;->fixWindowType(Ljava/lang/Object;)V'),
    '12/13 WMS.addWindow'
)

patch_method(
    wms,
    '.method public relayoutWindow(Lcom/android/server/wm/Session;Landroid/view/IWindow;Landroid/view/WindowManager$LayoutParams;IIIIIILandroid/view/WindowRelayoutResult;Landroid/view/SurfaceControl;)I',
    lambda b: insert_after_registers(b, '    invoke-static/range {p3 .. p3}, Lorg/avr/gsi/AvrFingerprintBridge;->fixWindowType(Ljava/lang/Object;)V'),
    '13/13 WMS.relayoutWindow'
)

# 14. AppIdPermissionPolicy — grant 6 signature/privileged perms to vendor com.qualcomm.qti.cne (VoWiFi/CNE)
perm_policy = find_file('com/android/server/permission/access/permission/AppIdPermissionPolicy.smali')

cne_sig_snippet = """
    invoke-interface {p2}, Lcom/android/server/pm/pkg/PackageState;->isVendor()Z

    move-result v0

    if-eqz v0, :avr_cne_skip

    invoke-interface {p2}, Lcom/android/server/pm/pkg/PackageState;->getPackageName()Ljava/lang/String;

    move-result-object v0

    const-string v1, "com.qualcomm.qti.cne"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v0

    if-eqz v0, :avr_cne_skip

    invoke-virtual {p3}, Lcom/android/server/permission/access/permission/Permission;->getPermissionInfo()Landroid/content/pm/PermissionInfo;

    move-result-object v0

    iget-object v0, v0, Landroid/content/pm/PermissionInfo;->name:Ljava/lang/String;

    const-string v1, "android.permission.MAINLINE_NETWORK_STACK"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :avr_cne_grant

    const-string v1, "android.permission.CONNECTIVITY_USE_RESTRICTED_NETWORKS"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :avr_cne_grant

    const-string v1, "android.permission.READ_PRIVILEGED_PHONE_STATE"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :avr_cne_grant

    const-string v1, "android.permission.INTERACT_ACROSS_USERS"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :avr_cne_grant

    const-string v1, "android.permission.PACKET_KEEPALIVE_OFFLOAD"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-nez v1, :avr_cne_grant

    const-string v1, "android.permission.PACKAGE_USAGE_STATS"

    invoke-virtual {v1, v0}, Ljava/lang/String;->equals(Ljava/lang/Object;)Z

    move-result v1

    if-eqz v1, :avr_cne_skip

    :avr_cne_grant
    const/4 v0, 0x1

    return v0

    :avr_cne_skip
"""

patch_method(
    perm_policy,
    '.method public final shouldGrantPermissionBySignature(Lcom/android/server/permission/access/MutateStateScope;Lcom/android/server/pm/pkg/PackageState;Lcom/android/server/permission/access/permission/Permission;)Z',
    lambda b: insert_after_registers(b, cne_sig_snippet),
    '14/14 AppIdPermissionPolicy.shouldGrantPermissionBySignature (CneApp)'
)

print('ALL 14 PATCHES APPLIED AND VERIFIED!')
