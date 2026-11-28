#!/usr/bin/env bash
# Build an offline installable Ravana OS Live ISO locally using podman + Debian live-build.
#   scripts/build-iso.sh                    # AMD / Intel GPU -> output/ravana-os.iso
#   VARIANT=ravana-os-nvidia scripts/build-iso.sh   # NVIDIA GPU -> output/ravana-os-nvidia.iso
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
VARIANT="${VARIANT:-ravana-os}"

mkdir -p "$REPO/output"
sudo modprobe loop || true
sudo podman run --rm --privileged \
    -v "$REPO:/repo:ro" \
    -v "$REPO/output:/output" \
    -e REPO_DIR=/repo \
    -e OUT_DIR=/output \
    docker.io/library/debian:trixie \
    bash /repo/live_build/build-inside-container.sh "$VARIANT"

sudo chown -R "$(id -u):$(id -g)" "$REPO/output"
ls -lh "$REPO/output/${VARIANT}.iso"
