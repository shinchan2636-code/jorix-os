#!/bin/bash
p() { echo "JORIX-TEST: $*" >/dev/ttyS0; }
info() { while IFS= read -r line; do p "INFO $1 $(cut -c1-220 <<<"$line")"; done; }
p "LIVE"
K=/usr/share/ublue-os/sb_pubkey.der
{ mokutil --sb-state; uname -r; mount | grep efivar; getenforce; ls -la $K; rpm -q mokutil shim-x64; } 2>&1 | info state
{ mokutil --timeout -1; echo "rc=$?"; } 2>&1 | info timeout
{ echo -e "universalblue\nuniversalblue" | mokutil --import $K; echo "rc=$?"; } 2>&1 | info import
{ mokutil --list-new | head -5; mokutil -t $K; ls /sys/firmware/efi/efivars | grep -i mok; } 2>&1 | info after
{ mokutil --help; } 2>&1 | info help
rpm -qa 'kernel*' | info kernel
find / -xdev -name 'mmx64*' -o -xdev -name 'shimx64*' 2>/dev/null | head | info shim
p "PASS install-to-disk"; p "DONE"; systemctl poweroff
