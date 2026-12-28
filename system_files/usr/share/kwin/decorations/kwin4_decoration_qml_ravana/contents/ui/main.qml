// SPDX-License-Identifier: GPL-2.0-or-later
// Window frame. Drawn live, so it is sharp at every screen scale. The 5 px frame
// lets square app content sit inside the round corners without being cut.
import QtQuick
import org.kde.kwin.decoration
import org.kde.kirigami as Kirigami

Decoration {
    id: root

    readonly property bool full: decoration.client.maximized
    readonly property bool active: decoration.client.active
    readonly property color ground: Kirigami.Theme.backgroundColor
    readonly property color ink: active ? Kirigami.Theme.textColor : Kirigami.Theme.disabledTextColor
    readonly property bool dark: ground.hslLightness < .5

    alpha: true

    // The desktop's own colours: these change at once when day or night is
    // chosen, while options.titleBarColor only reaches windows opened later.
    Kirigami.Theme.inherit: false
    Kirigami.Theme.colorSet: Kirigami.Theme.Header

    Component.onCompleted: {
        borders.left = 5;
        borders.right = 5;
        borders.bottom = 5;
        borders.top = 40;
        maximizedBorders.top = 38;
        padding.left = 36;
        padding.right = 36;
        padding.top = 36;
        padding.bottom = 36;
    }

    DecorationOptions {
        id: options
        deco: decoration
    }

    BorderImage {
        anchors.fill: parent
        visible: !root.full
        source: "shadow.png"
        border { left: 60; right: 60; top: 60; bottom: 60 }
        opacity: (root.dark ? .62 : .34) * (root.active ? 1 : .6)
    }

    Rectangle {
        id: frame
        anchors.fill: parent
        anchors.margins: root.full ? 0 : 36
        radius: root.full ? 0 : 14
        color: root.ground
        border.width: root.full ? 0 : 1
        border.color: Qt.tint(root.ground, Qt.alpha(root.dark ? "white" : "black", root.dark ? .14 : .13))
        antialiasing: true

        Item {
            id: bar
            anchors { left: parent.left; right: parent.right; top: parent.top }
            height: root.full ? 38 : 40
            Component.onCompleted: decoration.installTitleItem(bar)

            ButtonGroup {
                id: leftButtons
                anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
                height: 32
                spacing: 2
                explicitSpacer: 8
                buttons: options.titleButtonsLeft
                minimizeButton: minimize
                maximizeButton: maximize
                closeButton: close
                menuButton: menu
            }

            Text {
                anchors {
                    left: leftButtons.right; right: rightButtons.left; verticalCenter: parent.verticalCenter
                    leftMargin: 12; rightMargin: 12
                }
                text: decoration.client.caption
                textFormat: Text.PlainText
                elide: Text.ElideRight
                color: root.ink
                font.family: options.titleFont.family
                font.weight: options.titleFont.weight
                font.pixelSize: 13
                renderType: Text.QtRendering
            }

            ButtonGroup {
                id: rightButtons
                anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
                height: 32
                spacing: 2
                explicitSpacer: 8
                buttons: options.titleButtonsRight
                minimizeButton: minimize
                maximizeButton: maximize
                closeButton: close
                menuButton: menu
            }
        }
    }

    Component {
        id: minimize
        FrameButton {
            buttonType: DecorationOptions.DecorationButtonMinimize
            ink: root.ink
            ground: root.ground
            Rectangle { anchors.centerIn: parent; width: 10; height: 1.5; color: parent.stroke }
        }
    }
    Component {
        id: maximize
        FrameButton {
            buttonType: DecorationOptions.DecorationButtonMaximizeRestore
            ink: root.ink
            ground: root.ground
            Rectangle {
                visible: root.full
                x: 15; y: 10; width: 8; height: 8; radius: 2
                color: "transparent"
                border { width: 1.5; color: parent.stroke }
            }
            Rectangle {
                x: root.full ? 12 : 13; y: root.full ? 13 : 11
                width: root.full ? 8 : 10; height: width; radius: 2
                color: root.full ? parent.under : "transparent"
                border { width: 1.5; color: parent.stroke }
            }
        }
    }
    Component {
        id: close
        FrameButton {
            buttonType: DecorationOptions.DecorationButtonClose
            ink: root.ink
            ground: root.ground
            danger: true
            Repeater {
                model: [45, -45]
                Rectangle {
                    required property real modelData
                    anchors.centerIn: parent
                    width: 13; height: 1.5; radius: .75
                    rotation: modelData
                    antialiasing: true
                    color: parent.stroke
                }
            }
        }
    }
    Component {
        id: menu
        MenuButton { width: 20; height: 20 }
    }
}
