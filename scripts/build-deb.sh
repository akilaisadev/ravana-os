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
find "$STAGE" -type d -name '__pycache__' -exec rm -rf {} +

# Move files owned by upstream packages so dpkg installs cleanly without conflict
for f in etc/default/zramswap etc/default/earlyoom; do
    if [ -f "$STAGE/$f" ]; then
        mv "$STAGE/$f" "$STAGE/usr/share/ravana-os/defaults/$(basename "$f")"
    fi
done

printf '%s\n' "$VERSION" > "$STAGE/etc/ravana-version"
chmod +x "$STAGE/usr/local/bin/ravana-update" "$STAGE/usr/local/bin/ravana-update-gui" \
    "$STAGE/usr/local/bin/ravana-net" "$STAGE/usr/local/bin/ravana-net-gui" \
    "$STAGE/etc/NetworkManager/dispatcher.d/99-ravana-net" "$STAGE/etc/profile.d/"*.sh

# Build Depends (required desktop/system/updater runtime) and Recommends (user/dev apps)
ALL_PKGS="$(grep -hvE '^\s*(#|$)' \
    "$REPO/live_build/config/package-lists/10-desktop-ui.list.chroot" \
    "$REPO/live_build/config/package-lists/20-dev-perf.list.chroot")"
OPT_RE='^(firefox-esr|kate|gwenview|kde-spectacle|git|build-essential|neovim|tmux|ripgrep|fd-find|fzf|bat|btop|fastfetch|python3-pip|python3-venv|nodejs|npm|podman|buildah|uidmap|passt|slirp4netns|catatonit|containers-storage|flatpak|gamemode|mangohud|ethtool|iw|iputils-ping|nftables)$'
DEPS="$(printf '%s\n' "$ALL_PKGS" | grep -vE "$OPT_RE" | paste -sd ',' - | sed 's/,/, /g')"
RECS="$(printf '%s\n' "$ALL_PKGS" | grep -E "$OPT_RE" | paste -sd ',' - | sed 's/,/, /g')"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: ravana-os-system
Version: ${VERSION}
Section: metapackages
Priority: optional
Architecture: all
Maintainer: Ravana OS <akilaisadev@users.noreply.github.com>
Depends: ${DEPS}, unattended-upgrades, curl, python3
Recommends: ${RECS}
Description: Ravana OS desktop UI, performance tweaks, and stable release updater
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/usr/bin/env bash
set -e
VER="$(cat /etc/ravana-version 2>/dev/null || echo 1.0.0)"
SHORT_VER="${VER%.*}"
[ -n "$SHORT_VER" ] || SHORT_VER="1.0"

# Apply Ravana defaults for zram-tools and earlyoom only on first install or if uncustomized
for f in zramswap earlyoom; do
    if [ -f "/usr/share/ravana-os/defaults/$f" ] && { [ -z "${2:-}" ] || [ ! -f "/etc/default/$f" ]; }; then
        cp -f "/usr/share/ravana-os/defaults/$f" "/etc/default/$f"
    fi
done

# Keep NVIDIA power tuning only on NVIDIA systems
if ! dpkg -s nvidia-driver >/dev/null 2>&1; then
    rm -f /etc/modprobe.d/nvidia-power.conf
fi

# Update branding version cleanly without breaking Debian codename compatibility
for osr in /etc/os-release /usr/lib/os-release; do
    if [ -f "$osr" ] && [ ! -L "$osr" ]; then
        sed -i "s|^PRETTY_NAME=.*|PRETTY_NAME=\"Ravana OS ${SHORT_VER}\"|; s|^NAME=.*|NAME=\"Ravana OS\"|" "$osr"
        for kv in "VERSION_ID=\"${SHORT_VER}\"" "VERSION=\"${SHORT_VER}\"" 'LOGO="ravana-os"'; do
            key="${kv%%=*}"
            grep -q "^${key}=" "$osr" && sed -i "s|^${key}=.*|${kv}|" "$osr" || echo "${kv}" >> "$osr"
        done
    fi
done
if [ -d /usr/share/plymouth/themes/ravana ] && command -v plymouth-set-default-theme >/dev/null 2>&1; then
    plymouth-set-default-theme ravana >/dev/null 2>&1 || true
    PLY_CONF=/etc/plymouth/plymouthd.conf
    grep -q '^\[Daemon\]' "$PLY_CONF" 2>/dev/null || printf '[Daemon]\n' >> "$PLY_CONF"
    for kv in Theme=ravana DeviceScale=1; do
        key="${kv%%=*}"
        if grep -q "^${key}=" "$PLY_CONF"; then
            sed -i "s|^${key}=.*|${kv}|" "$PLY_CONF"
        else
            sed -i "/^\[Daemon\]/a ${kv}" "$PLY_CONF"
        fi
    done
    if [ ! -d /run/live ] && command -v update-initramfs >/dev/null 2>&1; then
        update-initramfs -u >/dev/null 2>&1 || true
    fi
fi

if [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
    for mod in tcp_bbr sch_fq sch_fq_codel; do
        modprobe "$mod" >/dev/null 2>&1 || true
    done
    if [ ! -f /etc/ravana-update-paused ]; then
        systemctl enable --now apt-daily.timer ravana-os-update.timer >/dev/null 2>&1 || true
    fi
    systemctl enable --now ravana-net-boost.service fstrim.timer >/dev/null 2>&1 || true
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
