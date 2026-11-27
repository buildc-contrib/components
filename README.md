# Community components for buildc

This repository is the community component library. The components sit at the
repository root, and `repo.kdl` declares `library { components }`.

The core library is `buildc-org/library`. This repository declares it as a
remote library. A consumer declares both libraries and names the components it
uses.

The groups are:

- `app/` — the browsers and VSCodium.
- `flatpak/app/` — the Flatpak applications.
- `desktop/` — the desktop extras.
- `base-image/ublue/` — the Universal Blue bases.
- `boot/` — os-prober and the CachyOS Plymouth child.
- `container-environment/` — Docker, Buildx and the Podman extras.
- `dev/`, `cli/extra/` — the developer tools and the extra CLI tools.
- `backup/` — Borg, Restic and Rclone.
- `network/` — the network services, Tailscale and NetBird.
- `hardware/`, `hardening/`, `firmware/` — the hardware support, hardening
  configuration and non-free firmware.
- `media-codecs/` — the media codec sources.
- `kernel/cachyos/` — the CachyOS kernel.
- `system/menu/`, `updates/auto-updates/`, `workstation/debloat/`,
  `attestation/`, `virt/` — the remaining features.

`CONTRIBUTING.md` holds the acceptance criteria.
