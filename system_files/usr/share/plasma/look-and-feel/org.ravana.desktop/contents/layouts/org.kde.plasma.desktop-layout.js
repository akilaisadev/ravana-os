// Ravana OS Plasma 6 sleek floating layout:
// - Floating top bar (Ravana launcher, virtual desktop pager, centered clock, system tray, show desktop)
// - Centered floating bottom dock with auto-dodge for maximized IDEs and games

var topPanel = new Panel;
topPanel.location = "top";
topPanel.height = Math.round(gridUnit * 1.9);
topPanel.floating = true;

var kickoff = topPanel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "/usr/share/icons/hicolor/scalable/apps/ravana-logo.svg");
kickoff.writeConfig("favoritesPortedToKAstats", true);
kickoff.writeConfig("favorites", [
    "install-ravana.desktop",
    "ravana-update.desktop",
    "org.kde.konsole.desktop",
    "org.kde.dolphin.desktop",
    "firefox-esr.desktop",
    "org.kde.kate.desktop",
    "org.kde.plasma-systemmonitor.desktop",
    "systemsettings.desktop"
]);

topPanel.addWidget("org.kde.plasma.pager");
topPanel.addWidget("org.kde.plasma.panelspacer");

var clock = topPanel.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "shortDate");

topPanel.addWidget("org.kde.plasma.panelspacer");
topPanel.addWidget("org.kde.plasma.systemtray");
topPanel.addWidget("org.kde.plasma.showdesktop");

var dock = new Panel;
dock.location = "bottom";
dock.height = Math.round(gridUnit * 3.1);
dock.floating = true;
dock.alignment = "center";
dock.lengthMode = "fit";
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "preferred://filemanager",
    "preferred://browser",
    "applications:org.kde.konsole.desktop",
    "applications:org.kde.kate.desktop",
    "applications:org.kde.plasma-systemmonitor.desktop",
    "applications:systemsettings.desktop"
]);

var desktopsArray = desktopsForActivity(currentActivity());
for (var i = 0; i < desktopsArray.length; i++) {
    var d = desktopsArray[i];
    d.wallpaperPlugin = "org.kde.image";
    d.currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    d.writeConfig("Image", "/usr/share/wallpapers/Ravana/");
}
