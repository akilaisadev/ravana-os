#!/usr/bin/env bash
# Runs inside a privileged debian:trixie container to build an offline Live ISO.
set -euo pipefail

VARIANT="${1:-ravana-os}"
REPO_DIR="${REPO_DIR:-/repo}"
OUT_DIR="${OUT_DIR:-/output}"
WORK_DIR="/tmp/lb-work"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends \
    live-build \
    debootstrap \
    squashfs-tools \
    xorriso \
    isolinux \
    syslinux-common \
    dosfstools \
    mtools \
    ca-certificates \
    curl \
    locales \
    rsync

sed -i 's/^# *en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen
locale-gen
export LANG=en_US.UTF-8

rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR" "$OUT_DIR"
cd "$WORK_DIR"

cp -a "${REPO_DIR}/live_build/config" "$WORK_DIR/config"
mkdir -p "$WORK_DIR/config/includes.chroot"
cp -a "${REPO_DIR}/system_files/." "$WORK_DIR/config/includes.chroot/"

# Peach, the default browser, comes from its own signed package feed (installed in the 010 hook)
install -Dm644 "${REPO_DIR}/live_build/peach/peach-browser.list" "$WORK_DIR/config/includes.chroot/etc/apt/sources.list.d/peach-browser.list"
install -Dm644 "${REPO_DIR}/live_build/peach/peach-browser-keyring.gpg" "$WORK_DIR/config/includes.chroot/usr/share/keyrings/peach-browser-keyring.gpg"
# only PCs from before Peach still have Firefox
rm -rf "$WORK_DIR/config/includes.chroot/etc/firefox-esr"

# Variant-specific packages
if [ "$VARIANT" = "ravana-os-nvidia" ]; then
    cp "${REPO_DIR}/live_build/variants/nvidia.list" "$WORK_DIR/config/package-lists/30-nvidia.list.chroot"
    BOOT_EXTRA="nvidia-drm.modeset=1"
else
    rm -f "$WORK_DIR/config/includes.chroot/etc/modprobe.d/nvidia-power.conf"
    BOOT_EXTRA=""
fi

chmod +x "$WORK_DIR/config/hooks/live/"*.hook.chroot "$WORK_DIR/config/hooks/live/"*.binary 2>/dev/null || true

lb config noauto \
    --mode debian \
    --system live \
    --distribution trixie \
    --architectures amd64 \
    --archive-areas "main contrib non-free non-free-firmware" \
    --security true \
    --updates true \
    --apt-recommends false \
    --bootloaders "syslinux,grub-efi" \
    --binary-images iso-hybrid \
    --debian-installer false \
    --chroot-squashfs-compression-type xz \
    --iso-volume "RAVANA-OS" \
    --bootappend-live "boot=live components quiet splash systemd.show_status=false locales=en_US.UTF-8 keyboard-layouts=us hostname=ravana ${BOOT_EXTRA}"

lb build

ISO_OUT="${OUT_DIR}/${VARIANT}.iso"
mv -f "$WORK_DIR/live-image-amd64.hybrid.iso" "$ISO_OUT"
(cd "$OUT_DIR" && sha256sum "$(basename "$ISO_OUT")" > "$(basename "$ISO_OUT").sha256")
ls -lh "$ISO_OUT"
