#!/usr/bin/env bash
# Build ravana-os-system_<version>_all.deb containing Ravana UI, configs,
# updater, and package dependencies for stable OS updates.
set -euo pipefail

VERSION="${1:-1.0.0}"
VERSION="${VERSION#v}"
[[ "$VERSION" =~ ^[0-9]+(\.[0-9]+){1,3}(-ci)?$ ]] || { echo "Invalid version: $VERSION" >&2; exit 1; }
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
    "$STAGE/usr/local/bin/ravana-net" "$STAGE/usr/local/bin/ravana-net-gui" "$STAGE/usr/local/bin/ravana-open" "$STAGE/usr/local/bin/ravana-undo" \
    "$STAGE/etc/NetworkManager/dispatcher.d/99-ravana-net" "$STAGE/etc/profile.d/"*.sh

# Build Depends (required desktop/system/updater runtime) and Recommends (user/dev apps)
ALL_PKGS="$(grep -hvE '^\s*(#|$)' \
    "$REPO/live_build/config/package-lists/10-desktop-ui.list.chroot" \
    "$REPO/live_build/config/package-lists/20-dev-perf.list.chroot" \
    "$REPO/live_build/config/package-lists/25-security.list.chroot")"
OPT_RE='^(fonts-liberation|fonts-noto-core|fonts-noto-cjk|kate|gwenview|kde-spectacle|git|build-essential|neovim|tmux|ripgrep|fd-find|fzf|bat|btop|fastfetch|starship|python3-pip|python3-venv|nodejs|npm|podman|buildah|uidmap|passt|slirp4netns|catatonit|containers-storage|flatpak|gamemode|mangohud|ethtool|iw|iputils-ping|nftables|systemd-timesyncd|xdg-user-dirs|plasma-discover|plasma-discover-backend-flatpak|plasma-discover-backend-fwupd|kde-config-flatpak|haruna|kcalc|7zip|unrar|qt6-image-formats-plugins|kdegraphics-thumbnailers|ffmpegthumbs|libfuse2t64|cups|cups-filters|print-manager|avahi-daemon|ipp-usb|rtkit|alsa-ucm-conf|mesa-va-drivers|intel-media-va-driver|i965-va-driver|steam-devices|fwupd|gvfs|gvfs-backends|gvfs-fuse|libreoffice-.*|hunspell-en-us|fonts-crosextra-.*|skanpage|libsane1|sane-airscan|orca|speech-dispatcher.*|espeak-ng|fcitx5.*)$'
DEPS="$(printf '%s\n' "$ALL_PKGS" | grep -vE "$OPT_RE" | paste -sd ',' - | sed 's/,/, /g')"
RECS="$(printf '%s\n' "$ALL_PKGS" | grep -E "$OPT_RE" | paste -sd ',' - | sed 's/,/, /g')"
# New installs come with Peach. A PC that still has Firefox keeps it: naming it here stops apt's clean-up from removing it.
# tuned-ppd does the same job on PCs from before the change
DEPS="${DEPS/power-profiles-daemon/power-profiles-daemon | tuned-ppd}"
RECS="peach-browser | firefox-esr, $RECS"

cat > "$STAGE/DEBIAN/control" <<EOF
Package: ravana-os-system
Version: ${VERSION}
Section: metapackages
Priority: optional
Architecture: all
Maintainer: Ravana OS <akilaisadev@users.noreply.github.com>
Depends: ${DEPS}, systemd-resolved, unattended-upgrades, curl, python3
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
    # Only needed while an update runs; apt-daily-upgrade.service starts it then
    systemctl disable unattended-upgrades.service >/dev/null 2>&1 || true
    # NetworkManager hands lookups to systemd-resolved now. Reloading keeps the connection up.
    systemctl enable --now systemd-resolved.service >/dev/null 2>&1 || true
    # Only replaces the file NetworkManager wrote for the resolver used before, never one made by hand
    if systemctl -q is-active systemd-resolved.service && grep -qs '^# Generated by NetworkManager' /etc/resolv.conf; then
        ln -sf ../run/systemd/resolve/stub-resolv.conf /etc/resolv.conf
    fi
    if systemctl -q is-active NetworkManager.service; then
        nmcli general reload >/dev/null 2>&1 || true
    fi
    systemctl enable --now ravana-net-boost.service fstrim.timer >/dev/null 2>&1 || true
    systemctl enable --now systemd-timesyncd.service >/dev/null 2>&1 || true
    # No-op until the firewall is switched on: an update must not cut off existing remote access
    systemctl enable ravana-firewall.service >/dev/null 2>&1 || true
    sysctl --system >/dev/null 2>&1 || true
    udevadm control --reload >/dev/null 2>&1 || true
fi

# Apps from the Store may read the desktop's colours, so they match Night and Day
if [ -d /var/lib/flatpak ] && command -v flatpak >/dev/null 2>&1; then
    flatpak override --system --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro >/dev/null 2>&1 || true
fi

# The start files a Secure Boot PC needs, and the list for going back
/usr/local/lib/ravana-os/setup-boot >/dev/null 2>&1 || true
if [ -d /run/systemd/system ]; then
    systemctl enable ravana-undo.service >/dev/null 2>&1 || true
fi

/usr/local/lib/ravana-os/setup-security >/dev/null 2>&1 || true

# People keep their own copy of the GTK colours. Swap only the ones Ravana made before, which stayed dark in Day.
for old in /home/*/.config/gtk-3.0/gtk.css /home/*/.config/gtk-4.0/gtk.css; do
    [ -f "$old" ] && [ ! -L "$old" ] || continue
    owner="$(stat -c %U "$old")"
    [ "$owner" != root ] && [ "$owner" != UNKNOWN ] || continue
    head -n 1 "$old" | grep -q '^/\* Ravana OS GTK[34] Obsidian' || continue
    case "$old" in
        */gtk-4.0/*) runuser -u "$owner" -- cp /etc/skel/.config/gtk-4.0/gtk.css "$old" || true ;;
        *) runuser -u "$owner" -- sh -c "printf \"@import 'colors.css';\\n\" > \"\$1\"" sh "$old" || true ;;
    esac
done

/usr/local/lib/ravana-os/setup-look >/dev/null 2>&1 || true
if [ -f /boot/grub/grub.cfg ] && [ ! -d /run/live ] && command -v update-grub >/dev/null 2>&1; then
    update-grub >/dev/null 2>&1 || true
fi
for theme in Papirus-Dark Papirus-Light Ravana RavanaLight; do
    gtk-update-icon-cache -f "/usr/share/icons/$theme" >/dev/null 2>&1 || true
done
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
EOF
cat > "$STAGE/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
# Give Plasma its own lock screen back before our files go
if [ "$1" = remove ]; then
    lock=/usr/share/plasma/shells/org.kde.plasma.desktop/contents/lockscreen/LockScreenUi.qml
    if [ -f "$lock.plasma" ]; then
        rm -f "$lock"
        dpkg-divert --quiet --local --rename --remove "$lock" || true
    fi
fi
EOF
chmod 0755 "$STAGE/DEBIAN/postinst" "$STAGE/DEBIAN/prerm"

chmod -R go-w "$STAGE"  # whatever the builder's umask was
DEB_NAME="ravana-os-system_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "$STAGE" "$OUT_DIR/$DEB_NAME"
(cd "$OUT_DIR" && sha256sum "$DEB_NAME" > "${DEB_NAME}.sha256")
# Installed PCs refuse unsigned releases once the keyring ships with the OS
KEYRING="$REPO/system_files/usr/share/keyrings/ravana-release.gpg"
if [ -n "${RELEASE_SIGNING_KEY:-}" ]; then
    GNUPGHOME="$(mktemp -d)"
    export GNUPGHOME
    trap 'gpgconf --kill gpg-agent || true; rm -rf "$STAGE" "$GNUPGHOME"' EXIT
    printf '%s\n' "$RELEASE_SIGNING_KEY" | gpg --batch --quiet --import
    gpg --batch --yes --detach-sign --output "$OUT_DIR/$DEB_NAME.sig" "$OUT_DIR/$DEB_NAME"
    [ ! -f "$KEYRING" ] || gpgv --keyring "$KEYRING" "$OUT_DIR/$DEB_NAME.sig" "$OUT_DIR/$DEB_NAME"
elif [ -f "$KEYRING" ] && [ "${REQUIRE_SIGNATURE:-0}" = "1" ]; then
    echo "ravana-release.gpg ships with the OS but RELEASE_SIGNING_KEY is not set: refusing an unsigned release." >&2
    exit 1
fi
ls -lh "$OUT_DIR/$DEB_NAME"
