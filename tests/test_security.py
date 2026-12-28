"""Security behaviour of the root backends. Run: python3 -m unittest discover -s tests"""
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
BIN = Path(__file__).resolve().parent.parent / "system_files/usr/local/bin"


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), str(BIN / name))
    module = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
    loader.exec_module(module)
    return module


update, net, undo = load("ravana-update"), load("ravana-net"), load("ravana-undo")


class ReleaseInfo(unittest.TestCase):
    def fetch(self, tag, assets):
        body = json.dumps({"tag_name": tag, "assets": [
            {"name": n, "browser_download_url": u} for n, u in assets]}).encode()
        with mock.patch.object(update, "open_https", return_value=io.BytesIO(body)):
            return update.fetch_release_info()

    def test_only_own_assets_with_exact_names(self):
        good = update.RELEASE_URL_PREFIX + "v1.2.0/"
        deb = "ravana-os-system_1.2.0_all.deb"
        rel = self.fetch("v1.2.0", [
            ("evil.deb", good + "evil.deb"),
            (deb + ".sha256", "https://example.com/" + deb + ".sha256"),
            (deb, good + deb),
        ])
        self.assertEqual(rel["deb_url"], good + deb)
        self.assertEqual(rel["sha_url"], "")

    def test_hostile_tag_is_ignored(self):
        for tag in ("v../../etc/x", "v1.2.0;reboot", "v", "iso-latest"):
            self.assertFalse(self.fetch(tag, [])["reachable"], tag)

    def test_insecure_addresses_refused(self):
        with self.assertRaises(urllib.error.URLError):
            update.open_https("http://example.com/x", 1)
        with self.assertRaises(urllib.error.URLError):
            update.HttpsOnlyRedirects().redirect_request(None, None, 302, "", {}, "http://example.com/x")


class ReleasePackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.dir = Path(cls._tmp.name)
        cls.good = cls.make_deb("ravana-os-system", "1.2.0")
        cls.key, cls.sig = cls.sign("release", cls.good)
        _, cls.other_sig = cls.sign("stranger", cls.good)

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @classmethod
    def make_deb(cls, package, version):
        root = cls.dir / f"{package}-{version}"
        (root / "DEBIAN").mkdir(parents=True)
        (root / "DEBIAN").chmod(0o755)
        (root / "DEBIAN/control").write_text(
            f"Package: {package}\nVersion: {version}\nArchitecture: all\nMaintainer: t <t@localhost>\nDescription: t\n")
        deb = cls.dir / f"{root.name}.deb"
        subprocess.run(["dpkg-deb", "--build", str(root), str(deb)], check=True, capture_output=True)
        return deb

    @classmethod
    def sign(cls, name, deb):
        home = cls.dir / name
        home.mkdir(mode=0o700)
        env = {**os.environ, "GNUPGHOME": str(home)}

        def gpg(*args):
            subprocess.run(["gpg", "--batch", "--quiet", *args], check=True, capture_output=True, env=env)

        gpg("--passphrase", "", "--quick-generate-key", name, "ed25519", "sign", "never")
        gpg("--output", str(home / "pub.gpg"), "--export")
        gpg("--output", str(home / "deb.sig"), "--detach-sign", str(deb))
        subprocess.run(["gpgconf", "--kill", "gpg-agent"], env=env, capture_output=True)
        return home / "pub.gpg", home / "deb.sig"

    def verify(self, deb, sig, tag="1.2.0", keyring=None):
        with mock.patch.object(update, "RELEASE_KEYRING", keyring or self.key):
            return update.verify_release_package(deb, sig, tag)

    def test_valid_signature(self):
        self.assertEqual(self.verify(self.good, self.sig), "")

    def test_missing_signature(self):
        self.assertIn("not signed", self.verify(self.good, None))

    def test_wrong_key(self):
        self.assertIn("not valid", self.verify(self.good, self.other_sig))

    def test_tampered_package(self):
        bad = self.dir / "tampered.deb"
        bad.write_bytes(self.good.read_bytes() + b"x")
        self.assertIn("not valid", self.verify(bad, self.sig))

    def test_old_signed_package_under_a_newer_tag(self):
        self.assertIn("does not match", self.verify(self.good, self.sig, tag="1.3.0"))

    def test_other_package_without_keyring(self):
        other = self.make_deb("sudo", "1.2.0")
        self.assertIn("does not match", self.verify(other, None, keyring=Path("/nonexistent")))


class Firewall(unittest.TestCase):
    def test_ports(self):
        self.assertEqual(net.normalize_port(" 22/TCP "), "22/tcp")
        self.assertEqual(net.normalize_port("1714-1764/udp"), "1714-1764/udp")
        self.assertEqual(net.normalize_port("80-80/tcp"), "80/tcp")
        for bad in ("22", "0/tcp", "70000/tcp", "90-80/tcp", "22/icmp", "22/tcp accept; }", "22/tcp\naccept", None):
            self.assertIsNone(net.normalize_port(bad), bad)

    def test_config_drops_bad_ports(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps({"firewall": True, "open_ports": ["22/tcp", "1/tcp } evil", 5]}))
            with mock.patch.object(net, "CONFIG_FILE", path):
                self.assertEqual(net.read_config()["open_ports"], ["22/tcp"])


class Priority(unittest.TestCase):
    def test_one_choice_replaces_the_other(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            with mock.patch.object(net, "CONFIG_FILE", path), mock.patch.object(net, "ensure_root"), \
                    mock.patch.object(net, "apply_profiles", return_value=[]) as applied, \
                    mock.patch.object(net, "build_snapshot", return_value={}), mock.patch("sys.stdout", io.StringIO()):
                for choice, want in (("games", (True, False)), ("calls", (False, True)), ("balanced", (False, False))):
                    with mock.patch.object(sys, "argv", ["ravana-net", "--priority", choice]):
                        self.assertEqual(net.main(), 0)
                    self.assertEqual(applied.call_args.args, want)
                    cfg = net.read_config()
                    self.assertEqual((cfg["gaming_boost"], cfg["meeting_stabilizer"]), want)


class Dns(unittest.TestCase):
    def test_vpn_connections_are_left_alone(self):
        calls = []

        def run(cmd, **_kw):
            calls.append(cmd)
            out = "u-wifi:802-11-wireless:wlan0\nu-vpn:wireguard:wg0\nu-tun:tun:tun0\nu-lo:loopback:lo\n" if "--active" in cmd else ""
            return subprocess.CompletedProcess(cmd, 0, out, "")

        with mock.patch.object(net.shutil, "which", return_value="/usr/bin/nmcli"), \
                mock.patch.object(net.subprocess, "run", side_effect=run):
            with mock.patch.object(net, "write_config") as saved:
                net.apply_dns_profile({"dns_mode": "cloudflare", "private_dns": True, "dns_connections": []})
        changes = [c[c.index("modify") + 1:] for c in calls if "modify" in c]
        self.assertEqual([c[0] for c in changes], ["u-wifi"])
        self.assertIn("1.1.1.1#cloudflare-dns.com,1.0.0.1#cloudflare-dns.com", changes[0])
        self.assertEqual(changes[0][changes[0].index("connection.dns-over-tls") + 1], "2")
        self.assertEqual(saved.call_args.args[0]["dns_connections"], ["u-wifi"])

    def test_automatic_forgets_earlier_networks_too(self):
        with mock.patch.object(net.shutil, "which", return_value="/usr/bin/nmcli"), mock.patch.object(net, "write_config") as saved, \
                mock.patch.object(net, "active_connections", return_value=[("here", "wlan0")]), \
                mock.patch.object(net, "nmcli", return_value="") as nmcli:
            net.apply_dns_profile({"dns_mode": "auto", "private_dns": False, "dns_connections": ["earlier", "here"]})
        self.assertEqual({c.args[2] for c in nmcli.call_args_list if "modify" in c.args}, {"here", "earlier"})
        self.assertEqual(saved.call_args.args[0]["dns_connections"], [])

    def test_switching_private_off_gives_the_earlier_choice_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            with mock.patch.object(net, "CONFIG_FILE", path), mock.patch.object(net, "ensure_root"), \
                    mock.patch.object(net, "apply_dns_profile", return_value=""), \
                    mock.patch.object(net.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)), \
                    mock.patch.object(net, "build_snapshot", return_value={}), mock.patch("sys.stdout", io.StringIO()):
                for args, want in ((["--private-dns", "on"], ("cloudflare", True)), (["--private-dns", "off"], ("auto", False)),
                                   (["--private-dns", "on"], ("cloudflare", True)), (["--dns", "quad9"], ("quad9", True)),
                                   (["--private-dns", "off"], ("quad9", False)), (["--private-dns", "on"], ("quad9", True)),
                                   (["--dns", "auto"], ("auto", False))):
                    with mock.patch.object(sys, "argv", ["ravana-net", *args]):
                        self.assertEqual(net.main(), 0)
                    cfg = net.read_config()
                    self.assertEqual((cfg["dns_mode"], cfg["private_dns"]), want, args)

    def test_private_needs_a_service_that_encrypts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "c.json"
            path.write_text(json.dumps({"dns_mode": "auto", "private_dns": True, "dns_connections": ["; rm -rf /", 5]}))
            with mock.patch.object(net, "CONFIG_FILE", path):
                cfg = net.read_config()
        self.assertFalse(cfg["private_dns"])
        self.assertEqual(cfg["dns_connections"], [])

    def test_paused_only_where_the_network_blocks_it(self):
        cfg = {"private_dns": True, "dns_mode": "quad9"}
        for reachable, line_works, paused in ((True, True, False), (False, True, True), (False, False, False)):
            with mock.patch.object(net, "default_route_info", return_value=("wlan0", "192.0.2.1")), \
                    mock.patch.object(net, "active_connections", return_value=[("u", "wlan0")]), \
                    mock.patch.object(net, "lookups_encrypted", return_value=True), \
                    mock.patch.object(net, "private_dns_reachable", return_value=reachable), \
                    mock.patch.object(net, "network_dns_answers", return_value=line_works), \
                    mock.patch.object(net, "nmcli") as nmcli, mock.patch.object(net, "notify") as notify, \
                    mock.patch("sys.stdout", io.StringIO()):
                net.check_private_dns(cfg)
            self.assertEqual((nmcli.called, notify.called), (paused, paused))


class KeepDelayLow(unittest.TestCase):
    """The limit that keeps calls clear, against a pretend line."""

    @classmethod
    def setUpClass(cls):
        cls.keep = load("../lib/ravana-os/keep-delay-low")

    def drive(self, line, ticks, offered=80e6):
        """A load that takes all it gets, through a line with a queue. Gives the limit and the share of late ticks."""
        way, queue, before, late_ticks = self.keep.Direction("up"), 0.0, 0.0, 0
        for i in range(ticks):
            sent = min(offered, way.limit or offered)
            queue = max(0.0, min(queue + (sent - line) * .4, line * .4))
            delay = queue / line * 1000
            late = delay > self.keep.LATE
            way.step(sent, sent, late, delay < before - 4)
            before = delay
            late_ticks += late and i > 40
        return way.limit, late_ticks / max(1, ticks - 40)

    def test_finds_the_speed_of_the_line(self):
        for line in (1e6, 5e6, 40e6):
            limit, late = self.drive(line, 400)
            self.assertTrue(line * .7 < limit < line * 1.2, (line, limit))
            self.assertLess(late, .3)

    def test_no_limit_while_the_delay_is_fine(self):
        self.assertIsNone(self.drive(100e6, 50)[0])

    def test_small_loads_are_never_blamed(self):
        way = self.keep.Direction("up")
        for _ in range(20):
            self.assertFalse(way.step(1e5, 1e5, True, False))


class Repair(unittest.TestCase):
    """What the repair does for each state of the Wi-Fi card."""

    def run_repair(self, states, answers=False, auto=True, route="wlan0"):
        done = []
        states = iter(states)
        last = [None]

        def state():
            last[0] = next(states, last[0])
            return last[0]

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(net, "REPAIRED", Path(tmp) / "r"), mock.patch.object(net.signal, "signal"), \
                mock.patch.object(net, "read_config", return_value={"auto_repair": auto, "private_dns": False}), \
                mock.patch.object(net, "wifi_state", side_effect=state), mock.patch.object(net.time, "sleep"), \
                mock.patch.object(net, "default_route_info", return_value=(route, "")), \
                mock.patch.object(net, "gateway_of", return_value="192.0.2.1"), \
                mock.patch.object(net, "gateway_answers", side_effect=lambda *_: answers or bool(done)), \
                mock.patch.object(net, "active_connections", return_value=[("u", "wlan0")]), \
                mock.patch.object(net, "known_network_near", return_value="u"), \
                mock.patch.object(net, "reset_wifi", side_effect=lambda _d: done.append("reset")), \
                mock.patch.object(net, "nmcli", side_effect=lambda *a, **_k: done.append(a[1])), \
                mock.patch("sys.stdout", io.TextIOWrapper(io.BytesIO())):
            net.repair()
        return done

    def test_states(self):
        on = ("wlan0", 100, 0)
        self.assertEqual(self.run_repair([on], answers=True), [])
        self.assertEqual(self.run_repair([on]), ["up"])
        self.assertEqual(self.run_repair([on, ("wlan0", 70, 0), on]), ["up", "reset"])
        self.assertEqual(self.run_repair([on], auto=False), [])
        self.assertEqual(self.run_repair([on], route="enp1s0"), [], "a cable carries the traffic")

    def test_wishes_are_respected(self):
        self.assertEqual(self.run_repair([("wlan0", 30, 39)]), [], "disconnected on purpose")
        self.assertEqual(self.run_repair([("wlan0", 20, 0)]), [], "flight mode")
        self.assertEqual(self.run_repair([("", 0, 0)]), [], "no Wi-Fi card")

    def test_joins_a_known_network_only_once(self):
        self.assertEqual(self.run_repair([("wlan0", 30, 0)], route=""), ["up"])


class Rest(unittest.TestCase):
    """Only apps may rest, never the desktop, and never one that plays or records."""

    @classmethod
    def setUpClass(cls):
        loader = importlib.machinery.SourceFileLoader("rest", str(BIN.parent / "lib/ravana-os/rest"))
        cls.rest = importlib.util.module_from_spec(importlib.util.spec_from_loader("rest", loader))
        loader.exec_module(cls.rest)

    def proc(self, tmp, pid, parent, group):
        folder = Path(tmp) / str(pid)
        folder.mkdir()
        (folder / "cgroup").write_text(f"0::{group}\n")
        (folder / "stat").write_text(f"{pid} (a (b) c) S {parent} 1 1")

    def test_only_apps(self):
        user = "/user.slice/user-1000.slice/user@1000.service"
        with tempfile.TemporaryDirectory() as tmp:
            for pid, group in ((1, user + "/app.slice/app-peach@1.service"), (2, user + "/session.slice/plasma-plasmashell.service"),
                               (3, user + "/app.slice/dconf.service"), (4, "/system.slice/app-x.service"), (5, "/../app.slice/app-x.service")):
                self.proc(tmp, pid, 0, group)
            self.assertEqual([bool(self.rest.app_group(p, Path(tmp))) for p in range(1, 7)], [True, False, False, False, False, False])

    def test_whole_family(self):
        with tempfile.TemporaryDirectory() as tmp:
            for pid, parent in ((10, 1), (11, 10), (12, 11), (20, 1)):
                self.proc(tmp, pid, parent, "/")
            self.assertEqual(self.rest.family({10}, Path(tmp)), {10, 11, 12})

    def test_busy(self):
        def node(state, kind, pid, client=None):
            return {"type": "PipeWire:Interface:Node", "info": {"state": state, "props": {
                "media.class": kind, "application.process.id": pid, "client.id": client}}}
        client = {"id": 67, "type": "PipeWire:Interface:Client", "info": {"props": {"application.process.id": 9}}}
        dump = json.dumps([node("running", "Stream/Output/Audio", 5), node("idle", "Stream/Output/Audio", 6),
                           node("running", "Audio/Sink", 7), node("running", "Stream/Input/Audio", "8"), {"info": None}])
        self.assertEqual(self.rest.busy_pids(dump), ({5, 8}, True))
        self.assertEqual(self.rest.busy_pids(json.dumps([client, node("running", "Stream/Output/Audio", None, 67)])), ({9}, True))
        self.assertEqual(self.rest.busy_pids(json.dumps([node("running", "Stream/Output/Audio", None, 1)])), (set(), False))
        self.assertEqual(self.rest.busy_pids("not json"), (set(), False))

    def test_memory_left_in_the_first_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc, groups = Path(tmp) / "proc", Path(tmp) / "cg"
            proc.mkdir()
            for pid, group, exe in ((1, "/app.slice/app-new.scope", "/opt/peach/chrome"), (2, "/app.slice/app-old.service", "/opt/peach/crash"),
                                    (3, "/app.slice/app-other.service", "/usr/bin/kate")):
                self.proc(proc, pid, 0, group)
                (proc / str(pid) / "exe").symlink_to(exe)
                (groups / group.lstrip("/")).mkdir(parents=True)
                (groups / group.lstrip("/") / "cgroup.procs").write_text(f"{pid}\n")
            self.assertEqual(self.rest.left_behind({1}, proc, groups), {"/app.slice/app-new.scope", "/app.slice/app-old.service"})
            self.assertEqual(self.rest.left_behind({3}, proc, groups), set())


class OpenFiles(unittest.TestCase):
    """AppImages start only after a yes, and only as long as the file stays the same"""

    def setUp(self):
        self.open = load("ravana-open")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        patch = mock.patch.object(self.open, "ALLOWED", self.dir / "state/allowed.json")
        patch.start()
        self.addCleanup(patch.stop)
        self.app = self.dir / "Tool.AppImage"
        self.app.write_bytes(b"\x7fELF\x02\x01\x01\x00AI\x02" + b"\0" * 50)

    def test_recognised_by_content(self):
        self.assertTrue(self.open.is_appimage(self.app))
        for body in (b"", b"#!/bin/sh\n", b"\x7fELF\x02\x01\x01" + b"\0" * 50):
            (self.dir / "Fake.AppImage").write_bytes(body)
            self.assertFalse(self.open.is_appimage(self.dir / "Fake.AppImage"))

    def test_asked_again_when_the_file_changes(self):
        self.assertFalse(self.open.is_allowed(self.app))
        self.open.allow(self.app)
        self.assertTrue(self.open.is_allowed(self.app))
        self.app.write_bytes(self.app.read_bytes() + b"changed")
        self.assertFalse(self.open.is_allowed(self.app))
        self.open.ALLOWED.write_text("not json")
        self.assertFalse(self.open.is_allowed(self.app))


class Reminder(unittest.TestCase):
    def test_store_is_not_asked_without_apps(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(update, "Path") as path, \
                mock.patch.object(update.shutil, "which", return_value="/usr/bin/flatpak"), mock.patch.object(update.subprocess, "run") as run:
            path.side_effect = lambda *_: Path(tmp) / "none"
            path.home.return_value = Path(tmp)
            self.assertEqual(update.list_flatpak_updates(), [])
            run.assert_not_called()

    def test_words(self):
        self.assertEqual(update.count_text(1, "system update"), "1 system update")
        self.assertEqual(update.count_text(3, "app update"), "3 app updates")


class Undo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        top = Path(self.tmp.name)
        for patch in (mock.patch.object(undo, "TOP", top), mock.patch.object(undo, "STORE", top / "@undo")):
            patch.start()
            self.addCleanup(patch.stop)
        (top / "@undo").mkdir()

    def make(self, name, kind="auto", reason="Before 2 system updates", age=0):
        root = undo.STORE / name / "root"
        script = root / "usr/share/initramfs-tools/scripts/local-premount/ravana-undo"
        script.parent.mkdir(parents=True)
        script.touch()
        (root / "boot/grub").mkdir(parents=True)
        for version in ("6.9.1-amd64", "6.12.3-amd64"):
            (root / f"boot/vmlinuz-{version}").touch()
            (root / f"boot/initrd.img-{version}").touch()
        (root / "boot/vmlinuz-7.0.0-amd64").touch()  # cut off before its second half was written
        (root / "boot/grub/grub.cfg").write_text("  linux /@/boot/vmlinuz-6.12.3-amd64 root=UUID=1234-ab ro rootflags=subvol=@ quiet $evil\n")
        info = {"id": name, "time": int(undo.time.time()) - age, "reason": reason, "kind": kind}
        (undo.STORE / name / "info.json").write_text(json.dumps(info))

    def test_start_menu(self):
        self.make("2026-01-02_10-00-00", reason="x' { reboot } $(evil)")
        undo.write_menu("1234-ab")
        text = (undo.STORE / "menu.cfg").read_text()
        self.assertIn("/@undo/2026-01-02_10-00-00/root/boot/vmlinuz-6.12.3-amd64 root=UUID=1234-ab ro rootflags=subvol=@ quiet ravana.undo=2026-01-02_10-00-00", text)
        self.assertNotIn("$", text)
        self.assertEqual(text.count("'"), 4)  # the title and the message, nothing broke out
        self.assertEqual(text.count("{"), 1)

    def test_old_saves_go_and_own_ones_stay(self):
        self.make("2025-01-01_10-00-00", kind="you", age=400 * 86400)
        for day in range(1, 13):
            self.make(f"2026-01-{day:02}_10-00-00")
        with mock.patch.object(undo, "sh"), mock.patch.object(undo.os, "statvfs") as space:
            space.return_value = mock.Mock(f_bavail=10**9, f_blocks=2 * 10**9, f_frsize=4096)
            undo.tidy()
            self.assertEqual(len(undo.saves()), undo.KEEP_AUTO + 1)
            space.return_value = mock.Mock(f_bavail=1000, f_blocks=2 * 10**9, f_frsize=4096)
            undo.tidy()
            self.assertEqual([s["id"] for s in undo.saves()], ["2026-01-12_10-00-00", "2025-01-01_10-00-00"])

    def test_only_real_names(self):
        for name in ("../../etc", "2026-01-01_10-00-00/..", "left-1"):
            with self.assertRaises(undo.Problem):
                undo.go_back(name)


class Languages(unittest.TestCase):
    REPO = BIN.parents[3]

    def test_built_files_are_fresh(self):
        done = subprocess.run([sys.executable, str(self.REPO / "tools/build-translations.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_words_fit(self):
        """Every language has every sentence, with the same blanks to fill in."""
        blank = re.compile(r"\{\w+\}|%\d")
        known = None
        for path in sorted((self.REPO / "translations").glob("*.po")):
            pairs = re.findall(r'^msgid "(.+)"\nmsgstr "(.*)"$', path.read_text(encoding="utf-8"), re.M)
            for source, text in pairs:
                self.assertTrue(text, f"{path.name}: {source}")
                if not source.startswith(("%-d", "Paused until %A")):
                    self.assertEqual(sorted(blank.findall(source)), sorted(blank.findall(text)), f"{path.name}: {source}")
            known = known or {s for s, _ in pairs}
            self.assertEqual({s for s, _ in pairs}, known, path.name)

    def test_office_follows_the_language(self):
        policy = "hunspell-de-de:\n  Installed: (none)\n  Candidate: 1\nlibreoffice-l10n-de:\n  Installed: (none)\n  Candidate: 1\n"
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(update, "LOCALE_FILE", Path(tmp) / "locale"), \
                mock.patch.object(update, "package_version", side_effect=lambda n: "1" if n == "libreoffice-core" else ""), \
                mock.patch.object(update.subprocess, "run", return_value=mock.Mock(stdout=policy)):
            self.assertEqual(update.language_packages(), [])
            update.LOCALE_FILE.write_text("LANG=de_CH.UTF-8\n")
            self.assertEqual(update.language_packages(), ["hunspell-de-de", "libreoffice-l10n-de"])

    def test_source_code_is_no_version(self):
        rows = " linux-image-amd64 | 7.1-1~bpo13+1 | http://x trixie-backports/main amd64 Packages\nlinux-signed-amd64 | 7.1+1~bpo13+1 | http://x trixie-backports/main Sources\n"
        with mock.patch.object(update.subprocess, "run", return_value=mock.Mock(stdout=rows)):
            self.assertEqual(update.available_versions("linux-image-amd64"), ["7.1-1~bpo13+1"])


class Hardening(unittest.TestCase):
    ROOT = BIN.parents[2]

    def test_services_keep_their_sandbox(self):
        for name in ("ravana-firewall", "ravana-net-boost", "ravana-net-check", "ravana-net-priority@", "ravana-net-repair", "ravana-os-update"):
            text = (self.ROOT / f"etc/systemd/system/{name}.service").read_text()
            self.assertIn("NoNewPrivileges=", text, name)
            self.assertIn("ProtectSystem=", text, name)

    def test_nothing_forces_a_gtk_theme(self):
        for path in (self.ROOT / "etc/environment.d").glob("*.conf"):
            self.assertNotRegex(path.read_text(), r"(?m)^GTK_THEME=")

    def test_clipboard_is_forgotten_at_sign_out(self):
        self.assertIn("KeepClipboardContents=false", (self.ROOT / "etc/xdg/klipperrc").read_text())


if __name__ == "__main__":
    unittest.main()
