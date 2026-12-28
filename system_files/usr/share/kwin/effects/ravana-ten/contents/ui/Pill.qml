// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick

Rectangle {
    id: pill

    property real u: 1
    property alias text: label.text
    property color ink
    property color ring
    signal used

    width: label.implicitWidth + Math.round(36 * u)
    height: Math.round(44 * u)
    radius: height / 2
    border.width: activeFocus ? 2 : 0
    border.color: ring

    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: text
    Accessible.onPressAction: used()
    Keys.onReturnPressed: used()
    Keys.onEnterPressed: used()
    Keys.onSpacePressed: used()

    Text {
        id: label
        anchors.centerIn: parent
        color: pill.ink
        font.pixelSize: Math.round(14 * pill.u)
        font.weight: Font.DemiBold
    }
    Rectangle {
        anchors.fill: parent
        radius: parent.radius
        color: pill.ink
        opacity: tap.pressed ? .16 : over.hovered ? .08 : 0
    }
    HoverHandler {
        id: over
        cursorShape: Qt.PointingHandCursor
    }
    TapHandler {
        id: tap
        gesturePolicy: TapHandler.WithinBounds
        onTapped: pill.used()
    }
}
