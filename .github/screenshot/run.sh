#!/usr/bin/env bash
# Runs inside the extracted Debian 13 (Trixie) Ravana OS rootfs to boot headless
# KWin Wayland + Plasma 6 and capture UI preview screenshots into /shots.
set -uo pipefail

OUT=/shots
mkdir -p "$OUT"
chmod 777 "$OUT"
chmod 666 /dev/dri/* 2>/dev/null || true

# Ensure user exists and runtime dir is ready
id ravana >/dev/null 2>&1 || useradd -m -s /bin/bash -k /etc/skel ravana
cp -a /etc/skel/. /home/ravana/ 2>/dev/null || true
install -d -m 700 -o ravana -g ravana /tmp/xdg-ravana

if ! python3 -c "import dbus" >/dev/null 2>&1; then
    DEBIAN_FRONTEND=noninteractive apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends python3-dbus >/dev/null
fi

cat > /home/ravana/session.sh <<'SESSION'
#!/usr/bin/env bash
OUT=/shots
log() { echo "[$(date +%T)] $*" >> "$OUT/steps.log"; }
shot() {
    local name="$1"
    local wait_s="${2:-3}"
    sleep "$wait_s"
    log "capturing $name"
    python3 /capture.py "$OUT/${name}.png" >> "$OUT/steps.log" 2>&1 \
        && log "ok $name" || log "FAILED $name"
}

log "session started"
for d in /usr/libexec/kactivitymanagerd /usr/lib/x86_64-linux-gnu/libexec/kactivitymanagerd; do
    [ -x "$d" ] && { "$d" >/dev/null 2>&1 & break; }
done
/usr/bin/kded6 >/dev/null 2>&1 &
sleep 2

plasmashell --no-respawn >"$OUT/plasmashell.log" 2>&1 &
for _ in $(seq 1 45); do
    if dbus-send --session --print-reply --dest=org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
        break
    fi
    sleep 1
done
sleep 6

shot 01-desktop 2

# Open Kickoff app menu via widget activation
KICK_ID=$(dbus-send --session --print-reply --dest=org.kde.plasmashell /PlasmaShell \
    org.kde.PlasmaShell.evaluateScript string:'
var ps = panels();
for (var i = 0; i < ps.length; i++) {
    var ws = ps[i].widgets("org.kde.plasma.kickoff");
    if (ws.length) { print(ws[0].id); break; }
}' 2>/dev/null | grep -o '"[0-9]*' | tr -d '"' | head -1)
if [ -n "$KICK_ID" ]; then
    dbus-send --session --print-reply --dest=org.kde.kglobalaccel /component/plasmashell \
        org.kde.kglobalaccel.Component.invokeShortcut string:"activate widget $KICK_ID" >/dev/null 2>&1 || true
    shot 02-kickoff 2
    dbus-send --session --print-reply --dest=org.kde.kglobalaccel /component/plasmashell \
        org.kde.kglobalaccel.Component.invokeShortcut string:"activate widget $KICK_ID" >/dev/null 2>&1 || true
    sleep 1
fi

# Ravana OS Update Center GUI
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

# Konsole blurred dark glass terminal
if command -v konsole >/dev/null 2>&1; then
    konsole --profile Ravana >/dev/null 2>&1 &
    KTPID=$!
    shot 07-terminal 4
    kill "$KTPID" 2>/dev/null || true
fi

log "done"
SESSION
chmod +x /home/ravana/session.sh
chown -R ravana:ravana /home/ravana

cat > /home/ravana/wrapper.sh <<'WRAP'
#!/usr/bin/env bash
OUT=/shots
kwin_wayland --virtual --no-lockscreen --width 1920 --height 1080 --socket wayland-ravana >"$OUT/kwin.log" 2>&1 &
KPID=$!
export WAYLAND_DISPLAY=wayland-ravana
for _ in $(seq 1 20); do
    [ -S "/tmp/xdg-ravana/wayland-ravana" ] && break
    sleep 1
done
/home/ravana/session.sh &
SPID=$!
for i in $(seq 1 240); do
    kill -0 "$KPID" 2>/dev/null || { echo "[kwin exited after ${i}s]" >> "$OUT/steps.log"; break; }
    kill -0 "$SPID" 2>/dev/null || { echo "[session finished in ${i}s]" >> "$OUT/steps.log"; break; }
    sleep 1
done
kill "$SPID" "$KPID" 2>/dev/null || true
WRAP
chmod +x /home/ravana/wrapper.sh
chown ravana:ravana /home/ravana/wrapper.sh

timeout 300 runuser -u ravana -- env -i \
    HOME=/home/ravana USER=ravana LOGNAME=ravana \
    PATH=/usr/local/bin:/usr/bin:/bin \
    XDG_RUNTIME_DIR=/tmp/xdg-ravana \
    XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=KDE KDE_FULL_SESSION=true KDE_SESSION_VERSION=6 \
    QT_QPA_PLATFORM=wayland LANG=en_US.UTF-8 \
    KWIN_SCREENSHOT_NO_PERMISSION_CHECKS=1 \
    dbus-run-session -- /home/ravana/wrapper.sh >"$OUT/session.log" 2>&1 || true

ls -lh "$OUT"
