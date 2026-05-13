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

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, ScrollableContainer
from textual.screen import Screen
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
# Leaf nodes carry a data value that identifies which panel to display.
# Tuples are used where the crew number is also needed.
# ============================================================================

NODE_PARTY_CASH     = "party_cash"
NODE_PARTY_SHIP     = "party_ship"
NODE_CREW_STATS     = "crew_stats"
NODE_CREW_ABILITIES = "crew_abilities"
NODE_CREW_EQUIPMENT = "crew_equipment"

# ============================================================================
# FILE OPEN SCREEN (modal)
# A simple overlay that accepts a file path from the user.
# ============================================================================

class FileOpenScreen(Screen):
    """Modal screen that prompts the user to enter a save file path."""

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
# The right-side content area. In Stage 1 this is a simple static display;
# later stages will replace its content with real editing widgets.
# ============================================================================

class EditorPanel(ScrollableContainer):
    """Right-side panel; displays context-sensitive content for the selected node."""

    DEFAULT_CSS = """
    EditorPanel {
        width: 1fr;
        height: 1fr;
        padding: 1 2;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("Open a save file to begin (Ctrl+O).", id="panel-content")

    def show(self, text: str) -> None:
        self.query_one("#panel-content", Static).update(text)


# ============================================================================
# MAIN APPLICATION
# ============================================================================

class SWEditorApp(App):
    """Sentinel Worlds I Save Game Editor — terminal UI."""

    TITLE = "Sentinel Worlds I Editor"
    SUB_TITLE = "No file loaded"

    CSS = """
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
        """Construct the full navigation tree. Crew names are placeholders
        until a file is loaded; call _refresh_crew_names() after loading."""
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
        """Update crew member branch labels from loaded save data."""
        tree = self.query_one("#nav-tree", Tree)
        # root children: index 0 = Party, index 1 = Crew
        crew_branch = list(tree.root.children)[1]
        for i, node in enumerate(crew_branch.children, start=1):
            node.set_label(self._crew_display_name(i))

    def _crew_display_name(self, crew_num: int) -> str:
        """Return the crew member's name from save data, or a fallback."""
        try:
            name = main_module.save_game_data['crew'][crew_num]['name'].strip()
            return name if name else f"Crew Member {crew_num}"
        except (KeyError, AttributeError):
            return f"Crew Member {crew_num}"

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def _load_file(self, filepath: str) -> None:
        """Validate, backup, and load a save file. Updates UI on success."""
        filepath = os.path.expanduser(filepath)
        valid, error = validate_save_file(filepath)
        if not valid:
            self.query_one("#editor-panel", EditorPanel).show(f"[red]Error:[/red] {error}")
            return

        create_backup(filepath)
        main_module.save_game_data = load_save_game(filepath)
        self.current_file = filepath
        self.has_changes = False
        self.sub_title = os.path.basename(filepath)
        self._refresh_crew_names()
        self.query_one("#editor-panel", EditorPanel).show(
            f"Loaded [bold]{os.path.basename(filepath)}[/bold]\n\n"
            "Select an item in the tree to begin editing."
        )

    def action_open_file(self) -> None:
        """Ctrl+O — present the file open dialog."""
        def handle_result(path: str | None) -> None:
            if path:
                self._load_file(path)

        self.push_screen(FileOpenScreen(), handle_result)

    def action_save_file(self) -> None:
        """Ctrl+S — write changes to disk."""
        if not self.current_file or not main_module.save_game_data:
            self.query_one("#editor-panel", EditorPanel).show(
                "No file loaded. Press Ctrl+O to open a save file."
            )
            return
        try:
            save_game(self.current_file)
            self.has_changes = False
            self.sub_title = os.path.basename(self.current_file)
        except Exception as e:
            self.query_one("#editor-panel", EditorPanel).show(f"[red]Save failed:[/red] {e}")

    # ------------------------------------------------------------------
    # Tree navigation
    # ------------------------------------------------------------------

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        """Respond to the user selecting a leaf node in the navigation tree."""
        data = event.node.data
        if data is None:
            return  # Branch node selected — nothing to show yet

        panel = self.query_one("#editor-panel", EditorPanel)

        if not main_module.save_game_data:
            panel.show("No save file loaded. Press Ctrl+O to open one.")
            return

        self._show_panel(panel, data)

    def _show_panel(self, panel: EditorPanel, data) -> None:
        """Dispatch to the correct panel renderer based on the node's data tag."""
        if data == NODE_PARTY_CASH:
            panel.show(
                "[bold]Party — Cash & Light Energy[/bold]\n\n"
                f"Cash:         {main_module.save_game_data['party']['cash']:,}\n"
                f"Light Energy: {main_module.save_game_data['party']['light_energy']}\n\n"
                "(editing widgets coming in next stage)"
            )
        elif data == NODE_PARTY_SHIP:
            ship = main_module.save_game_data['ship']
            panel.show(
                "[bold]Ship Software[/bold]\n\n"
                f"Move:   {ship['move']}\n"
                f"Target: {ship['target']}\n"
                f"Engine: {ship['engine']}\n"
                f"Laser:  {ship['laser']}\n\n"
                "(editing widgets coming in next stage)"
            )
        elif isinstance(data, tuple):
            kind, crew_num = data
            name = self._crew_display_name(crew_num)
            if kind == NODE_CREW_STATS:
                chars = main_module.save_game_data['crew'][crew_num]['characteristics']
                hp    = main_module.save_game_data['crew'][crew_num]['hp']
                panel.show(
                    f"[bold]{name} — Stats & HP[/bold]\n\n"
                    f"HP:          {hp}\n"
                    f"Strength:    {chars['strength']}\n"
                    f"Stamina:     {chars['stamina']}\n"
                    f"Dexterity:   {chars['dexterity']}\n"
                    f"Comprehend:  {chars['comprehend']}\n"
                    f"Charisma:    {chars['charisma']}\n\n"
                    "(editing widgets coming in next stage)"
                )
            elif kind == NODE_CREW_ABILITIES:
                ab = main_module.save_game_data['crew'][crew_num]['abilities']
                lines = "\n".join(f"{k.title():15} {v}" for k, v in ab.items())
                panel.show(f"[bold]{name} — Abilities[/bold]\n\n{lines}\n\n(editing coming in next stage)")
            elif kind == NODE_CREW_EQUIPMENT:
                eq   = main_module.save_game_data['crew'][crew_num]['equipment']
                armor  = ITEM_NAMES.get(eq['armor'],  f"0x{eq['armor']:02X}")
                weapon = ITEM_NAMES.get(eq['weapon'], f"0x{eq['weapon']:02X}")
                onhand = [ITEM_NAMES.get(c, f"0x{c:02X}") for c in eq['onhand_weapons']]
                inv    = [ITEM_NAMES.get(c, f"0x{c:02X}") for c in eq['inventory']]
                inv_lines   = "\n".join(f"  Slot {i+1}: {n}" for i, n in enumerate(inv))
                panel.show(
                    f"[bold]{name} — Equipment[/bold]\n\n"
                    f"Armor:    {armor}\n"
                    f"Weapon:   {weapon}\n"
                    f"On-hand:  {', '.join(onhand)}\n\n"
                    f"Inventory:\n{inv_lines}\n\n"
                    "(editing widgets coming in next stage)"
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
