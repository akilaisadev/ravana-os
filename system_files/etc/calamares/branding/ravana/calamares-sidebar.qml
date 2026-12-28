// SPDX-License-Identifier: GPL-3.0-or-later
// The steps on the left: a waking bar marks each one that is done.
import QtQuick
import io.calamares.ui 1.0
import io.calamares.core 1.0
import "file:///usr/share/ravana-os/qml/words.js" as Words

Rectangle {
    id: side
    width: 248
    height: 680
    color: "#ECECEF"

    Row {
        x: 20
        y: 32
        spacing: 10
        Image {
            width: 28
            height: 28
            source: "file:///usr/share/ravana-os/images/crown.svg"
            sourceSize: Qt.size(64, 64)
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: Branding.string(Branding.ShortProductName)
            color: "#18181B"
            font { family: "Inter"; pixelSize: 17; weight: Font.DemiBold }
        }
    }

    Column {
        x: 20
        y: 108
        spacing: 4
        Repeater {
            model: ViewManager
            Item {
                id: step
                required property int index
                required property string display
                readonly property bool now: index === ViewManager.currentStepIndex
                readonly property bool done: index < ViewManager.currentStepIndex
                width: side.width - 32
                height: 40
                Accessible.role: Accessible.ListItem
                Accessible.name: display + (now ? ", current step" : done ? ", done" : "")
                Rectangle {
                    x: 0
                    anchors.verticalCenter: parent.verticalCenter
                    width: 6
                    height: step.now ? 28 : 16
                    radius: 3
                    color: step.now || step.done ? "#C81E3C" : "#B9B9C2"
                    Behavior on height { NumberAnimation { duration: 180; easing.type: Easing.OutCubic } }
                }
                Text {
                    x: 20
                    width: parent.width - 20
                    anchors.verticalCenter: parent.verticalCenter
                    elide: Text.ElideRight
                    text: step.display
                    color: step.now ? "#18181B" : "#585861"
                    font { family: "Inter"; pixelSize: 15; weight: step.now ? Font.DemiBold : Font.Normal }
                }
            }
        }
    }

    Column {
        anchors { left: parent.left; leftMargin: 20; bottom: parent.bottom; bottomMargin: 28 }
        spacing: 8
        Text { text: Words.tr("Made by"); color: "#585861"; font { family: "Inter"; pixelSize: 13 } }
        Image {
            width: 84
            height: 24
            source: "file:///usr/share/ravana-os/images/nvylo-day.svg"
            sourceSize: Qt.size(168, 48)
        }
    }
}
