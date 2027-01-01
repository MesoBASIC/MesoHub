# GitHub Pages deployment

## Initial configuration

In the public repository open Settings → Pages → Build and deployment → Source → GitHub Actions. Keep HTTPS enforced. In Settings → Environments → github-pages restrict deployment to protected branches, with main protected. Check that organization Actions policy permits the pinned official actions. Do not relax security settings to unblock a run. Keep the required MesoHub integrity check and current code-owner review. GitHub’s [custom workflow guide](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) describes the artifact and deploy permissions.

## Review, release and verify

1. Require a passing Registry run. Inspect Website checks on the current PR revision and resolve conversations. The website check has no deployment permissions. Add it to required checks only by a separate owner decision after it has run successfully.
2. Merge only after independent code-owner approval. A push to protected main starts Publish MesoHub for both registry and infrastructure changes. The build checks registry and release bytes, runs tests, generates the site, checks links and confirms main still points at this revision. Only _preview/MesoHub goes into the Pages artifact. The deploy job alone gets Pages write and OIDC permissions.
3. For a manual rebuild, use Actions → Publish MesoHub → Run workflow → main. The workflow must already be on main. Wait for the environment deployment to succeed and follow its reported URL. The expected base is `https://mesobasic.github.io/MesoHub/`.
4. In a clean browser verify HTTPS, homepage, styles, missing-page 404, packages/, a MoveSprite search and the version-specific symbol target from api-links.json. Compare search.json and api-links.json revisions to main. After a legitimate approved change, confirm the new content and old version URLs. Never publish a test package for this check.

## Failure and recovery

No workflow run usually means the workflow has yet to reach main or Actions is restricted. Check the selected ref, approvals, environment policy and change event. For validation failures inspect the first failed step, reproduce locally and compare SHA-256, paths, API IDs, archive access and limits. Retry transient network or rate-limit failures after recovery. A failed build cannot upload or deploy its output. A Pages 404 can also indicate missing permissions, incorrect source, wrong artifact root or propagation delay. Check the actual deployment record before claiming success.

To restore a prior design, branch from current main and restore the known-good templates, assets and builder from the reviewed revision. Keep the current registry and all status changes. Run tests, submit a maintainer PR and redeploy after review. Never restore a stale public catalog over a revocation. For data recovery follow [registry maintenance](maintenance.md).

## Optional future domain

With owner approval verify domain ownership, configure DNS and the custom domain under Settings → Pages, update the canonical base, preview prefix, upload path, editor configuration and site tests together. Recheck TLS before announcing the change. See [GitHub’s domain guide](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site). No domain is required here.
