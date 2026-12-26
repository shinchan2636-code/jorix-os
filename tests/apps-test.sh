# Sourced by installed-system-test.sh after the test user has logged in.
# Runs the real command behind each Jorix Home button in that user's desktop session.
# KillMode=process: launchers such as gtk-launch exit at once, and the app must outlive them.
u() { systemd-run --user -M jorixtest@ --collect --quiet -p KillMode=process bash -c "$1" 2>&1 | info run; }
# Is a program matching $1 running? Shells are ignored: their command line contains the pattern too.
app() { local pid; for pid in $(pgrep -u jorixtest -f "$1"); do
  case "$(cat /proc/$pid/comm 2>/dev/null)" in ""|bash|sh|nohup|setsid|timeout) ;; *) return 0;; esac; done; return 1; }
shot() { sleep "${2:-1}"; p "SCREENSHOT $1"; sleep 8; }
button() { python3 - "$1" "${2:-}" <<'PY'
import sys, yaml
for s in yaml.safe_load(open('/usr/share/jorix/welcome.yml'))['screens']:
    for a in s['actions']:
        if a['id'] == sys.argv[1]:
            print(next((o['script'] for o in a.get('options', []) if o['id'] == sys.argv[2]), a.get('script')))
PY
}
wait_for() { local t=$1; shift; for _ in $(seq 1 $((t / 5))); do "$@" >/dev/null 2>&1 && return 0; sleep 5; done; return 1; }
opens() { # name, button id, process pattern, seconds
  u "$(button "$2")"
  check "button-$1" wait_for "$4" app "$3"
  shot "$1" "${5:-15}"
  pkill -u jorixtest -f "$3"; sleep 3
}
echo 'jorixtest ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/zz-test
pkill -u jorixtest -f jorix-welcome.py

# Jorix Home: at later logins it stays closed, and what its fix buttons rely on is really there.
u 'jorix-welcome --login'; sleep 130
check home-quiet-second-login bash -c '! pgrep -u jorixtest -f jorix-welcome.py'
u 'busctl --user introspect org.kde.LogoutPrompt /LogoutPrompt org.kde.LogoutPrompt > ~/logout.txt'; sleep 5
check home-restart-button grep -q promptReboot /home/jorixtest/logout.txt
u 'systemsettings --list > ~/settings.txt'; sleep 8
check home-network-button grep -q kcm_networkmanagement /home/jorixtest/settings.txt
check home-switch-button skopeo inspect --no-tags "docker://$(python3 -B -c 'import sys; sys.path.insert(0, "/usr/libexec"); import jorix_checks; print(jorix_checks.NVIDIA_IMAGE)')"
for t in pkexec fwupdmgr notify-send xdg-terminal-exec; do check "home-tool-$t" command -v $t; done
u 'jorix-open-windows --install org.videolan.VLC'
check home-install-button wait_for 600 app 'vlc'
shot home-installed 10
check one-app-source test "$(runuser -u jorixtest -- flatpak remotes --columns=name | grep -c '^flathub$')" = 1
pkill -u jorixtest vlc; sleep 3
# a failing drive must warn even when the window stays closed
cat > /tmp/warn.py <<'PY'
import runpy, sys
sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_checks as c, time
real = c.gather; c.gather = lambda: real() | {"failing": ["Test drive"]}; time.sleep = lambda s: None
sys.argv = ["jorix-welcome.py", "--login"]; runpy.run_path("/usr/libexec/jorix-welcome.py", run_name="__main__")
PY
u 'python3 /tmp/warn.py'
shot home-drive-warning 8

# Files from Windows: a real NTFS drive with one person on it. The check-up must notice it by itself.
truncate -s 300M /var/tmp/win.img; loop=$(losetup -f --show /var/tmp/win.img); mkfs.ntfs -Q -L WINDRIVE "$loop" >/dev/null 2>&1
mkdir -p /var/tmp/win; mount -t ntfs3 "$loop" /var/tmp/win 2>&1 | info win-mount
w=/var/tmp/win/Users/Raul; mkdir -p $w/Documents/Work $w/Pictures "$w/AppData/Local/Google/Chrome/User Data/Default" /var/tmp/win/Users/Public/Documents
echo "from windows" > $w/Documents/letter.txt; echo plan > "$w/Documents/Work/plan ü.txt"; head -c 5M /dev/urandom > $w/Pictures/photo.jpg
echo '{"roots":{"bookmark_bar":{"name":"Bar","children":[{"type":"url","name":"JrComTech","url":"https://jrcomtech.com.au"}]}}}' > "$w/AppData/Local/Google/Chrome/User Data/Default/Bookmarks"
umount /var/tmp/win; udevadm settle; before=$(sha256sum < /var/tmp/win.img)
cat > /tmp/open.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_files as f
print(f.open_drive(sys.argv[1], None))
PY
where=$(python3 /tmp/open.py "$loop"); p "INFO win-opened $where"
check win-opened-read-only bash -c 'findmnt -no OPTIONS "$0" | grep -qE "^ro|,ro"' "$where"
# root opened it for this test, so let the test user in; on a real PC the person opens it
umount "$where"; mkdir -p /run/media/jorixtest/WINDRIVE; mount -t ntfs3 -o ro,uid=$(id -u jorixtest) "$loop" /run/media/jorixtest/WINDRIVE; chmod 755 /run/media/jorixtest
runuser -u jorixtest -- bash -c 'mkdir -p ~/Documents; echo mine > ~/Documents/letter.txt'
u 'jorix-welcome --check > ~/check.txt'; sleep 25
check home-notices-windows-drive grep -q '^note *windows-drive' /home/jorixtest/check.txt
u 'jorix-welcome --page files'; shot home-files 20
cat > /tmp/bring.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_files as f
person = [x for d, w in f.windows_drives()[0] for x in f.people_on(f.open_drive(d, w))][0]
print(person.name, f.bring(person, ["Documents", "Pictures"]), f.bring(person, ["Documents", "Pictures"]))
PY
u 'python3 /tmp/bring.py > ~/bring.txt 2>&1'; sleep 15; info bring < /home/jorixtest/bring.txt
check files-brought grep -q '^Raul (3, 0, \[\]) (0, 3, \[\])$' /home/jorixtest/bring.txt
check files-same cmp /run/media/jorixtest/WINDRIVE/Users/Raul/Pictures/photo.jpg /home/jorixtest/Pictures/photo.jpg
check files-not-overwritten bash -c 'cd /home/jorixtest/Documents; grep -qx mine letter.txt && grep -q windows "letter (from Windows).txt" && test -f "Work/plan ü.txt"'
check bookmarks-brought grep -q jrcomtech.com.au "/home/jorixtest/Documents/Bookmarks from Chrome.html"
pkill -u jorixtest -f jorix-welcome.py; sleep 2; umount /run/media/jorixtest/WINDRIVE
check windows-drive-unchanged test "$before" = "$(sha256sum < /var/tmp/win.img)"
losetup -d "$loop"; rm -f /var/tmp/win.img

# Something not working: break it, press the button's code, look at the result.
cat > /tmp/fix.py <<'PY'
import sys; sys.path.insert(0, "/usr/libexec"); sys.dont_write_bytecode = True
import jorix_fix as f
for name in sys.argv[1:]:
    print(name, *f.FIXES[name](), sep=" | ", flush=True)
PY
u 'wpctl set-mute @DEFAULT_AUDIO_SINK@ 1; python3 /tmp/fix.py sound internet bluetooth printing report desktop > ~/fix.txt 2>&1; wpctl get-volume @DEFAULT_AUDIO_SINK@ > ~/volume.txt'
wait_for 180 grep -q '^desktop' /home/jorixtest/fix.txt; sleep 8; info fix < /home/jorixtest/fix.txt; info volume < /home/jorixtest/volume.txt
check fix-sound bash -c 'grep -q "^sound | True | The sound was off" /home/jorixtest/fix.txt && ! grep -q MUTED /home/jorixtest/volume.txt'
check fix-internet grep -q '^internet | True' /home/jorixtest/fix.txt
check fix-bluetooth-says-none grep -q '^bluetooth | False | No Bluetooth' /home/jorixtest/fix.txt
check fix-printing-says-none grep -q '^printing | False | No printer' /home/jorixtest/fix.txt
check fix-desktop bash -c 'grep -q "^desktop | True" /home/jorixtest/fix.txt && pgrep -u jorixtest plasmashell'
check fix-report bash -c 'f=$(ls /home/jorixtest/Documents/Jorix\ OS\ report*.txt) && grep -q "== Processor ==" "$f" && ! grep -qw jorixtest "$f"'
u 'busctl --user introspect org.kde.KWin /KWin org.kde.KWin > ~/kwin.txt'; sleep 4
check fix-frozen-program grep -q killWindow /home/jorixtest/kwin.txt
for k in kcm_pulseaudio kcm_bluetooth kcm_printer_manager; do check "settings-$k" grep -q $k /home/jorixtest/settings.txt; done
u 'jorix-welcome --page fix'; shot home-fix 12; pkill -u jorixtest -f jorix-welcome.py; sleep 2
opens phone jorix-phone 'kdeconnect-app' 40

opens backup jorix-backup 'pika-backup' 600
opens store jorix-store '[Bb]azaar' 60
opens webapps jorix-webapps 'webapp-manager' 60
opens advanced jorix-advanced '/usr/share/yafti/yafti.yml' 60
opens lutris jorix-lutris '[l]utris' 90
opens winboat jorix-winboat '/usr/lib/winboat/winboat|/usr/bin/winboat' 60
opens steam jorix-steam 'steam' 90 150
opens open-windows jorix-open-windows 'kdialog' 60
for b in jorix-what-runs jorix-help jorix-from-windows; do
  url=$(button $b | grep -o 'https://[^ "]*')
  check "link-$b" test "$(curl -sL -o /dev/null -m 30 -w '%{http_code}' "$url")" = 200
done
check update-command ujust --show update
for d in jorixtest; do
  p "INFO browser $(runuser -u $d -- xdg-settings get default-web-browser 2>&1)"
done

# Open a known Windows installer the way a person does: select it in the file manager, press Enter.
runuser -u jorixtest -- bash -c 'mkdir -p ~/exe; printf MZ > ~/exe/vlc-3.0.21-win64.exe'
u 'dolphin --new-window --select ~/exe/vlc-3.0.21-win64.exe'
wait_for 40 app dolphin; sleep 12
p "KEY 1 ret"; sleep 8
# KDE asks "Would you like to launch this file?" with Cancel selected; move to Launch.
p "KEY 2 left"; sleep 6
p "KEY 3 ret"; sleep 12
shot exe-from-file-manager 1
check exe-opens-helper app 'kdialog.*vlc'
pkill -u jorixtest kdialog; pkill -u jorixtest dolphin
# Other apps may not hand over a .exe at all: KDE blocks that on purpose, and Jorix OS keeps it so.

# A real Windows installer through Proton, then the program it installed.
# GitHub's API allows 60 requests an hour per internet connection, and the apps opened above
# share this one. Block it, so this always proves the second download route in the helper.
p "INFO github-api-left $(curl -s -m 20 -D - -o /dev/null https://api.github.com/rate_limit | grep -i '^x-ratelimit-remaining' | tr -d '\r')"
echo '127.0.0.1 api.github.com' >> /etc/hosts
runuser -u jorixtest -- curl -fsSL -o /home/jorixtest/7z.exe https://www.7-zip.org/a/7z2409-x64.exe
u 'jorix-open-windows --run ~/7z.exe /S; echo $? > ~/proton-exit'
wait_for 900 test -s /home/jorixtest/proton-exit
p "INFO proton-exit $(cat /home/jorixtest/proton-exit 2>&1)"
grep -m3 -iE 'http|rate limit|error|timed out' /home/jorixtest/.local/share/jorix/windows.log 2>&1 | cut -c1-200 | info proton-why
tail -n 6 /home/jorixtest/.local/share/jorix/windows.log 2>&1 | cut -c1-200 | info proton-log
entry=$(ls /home/jorixtest/.local/share/applications/jorix-windows-*.desktop 2>/dev/null | head -1)
p "INFO menu-entry $entry"
check exe-install-adds-menu-entry test -n "$entry"
u "gtk-launch $(basename "$entry")"
check exe-installed-program-opens wait_for 120 app '7zFM.exe'
shot windows-program 15
pkill -u jorixtest -f '7zFM|wineserver|umu'
sed -i '/api.github.com/d' /etc/hosts
ls /home/jorixtest/.local/share/Steam/compatibilitytools.d 2>&1 | info proton-installed

# Android: the set-up button, then a desktop session, then a real app.
u "($(button jorix-android init)) </dev/null > ~/android.log 2>&1; echo done >> ~/android.log"
wait_for 1500 grep -q '^done$' /home/jorixtest/android.log
tail -n 5 /home/jorixtest/android.log | cut -c1-200 | info android-setup
check button-android-setup test -s /var/lib/waydroid/images/vendor.img -a -s /var/lib/waydroid/lxc/waydroid/config
# This VM has no graphics card, so Android must draw in software (Waydroid's documented setting).
# Real PCs do not need this. It is a test setting, not part of Jorix OS.
systemctl stop waydroid-container.service
python3 - <<'PY'
import configparser
p = '/var/lib/waydroid/waydroid.cfg'
c = configparser.ConfigParser(); c.optionxform = str; c.read(p)
if not c.has_section('properties'): c.add_section('properties')
c['properties'].update({'ro.hardware.gralloc': 'default', 'ro.hardware.egl': 'swiftshader'})
c.write(open(p, 'w'))
PY
waydroid upgrade --offline 2>&1 | tail -n 3 | info android-software-drawing
systemctl start waydroid-container.service; sleep 5
u "$(button jorix-android-open)"
booted() { [ "$(waydroid shell getprop sys.boot_completed 2>/dev/null | tr -d '\r\n')" = 1 ]; }
check android-boots wait_for 600 booted
p "INFO android-boot-completed [$(waydroid shell getprop sys.boot_completed 2>&1 | tr -d '\r' | tr '\n' ' ')]"
p "INFO android-network $(waydroid shell ping -c1 -W5 1.1.1.1 2>&1 | grep -o '[0-9]* received')"
runuser -u jorixtest -- env XDG_RUNTIME_DIR=/run/user/1000 waydroid status 2>&1 | info android-status
shot android 20
runuser -u jorixtest -- curl -fsSL -o /home/jorixtest/fdroid.apk https://f-droid.org/F-Droid.apk
u 'waydroid app install ~/fdroid.apk'
has_app() { waydroid shell pm list packages 2>/dev/null | grep -q org.fdroid.fdroid; }
check android-app-installs wait_for 120 has_app
u 'waydroid app launch org.fdroid.fdroid'
fdroid_runs() { waydroid shell pidof org.fdroid.fdroid 2>/dev/null | grep -qE '^[0-9]+'; }
check android-app-opens wait_for 120 fdroid_runs
shot android-app 25
waydroid logcat -d 2>/dev/null | grep -E ' [EF] ' | tail -n 8 | cut -c1-180 | info android-errors
tail -n 4 /var/lib/waydroid/waydroid.log 2>/dev/null | cut -c1-200 | info android-log
