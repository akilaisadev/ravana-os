#!/usr/bin/env bash
# Build ravana-os-system_<version>_all.deb containing Ravana UI, configs,
# updater, and package dependencies for stable OS updates.
set -euo pipefail

VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$REPO/output}"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

mkdir -p "$OUT_DIR" "$STAGE/DEBIAN" "$STAGE/usr/share/ravana-os/defaults"
cp -a "$REPO/system_files/." "$STAGE/"

# Move files owned by upstream packages so dpkg installs cleanly without conflict
for f in etc/default/zramswap etc/default/earlyoom; do
    if [ -f "$STAGE/$f" ]; then
        mv "$STAGE/$f" "$STAGE/usr/share/ravana-os/defaults/$(basename "$f")"
    fi
done

printf '%s\n' "$VERSION" > "$STAGE/etc/ravana-version"
chmod +x "$STAGE/usr/local/bin/ravana-update" "$STAGE/etc/profile.d/"*.sh

# Build Depends list from desktop UI + dev/perf package lists (excludes live-only packages)
DEPS="$(grep -hvE '^\s*(#|$)' \
    "$REPO/live_build/config/package-lists/10-desktop-ui.list.chroot" \
    "$REPO/live_build/config/package-lists/20-dev-perf.list.chroot" \
    | paste -sd ',' - | sed 's/,/, /g')"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: ravana-os-system
Version: ${VERSION}
Section: metapackages
Priority: optional
Architecture: all
Maintainer: Ravana OS <akilaisadev@users.noreply.github.com>
Depends: ${DEPS}, unattended-upgrades, curl, python3
Description: Ravana OS desktop UI, performance tweaks, and stable release updater
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/usr/bin/env bash
set -e
VER="$(cat /etc/ravana-version 2>/dev/null || echo 1.0.0)"

# Apply Ravana defaults for zram-tools and earlyoom
for f in zramswap earlyoom; do
    if [ -f "/usr/share/ravana-os/defaults/$f" ]; then
        cp -f "/usr/share/ravana-os/defaults/$f" "/etc/default/$f"
    fi
done

# Keep NVIDIA power tuning only on NVIDIA systems
if ! dpkg -s nvidia-driver >/dev/null 2>&1; then
    rm -f /etc/modprobe.d/nvidia-power.conf
fi

# Update branding version
if [ -f /etc/os-release ]; then
    sed -i "s|^PRETTY_NAME=.*|PRETTY_NAME=\"Ravana OS ${VER} (Debian 13 Trixie)\"|; s|^NAME=.*|NAME=\"Ravana OS\"|" /etc/os-release
fi

if [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
    systemctl enable unattended-upgrades.service ravana-flatpak-update.timer ravana-os-update.timer || true
    systemctl start ravana-flatpak-update.timer ravana-os-update.timer || true
    sysctl --system >/dev/null 2>&1 || true
    udevadm control --reload >/dev/null 2>&1 || true
fi

gtk-update-icon-cache -f /usr/share/icons/Papirus-Dark >/dev/null 2>&1 || true
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
EOF
chmod 0755 "$STAGE/DEBIAN/postinst"

DEB_NAME="ravana-os-system_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT_DIR/$DEB_NAME"
(cd "$OUT_DIR" && sha256sum "$DEB_NAME" > "${DEB_NAME}.sha256")
ls -lh "$OUT_DIR/$DEB_NAME"
