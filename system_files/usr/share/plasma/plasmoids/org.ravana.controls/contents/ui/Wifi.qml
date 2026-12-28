// SPDX-License-Identifier: GPL-2.0-or-later
// The networks in reach. A known one connects with one click; a new one asks
// for its password right there.
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.plasma.networkmanagement as PlasmaNM
import "file:///usr/share/ravana-os/qml" as Ravana

Item {
    id: page

    required property bool dark
    required property PlasmaNM.Handler handler
    property bool wirelessOn: true
    /// The network that is open for a password, or for "Disconnect".
    property string asking: ""
    signal back

    Component.onCompleted: handler.requestScan()
    Timer {
        interval: 10000
        repeat: true
        running: page.visible && page.asking === ""
        onTriggered: page.handler.requestScan()
    }

    RoundButton { id: backButton; glyph: "back"; label: i18n("Back"); onClicked: page.back() }
    Text {
        anchors { left: backButton.right; leftMargin: 6; verticalCenter: backButton.verticalCenter }
        text: i18n("Networks")
        color: Kirigami.Theme.textColor
        font { family: Kirigami.Theme.defaultFont.family; pixelSize: 17; weight: Font.DemiBold }
    }

    Text {
        anchors.centerIn: parent
        width: parent.width - 40
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.Wrap
        visible: list.count === 0
        text: page.wirelessOn ? i18n("No networks in reach yet. Still looking.") : i18n("Wi-Fi is off. Turn it on to see networks.")
        color: Kirigami.Theme.disabledTextColor
        font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14 }
    }

    ListView {
        id: list
        anchors { left: parent.left; right: parent.right; top: backButton.bottom; topMargin: 8; bottom: parent.bottom }
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        reuseItems: false
        activeFocusOnTab: true
        keyNavigationEnabled: true
        QQC2.ScrollBar.vertical: QQC2.ScrollBar {}

        model: PlasmaNM.AppletProxyModel {
            sourceModel: PlasmaNM.NetworkModel {}
        }

        delegate: Item {
            id: row

            required property var model
            readonly property bool active: model.ConnectionState === PlasmaNM.Enums.Activated
            readonly property bool joining: model.ConnectionState === PlasmaNM.Enums.Activating
            readonly property bool known: !!model.Uuid
            readonly property bool wireless: model.Type === PlasmaNM.Enums.Wireless
            readonly property bool open: model.SecurityType === PlasmaNM.Enums.NoneSecurity
            readonly property bool simplePassword: [PlasmaNM.Enums.StaticWep, PlasmaNM.Enums.WpaPsk, PlasmaNM.Enums.Wpa2Psk, PlasmaNM.Enums.SAE].includes(model.SecurityType)
            readonly property string key: model.ConnectionPath + "|" + model.DevicePath + "|" + model.SpecificPath
            readonly property bool asks: page.asking === key

            width: ListView.view.width
            height: asks ? 116 : 56

            function choose() {
                if (active || joining) {
                    // a stray click must not cut the connection: ask with a button first
                    page.asking = asks ? "" : key;
                } else if (known) {
                    page.asking = "";
                    page.handler.activateConnection(model.ConnectionPath, model.DevicePath, model.SpecificPath);
                } else if (wireless && simplePassword) {
                    page.asking = asks ? "" : key;
                    if (asks) {
                        secret.forceActiveFocus();
                    }
                } else {
                    // open networks join at once; work and school sign-ins get the system's own form
                    page.handler.addAndActivateConnection(model.DevicePath, model.SpecificPath);
                }
            }
            function join() {
                if (secret.text.length >= 8 || model.SecurityType === PlasmaNM.Enums.StaticWep && secret.text.length >= 5) {
                    page.handler.addAndActivateConnection(model.DevicePath, model.SpecificPath, secret.text);
                    secret.text = "";
                    page.asking = "";
                }
            }

            Rectangle {
                anchors { fill: parent; bottomMargin: 2 }
                radius: 14
                color: Qt.alpha(Kirigami.Theme.textColor, row.asks ? .08 : touch.pressed ? .12 : touch.containsMouse || row.activeFocus ? .07 : 0)
            }
            MouseArea {
                id: touch
                width: parent.width
                height: 56
                hoverEnabled: true
                Accessible.role: Accessible.Button
                Accessible.name: row.model.ItemUniqueName
                Accessible.onPressAction: row.choose()
                onClicked: row.choose()
            }
            Keys.onReturnPressed: choose()
            Keys.onEnterPressed: choose()

            Ravana.Glyph {
                id: sign
                x: 14
                y: 17
                name: row.wireless ? "wifi" : row.model.Type === PlasmaNM.Enums.Wired ? "cable" : "shield"
                color: row.active ? (page.dark ? "#F0405E" : "#C81E3C") : Kirigami.Theme.textColor
                opacity: row.wireless ? .35 + .65 * Math.min(1, row.model.Signal / 70) : 1
            }
            Column {
                anchors { left: sign.right; leftMargin: 14; right: parent.right; rightMargin: 44 }
                y: 28 - height / 2
                Text {
                    width: parent.width
                    text: row.model.ItemUniqueName
                    textFormat: Text.PlainText
                    elide: Text.ElideRight
                    color: Kirigami.Theme.textColor
                    font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14; weight: Font.Medium }
                }
                Text {
                    width: parent.width
                    visible: text.length > 0
                    text: row.active ? i18n("Connected") : row.joining ? i18n("Connecting") : row.known ? i18n("Saved") : row.open && row.wireless ? i18n("Open: anyone can listen in") : ""
                    elide: Text.ElideRight
                    color: Kirigami.Theme.disabledTextColor
                    font { family: Kirigami.Theme.defaultFont.family; pixelSize: 13 }
                }
            }
            Ravana.Glyph {
                anchors { right: parent.right; rightMargin: 14 }
                y: 18
                width: 20
                visible: row.active || row.wireless && !row.open
                name: row.active ? "check" : "lock"
                color: row.active ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
            }

            RoundButton {
                visible: row.asks && (row.active || row.joining)
                x: 10
                y: 60
                width: parent.width - 20
                label: i18n("Disconnect")
                background: Rectangle {
                    radius: 22
                    color: Qt.alpha(Kirigami.Theme.textColor, parent.down ? .2 : parent.hovered ? .15 : .1)
                    border { width: parent.visualFocus ? 2 : 0; color: Kirigami.Theme.focusColor }
                }
                contentItem: Text {
                    text: parent.label
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    color: Kirigami.Theme.textColor
                    font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14; weight: Font.DemiBold }
                }
                onClicked: {
                    page.asking = "";
                    page.handler.deactivateConnection(row.model.ConnectionPath, row.model.DevicePath);
                }
            }
            Rectangle {
                visible: row.asks && !row.active && !row.joining
                x: 10
                y: 60
                width: parent.width - 20
                height: 44
                radius: 22
                color: page.dark ? "#17171A" : "#FFFFFF"
                border { width: secret.activeFocus ? 2 : 1; color: secret.activeFocus ? Kirigami.Theme.focusColor : page.dark ? "#46464E" : "#B9B9C2" }
                TextInput {
                    id: secret
                    anchors { left: parent.left; leftMargin: 18; right: go.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
                    clip: true
                    echoMode: TextInput.Password
                    inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText
                    color: Kirigami.Theme.textColor
                    selectionColor: Kirigami.Theme.highlightColor
                    font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14 }
                    Accessible.name: i18n("Password for %1", row.model.ItemUniqueName)
                    onAccepted: row.join()
                    Keys.onEscapePressed: page.asking = ""
                    Text {
                        visible: !secret.text
                        text: i18n("Password")
                        color: Kirigami.Theme.disabledTextColor
                        font: secret.font
                    }
                }
                RoundButton {
                    id: go
                    anchors.right: parent.right
                    glyph: "check"
                    label: i18n("Connect")
                    onClicked: row.join()
                }
            }
        }
    }
}
