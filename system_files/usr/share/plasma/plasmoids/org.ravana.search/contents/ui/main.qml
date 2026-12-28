// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmoidItem {
    id: root

    preferredRepresentation: fullRepresentation
    toolTipMainText: i18n("Search")
    toolTipSubText: i18n("Find an app, a file or a setting")

    property Item button: null
    readonly property alias rootModel: apps
    readonly property alias runnerModel: finder

    function toggle() {
        if (panel.item?.visible) {
            panel.item.visible = false;
        } else {
            panel.active = true;
            panel.item.open();
        }
    }

    Plasmoid.onActivated: toggle()

    Kicker.RootModel {
        id: apps
        autoPopulate: true
        appNameFormat: 0
        flat: true
        sorted: true
        showSeparators: false
        appletInterface: root
        showAllApps: true
        showAllAppsCategorized: false
        showTopLevelItems: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false

        Component.onCompleted: {
            favoritesModel.initForClient("org.ravana.search.favorites.instance-" + Plasmoid.id);
            if (!Plasmoid.configuration.favoritesPorted) {
                favoritesModel.portOldFavorites(Plasmoid.configuration.favorites);
                Plasmoid.configuration.favoritesPorted = true;
            }
        }
    }

    Kicker.RunnerModel {
        id: finder
        appletInterface: root
        favoritesModel: apps.favoritesModel
        mergeResults: true
        runners: ["krunner_services", "krunner_systemsettings", "krunner_sessions", "krunner_powerdevil",
            "krunner_recentdocuments", "baloosearch", "calculator", "unitconverter", "locations"]
    }

    fullRepresentation: MouseArea {
        id: area
        Layout.minimumWidth: 48
        Layout.preferredWidth: 48
        Layout.maximumWidth: 48
        Layout.fillHeight: true
        hoverEnabled: true
        activeFocusOnTab: true
        Accessible.role: Accessible.Button
        Accessible.name: i18n("Search")
        Accessible.onPressAction: root.toggle()
        Keys.onReturnPressed: root.toggle()
        Keys.onSpacePressed: root.toggle()
        // the panel closes on press when it loses focus, so remember what it was
        property bool wasOpen: false
        onPressed: wasOpen = panel.item?.justClosed || panel.item?.visible || false
        onClicked: wasOpen ? (panel.item.visible = false) : root.toggle()
        Component.onCompleted: root.button = area

        Rectangle {
            anchors.centerIn: parent
            width: 44
            height: 44
            radius: 12
            color: Kirigami.Theme.textColor
            opacity: area.pressed || panel.item?.visible ? .14 : area.containsMouse || area.activeFocus ? .08 : 0
            Behavior on opacity { NumberAnimation { duration: Kirigami.Units.shortDuration } }
        }
        Glass {
            anchors.centerIn: parent
            width: 22
            height: 22
            color: Kirigami.Theme.textColor
        }
    }

    Loader {
        id: panel
        active: false
        sourceComponent: Panel {
            owner: root
        }
    }
}
