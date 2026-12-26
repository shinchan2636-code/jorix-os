# The real command behind the buttons for apps, Windows programs and Android. Takes most of an hour.
# Needs apps-lib.sh in front.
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
