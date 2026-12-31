# Community directory review

Checked on 2026-12-31 against the [directory FAQ](https://docs.obsidian.md/community-directory/faq), [entry management guide](https://docs.obsidian.md/community-directory/manage-entry) and [official ESLint plugin](https://github.com/obsidianmd/eslint-plugin) 0.6.0 for local linting. The hosted scanner can change independently. At release time check the live guidance and record the commit or release scanned.

## Choose the appropriate check

| Situation | Local action |
| --- | --- |
| First listing | Run `audit_plugin.py <root> --submission` against the public repository. Check the proposed ID against the directory. Use the optional ESLint `checkId` setting. |
| Published update | Compare the ID with the existing listing or a known release using `--published-id <existing-id>`. A new naming convention is never a reason to rename an installed plugin. |
| Unknown publication history | Use the default audit. Establish the existing identity before proposing any rename. |
| Installed bundle only | Verify its behavior and syntax. Missing repository documentation is informational in this mode. For release review, locate the public repository and the actual source used by the scanner. |

The audit flags are mutually exclusive. The published ID must come from independent evidence. Reading it back from the manifest under review would hide accidental changes.

For a first listing, check the [submission guide](https://docs.obsidian.md/plugins/releasing/submit-plugin) for required root files. The audit flags missing or empty documentation and asks for a review of alternative filenames. Verify the README actually explains usage and disclosures, and check license recognition separately.

## Review by section

| Directory section | Verify locally | Requires remote evidence |
| --- | --- | --- |
| Manifest | Required fields and types, precise versions, name, description, compatibility, funding links and disclosures | Unique identity, published baseline and the manifest on the default branch |
| Releases | Exact version tag, intended binary assets and optional CSS | Published tag, downloadable attachments and any requested provenance checks |
| Source code | [ESLint coverage](eslint-and-code-quality.md), policies, license, dependencies, sample removal, cleanup, network behavior | Actual review findings for this revision, access to a linked private source repository if used |
| Build verification | Inspect the selected script, run a clean lockfile-based production build and check its outputs | Whether the directory can reproduce the release from the source it accessed |

The scanner selects the first script present in `package.json` in this order.

1. `build`
2. `build:plugin`
3. `compile`

A watch-only or typecheck-only `build` can hide a valid `compile`. Confirm which command actually emits the production files. The audit reports the selected name and never runs it.

Keep test, tooling and fixture files separate from shipped code. Compare any unexpected paths with the FAQ's current exclusions. A local ignore or suppression does not guarantee exclusion from hosted review. Never move production code into an excluded folder to silence findings.

## Triage and evidence

1. When available and authorized, use **Review branch** on the management page to preview a branch, tag or commit before a release. Note which revision actually ran. A local lint result cannot establish hosted approval.
2. Record the section, severity, path, rule and observed behavior. Resolve errors. Investigate warnings and recommendations and document decisions. The directory says warnings alone do not block a submission. Avoid inventing a required score or treating a local severity as the hosted result.
3. For a license warning, check GitHub's license recognition and required third-party notices. For reported capabilities, compare actual network, external file, telemetry and payment behavior with the README and [developer policies](https://docs.obsidian.md/community-directory/developer-policies). Disclosing a prohibited feature does not make it permissible.
4. Reproduce on the reviewed revision, fix the cause, then repeat local checks. Publish a new version only when authorized. If a published release has not been detected, check the directory's **Check for new releases** and **Request review** options as appropriate.

Keep release commands and asset details in [release and submission](release-and-submission.md). When updating this guide, recheck the official pages, update the date and retest any related audit assumptions.
