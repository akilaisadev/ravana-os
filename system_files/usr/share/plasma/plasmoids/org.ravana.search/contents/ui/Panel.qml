// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker

PlasmaCore.Dialog {
    id: dialog

    required property Item owner
    property bool justClosed: false
    readonly property bool searching: field.text.trim().length > 0

    location: PlasmaCore.Types.Floating
    type: PlasmaCore.Dialog.PopupMenu
    hideOnWindowDeactivate: true
    flags: Qt.WindowStaysOnTopHint

    function open() {
        const s = Plasmoid.containment.screenGeometry;
        page.width = Math.min(760, s.width - 40);
        page.height = Math.min(700, s.height - 56 - 80);
        field.text = "";
        scroll.contentY = 0;
        const w = page.width + margins.left + margins.right;
        const h = page.height + margins.top + margins.bottom;
        x = Math.round(s.x + (s.width - w) / 2);
        y = Math.round(s.y + (s.height - 56 - h) / 2);
        visible = true;
        requestActivate();
        field.forceActiveFocus();
    }

    onVisibleChanged: {
        if (!visible) {
            justClosed = true;
            closed.restart();
            owner.runnerModel.query = "";
        }
    }

    property Timer closed: Timer {
        interval: 250
        onTriggered: dialog.justClosed = false
    }

    function run(model, row) {
        if (model && row >= 0 && row < model.count) {
            model.trigger(row, "", null);
            visible = false;
        }
    }

    mainItem: FocusScope {
        id: page
        focus: true

        Keys.onEscapePressed: field.text.length ? field.text = "" : dialog.visible = false

        Rectangle {
            id: box
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
            height: 60
            radius: 30
            color: Qt.alpha(Kirigami.Theme.textColor, .07)

            Glass {
                id: glass
                x: 22
                anchors.verticalCenter: parent.verticalCenter
                width: 26
                height: 26
                color: Kirigami.Theme.disabledTextColor
            }
            TextInput {
                id: field
                anchors { left: glass.right; right: parent.right; leftMargin: 14; rightMargin: 24; verticalCenter: parent.verticalCenter }
                focus: true
                clip: true
                color: Kirigami.Theme.textColor
                selectionColor: Kirigami.Theme.highlightColor
                selectedTextColor: Kirigami.Theme.highlightedTextColor
                font.pixelSize: 20
                Accessible.name: i18n("Search apps, files and settings")
                onTextChanged: dialog.owner.runnerModel.query = text.trim()
                Keys.onReturnPressed: dialog.searching ? dialog.run(results.model, Math.max(0, results.currentIndex)) : grids.runCurrent()
                Keys.onEnterPressed: Keys.returnPressed(event)
                Keys.onDownPressed: dialog.searching ? results.incrementCurrentIndex() : grids.move(5)
                Keys.onUpPressed: dialog.searching ? results.decrementCurrentIndex() : grids.move(-5)
                Keys.onTabPressed: dialog.searching ? results.incrementCurrentIndex() : grids.move(1)
                Keys.onBacktabPressed: dialog.searching ? results.decrementCurrentIndex() : grids.move(-1)
                Keys.onLeftPressed: event => { if (dialog.searching) { event.accepted = false; } else { grids.move(-1); } }
                Keys.onRightPressed: event => { if (dialog.searching) { event.accepted = false; } else { grids.move(1); } }

                Text {
                    visible: !field.text.length
                    text: i18n("Find an app, a file or a setting")
                    color: Kirigami.Theme.disabledTextColor
                    font: field.font
                }
            }
        }

        // ---- what you see before typing
        Flickable {
            id: scroll
            visible: !dialog.searching
            anchors { left: parent.left; right: parent.right; top: box.bottom; bottom: parent.bottom; margins: 12; topMargin: 14 }
            contentHeight: grids.height
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            QQC2.ScrollBar.vertical: QQC2.ScrollBar {}

            Column {
                id: grids
                width: scroll.width
                spacing: 6
                property int current: -1
                readonly property int pinned: favourites.count

                function item(i) {
                    return i < pinned ? favourites.itemAt(i) : all.itemAt(i - pinned);
                }
                function move(by) {
                    const n = pinned + all.count;
                    current = current < 0 ? 0 : Math.max(0, Math.min(n - 1, current + by));
                    const it = item(current);
                    if (it) {
                        const y = it.mapToItem(grids, 0, 0).y;
                        if (y < scroll.contentY) { scroll.contentY = y; }
                        if (y + it.height > scroll.contentY + scroll.height) { scroll.contentY = y + it.height - scroll.height; }
                    }
                }
                function runCurrent() {
                    if (current < 0) { return; }
                    current < pinned ? dialog.run(favourites.model, current) : dialog.run(all.model, current - pinned);
                }

                Connections {
                    target: dialog
                    function onVisibleChanged() { grids.current = -1; }
                }

                Grid {
                    columns: 5
                    Repeater {
                        id: favourites
                        model: dialog.owner.rootModel.favoritesModel
                        AppTile {
                            width: Math.floor(grids.width / 5)
                            picked: grids.current === index
                            onRun: dialog.run(favourites.model, index)
                        }
                    }
                }

                Heading { visible: recent.count > 0; text: i18n("Pick up again") }
                Repeater {
                    id: recent
                    model: Kicker.RecentUsageModel {
                        ordering: 0
                        shownItems: Kicker.RecentUsageModel.OnlyDocs
                    }
                    ResultRow {
                        visible: index < 3
                        width: grids.width
                        onRun: dialog.run(recent.model, index)
                    }
                }

                Heading { text: i18n("All apps") }
                Grid {
                    columns: 5
                    Repeater {
                        id: all
                        model: dialog.owner.rootModel.count ? dialog.owner.rootModel.modelForRow(0) : null
                        AppTile {
                            width: Math.floor(grids.width / 5)
                            picked: grids.current === index + grids.pinned
                            onRun: dialog.run(all.model, index)
                        }
                    }
                }
            }
        }

        // ---- results
        ListView {
            id: results
            visible: dialog.searching
            anchors { left: parent.left; right: parent.right; top: box.bottom; bottom: parent.bottom; margins: 12; topMargin: 14 }
            clip: true
            boundsBehavior: Flickable.StopAtBounds
            model: dialog.owner.runnerModel.count ? dialog.owner.runnerModel.modelForRow(0) : null
            onCountChanged: currentIndex = count ? 0 : -1
            highlightMoveDuration: 0
            delegate: ResultRow {
                width: results.width - (bar.size < 1 ? bar.width + 4 : 0)
                picked: ListView.isCurrentItem
                onRun: dialog.run(results.model, index)
            }
            QQC2.ScrollBar.vertical: QQC2.ScrollBar { id: bar }
        }

        Column {
            visible: dialog.searching && results.count === 0 && !quiet.running
            anchors.centerIn: parent
            spacing: 16
            Text {
                anchors.horizontalCenter: parent.horizontalCenter
                text: i18n("Nothing on this computer matches that.")
                color: Kirigami.Theme.textColor
                font.pixelSize: 16
            }
            QQC2.Button {
                anchors.horizontalCenter: parent.horizontalCenter
                text: i18n("Search the web")
                onClicked: {
                    Qt.openUrlExternally("https://duckduckgo.com/?q=" + encodeURIComponent(field.text.trim()));
                    dialog.visible = false;
                }
            }
        }
        // results come in one by one: wait a moment before saying there are none
        Timer { id: quiet; interval: 500 }
        Connections {
            target: field
            function onTextChanged() { quiet.restart(); }
        }
    }

    component Heading: Text {
        topPadding: 10
        leftPadding: 10
        bottomPadding: 4
        color: Kirigami.Theme.disabledTextColor
        font.pixelSize: 14
        font.weight: Font.DemiBold
    }
}
