# Maintaining the package portal

## Content and theme

Edit the shared layout in website/page.html, guide templates in website/ and theme variables in website/assets/site.css. The original SVG artwork is local. If its identity changes, update the favicon and the 1200 × 630 social PNG, then update the explicit asset list in scripts/build_site.py. Keep the project prefix variable in trusted templates. Content supports cmd, basic and toml blocks. Escape a literal dollar as two dollar signs in template source. Register new guide routes with title and description in PAGES.

Build and inspect the [local preview](MESOHUB_WEBSITE.md) at desktop and phone widths. Tab through search, skip link, menu, copy buttons and scrollable code. Check a deep link, no-script route and missing page. Recheck contrast and reduced motion. Run the offline tests and optional browser suite in [measurements](MESOHUB_WEBSITE_BENCHMARKS.md).

## New releases

Use the [submission instructions](../CONTRIBUTING.md) and [review checklist](maintenance.md). A publisher submits only registry/index.json. Confirm numeric ownership, delegation, source, licensing, digest, compatibility, test evidence and documentation. Review examples and runtime behavior independently. Never merge a new template or executable with a package listing.

Use `python scripts/validate.py --all` for an online active-release audit. Test the generated page and check exact-version links. Keep prior records unchanged. Never edit generated HTML or republish an existing MPK. Use a separate maintainer PR for status and reason updates. Follow the [deployment runbook](MESOHUB_DEPLOYMENT.md) after merging.

## Community and access

Use Issues for feature proposals, bugs and documentation changes. Keep vulnerabilities in [private reporting](../SECURITY.md). Discussions can be enabled later under Settings → General → Features → Discussions if recurring open-ended design conversations justify a moderation queue. Issues suffice for the current catalog.

An infrastructure PR must be authored by a maintainer listed on the base branch. Its author cannot approve it. Plan independent code-owner coverage before making changes. If both lists have the same sole person, write access alone cannot resolve the deadlock. Escalate governance to the owner. Never bypass a failed check, fabricate a reviewer or weaken review requirements.
