## Sentinel Worlds I: Future Magic save game editor
Version: 0.8 (Beta)

Author: Kinda Lee Hutchinson but really Claude.ai Code

This editor modifies save game files from the 1989 MS-DOS game "Sentinel Worlds I: Future Magic".

**Implementations available:**
- **macOS Native (Swift/SwiftUI)** - Native macOS application with modern UI
- **Python TUI (Cross-platform)** - Textual-based terminal UI (primary Python interface)
- **Python GUI (Cross-platform, legacy)** - Tkinter GUI for macOS/Linux/Windows
- **Python CLI (Cross-platform, legacy)** - Text menu interface

All versions can modify:
- Party cash and light energy
- Individual character stats, abilities, and inventory
- Ship software levels
- Crew member portraits (8 character faces)

---

## macOS Native Version (Swift/SwiftUI)

**Requirements:** macOS 13.0 (Ventura) or later

The native macOS application provides a modern SwiftUI interface with full feature parity to the Python version.

**Building from source:**
```bash
# Open the Xcode project
open SentinelWorldsEditor/SentinelWorldsEditor.xcodeproj

# Build and run in Xcode (Cmd+R)
# Or build from command line:
xcodebuild -project SentinelWorldsEditor/SentinelWorldsEditor.xcodeproj \
           -scheme SentinelWorldsEditor \
           -configuration Release
```

**Features:**
- Native macOS performance and look-and-feel
- Tree-based navigation with master-detail layout
- Real-time validation with visual feedback
- Full undo/redo support (Cmd+Z / Cmd+Shift+Z)
- Unsaved changes warnings
- Equipment selection via dropdown menus
- Keyboard shortcuts (Cmd+O, Cmd+S, Cmd+W, Cmd+Q)
- 37 unit tests for binary I/O and data validation

The compiled app can be found in Xcode's DerivedData folder after building.

---

## Python Version (Cross-Platform)

**Requirements:** Python 3.10 or later, plus `textual` (installed automatically via pip)

The Python version provides a Textual-based terminal UI (TUI) as its primary interface, with legacy CLI and Tkinter GUI interfaces also available.

### Installation

**Option 1: Install with pip (Recommended)**
```bash
# From the project directory
pip install .

# Or install directly from your Git repository
pip install git+https://github.com/code-a-saurus/SWEditor.git
```

After installation, you can run any version from anywhere:
```bash
# Terminal UI (primary interface — keyboard-driven, works in any terminal)
sw-editor-tui

# Graphical interface (window-based, legacy)
sw-editor-gui

# Command-line interface (text-based menu, legacy)
sw-editor path/to/gamea.fm
```

**Option 2: Run directly from source**
```bash
# Terminal UI
python3 src/tui.py

# Graphical interface
python3 src/gui.py

# Command-line interface
python3 src/main.py path/to/gamea.fm
```

### Python Usage

You need to provide your own Sentinel Worlds I save game files (gameX.fm where X = A-Z).

#### Terminal UI (Recommended)

Launch the TUI for a keyboard-driven full-screen interface that works in any terminal:
```bash
sw-editor-tui
# or if running from source:
python3 src/tui.py
```

**TUI Features:**
- Full-screen terminal interface built with Textual
- Keyboard-driven navigation (no mouse required, mouse supported)
- Tree-based navigation of all save game elements
- Inline editing with validation
- Equipment selection via dropdown menus
- Unsaved changes tracking
- Automatic backup creation before any changes

#### Legacy Interfaces

The Tkinter GUI (`sw-editor-gui`) and text-menu CLI (`sw-editor path/to/gamea.fm`) remain
available but are no longer the primary supported interfaces.

### Python Uninstallation

If you installed the Python version with pip:
```bash
pip uninstall sentinel-worlds-editor
```

---

## License

Both the Swift and Python implementations are licensed under the GNU General Public License v3.0 or later. See the LICENSE file for details.