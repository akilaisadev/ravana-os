// SPDX-License-Identifier: GPL-2.0-or-later
// One line-drawn picture on a 24 px grid, sharp at every size.
import QtQuick
import QtQuick.Shapes

Item {
    id: glyph

    property string name
    property color color: "white"
    property real weight: 1.8

    readonly property var paths: ({
        wifi: "M4 10a11.5 11.5 0 0 1 16 0M7 13.5a7 7 0 0 1 10 0M12 17.8v.01",
        cable: "M8 4.5h8v6H8zM12 10.500V15M6 19.500V15h12v4.500",
        offline: "M4 10a11.500 11.500 0 0 1 16 0M7 13.500a7 7 0 0 1 10 0M12 17.800v.01M5 19.500 19 4.500",
        sound: "M4 9.5v5h3.5L12 18.500v-13L7.500 9.500zM15.500 9a4.500 4.500 0 0 1 0 6M18 6.500a8 8 0 0 1 0 11",
        mute: "M4 9.500v5h3.500L12 18.500v-13L7.500 9.500zM16 9.500l5 5M21 9.500l-5 5",
        bluetooth: "M7.500 8.500l9 7-4.500 4V4.500l4.500 4-9 7",
        shield: "M12 4l7 2.500v5c0 4.300-3 7-7 8.500-4-1.500-7-4.200-7-8.500v-5z",
        phone: "M6 4.500h3.500l1.500 4-2 1.500a11 11 0 0 0 5 5l1.500-2 4 1.500V18a2 2 0 0 1-2 2A14.500 14.500 0 0 1 4 6.500a2 2 0 0 1 2-2z",
        moon: "M19 14.500A7.500 7.500 0 0 1 9.500 5a7.500 7.500 0 1 0 9.500 9.500z",
        bell: "M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 1.500h-15zM10.500 20.500h3",
        sun: "M12 8.500a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7zM12 3.500v1.500M12 19v1.500M3.500 12H5M19 12h1.500M6 6l1 1M17 17l1 1M18 6l-1 1M7 17l-1 1",
        settings: "M4 8h8.500M16.500 8H20M4 16h3.500M11.500 16H20M16.500 8a2 2 0 1 1-4 0 2 2 0 0 1 4 0zM11.500 16a2 2 0 1 1-4 0 2 2 0 0 1 4 0z",
        lock: "M6.500 11h11v8.500h-11zM8.500 11V8a3.500 3.500 0 0 1 7 0v3",
        power: "M12 4v7.500M7.500 7a7 7 0 1 0 9 0",
        bolt: "M13 4 6.500 13.500H12L11 20l6.500-9.500H12z",
        back: "M14 6l-6 6 6 6",
        sleep: "M7.500 7h9l-9 10h9",
        restart: "M19 12a7 7 0 1 1-2.200-5.100M19 4.500v4h-4",
        person: "M12 11.500a3.500 3.500 0 1 0 0-7 3.500 3.500 0 0 0 0 7zM5 19.500a7 7 0 0 1 14 0",
        keyboard: "M3.500 7h17v10h-17zM7 10.500v.01M10.300 10.500v.01M13.700 10.500v.01M17 10.500v.01M8.500 14h7",
        eye: "M3.500 12s3-5.500 8.500-5.500 8.500 5.500 8.500 5.500-3 5.500-8.500 5.500S3.500 12 3.500 12zM12 14.500a2.500 2.500 0 1 0 0-5 2.500 2.500 0 0 0 0 5z",
        eyeoff: "M3.500 12s3-5.500 8.500-5.500 8.500 5.500 8.500 5.500-3 5.500-8.500 5.500S3.500 12 3.500 12zM5.500 18.500l13-13",
        more: "M10 6l6 6-6 6",
        check: "M5.500 12.500l4 4 9-9",
        close: "M7.500 7.500l9 9M16.500 7.500l-9 9"
    })

    implicitWidth: 22
    implicitHeight: 22

    Shape {
        width: 24
        height: 24
        scale: glyph.width / 24
        transformOrigin: Item.TopLeft
        preferredRendererType: Shape.CurveRenderer
        ShapePath {
            strokeColor: glyph.color
            strokeWidth: glyph.weight
            fillColor: "transparent"
            capStyle: ShapePath.RoundCap
            joinStyle: ShapePath.RoundJoin
            PathSvg { path: glyph.paths[glyph.name] || "" }
        }
    }
}
