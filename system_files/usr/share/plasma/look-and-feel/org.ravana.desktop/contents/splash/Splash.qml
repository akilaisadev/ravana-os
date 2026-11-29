/*
 * Ravana OS Plasma 6 login splash — "Ignition".
 *
 *   0.00-0.90 s  a neon light stroke traces the crown outline (live vectors)
 *   0.55-1.35 s  liquid crimson fills the crystal bottom-up, bright meniscus
 *   1.20-1.60 s  the outline dissolves into the solid crown
 *   1.25-1.75 s  a specular sheen sweeps the facets
 *   then         a crimson bloom breathes behind it, the sheen returns, and a
 *                thin pill bar with a travelling gleam shows session progress
 *
 * Same choreography and geometry as the Plymouth boot theme. Outlines come
 * from crown.js (generated from the master vector), the crystal is an SVG
 * rendered at the screen's device pixel ratio: sharp at every scale factor.
 */
import QtQuick
import QtQuick.Shapes
import QtQuick.Effects
import "crown.js" as Crown

Rectangle {
    id: root
    color: "#000000"
    property int stage: 0
    readonly property real progress: Math.min(1, Math.max(0.04, stage / 6))

    readonly property real strokeW: 1.4
    property real trace: 0      // 0..1 outline drawn
    property real fill: 0       // 0..1 liquid level
    property real sheen: -1     // 0..1 sweep position, <0 hidden

    // ---- Bloom ----------------------------------------------------------------
    Image {
        id: bloom
        source: "images/bloom.png"
        width: 320
        height: 320
        anchors.centerIn: crownBox
        anchors.verticalCenterOffset: 4
        smooth: true
        opacity: 0
    }

    Item {
        id: crownBox
        width: Crown.size
        height: Crown.size
        anchors.centerIn: parent

        // ---- Liquid fill --------------------------------------------------------
        Item {
            id: liquid
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            height: parent.height * root.fill
            clip: true
            Image {
                anchors.bottom: parent.bottom
                anchors.horizontalCenter: parent.horizontalCenter
                width: crownBox.width
                height: crownBox.height
                source: "images/crown.svg"
                sourceSize: Qt.size(width, height)
                smooth: true
                antialiasing: true
            }
        }

        // ---- Light effects confined to the crown (meniscus + sheen) ------------
        Item {
            id: fxSource
            anchors.fill: parent
            visible: false
            layer.enabled: true

            Rectangle {   // meniscus: bright line riding the liquid surface
                width: parent.width
                height: 1.5
                y: parent.height * (1 - root.fill) - 0.75
                visible: root.fill > 0 && root.fill < 1
                color: "#FFFFFF"
            }
            Rectangle {   // glow just under the surface
                width: parent.width
                height: 10
                y: parent.height * (1 - root.fill)
                visible: root.fill > 0 && root.fill < 1
                gradient: Gradient {
                    GradientStop { position: 0.0; color: "#8CFFDCE6" }
                    GradientStop { position: 1.0; color: "#00FFDCE6" }
                }
            }
            Rectangle {   // specular sheen band
                width: parent.width * 0.5
                height: parent.height * 2.4
                rotation: 22
                y: -parent.height * 0.7
                x: -width * 1.5 + root.sheen * (parent.width + width * 2.2)
                visible: root.sheen >= 0
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#00FFFFFF" }
                    GradientStop { position: 0.5; color: "#8CFFFFFF" }
                    GradientStop { position: 1.0; color: "#00FFFFFF" }
                }
            }
        }
        Image {
            id: crownMask
            anchors.fill: parent
            source: "images/crown-mask.svg"
            sourceSize: Qt.size(width, height)
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            anchors.fill: parent
            source: fxSource
            maskEnabled: true
            maskSource: crownMask
            maskThresholdMin: 0.5
            maskSpreadAtMin: 0.5
        }

        // ---- Neon trace -----------------------------------------------------------
        Item {
            id: traceGroup
            anchors.fill: parent
            opacity: 1

            Shape {
                id: traceShape
                anchors.fill: parent
                layer.enabled: true
                layer.samples: 8
                layer.smooth: true

                ShapePath {
                    readonly property real l: Crown.paths[0].len / root.strokeW
                    strokeColor: "#FFE6EB"; strokeWidth: root.strokeW; fillColor: "transparent"
                    joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.FlatCap
                    strokeStyle: ShapePath.DashLine
                    dashPattern: [l, l + 2]
                    dashOffset: l * (1 - root.trace)
                    PathSvg { path: Crown.paths[0].d }
                }
                ShapePath {
                    readonly property real l: Crown.paths[1].len / root.strokeW
                    strokeColor: "#FFE6EB"; strokeWidth: root.strokeW; fillColor: "transparent"
                    joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.FlatCap
                    strokeStyle: ShapePath.DashLine
                    dashPattern: [l, l + 2]
                    dashOffset: l * (1 - root.trace)
                    PathSvg { path: Crown.paths[1].d }
                }
                ShapePath {
                    readonly property real l: Crown.paths[2].len / root.strokeW
                    strokeColor: "#FFE6EB"; strokeWidth: root.strokeW; fillColor: "transparent"
                    joinStyle: ShapePath.MiterJoin; capStyle: ShapePath.FlatCap
                    strokeStyle: ShapePath.DashLine
                    dashPattern: [l, l + 2]
                    dashOffset: l * (1 - root.trace)
                    PathSvg { path: Crown.paths[2].d }
                }
            }

            // neon glow: tinted, blurred copy of the stroke underneath it
            MultiEffect {
                anchors.fill: traceShape
                source: traceShape
                z: -1
                autoPaddingEnabled: true
                blurEnabled: true
                blurMax: 32
                blur: 0.7
                colorization: 1.0
                colorizationColor: "#FF2E55"
                brightness: 0.35
            }
        }
    }

    // ---- Progress pill with travelling gleam ----------------------------------
    Rectangle {
        id: track
        width: 168
        height: 4
        radius: height / 2
        color: "#29FFFFFF"
        antialiasing: true
        anchors.horizontalCenter: parent.horizontalCenter
        y: crownBox.y + crownBox.height / 2 + 54 + 56
        opacity: 0

        Rectangle {
            id: fillBar
            height: parent.height
            radius: height / 2
            color: "#F5FFFFFF"
            antialiasing: true
            clip: true
            width: Math.max(height, parent.width * root.progress)
            Behavior on width { NumberAnimation { duration: 650; easing.type: Easing.OutCubic } }

            Rectangle {
                id: gleam
                width: 48
                height: parent.height
                x: -width
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: "#00FF4D6D" }
                    GradientStop { position: 0.5; color: "#FFFF4D6D" }
                    GradientStop { position: 1.0; color: "#00FF4D6D" }
                }
                SequentialAnimation on x {
                    loops: Animation.Infinite
                    NumberAnimation { from: -48; to: 168; duration: 1400; easing.type: Easing.InOutSine }
                    PauseAnimation { duration: 500 }
                }
            }
        }
    }

    // ---- Choreography -----------------------------------------------------------
    ParallelAnimation {
        id: ignition
        running: true
        NumberAnimation { target: root; property: "trace"; from: 0; to: 1; duration: 900; easing.type: Easing.InOutCubic }
        SequentialAnimation {
            PauseAnimation { duration: 550 }
            NumberAnimation { target: root; property: "fill"; from: 0; to: 1; duration: 800; easing.type: Easing.OutCubic }
        }
        SequentialAnimation {
            PauseAnimation { duration: 1200 }
            NumberAnimation { target: traceGroup; property: "opacity"; to: 0; duration: 400; easing.type: Easing.InOutCubic }
        }
        SequentialAnimation {
            PauseAnimation { duration: 600 }
            NumberAnimation { target: bloom; property: "opacity"; to: 0.62; duration: 800; easing.type: Easing.OutCubic }
            NumberAnimation { target: bloom; property: "opacity"; to: 0.36; duration: 400; easing.type: Easing.InOutCubic }
            ScriptAction { script: breathe.start() }
        }
        SequentialAnimation {
            PauseAnimation { duration: 1250 }
            NumberAnimation { target: root; property: "sheen"; from: 0; to: 1; duration: 500; easing.type: Easing.InOutCubic }
            PropertyAction { target: root; property: "sheen"; value: -1 }
            ScriptAction { script: shimmer.start() }
        }
        SequentialAnimation {
            PauseAnimation { duration: 1600 }
            NumberAnimation { target: track; property: "opacity"; to: 1; duration: 500; easing.type: Easing.OutCubic }
        }
    }

    SequentialAnimation {
        id: breathe
        loops: Animation.Infinite
        NumberAnimation { target: bloom; property: "opacity"; to: 0.46; duration: 1900; easing.type: Easing.InOutSine }
        NumberAnimation { target: bloom; property: "opacity"; to: 0.32; duration: 1900; easing.type: Easing.InOutSine }
    }

    SequentialAnimation {
        id: shimmer
        loops: Animation.Infinite
        PauseAnimation { duration: 2600 }
        NumberAnimation { target: root; property: "sheen"; from: 0; to: 1; duration: 700; easing.type: Easing.InOutCubic }
        PropertyAction { target: root; property: "sheen"; value: -1 }
    }
}
