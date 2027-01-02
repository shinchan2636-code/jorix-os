# Jorix OS: change log

## 24 December 2026

- Project started. Name: Jorix OS. Purpose: free public release.
- Chose a custom Linux OS on the Bazzite base, built with the Universal Blue image template (template commit `43906e4`, 15 December 2026).
- `image-template.env`: image name `jorix-os`, organisation `shinchan2636-code`, new description and keywords.
- `disk_config/*.toml`: installer now switches to `ghcr.io/shinchan2636-code/jorix-os:latest`.
- `build_files/build.sh`: removed the template's example package (tmux) and example service; added the Jorix OS display name with a self-check that fails the build if it does not apply.
- `README.md`: replaced with the Jorix OS readme. The template's guide is kept at `docs/UPSTREAM-TEMPLATE-README.md`.
- Added `docs/PROJECT-PLAN.md`, `docs/CHECKLIST.md`, `docs/CHANGELOG.md`.

- Public repository `shinchan2636-code/jorix-os` created from the template through GitHub in Chrome.
- Changes pushed on branch `jorix-phase-1` with a pull request, so the image build is tested before anything is published.

- Pull request #2 build passed (run 51455004020): image built, branding self-check and `bootc container lint` passed. Publish and signing steps are skipped on pull requests.

- Pull request #2 merged. Published build passed (run 51459513951): image built, pushed to GHCR and signed keyless.

- First ISO build failed (run 51461103302). Two root causes, both from the template: the workflow asks for `disk_config/iso.toml`, which did not exist (only `iso-kde.toml` / `iso-gnome.toml`); and bootc-image-builder fails on `ubuntu-26.04` runners with `mount: /run/osbuild/containers/storage: permission denied`.
- Fix: renamed `iso-kde.toml` to `iso.toml` (Bazzite is KDE) and pinned the disk workflow to `ubuntu-24.04` runners.

- Second ISO build failed (run 51461972236) with `requested repository not found: for distribution "bazzite-45"`. Root cause: upstream bug osbuild/image-builder#2866; bootc-image-builder cannot build an Anaconda ISO for any Bazzite-based image.
- Fix: added `installer/` (vendored from ublue-os/titanoboa `examples/bazzite`, commit cb43b4b, pointed at the Jorix OS image) and `.github/workflows/build-iso.yml`, which builds a live ISO with Titanoboa, the tool Bazzite uses for its own ISOs. Removed the dead `anaconda-iso` leg from `build-disk.yml`.
- Known gap: installed systems track the image as unverified (`ostree-unverified-registry`) until a signature policy for the keyless-signed image is shipped. The live installer still shows Bazzite artwork and wording.
- Confirmed in the browser: the `jorix-os` package on GHCR is Public and carries a `.sig` signature tag.

- Live ISO build failed once (run 51463978473): `cp: cannot stat '/root/packages/installer/branding/*'`. Root cause: I had widened a pattern so the installer copied Bazzite artwork, but Bazzite no longer ships that folder. Fix: restored the original pattern, so no Bazzite artwork is copied (wanted anyway).
- qcow2 disk image built successfully (run 51461972236) after the `ubuntu-24.04` pin.

- Live ISO build failed again (run 51465380094): the Titanoboa example is out of date against current Bazzite (it disables services that no longer exist). Changed approach instead of patching line by line: `installer/` is now Bazzite's own maintained installer (ublue-os/bazzite `installer/`, commit 7f9bea0), with the image taken from a build argument and the ISO label renamed.

- Live ISO built (run 51466533604): artifact `jorix-os-live-iso`, 8.07 GB, kept for 7 days.

- Added `.github/workflows/test-iso.yml`: boots the live ISO in a QEMU/KVM virtual machine on GitHub and saves a screenshot every minute. Reason: the owner's PC runs Windows 10 Home with no virtual machine software installed.

- Boot test passed (run 51527399120): the ISO boots under UEFI to the KDE live desktop with the "Install to Hard Drive" icon. First two test runs failed on my own script (relative screenshot path under a QEMU running in the background), then fixed.
- Finding: the live desktop opens "Bazzite Portal" and shows Bazzite announcements. Branding work (phase 3) must cover the portal, announcements and the installer.
- ISO downloaded to `B:\JorixOS\iso\jorix-os-live.iso` (8,069,836,800 bytes); SHA-256 verified against the build.

- Owner approved a new order of work and working rules (see `docs/PROJECT-PLAN.md`) and supplied the Jorix OS logo and colour palette.
- Backup before stage work: branch `backup/baseline-phase2` (main as of this point).
- Stage 1 (stability): added `tests/installed-system-test.sh` and `.github/workflows/test-installed.yml`. They boot an installed disk image in QEMU/KVM and check the OS name, services, network, installed tools, a real update, and rollback.

- Stage 1 result (run 51544357474, on the image from before branding): PASS for OS name, graphical target, display manager, network, podman/flatpak/distrobox/steam/waydroid/lutris present, update downloaded and staged, booted into the update, previous version kept, rollback queued. No failed services. The first run lost its output because a login prompt took over the serial port; fixed in the test, not in the OS.
- Backup before branding: branch `backup/before-branding`.
- Stage 2 (branding): `branding/make_assets.py` crops the owner's brand board into the logo mark, app icon and J tile, and draws a 4K wallpaper in the brand colours. Applied: start menu and distributor icons, About page (name, logo, tagline), default wallpaper, boot splash watermark file, accent colour `#0077FF`, default hostname `jorix`, support links, bootloader entry name. Bazzite's portal and announcement pop-ups no longer auto-start (both apps remain installed).
- Branding limits: logos are cropped from a 1536x1024 raster, so they are soft above about 256 px. The login screen is not themed. The boot splash file is replaced but the installed system's initramfs is not regenerated, to avoid touching a working boot path. The Bazzite Portal app and `ujust` texts still say Bazzite.

- Stage 2 merged (pull request #16) and rebuilt: image (run 51547098265), disk image (run 51548706383), live ISO (run 51548703228, SHA-256 `f44ef175d9055607dfc72208fbc97b577a0108e5ae68bab81729821cdbeec5ba`).
- Stage 2 verified: installed-system test on the branded image passed (run 51551994568; login prompt now reads `jorix login:`; update step skipped because the image was already the newest). ISO boot test passed (run 51553642710): screenshots show the Jorix wallpaper on the desktop and lock screen, the J start-menu icon, and no Bazzite Portal pop-up.
- The blank screen seen at minute 8 of the first boot test was the screen locker, confirmed by the lock-screen screenshot in this run.
- Found in that run: the live session's welcome dialog still said "Welcome to the Live ISO for Bazzite" / "Install Bazzite". Wording changed to Jorix OS in `installer/system_files`. Not yet verified; takes effect at the next ISO build.

- Competitor review done and recorded in `docs/PROJECT-PLAN.md` (MoSCoW). Owner agreed to move the welcome tour and Windows-installer helper to straight after the Android stage.
- Stage 3 started: the installed-system test can now also try Android (Waydroid) initialisation in the virtual machine, to learn what works before designing the first-boot setup.

- Android probe: three runs failed with `waydroid init` exiting 1 and no output. Root cause found with SELinux audit records: the test started Waydroid from a plain service (`initrc_t`), which moved it into the confined `waydroid_t` domain where it could not even write its log. That is a fault in the test method, not evidence about the OS. The test now runs in the administrator-shell context.

- Android probe passed (run 51576214290): `waydroid init` with Bazzite's image sources downloaded LineageOS 20 (2.3 GB on disk), the container service is active, and `waydroid status` reports the session as stopped, which is expected with nobody logged in. Not yet proven: starting an Android session on a desktop, installing an app, graphics speed.

- Jorix Welcome v1 added. It reuses the Bazzite portal program (yafti) with Jorix screens: Welcome, Android apps (set up, extras, graphics card, reset, open), Windows apps and games (Steam, Lutris, web apps), More tools (update, advanced tools). It opens on first login and has its own 'Launch at startup' switch. The Bazzite Portal itself is untouched and reachable from Advanced tools.
- Found during this work: the Web Apps tool (`webapp-manager`) is already in the image, so that competitor feature only needed a button.

- Jorix Welcome v1 merged (pull request #24) and tested. Installed-system test passed (run 51586987015): files and first-login entry present. ISO boot test (run 51587256263): the window opens with the Jorix screens.
- Found in that screenshot and fixed: the title bar still said "Bazzite Portal"; the build check meant to catch this could never fail the build (`! grep` is ignored by `set -e`), so it is now an explicit test; Jorix Welcome no longer opens in the live session, where Steam and Waydroid are removed; the Android wording now says experimental, because only the setup is proven. Verify at the next ISO build.

- Jorix Welcome fixes merged (pull request #25) and verified. The installed-system test now creates a throwaway user, logs in and takes a screenshot (run 51594104965): the desktop loads and Jorix Welcome opens with the right title. ISO boot test (run 51595707174): the live dialog says "Welcome to the Live ISO for Jorix OS" / "Install Jorix OS" and Jorix Welcome stays closed there.
- Current ISO: run 51591994866, SHA-256 `be4e53812c66545ebeceb26a1f0ff980ba02f6b2196ebeed750252bcc7042a5d`. Not yet copied to B:.
- Backup before Jorix Welcome: branch `backup/before-welcome`.

- Update safety gate added. Before this, the daily build published straight to `latest`, which installed PCs follow, and tests were started by hand. Now builds publish to `testing` only; `release.yml` verifies the signature, installs the current `latest` in a virtual machine, updates it to the new build, checks health and first login, rolls back, confirms the old version boots, and only then moves `latest`. If any step fails, `latest` does not move.
- Correction: keyless signing (chosen on 24 December) cannot be enforced on installed PCs, because the policy file cannot match a GitHub workflow identity. The gate verifies it on GitHub, but PCs need a key-based signature. Owner must create the key.
- Backup before this change: branch `backup/before-update-gate`.

## 25 December 2026

- Windows helper (`jorix-open-windows`), WinBoat 0.9.2, podman-compose and Office-compatible fonts (Carlito, Caladea) added and released through the gate.
- Apps test added (`tests/apps-test.sh`). Final result, run 51622866581: all checks passed. Earlier runs exposed faults in the test itself (apps closed too early, matching its own command line, screen lock, full disk), which were fixed.
- KDE deliberately stops other apps from handing over `.exe` files; opening them from the file manager works. This protection was left on.
- The first gate run after the helper was blocked by a mistake in the test (new features were required after rolling back to the old version). `latest` did not move. Fixed.
- Install-from-ISO test added (`test-install.yml`), and the installer now has the Jorix OS name, logo and colours.
- Enforced update signatures prepared: they switch on when the owner's public key is in the repository.
- Name check: no exact "Jorix" software trademark found in a web search; a US application for JORIXXY in class 9 is pending. Not a legal search.
- Known limit: the base image has no Nvidia driver. PCs with an Nvidia card use the basic open driver until there is an Nvidia edition.

### Not done yet
- Package visibility on GHCR not confirmed as public.
- Install to disk not tested; only the live boot is proven.
- Signing changed to keyless (Sigstore, using the workflow's GitHub identity), so no private key or repository secret is needed. Not proven until the first published build passes.
- Nothing has been published or booted yet.

## 25 December 2026

- Install-from-ISO test works from start to finish (run 51694825063): installs to a blank disk, removes the ISO, boots, logs in, updates from the live server, rolls back.
- Correction: an earlier install result was reported as a pass by mistake. The installer had quit and the disk was empty. The test now also checks the disk itself.
- Causes fixed along the way, all in the test: the live installer only accepts the disk after a person opens that section; its launcher does not close by itself in text mode; a text-mode install turns the desktop off; slow machines need more than 30 minutes.
- The PC's boot menu entry and the boot repair tool now say Jorix OS instead of Bazzite.
- Installed PCs can require updates signed with a Jorix OS key. It switches on when the owner's public key is added. Correction: the first signing method (keyless) cannot be checked by installed PCs.
- Security review by hand. Found and fixed: the installer downloaded the Secure Boot certificate without checking it.
- Added `docs/INSTALL.md`.
- Final ISO of the day: run 51700896630. It passed the whole install test (run 51703289001) and is saved in `B:\JorixOS\iso\2026-12-25`.
- Boot splash: starts after the first showed Bazzite's logo, because their ready-made startup image carries it. Fixed in #35, released after the gate passed (run 51712749426), and confirmed on an installed disk (run 51717246603).
- Serious fault found and fixed (#37): in Advanced tools, "Move to the stable update track" would have replaced Jorix OS with Bazzite and restarted without asking. Those buttons, and links to Bazzite's own support chat, are removed. `brh rebase` now stays on Jorix OS.
- Graphical installer tested with a mouse and keyboard from start to finish (run 51728112242).
- Secure Boot tested for the first time. It works, but the first start shows a blue screen where the option already selected leaves the PC unable to start, and the installer's explanation never appeared. The USB desktop now shows the steps, and the install guide has them with a way to recover (#38).
- Final ISO: run 51758795791, tested in run 51761349905 with Secure Boot on, saved in `B:\JorixOS\iso\2026-12-25-final`.

## 26 December 2026

- Disk encryption tested from the graphical installer through update and rollback (run 51816586078).
- The ISO is now built and installed in a virtual machine every week, with Secure Boot on. GitHub emails the owner if it fails.
- Jorix Welcome: new "Back up your files" button (installs Pika Backup) and a "Coming from Windows?" guide.
- Mistake: while trying to protect the `main` branch, a test push went through because the protection had not been saved. It added one empty commit ("protection probe") to `main`. It changes nothing and built nothing.
- The weekly chain was run once by hand and passed (run 51862034803).
- Fault found by the button test: the first Windows program failed twice because Proton could not be downloaded, and the helper wrongly blamed the program. The download asks GitHub's API, which allows 60 requests an hour per internet connection; that is the likely cause but it was not proven. The helper now downloads Proton directly when that happens, checks its checksum, and runs again. The test blocks the API to prove this route every time (run 51874999823).
- "Back up your files" tested: Pika Backup installs and opens (run 51874999823).
- New Nvidia version, `jorix-os-nvidia-open`, for GTX 16 series and RTX cards. Built daily with its own release gate, so a driver problem cannot hold back the standard version (#43, run 51882809018).
- Fault fixed: the live USB should warn when a PC's Nvidia card needs another version, but it looked for Bazzite's image name and so never ran. It now names the right version, or says the card is not supported.
- Fault fixed: for VS Code, the software store suggested moving to "Bazzite DX", which would have replaced Jorix OS. Removed.
- Bazzite's wording in the terminal greeting, `ujust` messages and store notes is now Jorix OS, and help links no longer go to Bazzite's volunteers.
- Installers of the day, both tested with Secure Boot on: standard run 51888213465, Nvidia run 51892211907. Saved in `B:\JorixOS\iso\2026-12-26`.
- The first Nvidia installer build failed on a driver swap Bazzite does for its live USB. Both our USBs now run the same standard live desktop, and only the system they install differs.
- New test, `tests/signing-test.sh`: proves the signing rule on an installed system before it is switched on for everyone, because a mistake there could stop every PC from updating (run 51916666314).
- `main` is now protected on GitHub.
- `create-signing-key.ps1` had a fault: Windows PowerShell cannot pass an empty password, so it would have asked for one and the updates would then have failed to sign. Fixed, and tested on Windows with a throwaway key (run 51919024867). Nobody had run the faulty version.
- New test, `tests/everyday-test.sh`, for promises in the guides that were never tested: automatic updates, security settings, Windows drives, printing and sound. All passed (run 51922945060).
- New app, Jorix Home, replaces Jorix Welcome (#49). It is our own design in the brand's colours, no longer a renamed Bazzite window. It checks backup, updates, drive health, free space, graphics version, firewall, firmware, Secure Boot, encryption and battery, says in plain words what needs attention, and has a button to start the fix. Code: `/usr/libexec/jorix-welcome.py`, `/usr/libexec/jorix_checks.py`. Actions stay in `/usr/share/jorix/welcome.yml`.
- Jorix Home search: type the name of a Windows program and it says whether there is a Linux version, a browser version, or no way to run it. It also searches the store.
- After the first login Jorix Home stays closed. It only sends a warning if a drive is failing or space runs out.
- Fault made and fixed: installing an app from the new search added a second app source for that user, and the backup button then failed (run 51944756040). All installs now use one source for the whole PC (#51).
- Steam no longer opens by itself at login. Bazzite does that for gamers. It is still on the taskbar.
- Backup of the old welcome window: commit `173b2a7`.
- Taskbar for new users starts with Jorix Home instead of Bazzite's portal.
- The taskbar change needed a second fix: Bazzite keeps its list twice, and the first login uses the other copy. The screenshot showed it, not the text checks (#54, run 51963855198).
- Installers of 27 December, both installed with the mouse and Secure Boot on, first login shows Jorix Home: standard run 51968323858, Nvidia run 51968347756. Saved in `B:\JorixOS\iso\2026-12-27`.
- Jorix Home copies a person's files and bookmarks from a Windows drive (`/usr/libexec/jorix_files.py`). The drive is opened read-only, nothing is overwritten, and a second run copies only what is missing. Tested with a real NTFS drive: its contents were identical before and after (run 52001422300).
- New Fix tab (`/usr/libexec/jorix_fix.py`): finds the cause of sound, internet, Bluetooth and printer faults. Also closes a frozen program, restarts the taskbar, goes back a version and saves a report with names and addresses removed.
- Search in Jorix Home understands problems, such as "no sound".
- Phone linking (KDE Connect) has a button.
- Bazzite's "Unsupported filesystem" warning for Windows drives is replaced. Jorix OS offers once per drive to copy the files (`/usr/libexec/jorix-drive-watch`).
- The release gate now also tests Jorix Home, copying files and the fixes. The first time it ran, it held back a version (run 52001422300: the test PC had no sound card).
- Security review by hand of the new code, 27 December, four fixes: files copied from Windows are no longer marked as programs, app names from the store are quoted before use, the report opens when a folder name has an apostrophe, and links posing as OneDrive folders on a drive are ignored.
- Final installers of 27 December, with files from Windows and the Fix tab, both installed with Secure Boot on: standard run 52029938827, Nvidia run 52029966553. Saved in `B:\JorixOS\iso\2026-12-27-final`.

## 2 January 2027

- The week in between: both versions rebuilt, tested and released themselves every night. One Nvidia release stopped on 30 December (run 52815381692). All its tests had passed, but the release step read the version back before the registry had caught up. It now waits up to two minutes and says what it saw.
- The install guide now has the steps for turning Secure Boot on. Jorix Home already pointed there, but they were missing.
- New: `docs/PC-TEST.md`, a one-hour test for a real PC, and a form on GitHub for people to report how Jorix OS runs on theirs.
- From the USB stick, Jorix Home now answers "is this PC ready for Jorix OS?" before anything is installed: disk, UEFI, graphics, sound, Wi-Fi, network port, Bluetooth, memory, and a warning when the PC has a Windows drive. It names each part and says when Jorix OS has no driver for it. Code: `ready()` in `/usr/libexec/jorix_checks.py`.
- On an installed PC the check-up now also reports a part without a driver, and graphics that run without acceleration.
- Fault found and fixed before anyone met it: from the USB stick, opening a Windows drive would have offered to copy its files into memory. The offer is now off there.
- Installers of 2 January 2027 with the readiness check: standard run 53288369358, Nvidia run 53288724586. Saved in `B:\JorixOS\iso\2027-01-02`.

## 3 January 2027

- Jorix OS now says where it comes from: "designed and developed in Australia by JrComTech", on the project page and in Jorix Home under More. The words "Australian Made" and "Made in Australia" are not used, because Australian Consumer Law has a test for those and Jorix OS is built on Fedora and Bazzite from overseas. The green and gold kangaroo logo is not used either: it needs a licence from Australian Made Campaign Ltd.
- Australian English is now the default language of the system (`/etc/locale.conf`): dates as day/month/year, A4 paper, dollars. Our own screens and guides were checked word by word and already used Australian spelling. New test `tests/test_australian_english.py` stops American spelling from coming back. The desktop's own menus come from KDE and Fedora and keep their wording.
