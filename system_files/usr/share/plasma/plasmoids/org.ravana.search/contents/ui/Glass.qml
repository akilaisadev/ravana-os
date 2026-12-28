// SPDX-License-Identifier: GPL-2.0-or-later
// The magnifying glass, drawn so it is sharp at every size.
import QtQuick
import QtQuick.Shapes

Shape {
    id: glass
    property color color: "white"
    preferredRendererType: Shape.CurveRenderer
    ShapePath {
        strokeColor: glass.color
        strokeWidth: glass.width / 11
        fillColor: "transparent"
        capStyle: ShapePath.RoundCap
        PathAngleArc {
            centerX: glass.width * .44; centerY: glass.height * .44
            radiusX: glass.width * .28; radiusY: radiusX
            startAngle: 45; sweepAngle: 360
        }
        PathLine { x: glass.width * .84; y: glass.height * .84 }
    }
}
