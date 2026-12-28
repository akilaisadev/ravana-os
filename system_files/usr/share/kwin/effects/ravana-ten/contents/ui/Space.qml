// SPDX-License-Identifier: GPL-2.0-or-later
// One space: a narrow slice with its app icons, or the open card with live windows.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWinComponents

Column {
    id: space

    required property int index
    required property var modelData
    // the names a new install comes with are translated; a name you typed yourself is not in the list
    readonly property string name: modelData.name ? i18nd("ravana-ten", modelData.name) : ""
    required property Item view
    required property QtObject windows

    readonly property real u: view.u
    readonly property bool on: index === view.current
    readonly property bool resting: !!view.effect.resting[modelData.id]
    readonly property var steps: [500, 396, 356, 318, 282, 248, 216, 188, 164, 142]

    anchors.bottom: parent?.bottom
    width: Math.round((on ? 560 : 72) * u)
    spacing: Math.round(12 * u)

    Behavior on width { NumberAnimation { duration: space.view.quick; easing.type: Easing.OutCubic } }

    KWinComponents.WindowFilterModel {
        id: here
        activity: KWinComponents.Workspace.currentActivity
        desktop: space.modelData
        screenName: space.view.screen.name
        windowModel: space.windows
        minimizedWindows: true
        windowType: ~KWinComponents.WindowFilterModel.Dock & ~KWinComponents.WindowFilterModel.Desktop
            & ~KWinComponents.WindowFilterModel.Notification & ~KWinComponents.WindowFilterModel.CriticalNotification
    }

    Rectangle {
        id: card
        width: parent.width
        height: Math.round(space.steps[Math.min(9, Math.abs(space.index - space.view.current))] * space.u)
        radius: Math.round(18 * space.u)
        color: space.on ? space.view.card : space.view.slice
        opacity: space.on || list.count > 0 ? 1 : .6
        border.width: 1
        border.color: space.on ? space.view.mark : hover.hovered ? space.view.soft : space.view.line
        clip: true

        Behavior on height { NumberAnimation { duration: space.view.quick; easing.type: Easing.OutCubic } }

        Accessible.role: Accessible.Button
        Accessible.name: space.name
        Accessible.description: state.text

        HoverHandler {
            id: hover
            cursorShape: Qt.PointingHandCursor
        }
        TapHandler {
            onTapped: space.on ? space.view.close() : space.view.go(space.index)
        }

        // slice: app icons, newest at the bottom
        Column {
            visible: !space.on
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: Math.round(18 * space.u)
            spacing: Math.round(10 * space.u)
            opacity: space.resting ? .42 : 1
            Behavior on opacity { NumberAnimation { duration: space.view.quick } }

            Repeater {
                id: list
                model: here
                delegate: Kirigami.Icon {
                    required property int index
                    required property QtObject window
                    visible: index < 3
                    width: Math.round(40 * space.u)
                    height: width
                    source: window.icon
                }
            }
            Text {
                visible: list.count === 0
                anchors.horizontalCenter: parent.horizontalCenter
                text: space.index === 9 ? "0" : space.index + 1
                color: space.view.soft
                font.pixelSize: Math.round(20 * space.u)
            }
        }

        // open card
        Item {
            visible: space.on
            width: Math.round(560 * space.u)
            height: Math.round(500 * space.u)

            Text {
                id: title
                x: Math.round(24 * space.u)
                y: Math.round(24 * space.u)
                width: parent.width - 2 * x - (letRest.visible ? letRest.width + 12 : 0)
                elide: Text.ElideRight
                text: space.name
                color: space.view.ink
                font.pixelSize: Math.round(30 * space.u)
                font.weight: Font.DemiBold
                font.letterSpacing: -.6 * space.u
            }

            Pill {
                id: letRest
                anchors.right: parent.right
                anchors.rightMargin: Math.round(22 * space.u)
                anchors.verticalCenter: title.verticalCenter
                u: space.u
                visible: cards.count > 0
                text: i18nd("ravana-ten", "Let it rest")
                color: space.view.raised
                ink: space.view.ink
                ring: space.view.mark
                onUsed: space.view.letRest(space.modelData)
            }

            Grid {
                id: grid
                readonly property int n: Math.min(4, cards.count)
                readonly property int gap: Math.round(12 * space.u)
                x: Math.round(22 * space.u)
                y: Math.round(84 * space.u)
                width: parent.width - 2 * x
                height: parent.height - y - x
                spacing: gap
                columns: n > 1 ? 2 : 1

                Repeater {
                    id: cards
                    model: here
                    delegate: Rectangle {
                        id: tile
                        required property int index
                        required property QtObject window
                        readonly property bool wide: grid.n === 1 || (grid.n === 3 && index === 2)
                        visible: index < 4
                        width: grid.n === 1 ? grid.width : (grid.width - grid.gap) / 2
                        height: grid.n > 2 ? (grid.height - grid.gap) / 2 : grid.height
                        radius: Math.round(12 * space.u)
                        color: space.view.raised
                        border.width: tileHover.hovered ? 2 : 1
                        border.color: tileHover.hovered ? space.view.mark : space.view.line

                        HoverHandler { id: tileHover }
                        TapHandler {
                            onTapped: {
                                KWinComponents.Workspace.activeWindow = tile.window;
                                space.view.close();
                            }
                        }

                        Kirigami.Icon {
                            id: icon
                            x: Math.round(12 * space.u)
                            y: Math.round(10 * space.u)
                            width: Math.round(20 * space.u)
                            height: width
                            source: tile.window.icon
                        }
                        Text {
                            anchors.left: icon.right
                            anchors.right: parent.right
                            anchors.margins: Math.round(10 * space.u)
                            anchors.verticalCenter: icon.verticalCenter
                            elide: Text.ElideRight
                            text: tile.window.caption
                            textFormat: Text.PlainText
                            color: space.view.ink
                            font.pixelSize: Math.round(13 * space.u)
                            font.weight: Font.Medium
                        }
                        Item {
                            id: room
                            anchors.fill: parent
                            anchors.margins: Math.round(8 * space.u)
                            anchors.topMargin: Math.round(40 * space.u)
                            KWinComponents.WindowThumbnail {
                                readonly property real k: Math.min(room.width / Math.max(1, tile.window.width), room.height / Math.max(1, tile.window.height), 1)
                                anchors.centerIn: parent
                                width: Math.round(tile.window.width * k)
                                height: Math.round(tile.window.height * k)
                                client: tile.window
                            }
                        }
                    }
                }
            }

            Column {
                visible: cards.count === 0
                anchors.centerIn: parent
                spacing: Math.round(8 * space.u)
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: i18nd("ravana-ten", "Nothing open here")
                    color: space.view.ink
                    font.pixelSize: Math.round(17 * space.u)
                    font.weight: Font.DemiBold
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: i18nd("ravana-ten", "Open an app and this space becomes yours.")
                    color: space.view.soft
                    font.pixelSize: Math.round(15 * space.u)
                }
            }
        }
    }

    Column {
        width: parent.width
        spacing: Math.round(2 * space.u)
        Text {
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
            text: space.name
            color: space.on ? space.view.ink : space.view.soft
            font.pixelSize: Math.round(14 * space.u)
            font.weight: Font.Medium
        }
        Text {
            id: state
            width: parent.width
            horizontalAlignment: Text.AlignHCenter
            text: (space.on ? cards.count : list.count) === 0 ? " " : space.resting ? i18nd("ravana-ten", "Resting") : i18nd("ravana-ten", "Awake")
            color: space.view.soft
            font.pixelSize: Math.round(12 * space.u)
        }
    }
}
