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

import sys
import os
import argparse

from textual import on
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.message import Message
from textual.screen import Screen
from textual.validation import Number
from textual.widgets import (
    Header, Footer, Tree, Static, Label, Input, Button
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
# TREE NODE DATA TAGS
# ============================================================================

NODE_PARTY_CASH     = "party_cash"
NODE_PARTY_SHIP     = "party_ship"
NODE_CREW_STATS     = "crew_stats"
NODE_CREW_ABILITIES = "crew_abilities"
NODE_CREW_EQUIPMENT = "crew_equipment"

# ============================================================================
# FIELD DEFINITIONS (ordered for display)
# ============================================================================

CHAR_FIELDS = [
    ("strength",   "Strength"),
    ("stamina",    "Stamina"),
    ("dexterity",  "Dexterity"),
    ("comprehend", "Comprehend"),
    ("charisma",   "Charisma"),
]

ABILITY_FIELDS = [
    ("contact",     "Contact"),
    ("edged",       "Edged"),
    ("projectile",  "Projectile"),
    ("blaster",     "Blaster"),
    ("tactics",     "Tactics"),
    ("recon",       "Recon"),
    ("gunnery",     "Gunnery"),
    ("atv_repair",  "ATV Repair"),
    ("mining",      "Mining"),
    ("athletics",   "Athletics"),
    ("observation", "Observation"),
    ("bribery",     "Bribery"),
]

SHIP_FIELDS = [
    ("move",   "Move"),
    ("target", "Target"),
    ("engine", "Engine"),
    ("laser",  "Laser"),
]

# ============================================================================
# INTER-WIDGET MESSAGE
# Panels post this when a value is successfully validated and written.
# The App handles it to set the dirty flag and update the subtitle.
# ============================================================================

class ValueChanged(Message):
    """Posted by any editing panel when a field value changes."""


# ============================================================================
# SHARED CSS
# Applied at app level so all panels inherit it.
# ============================================================================

PANEL_CSS = """
.panel-title {
    text-style: bold;
    padding: 0 0 1 0;
    color: $text;
}
.field-row {
    height: 3;
    align: left middle;
}
.field-label {
    width: 18;
    content-align: right middle;
    padding: 0 1 0 0;
    color: $text-muted;
}
Input {
    width: 18;
}
Input.-invalid {
    border: tall $error;
}
Input.-valid {
    border: tall $success;
}
.hint {
    color: $text-disabled;
    padding: 1 0 0 0;
}
"""

# ============================================================================
# EDITING PANELS
# Each panel is a self-contained Widget that reads from main_module.save_game_data
# on compose, validates user input, and writes changes back to the same dict.
# A ValueChanged message is posted on every successful write.
# ============================================================================

def _num_input(value: int, max_val: int, field_id: str) -> Input:
    """Return a configured integer Input widget."""
    return Input(
        str(value),
        type="integer",
        validators=[Number(minimum=0, maximum=max_val)],
        id=field_id,
    )


class CashEnergyPanel(Vertical):
    """Editing panel for party-wide Cash and Light Energy."""

    DEFAULT_CSS = """
    CashEnergyPanel { padding: 1 2; }
    """

    def compose(self) -> ComposeResult:
        data = main_module.save_game_data["party"]
        yield Label("Cash & Light Energy", classes="panel-title")
        with Horizontal(classes="field-row"):
            yield Label("Cash:", classes="field-label")
            yield _num_input(data["cash"], 655359, "cash")
        with Horizontal(classes="field-row"):
            yield Label("Light Energy:", classes="field-label")
            yield _num_input(data["light_energy"], 254, "light_energy")
        yield Label("Cash max: 655,359  |  Light Energy max: 254", classes="hint")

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


class ShipSoftwarePanel(Vertical):
    """Editing panel for the four ship software values."""

    DEFAULT_CSS = """
    ShipSoftwarePanel { padding: 1 2; }
    """

    def compose(self) -> ComposeResult:
        ship = main_module.save_game_data["ship"]
        yield Label("Ship Software", classes="panel-title")
        for key, label in SHIP_FIELDS:
            with Horizontal(classes="field-row"):
                yield Label(f"{label}:", classes="field-label")
                yield _num_input(ship[key], 100, key)
        yield Label("All values max: 100", classes="hint")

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


class CrewStatsPanel(Vertical):
    """Editing panel for a crew member's HP and five characteristics."""

    DEFAULT_CSS = """
    CrewStatsPanel { padding: 1 2; }
    """

    def __init__(self, crew_num: int, **kwargs):
        super().__init__(**kwargs)
        self.crew_num = crew_num

    def compose(self) -> ComposeResult:
        crew = main_module.save_game_data["crew"][self.crew_num]
        name = crew["name"].strip() or f"Crew Member {self.crew_num}"
        yield Label(f"{name} — Stats & HP", classes="panel-title")

        with Horizontal(classes="field-row"):
            yield Label("HP:", classes="field-label")
            yield _num_input(crew["hp"], 125, "hp")

        yield Label("Characteristics", classes="panel-title")
        for key, label in CHAR_FIELDS:
            with Horizontal(classes="field-row"):
                yield Label(f"{label}:", classes="field-label")
                yield _num_input(crew["characteristics"][key], 254, key)

        yield Label("HP max: 125  |  Characteristics max: 254", classes="hint")

    def on_input_changed(self, event: Input.Changed) -> None:
        if not (event.validation_result and event.validation_result.is_valid):
            return
        try:
            val = int(event.value)
        except ValueError:
            return
        crew = main_module.save_game_data["crew"][self.crew_num]
        field = event.input.id
        if field == "hp":
            crew["hp"] = val
        elif field in {k for k, _ in CHAR_FIELDS}:
            crew["characteristics"][field] = val
        else:
            return
        self.post_message(ValueChanged())


class CrewAbilitiesPanel(Vertical):
    """Editing panel for a crew member's twelve abilities."""

    DEFAULT_CSS = """
    CrewAbilitiesPanel { padding: 1 2; }
    """

    def __init__(self, crew_num: int, **kwargs):
        super().__init__(**kwargs)
        self.crew_num = crew_num

    def compose(self) -> ComposeResult:
        crew = main_module.save_game_data["crew"][self.crew_num]
        name = crew["name"].strip() or f"Crew Member {self.crew_num}"
        yield Label(f"{name} — Abilities", classes="panel-title")
        for key, label in ABILITY_FIELDS:
            with Horizontal(classes="field-row"):
                yield Label(f"{label}:", classes="field-label")
                yield _num_input(crew["abilities"][key], 254, key)
        yield Label("All abilities max: 254", classes="hint")

    def on_input_changed(self, event: Input.Changed) -> None:
        if not (event.validation_result and event.validation_result.is_valid):
            return
        try:
            val = int(event.value)
        except ValueError:
            return
        field = event.input.id
        if field in {k for k, _ in ABILITY_FIELDS}:
            main_module.save_game_data["crew"][self.crew_num]["abilities"][field] = val
            self.post_message(ValueChanged())


# ============================================================================
# FILE OPEN SCREEN (modal)
# ============================================================================

class FileOpenScreen(Screen):
    """Modal overlay that prompts the user to enter a save file path."""

    CSS = """
    FileOpenScreen {
        align: center middle;
    }
    #dialog {
        width: 60;
        height: auto;
        border: solid $primary;
        background: $surface;
        padding: 1 2;
    }
    #dialog Label {
        margin-bottom: 1;
    }
    #dialog Input {
        margin-bottom: 1;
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
# EDITOR PANEL
# The right-side content area. Dynamically swaps its child widget based on
# the current tree selection.
# ============================================================================

class EditorPanel(ScrollableContainer):
    """Right-side panel; hosts whichever editing panel widget is currently active."""

    DEFAULT_CSS = """
    EditorPanel {
        width: 1fr;
        height: 1fr;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("Open a save file to begin (Ctrl+O).", id="panel-placeholder")

    def show_text(self, text: str) -> None:
        """Replace contents with a plain static message (for errors / welcome state)."""
        for child in list(self.children):
            child.remove()
        self.mount(Static(text))

    def load_panel(self, widget) -> None:
        """Replace contents with an editing panel widget."""
        for child in list(self.children):
            child.remove()
        self.mount(widget)


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class SWEditorApp(App):
    """Sentinel Worlds I Save Game Editor — terminal UI."""

    TITLE = "Sentinel Worlds I Editor"
    SUB_TITLE = "No file loaded"

    CSS = PANEL_CSS + """
    #main-area {
        height: 1fr;
    }
    #nav-tree {
        width: 30;
        border-right: solid $primary-darken-2;
        scrollbar-gutter: stable;
    }
    """

    BINDINGS = [
        Binding("ctrl+o", "open_file", "Open"),
        Binding("ctrl+s", "save_file", "Save"),
        Binding("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self, filepath: str | None = None):
        super().__init__()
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
        party.add_leaf("Ship Software", data=NODE_PARTY_SHIP)

        crew_branch = tree.root.add("Crew", expand=True)
        for i in range(1, 6):
            member = crew_branch.add(f"Crew Member {i}", expand=False)
            member.add_leaf("Stats & HP", data=(NODE_CREW_STATS, i))
            member.add_leaf("Abilities", data=(NODE_CREW_ABILITIES, i))
            member.add_leaf("Equipment", data=(NODE_CREW_EQUIPMENT, i))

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
        self.current_file = filepath
        self.has_changes = False
        self.sub_title = os.path.basename(filepath)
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
            self.query_one("#editor-panel", EditorPanel).show_text(
                "No file loaded. Press Ctrl+O to open a save file."
            )
            return
        try:
            save_game(self.current_file)
            self.has_changes = False
            self.sub_title = os.path.basename(self.current_file)
        except Exception as e:
            self.notify(f"Save failed: {e}", severity="error")

    # ------------------------------------------------------------------
    # Dirty-state tracking
    # ------------------------------------------------------------------

    @on(ValueChanged)
    def handle_value_changed(self) -> None:
        """Any editing panel posts ValueChanged; we track the dirty state here."""
        if not self.has_changes:
            self.has_changes = True
            self.sub_title = os.path.basename(self.current_file) + " ●"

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

        self._show_panel(panel, data)

    def _show_panel(self, panel: EditorPanel, data) -> None:
        if data == NODE_PARTY_CASH:
            panel.load_panel(CashEnergyPanel())
        elif data == NODE_PARTY_SHIP:
            panel.load_panel(ShipSoftwarePanel())
        elif isinstance(data, tuple):
            kind, crew_num = data
            if kind == NODE_CREW_STATS:
                panel.load_panel(CrewStatsPanel(crew_num))
            elif kind == NODE_CREW_ABILITIES:
                panel.load_panel(CrewAbilitiesPanel(crew_num))
            elif kind == NODE_CREW_EQUIPMENT:
                # Stage 3: equipment dropdowns
                panel.show_text(
                    f"{self._crew_display_name(crew_num)} — Equipment\n\n"
                    "(equipment editing coming in next stage)"
                )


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
