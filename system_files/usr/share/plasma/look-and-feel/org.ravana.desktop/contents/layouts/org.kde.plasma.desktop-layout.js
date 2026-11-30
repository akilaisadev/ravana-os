// Ravana OS Plasma 6 sleek macOS-style layout:
// - Crisp top bar (Ravana crown launcher, global app menu, spacer, system tray, date+time)
// - Centered floating bottom dock with auto-dodge + Trash

var ds = desktopsForActivity(currentActivity());
for (var i = 0; i < ds.length; i++) {
    ds[i].wallpaperPlugin = "org.kde.image";
    ds[i].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    ds[i].writeConfig("Image", "file:///usr/share/wallpapers/Ravana/");
}

// ---- Top bar ----
var bar = new Panel;
bar.location = "top";
bar.height = Math.round(gridUnit * 1.75);
bar.floating = true;

var launcher = bar.addWidget("org.kde.plasma.kickoff");
launcher.currentConfigGroup = ["General"];
launcher.writeConfig("icon", "ravana-logo");
launcher.writeConfig("favoritesPortedToKAstats", true);
launcher.writeConfig("favorites", [
    "install-ravana.desktop",
    "ravana-update.desktop",
    "ravana-network.desktop",
    "pcmanfm-qt.desktop",
    "io.github.cboxdoerfer.FSearch.desktop",
    "org.kde.konsole.desktop",
    "firefox-esr.desktop",
    "org.kde.kate.desktop",
    "org.kde.plasma-systemmonitor.desktop",
    "systemsettings.desktop"
].join(","));

bar.addWidget("org.kde.plasma.appmenu");
bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.kde.plasma.systemtray");

var clock = bar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", "true");
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");
clock.writeConfig("dateDisplayFormat", "BesideTime");

// ---- Floating bottom dock ----
var dock = new Panel;
dock.location = "bottom";
dock.height = Math.round(gridUnit * 3.1);
dock.alignment = "center";
dock.lengthMode = "fit";
dock.floating = true;
dock.hiding = "dodgewindows";

var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:pcmanfm-qt.desktop",
    "applications:io.github.cboxdoerfer.FSearch.desktop",
    "applications:firefox-esr.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.kde.kate.desktop",
    "applications:ravana-update.desktop",
    "applications:systemsettings.desktop"
].join(","));
tasks.writeConfig("indicateAudioStreams", "true");
tasks.writeConfig("iconSpacing", "2");

dock.addWidget("org.kde.plasma.marginsseparator");
dock.addWidget("org.kde.plasma.trash");
