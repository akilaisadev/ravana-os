// SPDX-License-Identifier: GPL-2.0-or-later
// What the lock screen shows. setup-look puts it in place of Plasma's own
// drawing; the locking itself, the password check and the pause after wrong
// tries all stay with Plasma's screen locker. If this file ever fails to load,
// the locker falls back to its built-in screen and stays locked.
import QtQuick
import org.kde.kscreenlocker as ScreenLocker
import org.kde.plasma.private.keyboardindicator as KeyboardIndicator
import org.kde.plasma.private.sessions
import org.kde.plasma.workspace.components as PW
import "file:///usr/share/ravana-os/qml" as Ravana
import "file:///usr/share/ravana-os/qml/words.js" as Words

FocusScope {
    id: ui

    focus: true
    property string message: ""
    /// The account opens without a password: only a button is needed.
    property bool open: false

    function say(text) {
        if (text) {
            message = text;
            forget.restart();
        }
    }
    function send() {
        if (ui.open) {
            Qt.quit();
        } else if (!pause.running) {
            message = "";
            authenticator.respond(pill.text);
        }
    }

    Connections {
        target: authenticator
        function onFailed(kind) {
            if (kind !== 0) {
                return; // fingerprint and smartcard report through onNoninteractiveError
            }
            ui.say(i18nd("plasma_shell_org.kde.plasma.desktop", "Unlocking failed"));
            pill.shake();
            pause.restart();
        }
        function onSucceeded() {
            if (authenticator.hadPrompt) {
                Qt.quit();
            } else {
                ui.open = true;
                unlock.forceActiveFocus();
            }
        }
        function onInfoMessageChanged() { ui.say(authenticator.infoMessage); }
        function onErrorMessageChanged() { ui.say(authenticator.errorMessage); }
        function onPromptChanged() { ui.say(authenticator.prompt); }
        function onPromptForSecretChanged() { pill.field.forceActiveFocus(); }
        function onNoninteractiveError(kind, from) { ui.say(from.errorMessage); }
    }
    Connections {
        target: root
        function onClearPassword() {
            pill.text = "";
            pill.field.forceActiveFocus();
        }
    }
    SessionManagement {
        id: session
        onAboutToSuspend: root.clearPassword()
    }
    KeyboardIndicator.KeyState { id: caps; key: Qt.Key_CapsLock }

    Timer { id: forget; interval: 4000; onTriggered: ui.message = "" }
    Timer {
        id: pause
        interval: 3000
        onTriggered: {
            root.clearPassword();
            authenticator.startAuthenticating();
        }
    }
    Component.onCompleted: {
        authenticator.startAuthenticating();
        pill.field.forceActiveFocus();
    }
    Keys.onEscapePressed: root.clearPassword()

    // the pointer hides while nobody uses it
    MouseArea {
        id: pointer
        anchors.fill: parent
        hoverEnabled: true
        property bool awake: false
        cursorShape: awake ? Qt.ArrowCursor : Qt.BlankCursor
        onPositionChanged: { awake = true; rest.restart(); }
        onPressed: { awake = true; rest.restart(); pill.field.forceActiveFocus(); }
        Timer { id: rest; interval: 5000; onTriggered: pointer.awake = false }
    }

    Rectangle {
        anchors.fill: parent
        color: "#0E0E10"
        opacity: .34
    }

    Ravana.BigClock {
        visible: config.alwaysShowClock
        room: Qt.size(ui.width, ui.height)
        anchors.horizontalCenter: parent.horizontalCenter
        y: Math.round((ui.height - height) * .36)
    }

    Column {
        id: form
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: Math.max(24, Math.round(ui.height * .062)) }
        width: Math.min(360, ui.width - 32)
        spacing: 16

        Loader {
            width: parent.width
            active: config.showMediaControls
            visible: active
            source: "MediaControls.qml"
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: kscreenlocker_userName
            textFormat: Text.PlainText
            color: "#F4F4F6"
            font { family: "Inter"; pixelSize: 20; weight: Font.DemiBold }
        }
        Ravana.PasswordPill {
            id: pill
            visible: !ui.open
            width: parent.width
            text: PasswordSync.password
            hint: i18nd("plasma_shell_org.kde.plasma.desktop", "Password")
            busy: pause.running
            onAccepted: ui.send()
            onTextChanged: PasswordSync.password = text
            Connections {
                target: PasswordSync // the same text on every screen
                function onPasswordChanged() {
                    if (pill.text !== PasswordSync.password) {
                        pill.text = PasswordSync.password;
                    }
                }
            }
        }
        Ravana.PillButton {
            id: unlock
            visible: ui.open
            anchors.horizontalCenter: parent.horizontalCenter
            glyph: "more"
            text: i18nd("plasma_shell_org.kde.plasma.desktop", "Unlock")
            onClicked: Qt.quit()
        }
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            textFormat: Text.PlainText
            color: ui.message || caps.locked ? "#FF9DAE" : "#BDBDC6"
            font { family: "Inter"; pixelSize: 14 }
            text: {
                if (ui.message) {
                    return ui.message;
                }
                if (caps.locked) {
                    return i18nd("plasma_shell_org.kde.plasma.desktop", "Caps Lock is on");
                }
                return Words.tr("Your ten spaces are waiting as you left them.");
            }
        }
    }

    Row {
        anchors { left: parent.left; bottom: parent.bottom; margins: 16 }
        Ravana.PillButton {
            visible: layouts.hasMultipleKeyboardLayouts
            glyph: "keyboard"
            text: layouts.layoutNames.longName
            onClicked: layouts.keyboardLayout.switchToNextLayout()
            PW.KeyboardLayoutSwitcher { id: layouts; anchors.fill: parent; acceptedButtons: Qt.NoButton }
        }
    }
    Row {
        anchors { right: parent.right; bottom: parent.bottom; margins: 16 }
        Ravana.PillButton {
            visible: session.canSwitchUser
            glyph: "person"
            Accessible.name: Words.tr("Switch user")
            onClicked: session.switchUser()
        }
        Ravana.PillButton {
            visible: root.suspendToRamSupported
            glyph: "sleep"
            Accessible.name: Words.tr("Sleep")
            onClicked: root.suspendToRam()
        }
    }

    Loader {
        z: 2
        active: root.viewVisible
        source: "LockOsd.qml"
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 18 }
    }
}
