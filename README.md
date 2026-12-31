# Obsidian Plugin Development Skill

An Agent Skill for building, reviewing, debugging and releasing Obsidian community plugins. It supports TypeScript and JavaScript projects, repositories that track their own build output, and installed plugins where only the release files are available.

## Install and use

Copy this repository into your agent's skills directory under `obsidian-plugin-dev-skill`. Keep `SKILL.md`, `agents/`, `references/` and `scripts/` together. For a new user-level Codex installation with Git, use the following command.

```bash
git clone https://github.com/ADAning/obsidian-plugin-dev-skill.git ~/.agents/skills/obsidian-plugin-dev-skill
```

If the destination already exists, inspect its local changes and update the existing installation. Start a new agent session in the **plugin** repository. For example, try one of these prompts.

- “Use $obsidian-plugin-dev-skill to create a note-selection command from the official sample. Keep mobile support and verify undo.”
- “Use $obsidian-plugin-dev-skill to diagnose why bookmarks disappear after changing a setting. Report the cause before editing.”
- “Use $obsidian-plugin-dev-skill to review this plugin for its first Community submission. Do not publish anything.”

## Run the read-only audit

The audit uses Python 3.9+ and the standard library. With Node.js on PATH it also runs `node --check` on a root `main.js`. It does not install dependencies, execute plugin code or invoke repository scripts.

From this skill directory, choose the appropriate command. Replace the example plugin path and published ID with actual values.

```bash
python3 scripts/audit_plugin.py /path/to/plugin
python3 scripts/audit_plugin.py /path/to/plugin --published-id existing-id --json
python3 scripts/audit_plugin.py /path/to/plugin --submission --json
```

| Mode | Use it for |
| --- | --- |
| Default | Routine changes or unknown publication history. Preserve legacy IDs. Missing repository documents are informational for installed bundles. |
| `--published-id ID` | Compare against the ID from an existing listing or released manifest. A mismatch is an error even if the new name is valid. |
| `--submission` | First Community listing only. Check new ID constraints and required repository files. This flag never submits anything. |

Use the same mode before and after a change. The last two modes are mutually exclusive. With `--json`, valid invocations emit `root`, repository `mode`, `counts` and `findings`. Each finding includes a level, code, message and optional path and line. Exit status is 0 without errors, 1 for audit errors and 2 for argument or root errors.

**Interpret the results in context.** File scans are heuristic. Use the project's own TypeScript and ESLint configuration for inherited compiler options, per-class checks and API compatibility. Verify the actual production build in a disposable development vault. Live CLI checks require a running Obsidian desktop app with its [CLI enabled](https://obsidian.md/help/cli). Report checks that could not run.

## Reference map

The agent starts at [SKILL.md](SKILL.md) and opens only the guides relevant to the task.

| Task | Guide |
| --- | --- |
| Existing repository, official sample, build and compatibility | [Project setup and build](references/project-setup-and-build.md) |
| Resource cleanup, concurrent writes, secrets and mobile | [Runtime engineering](references/runtime-engineering.md) |
| Declarative controls, legacy fallback and whole-object persistence | [Settings and migration](references/settings-and-migration.md) |
| Commands, views, pop-outs and modals | [UI patterns](references/ui-patterns.md) |
| Theming and scoped selectors | [CSS variables](references/css-variables.md) |
| Keyboard, screen readers, dialogs and touch | [Accessibility](references/accessibility.md) |
| Editor transactions, paste, Markdown and CodeMirror | [Editor integration](references/editor-integration.md) |
| Official lint configuration, rule diagnostics and coverage | [ESLint and code quality](references/eslint-and-code-quality.md) |
| Development vault, CLI and regression checks | [Testing and debugging](references/testing-and-debugging.md) |
| Versioning, release assets, GitHub Actions and submission | [Release and submission](references/release-and-submission.md) |
| Hosted review, findings and build verification | [Community scanner](references/community-scanner.md) |

## Test this skill

Run the audit regression suite from the skill directory. Tests create temporary fixtures and never open a vault. Bundle syntax tests require Node.js.

```bash
python3 -m unittest discover -s tests -v
```

## Official sources

- [Obsidian developer documentation](https://docs.obsidian.md/)
- [Official sample plugin](https://github.com/obsidianmd/obsidian-sample-plugin)
- [Obsidian API changelog](https://github.com/obsidianmd/obsidian-api/blob/master/CHANGELOG.md)
- [Official ESLint plugin](https://github.com/obsidianmd/eslint-plugin)
- [Community directory FAQ](https://docs.obsidian.md/community-directory/faq)
