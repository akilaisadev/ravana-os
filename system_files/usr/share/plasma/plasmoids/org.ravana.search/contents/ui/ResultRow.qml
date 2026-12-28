// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami

MouseArea {
    id: row
    required property int index
    required property var model
    property bool picked: false
    signal run()

    height: 52
    hoverEnabled: true
    Accessible.role: Accessible.ListItem
    Accessible.name: model.display
    Accessible.onPressAction: run()
    onClicked: run()

    Rectangle {
        anchors.fill: parent
        radius: 14
        color: Kirigami.Theme.textColor
        opacity: row.pressed ? .13 : row.picked || row.containsMouse ? .08 : 0
    }
    Kirigami.Icon {
        id: icon
        x: 12
        anchors.verticalCenter: parent.verticalCenter
        width: 32
        height: 32
        source: row.model.decoration
    }
    Text {
        anchors { left: icon.right; leftMargin: 14; right: note.left; rightMargin: 14; verticalCenter: parent.verticalCenter }
        elide: Text.ElideRight
        textFormat: Text.PlainText
        text: row.model.display
        color: Kirigami.Theme.textColor
        font.pixelSize: 15
    }
    Text {
        id: note
        anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        width: Math.min(implicitWidth, row.width * .4)
        elide: Text.ElideRight
        textFormat: Text.PlainText
        text: row.model.description ?? ""
        color: Kirigami.Theme.disabledTextColor
        font.pixelSize: 13
    }
}
