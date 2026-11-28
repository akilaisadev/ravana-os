# Ravana OS

A dev-first, lightweight gaming + developer OS layered on **Bazzite DX** (Fedora 45 Atomic, KDE Plasma 6) using [bootc](https://containers.github.io/bootc/).

Updates are atomic with boot-menu rollback, and both **AMD/Intel** and **direct NVIDIA** hardware are supported out of the box.

## What Ravana OS Adds

- **Sleek Dark KDE Plasma 6 UI (`org.ravana.desktop`):**
  - Slim top bar (launcher, centered clock, system tray) + centered floating bottom dock (`dodgewindows` auto-hide while coding or gaming).
  - Custom `RavanaDark` color scheme, `Papirus-Dark` icons, `JetBrains Mono` font, subtle geometric SVG wallpaper, snappier window animations (`0.5x`), and KWin blur.
- **Dev-First CLI Tooling:**
  - `neovim`, `tmux`, `ripgrep`, `fd-find`, `fzf`, `bat`, `btop`, `fastfetch`, and `starship` prompt, plus Bazzite DX's VS Code, Podman/Docker, Distrobox, and Homebrew.
- **RAM, CPU & Battery Optimizations:**
  - `zstd` ZRAM (`min(ram, 8192)`), `earlyoom` desktop-safe OOM protection, high `inotify` watcher limits (`524288`) for IDEs/bundlers, `vm.max_map_count = 2147483642` for Proton/containers, disabled KDE Baloo indexing, disabled `ModemManager`/`NetworkManager-wait-online`/`kdump`, and `nmi_watchdog = 0`.
- **Direct NVIDIA & Laptop Power Management:**
  - `ravana-os-nvidia` enables `NVreg_DynamicPowerManagement=0x02` (RTD3 powers down dGPU on battery) and `NVreg_PreserveVideoMemoryAllocations=1` with `nvidia-suspend`/`hibernate`/`resume` services for clean Wayland sleep.

## Layout

| Path | Purpose |
|---|---|
| `Containerfile` | The OS definition: `FROM` Bazzite DX + Ravana build steps |
| `build_files/NN-*.sh` | Build scripts run inside the image, in numeric order |
| `system_files/` | Sleek UI Look-and-Feel, `/etc/xdg` defaults, `sysctl`, `zram`, NVIDIA & power configs |
| `disk_config/ravana.ks.in` | Interactive graphical Anaconda Kickstart (`ostreecontainer` netinstall) |
| `scripts/` | Host-side helpers: build image, build netinstall ISO / VM disk, run VM |
| `config/qcow2-test.toml` | Test-only VM login (`ravana` / `ravana`), not used by the ISO |

## Cloud builds (GitHub Actions)

- `.github/workflows/build.yml` builds `ravana-os` (AMD/Intel) and `ravana-os-nvidia` on every push to `main` and daily, rechunking layers for small updates and pushing to `ghcr.io/<owner>/`.
- `.github/workflows/build-iso.yml` (Actions tab → *Run workflow*) builds **~1.2 GB** graphical Fedora Everything netinstall ISOs (`ravana-os-netinst.iso` and `ravana-os-nvidia-netinst.iso`) that install cleanly on real PCs (UEFI/BIOS, Wi-Fi, Btrfs/dual-boot picker) and pull the latest image from GHCR. It publishes them as workflow artifacts and to the rolling `iso-latest` GitHub Release.

## Local build

Needs `podman` (and `qemu-system-x86` + OVMF to test).

```bash
scripts/build-image.sh               # AMD / Intel GPU
GPU=nvidia scripts/build-image.sh    # NVIDIA GPU
```

Build a netinstall ISO or VM test disk:

```bash
scripts/build-disk.sh iso            # ~1.2 GB netinstall ISO -> output/ravana-os-netinst.iso
sudo scripts/build-disk.sh qcow2     # VM disk for QEMU testing -> output/qcow2/disk.qcow2
```

Test in QEMU:

```bash
scripts/run-vm.sh                    # boot the qcow2
scripts/run-vm.sh iso                # run the netinstall ISO
```

## Switching an existing Bazzite / Fedora Atomic PC to Ravana

```bash
sudo bootc switch ghcr.io/<you>/ravana-os:latest
# or for NVIDIA:
sudo bootc switch ghcr.io/<you>/ravana-os-nvidia:latest
```
