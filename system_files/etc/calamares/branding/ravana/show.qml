// SPDX-License-Identifier: GPL-3.0-or-later
// Shown while files are copied.
import QtQuick
import calamares.slideshow 1.0
import "file:///usr/share/ravana-os/qml/words.js" as Words

Presentation {
    id: show

    readonly property var words: [
        ["Ten spaces, one crown", "Give each job its own space. Click the crown in the bar to see all ten."],
        ["Everything in one search", "Press the magnifier and start typing to find an app or a setting."],
        ["Day or night", "Change the whole look at any time from the panel beside the clock."]
    ]
    property int at: 0

    function onActivate() {}
    function onLeave() {}

    Timer {
        interval: 9000
        repeat: true
        running: true
        onTriggered: show.at = (show.at + 1) % show.words.length
    }

    Item {
        anchors.fill: parent
        Rectangle { anchors.fill: parent; color: "#FFFFFF" }
        Image {
            id: fan
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 8 }
            height: Math.round(parent.height * .62)
            source: "file:///usr/share/wallpapers/RavanaLight/contents/images/1920x1080.jpg"
            sourceSize.width: 1920
            fillMode: Image.PreserveAspectCrop
            verticalAlignment: Image.AlignBottom
        }
        Text {
            id: title
            anchors { horizontalCenter: parent.horizontalCenter; top: fan.bottom; topMargin: 28 }
            text: Words.tr(show.words[show.at][0])
            color: "#18181B"
            font { family: "Inter"; pixelSize: 26; weight: Font.DemiBold; letterSpacing: -.5 }
        }
        Text {
            anchors { horizontalCenter: parent.horizontalCenter; top: title.bottom; topMargin: 8 }
            width: Math.min(460, parent.width - 48)
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: Words.tr(show.words[show.at][1])
            color: "#585861"
            font { family: "Inter"; pixelSize: 15 }
        }
    }
}
