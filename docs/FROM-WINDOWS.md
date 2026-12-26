# Coming from Windows

A short guide for your first week on Jorix OS. Jorix OS is a test release: this guide says plainly what has been tried and what has not.

## Where things are

| On Windows | On Jorix OS |
| --- | --- |
| Start menu | The Jorix logo, bottom left |
| File Explorer | Files (Dolphin) |
| Settings | System Settings |
| Microsoft Store | The software store (Bazaar) |
| Windows Update | Automatic. Updates apply at the next restart |
| Task Manager | System Monitor |
| Documents, Downloads, Pictures | The same folders, in your Home folder |

**Jorix Home** opens at first login. You can open it again from the menu. It checks the PC, tells you what needs attention, and has buttons for everything in this guide. To find out whether a program you used on Windows works here, open Jorix Home and type its name.

## Moving your files

1. Connect the drive from your Windows PC. An external drive you copied your folders to also works.
2. Open **Jorix Home** and choose **Find my files**. Choose the folders and press **Copy**.

Jorix OS copies documents, pictures, desktop, music, videos and downloads, and saves your Chrome, Edge or Brave bookmarks as a file you can import. The Windows drive is not changed. If a file with the same name is already on this PC, both are kept. If copying stops halfway, run it again: it copies only what is missing.

Good to know:

- Jorix OS reads drives formatted by Windows (NTFS and exFAT).
- If the drive is locked with BitLocker, turn BitLocker off for that drive in Windows first.
- Shut Windows down fully before you unplug the drive (hold Shift while you choose Shut down). Otherwise the drive may open read-only.
- OneDrive files that were only online are not on the drive. Jorix Home lists the files it could not read.
- Saved passwords stay locked to Windows. Export them from the browser on Windows.
- Installing Jorix OS erases the PC's disk. Copy your files off **before** you install.

## Back up your files

Open **Jorix Home** and choose **Set up backup**. It installs Pika Backup. Pick an external drive and how often to back up.

Jorix OS keeps the previous version of the system, so you can go back after a bad update. That does not bring back your own files. Only a backup does.

## OneDrive and other cloud storage

There is no OneDrive app from Microsoft for Linux. Use it in the browser at <https://onedrive.live.com>. To give it its own icon, use **Jorix Home > Turn a website into an app**.

Google Drive, Dropbox and iCloud also work in the browser. File syncing apps for these have not been tested on Jorix OS yet.

## Microsoft Office

Desktop Microsoft Office does not install on Jorix OS. You have three options:

- **Microsoft 365 on the web** (Word, Excel, PowerPoint, Outlook, Teams) in the browser, with your normal Microsoft account. Make each one an app with **Turn a website into an app**.
- **LibreOffice**, free from the software store. It opens and saves Word, Excel and PowerPoint files. Complex layouts and macros can look or behave differently, so check important documents.
- **WinBoat** runs a real Windows inside Jorix OS for programs that need it. It needs your own Windows licence. It has not been tested with Office yet.

## Email

Use your mail in the browser, or install **Thunderbird** from the software store.

## Printers and scanners

Open **System Settings > Printers**. Most recent network and USB printers are found without installing a driver. This has not been tested on real printers yet, so please report what you find.

## Windows programs and games

- Double-click a `.exe` or `.msi` file. Jorix OS suggests the Linux or web version if there is one, or tries to run it.
- Most Windows games on Steam work. Games whose anti-cheat blocks Linux do not.
- Some Windows programs will not run. Check the program you depend on before you move for good.

## When something stops working

Open **Jorix Home** and choose **Fix**. It looks for the cause of sound, internet, Bluetooth and printer faults, fixes what it can and tells you what it found. You can also close a frozen program, go back to the version before the last update, or save a report for the person who helps you.

## What does not work

- Mac and iPhone apps.
- Nvidia cards older than the GTX 16 series. Newer ones need the Nvidia version of Jorix OS: see the [install guide](INSTALL.md).
- Programs that need special Windows drivers (some scanners, dongles and banking tools).

## Help

Report a problem or ask a question at <https://github.com/shinchan2636-code/jorix-os/issues>.
