// SPDX-License-Identifier: GPL-2.0-or-later
// Network, sound and battery in the bar; one click opens the switches and the
// latest notifications. The panel itself is only made when it is first opened.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kitemmodels as KItemModels
import org.kde.notificationmanager as NotificationManager
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.networkmanagement as PlasmaNM
import org.kde.plasma.plasma5support as P5Support
import org.kde.plasma.plasmoid
import org.kde.plasma.private.battery as Power
import org.kde.plasma.private.brightnesscontrolplugin as Light
import org.kde.plasma.private.volume as Sound
import "file:///usr/share/ravana-os/qml" as Ravana

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation
    Plasmoid.constraintHints: Plasmoid.CanFillArea

    // ---- network
    readonly property alias netHandler: handler
    readonly property bool wifiPresent: devices.wirelessDeviceAvailable
    readonly property bool wifiOn: enabledNet.wirelessEnabled && enabledNet.wirelessHwEnabled
    readonly property bool online: /activated|vpn|wired|wireless|mobile/.test(netIcon.connectionIcon) && !/disconnected|unavailable|available/.test(netIcon.connectionIcon) || network.connectivity === PlasmaNM.NetworkStatus.Full
    readonly property bool wired: /wired/.test(netIcon.connectionIcon)
    readonly property string netStatus: {
        if (wifiPresent && !wifiOn) {
            return i18n("Off");
        }
        if (wired) {
            return wifiPresent ? i18n("Not in use") : i18n("By cable");
        }
        // "Wi-Fi: Connected to Home" becomes "Home"
        const first = network.activeConnections.split("\n")[0].replace(/<[^>]*>/g, "");
        const name = first.replace(/^.*?(?:connected to|to)\s+/i, "");
        return online ? (name || i18n("Connected")) : netIcon.connecting ? i18n("Connecting") : i18n("Not connected");
    }

    PlasmaNM.Handler { id: handler }
    PlasmaNM.NetworkStatus { id: network }
    PlasmaNM.ConnectionIcon { id: netIcon; connectivity: network.connectivity }
    PlasmaNM.EnabledConnections { id: enabledNet }
    PlasmaNM.AvailableDevices { id: devices }

    // ---- sound
    // "auto_null" stands in when the computer has no sound device
    readonly property var sink: Sound.PreferredDevice.sink?.name === "auto_null" ? null : Sound.PreferredDevice.sink
    readonly property int volume: sink ? Math.round(sink.volume / Sound.PulseAudio.NormalVolume * 100) : 0
    function setVolume(percent) {
        if (sink) {
            sink.muted = percent < 1;
            sink.volume = Math.round(Sound.PulseAudio.NormalVolume * Math.min(100, percent) / 100);
        }
    }

    // ---- brightness: known before the panel opens, so it never changes size
    readonly property alias light: screens
    Light.ScreenBrightnessControl { id: screens; isSilent: panel.item?.visible ?? false }

    // ---- battery
    readonly property bool hasBattery: power.hasInternalBatteries
    readonly property bool pluggedIn: power.pluggedIn
    readonly property int battery: power.percent
    readonly property string batteryText: {
        const minutes = Math.round(power.smoothedRemainingMsec / 60000);
        const left = minutes > 0 ? (minutes >= 60 ? i18n("%1 h %2 min", Math.floor(minutes / 60), minutes % 60) : i18n("%1 min", minutes)) : "";
        return pluggedIn ? (battery >= 99 ? i18n("Full") : i18n("%1%, charging", battery)) : left ? i18n("%1%, %2 left", battery, left) : i18n("Battery %1%", battery);
    }
    Power.BatteryControlModel { id: power }

    // ---- notifications
    readonly property alias notes: history
    property bool quiet: false
    function checkQuiet() {
        const until = noteSettings.notificationsInhibitedUntil;
        quiet = !!until && !isNaN(until.getTime()) && until.getTime() > Date.now();
    }
    function setQuiet(on) {
        let until;
        if (on) {
            until = new Date();
            until.setFullYear(until.getFullYear() + 1);
        }
        noteSettings.notificationsInhibitedUntil = until;
        noteSettings.save();
        checkQuiet();
    }
    function dismiss(row) {
        history.close(history.index(row, 0));
    }
    NotificationManager.Settings {
        id: noteSettings
        onSettingsChanged: root.checkQuiet()
        Component.onCompleted: root.checkQuiet()
    }
    NotificationManager.Notifications {
        id: history
        showExpired: true
        showDismissed: true
        showJobs: false
        sortMode: NotificationManager.Notifications.SortByDate
        groupMode: NotificationManager.Notifications.GroupDisabled
        // "@other" is every app Plasma cannot name, such as portable apps; keep those
        blacklistedDesktopEntries: noteSettings.historyBlacklistedApplications.filter(app => app !== "@other")
        blacklistedNotifyRcNames: noteSettings.historyBlacklistedServices
        urgencies: NotificationManager.Notifications.CriticalUrgency | NotificationManager.Notifications.NormalUrgency
        limit: 20
    }

    // ---- switches that need the system's permission
    property bool firewall: false
    property bool callsFirst: false
    property bool busy: false

    function readNetwork() {
        shell.connectSource("cat /etc/ravana-net.json");
    }
    /// what is one of ravana-net's own switches, never text from outside
    function setNetwork(what) {
        busy = true;
        panel.item.visible = false; // the password window must not open behind it
        shell.connectSource("ravana-net " + what);
    }
    function setLook(night) {
        shell.connectSource("plasma-apply-lookandfeel -a " + (night ? "org.ravana.desktop" : "org.ravana.light"));
    }
    function launch(app) {
        shell.connectSource(app);
    }
    P5Support.DataSource {
        id: shell
        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            if (source.startsWith("ravana-net")) {
                root.busy = false;
                root.readNetwork();
            } else if (source.startsWith("cat ")) {
                try {
                    const c = JSON.parse(data.stdout);
                    root.firewall = c.firewall === true;
                    root.callsFirst = c.meeting_stabilizer === true;
                } catch (e) {
                    root.firewall = root.callsFirst = false; // no file yet: nothing was turned on
                }
            }
        }
    }

    // ---- the bar
    function toggle() {
        panel.active = true;
        panel.item.visible ? panel.item.visible = false : panel.item.open();
    }
    Plasmoid.onActivated: toggle()

    fullRepresentation: MouseArea {
        id: area
        Layout.minimumWidth: signs.width + 28
        Layout.preferredWidth: signs.width + 28
        Layout.maximumWidth: signs.width + 28
        Layout.fillHeight: true
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: i18n("Network, sound, battery and notifications")
        Accessible.onPressAction: root.toggle()
        Keys.onReturnPressed: root.toggle()
        Keys.onSpacePressed: root.toggle()
        property bool wasOpen: false
        property int turned: 0
        onPressed: wasOpen = panel.item?.justClosed || panel.item?.visible || false
        onClicked: wasOpen ? (panel.item.visible = false) : root.toggle()
        onWheel: wheel => {
            turned += wheel.angleDelta.y;
            const steps = Math.trunc(turned / 120);
            if (steps) {
                turned -= steps * 120;
                root.setVolume(Math.max(0, root.volume + steps * 5));
            }
        }

        Rectangle {
            anchors.centerIn: parent
            width: parent.width - 4
            height: 44
            radius: 12
            color: Kirigami.Theme.textColor
            opacity: area.pressed || panel.item?.visible ? .14 : area.containsMouse || area.activeFocus ? .08 : 0
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Row {
            id: signs
            anchors.centerIn: parent
            spacing: 14
            Ravana.Glyph {
                width: 20; height: 20
                visible: root.quiet
                name: "bell"
                color: Kirigami.Theme.highlightColor
            }
            Ravana.Glyph {
                width: 20; height: 20
                name: !root.online ? "offline" : root.wired ? "cable" : "wifi"
                color: Kirigami.Theme.textColor
                opacity: netIcon.connecting ? .5 : 1
            }
            Ravana.Glyph {
                width: 20; height: 20
                visible: !!root.sink
                name: root.sink?.muted || root.volume === 0 ? "mute" : "sound"
                color: Kirigami.Theme.textColor
            }
            Ravana.Battery {
                visible: root.hasBattery
                anchors.verticalCenter: parent.verticalCenter
                color: Kirigami.Theme.textColor
                percent: root.battery
                charging: root.pluggedIn
            }
        }
    }

    Loader {
        id: panel
        active: false
        sourceComponent: Panel { owner: root }
    }
}
