// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kwin.decoration

DecorationButton {
    id: button

    property color ink: "white"
    property color ground: "black"
    property bool danger: false
    readonly property bool lit: enabled && (hovered || pressed)
    readonly property color stroke: danger && lit ? "white" : Qt.alpha(ink, enabled ? 1 : .35)
    readonly property color under: back.color.a > 0 ? Qt.tint(ground, back.color) : ground

    width: 36
    height: 32

    Rectangle {
        id: back
        z: -1
        anchors.fill: parent
        radius: 10
        color: !button.lit ? "transparent" : button.danger ? (button.pressed ? "#B3162F" : "#D91F42") : Qt.alpha(button.ink, button.pressed ? .18 : .10)
    }
}
