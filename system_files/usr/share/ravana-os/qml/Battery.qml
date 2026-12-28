// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick

Item {
    id: cell
    property color color: "white"
    property color low: "#F0405E"
    property int percent: 100
    property bool charging: false

    implicitWidth: 25
    implicitHeight: 13

    Rectangle {
        width: 22; height: 13; radius: 4
        color: "transparent"
        border { width: 1.5; color: cell.color }
        Rectangle {
            x: 3; y: 3; height: 7; radius: 1.5
            width: Math.max(2, 16 * Math.min(100, Math.max(0, cell.percent)) / 100)
            color: cell.percent <= 15 && !cell.charging ? cell.low : cell.color
            opacity: cell.charging ? .55 : 1
        }
    }
    Rectangle { x: 23; y: 4; width: 2; height: 5; radius: 1; color: cell.color }
}
