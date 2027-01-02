# Jorix OS

A free operating system that aims to run as many kinds of apps as possible in one place.

Jorix OS is designed and developed in Australia by JrComTech. It is built on [Bazzite](https://bazzite.gg) (Universal Blue / Fedora Atomic). It is not affiliated with or endorsed by Bazzite, Universal Blue, Fedora, Microsoft, Google or Apple.

**Status: early development. Not ready for daily use.**

## Jorix Home

![Jorix Home: a wave of lights shows the check-up, two gold lights mark what needs attention](docs/images/jorix-home.png)

**Is this PC ready?** Start from the USB stick and Jorix Home checks the disk, graphics, sound and Wi-Fi before anything is installed or changed.

![From the USB stick, Jorix Home says this PC is ready and lists the parts it supports](docs/images/jorix-home-usb.jpg)

Jorix Home opens at the first login. It checks the PC and says in plain words what needs attention: backup, updates, drive health, free space, the right graphics version, firewall, firmware, Secure Boot, encryption and battery. Each thing that can be fixed has a button that starts the fix. Nothing it reads leaves the PC.

Type the name of any Windows program and it says whether there is a Linux version, a browser version, or no way to run it. Type "no sound" or "my wifi is not working" and it finds the cause.

**Bring your files from Windows.** Connect the Windows drive and Jorix Home copies documents, pictures and bookmarks. The drive is not changed and nothing on the PC is overwritten.

## What runs on it

| App type | How | Status |
|---|---|---|
| Linux apps | Native, Flatpak app store | Included from the base |
| Windows games | Steam + Proton, Lutris | Included from the base |
| Android apps | Waydroid | Included, experimental. Set up from Jorix Home |
| Windows business apps | WinBoat (your own Windows licence) | Included, beta |
| Other Windows programs (`.exe`, `.msi`) | Jorix helper with Proton | Works for many programs, not all |
| Mac apps | Darling | Experimental, planned |
| iPhone apps | Not possible | Won't do |

Jorix OS comes in two versions:

| Your graphics | Version |
| --- | --- |
| AMD or Intel | Standard (`jorix-os`) |
| Nvidia GTX 16 series, or any RTX | Nvidia (`jorix-os-nvidia-open`) |
| Nvidia GTX 10 series or older | Not supported. The standard version may start, but expect slow graphics |

The Nvidia version is new. It passes the tests in a virtual machine, but it has not been tried on a PC with a real Nvidia card yet.

Jorix OS does not include Windows or macOS. No operating system can promise that every app works.

## Project documents

- [Install guide](docs/INSTALL.md)
- [Test list for a real PC](docs/PC-TEST.md)
- [Report how it runs on your PC](https://github.com/shinchan2636-code/jorix-os/issues/new?template=pc-report.yml)
- [Coming from Windows](docs/FROM-WINDOWS.md)
- [Project plan (MoSCoW)](docs/PROJECT-PLAN.md)
- [Checklist](docs/CHECKLIST.md)
- [Change log](docs/CHANGELOG.md)
- [Upstream template guide](docs/UPSTREAM-TEMPLATE-README.md)

## Building

GitHub Actions builds the image on every push to `main` and once a day. The installer ISO is built by running the **Build live ISO** workflow by hand, then checked with **Test install from ISO**.

## Licence

The files in this repository are Apache 2.0, the same as the Universal Blue image template they started from.

Jorix OS is put together from other people's work, each under its own licence:

- [Bazzite](https://github.com/ublue-os/bazzite) and [Universal Blue](https://universal-blue.org) (Apache 2.0): the base system and the live installer (`installer/LICENSE-bazzite`)
- [Fedora Linux](https://fedoraproject.org): the packages, each under its own licence, listed on an installed system in `/usr/share/licenses`
- [WinBoat](https://github.com/TibixDev/winboat) (MIT), [Waydroid](https://github.com/waydroid/waydroid) (GPL 3.0)

Fedora, Bazzite, Windows, Android and other names belong to their owners. Steam and some drivers are not open source.
