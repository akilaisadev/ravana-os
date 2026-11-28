# Ravana OS

A **100% offline-installable**, dev-first OS with a sleek dark KDE Plasma 6 desktop, aggressive RAM/CPU/battery tuning, and direct NVIDIA support—built on **Debian 13 (Trixie)** using `live-build` and the **Calamares** graphical installer.

Boots straight into a live KDE Plasma 6 session and installs offline to SSD/NVMe in a few minutes (UEFI, Secure Boot shim, BIOS, Btrfs/ext4, dual-boot).

## Highlights

- **100% Offline Live ISO (`live-build` + Calamares):**
  - No multi-GB downloads during installation. Click **Install Ravana OS** on the live desktop to partition and install offline.
- **Sleek Dark KDE Plasma 6 UI (`org.ravana.desktop`):**
  - Slim top bar (`kickoff`, centered clock, system tray) + centered floating bottom dock (`dodgewindows` auto-hide while coding or gaming).
  - Custom `RavanaDark` color scheme, `Papirus-Dark` icons, `JetBrains Mono` font, geometric SVG wallpaper, KWin blur, and snappier `0.5x` animations.
- **Dev-First Stack Pre-Installed:**
  - `podman`, `git`, `build-essential`, `neovim`, `tmux`, `ripgrep`, `fd` (`fd-find`), `fzf`, `bat`, `btop`, `fastfetch`, `starship`, `python3` (`pip`/`venv`), `nodejs`/`npm`, and `flatpak` (Flathub pre-configured).
- **RAM, CPU & Battery Optimizations:**
  - `zram-tools` (`zstd` compressed RAM swap at 50%), `earlyoom` desktop-safe OOM guard, `tuned` + `tuned-ppd`, `irqbalance`, high `inotify` watcher limits (`524288`), `vm.max_map_count = 2147483642`, `kernel.nmi_watchdog = 0`, disabled KDE Baloo indexing, disabled `ModemManager` and `NetworkManager-wait-online`, plus `snd_hda_intel` battery powersave udev rules.
- **Automatic Updates (System + Stable Ravana Releases):**
  - `unattended-upgrades` automatically applies Debian 13 security & system updates (`OnlyOnACPower=true`, `Automatic-Reboot=false`, cleans unused kernels/deps), and `ravana-flatpak-update.timer` updates Flatpak apps daily in the background.
  - `ravana-os-update.timer` (or `sudo ravana-update`) automatically upgrades installed PCs to new **stable** Ravana OS releases (`v*` tags via `.github/workflows/release.yml`), pulling updated UI themes, configs, and new packages cleanly via `ravana-os-system_<ver>_all.deb`. All update timers are skipped in live USB mode.
- **Direct NVIDIA Variant (`ravana-os-nvidia`):**
  - Pre-installs `nvidia-driver`, `nvidia-vulkan-icd`, `nvidia-settings`, `nvidia-drm.modeset=1`, RTD3 dynamic power management (`NVreg_DynamicPowerManagement=0x02`), and Wayland suspend VRAM preservation (`NVreg_PreserveVideoMemoryAllocations=1`).

## Layout

| Path | Purpose |
|---|---|
| `live_build/config/package-lists/` | Debian 13 (Trixie) base, KDE Plasma 6 UI, and dev/perf package lists |
| `live_build/variants/nvidia.list` | Direct NVIDIA driver packages added for `ravana-os-nvidia` |
| `live_build/config/hooks/live/` | Chroot setup hook (Starship, symlinks, systemd services, branding, desktop launcher) |
| `system_files/` | Sleek Plasma 6 Look-and-Feel, `/etc/xdg` defaults, `sysctl`, `zramswap`, NVIDIA & power configs |
| `scripts/build-iso.sh` | Build `ravana-os.iso` or `ravana-os-nvidia.iso` locally via `podman` |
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
