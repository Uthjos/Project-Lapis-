# Project Lapis

A small, lightweight isometric rogue-lite built in Python with pygame.

**Website:** [project-lapis.onrender.com](https://project-lapis.onrender.com/)

Explore randomly generated stages, fight monsters, and collect gear. Each run builds a new map, so no two runs play the same.

## Features

- Isometric tile-based world with a follow camera and zoom
- Procedurally generated stages (Voronoi-based map generation)
- Real-time melee combat with mouse aiming
- Inventory and equipment system
- Animated player and enemy sprites
- Sound effects with saved audio settings
- Pause menu and main menu

## Download

The latest Windows build is available on the [Releases page](https://github.com/Uthjos/Project-Lapis-/releases/latest).

1. Download **ProjectLapis** from the **Assets** section of the latest release.
2. Extract the folder and run `ProjectLapis.exe`.

No Python installation is required.

> **Note:** The executable is not code-signed, so Windows SmartScreen may show a warning the first time it runs. Select **More info → Run anyway** to start the game.

## Running from Source

### Requirements

- Python 3.10 or newer
- The packages listed in `requirements.txt` (pygame-ce, pytest, ruff, pytest-cov, customtkinter, pillow)

### Installation

```bash
git clone https://github.com/Uthjos/Project-Lapis-.git
cd Project-Lapis-
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Running the Game

From the project root:

```bash
python src/main.py
```

## Controls

| Action           | Input            |
|------------------|------------------|
| Move             | W, A, S, D       |
| Attack           | Left mouse button (aims toward the cursor) |
| Zoom             | Mouse wheel      |
| Inventory        | I                |
| Pause / Back     | Esc              |
| Debug overlay    | F3               |

## Project Structure

```
Project-Lapis-/
├── src/
│   ├── main.py              # Entry point
│   ├── game_scene.py        # Main gameplay scene
│   ├── main_menu_scene.py   # Title menu
│   ├── animation/           # Sprite animation system
│   ├── animation_editor/    # Animation editing tool
│   ├── camera/              # Camera and zoom
│   ├── data_file_manage/    # Item data (JSON) and item editor
│   ├── iso_math/            # Isometric grid and tile set
│   ├── map_gen/             # Procedural stage generation
│   ├── object_class/        # Characters, enemies, items, inventory
│   ├── ui/                  # In-game UI
│   ├── ux/                  # Input mapping
│   └── assets/              # Sprites, tiles, audio, UI art
├── Server/                  # Multiplayer networking prototype
├── Design/                  # UML diagrams and design notes
├── test/                    # Test suite
├── website/                 # Download page
└── requirements.txt
```

## Testing

```bash
pytest
```

With coverage:

```bash
pytest --cov=src
```

Linting:

```bash
ruff check .
```

## Building a Release

Windows builds are packaged with [PyInstaller](https://pyinstaller.org/):

```bash
pip install pyinstaller
pyinstaller ProjectLapis.spec
```

The game is written to `dist/ProjectLapis/`. Zip that folder as `ProjectLapis` and attach it to a new release on GitHub.

## Roadmap

- Online multiplayer
- Cloud saves
- More enemy types and stage shapes
- Stage-to-stage progression

## Team

- Joseph Murtha
- Rocky Xiong
- Nasrudin Olaad
- Majid Farah

## Credits

- Sound effects: [Kenney Impact Sounds](https://kenney.nl/assets/impact-sounds) (CC0 1.0)
- Crypt Slime and Spider sprites are used under their respective asset licenses, included in their folders under `src/assets/sprites/`. These assets may not be redistributed on their own.
