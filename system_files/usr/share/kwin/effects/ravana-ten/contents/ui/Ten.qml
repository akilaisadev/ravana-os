// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.kwin as KWinComponents
import "file:///usr/share/plasma/wallpapers/org.ravana.ten/contents/ui" as Wallpaper

FocusScope {
    id: board

    required property QtObject effect
    readonly property QtObject screen: KWinComponents.SceneView.screen
    readonly property var spaces: KWinComponents.Workspace.desktops
    readonly property int current: spaces.indexOf(KWinComponents.Workspace.currentDesktop)
    // sizes are drawn for a 1440 x 900 screen
    readonly property real u: Math.max(.7, Math.min(1.7, Math.min(width / 1440, height / 900)))
    readonly property bool dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
    readonly property color ink: dark ? "#F4F4F6" : "#18181B"
    readonly property color soft: dark ? "#BDBDC6" : "#4C4C55"
    readonly property color ground: dark ? "#0E0E10" : "#ECECEF"
    readonly property color card: dark ? "#17171A" : "#FFFFFF"
    readonly property color slice: dark ? "#1D1D21" : "#F6F6F8"
    readonly property color raised: dark ? "#232327" : "#F1F1F4"
    readonly property color line: dark ? "#34343A" : "#D2D2D9"
    readonly property color mark: dark ? "#F0405E" : "#C81E3C"
    readonly property int quick: Kirigami.Units.longDuration

    focus: true

    function go(i) {
        if (i >= 0 && i < spaces.length) {
            KWinComponents.Workspace.currentDesktop = spaces[i];
        }
    }

    function close() {
        effect.visible = false;
    }

    // the open space rests too, so go to one that is awake, or else to an empty one
    function letRest(space) {
        const to = effect.awakeOthers()[0] ?? spaces.find(d => d !== space && effect.windowsOf(d.id).length === 0)?.id;
        if (to) {
            go(spaces.findIndex(d => d.id === to));
            effect.rest([space.id]);
        }
    }

    Keys.onEscapePressed: close()
    Keys.onReturnPressed: close()
    Keys.onEnterPressed: close()
    Keys.onSpacePressed: close()
    Keys.onLeftPressed: go(current - 1)
    Keys.onRightPressed: go(current + 1)
    Keys.onPressed: event => {
        if (event.key >= Qt.Key_0 && event.key <= Qt.Key_9) {
            go(event.key === Qt.Key_0 ? 9 : event.key - Qt.Key_1);
            event.accepted = true;
        }
    }

    Wallpaper.Fan {
        anchors.fill: parent
        dark: board.dark
        lit: board.current
    }

    Rectangle {
        anchors.fill: parent
        color: Qt.alpha(board.ground, board.dark ? .66 : .5)
    }

    TapHandler {
        onTapped: board.close()
    }

    KWinComponents.WindowModel {
        id: allWindows
    }

    Column {
        x: row.x
        y: Math.round(56 * board.u)
        spacing: Math.round(10 * board.u)

        Text {
            text: i18nd("ravana-ten", "Your ten spaces")
            color: board.ink
            font.pixelSize: Math.round(44 * board.u)
            font.weight: Font.DemiBold
            font.letterSpacing: -1.3 * board.u
        }
        Text {
            width: Math.round(560 * board.u)
            wrapMode: Text.WordWrap
            text: i18nd("ravana-ten", "Give each part of your day its own space. The ones you let rest give memory back, while music, calls and downloads go on.")
            color: board.soft
            font.pixelSize: Math.round(17 * board.u)
            lineHeight: 1.35
        }
    }

    Pill {
        readonly property var others: {
            board.effect.resting;
            allWindows.count;
            return board.effect.awakeOthers();
        }
        anchors.right: row.right
        y: Math.round(60 * board.u)
        u: board.u
        visible: others.length > 0
        text: i18nd("ravana-ten", "Rest the others")
        color: board.dark ? "#D91F42" : "#C81E3C"
        ink: "#FFFFFF"
        ring: board.ink
        onUsed: board.effect.rest(others)
    }

    Row {
        id: row
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: Math.round(48 * board.u)
        spacing: Math.round(10 * board.u)

        Repeater {
            model: board.spaces
            delegate: Space {
                view: board
                windows: allWindows
            }
        }
    }
}
