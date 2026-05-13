#!/usr/bin/env python3
"""
Sentinel Worlds I: Future Magic Save Game Editor — TUI
Version: 0.8b
Author: Lee Hutchinson

Terminal UI for editing save game files from the 1989 MS-DOS game
"Sentinel Worlds I: Future Magic". Built with Textual.

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program. If not, see <https://www.gnu.org/licenses/>.
"""

import os
import argparse

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.message import Message
from textual.screen import Screen
from textual.theme import Theme
from textual.validation import Number
from textual.widgets import (
    Header, Footer, Tree, Static, Label, Input, Button, Select
)

# Handle imports for both pip-installed and direct execution
try:
    from src import main as main_module
    from src.main import load_save_game, save_game, validate_save_file, create_backup
    from src.inventory_constants import ITEM_NAMES, VALID_INVENTORY, VALID_ARMOR, VALID_WEAPONS
except ModuleNotFoundError:
    import main as main_module
    from main import load_save_game, save_game, validate_save_file, create_backup
    from inventory_constants import ITEM_NAMES, VALID_INVENTORY, VALID_ARMOR, VALID_WEAPONS

# ============================================================================
# THEME — EGA palette matching Sentinel Worlds I visuals
# Deep royal blue background, cyan text, green headers, yellow accent.
# ============================================================================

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

# ============================================================================
# TREE NODE DATA TAGS
# ============================================================================

NODE_PARTY_CASH     = "party_cash"
NODE_PARTY_SHIP     = "party_ship"
NODE_CREW_PROFILE   = "crew_profile"    # combined stats + abilities (matches game layout)
NODE_CREW_EQUIPMENT = "crew_equipment"

# ============================================================================
# FIELD DEFINITIONS
# ============================================================================

CHAR_FIELDS = [
    ("strength",   "strength"),
    ("stamina",    "stamina"),
    ("dexterity",  "dexterity"),
    ("comprehend", "comprehend"),
    ("charisma",   "charisma"),
]

# Split abilities into two visual columns, matching the in-game layout
ABILITY_FIELDS_A = [
    ("contact",    "contact"),
    ("edged",      "edged"),
    ("projectile", "projectile"),
    ("blaster",    "blaster"),
    ("tactics",    "tactics"),
    ("recon",      "recon"),
]
ABILITY_FIELDS_B = [
    ("atv_repair",  "atv repair"),
    ("gunnery",     "gunnery"),
    ("mining",      "mining"),
    ("athletics",   "athletics"),
    ("observation", "observation"),
    ("bribery",     "bribery"),
]
ABILITY_FIELDS = ABILITY_FIELDS_A + ABILITY_FIELDS_B

SHIP_FIELDS = [
    ("move",   "move"),
    ("target", "target"),
    ("engine", "engine"),
    ("laser",  "laser"),
]

CHAR_KEYS   = frozenset(k for k, _ in CHAR_FIELDS)
ABILITY_KEYS = frozenset(k for k, _ in ABILITY_FIELDS)

EMPTY_SLOT = 0xFF

# ============================================================================
# INTER-WIDGET MESSAGE
# ============================================================================

class ValueChanged(Message):
    """Posted by any editing panel when a field value is successfully written."""

# ============================================================================
# SHARED CSS — EGA-inspired palette applied across all panels.
#
# Quick tuning guide:
#   .section-header  — section title color/style (currently green, bold)
#   .col-field-label — stat/ability name labels (currently cyan)
#   .field-label     — labels in full-width panels (cash, ship)
#   Input            — numeric input box appearance
#   Input:focus      — active input border color
#   Input.-invalid   — out-of-range input border
#   Select           — dropdown appearance
# ============================================================================

APP_CSS = """
/* ── Overall layout ─────────────────────────────────────── */
Screen {
    background: $background;
}
Header {
    background: $background;
    color: $secondary;
    text-style: bold;
}
Footer {
    background: $surface;
    color: $primary;
}
#main-area {
    height: 1fr;
}

/* ── Navigation tree ────────────────────────────────────── */
#nav-tree {
    width: 26;
    background: $surface;
    border-right: solid $border-color;
    color: $primary;
    scrollbar-gutter: stable;
}
Tree .tree--highlight {
    background: $accent;
    color: $background;
    text-style: bold;
}
Tree .tree--cursor {
    background: $accent;
    color: $background;
}

/* ── Editor panel ───────────────────────────────────────── */
EditorPanel {
    width: 1fr;
    height: 1fr;
    background: $background;
    padding: 1 2;
}

/* ── Shared panel typography ────────────────────────────── */
.section-header {
    color: $secondary;
    text-style: bold;
    padding: 0 0 0 0;
}
.hint {
    color: $text-muted;
    padding: 1 0 0 0;
}

/* ── Full-width panel field rows (Cash, Ship) ───────────── */
.field-row {
    height: 3;
    align: left middle;
}
.field-label {
    width: 16;
    content-align: right middle;
    padding: 0 1 0 0;
    color: $primary;
}

/* ── Column-layout field rows (Profile panel) ───────────── */
.col-field-row {
    height: 3;
    align: left middle;
}
.col-field-label {
    width: 12;
    content-align: left middle;
    color: $primary;
}

/* ── Input fields ───────────────────────────────────────── */
Input {
    width: 10;
    background: $surface;
    color: white;
    border: tall $border-color;
}
Input:focus {
    border: tall $accent;
}
Input.-invalid {
    border: tall $error;
    color: $error;
}
Input.-valid {
    border: tall $border-color;
}

/* ── Select (dropdown) fields ───────────────────────────── */
Select {
    background: $surface;
    border: tall $border-color;
}
Select:focus {
    border: tall $accent;
}
SelectOverlay {
    background: $surface;
    border: tall $accent;
}

/* ── Buttons (file open dialog) ─────────────────────────── */
Button {
    background: $surface;
    color: $primary;
    border: tall $border-color;
}
Button:focus {
    border: tall $accent;
}
Button.-primary {
    background: $primary;
    color: $background;
    text-style: bold;
}
"""

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _num_input(value: int, max_val: int, field_id: str) -> Input:
    return Input(
        str(value),
        type="integer",
        validators=[Number(minimum=0, maximum=max_val)],
        id=field_id,
    )

def _item_options(valid_set: set) -> list[tuple[str, int]]:
    """Alphabetically sorted (label, code) list; Empty Slot always first."""
    opts = sorted(
        [(ITEM_NAMES.get(code, f"0x{code:02X}"), code) for code in valid_set],
        key=lambda t: t[0],
    )
    return [("Empty Slot", EMPTY_SLOT)] + opts

def _item_select(code: int, valid_set: set, widget_id: str) -> Select:
    return Select(
        _item_options(valid_set),
        value=code,
        allow_blank=False,
        id=widget_id,
    )

# ============================================================================
# CASH & LIGHT ENERGY PANEL
# ============================================================================

class CashEnergyPanel(Vertical):

    DEFAULT_CSS = "CashEnergyPanel { padding: 1 2; }"

    def compose(self) -> ComposeResult:
        data = main_module.save_game_data["party"]
        yield Label("Cash & Light Energy", classes="section-header")
        with Horizontal(classes="field-row"):
            yield Label("cash:", classes="field-label")
            yield _num_input(data["cash"], 655359, "cash")
        with Horizontal(classes="field-row"):
            yield Label("light energy:", classes="field-label")
            yield _num_input(data["light_energy"], 254, "light_energy")
        yield Label("cash max: 655,359  |  light energy max: 254", classes="hint")

    def on_input_changed(self, event: Input.Changed) -> None:
        if not (event.validation_result and event.validation_result.is_valid):
            return
        try:
            val = int(event.value)
        except ValueError:
            return
        if event.input.id == "cash":
            main_module.save_game_data["party"]["cash"] = val
        elif event.input.id == "light_energy":
            main_module.save_game_data["party"]["light_energy"] = val
        self.post_message(ValueChanged())

# ============================================================================
# SHIP SOFTWARE PANEL
# ============================================================================

class ShipSoftwarePanel(Vertical):

    DEFAULT_CSS = "ShipSoftwarePanel { padding: 1 2; }"

    def compose(self) -> ComposeResult:
        ship = main_module.save_game_data["ship"]
        yield Label("Ship Software", classes="section-header")
        for key, label in SHIP_FIELDS:
            with Horizontal(classes="field-row"):
                yield Label(f"{label}:", classes="field-label")
                yield _num_input(ship[key], 100, key)
        yield Label("all values max: 100", classes="hint")

    def on_input_changed(self, event: Input.Changed) -> None:
        if not (event.validation_result and event.validation_result.is_valid):
            return
        try:
            val = int(event.value)
        except ValueError:
            return
        if event.input.id in ("move", "target", "engine", "laser"):
            main_module.save_game_data["ship"][event.input.id] = val
            self.post_message(ValueChanged())

# ============================================================================
# CREW PROFILE PANEL
# Three-column layout matching the in-game character profile screen:
#   Left: HP + Characteristics  |  Centre: Skills col A  |  Right: Skills col B
# ============================================================================

class CrewProfilePanel(Vertical):

    DEFAULT_CSS = """
    CrewProfilePanel {
        padding: 1 2;
    }
    #hp-row {
        height: 3;
        align: left middle;
        margin-bottom: 1;
    }
    #hp-label {
        width: 20;
        content-align: left middle;
        color: $secondary;
        text-style: bold;
    }
    #stats-grid {
        height: auto;
    }
    #col-chars, #col-ab-a, #col-ab-b {
        width: 1fr;
        padding-right: 1;
    }
    """

    def __init__(self, crew_num: int, **kwargs):
        super().__init__(**kwargs)
        self.crew_num = crew_num

    def compose(self) -> ComposeResult:
        crew  = main_module.save_game_data["crew"][self.crew_num]
        chars = crew["characteristics"]
        ab    = crew["abilities"]
        name  = crew["name"].strip() or f"Crew Member {self.crew_num}"

        yield Label(f"{name}", classes="section-header")

        # HP — full-width row above the column grid
        with Horizontal(id="hp-row"):
            yield Label("health status —", id="hp-label")
            yield _num_input(crew["hp"], 125, "hp")
            yield Label("  hit points  (max 125)", classes="hint")

        # Three-column grid
        with Horizontal(id="stats-grid"):

            # Left column: Characteristics
            with Vertical(id="col-chars"):
                yield Label("Characteristics —", classes="section-header")
                for key, label in CHAR_FIELDS:
                    with Horizontal(classes="col-field-row"):
                        yield Label(label, classes="col-field-label")
                        yield _num_input(chars[key], 254, key)

            # Centre column: Skills A (contact → recon)
            with Vertical(id="col-ab-a"):
                yield Label("Skills —", classes="section-header")
                for key, label in ABILITY_FIELDS_A:
                    with Horizontal(classes="col-field-row"):
                        yield Label(label, classes="col-field-label")
                        yield _num_input(ab[key], 254, key)

            # Right column: Skills B (gunnery → bribery)
            with Vertical(id="col-ab-b"):
                yield Label("", classes="section-header")   # spacer to align rows
                for key, label in ABILITY_FIELDS_B:
                    with Horizontal(classes="col-field-row"):
                        yield Label(label, classes="col-field-label")
                        yield _num_input(ab[key], 254, key)

        yield Label("characteristics/skills max: 254", classes="hint")

    def on_input_changed(self, event: Input.Changed) -> None:
        if not (event.validation_result and event.validation_result.is_valid):
            return
        try:
            val = int(event.value)
        except ValueError:
            return
        crew = main_module.save_game_data["crew"][self.crew_num]
        fid  = event.input.id
        if fid == "hp":
            crew["hp"] = val
        elif fid in CHAR_KEYS:
            crew["characteristics"][fid] = val
        elif fid in ABILITY_KEYS:
            crew["abilities"][fid] = val
        else:
            return
        self.post_message(ValueChanged())

# ============================================================================
# CREW EQUIPMENT PANEL
# Two-column layout matching the in-game inventory screen:
#   Left: Equipped + On-Hand Weapons + Armor  |  Right: Items in Backpack
# ============================================================================

class CrewEquipmentPanel(Horizontal):

    DEFAULT_CSS = """
    CrewEquipmentPanel {
        padding: 1 2;
        height: auto;
    }
    #eq-left, #eq-right {
        width: 1fr;
        padding-right: 2;
        height: auto;
    }
    .eq-field-row {
        height: auto;
        padding-bottom: 1;
    }
    .eq-label {
        width: 10;
        content-align: left middle;
        color: $primary;
    }
    CrewEquipmentPanel Select {
        width: 1fr;
    }
    """

    def __init__(self, crew_num: int, **kwargs):
        super().__init__(**kwargs)
        self.crew_num = crew_num

    def compose(self) -> ComposeResult:
        crew = main_module.save_game_data["crew"][self.crew_num]
        name = crew["name"].strip() or f"Crew Member {self.crew_num}"
        eq   = crew["equipment"]

        # Left column: equipped items + on-hand weapons
        with Vertical(id="eq-left"):
            yield Label(f"{name} — Equipment", classes="section-header")

            yield Label("Equipped —", classes="section-header")
            with Horizontal(classes="eq-field-row"):
                yield Label("armor:", classes="eq-label")
                yield _item_select(eq["armor"], VALID_ARMOR, "armor")
            with Horizontal(classes="eq-field-row"):
                yield Label("weapon:", classes="eq-label")
                yield _item_select(eq["weapon"], VALID_WEAPONS, "weapon")

            yield Label("Weaponry —", classes="section-header")
            for i in range(3):
                with Horizontal(classes="eq-field-row"):
                    yield Label(f"({i + 1})", classes="eq-label")
                    yield _item_select(eq["onhand_weapons"][i], VALID_WEAPONS, f"onhand_{i}")

        # Right column: backpack inventory
        with Vertical(id="eq-right"):
            yield Label("")                                          # spacer for alignment
            yield Label("Items in Backpack —", classes="section-header")
            for i in range(8):
                with Horizontal(classes="eq-field-row"):
                    yield Label(f"({i + 1})", classes="eq-label")
                    yield _item_select(eq["inventory"][i], VALID_INVENTORY, f"inv_{i}")

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.value is Select.BLANK:
            return
        val = int(event.value)
        fid = event.select.id
        eq  = main_module.save_game_data["crew"][self.crew_num]["equipment"]

        if fid == "armor":
            eq["armor"] = val
        elif fid == "weapon":
            eq["weapon"] = val
        elif fid and fid.startswith("onhand_"):
            eq["onhand_weapons"][int(fid[-1])] = val
        elif fid and fid.startswith("inv_"):
            eq["inventory"][int(fid[-1])] = val
        else:
            return
        self.post_message(ValueChanged())

# ============================================================================
# FILE OPEN SCREEN (modal)
# ============================================================================

class FileOpenScreen(Screen):

    CSS = """
    FileOpenScreen {
        align: center middle;
    }
    #dialog {
        width: 60;
        height: auto;
        border: solid $accent;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label {
        margin-bottom: 1;
        color: $secondary;
        text-style: bold;
    }
    #dialog Input {
        margin-bottom: 1;
        width: 1fr;
        color: white;
    }
    #buttons {
        layout: horizontal;
        height: auto;
        align: right middle;
    }
    #buttons Button {
        margin-left: 1;
    }
    """

    BINDINGS = [("escape", "dismiss(None)", "Cancel")]

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("Enter path to save file (gameX.fm):")
            yield Input(placeholder="e.g. test_data/gamea.fm", id="path-input")
            with Horizontal(id="buttons"):
                yield Button("Open", variant="primary", id="btn-open")
                yield Button("Cancel", id="btn-cancel")

    def on_mount(self) -> None:
        self.query_one("#path-input", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-open":
            path = self.query_one("#path-input", Input).value.strip()
            self.dismiss(path if path else None)
        else:
            self.dismiss(None)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        path = event.value.strip()
        self.dismiss(path if path else None)

# ============================================================================
# EDITOR PANEL — right-side content area, dynamically swaps child widget
# ============================================================================

class EditorPanel(ScrollableContainer):

    DEFAULT_CSS = """
    EditorPanel {
        width: 1fr;
        height: 1fr;
        background: $background;
        padding: 1 2;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("Open a save file to begin  (Ctrl+O)", id="panel-placeholder")

    def show_text(self, text: str) -> None:
        for child in list(self.children):
            child.remove()
        self.mount(Static(text))

    def load_panel(self, widget) -> None:
        for child in list(self.children):
            child.remove()
        self.mount(widget)

# ============================================================================
# MAIN APPLICATION
# ============================================================================

class SWEditorApp(App):

    TITLE = "Sentinel Worlds I Editor"
    SUB_TITLE = "No file loaded"

    CSS = APP_CSS

    BINDINGS = [
        Binding("ctrl+o", "open_file", "Open"),
        Binding("ctrl+s", "save_file", "Save"),
        Binding("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self, filepath: str | None = None):
        super().__init__()
        self.register_theme(SW_THEME)
        self.theme = "sentinel-worlds"
        self._initial_filepath = filepath
        self.current_file: str | None = None
        self.has_changes: bool = False

    # ------------------------------------------------------------------
    # Composition & startup
    # ------------------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="main-area"):
            yield Tree("Navigation", id="nav-tree")
            yield EditorPanel(id="editor-panel")
        yield Footer()

    def on_mount(self) -> None:
        self._build_tree()
        if self._initial_filepath:
            self._load_file(self._initial_filepath)

    # ------------------------------------------------------------------
    # Tree construction
    # ------------------------------------------------------------------

    def _build_tree(self) -> None:
        tree = self.query_one("#nav-tree", Tree)
        tree.root.expand()

        party = tree.root.add("Party", expand=True)
        party.add_leaf("Cash & Light Energy", data=NODE_PARTY_CASH)
        party.add_leaf("Ship Software",       data=NODE_PARTY_SHIP)

        crew_branch = tree.root.add("Crew", expand=True)
        for i in range(1, 6):
            member = crew_branch.add(f"Crew Member {i}", expand=False)
            member.add_leaf("Profile",   data=(NODE_CREW_PROFILE,   i))
            member.add_leaf("Equipment", data=(NODE_CREW_EQUIPMENT,  i))

    def _refresh_crew_names(self) -> None:
        tree = self.query_one("#nav-tree", Tree)
        crew_branch = list(tree.root.children)[1]
        for i, node in enumerate(crew_branch.children, start=1):
            node.set_label(self._crew_display_name(i))

    def _crew_display_name(self, crew_num: int) -> str:
        try:
            name = main_module.save_game_data["crew"][crew_num]["name"].strip()
            return name if name else f"Crew Member {crew_num}"
        except (KeyError, AttributeError):
            return f"Crew Member {crew_num}"

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def _load_file(self, filepath: str) -> None:
        filepath = os.path.expanduser(filepath)
        valid, error = validate_save_file(filepath)
        if not valid:
            self.query_one("#editor-panel", EditorPanel).show_text(f"Error: {error}")
            return

        create_backup(filepath)
        main_module.save_game_data = load_save_game(filepath)
        self.current_file  = filepath
        self.has_changes   = False
        self.sub_title     = os.path.basename(filepath)
        self._refresh_crew_names()
        self.query_one("#editor-panel", EditorPanel).show_text(
            f"Loaded {os.path.basename(filepath)}\n\n"
            "Select an item in the tree to begin editing."
        )

    def action_open_file(self) -> None:
        def handle_result(path: str | None) -> None:
            if path:
                self._load_file(path)
        self.push_screen(FileOpenScreen(), handle_result)

    def action_save_file(self) -> None:
        if not self.current_file or not main_module.save_game_data:
            self.notify("No file loaded.", severity="warning")
            return
        try:
            save_game(self.current_file)
            self.has_changes = False
            self.sub_title   = os.path.basename(self.current_file)
        except Exception as e:
            self.notify(f"Save failed: {e}", severity="error")

    # ------------------------------------------------------------------
    # Dirty-state tracking
    # ------------------------------------------------------------------

    @on(ValueChanged)
    def handle_value_changed(self) -> None:
        if not self.has_changes:
            self.has_changes = True
            self.sub_title   = os.path.basename(self.current_file) + " ●"

    # ------------------------------------------------------------------
    # Tree navigation
    # ------------------------------------------------------------------

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        data = event.node.data
        if data is None:
            return

        panel = self.query_one("#editor-panel", EditorPanel)

        if not main_module.save_game_data:
            panel.show_text("No save file loaded. Press Ctrl+O to open one.")
            return

        if data == NODE_PARTY_CASH:
            panel.load_panel(CashEnergyPanel())
        elif data == NODE_PARTY_SHIP:
            panel.load_panel(ShipSoftwarePanel())
        elif isinstance(data, tuple):
            kind, crew_num = data
            if kind == NODE_CREW_PROFILE:
                panel.load_panel(CrewProfilePanel(crew_num))
            elif kind == NODE_CREW_EQUIPMENT:
                panel.load_panel(CrewEquipmentPanel(crew_num))

# ============================================================================
# ENTRY POINT
# ============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Sentinel Worlds I Save Game Editor (TUI)"
    )
    parser.add_argument(
        "filepath", nargs="?",
        help="Path to save game file (gameX.fm). Omit to open via Ctrl+O."
    )
    args = parser.parse_args()
    SWEditorApp(filepath=args.filepath).run()


if __name__ == "__main__":
    main()
