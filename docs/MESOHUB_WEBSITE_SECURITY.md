# Website trust boundaries

A reviewed registry is the publishing authority. Treat even its contents as hostile text. Verify the source identity, immutable release bytes and license separately. The website conveys registry claims. It cannot attest runtime behavior, safe hardware use or the freshness of a cached copy.

- The builder validates JSON Schema, checks canonical names, case-folded output collisions, safe archive paths, publisher identity, source and digest-derived download URLs. The index limit is 16 MiB, each text field 16 KiB, nested metadata depth 32, generated files 16 MiB each and total output 256 MiB. Oversized changes fail closed. Jobs have time and memory limits.
- All prose, examples, tags, types and metadata are escaped. No Markdown, publisher images, SVG, iframes, HTML, styles, scripts or executable examples are accepted as active content. Only reviewed local assets are copied. Advisory links go to GitHub. Digest checks authenticate bytes relative to the snapshot. They cannot authenticate a compromised registry.
- The page-level CSP restricts scripts, styles, images and connections to the same origin. No analytics, third-party fonts, token or form backend. Queries remain in URL fragments. Browser history, extensions, copied links and anyone with local access may see them. Do not enter secrets.
- Pages controls HTTP response headers. A meta policy cannot enforce frame-ancestors or configure HSTS, X-Frame-Options or reporting. Other projects on this origin also matter. Never add privileged interactions or credentials.
- Package PRs use the trusted base generator with a data-only index. Infrastructure is isolated from package changes. PR jobs request no token permissions, secrets, environment or deployment artifact. Keep forks unprivileged. Inspect all workflow changes before review. Retain the independent required registry job.
- Production keeps write permissions in a separate job that receives a generated artifact and never checks out contributor code. Protect the environment, Actions policy, CODEOWNERS and the branch together. Recheck official action pins and their transitive dependencies on update.

For incidents use [private disclosure](../SECURITY.md). Suspend publication while investigating. Preserve evidence privately, fix source and data via review, retain tombstones and revalidate all affected versions before resuming.
