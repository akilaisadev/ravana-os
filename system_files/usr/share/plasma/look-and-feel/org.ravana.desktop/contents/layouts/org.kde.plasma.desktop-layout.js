// Ravana OS desktop: the ten blades, and one solid bar at the bottom.
//   left: search and apps   middle: the crown (ten spaces)   right: status and time

var ds = desktopsForActivity(currentActivity());
for (var i = 0; i < ds.length; i++) {
    ds[i].wallpaperPlugin = "org.ravana.ten";
}

var bar = new Panel;
bar.location = "bottom";
bar.height = 56;
bar.floating = false;
bar.opacity = "opaque";

bar.addWidget("org.ravana.search");

var tasks = bar.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:peach-browser.desktop",
    "applications:pcmanfm-qt.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:org.kde.kate.desktop",
    "applications:systemsettings.desktop"
]);
tasks.writeConfig("indicateAudioStreams", true);
tasks.writeConfig("iconSpacing", 1);
tasks.writeConfig("fill", false);
tasks.writeConfig("showOnlyCurrentDesktop", true);

bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.ravana.crown");
bar.addWidget("org.kde.plasma.panelspacer");

// The tray keeps icons that apps add. Network, sound, battery and the rest live
// in the quick controls, so they are left out here instead of shown twice.
var tray = bar.addWidget("org.kde.plasma.systemtray");
var inside = desktopById(tray.readConfig("SystrayContainmentId"));
if (inside) {
    var kept = ["org.kde.plasma.notifications", "org.kde.plasma.mediacontroller", "org.kde.plasma.clipboard",
        "org.kde.plasma.devicenotifier", "org.kde.plasma.cameraindicator", "org.kde.plasma.keyboardlayout"];
    inside.currentConfigGroup = ["General"];
    inside.writeConfig("extraItems", kept);
    inside.writeConfig("knownItems", kept.concat(["org.kde.plasma.networkmanagement", "org.kde.plasma.volume", "org.kde.plasma.battery",
        "org.kde.plasma.bluetooth", "org.kde.plasma.brightness", "org.kde.kscreen", "org.kde.plasma.manage-inputmethod"]));
    inside.writeConfig("hiddenItems", ["org.kde.plasma.notifications", "org.kde.plasma.clipboard", "org.kde.plasma.devicenotifier"]);
}
bar.addWidget("org.ravana.controls");

var clock = bar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");
clock.writeConfig("dateDisplayFormat", 2); // under the time
clock.writeConfig("autoFontAndSize", false);
clock.writeConfig("fontFamily", "Inter");
clock.writeConfig("fontSize", 11);
clock.writeConfig("fontWeight", 500);
