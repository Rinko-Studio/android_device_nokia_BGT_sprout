#!/bin/bash
#
# SPDX-FileCopyrightText: 2016 The CyanogenMod Project
# SPDX-FileCopyrightText: 2017-2024 The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

set -e

DEVICE=BGT_sprout
VENDOR=nokia

# Load extract_utils and do some sanity checks
MY_DIR="${BASH_SOURCE%/*}"
if [[ ! -d "${MY_DIR}" ]]; then MY_DIR="${PWD}"; fi

ANDROID_ROOT="${MY_DIR}/../../.."

export TARGET_ENABLE_CHECKELF=true

# If XML files don't have comments before the XML header, use this flag
# Can still be used with broken XML files by using blob_fixup
export TARGET_DISABLE_XML_FIXING=true

HELPER="${ANDROID_ROOT}/tools/extract-utils/extract_utils.sh"
if [ ! -f "${HELPER}" ]; then
    echo "Unable to find helper script at ${HELPER}"
    exit 1
fi
source "${HELPER}"

# Default to sanitizing the vendor folder before extraction
CLEAN_VENDOR=true

KANG=
SECTION=

while [ "${#}" -gt 0 ]; do
    case "${1}" in
        -n | --no-cleanup)
            CLEAN_VENDOR=false
            ;;
        -k | --kang)
            KANG="--kang"
            ;;
        -s | --section)
            SECTION="${2}"
            shift
            CLEAN_VENDOR=false
            ;;
        *)
            SRC="${1}"
            ;;
    esac
    shift
done

if [ -z "${SRC}" ]; then
    SRC="adb"
fi

function blob_fixup() {
    case "${1}" in
        vendor/lib64/hw/camera.qcom.so)
            [ "$2" = "" ] && return 0
            # EEPROMData: HMD's sunny_ov12d2q_wide_eeprom path writes 4 extra
            # settings per memory map entry that aren't counted when sizing
            # the settings (56 bytes each) and data (4 bytes each) arrays.
            # Scudo puts large blocks right before a guard page, so the
            # overflow segfaults. Grow the arrays to 280 and 32 bytes/entry.
            "${SIGSCAN}" -p "99 01 00 34 1B 07 80 52 F6 CB 40 91" -P "99 01 00 34 1B 23 80 52 F6 CB 40 91" -f "${2}"
            "${SIGSCAN}" -p "D9 F6 7E D3 9C 43 05 91" -P "D9 EA 7B D3 9C 43 05 91" -f "${2}"
            ;;
        vendor/etc/seccomp_policy/atfwd@2.0.policy)
            [ "$2" = "" ] && return 0
            grep -q "gettid: 1" "${2}" || echo "gettid: 1" >>"${2}"
            ;;
        vendor/lib64/vendor.qti.hardware.camera.postproc@1.0-service-impl.so)
            [ "$2" = "" ] && return 0
            # RegisterIPostProcService() calls configureRpcThreadpool(4, true)
            # after the provider's binder threadpool is already started,
            # which aborts on R+ libhidlbase. NOP the call.
            "${SIGSCAN}" -p "80 00 80 52 21 00 80 52 27 0B 00 94" -P "80 00 80 52 21 00 80 52 1F 20 03 D5" -f "${2}"
            ;;
        vendor/lib64/hw/com.qti.chi.override.so)
            [ "$2" = "" ] && return 0
            # FillLogicalCameraCaps() clears the first byte of the
            # android.logicalMultiCamera.physicalIds buffer after every
            # physical id it copies, so camera 5 reports "\0\0" "2\0"
            # instead of "0\0" "2\0". The framework splits that into an
            # empty physical id, which crashes CameraX apps. NOP the store.
            "${SIGSCAN}" -p "7B 63 00 91 7F 02 17 EB FF 43 03 39" -P "7B 63 00 91 7F 02 17 EB 1F 20 03 D5" -f "${2}"
            ;;
        vendor/lib/nfc_nci.nqx.default.hw.so | vendor/lib64/nfc_nci.nqx.default.hw.so)
            [ "$2" = "" ] && return 0
            "${PATCHELF}" --add-needed "libbase_shim.so" "${2}"
            ;;
        vendor/lib/mediadrm/libwvdrmengine.so | vendor/lib64/mediadrm/libwvdrmengine.so | vendor/lib64/libwvhidl.so)
            [ "$2" = "" ] && return 0
            "${PATCHELF}" --add-needed "libcrypto_shim.so" "${2}"
            ;;
        *)
            return 1
            ;;
    esac

    return 0
}

function blob_fixup_dry() {
    blob_fixup "$1" ""
}

# Initialize the helper
setup_vendor "${DEVICE}" "${VENDOR}" "${ANDROID_ROOT}" true "${CLEAN_VENDOR}"

extract "${MY_DIR}/proprietary-files.txt" "${SRC}" \
        "${KANG}" --section "${SECTION}"

"${MY_DIR}/setup-makefiles.sh"
