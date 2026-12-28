// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami

MouseArea {
    id: tile
    required property int index
    required property var model
    property bool picked: false
    signal run()

    height: 112
    hoverEnabled: true
    Accessible.role: Accessible.Button
    Accessible.name: model.display
    Accessible.onPressAction: run()
    onClicked: run()

    Rectangle {
        anchors.fill: parent
        anchors.margins: 3
        radius: 18
        color: Kirigami.Theme.textColor
        opacity: tile.pressed ? .13 : tile.picked || tile.containsMouse ? .08 : 0
    }
    Kirigami.Icon {
        id: icon
        anchors.horizontalCenter: parent.horizontalCenter
        y: 16
        width: 52
        height: 52
        source: tile.model.decoration
    }
    Text {
        anchors { left: parent.left; right: parent.right; top: icon.bottom; topMargin: 8; leftMargin: 8; rightMargin: 8 }
        horizontalAlignment: Text.AlignHCenter
        elide: Text.ElideRight
        maximumLineCount: 1
        textFormat: Text.PlainText
        text: tile.model.display
        color: Kirigami.Theme.textColor
        font.pixelSize: 14
        font.weight: Font.Medium
    }
}
