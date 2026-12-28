// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import "file:///usr/share/ravana-os/qml" as Ravana

T.AbstractButton {
    id: button
    property string glyph
    property string label
    property color ink: Kirigami.Theme.textColor

    implicitWidth: 44
    implicitHeight: 44
    hoverEnabled: true
    Accessible.name: label
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    background: Rectangle {
        radius: 12
        color: Qt.alpha(button.ink, button.down ? .16 : button.hovered ? .08 : 0)
        border { width: button.visualFocus ? 2 : 0; color: Kirigami.Theme.focusColor }
    }
    contentItem: Item {
        Ravana.Glyph { anchors.centerIn: parent; name: button.glyph; color: button.ink }
    }
}
