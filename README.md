# Ravana OS

A **100% offline-installable**, dev-first OS with a sleek dark KDE Plasma 6 desktop, aggressive RAM/CPU/battery tuning, and direct NVIDIA support—built on **Debian 13 (Trixie)** using `live-build` and the **Calamares** graphical installer.

Boots straight into a live KDE Plasma 6 session and installs offline to SSD/NVMe in a few minutes (UEFI, Secure Boot shim, BIOS, Btrfs/ext4, dual-boot).

## Highlights

- **100% Offline Live ISO (`live-build` + Calamares):**
  - No multi-GB downloads during installation. Click **Install Ravana OS** on the live desktop to partition and install offline.
- **Sleek Dark KDE Plasma 6 UI (`org.ravana.desktop`):**
  - Slim top bar (`kickoff`, centered clock, system tray) + centered floating bottom dock (`dodgewindows` auto-hide while coding or gaming).
  - **Ravana Glass** Plasma theme: frosted panels, dock, and popups with continuous-curvature (squircle) corners and 1px hairline highlights, plus the `RavanaDark` color scheme, `Papirus-Dark` icons, Inter / JetBrains Mono, KWin blur, and snappier animations.
  - **Ignition** boot + login animation: a neon stroke traces the crown, liquid crimson fills the crystal, a sheen sweeps the facets. Plymouth and the Plasma splash share the same choreography, all drawn at native resolution (Plymouth runs with `DeviceScale=1`, picking its own 1x/2x frames).
  - Satin-fold wallpapers (dark + light) rendered natively for 1080p → 5K, 16:10, and 21:9, in 32-bit float with dithering, so they're never upscaled and never band.
  - Every asset (icons, crown, boot frames, wallpapers, theme SVGs, installer art) is generated from vector geometry by `tools/gen-ui-assets.py`. Rerun it after changing the design.
- **Dev-First Stack Pre-Installed:**
  - `podman`, `git`, `build-essential`, `neovim`, `tmux`, `ripgrep`, `fd` (`fd-find`), `fzf`, `bat`, `btop`, `fastfetch`, `starship`, `python3` (`pip`/`venv`), `nodejs`/`npm`, and `flatpak` (Flathub pre-configured).
- **RAM, CPU & Battery Optimizations:**
  - `zram-tools` (`zstd` compressed RAM swap at 50%), `earlyoom` desktop-safe OOM guard, `tuned` + `tuned-ppd`, `irqbalance`, high `inotify` watcher limits (`524288`), `vm.max_map_count = 2147483642`, `kernel.nmi_watchdog = 0`, disabled KDE Baloo indexing, disabled `ModemManager` and `NetworkManager-wait-online`, plus `snd_hda_intel` battery powersave udev rules.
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
| `live_build/config/hooks/live/` | Chroot setup hook (Starship, symlinks, systemd services, branding, desktop launcher) |
| `system_files/` | Sleek Plasma 6 Look-and-Feel, `/etc/xdg` defaults, `sysctl`, `zramswap`, NVIDIA & power configs |
| `scripts/build-iso.sh` | Build `ravana-os.iso` or `ravana-os-nvidia.iso` locally via `podman` |
| `tools/gen-ui-assets.py` | Vector source of truth for all UI artwork (needs `python3-cairo`, `python3-pil`) |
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
