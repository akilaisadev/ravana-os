#!/usr/bin/env bash
# Runs inside the extracted Debian 13 (Trixie) Ravana OS rootfs to boot headless
# Xvfb + KWin X11 + Plasma 6 (llvmpipe GLX) and capture UI preview PNGs into /shots.
set -uo pipefail

OUT=/shots
mkdir -p "$OUT"
chmod 777 "$OUT"

# Ensure user exists with /etc/skel defaults
id ravana >/dev/null 2>&1 || useradd -m -s /bin/bash -k /etc/skel ravana
cp -a /etc/skel/. /home/ravana/ 2>/dev/null || true
install -d -m 700 -o ravana -g ravana /tmp/xdg-ravana

if [ -f /etc/xdg/menus/plasma-applications.menu ] && [ ! -e /etc/xdg/menus/applications.menu ]; then
    ln -sf plasma-applications.menu /etc/xdg/menus/applications.menu
fi
gtk-update-icon-cache -f /usr/share/icons/hicolor >/dev/null 2>&1 || true

if ! command -v Xvfb >/dev/null 2>&1 || ! command -v import >/dev/null 2>&1 || ! command -v xdotool >/dev/null 2>&1 || ! dpkg -s qml6-module-qtquick-shapes >/dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
        xvfb imagemagick x11-utils xdotool qml6-module-qtquick-shapes >/dev/null
fi

cat > /home/ravana/session.sh <<'SESSION'
#!/usr/bin/env bash
OUT=/shots
log() { echo "[$(date +%T)] $*" >> "$OUT/steps.log"; }
shot() {
    local name="$1"
    local wait_s="${2:-4}"
    sleep "$wait_s"
    log "capturing $name"
    import -display "$DISPLAY" -window root "$OUT/${name}.png" >> "$OUT/steps.log" 2>&1 \
        && log "ok $name" || log "FAILED $name"
}

log "session started on $DISPLAY"
kwin_x11 --replace >"$OUT/kwin.log" 2>&1 &
KPID=$!
sleep 3

for d in /usr/libexec/kactivitymanagerd /usr/lib/x86_64-linux-gnu/libexec/kactivitymanagerd; do
    [ -x "$d" ] && { "$d" >/dev/null 2>&1 & break; }
done
/usr/bin/kded6 >/dev/null 2>&1 &
kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
sleep 2

# Capture startup login splash animation (KSplash, some bars awake)
if command -v ksplashqml >/dev/null 2>&1; then
    ksplashqml org.ravana.desktop --test >"$OUT/ksplash.log" 2>&1 &
    KSPID=$!
    shot 00-startup-splash 2.5
    kill "$KSPID" 2>/dev/null || true
    sleep 1
fi

plasmashell --no-respawn >"$OUT/plasmashell.log" 2>&1 &
for _ in $(seq 1 45); do
    if dbus-send --session --print-reply --dest=org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
sleep 6

shot 01-desktop 2

# Open search with a click on the magnifier at the left end of the bottom bar
if command -v xdotool >/dev/null 2>&1; then
    read -r _w _h < <(xdotool getdisplaygeometry)
    xdotool mousemove 34 "$((_h - 28))" click 1
    shot 02-search 2
    xdotool key Escape
    sleep 1
fi

# Ravana OS Update Center GUI (PyQt6)
if [ -x /usr/local/bin/ravana-update-gui ]; then
    /usr/local/bin/ravana-update-gui >"$OUT/update-gui.log" 2>&1 &
    UPID=$!
    shot 03-update-center 5
    kill "$UPID" 2>/dev/null || true
    sleep 1
fi

# Fast Qt6 File Manager (pcmanfm-qt)
if command -v pcmanfm-qt >/dev/null 2>&1; then
    pcmanfm-qt /home/ravana >/dev/null 2>&1 &
    FMPID=$!
    shot 04-file-manager 4
    kill "$FMPID" 2>/dev/null || true
    sleep 1
fi

# Instant File Search (FSearch - GTK3 dark + left window buttons)
if command -v fsearch >/dev/null 2>&1; then
    fsearch >/dev/null 2>&1 &
    FSPID=$!
    shot 05-file-search 4
    kill "$FSPID" 2>/dev/null || true
    sleep 1
fi

# About System (Ravana OS + logo)
if command -v kinfocenter >/dev/null 2>&1; then
    kinfocenter >/dev/null 2>&1 &
    KCPID=$!
    shot 06-about-system 5
    kill "$KCPID" 2>/dev/null || true
    sleep 1
fi

# Ravana OS Network & Ping Booster GUI (PyQt6)
if [ -x /usr/local/bin/ravana-net-gui ]; then
    /usr/local/bin/ravana-net-gui >"$OUT/net-gui.log" 2>&1 &
    NPID=$!
    shot 08-network-booster 4
    kill "$NPID" 2>/dev/null || true
    sleep 1
fi

# Konsole blurred dark glass terminal
if command -v konsole >/dev/null 2>&1; then
    konsole --profile Ravana >/dev/null 2>&1 &
    KTPID=$!
    shot 07-terminal 4
    kill "$KTPID" 2>/dev/null || true
fi

kill "$KPID" 2>/dev/null || true
log "done"
SESSION
chmod +x /home/ravana/session.sh
chown -R ravana:ravana /home/ravana

Xvfb :99 -screen 0 1920x1080x24 +extension GLX +render -noreset >"$OUT/xvfb.log" 2>&1 &
XPID=$!
sleep 2

timeout 300 runuser -u ravana -- env -i \
    HOME=/home/ravana USER=ravana LOGNAME=ravana \
    PATH=/usr/local/bin:/usr/bin:/bin \
    DISPLAY=:99 XDG_RUNTIME_DIR=/tmp/xdg-ravana \
    XDG_SESSION_TYPE=x11 XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 \
    XDG_MENU_PREFIX=plasma- \
    QT_QPA_PLATFORM=xcb LIBGL_ALWAYS_SOFTWARE=1 LANG=en_US.UTF-8 \
    dbus-run-session -- /home/ravana/session.sh >"$OUT/session.log" 2>&1 || true

kill "$XPID" 2>/dev/null || true
ls -lh "$OUT"
