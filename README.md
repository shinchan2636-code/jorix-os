# Jorix OS

A free operating system that aims to run as many kinds of apps as possible in one place.

Jorix OS is built on [Bazzite](https://bazzite.gg) (Universal Blue / Fedora Atomic). It is not affiliated with or endorsed by Bazzite, Universal Blue, Fedora, Microsoft, Google or Apple.

**Status: early development. Not ready for daily use.**

## What runs on it

| App type | How | Status |
|---|---|---|
| Linux apps | Native, Flatpak app store | Included from the base |
| Windows games | Steam + Proton, Lutris | Included from the base |
| Android apps | Waydroid | Included, experimental. Set up from Jorix Welcome |
| Windows business apps | WinBoat (your own Windows licence) | Included, beta |
| Other Windows programs (`.exe`, `.msi`) | Jorix helper with Proton | Works for many programs, not all |
| Mac apps | Darling | Experimental, planned |
| iPhone apps | Not possible | Won't do |

PCs with an Nvidia graphics card currently run on the basic open driver, which is slow for games. An Nvidia edition is planned.

Jorix OS does not include Windows or macOS. No operating system can promise that every app works.

## Project documents

- [Install guide](docs/INSTALL.md)
- [Project plan (MoSCoW)](docs/PROJECT-PLAN.md)
- [Checklist](docs/CHECKLIST.md)
- [Change log](docs/CHANGELOG.md)
- [Upstream template guide](docs/UPSTREAM-TEMPLATE-README.md)

## Building

GitHub Actions builds the image on every push to `main` and once a day. The installer ISO is built by running the **Build live ISO** workflow by hand, then checked with **Test install from ISO**.

## Licence

Apache 2.0, the same as the Universal Blue image template this repository started from.
