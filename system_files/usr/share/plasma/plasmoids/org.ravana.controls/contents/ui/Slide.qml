// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami

T.Slider {
    id: slide
    property string label
    required property bool dark

    implicitHeight: 44
    hoverEnabled: true
    Accessible.name: label

    background: Rectangle {
        x: 0
        y: (slide.height - height) / 2
        width: slide.width
        height: 8
        radius: 4
        color: slide.dark ? "#37373D" : "#DEDEE3"
        Rectangle {
            width: Math.max(8, slide.visualPosition * (slide.width - 20) + 10)
            height: 8
            radius: 4
            color: Kirigami.Theme.highlightColor
        }
    }
    handle: Rectangle {
        x: slide.visualPosition * (slide.width - width)
        y: (slide.height - height) / 2
        width: 20
        height: 20
        radius: 10
        color: slide.dark ? "#F4F4F6" : "#FFFFFF"
        border { width: slide.visualFocus ? 3 : slide.dark ? 0 : 1; color: slide.visualFocus ? Kirigami.Theme.focusColor : "#B9B9C2" }
        scale: slide.pressed ? 1.1 : 1
        Behavior on scale { NumberAnimation { duration: Kirigami.Units.shortDuration } }
    }
}
