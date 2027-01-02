# Register a package

1. Run `mesopack init my-library`, enter that folder and edit mesopackage.toml, README.md and the library in src. Choose a license you can grant and include its full text in LICENSE. Use a single SPDX identifier. Document hardware, imports, parameters, side effects, constraints and a working example. Declare dependencies by canonical name.
2. Run `mesopack repo add mesohub` for dependencies. Use `mesopack validate`, `mesopack test` and `mesopack build`. Review every archive member including generated docs, assets and examples. Remove personal information. Never include secrets or unlicensed material.
3. Create or choose a public GitHub source repository you control. Authenticate via `mesopack login` and check `mesopack auth status`. Try `mesopack publish --source OWNER/REPO --dry-run`. Review the exact hash, destinations and publisher. Run again without --dry-run and confirm. The client uses GitHub CLI and a release dedicated to this version. An organization must first register its authorized numeric account IDs with maintainers.
4. Open the returned pull request. Provide the [new package](submissions/package.md) or [update](submissions/version.md) details. Follow validation results, respond to review comments and request re-review after changes. The listing becomes public for installation only when merged to main. A release or an open PR alone does not register a package.
5. For changes to approved code, bump the version and repeat. Keep the publisher, source repository and existing releases intact. For changes before acceptance, start with a fresh release tag if assets are immutable.

## Package overview

Write the required `[package]` description in `mesopackage.toml`. Use a short first paragraph for the card, a blank line, then a practical explanation of when and how to use the library. The [publisher guide](https://mesobasic.github.io/MesoHub/publish/) shows a multiline example. Both the MPK and registry proposal include the same plain text. A single paragraph also works as the overview. After publication, changing the text requires a new package version.

## Manual GitHub route

Use the generated proposal from `--dry-run --output proposal.json` or construct it using the [schema](schemas/registry.schema.json) and [contract](docs/registry.md). Upload the checked MPK as SHA256.mpk (use the actual 64 lowercase digits) under the specified tag on your public source repository via Releases → Draft a new release. Publish after checking the digest. Fork MesoHub, open registry/index.json in your fork, choose Edit, and paste the updated index on a new branch. Keep all prior records and advance revision by one. Compare against current main before opening a pull request. Submit only this file. Use your own GitHub account. When a release already exists, verify its bytes before reusing it.

Report vulnerabilities [privately](SECURITY.md). For a transfer, contact maintainers before submitting an update. Never replace old entries.
