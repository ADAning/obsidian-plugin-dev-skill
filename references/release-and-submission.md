# Release and submission

Check authorization before tagging, uploading, publishing or submitting. A readiness review can be completed entirely locally, with unverified remote checks listed explicitly.

## Validate metadata and identity

For a first listing run the [submission audit](community-scanner.md#choose-the-appropriate-check). For an existing installation compare the ID with independent release metadata and preserve it. Do not change an old ID to satisfy a new naming convention.

| Required manifest field | Check |
| --- | --- |
| `id` | A new ID must be unique, use only lowercase letters and hyphens, exclude `obsidian` and avoid a trailing `plugin`. |
| `name` | Use a short, unique display name. Review trademark variants, the redundant word “Plugin”, names of core features, unsupported punctuation and emoji. |
| `version` | Use exactly `x.y.z`. |
| `minAppVersion` | Support all required behavior on this version. Verify API availability and actual fallbacks. |
| `description` | Describe the action directly. Keep it within 250 characters, avoid self-reference and emoji, capitalize products correctly and end with a period per the submission guide. |
| `author`, `isDesktopOnly` | Set an accurate author string and a boolean reflecting platform support. |

The [manifest reference](https://docs.obsidian.md/manifest) and [submission guidance](https://docs.obsidian.md/community-directory/submission-requirements-for-plugins) determine what to submit. The [local lint rule](https://github.com/obsidianmd/eslint-plugin/blob/master/docs/rules/validate-manifest.md) checks additional wording and length patterns and accepts other terminal punctuation. Keep the distinction clear when reporting results.

Use `fundingUrl` only for financial support. Remove leftover sample classes, settings, commands, timers and text. Check the development folder matches the ID and restart Obsidian after manifest changes.

## Apply Community policies

Review [Developer policies](https://docs.obsidian.md/community-directory/developer-policies) at release time. Exclude obfuscation that conceals behavior, remote code loading, dynamic ads, ads outside plugin UI, client-side telemetry, self-installation, self-updates and dependency installation or updates by the plugin.

Disclose account or payment requirements, network use and purpose, access outside the vault, permitted static ads, server-side telemetry with its privacy policy, and closed-source portions. Include a license and honor dependency licenses and attribution.

For Community submission, follow the published Node.js and Electron restrictions. Prefer portable APIs. If the plugin uses these desktop APIs, the submission guide requires `isDesktopOnly: true`. A dynamic import guard helps runtime compatibility but cannot by itself establish eligibility.

## Synchronize versions

- Treat `manifest.json` as current release metadata. Use [versions.json](https://docs.obsidian.md/versions) to preserve compatible historical releases when the minimum app version changes. It need not list every release. For the current version, a present mapping must agree with the manifest.
- Inspect the repository's version command before running it. The official sample updates manifest and version files from the package version and stages them. Some package-manager version commands also create commits and tags.
- Match the Git tag exactly to `manifest.version`, without a `v` prefix. Never replace a published tag. Increment the version and create a new release for fixes.

## Build and verify release assets

Use the production build, keeping Obsidian-provided packages external. Check the CommonJS bundle for development endpoints, source maps, fixtures, logs, secrets and private data. Install the production assets in a clean development vault and [test the relevant flows](testing-and-debugging.md). Follow the repository's policy on tracking generated files.

| Location | What belongs there |
| --- | --- |
| Public repository root for first submission | `README.md` with usage and disclosures, `LICENSE` and the accurate `manifest.json` on the default branch |
| GitHub release attachments | `main.js`, matching `manifest.json` and `styles.css` when used |
| Source repository | Reviewable code, lockfile and a reproducible production build. For separate private source, use the directory's [supported linking flow](https://docs.obsidian.md/community-directory/manage-entry). |

## Automate a draft release

Use the [official release workflow](https://docs.obsidian.md/plugins/releasing/github-actions) as a starting point. Trigger on a matching version tag, grant only needed permissions, install from the lockfile, build and verify assets, and detect optional CSS. If using provenance attestations, create them for the exact distributed files. Use supported, pinned Actions versions and keep the release in draft until publication is authorized.

## Submit or update

1. Complete the [Community scanner checks](community-scanner.md). Preview the intended revision where available. Document checks that require credentials or a live environment.
2. Verify the published release tag and downloadable assets against the default branch manifest. Only the first submission needs the [directory submission flow](https://docs.obsidian.md/plugins/releasing/submit-plugin).
3. For that first submission, sign in at [Obsidian Community](https://community.obsidian.md), link the owning GitHub account and submit the repository through the directory. Address review errors with an incremented release.
4. For an existing listing, confirm detection of the matching GitHub release. Report release publication, directory review and in-app availability as separate observations.

See the [plugin guidelines](https://docs.obsidian.md/plugins/releasing/guidelines) and [self-critique checklist](https://docs.obsidian.md/oo/plugin).
