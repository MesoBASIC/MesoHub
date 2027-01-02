# Website measurements

Local Windows run, Python 3.11 and headless Chrome 159 over loopback. Body counts exclude HTTP headers, caching and compression. Timings vary with host load. The real registry contains six packages, seven exported namespaces and fourteen public symbols.

| Registry | Files | Site bytes | Build seconds | Search JSON bytes | Cold catalog bytes | Init ms | Median search ms | p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Reviewed six | 36 | 420628 | 0.249 | 3749 | 29773 | 298.6 | 4.6 | 9.9 |
| 100 fixtures | 224 | 1717236 | 1.714 | 48744 | 128258 | 353.8 | 14.65 | 19.4 |
| 1000 fixtures | 2024 | 14458545 | 13.553 | 490644 | 1100258 | 880.4 | 13.8 | 22.2 |

The cold homepage used 37,891 bytes and the sprite-manager page 26,608 bytes. The shared script was 6,950 bytes. Social sharing artwork is included in site size and excluded from normal page loads. The current output is well within [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits).

Init measures fetch through first filter completion. Search times include filtering, ranking, DOM replacement and forced layout across 24 inputs, including broad and empty searches. The initial 1,000-card implementation took about 201 ms median. Showing 36 results at a time reduces repeated layout cost. No-script HTML retains the full index. The single large HTML response and initial parse become significant around 1,000 releases. Consider static paging, smaller per-category indexes and a worker before expanding substantially. Many versions and large API surfaces may hit size limits earlier. The synthetic input uses single-function libraries with one release each and measures generation, not remote archive auditing.

## Reproduce

The Python-only offline suite uses no browser. For optional browser checks, install Chrome and Node.js, then install playwright-core and axe-core in a throwaway checkout using `npm install --no-save --no-package-lock --ignore-scripts playwright-core axe-core`. Start the preview and run `node tests/browser.cjs` in a second terminal. Use BROWSER=msedge with Edge installed. The browser smoke test targets the launch catalog. Update expected counts when adding new packages. It checks the live DOM, keyboard paths, clipboard, accessibility rules, disabled scripts and 375, 768, 1280 and 1920 pixel layouts. Review _captures/ manually. Automated results alone do not establish WCAG conformance.

Run `python tests/benchmark.py` separately. It builds the real and synthetic snapshots under temporary directories, serves on loopback and starts headless Chrome. The fixtures are never added to the registry or deployment.
