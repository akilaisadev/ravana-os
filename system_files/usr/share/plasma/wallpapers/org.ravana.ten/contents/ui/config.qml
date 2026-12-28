// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami

Kirigami.FormLayout {
    property alias cfg_Lit: lit.checked

    QQC2.CheckBox {
        id: lit
        Kirigami.FormData.label: i18n("Blades:")
        text: i18n("Light the blade of the space I am in")
    }
}
