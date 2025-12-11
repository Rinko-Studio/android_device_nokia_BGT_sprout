#!/usr/bin/env -S PYTHONPATH=../../../tools/extract-utils python3
#
# SPDX-FileCopyrightText: 2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

from extract_utils.fixups_blob import (
    blob_fixup,
    blob_fixups_user_type,
)
from extract_utils.fixups_lib import (
    lib_fixup_remove,
    lib_fixups,
    lib_fixups_user_type,
)
from extract_utils.main import (
    ExtractUtils,
    ExtractUtilsModule,
)

namespace_imports = [
    'device/nokia/BGT_sprout',
    'hardware/qcom-caf/sm8250',
    'hardware/qcom-caf/wlan',
    'vendor/qcom/opensource/commonsys/display',
    'vendor/qcom/opensource/commonsys-intf/display',
    'vendor/qcom/opensource/dataservices',
    'vendor/qcom/opensource/display',
]


def lib_fixup_vendor_suffix(lib: str, partition: str, *args, **kwargs):
    return f'{lib}_{partition}' if partition == 'vendor' else None


lib_fixups: lib_fixups_user_type = {
    **lib_fixups,
    (
        'com.qualcomm.qti.dpm.api@1.0',
        'libmmosal',
        'vendor.qti.hardware.dsp@1.0',
        'vendor.qti.hardware.fm@1.0',
        'vendor.qti.imsrtpservice@3.0',
    ): lib_fixup_vendor_suffix,
    (
        'libOmxCore',
        'libc2dcolorconvert',
        'libgrallocutils',
        'libplatformconfig',
        'libril',
        'libwpa_client',
    ): lib_fixup_remove,
}

blob_fixups: blob_fixups_user_type = {
    'vendor/etc/seccomp_policy/atfwd@2.0.policy': blob_fixup()
        .add_line_if_missing('gettid: 1'),
    ('vendor/lib/hw/audio.primary.lito.so', 'vendor/lib64/hw/audio.primary.lito.so', 'vendor/lib/hw/sound_trigger.primary.lito.so', 'vendor/lib64/hw/sound_trigger.primary.lito.so', 'vendor/lib/liba2dpoffload.so', 'vendor/lib64/liba2dpoffload.so', 'vendor/lib/libbatterylistener.so', 'vendor/lib64/libbatterylistener.so', 'vendor/lib/libcirrusspkrprot.so', 'vendor/lib64/libcirrusspkrprot.so', 'vendor/lib/libcomprcapture.so', 'vendor/lib64/libcomprcapture.so', 'vendor/lib/libexthwplugin.so', 'vendor/lib64/libexthwplugin.so', 'vendor/lib/libhdmiedid.so', 'vendor/lib64/libhdmiedid.so', 'vendor/lib/libhdmipassthru.so', 'vendor/lib64/libhdmipassthru.so', 'vendor/lib/libhfp.so', 'vendor/lib64/libhfp.so', 'vendor/lib/libsndmonitor.so', 'vendor/lib64/libsndmonitor.so', 'vendor/lib/libspkrprot.so', 'vendor/lib64/libspkrprot.so', 'vendor/lib/libssrec.so', 'vendor/lib64/libssrec.so'): blob_fixup()
        .replace_needed('libaudioroute.so', 'libaudioroute-v34.so'),
    ('vendor/lib/mediadrm/libwvdrmengine.so', 'vendor/lib64/mediadrm/libwvdrmengine.so', 'vendor/lib64/libwvhidl.so'): blob_fixup()
        .add_needed('libcrypto_shim.so'),
    ('vendor/lib/nfc_nci.nqx.default.hw.so', 'vendor/lib64/nfc_nci.nqx.default.hw.so'): blob_fixup()
        .add_needed('libbase_shim.so'),
    # EEPROMData: HMD's sunny_ov12d2q_wide_eeprom path writes 4 extra
    # settings per memory map entry that aren't counted when sizing
    # the settings (56 bytes each) and data (4 bytes each) arrays.
    # Scudo puts large blocks right before a guard page, so the
    # overflow segfaults. Grow the arrays to 280 and 32 bytes/entry.
    'vendor/lib64/hw/camera.qcom.so': blob_fixup()
        .sig_replace('99 01 00 34 1B 07 80 52 F6 CB 40 91', '99 01 00 34 1B 23 80 52 F6 CB 40 91')
        .sig_replace('D9 F6 7E D3 9C 43 05 91', 'D9 EA 7B D3 9C 43 05 91'),
    # FillLogicalCameraCaps() clears the first byte of the
    # android.logicalMultiCamera.physicalIds buffer after every
    # physical id it copies, so camera 5 reports "\0\0" "2\0"
    # instead of "0\0" "2\0". The framework splits that into an
    # empty physical id, which crashes CameraX apps. NOP the store.
    'vendor/lib64/hw/com.qti.chi.override.so': blob_fixup()
        .sig_replace('7B 63 00 91 7F 02 17 EB FF 43 03 39', '7B 63 00 91 7F 02 17 EB 1F 20 03 D5'),
    # RegisterIPostProcService() calls configureRpcThreadpool(4, true)
    # after the provider's binder threadpool is already started,
    # which aborts on R+ libhidlbase. NOP the call.
    'vendor/lib64/vendor.qti.hardware.camera.postproc@1.0-service-impl.so': blob_fixup()
        .sig_replace('80 00 80 52 21 00 80 52 27 0B 00 94', '80 00 80 52 21 00 80 52 1F 20 03 D5'),
    ('vendor/lib64/libdpps.so', 'vendor/lib64/liblearningmodule.so'): blob_fixup()
        .replace_needed('libtinyxml2.so', 'libtinyxml2-v34.so'),
}  # fmt: skip

module = ExtractUtilsModule(
    'BGT_sprout',
    'nokia',
    blob_fixups=blob_fixups,
    lib_fixups=lib_fixups,
    namespace_imports=namespace_imports,
)

if __name__ == '__main__':
    utils = ExtractUtils.device(module)
    utils.run()
