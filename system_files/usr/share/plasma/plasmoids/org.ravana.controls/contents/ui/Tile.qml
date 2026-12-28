// SPDX-License-Identifier: GPL-2.0-or-later
// A switch: a picture, a name, and what it is doing now.
import QtQuick
import QtQuick.Templates as T
import org.kde.kirigami as Kirigami
import "file:///usr/share/ravana-os/qml" as Ravana

T.AbstractButton {
    id: tile

    property string glyph
    property string name
    property string status
    property bool on: false
    property bool busy: false
    /// Shows an arrow on the right that opens more choices.
    property bool more: false
    signal opened

    required property bool dark
    readonly property color ink: on ? (dark ? "#FFD3DA" : "#9E1530") : Kirigami.Theme.textColor

    implicitHeight: 72
    hoverEnabled: true
    opacity: enabled ? 1 : .5
    Accessible.role: Accessible.CheckBox
    Accessible.name: name
    Accessible.description: status
    Accessible.checked: on
    Keys.onReturnPressed: click()
    Keys.onEnterPressed: click()

    background: Rectangle {
        radius: 18
        color: tile.on ? (tile.dark ? "#4A1A26" : "#FBE3E7") : (tile.dark ? "#232327" : "#F1F1F4")
        border { width: tile.visualFocus ? 2 : 0; color: Kirigami.Theme.focusColor }
        Behavior on color { ColorAnimation { duration: Kirigami.Units.shortDuration } }
        Rectangle {
            anchors.fill: parent
            radius: 18
            color: Qt.alpha(Kirigami.Theme.textColor, tile.down ? .08 : tile.hovered ? .04 : 0)
        }
    }

    contentItem: Item {
        Ravana.Glyph {
            id: picture
            x: 14
            anchors.verticalCenter: parent.verticalCenter
            name: tile.glyph
            color: tile.ink
            opacity: tile.busy ? .4 : 1
        }
        Column {
            anchors { left: picture.right; leftMargin: 12; right: parent.right; rightMargin: tile.more ? 40 : 12; verticalCenter: parent.verticalCenter }
            Text {
                width: parent.width
                text: tile.name
                elide: Text.ElideRight
                color: tile.ink
                font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14; weight: Font.DemiBold }
            }
            Text {
                width: parent.width
                text: tile.status
                elide: Text.ElideRight
                color: tile.ink
                font { family: Kirigami.Theme.defaultFont.family; pixelSize: 13 }
            }
        }
        RoundButton {
            visible: tile.more
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            width: 40
            height: 72
            glyph: "more"
            ink: tile.ink
            label: i18n("%1: more choices", tile.name)
            onClicked: tile.opened()
        }
    }
}
