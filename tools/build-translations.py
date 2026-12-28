#!/usr/bin/env python3
"""Turn translations/<language>.po into the files the desktop reads.

Usage: build-translations.py           after changing a .po file
       build-translations.py --check   fail when the built files are out of date

To add a language, copy a .po file, name it after the language and change the msgstr lines.
"""
from __future__ import annotations

import ast
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARE = ROOT / "system_files/usr/share"
QML = {  # name of the word list: where its words are used
    "plasma_applet_org.ravana.controls": "plasma/plasmoids/org.ravana.controls",
    "plasma_applet_org.ravana.crown": "plasma/plasmoids/org.ravana.crown",
    "plasma_applet_org.ravana.search": "plasma/plasmoids/org.ravana.search",
    "plasma_wallpaper_org.ravana.ten": "plasma/wallpapers/org.ravana.ten",
    "ravana-ten": "kwin/effects/ravana-ten",
}
MENU = ("Name", "GenericName", "Comment")
# screens that run without KDE: they get their words from one small file
SCREENS = (SHARE / "sddm/themes/ravana/Main.qml", SHARE / "ravana-os/lockscreen/LockScreenUi.qml",
           SHARE / "ravana-os/qml/PasswordPill.qml", ROOT / "system_files/etc/calamares/branding/ravana/show.qml",
           ROOT / "system_files/etc/calamares/branding/ravana/calamares-sidebar.qml")


def read_po(path: Path) -> dict[str, str]:
    words = {}
    for block in path.read_text(encoding="utf-8").split("\n\n"):
        hit = re.search(r'^msgid (".*")\nmsgstr (".*")$', block, re.M)
        if hit:
            words[ast.literal_eval(hit[1])] = ast.literal_eval(hit[2])
    return words


def mo(words: dict[str, str], language: str) -> bytes:
    head = f"Language: {language}\nMIME-Version: 1.0\nContent-Type: text/plain; charset=UTF-8\n"
    rows = sorted((k.encode(), v.encode()) for k, v in {**{k: v for k, v in words.items() if k and v}, "": head}.items())
    start = 28 + 16 * len(rows)
    tables, text = [b"", b""], b""
    for side in (0, 1):
        for row in rows:
            tables[side] += struct.pack("<II", len(row[side]), start + len(text))
            text += row[side] + b"\0"
    return struct.pack("<7I", 0x950412DE, 0, len(rows), 28, 28 + 8 * len(rows), 0, start) + tables[0] + tables[1] + text


def used_in(folder: Path) -> set[str]:
    return {w for f in folder.rglob("*.qml") for w in re.findall(r'\bi18nd?\((?:"[\w-]+", )?"([^"]+)"', f.read_text(encoding="utf-8"))}


def screen_words(languages: dict[str, dict[str, str]]) -> bytes:
    used = set()
    for path in SCREENS:
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r'Words\.tr\("([^"]+)"\)', text))
        for pair in re.findall(r'^\s*\["([^"]+)", "([^"]+)"\],?$', text, re.M):  # the installer's slides
            used |= set(pair)
    table = {code: {k: words[k] for k in sorted(used) if words.get(k)} for code, words in languages.items()}
    return (".pragma library\n// Made by tools/build-translations.py from translations/*.po. Do not edit.\n"
            f"var words = {json.dumps(table, ensure_ascii=False, sort_keys=True)};\n\n"
            "function tr(text) {\n    var name = Qt.locale().name;\n"
            "    var found = words[name] || words[name.split(\"_\")[0]];\n"
            "    return found && found[text] || text;\n}\n").encode()


def menu_entry(path: Path, languages: dict[str, dict[str, str]]) -> bytes:
    lines = [x for x in path.read_text(encoding="utf-8").splitlines() if not re.match(r"\w+\[\w+\]=", x)]
    out = []
    for line in lines:
        out.append(line)
        key, _, text = line.partition("=")
        if key in MENU:
            out += [f"{key}[{code}]={words[text]}" for code, words in languages.items() if words.get(text)]
    return ("\n".join(out) + "\n").encode()


def build() -> dict[Path, bytes]:
    languages = {p.stem: read_po(p) for p in sorted((ROOT / "translations").glob("*.po"))}
    spaces = set(re.findall(r"^Name_\d+=(.+)$", (ROOT / "system_files/etc/xdg/kwinrc").read_text(encoding="utf-8"), re.M))
    files = {}
    for code, words in languages.items():
        folder = SHARE / "locale" / code / "LC_MESSAGES"
        files[folder / "ravana-os.mo"] = mo(words, code)
        for name, where in QML.items():
            used = used_in(SHARE / where) | (spaces if name.endswith(("crown", "ten")) else set())
            files[folder / f"{name}.mo"] = mo({k: v for k, v in words.items() if k in used}, code)
    for path in sorted((SHARE / "applications").glob("ravana-*.desktop")):
        files[path] = menu_entry(path, languages)
    files[SHARE / "ravana-os/qml/words.js"] = screen_words(languages)
    return files


def main() -> int:
    files = build()
    if "--check" in sys.argv:
        old = [p for p, data in files.items() if not p.is_file() or p.read_bytes() != data]
        for path in old:
            print(f"out of date: {path.relative_to(ROOT)}", file=sys.stderr)
        return 1 if old else 0
    for path, data in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"{len(files)} files written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
