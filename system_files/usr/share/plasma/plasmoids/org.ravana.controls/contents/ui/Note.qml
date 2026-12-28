// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami
import "file:///usr/share/ravana-os/qml" as Ravana

Rectangle {
    id: note

    required property string summary
    required property string body
    required property string applicationName
    required property string applicationIconName
    required property var updated
    required property var created
    required property int index
    required property bool dark
    signal dismissed(int index)

    height: words.height + 28
    radius: 20
    color: dark ? "#17171A" : "#FFFFFF"
    border { width: 1; color: dark ? "#2D2D32" : "#DEDEE3" }

    Kirigami.Icon {
        id: picture
        x: 16
        y: 14
        width: 36
        height: 36
        visible: valid && note.applicationIconName.length > 0
        source: note.applicationIconName
        fallback: ""
    }
    Rectangle {
        anchors.fill: picture
        visible: !picture.visible
        radius: 11
        color: "#62626D"
        Ravana.Glyph { anchors.centerIn: parent; name: "bell"; color: "white" }
    }
    Column {
        id: words
        anchors { left: picture.right; leftMargin: 14; right: parent.right; rightMargin: 44 }
        y: 14
        spacing: 2
        Text {
            width: parent.width
            text: note.summary || note.applicationName
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: Kirigami.Theme.textColor
            font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14; weight: Font.DemiBold }
        }
        Text {
            width: parent.width
            visible: text.length > 0
            // apps may send markup; show the words only, never load what it points to
            text: note.body.replace(/<br\s*\/?>/gi, " ").replace(/<[^>]*>/g, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, "\"").replace(/&amp;/g, "&")
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
            color: Kirigami.Theme.disabledTextColor
            font { family: Kirigami.Theme.defaultFont.family; pixelSize: 14 }
        }
        Text {
            width: parent.width
            text: (note.updated && !isNaN(note.updated) ? note.updated : note.created).toLocaleTimeString(Qt.locale(), Locale.ShortFormat) + (note.applicationName ? "  " + note.applicationName : "")
            textFormat: Text.PlainText
            elide: Text.ElideRight
            color: Kirigami.Theme.disabledTextColor
            font { family: Kirigami.Theme.defaultFont.family; pixelSize: 12 }
        }
    }
    RoundButton {
        anchors { right: parent.right; top: parent.top }
        glyph: "close"
        label: i18n("Dismiss")
        ink: Kirigami.Theme.disabledTextColor
        onClicked: note.dismissed(note.index)
    }
}
