#!/usr/bin/env bash
# Install sleek UI assets (icons, monospace dev font) and lightweight dev-first CLI tools.
set -euxo pipefail

# Core Fedora packages (no weak deps to keep image lean)
dnf5 install -y --setopt=install_weak_deps=False \
    papirus-icon-theme \
    jetbrains-mono-fonts-all \
    earlyoom \
    neovim \
    tmux \
    ripgrep \
    fd-find \
    fzf \
    bat \
    btop \
    fastfetch

# Install starship prompt from COPR if not already shipped by base image
if ! command -v starship >/dev/null 2>&1; then
    if dnf5 -y copr enable atim/starship; then
        dnf5 install -y --setopt=install_weak_deps=False starship || true
        dnf5 -y copr disable atim/starship || true
    fi
fi

# Refresh icon and font caches for the sleek desktop theme
gtk-update-icon-cache -f /usr/share/icons/Papirus-Dark || true
fc-cache -f || true
