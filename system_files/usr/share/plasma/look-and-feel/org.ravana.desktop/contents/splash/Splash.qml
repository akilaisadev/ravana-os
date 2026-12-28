// SPDX-License-Identifier: GPL-2.0-or-later
// Shown while the desktop loads: the same crown and ten bars as the start-up
// screen, so one follows the other without a jump. Bars wake with real stages.
import QtQuick

Rectangle {
    id: splash
    color: "#0B0B0D"

    property int stage: 0 // set by Plasma, 0 to 6
    property int awake: 0
    readonly property int allowed: stage >= 5 ? 10 : 1 + Math.floor(stage * 1.8)

    Timer {
        interval: 140
        repeat: true
        running: splash.awake < splash.allowed
        onTriggered: splash.awake++
    }

    Column {
        anchors.centerIn: parent
        spacing: 56

        Image {
            anchors.horizontalCenter: parent.horizontalCenter
            source: "file:///usr/share/ravana-os/images/crown.svg"
            width: 148
            height: 148
            sourceSize: Qt.size(width, height)
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            height: 48
            spacing: 9
            Repeater {
                model: [19, 26, 32, 40, 48, 48, 40, 32, 26, 19]
                Rectangle {
                    required property int index
                    required property int modelData
                    readonly property bool lit: index < splash.awake
                    anchors.bottom: parent.bottom
                    width: 10
                    height: Math.round(modelData * (lit ? 1 : .55))
                    radius: 5
                    color: lit ? "#F0405E" : "#2A2A30"
                    Behavior on height { NumberAnimation { duration: 280; easing.type: Easing.OutCubic } }
                    Behavior on color { ColorAnimation { duration: 280 } }
                }
            }
        }
    }
    Image {
        anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 56 }
        source: "file:///usr/share/ravana-os/images/nvylo-night.svg"
        width: 98
        height: 28
        sourceSize: Qt.size(width, height)
    }
}
