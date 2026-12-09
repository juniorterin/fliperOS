// The CSS editor of the web panel's theme simulator: CodeMirror 6, bundled
// into one file (config/web/codemirror.js) by tools/web/build-codemirror.sh.
export { basicSetup } from "codemirror";
export { EditorView, keymap, Decoration, WidgetType, ViewPlugin, hoverTooltip, MatchDecorator } from "@codemirror/view";
export { EditorState, Compartment, StateEffect } from "@codemirror/state";
export { css, cssLanguage, cssCompletionSource } from "@codemirror/lang-css";
export { oneDark } from "@codemirror/theme-one-dark";
export { autocompletion, completeFromList, snippetCompletion } from "@codemirror/autocomplete";
export { linter, lintGutter, forceLinting } from "@codemirror/lint";
export { indentWithTab, undo, redo } from "@codemirror/commands";
export { syntaxTree, foldAll, unfoldAll } from "@codemirror/language";
export { openSearchPanel } from "@codemirror/search";
export { javascript, javascriptLanguage } from "@codemirror/lang-javascript";
export { html } from "@codemirror/lang-html";
export { json, jsonParseLinter } from "@codemirror/lang-json";
