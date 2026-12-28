// SPDX-License-Identifier: GPL-2.0-or-later
// The password field. It only collects the text and hands it on; checking it is
// the job of the screen locker or the sign-in service.
import QtQuick
import "words.js" as Words

Rectangle {
    id: pill

    property alias text: field.text
    property alias field: field
    property string hint
    property bool busy: false
    signal accepted

    function shake() { wobble.restart(); }

    implicitWidth: 360
    implicitHeight: 56
    radius: 28
    color: "#232327"
    border { width: field.activeFocus ? 2 : 1; color: field.activeFocus ? "#F0405E" : "#5A5A63" }

    transform: Translate { id: nudge }
    SequentialAnimation {
        id: wobble
        NumberAnimation { target: nudge; property: "x"; to: -10; duration: 50 }
        NumberAnimation { target: nudge; property: "x"; to: 8; duration: 70 }
        NumberAnimation { target: nudge; property: "x"; to: -5; duration: 70 }
        NumberAnimation { target: nudge; property: "x"; to: 0; duration: 60 }
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.IBeamCursor
        onPressed: mouse => { field.forceActiveFocus(); mouse.accepted = false; }
    }
    TextInput {
        id: field
        anchors { left: parent.left; leftMargin: 24; right: eye.left; rightMargin: 8; verticalCenter: parent.verticalCenter }
        clip: true
        focus: true
        // read-only instead of disabled: a disabled field would lose the keyboard
        readOnly: pill.busy
        echoMode: eye.checked ? TextInput.Normal : TextInput.Password
        inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
        selectByMouse: true
        color: "#F4F4F6"
        selectionColor: "#D91F42"
        font { family: "Inter"; pixelSize: 16 }
        Accessible.name: pill.hint
        Accessible.passwordEdit: true
        onAccepted: if (!pill.busy) pill.accepted()
        Text {
            visible: !field.text
            text: pill.hint
            color: "#A6A6AF"
            font: field.font
        }
    }
    PillButton {
        id: eye
        anchors { right: go.left; verticalCenter: parent.verticalCenter }
        visible: field.text.length > 0
        checkable: true
        glyph: checked ? "eyeoff" : "eye"
        Accessible.name: checked ? Words.tr("Hide password") : Words.tr("Show password")
        onClicked: field.forceActiveFocus()
        // never leave a password readable once the field was emptied
        onVisibleChanged: checked = false
    }
    PillButton {
        id: go
        anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
        enabled: !pill.busy
        glyph: "more"
        Accessible.name: pill.hint
        background: Rectangle {
            radius: 22
            color: go.down ? "#B3162F" : go.hovered ? "#E8314F" : "#D91F42"
            opacity: pill.busy ? .5 : 1
            border { width: go.visualFocus ? 2 : 0; color: "white" }
        }
        onClicked: pill.accepted()
    }
}
