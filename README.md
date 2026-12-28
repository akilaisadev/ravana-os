# Ravana OS

A **100% offline-installable**, dev-first OS with its own KDE Plasma 6 desktop, aggressive RAM/CPU/battery tuning, and direct NVIDIA support—built on **Debian 13 (Trixie)** using `live-build` and the **Calamares** graphical installer.

Boots straight into a live KDE Plasma 6 session and installs offline to SSD/NVMe in a few minutes (UEFI with Secure Boot, BIOS, Btrfs/ext4, dual-boot).

## Highlights

- **100% Offline Live ISO (`live-build` + Calamares):**
  - No multi-GB downloads during installation. Click **Install Ravana OS** on the live desktop to partition and install offline.
- **Ten heads, ten spaces (KDE Plasma 6):**
  - The wallpaper is a fan of ten blades. The blade of the space you are in is lit.
  - One solid bar at the bottom. Its crown of ten bars shows which spaces are in use. Click it to see all ten.
  - Spaces can rest. "Let it rest" moves the unused memory of their apps into compressed swap. Apps are never frozen: music, calls and downloads go on. When less than 40% of the memory is free, spaces you left for 10 minutes rest by themselves.
  - One search for apps, settings and the files you used lately; FSearch finds every other file. One panel for Wi-Fi, sound, brightness, firewall and notifications.
  - Two looks, Ravana Night and Ravana Day. Every open window follows at once.
  - Start-up, sign-in and lock screen share the same picture. The ten bars wake as the computer really makes progress.
  - Solid surfaces, no blur. Inter and JetBrains Mono. Everything is drawn from vectors by the scripts in `tools/`.
- **Peach is the browser:**
  - Web links, PDFs and the browser button open [Peach](https://github.com/NVYLO-com/peach-browser). It is on the ISO, so it works right after an offline install, and it updates with the system from its own signed feed. That feed can deliver Peach and nothing else.
- **Everyday apps work from the first start:**
  - **Store** installs apps from Debian and Flathub. Player, Photos, Calculator, Archives, printing, phones and shared folders in Files are included.
  - Double-click a `.deb` and the Store opens it. An AppImage asks once before it starts, and again if the file changed. Windows, Office and torrent files offer the app that opens them.
  - **Screen Capture:** `Print` or `Meta+Shift+S` for a screenshot, `Meta+R` to record an area, `Meta+Alt+R` for the whole screen. Recordings are MP4 without sound; for sound, get OBS Studio from the Store.
  - **Clipboard history:** `Meta+V` shows the texts and pictures you copied. It is forgotten when you sign out.
- **Undo a bad update:**
  - On a Btrfs install, Ravana OS saves the system before apps or system packages change. Saving is instant.
  - Go back from the **Ravana OS Update** app, with `ravana-undo back <save>`, or from the start menu when the PC no longer starts. Your own files stay as they are.
  - Saves are not a backup: they are on the same disk. They need a disk set up by this installer; PCs updated from an older release keep working without them.
- **New PCs:**
  - Starts with Secure Boot on.
  - **Support for the newest PCs** (Update app, or `ravana-update --newest-hardware on`) uses a newer Linux, graphics driver and firmware from Debian's `trixie-backports`. It can be switched off again.
- **Your language, typing and reading aloud:**
  - Ravana's own screens are also in Spanish, French, German, Brazilian Portuguese, Simplified Chinese and Sinhala. These translations were written by machine and no native speaker has read them yet. Fixes go into `translations/`.
  - **Typing** adds input for Chinese, Japanese, Korean, Vietnamese, Sinhala, Tamil, Hindi and other Indian languages.
  - `Meta+Alt+S` starts and stops the Orca screen reader. The USB start menu has an entry that starts with it.
- **Office and scanner:**
  - LibreOffice Writer, Calc and Impress, and Skanpage for scanners (including driverless network scanners).
- **Dev-First Stack Pre-Installed:**
  - `podman`, `git`, `build-essential`, `neovim`, `tmux`, `ripgrep`, `fd` (`fd-find`), `fzf`, `bat`, `btop`, `fastfetch`, `starship`, `python3` (`pip`/`venv`), `nodejs`/`npm`, and `flatpak` (Flathub pre-configured).
- **RAM, CPU & Battery Optimizations:**
  - `zram-tools` (`zstd` compressed RAM swap at 60%), `earlyoom` desktop-safe OOM guard, `power-profiles-daemon`, `irqbalance`, high `inotify` watcher limits (`524288`), `vm.max_map_count = 2147483642`, `kernel.nmi_watchdog = 0`, disabled KDE Baloo indexing, disabled `ModemManager` and `NetworkManager-wait-online`, plus `snd_hda_intel` battery powersave udev rules.
- **A steady network (Network app, or `ravana-net`):**
  - **Repair by itself.** While Wi-Fi is in use, a small check asks your own router every 30 seconds whether it still answers. If not, Ravana reconnects, then starts the Wi-Fi card afresh. Disconnecting on purpose and flight mode are respected. Switch it off with `ravana-net --auto-repair off`.
  - **Private DNS** (off until you switch it on) encrypts site-name lookups to Cloudflare, Quad9 or Google. On a network that blocks it, such as a hotel before you sign in, it pauses, tells you, and comes back by itself. It hides the lookups, not the addresses you then connect to.
  - **Calls first** and **Games first** keep loads just below what your line can carry, so no queue builds up in the router. Loads take a little longer while one of them is on.
  - To show the sign-in page of hotels and cafes, NetworkManager asks `network-test.debian.org` on every new connection and every five minutes. `etc/NetworkManager/conf.d/20-ravana-net.conf` says how to switch that off.
- **Security baseline:**
  - Inbound firewall (nftables), on by default for new installs. Open ports in the **Network** app or with `sudo ravana-net --allow-port 22/tcp`. PCs updated from an older release keep it off until you switch it on, so an update never cuts off remote access.
  - AppArmor, network time sync, and kernel hardening (`60-ravana-security.conf`). Attaching a debugger to a running process needs `sudo`; launching a program under `gdb` or `strace` doesn't.
  - Security fixes for Debian and Peach install by themselves on new installs. They respect paused updates and never restart the PC. Switch it in the **Ravana OS Update** app or with `sudo ravana-update --auto-security off`. PCs updated from an older release keep their setting.
  - Ravana's own background services are sandboxed, rarely used network protocols can't be loaded, and three programs lose rights they don't need (`setup-security`).
  - OS releases are checked for origin, checksum, package name, and version. Run `scripts/setup-release-signing.sh` once to also require a signature.
- **User-Controlled Automatic Update Checks:**
  - Checks daily in the background for new **stable** Ravana OS releases (`v*` tags via `.github/workflows/release.yml`) plus APT and Flatpak updates, and notifies you on the KDE desktop without forcing installs.
  - Open **Ravana OS Update** from the app menu (or run `sudo ravana-update`) to review and apply updates, or pause/resume checks anytime (`sudo ravana-update --pause` / `--resume` / `--status`). Skipped in live USB mode.
- **Direct NVIDIA Variant (`ravana-os-nvidia`):**
  - Pre-installs `nvidia-driver`, `nvidia-vulkan-icd`, `nvidia-settings`, `nvidia-drm.modeset=1`, RTD3 dynamic power management (`NVreg_DynamicPowerManagement=0x02`), and Wayland suspend VRAM preservation (`NVreg_PreserveVideoMemoryAllocations=1`).

## Layout

| Path | Purpose |
|---|---|
| `live_build/config/package-lists/` | Debian 13 (Trixie) base, KDE Plasma 6 UI, and dev/perf package lists |
| `live_build/variants/nvidia.list` | Direct NVIDIA driver packages added for `ravana-os-nvidia` |
| `live_build/config/hooks/live/` | Chroot setup hook (symlinks, systemd services, branding, desktop launcher) |
| `live_build/peach/` | Address and signing key of Peach's package feed |
| `system_files/` | The desktop's look and its parts, `/etc/xdg` defaults, `sysctl`, `zramswap`, NVIDIA & power configs |
| `scripts/build-iso.sh` | Build `ravana-os.iso` or `ravana-os-nvidia.iso` locally via `podman` |
| `tools/gen-ravana-style.py` | The palette, Plasma theme, window shadow and app icons |
| `tools/gen-ten-wallpaper.py` | The ten blades |
| `tools/gen-ten-startup.py` | Start-up, boot menu and installer pictures (also needs `gir1.2-rsvg-2.0`) |
| `tools/gen-ui-assets.py` | Crown icons and shared drawing helpers (needs `python3-cairo`, `python3-pil`) |
| `tools/gen-start-menu.py` | The start menu's look (needs `grub-common` for `grub-mkfont`) |
| `translations/` | Ravana's own words in other languages. Run `tools/build-translations.py` after a change |
| `scripts/setup-release-signing.sh` | One-time setup of the key that signs OS releases |
| `system_files/usr/share/ravana-os/ui/` | Shared UI kit for the Ravana Update and Network apps |
| `tests/` | Tests for the root backends and translations (`python3 -m unittest discover -s tests`) |
| `scripts/run-vm.sh` | Boot the offline ISO in QEMU with UEFI + KVM (defaults to `2` vCPUs, `4G` RAM) |

## Cloud builds (GitHub Actions)

- `.github/workflows/build.yml` runs fast CI validation on every push and pull request.
- `.github/workflows/build-iso.yml` (Actions tab → *Run workflow*, plus weekly schedule) builds both **offline Live ISOs** (`ravana-os` and `ravana-os-nvidia`), uploads unsplit ISOs directly to **Cloudflare R2** (when `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_ENDPOINT`, and `R2_BUCKET` repo secrets are set), uploads GitHub Actions artifacts, and publishes to the rolling `iso-latest` GitHub Release.

## Local build & QEMU test

Needs `podman` (and `qemu-system-x86` + OVMF to test):

```bash
scripts/build-iso.sh                             # AMD / Intel GPU -> output/ravana-os.iso
VARIANT=ravana-os-nvidia scripts/build-iso.sh    # NVIDIA GPU -> output/ravana-os-nvidia.iso
scripts/run-vm.sh                                # boot output/ravana-os.iso in QEMU
```
