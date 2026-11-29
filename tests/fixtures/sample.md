# Release Notes

A short sample that uses every block the converter supports. It has **bold**, *italic*, `inline code`, and [a link](https://github.com/seanivore/Convert-Markdown-PDF-MCP).

## What changed

1. Tables, ordered lists, and blockquotes now render.
2. Links keep their target and color.
3. Plain prose like "Steps: 1) open the file :)" converts without errors.

- Bullet lists keep **bold** and *italic* inside items.
- Nested lists indent:
    - one level down
    - and back

> Blockquotes get a rule on the left and a quieter color.

| Element    | Before        | After    |
| ---------- | ------------- | -------- |
| Table      | dropped       | rendered |
| Ordered    | dropped       | rendered |
| Blockquote | dropped       | rendered |

### Code

```python
def greet(name: str) -> str:
    # Code blocks keep their whitespace.
    return f"Hello, {name}"
```

---

#### Headings four to six

##### Heading five

###### Heading six

Text after a rule, with a non-breaking&nbsp;space and an ampersand: R&D.
