# Spite for VS Code

Syntax highlighting for [Spite](https://github.com/mortaro/spite) (`.spite` files). It is a grammar only: no code runs.

It colours:

- keywords, `uses name = Class()` and the `singleton` line
- classes, `generic $item`, `$name` and `List<Integer>`
- function names, with their slots: `func pad_<attribute: AttributeDeclaration>(size: Integer)`
- texts, and the code inside their `{...}`
- enum values such as `'idle'`, and numbers
- markup tags in code: `<Panel title="x">{child}</Panel>`
- comments, and the link each one holds

## Build and install

In this folder:

```bash
npx @vscode/vsce package
code --install-extension spite-language-0.1.0.vsix
```
