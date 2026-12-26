# Sourced by installed-system-test.sh. Checks what docs/INSTALL.md and docs/FROM-WINDOWS.md promise,
# and the security settings a new PC starts with.

# --- security settings ---
check selinux-enforcing test "$(getenforce)" = Enforcing
check firewall-on systemctl is-active --quiet firewalld
p "INFO firewall zone=$(firewall-cmd --get-default-zone) $(firewall-cmd --list-all | grep -E 'services|ports:' | tr -s ' \n' ' ')"
check no-remote-login bash -c '! systemctl is-active --quiet sshd.service sshd.socket'
ss -Hltnu | awk '{print $1, $5}' | grep -vE '127\.0\.0|\[::1\]' | sort -u | info listening
check root-locked bash -c 'passwd -S root | grep -qE " (L|LK) "'
awk -F: '$2 !~ /^[!*]/ && $2 != "" {print $1}' /etc/shadow | info has-password
awk -F: '$2 == "" {print $1}' /etc/shadow | info EMPTY-PASSWORD
bash -c 'grep -rhE "NOPASSWD" /etc/sudoers /etc/sudoers.d 2>/dev/null' | info sudo-without-password

# --- printing, sound, languages ---
check printing-ready bash -c 'systemctl is-enabled cups.socket || systemctl is-enabled cups.service'
check driverless-printing bash -c 'command -v ippfind && systemctl is-enabled avahi-daemon.service'
check sound pgrep -u jorixtest pipewire
locale -a | grep -iE '^(en_AU|fil_PH|en_US)' | tr '\n' ' ' | info languages

# --- drives from Windows, the way the file manager opens them ---
for fs in ntfs exfat; do
  truncate -s 200M /var/tmp/$fs.img
  loop=$(losetup -f --show /var/tmp/$fs.img)
  case $fs in ntfs) mkfs.ntfs -Q -L WINDRIVE "$loop";; exfat) mkfs.exfat -L WINCARD "$loop";; esac >/dev/null 2>&1
  udevadm settle
  where=$(udisksctl mount -b "$loop" 2>&1 | tee /dev/stderr | sed -n 's/.* at \(.*\)$/\1/p' | sed 's/\.$//')
  check "windows-drive-$fs" bash -c 'echo hello > "$0/a file.txt" && grep -q hello "$0/a file.txt"' "$where"
  umount "$loop"; losetup -d "$loop"
done

# --- updates that nobody asks for ---
check update-timer systemctl is-active --quiet uupd.timer
systemctl list-timers uupd.timer --no-legend | info update-timer
systemctl cat uupd.service uupd.timer | grep -E 'ExecStart|OnCalendar|OnBoot|OnUnit|Random|Condition' | info update-settings
cat /etc/uupd/config.json /usr/lib/uupd/config.json 2>/dev/null | tr -s ' \n' ' ' | cut -c1-300 | info update-config
p "INFO tracking $(bootc status --booted --format json | jq -r '.spec.image.image // .status.booted.image.image.image')"
p "INFO staged-before [$(digest staged)]"
timeout 2400 systemctl start uupd.service; p "INFO uupd-exit $?"
journalctl -u uupd.service --no-pager -o cat | tail -n 15 | cut -c1-260 | info uupd-log
bootc status 2>&1 | grep -iE 'staged|digest|version' | info after-auto-update
check auto-update-downloaded test -n "$(digest staged)" -a "$(digest staged)" != "$(digest booted)"
