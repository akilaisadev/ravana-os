// SPDX-License-Identifier: GPL-2.0-or-later
// The ten blades. Used by the wallpaper and by the "ten spaces" view.
// Only two pictures are in memory at rest: the fan, and the one lit blade.
import QtQuick
import "../images/blades.js" as Blades

Item {
    id: fan

    property int lit: -1
    property bool dark: true
    property int fadeTime: 220
    readonly property string look: dark ? "dark" : "light"
    // a 4K picture on a small screen costs tens of megabytes for nothing
    readonly property string size: height * Screen.devicePixelRatio <= Blades.height / 2 ? "-half.jpg" : ".jpg"
    signal ready()

    clip: true

    Item {
        id: board
        readonly property real k: Math.max(fan.height / Blades.height, fan.width / Blades.width)
        // whole pixels, so the picture is never resampled twice
        width: Math.round(Blades.width * k)
        height: Math.round(Blades.height * k)
        x: Math.round((fan.width - width) / 2)
        y: fan.height - height

        Image {
            id: base
            anchors.fill: parent
            source: Qt.resolvedUrl("../images/" + fan.look + fan.size)
            sourceSize: Qt.size(Math.round(board.width * Screen.devicePixelRatio), Math.round(board.height * Screen.devicePixelRatio))
            asynchronous: true
            cache: false
            onStatusChanged: if (status === Image.Ready) fan.ready()
        }

        component Blade: Image {
            property int index: -1
            readonly property var box: index >= 0 ? Blades.boxes[index] : [0, 0, 1, 1]
            x: box[0] * board.k
            y: box[1] * board.k
            width: box[2] * board.k
            height: box[3] * board.k
            sourceSize: Qt.size(Math.round(width * Screen.devicePixelRatio), Math.round(height * Screen.devicePixelRatio))
            source: index >= 0 ? Qt.resolvedUrl("../images/" + fan.look + "-" + index + fan.size) : ""
            asynchronous: true
            cache: false
            opacity: 0
            visible: opacity > 0
        }

        Blade { id: one }
        Blade { id: two }
    }

    property Blade front: one
    property Blade back: two

    function show(i) {
        if (front.index === i) {
            return;
        }
        const old = front;
        front = back;
        back = old;
        front.index = i;
        rise.restart();
    }

    onLitChanged: show(lit)
    Component.onCompleted: show(lit)

    ParallelAnimation {
        id: rise
        NumberAnimation { target: fan.front; property: "opacity"; to: fan.front.index >= 0 ? 1 : 0; duration: fan.fadeTime; easing.type: Easing.OutCubic }
        NumberAnimation { target: fan.back; property: "opacity"; to: 0; duration: fan.fadeTime; easing.type: Easing.OutCubic }
        onFinished: fan.back.index = -1 // gives its memory back
    }
}
