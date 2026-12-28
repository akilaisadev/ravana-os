// SPDX-License-Identifier: GPL-2.0-or-later
// The time and the date, large. Used by the lock and the sign-in screen.
import QtQuick

Column {
    id: clock

    property color ink: "#F4F4F6"
    property color soft: "#D4D4DB"
    /// The room it may use.
    property size room: Qt.size(1440, 900)
    property date now: new Date()
    readonly property int digits: Math.round(Math.max(72, Math.min(200, room.height * .222, room.width * .28)))

    spacing: 0

    Timer {
        // wakes once a minute, on the minute
        interval: 60000 - clock.now.getSeconds() * 1000 - clock.now.getMilliseconds() + 50
        running: clock.visible
        repeat: true
        onTriggered: clock.now = new Date()
    }

    Text {
        id: time
        anchors.horizontalCenter: parent.horizontalCenter
        height: clock.digits * .92
        verticalAlignment: Text.AlignVCenter
        // the locale's own order, without seconds or AM/PM
        text: Qt.formatTime(clock.now, /[aA]/.test(Qt.locale().timeFormat(Locale.ShortFormat)) ? "h:mm ap" : "HH:mm").replace(/[^\d:.]/g, "")
        color: clock.ink
        renderType: Text.CurveRendering
        font {
            family: "Inter"
            weight: Font.DemiBold
            pixelSize: clock.digits
            letterSpacing: -clock.digits * .055
            features: ({ "tnum": 1 })
        }
    }
    Text {
        anchors.horizontalCenter: parent.horizontalCenter
        topPadding: Math.round(clock.digits * .06)
        text: clock.now.toLocaleDateString(Qt.locale(), "dddd d MMMM")
        color: clock.soft
        font { family: "Inter"; pixelSize: 22 }
    }
}
