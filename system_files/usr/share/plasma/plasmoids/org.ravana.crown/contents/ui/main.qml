// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.workspace.dbus as DBus
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    readonly property var heights: [12, 16, 20, 25, 30, 30, 25, 20, 16, 12]
    readonly property int current: spaces.desktopIds.indexOf(spaces.currentDesktop)
    property var used: ({})
    // one 0 or 1 per space, written by /usr/local/lib/ravana-os/rest
    readonly property string resting: Plasmoid.configuration.resting

    preferredRepresentation: fullRepresentation
    toolTipMainText: spaces.desktopNames[current] ? i18n(spaces.desktopNames[current]) : ""
    toolTipSubText: i18n("Click to see all your spaces, scroll to change space")

    function openAll() {
        DBus.SessionBus.asyncCall({
            service: "org.kde.kglobalaccel",
            path: "/component/kwin",
            iface: "org.kde.kglobalaccel.Component",
            member: "invokeShortcut",
            arguments: [new DBus.string("Ravana Ten Spaces")],
            signature: "(s)"
        });
    }

    function countWindows() {
        const next = {};
        for (let i = 0; i < tasks.count; i++) {
            const at = tasks.index(i, 0);
            if (tasks.data(at, TaskManager.AbstractTasksModel.IsOnAllVirtualDesktops)) {
                continue;
            }
            for (const id of tasks.data(at, TaskManager.AbstractTasksModel.VirtualDesktops) ?? []) {
                next[id] = true;
            }
        }
        used = next;
    }

    TaskManager.VirtualDesktopInfo { id: spaces }

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        onCountChanged: later.restart()
        onDataChanged: later.restart()
    }

    Timer {
        id: later
        interval: 60
        onTriggered: root.countWindows()
    }

    Component.onCompleted: {
        Plasmoid.configuration.resting = "";
        countWindows();
    }

    fullRepresentation: MouseArea {
        id: area
        property int turned: 0

        Layout.minimumWidth: bars.width + 32
        Layout.preferredWidth: bars.width + 32
        Layout.maximumWidth: bars.width + 32
        Layout.fillHeight: true

        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: i18n("Show all spaces")
        Accessible.onPressAction: root.openAll()
        Keys.onReturnPressed: root.openAll()
        Keys.onSpacePressed: root.openAll()
        onClicked: root.openAll()
        onWheel: wheel => {
            turned += wheel.angleDelta.y || -wheel.angleDelta.x;
            const step = turned >= 120 ? -1 : turned <= -120 ? 1 : 0;
            if (!step) {
                return;
            }
            turned = 0;
            const to = root.current + step;
            if (to >= 0 && to < spaces.numberOfDesktops) {
                spaces.requestActivate(spaces.desktopIds[to]);
            }
        }

        Rectangle {
            anchors.fill: parent
            anchors.topMargin: 6
            anchors.bottomMargin: 6
            radius: 12
            color: Kirigami.Theme.textColor
            opacity: area.pressed ? .14 : area.containsMouse || area.activeFocus ? .08 : 0
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }

        Row {
            id: bars
            anchors.horizontalCenter: parent.horizontalCenter
            y: Math.round((parent.height - 30) / 2)
            height: 30
            spacing: 5

            Repeater {
                model: spaces.desktopIds
                Rectangle {
                    required property int index
                    required property var modelData
                    anchors.bottom: parent.bottom
                    width: 6
                    radius: 3
                    height: root.heights[Math.round(index * 9 / Math.max(9, spaces.numberOfDesktops - 1))]
                    color: index === root.current ? Kirigami.Theme.highlightColor : Kirigami.Theme.textColor
                    opacity: index === root.current ? 1 : !root.used[modelData] ? .28 : root.resting[index] === "1" ? .55 : 1
                    Behavior on color { ColorAnimation { duration: Kirigami.Units.longDuration } }
                    Behavior on opacity { NumberAnimation { duration: Kirigami.Units.longDuration } }
                }
            }
        }
    }
}
