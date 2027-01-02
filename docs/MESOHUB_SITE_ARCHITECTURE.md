# Registry to website

1. `scripts/catalog.py` reads a bounded registry v1 snapshot, rejects duplicate keys, validates it with the existing validator and adds presentation limits. Only accepted rows in the input are eligible. No publisher-supplied template, script, archive or asset is imported.
2. Group exact rows by package identity and numeric publisher ID. The version page uses only the selected row’s declarations. The overview has its own alias. For dependencies show the recorded constraint and snapshot candidates. A unique active match exposes its target and transitive edges. Multiple candidates stop expansion. Repeated names, depth and work limits bound traversal. The project lock remains authoritative.
3. `scripts/reference.py` renders schema 1 declarations, parameter and field tables, offsets, same-release type links, tags, examples, locations and asset descriptors. It never infers prose. File paths are text. Release notes and archive examples not present in the snapshot remain at the release or in the MPK. No archive HTML is served.
4. `scripts/build_site.py` fills trusted templates in website/, copies named assets, writes discovery JSON, a sitemap, a project-level robots file and a 404 page. It validates internal links and anchors before replacing its marked output. GitHub Pages project sites do not control the domain-root robots.txt.
5. `website/assets/site.js` filters pre-rendered cards using search.json, holds queries in fragments and manages menu and clipboard controls. It inserts strings with textContent or typed DOM APIs. Missing or stale search data leaves the HTML catalog usable.
6. The [production workflow](../.github/workflows/pages.yml) separately verifies active archive integrity before deployment.

## Reuse

Run `python scripts/build_site.py --index path/to/index.json --url https://example.org/registry/` with a compatible snapshot. Serve the matching subdirectory of _preview. The default preview launcher and deployment job use /MesoHub/. For an independent provider, supply its schema, reviewed ownership policy, trusted download origins and validation adapter in place of this registry’s fixed ID and GitHub rules. Keep the row interface and URL map, scope all lookups by registry ID and update community links, project-specific tutorials and workflow branch policy. The included tests use the six original immutable release records for fixtures. Adapt them for another provider.

Determinism depends on the input bytes, generator, interpreter and validator versions. Inputs use UTF-8 and LF, generated maps use sorted keys and timestamps never enter output. A maintainer changing templates should build twice and compare the complete byte sets.
