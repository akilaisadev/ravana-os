/*
 * Ravana OS Plasma 6 login splash — centered obsidian glass choreography
 * with pulsing crimson halo rings, breathing aura, crown reveal, and stage bar.
 */
import QtQuick 2.15

Rectangle {
    id: root
    color: "#0C0C0E"
    property int stage: 3

    // Subtle radial crimson vignette glow at screen center
    Image {
        id: glow
        source: "images/glow.png"
        width: 460
        height: 460
        anchors.centerIn: centerStack
        anchors.verticalCenterOffset: -36
        smooth: true
        opacity: 0.35
        SequentialAnimation on opacity {
            loops: Animation.Infinite
            NumberAnimation { to: 0.85; duration: 1600; easing.type: Easing.InOutSine }
            NumberAnimation { to: 0.32; duration: 1600; easing.type: Easing.InOutSine }
        }
    }

    // Concentric expanding crimson pulse rings centered on the crown
    Repeater {
        model: 2
        delegate: Rectangle {
            width: 190
            height: 190
            radius: width / 2
            color: "transparent"
            border.color: "#D21F3C"
            border.width: 1.5
            anchors.centerIn: centerStack
            anchors.verticalCenterOffset: -36
            opacity: 0
            scale: 0.72

            SequentialAnimation on scale {
                loops: Animation.Infinite
                PauseAnimation { duration: index * 950 }
                NumberAnimation { from: 0.72; to: 1.75; duration: 1900; easing.type: Easing.OutCubic }
            }
            SequentialAnimation on opacity {
                loops: Animation.Infinite
                PauseAnimation { duration: index * 950 }
                NumberAnimation { from: 0.45; to: 0.0; duration: 1900; easing.type: Easing.OutQuad }
            }
        }
    }

    Column {
        id: centerStack
        anchors.centerIn: parent
        spacing: 18
        opacity: 0
        scale: 0.88

        Image {
            id: crown
            source: "images/crown.png"
            width: 164
            height: 164
            anchors.horizontalCenter: parent.horizontalCenter
            fillMode: Image.PreserveAspectFit
            smooth: true
            mipmap: true
        }

        Image {
            id: word
            source: "images/wordmark.png"
            width: 164
            fillMode: Image.PreserveAspectFit
            anchors.horizontalCenter: parent.horizontalCenter
            smooth: true
            mipmap: true
            opacity: 0
        }

        Item {
            width: 210
            height: 16
            anchors.horizontalCenter: parent.horizontalCenter

            Rectangle {
                id: track
                width: 200
                height: 3
                radius: 1.5
                color: "#22FFFFFF"
                anchors.centerIn: parent

                Rectangle {
                    height: parent.height
                    radius: 1.5
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0.0; color: "#D21F3C" }
                        GradientStop { position: 1.0; color: "#FF5A74" }
                    }
                    width: parent.width * Math.min(1, Math.max(0.08, root.stage / 6))
                    Behavior on width { NumberAnimation { duration: 420; easing.type: Easing.OutCubic } }
                }
            }
        }
    }

    SequentialAnimation {
        running: true
        ParallelAnimation {
            NumberAnimation { target: centerStack; property: "opacity"; to: 1; duration: 600; easing.type: Easing.OutCubic }
            NumberAnimation { target: centerStack; property: "scale"; to: 1; duration: 850; easing.type: Easing.OutBack }
        }
        NumberAnimation { target: word; property: "opacity"; to: 0.94; duration: 450; easing.type: Easing.OutCubic }
    }
}
