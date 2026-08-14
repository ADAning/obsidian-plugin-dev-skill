# Editor integration

Use this reference for active-editor operations, Reading view rendering, Live Preview behavior, and CodeMirror 6 extensions. Confirm APIs against installed `obsidian` declarations and `manifest.minAppVersion`.

## Choose the editor surface

| Need | Preferred surface |
| --- | --- |
| Change the active note from a command | `editorCallback` / `Editor` |
| Read or replace the active selection | High-level `Editor` API |
| Render custom Markdown in Reading view | Markdown post processor or code-block processor |
| Change Live Preview rendering or editor state | Registered CodeMirror 6 extension |

Use a CodeMirror extension only when the high-level Editor API or a Reading view processor cannot provide the behavior.

## Active Editor API

- Prefer `editorCallback` or `editorCheckCallback` for commands that require an active Markdown editor.
- Use `Editor` for document text, selections, cursor positions, and transactions. It preserves editor state and supported-platform behavior.
- Group related changes into one editor transaction so undo and redo remain coherent.
- Avoid replacing the active file through `Vault.modify()`; it can discard cursor, selection, and folded-state context.

## Markdown rendering

- Use a Markdown post processor for Reading view output and limit DOM work to the supplied rendered element.
- Use a code-block processor for a distinct fenced syntax.
- Register processors through the plugin lifecycle and pass a real lifecycle owner to APIs such as `MarkdownRenderer.render()`.
- Sanitize or construct DOM nodes for user and vault content; do not inject rendered strings through unsafe HTML APIs.

## CodeMirror 6 extensions

- Register extensions with `registerEditorExtension()`.
- Model state changes as transactions and communicate through state effects or a registered view-plugin instance.
- Use a view plugin for viewport-derived decorations and a state field when state or decorations must span beyond the viewport.
- Iterate `visibleRanges` for viewport-scoped work; do not rescan a large document on every view update.
- Isolate any currently untyped bridge to the underlying editor and document why it is necessary.
- To reconfigure a registered extension, mutate the registered extension array in place and call `workspace.updateOptions()`.

## Official references

- [Editor](https://docs.obsidian.md/Plugins/Editor/Editor)
- [Editor extensions](https://docs.obsidian.md/Plugins/Editor/Editor+extensions)
- [Markdown post processing](https://docs.obsidian.md/Plugins/Editor/Markdown+post+processing)
- [Decorations](https://docs.obsidian.md/Plugins/Editor/Decorations)
- [State fields](https://docs.obsidian.md/Plugins/Editor/State+fields)
- [View plugins](https://docs.obsidian.md/Plugins/Editor/View+plugins)
