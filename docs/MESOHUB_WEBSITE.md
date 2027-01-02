# MesoHub 0.2.0 · package portal

The registry is public. The Pages target is `https://mesobasic.github.io/MesoHub/`. Check the latest **Publish MesoHub** deployment before announcing it. Until then use the local preview.

## Run on your computer

From a clean checkout with Python 3.11 or later, install the same JSON Schema validator used by the registry. Use a virtual environment if preferred.

```sh
python -m pip install "jsonschema>=4.10,<5"
python tests/check.py
python tests/test_site.py
python scripts/build_site.py
python scripts/preview.py
```

Open [the loopback preview](http://127.0.0.1:8000/MesoHub/). Windows users can run `preview-site.cmd`. Stop with Ctrl+C. The preview binds to loopback and serves the project prefix, root assets and custom 404 response. Opening HTML via file URLs breaks the project prefix, fetch and clipboard behavior.

The generator writes a fresh `_preview/MesoHub/`. The preview directory belongs to the generator. Keep source edits in website/. No compiler, archive download, GitHub login or server is needed to generate the site.

## Explore

Search accepts several words and checks package names, descriptions, publisher logins, capabilities, categories, namespaces, field names and public symbols. All words must match. Select a stable compiler version as three integers. Only varying facets have dropdowns. Sorting uses name, text relevance, selected release registration date or newest registration across a package. The registry has no edit timestamps or popularity data.

By default each package appears once. Search and filters also expose older releases. A package overview prefers an active stable version and published status, then SemVer precedence with a deterministic text tie-break. Check the exact page before using a historical declaration. Availability and target compatibility still depend on the project’s resolver.

Without JavaScript, the index and all version links remain readable. The browser’s Find command works on the displayed cards. All code and installation text is selectable. Highlighting is a lightweight lexical aid.

[Architecture](MESOHUB_SITE_ARCHITECTURE.md) · [Maintenance](MESOHUB_MAINTAINER_GUIDE.md) · [Deployment](MESOHUB_DEPLOYMENT.md) · [Security](MESOHUB_WEBSITE_SECURITY.md) · [Editor links](MESOHUB_API_LINKS.md) · [Measurements](MESOHUB_WEBSITE_BENCHMARKS.md)
