// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

WallpaperItem {
    id: root

    loading: !fan.loaded

    TaskManager.VirtualDesktopInfo {
        id: spaces
    }

    Fan {
        id: fan
        property bool loaded: false
        anchors.fill: parent
        dark: Kirigami.ColorUtils.brightnessForColor(Kirigami.Theme.backgroundColor) === Kirigami.ColorUtils.Dark
        fadeTime: Kirigami.Units.longDuration
        lit: root.configuration.Lit ? spaces.desktopIds.indexOf(spaces.currentDesktop) : -1
        onReady: loaded = true
    }
}
