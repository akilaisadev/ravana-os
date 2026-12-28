// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kwin as KWinComponents

KWinComponents.SceneEffect {
    id: ten

    // spaces whose apps rest, by id
    property var resting: ({})
    // when each space was left, by id
    property var leftAt: ({})
    property string before: KWinComponents.Workspace.currentDesktop.id

    readonly property int restAfter: 10 * 60 * 1000
    // spaces only rest by themselves when less than this part of the memory is free
    readonly property real tight: .4

    delegate: Ten {
        effect: ten
    }

    KWinComponents.ShortcutHandler {
        name: "Ravana Ten Spaces"
        text: i18nd("ravana-ten", "Show all ten spaces")
        sequence: "Meta+W"
        onActivated: ten.toggle()
    }

    KWinComponents.ScreenEdgeHandler {
        enabled: true
        edge: KWinComponents.ScreenEdgeHandler.TopLeftEdge
        onActivated: ten.toggle()
    }

    function toggle() {
        ten.visible = !ten.visible;
    }

    function windowsOf(id) {
        return KWinComponents.Workspace.windows.filter(w => w.normalWindow && w.desktops.length > 0 && w.desktops.some(d => d.id === id));
    }

    // spaces other than the open one that have apps and do not rest yet
    function awakeOthers() {
        return KWinComponents.Workspace.desktops.map(d => d.id)
            .filter(id => id !== KWinComponents.Workspace.currentDesktop.id && !resting[id] && windowsOf(id).length > 0);
    }

    function rest(ids) {
        const next = Object.assign({}, resting);
        ids.forEach(id => next[id] = true);
        resting = next;
        // an app with a window in a space that is awake stays awake
        const awake = {}, pids = {};
        for (const w of KWinComponents.Workspace.windows) {
            if (w.desktops.length === 0 || w.desktops.some(d => !next[d.id])) {
                awake[w.pid] = true;
            }
        }
        for (const id of ids) {
            windowsOf(id).filter(w => w.pid > 0 && !awake[w.pid]).forEach(w => pids[w.pid] = true);
        }
        tell(Object.keys(pids), Object.keys(awake));
    }

    function wake(id) {
        if (resting[id]) {
            const next = Object.assign({}, resting);
            delete next[id];
            resting = next;
            tell([], []);
        }
    }

    // a unit name has room for 255 characters, so long lists go in parts
    function tell(pids, awake) {
        const spaces = KWinComponents.Workspace.desktops.map(d => resting[d.id] ? "1" : "0").join("");
        do {
            helper.arguments = ["ravana-rest@" + [spaces].concat(pids.splice(0, 10)).join(".") + "_" + awake.slice(0, 16).join(".") + ".service", "replace"];
            helper.call();
        } while (pids.length > 0);
    }

    KWinComponents.DBusCall {
        id: helper
        service: "org.freedesktop.systemd1"
        path: "/org/freedesktop/systemd1"
        dbusInterface: "org.freedesktop.systemd1.Manager"
        method: "StartUnit"
    }

    // systemd already knows how much memory is free, so nothing has to run in the background to watch it
    KWinComponents.DBusCall {
        id: freeMemory
        property real total: 0
        service: "org.freedesktop.systemd1"
        path: "/org/freedesktop/systemd1/unit/_2d_2eslice"
        dbusInterface: "org.freedesktop.DBus.Properties"
        method: "Get"
        arguments: ["org.freedesktop.systemd1.Slice", total > 0 ? "MemoryAvailable" : "EffectiveMemoryMax"]
        onFinished: returnValue => {
            const bytes = Number(returnValue[0]);
            if (!(bytes > 0)) {
                return;
            }
            if (total === 0) {
                total = bytes;
                call();
            } else if (bytes < total * ten.tight) {
                ten.rest(ten.idle());
            }
        }
    }

    function idle() {
        const now = Date.now();
        return awakeOthers().filter(id => now - (leftAt[id] ?? now) >= restAfter);
    }

    Timer {
        interval: 60000
        running: true
        repeat: true
        onTriggered: {
            // a space that got its first app without being visited counts from now
            ten.awakeOthers().filter(id => !ten.leftAt[id]).forEach(id => ten.leftAt[id] = Date.now());
            if (ten.idle().length > 0) {
                freeMemory.call();
            }
        }
    }

    Connections {
        target: KWinComponents.Workspace
        function onCurrentDesktopChanged() {
            const now = KWinComponents.Workspace.currentDesktop.id;
            ten.leftAt[ten.before] = Date.now();
            ten.before = now;
            ten.wake(now);
        }
        function onWindowRemoved() {
            Object.keys(ten.resting).filter(id => ten.windowsOf(id).length === 0).forEach(id => ten.wake(id));
        }
    }
}
