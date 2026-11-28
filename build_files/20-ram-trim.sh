#!/usr/bin/env bash
# Optimize RAM, boot time, battery life, and NVIDIA Wayland suspend without
# removing anything games or developer workflows depend on.
set -euxo pipefail

# Disable background services that waste RAM or slow laptop boot
for unit in ModemManager.service NetworkManager-wait-online.service kdump.service; do
    if systemctl list-unit-files "$unit" --no-legend | grep -q .; then
        systemctl disable "$unit" || true
    fi
done

# Enable earlyoom to prevent RAM spikes from freezing the desktop
if systemctl list-unit-files earlyoom.service --no-legend | grep -q .; then
    systemctl enable earlyoom.service || true
fi

# Ensure NVIDIA power/suspend services are enabled on the NVIDIA variant
for unit in nvidia-suspend.service nvidia-hibernate.service nvidia-resume.service nvidia-powerd.service; do
    if systemctl list-unit-files "$unit" --no-legend | grep -q .; then
        systemctl enable "$unit" || true
    fi
done
