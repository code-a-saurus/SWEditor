# TUI Visual Tuning Guide

This guide explains how to customize the appearance and layout of the Sentinel
Worlds I Editor TUI. All changes are made in one file: **`src/tui.py`**.

No Python knowledge is required for color and most layout changes — it is
mostly editing numbers and color codes in CSS-like blocks.

---

## How Textual styling works

Textual (the framework the TUI is built on) uses its own CSS dialect called
**TCSS** — Textual Cascading Style Sheets. It is very similar to web CSS but
with some differences:

- Sizes are in **cells** (characters), not pixels.  One cell is one character
  wide and one line tall.  `width: 30` means 30 characters wide.
- Colors can be hex codes (`#55FFFF`), named theme variables (`$primary`), or
  CSS color names (`white`, `red`).
- There is no font control — terminals are always monospace.  `text-style` is
  used instead for bold, italic, underline, etc.

---

## Part 1 — The colour system

### 1a. The theme (global palette)

The theme lives at the top of `src/tui.py`, starting at **line 54**:

```python
SW_THEME = Theme(
    name="sentinel-worlds",
    primary="#55FFFF",      # bright cyan  — interactive elements, text
    secondary="#55FF55",    # bright green — section headers
    background="#0000AA",   # EGA blue     — main background
    surface="#0808BB",      # slightly lighter blue — panels, inputs
    panel="#0808BB",
    foreground="#55FFFF",
    accent="#FFFF55",       # bright yellow — focus / highlights
    warning="#FFFF55",
    error="#FF5555",        # bright red
    success="#55FF55",
    dark=True,
    luminosity_spread=0.08,
    variables={
        "text-muted": "#88AAFF",
        "text-disabled": "#4455AA",
        "border-color": "#1133CC",
    },
)
```

Each named slot becomes a **CSS variable** you can use anywhere in the
stylesheet as `$name`.  For example, `primary="#55FFFF"` means you can write
`color: $primary` in any CSS rule and it will use that colour.

**Slots and where they appear:**

| Slot | Variable | Where used |
|------|----------|------------|
| `primary` | `$primary` | Most text, labels, tree items |
| `secondary` | `$secondary` | Section headers ("Characteristics —") |
| `background` | `$background` | Main screen background |
| `surface` | `$surface` | Tree sidebar, input fields, dialogs |
| `accent` | `$accent` | Focused input/select borders, selected tree item |
| `error` | `$error` | Invalid input border and text |
| `success` | `$success` | (not heavily used currently) |
| `text-muted` | `$text-muted` | Hint lines ("cash max: 655,359 …") |
| `border-color` | `$border-color` | Idle input/select borders, tree divider |

**To change a colour:** find its hex code and replace it.  Hex colours are in
the format `#RRGGBB` where each pair is red, green, blue in hexadecimal (00–FF).
Common reference values:

```
#000000  black          #FFFFFF  white
#0000AA  EGA dark blue  #5555FF  EGA bright blue
#00AA00  EGA dark green #55FF55  EGA bright green
#00AAAA  EGA dark cyan  #55FFFF  EGA bright cyan
#AA0000  EGA dark red   #FF5555  EGA bright red
#AA5500  EGA brown      #FFFF55  EGA bright yellow
#AA00AA  EGA dark magenta #FF55FF EGA bright magenta
```

**`luminosity_spread`** controls how far apart the auto-generated lighter and
darker variants of each colour are (used internally by Textual for hover
states, etc.).  Lower = tighter range.  0.08 is subtle; 0.15 is the default.

---

### 1b. Overriding individual elements in APP_CSS

The `APP_CSS` block starting at **line 147** is where specific elements are
styled.  You can override any colour here without touching the theme, which is
useful for one-off changes.

**Section headers** (the green "Characteristics —", "Skills —" lines):

```css
.section-header {
    color: $secondary;        ← change to any color, e.g. #FFFF55 for yellow
    text-style: bold;         ← remove this line to make them non-bold
    padding: 0 0 0 0;
}
```

**Stat and ability name labels** (the cyan "strength", "contact" labels in
the profile panel):

```css
.col-field-label {
    width: 12;
    content-align: left middle;
    color: $primary;          ← change to any color
}
```

**Labels in the full-width panels** (Cash, Ship Software):

```css
.field-label {
    width: 16;
    content-align: right middle;
    padding: 0 1 0 0;
    color: $primary;          ← change to any color
}
```

**Hint text** (the grey "cash max: 655,359 …" lines at the bottom of panels):

```css
.hint {
    color: $text-muted;       ← change to any color
    padding: 1 0 0 0;
}
```

**Tree sidebar** (navigation on the left):

```css
#nav-tree {
    color: $primary;          ← text color of tree items
    background: $surface;     ← sidebar background color
}
Tree .tree--highlight {       ← the currently selected item
    background: $accent;      ← highlight background (currently yellow)
    color: $background;       ← text on the highlight (currently dark blue)
    text-style: bold;
}
```

---

### 1c. text-style values

`text-style` can be any of these words, or combinations joined with spaces:

| Value | Effect |
|-------|--------|
| `bold` | **Bold** |
| `italic` | *Italic* (terminal support varies) |
| `underline` | Underlined |
| `reverse` | Swap foreground and background colours |
| `strike` | ~~Strikethrough~~ |
| `none` | Remove all styles |

Example: `text-style: bold underline;`

---

## Part 2 — Input boxes (numeric fields)

Input boxes are styled in the `APP_CSS` block:

```css
Input {
    width: 10;                ← how many characters wide the box is
    background: $surface;     ← box background color
    color: white;             ← text color while typing
    border: tall $border-color;  ← idle border
}
Input:focus {
    border: tall $accent;     ← border when the cursor is in this box
}
Input.-invalid {
    border: tall $error;      ← border when value is out of range
    color: $error;            ← text color when out of range
}
Input.-valid {
    border: tall $border-color;  ← border when value is valid (currently same as idle)
}
```

**Border styles** — the word before the color controls the border shape:

| Style | Appearance |
|-------|------------|
| `tall` | Double-line vertical sides, single top/bottom (default Textual input look) |
| `solid` | Single line all around |
| `double` | Double line all around |
| `dashed` | Dashed line all around |
| `none` | No border (box will be invisible without a background color) |

Example: `border: solid #FFFF55;` gives a solid yellow border.

**Making boxes compact:** Adding `compact: true;` to the `Input` rule makes
each box one line tall instead of three.  This is useful if you want to fit
more fields on screen without scrolling.

**Making boxes wider or narrower:** Change `width: 10;` to a larger or smaller
number.  Width is in characters.  `width: 1fr;` makes the box fill all
remaining horizontal space.

---

## Part 3 — Select dropdowns (equipment slots)

Select dropdowns (the equipment panel) are styled similarly to inputs:

```css
Select {
    background: $surface;
    border: tall $border-color;
}
Select:focus {
    border: tall $accent;
}
```

The open dropdown list is styled by `SelectOverlay`:

```css
SelectOverlay {
    background: $surface;
    border: tall $accent;
}
```

**Width of the dropdowns** in the equipment panel is controlled inside
`CrewEquipmentPanel.DEFAULT_CSS` (around **line 485**):

```css
CrewEquipmentPanel Select {
    width: 1fr;    ← fills the remaining width of its column
}
```

Change `1fr` to a fixed number (e.g. `width: 28;`) to make all equipment
dropdowns a fixed character width.

---

## Part 4 — Layout

Layout in Textual uses two container types:

- **`Horizontal`** — children are placed side by side, left to right.
- **`Vertical`** — children are stacked top to bottom.

Sizes are set with `width` and `height` in CSS.

### 4a. Flexible sizing with `fr`

`1fr` means "take one share of the remaining space."  If two siblings both
have `width: 1fr` they split the space equally.  If one has `width: 1fr` and
the other `width: 2fr`, the second gets twice as much space.

The three-column profile layout uses this:

```css
#col-chars, #col-ab-a, #col-ab-b {
    width: 1fr;     ← all three columns get equal width
    padding-right: 1;
}
```

To make the Characteristics column wider than the Skills columns, change it to:

```css
#col-chars {
    width: 2fr;     ← twice as wide as each skills column
    padding-right: 1;
}
#col-ab-a, #col-ab-b {
    width: 1fr;
    padding-right: 1;
}
```

### 4b. Navigation tree width

The tree sidebar width is set in `APP_CSS`:

```css
#nav-tree {
    width: 26;      ← change this number to make the tree wider or narrower
    ...
}
```

### 4c. Field row height

Each row containing a label + input is in a `Horizontal` container with a
height class applied.

For the **full-width panels** (Cash, Ship):
```css
.field-row {
    height: 3;      ← 3 lines: 1 for top border, 1 for content, 1 for bottom border
}
```

For the **profile panel columns**:
```css
.col-field-row {
    height: 3;
}
```

Setting `height: 3` is correct for the default (non-compact) Input widget.
If you add `compact: true;` to `Input`, you can set these rows to `height: 1`
to pack fields much closer together.

### 4d. Label widths

Label widths control the horizontal space reserved for field names.  If labels
are getting cut off, increase the width.  If there is too much empty space
between the label and the input, decrease it.

```css
.col-field-label {
    width: 12;      ← characters reserved for stat/ability labels in columns
}
.field-label {
    width: 16;      ← characters reserved for labels in full-width panels
}
```

The equipment panel labels ("armor:", "weapon:", "(1)", etc.) are:

```css
.eq-label {
    width: 10;
}
```

### 4e. Panel padding

Each panel has inner padding (space between the panel edge and its content).
For example, `CashEnergyPanel` at **line 306**:

```python
DEFAULT_CSS = "CashEnergyPanel { padding: 1 2; }"
```

`padding: 1 2` means 1 line top/bottom, 2 characters left/right.  This is
the standard CSS shorthand:

```
padding: top/bottom left/right
padding: top right bottom left   ← four values go clockwise from top
```

### 4f. Equipment panel column proportions

The two columns in the equipment panel are each `width: 1fr`:

```css
#eq-left, #eq-right {
    width: 1fr;
    padding-right: 2;
    height: auto;
}
```

To make the backpack column wider (it has more items), change to:

```css
#eq-left  { width: 1fr; padding-right: 2; height: auto; }
#eq-right { width: 2fr; padding-right: 2; height: auto; }
```

---

## Part 5 — Quick-reference: where things live in tui.py

| What you want to change | Location in tui.py |
|---|---|
| Global colour palette | `SW_THEME = Theme(...)` — line 54 |
| Section header colors/style | `APP_CSS` → `.section-header` — line 192 |
| Stat/ability label color and width | `APP_CSS` → `.col-field-label` — line 219 |
| Full-width panel label color and width | `APP_CSS` → `.field-label` — line 207 |
| Hint text color | `APP_CSS` → `.hint` — line 197 |
| Input box size, color, borders | `APP_CSS` → `Input { … }` — line 226 |
| Select dropdown size, color, borders | `APP_CSS` → `Select { … }` — line 244 |
| Tree sidebar width and color | `APP_CSS` → `#nav-tree { … }` — line 166 |
| Tree selected-item highlight | `APP_CSS` → `Tree .tree--highlight` — line 173 |
| Profile column proportions | `CrewProfilePanel.DEFAULT_CSS` → `#col-chars, #col-ab-a, #col-ab-b` |
| Equipment column proportions | `CrewEquipmentPanel.DEFAULT_CSS` → `#eq-left, #eq-right` |
| Equipment dropdown widths | `CrewEquipmentPanel.DEFAULT_CSS` → `CrewEquipmentPanel Select` |
| Panel inner padding | `DEFAULT_CSS` on each panel class |
| Field row heights | `APP_CSS` → `.field-row` and `.col-field-row` |

---

## Part 6 — Testing changes quickly

Since the package is installed in development mode (`pip install -e .`), you
do not need to reinstall after editing `src/tui.py`.  Just save the file and
re-run:

```bash
./venv/bin/python3 src/tui.py test_data/GAMEA.FM
```

Or via the installed entry point:

```bash
./venv/bin/sw-editor-tui test_data/GAMEA.FM
```

Textual also has a built-in CSS inspector you can open at any time while the
app is running by pressing **Ctrl+\** (on some terminals) or by running with
the `--dev` flag, which enables live CSS reloading:

```bash
./venv/bin/textual run --dev src/tui.py
```

In dev mode, Textual watches `src/tui.py` for changes and reloads the CSS
automatically — you do not need to restart the app to see colour changes
take effect.
