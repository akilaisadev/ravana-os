// SPDX-License-Identifier: GPL-2.0-or-later
// The sign-in screen: the same picture and field as the lock screen, plus a
// choice of account when the computer has more than one.
import QtQuick
import "file:///usr/share/ravana-os/qml" as Ravana
import "file:///usr/share/ravana-os/qml/words.js" as Words

FocusScope {
    id: ui

    width: 1440
    height: 900
    focus: true
    property string message: ""
    property bool busy: false
    /// Type a name instead of picking one: no known accounts, or asked for.
    property bool typing: userModel.count === 0
    property int chosen: Math.max(0, userModel.lastIndex)
    property int sessionIndex: sessionModel.lastIndex
    readonly property string account: typing ? nameField.text : people.count > chosen && people.itemAt(chosen) ? people.itemAt(chosen).login : userModel.lastUser

    function go() {
        if (account && !busy) {
            message = "";
            busy = true;
            unstick.restart();
            sddm.login(account, pill.text, sessionIndex);
        }
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            ui.busy = false;
            pill.text = "";
            ui.message = Words.tr("That password is not right. Try again.");
            pill.shake();
            pill.field.forceActiveFocus();
        }
        function onInformationMessage(text) { ui.message = text; }
    }
    // never stay stuck if the service does not answer
    Timer { id: unstick; interval: 20000; onTriggered: ui.busy = false }
    Timer { interval: 200; running: true; onTriggered: (ui.typing ? nameField : pill.field).forceActiveFocus() }

    Rectangle { anchors.fill: parent; color: "#0E0E10" }
    Image {
        anchors.fill: parent
        source: config.background
        sourceSize: Qt.size(ui.width * Screen.devicePixelRatio, 0)
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        opacity: status === Image.Ready ? .66 : 0
        Behavior on opacity { NumberAnimation { duration: 240 } }
    }

    Ravana.BigClock {
        room: Qt.size(ui.width, ui.height)
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round((ui.height - height) * .3)
        visible: y + height < form.y - 16
    }

    Column {
        id: form
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: Math.max(24, Math.round(ui.height * .062)) }
        width: Math.min(360, ui.width - 32)
        spacing: 16

        Flow {
            // one button for each person, when there is more than one
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(implicitWidth, ui.width - 32)
            visible: !ui.typing && people.count > 1
            spacing: 8
            Repeater {
                id: people
                model: userModel
                Ravana.PillButton {
                    id: person
                    required property int index
                    required property string name
                    required property string realName
                    readonly property string login: name
                    readonly property string shown: realName || name
                    text: shown
                    glyph: "person"
                    checkable: true
                    checked: ui.chosen === index
                    background: Rectangle {
                        radius: 22
                        color: ui.chosen === person.index ? "#3A3A42" : person.hovered ? "#2A2A30" : "#1D1D21"
                        border { width: person.visualFocus || ui.chosen === person.index ? 2 : 0; color: "#F0405E" }
                    }
                    onClicked: {
                        ui.chosen = index;
                        pill.text = "";
                        pill.field.forceActiveFocus();
                    }
                }
            }
        }
        Text {
            visible: !ui.typing && people.count === 1
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: people.count === 1 && people.itemAt(0) ? people.itemAt(0).shown : ""
            textFormat: Text.PlainText
            color: "#F4F4F6"
            font { family: "Inter"; pixelSize: 20; weight: Font.DemiBold }
        }
        Rectangle {
            visible: ui.typing
            width: parent.width
            height: 56
            radius: 28
            color: "#232327"
            border { width: nameField.activeFocus ? 2 : 1; color: nameField.activeFocus ? "#F0405E" : "#5A5A63" }
            TextInput {
                id: nameField
                anchors { left: parent.left; right: parent.right; margins: 24; verticalCenter: parent.verticalCenter }
                clip: true
                color: "#F4F4F6"
                selectionColor: "#D91F42"
                inputMethodHints: Qt.ImhNoAutoUppercase | Qt.ImhNoPredictiveText
                font { family: "Inter"; pixelSize: 16 }
                Accessible.name: Words.tr("Account name")
                KeyNavigation.tab: pill.field
                onAccepted: pill.field.forceActiveFocus()
                Text { visible: !nameField.text; text: Words.tr("Account name"); color: "#A6A6AF"; font: nameField.font }
            }
        }
        Ravana.PasswordPill {
            id: pill
            width: parent.width
            hint: Words.tr("Password")
            busy: ui.busy
            onAccepted: ui.go()
        }
        Text {
            width: parent.width
            height: 20
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            textFormat: Text.PlainText
            color: ui.message || keyboard.capsLock ? "#FF9DAE" : "#BDBDC6"
            font { family: "Inter"; pixelSize: 14 }
            text: ui.message || (keyboard.capsLock ? Words.tr("Caps Lock is on") : ui.busy ? Words.tr("Signing in") : "")
        }
    }

    Row {
        anchors { left: parent.left; bottom: parent.bottom; margins: 16 }
        Ravana.PillButton {
            visible: keyboard.layouts.length > 1
            glyph: "keyboard"
            text: keyboard.layouts.length > 1 ? keyboard.layouts[keyboard.currentLayout].longName : ""
            Accessible.name: Words.tr("Keyboard layout") + ": " + text
            onClicked: keyboard.currentLayout = (keyboard.currentLayout + 1) % keyboard.layouts.length
        }
        Ravana.PillButton {
            // only shown when there is a choice, such as Wayland and X11
            visible: sessions.count > 1
            glyph: "settings"
            text: sessions.count > ui.sessionIndex && ui.sessionIndex >= 0 && sessions.itemAt(ui.sessionIndex) ? sessions.itemAt(ui.sessionIndex).title : ""
            Accessible.name: Words.tr("Desktop") + ": " + text
            onClicked: ui.sessionIndex = (ui.sessionIndex + 1) % sessions.count
        }
        Repeater {
            id: sessions
            model: sessionModel
            Item { required property string name; readonly property string title: name; visible: false }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 16 }
        Ravana.PillButton {
            visible: userModel.count > 0
            glyph: "person"
            Accessible.name: ui.typing ? Words.tr("Pick an account") : Words.tr("Use another account")
            onClicked: {
                ui.typing = !ui.typing;
                (ui.typing ? nameField : pill.field).forceActiveFocus();
            }
        }
        Ravana.PillButton { visible: sddm.canSuspend; glyph: "sleep"; Accessible.name: Words.tr("Sleep"); onClicked: sddm.suspend() }
        Ravana.PillButton { visible: sddm.canReboot; glyph: "restart"; Accessible.name: Words.tr("Restart"); onClicked: sddm.reboot() }
        Ravana.PillButton { visible: sddm.canPowerOff; glyph: "power"; Accessible.name: Words.tr("Turn off"); onClicked: sddm.powerOff() }
    }
}
