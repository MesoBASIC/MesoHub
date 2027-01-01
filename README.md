# MesoHub

**Community packages for Meso BASIC on the Commodore 64**

Browse the [catalog](registry/index.json), inspect library signatures and install reviewed releases from your development computer. Your C64 stays offline.

## First install

Open a terminal in your project with MesoPack 0.2.0 on the path. Use `mesopack init` once for a new project.

```text
mesopack repo add mesohub
mesopack search sprite
mesopack help SpriteManager.MoveSprite --repo mesohub
mesopack install sprite-manager
mesopack verify
```

No GitHub account is needed to read the registry or install a package. The package name selects the distribution. Use `IMPORT SpriteManager` in the program. Commit mesoproject.toml and meso.lock to reproduce the build.

[Getting started](docs/start.md) · [Submit a package](CONTRIBUTING.md) · [Registry format](docs/registry.md) · [Security](SECURITY.md) · [Maintainer guide](docs/maintenance.md)

A successful automated check establishes specific facts about structure and bytes. Review code and hardware requirements before use. Host extensions require separate, explicit trust.
