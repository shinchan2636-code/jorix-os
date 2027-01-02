# Installing Jorix OS

Jorix OS is a test release. It passes automated tests in a virtual machine, but it has not been proven on real computers yet. Try it on a spare PC first.

**Installing erases the disk you choose. Back up your files to another drive before you start.**

## What you need

- A 64-bit Intel or AMD PC that starts in UEFI mode. The tests use 8 GB of memory and an 80 GB disk.
- An empty USB stick of 16 GB or more.
- The internet, for updates and extra apps.

Jorix OS comes in two versions:

| Your graphics | Version |
| --- | --- |
| AMD or Intel | Standard (`jorix-os`) |
| Nvidia GTX 16 series, or any RTX | Nvidia (`jorix-os-nvidia-open`) |
| Nvidia GTX 10 series or older | Not supported. The standard version may start, but expect slow graphics |

The Nvidia version is new. It passes the tests in a virtual machine, but it has not been tried on a PC with a real Nvidia card yet.

Installed the standard version on a PC with one of the Nvidia cards above? You do not need to reinstall. Open Konsole, run this, then restart:

```
sudo bootc switch ghcr.io/shinchan2636-code/jorix-os-nvidia-open:latest
```

## 1. Check the download

Put `jorix-os-live.iso` and `jorix-os-live.iso-CHECKSUM` in the same folder. The Nvidia files are called `jorix-os-nvidia-open-live.iso` and so on: use that name in the steps below. In Windows PowerShell, in that folder, run:

```
Get-FileHash jorix-os-live.iso -Algorithm SHA256
```

The result must match the code in the CHECKSUM file. If it does not, download it again.

## 2. Make the USB stick

Use [Fedora Media Writer](https://fedoraproject.org/workstation/download) or Rufus. In Rufus, choose **DD image** if it asks. This erases the USB stick.

## 3. Try it, then install

1. Start the PC from the USB stick (usually F12, F10 or Esc while it starts).
2. The desktop opens without changing your PC. **Jorix Home** opens and checks whether this PC is ready: the disk, graphics, sound, Wi-Fi and memory. Fix anything it lists before you install. Then connect to your Wi-Fi and play a sound to be sure.
3. Press **Install** in Jorix Home, or open **Install to Hard Drive**, and follow the steps. On the first screen, check that the language is **English (Australia)**, or choose it. Check the disk name carefully before you confirm.
   - On a laptop, tick **Encrypt my data** and choose a passphrase. You type it at every start. If you forget it, the files cannot be recovered.
4. In the automated tests the copy took from about 15 minutes to over 30 minutes. It can look still during that time.
5. Restart and remove the USB stick.

## 4. The blue screen (Secure Boot)

Most Windows PCs have Secure Boot on. The installer shows these steps before you restart. The first start then shows a blue screen called **Perform MOK management**. It appears once.

1. Choose **Enroll MOK**. Do not choose **Continue boot**.
2. Choose **Continue**, then **Yes**.
3. Type `universalblue` and press Enter. Nothing shows while you type.
4. Choose **Reboot**.

**If you chose Continue boot by mistake,** Jorix OS stops with "bad shim signature". Nothing is lost. Start from the USB stick again, open the terminal (Konsole) and run:

```
sudo mokutil --import /usr/share/ublue-os/sb_pubkey.der
```

Type `universalblue` twice when it asks for a password, restart without the USB stick, and follow the steps above.

**Secure Boot is off and you want it on?** Do this in order, or Jorix OS will not start until you turn it off again.

1. In Jorix OS, open Konsole, run the command above, and type `universalblue` twice when it asks for a password.
2. Restart. On the blue screen, follow steps 1 to 4 above.
3. Restart again and press the key that opens the PC's setup screen (usually Del, F2 or F10). Turn **Secure Boot** on, save and restart.
4. Open **Jorix Home**. It should say "Secure Boot is on".

## Updates and going back

Updates download in the background and apply at the next restart. The previous version is kept: if an update causes trouble, restart and pick the older entry in the boot menu. Your files are not affected.

## What does not work

- Mac apps.
- Some Windows programs, and games whose anti-cheat blocks Linux.
- iPhone apps.

## Help

Tell us how it went, good or bad: [report how Jorix OS runs on your PC](https://github.com/shinchan2636-code/jorix-os/issues/new?template=pc-report.yml). For a fault, open **Jorix Home**, choose **Fix**, then **Make a report**, and attach the file.
