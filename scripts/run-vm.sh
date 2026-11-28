#!/usr/bin/env bash
# Boot an offline Ravana OS Live ISO in QEMU with UEFI (needs /dev/kvm).
#   scripts/run-vm.sh            # boots output/ravana-os.iso onto a fresh 64G disk
#   ISO_PATH=output/ravana-os-nvidia.iso scripts/run-vm.sh
# Defaults to 2 vCPUs, 3G RAM, and safe 2D virtio VGA; override with VM_CPUS / VM_RAM / VM_GL=1.
set -euo pipefail
cd "$(dirname "$0")/.."
VM_CPUS="${VM_CPUS:-2}"
VM_RAM="${VM_RAM:-3G}"
ISO_PATH="${ISO_PATH:-output/ravana-os.iso}"
[ -f "$ISO_PATH" ] || ISO_PATH="output/ravana-os-netinst.iso"

if [ "${VM_GL:-0}" = "1" ]; then
    VGA_ARGS=(-device virtio-vga-gl -display gtk,gl=on)
else
    VGA_ARGS=(-vga virtio -display gtk)
fi

mkdir -p output
VARS=output/OVMF_VARS.fd
[ -f "$VARS" ] || cp /usr/share/OVMF/OVMF_VARS_4M.fd "$VARS"
[ -f output/install-disk.qcow2 ] || qemu-img create -f qcow2 output/install-disk.qcow2 64G

exec qemu-system-x86_64 \
    -enable-kvm -cpu host -smp "$VM_CPUS" -m "$VM_RAM" -machine q35 \
    -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
    -drive if=pflash,format=raw,file="$VARS" \
    "${VGA_ARGS[@]}" \
    -nic user,model=virtio-net-pci -device qemu-xhci -device usb-tablet \
    -cdrom "$ISO_PATH" \
    -drive file=output/install-disk.qcow2,if=virtio \
    -boot d
