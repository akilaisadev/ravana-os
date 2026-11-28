#!/usr/bin/env bash
# Build a bootable QEMU VM disk (qcow2) or lightweight netinstall ISO.
#   sudo scripts/build-disk.sh qcow2   # offline VM test disk -> output/qcow2/disk.qcow2
#   scripts/build-disk.sh iso          # ~1.2 GB netinstall ISO -> output/ravana-os-netinst.iso
set -euo pipefail
TYPE="${1:-iso}"
IMAGE="${IMAGE:-localhost/ravana-os:latest}"
REPO="$(cd "$(dirname "$0")/.." && pwd)"
FEDORA_VER="45"
BASE_ISO="Fedora-Everything-netinst-x86_64-${FEDORA_VER}-1.4.iso"

mkdir -p "$REPO/output"

case "$TYPE" in
    iso)
        IMAGE_REF="${IMAGE_REF:-ghcr.io/akilaisadev/ravana-os:latest}"
        mkdir -p "$REPO/output/work"
        if [ ! -f "$REPO/output/work/${BASE_ISO}" ]; then
            echo ">> Downloading ${BASE_ISO}..."
            curl -fsSL --retry 3 -o "$REPO/output/work/${BASE_ISO}" \
                "https://dl.fedoraproject.org/pub/fedora/linux/releases/${FEDORA_VER}/Everything/x86_64/iso/${BASE_ISO}"
        fi
        sed "s|@IMAGE_REF@|${IMAGE_REF}|g" "$REPO/disk_config/ravana.ks.in" > "$REPO/output/work/ravana.ks"
        podman run --rm --privileged \
            -v "$REPO/output/work:/work" \
            -v "$REPO/output:/output" \
            "registry.fedoraproject.org/fedora:${FEDORA_VER}" \
            bash -euo pipefail -c "
                dnf install -y --setopt=install_weak_deps=False lorax xorriso isomd5sum
                mkksiso --ks /work/ravana.ks -V 'RAVANA-OS' \"/work/${BASE_ISO}\" /output/ravana-os-netinst.iso
            "
        echo ">> Done: $REPO/output/ravana-os-netinst.iso"
        ;;
    qcow2)
        [ "$(id -u)" -eq 0 ] || { echo "qcow2 build needs sudo"; exit 1; }
        BUILD_USER="${SUDO_USER:?run via sudo from your normal user}"
        echo ">> Copying $IMAGE from $BUILD_USER's podman storage to root's"
        sudo -u "$BUILD_USER" podman save --format oci-archive "$IMAGE" | podman load
        GRAPHROOT="$(podman info --format '{{.Store.GraphRoot}}')"
        podman run --rm -it --privileged --pull=newer \
            --security-opt label=type:unconfined_t \
            -v "$REPO/output:/output" \
            -v "$REPO/config/qcow2-test.toml:/config.toml:ro" \
            -v "${GRAPHROOT}:/var/lib/containers/storage" \
            quay.io/centos-bootc/bootc-image-builder:latest \
            --type qcow2 --config /config.toml --rootfs btrfs --use-librepo=True "$IMAGE"
        chown -R "$BUILD_USER": "$REPO/output"
        echo ">> Done: $(ls "$REPO"/output/*/*.qcow2 2>/dev/null)"
        ;;
    *)
        echo "Unknown type $TYPE (iso|qcow2)"
        exit 1
        ;;
esac
