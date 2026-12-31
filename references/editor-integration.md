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
- Avoid replacing the active file through `Vault.modify()`. It can discard cursor, selection, and folded-state context.

## Paste and drop

A writer that inserts content without checking ownership can duplicate another plugin's insertion or the editor's default paste. An observer should leave the event alone. In a writer, check `defaultPrevented`, decide synchronously whether the event belongs to your feature, and cancel default handling only on that path.

```ts
import type { Plugin } from "obsidian";

export function registerQuotePaste(plugin: Plugin): void {
  plugin.registerEvent(plugin.app.workspace.on("editor-paste", (event, editor) => {
    if (event.defaultPrevented) return;
    const text = event.clipboardData?.getData("text/plain");
    if (!text?.startsWith("quote: ") || !text.slice(7).trim()) return;
    event.preventDefault();
    const body = text.slice(7).replace(/\r\n?/g, "\n");
    editor.replaceSelection(body.replace(/^/gm, "> "));
  }));
}
```

Register once in `onload()`. For `editor-drop`, inspect the transfer and drop location before taking ownership. Avoid waiting for a network response before canceling the event. If later work can fail, preserve the original content and recheck the target before writing.

Verify ordinary paste, multiline LF and CRLF input, a handled paste, another plugin's prior cancellation, selection replacement, one-step undo and a reload cycle without duplicate handlers.

## Markdown rendering

- Use a Markdown post processor for Reading view output and limit DOM work to the supplied rendered element.
- Use a code-block processor for a distinct fenced syntax.
- Register processors through the plugin lifecycle and pass a real lifecycle owner to APIs such as `MarkdownRenderer.render()`.
- Sanitize or construct DOM nodes for user and vault content. Do not inject rendered strings through unsafe HTML APIs.

For a disposable rendered section, attaching Markdown rendering to the entire plugin can keep listeners alive after the section disappears. An inline orphan `new Component()` also lacks a cleanup path. In a post processor, give the section its own render child.

```ts
import { MarkdownRenderChild, MarkdownRenderer, type App, type MarkdownPostProcessorContext } from "obsidian";

export async function renderSection(
  app: App, ctx: MarkdownPostProcessorContext, host: HTMLElement, markdown: string,
): Promise<void> {
  const child = new MarkdownRenderChild(host);
  ctx.addChild(child);
  await MarkdownRenderer.render(app, markdown, host, ctx.sourcePath, child);
}
```

Use a new plugin-owned host per section. Avoid recursively processing your own output. In a view, pass the owning view or manage a shorter-lived child per render. Verify listeners stop when the section is removed.

## CodeMirror 6 extensions

- Register extensions with `registerEditorExtension()`.
- Model state changes as transactions and communicate through state effects or a registered view-plugin instance.
- Use a view plugin for viewport-derived decorations and a state field when state or decorations must span beyond the viewport.
- Iterate `visibleRanges` for viewport-scoped work. Do not rescan a large document on every view update.
- Isolate any currently untyped bridge to the underlying editor and document why it is necessary.
- To reconfigure a registered extension, mutate the registered extension array in place and call `workspace.updateOptions()`.

## Official references

- [Editor](https://docs.obsidian.md/plugins/editor)
- [Editor extensions](https://docs.obsidian.md/plugins/editor/extensions)
- [Markdown post processing](https://docs.obsidian.md/plugins/editor/markdown-post-processing)
- [Decorations](https://docs.obsidian.md/plugins/editor/decorations)
- [State fields](https://docs.obsidian.md/plugins/editor/state-fields)
- [View plugins](https://docs.obsidian.md/plugins/editor/view-plugins)
