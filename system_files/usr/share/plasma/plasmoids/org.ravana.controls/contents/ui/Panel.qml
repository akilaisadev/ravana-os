// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.bluezqt as BluezQt
import org.kde.kcmutils as KCMUtils
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.sessions as Sessions
import "file:///usr/share/ravana-os/qml" as Ravana

PlasmaCore.Dialog {
    id: dialog

    required property Item owner
    property bool justClosed: false
    readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property color line: dark ? "#2D2D32" : "#DEDEE3"

    location: PlasmaCore.Types.Floating
    type: PlasmaCore.Dialog.PopupMenu
    backgroundHints: PlasmaCore.Dialog.NoBackground
    hideOnWindowDeactivate: true
    flags: Qt.WindowStaysOnTopHint

    function place() {
        const s = Plasmoid.containment.screenGeometry;
        x = s.x + s.width - page.width - 12;
        y = s.y + s.height - 56 - 12 - page.height;
    }
    function open() {
        wifi.active = false;
        owner.readNetwork();
        place();
        visible = true;
        requestActivate();
        page.forceActiveFocus();
    }
    onVisibleChanged: {
        if (!visible) {
            wifi.active = false;
            justClosed = true;
            closed.restart();
        }
    }

    property Timer closed: Timer {
        interval: 250
        onTriggered: dialog.justClosed = false
    }
    property Sessions.SessionManagement session: Sessions.SessionManagement {}

    function settings(module) {
        visible = false;
        KCMUtils.KCMLauncher.openSystemSettings(module);
    }

    mainItem: FocusScope {
        id: page

        width: 396
        height: Math.min(stack.height, Plasmoid.containment.screenGeometry.height - 80)
        onHeightChanged: Qt.callLater(dialog.place)
        focus: true
        Keys.onEscapePressed: wifi.active ? wifi.active = false : dialog.visible = false

        Column {
            id: stack
            width: parent.width
            anchors.bottom: parent.bottom
            spacing: 10

            Repeater {
                // the three newest; the rest are one click away
                model: dialog.owner.notes
                delegate: Loader {
                    id: slot
                    required property int index
                    required property var model
                    active: index < 3 && !wifi.active
                    visible: active
                    width: stack.width
                    sourceComponent: Note {
                        width: stack.width
                        dark: dialog.dark
                        index: slot.index
                        summary: slot.model.summary || ""
                        body: slot.model.body || ""
                        applicationName: slot.model.applicationName || ""
                        applicationIconName: slot.model.applicationIconName || slot.model.iconName || ""
                        updated: slot.model.updated
                        created: slot.model.created
                        onDismissed: row => dialog.owner.dismiss(row)
                    }
                }
            }

            Rectangle {
                id: card
                width: stack.width
                // the list takes the place of everything above, so the window never jumps
                property real kept: 472
                height: wifi.active ? kept : body.height + 32
                radius: 28
                color: dialog.dark ? "#17171A" : "#FFFFFF"
                border { width: 1; color: dialog.line }

                Loader {
                    id: wifi
                    active: false
                    anchors { fill: parent; margins: 16 }
                    sourceComponent: Wifi {
                        dark: dialog.dark
                        handler: dialog.owner.netHandler
                        wirelessOn: dialog.owner.wifiOn
                        onBack: wifi.active = false
                    }
                }

                Column {
                    id: body
                    visible: !wifi.active
                    x: 16
                    y: 16
                    width: parent.width - 32
                    spacing: 14

                    Grid {
                        columns: 2
                        spacing: 8
                        readonly property real cell: (body.width - 8) / 2

                        Tile {
                            width: parent.cell
                            dark: dialog.dark
                            glyph: dialog.owner.wired && !dialog.owner.wifiPresent ? "cable" : "wifi"
                            name: dialog.owner.wifiPresent ? i18n("Wi-Fi") : i18n("Network")
                            status: dialog.owner.netStatus
                            on: dialog.owner.wifiPresent ? dialog.owner.wifiOn : dialog.owner.online
                            more: true
                            onClicked: dialog.owner.wifiPresent ? dialog.owner.netHandler.enableWireless(!dialog.owner.wifiOn) : opened()
                            onOpened: {
                                card.kept = Math.max(440, page.height);
                                wifi.active = true;
                            }
                        }
                        Tile {
                            readonly property var devices: BluezQt.Manager.connectedDevices
                            width: parent.cell
                            dark: dialog.dark
                            enabled: BluezQt.Manager.adapters.length > 0 || BluezQt.Manager.bluetoothBlocked
                            glyph: "bluetooth"
                            name: i18n("Bluetooth")
                            status: !enabled ? i18n("Not available") : !on ? i18n("Off") : devices.length === 1 ? devices[0].name : devices.length ? i18n("%1 devices", devices.length) : i18n("On")
                            on: enabled && BluezQt.Manager.bluetoothOperational
                            more: enabled
                            onClicked: {
                                const want = !on;
                                BluezQt.Manager.bluetoothBlocked = !want;
                                BluezQt.Manager.adapters.forEach(a => a.powered = want);
                            }
                            onOpened: dialog.settings("kcm_bluetooth")
                        }
                        Tile {
                            width: parent.cell
                            dark: dialog.dark
                            glyph: "shield"
                            name: i18n("Firewall")
                            on: dialog.owner.firewall
                            busy: dialog.owner.busy
                            enabled: !busy
                            status: on ? i18n("Blocking visitors") : i18n("Off")
                            onClicked: dialog.owner.setNetwork(on ? "--firewall off" : "--firewall on")
                        }
                        Tile {
                            width: parent.cell
                            dark: dialog.dark
                            glyph: "phone"
                            name: i18n("Calls first")
                            on: dialog.owner.callsFirst
                            busy: dialog.owner.busy
                            enabled: !busy
                            status: on ? i18n("Calls go in front") : i18n("Off")
                            onClicked: dialog.owner.setNetwork(on ? "--priority balanced" : "--priority calls")
                        }
                        Tile {
                            width: parent.cell
                            dark: dialog.dark
                            glyph: "moon"
                            name: i18n("Night look")
                            on: dialog.dark
                            status: on ? i18n("On") : i18n("Off")
                            onClicked: dialog.owner.setLook(!on)
                        }
                        Tile {
                            width: parent.cell
                            dark: dialog.dark
                            glyph: "bell"
                            name: i18n("Quiet")
                            on: dialog.owner.quiet
                            status: on ? i18n("No pop-ups") : i18n("Off")
                            onClicked: dialog.owner.setQuiet(!on)
                        }
                    }

                    Column {
                        width: parent.width
                        Row {
                            width: parent.width
                            spacing: 6
                            visible: !!dialog.owner.sink
                            RoundButton {
                                glyph: dialog.owner.sink?.muted ? "mute" : "sound"
                                label: dialog.owner.sink?.muted ? i18n("Turn sound on") : i18n("Mute")
                                onClicked: dialog.owner.sink.muted = !dialog.owner.sink.muted
                            }
                            Slide {
                                width: parent.width - 56
                                dark: dialog.dark
                                label: i18n("Volume")
                                to: 100
                                stepSize: 5
                                snapMode: Slide.NoSnap
                                opacity: dialog.owner.sink?.muted ? .45 : 1
                                value: dialog.owner.volume
                                onMoved: dialog.owner.setVolume(value)
                            }
                        }
                        Repeater {
                            model: dialog.owner.light.displays
                            Row {
                                id: screen
                                required property string displayName
                                required property string label
                                required property int brightness
                                required property int maxBrightness
                                width: parent.width
                                spacing: 6
                                Item {
                                    width: 44
                                    height: 44
                                    Ravana.Glyph { anchors.centerIn: parent; name: "sun"; color: Kirigami.Theme.textColor }
                                }
                                Slide {
                                    width: parent.width - 56
                                    dark: dialog.dark
                                    label: i18n("Brightness of %1", screen.label)
                                    // never fully dark: a black screen looks broken
                                    from: Math.max(1, Math.round(screen.maxBrightness * .03))
                                    to: screen.maxBrightness
                                    stepSize: screen.maxBrightness / 20
                                    snapMode: Slide.NoSnap
                                    value: screen.brightness
                                    onMoved: dialog.owner.light.setBrightness(screen.displayName, value)
                                }
                            }
                        }
                    }

                    Rectangle { width: parent.width; height: 1; color: dialog.line }

                    Item {
                        width: parent.width
                        height: 44
                        Ravana.Battery {
                            id: cell
                            visible: dialog.owner.hasBattery
                            x: 8
                            anchors.verticalCenter: parent.verticalCenter
                            color: Kirigami.Theme.textColor
                            percent: dialog.owner.battery
                            charging: dialog.owner.pluggedIn
                        }
                        Text {
                            anchors { left: parent.left; leftMargin: cell.visible ? 44 : 8; right: tools.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            text: dialog.owner.hasBattery ? dialog.owner.batteryText : i18n("Plugged in")
                            elide: Text.ElideRight
                            color: Kirigami.Theme.textColor
                            font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14 }
                        }
                        Row {
                            id: tools
                            anchors.right: parent.right
                            RoundButton { glyph: "settings"; label: i18n("Settings"); onClicked: { dialog.visible = false; dialog.owner.launch("systemsettings"); } }
                            RoundButton { glyph: "lock"; label: i18n("Lock"); onClicked: { dialog.visible = false; dialog.session.lock(); } }
                            RoundButton { glyph: "power"; label: i18n("Turn off or restart"); onClicked: { dialog.visible = false; dialog.session.requestLogoutPrompt(); } }
                        }
                    }
                }
            }
        }
    }
}
