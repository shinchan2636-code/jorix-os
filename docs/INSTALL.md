# Installing Jorix OS

Jorix OS is a test release. It passes automated tests in a virtual machine, but it has not been proven on real computers yet. Try it on a spare PC first.

**Installing erases the disk you choose. Back up your files to another drive before you start.**

## What you need

- A 64-bit Intel or AMD PC that starts in UEFI mode. The tests use 8 GB of memory and an 80 GB disk.
- An empty USB stick of 16 GB or more.
- The internet, for updates and extra apps.

PCs with an Nvidia graphics card are not supported yet: this edition does not include the Nvidia driver.

## 1. Check the download

Put `jorix-os-live.iso` and `jorix-os-live.iso-CHECKSUM` in the same folder. In Windows PowerShell, in that folder, run:

```
Get-FileHash jorix-os-live.iso -Algorithm SHA256
```

The result must match the code in the CHECKSUM file. If it does not, download it again.

## 2. Make the USB stick

Use [Fedora Media Writer](https://fedoraproject.org/workstation/download) or Rufus. In Rufus, choose **DD image** if it asks. This erases the USB stick.

## 3. Try it, then install

1. Start the PC from the USB stick (usually F12, F10 or Esc while it starts).
2. The desktop opens without changing your PC. Check that Wi-Fi, sound and the screen work.
3. Open **Install to Hard Drive** and follow the steps. Check the disk name carefully before you confirm.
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

## Updates and going back

Updates download in the background and apply at the next restart. The previous version is kept: if an update causes trouble, restart and pick the older entry in the boot menu. Your files are not affected.

## What does not work

- Mac apps.
- Some Windows programs, and games whose anti-cheat blocks Linux.
- iPhone apps.

## Help

Report a problem at <https://github.com/shinchan2636-code/jorix-os/issues>.
