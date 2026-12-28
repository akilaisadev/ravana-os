// SPDX-License-Identifier: GPL-2.0-or-later
// A quiet button for the corners of the lock and sign-in screens.
import QtQuick
import QtQuick.Templates as T

T.AbstractButton {
    id: button
    property string glyph
    property color ink: "#F4F4F6"

    implicitWidth: label.visible ? label.x + label.implicitWidth + 16 : 44
    implicitHeight: 44
    hoverEnabled: true
    focusPolicy: Qt.TabFocus
    Accessible.name: text
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    background: Rectangle {
        radius: 22
        color: Qt.alpha(button.ink, button.down ? .18 : button.hovered ? .10 : 0)
        border { width: button.visualFocus ? 2 : 0; color: "#F0405E" }
    }
    contentItem: Item {
        Glyph { x: 11; anchors.verticalCenter: parent.verticalCenter; name: button.glyph; color: button.ink }
        Text {
            id: label
            x: 42
            visible: text.length > 0
            anchors.verticalCenter: parent.verticalCenter
            text: button.text
            color: button.ink
            font { family: "Inter"; pixelSize: 14; weight: Font.Medium }
        }
    }
}
