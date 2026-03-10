# EVA Title Card Generator

FastAPI app for generating Evangelion-style episode title cards with a live browser preview. The UI sends updates over a WebSocket and the server renders PNG images with Pillow in real time.

This project is useful if you want to:

- mock up episode cards quickly in the browser
- tune text layout, colors, and vertical positioning interactively
- reuse the rendering logic from Python for scripts or batch generation

## Samples

<p align="center">
	<img src="samples/sample01.png" alt="Sample title card 1" width="48%">
	<img src="samples/sample02.jpeg" alt="Sample title card 2" width="48%">
</p>

## Features

- Live preview with automatic reconnect over WebSocket
- Editable text for all major title card rows
- Adjustable title alignment: left, center, or right
- Configurable canvas size
- Custom background, text, and glow colors
- Per-row vertical position controls in percent of canvas height
- Server-side PNG generation via Pillow

## Tech Stack

- Python 3.13+
- FastAPI
- Uvicorn
- Jinja2
- Pillow

## Requirements

- Python 3.13 or newer
- A font environment that can resolve Times New Roman / Arial style fonts for the intended look

The renderer tries to load common Times and Arial font files first. If those fonts are not available, Pillow falls back to a default font, which will change the visual result.

## Quick Start

### Using uv

```powershell
uv sync
uv run uvicorn main:app --reload
```

Then open:

```text
http://127.0.0.1:8000
```

### Using venv + pip

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install fastapi "uvicorn[standard]" pillow jinja2
uvicorn main:app --reload
```

## How It Works

1. The browser loads the control panel from `/`.
2. Client-side JavaScript opens a WebSocket connection to `/ws`.
3. Any change to text, size, color, or positioning is debounced and sent to the server.
4. The server renders a fresh PNG with Pillow.
5. The image is returned as base64 and displayed immediately in the preview pane.

## UI Controls

The current interface exposes these settings:

- Top text
- Mid text
- Bottom text
- Episode label
- Title text
- Title alignment
- Canvas width and height
- Background color
- Text color
- Glow color
- Top, mid, bottom, episode, and title Y positions as percentages

Default canvas size is `1920x1080`.

## Programmatic Usage

You can also import the renderer directly and write the PNG bytes to disk:

```python
from main import generate_image

png_bytes = generate_image(
	top_text="NEON GENESIS",
	mid_text="EVANGELION",
	bot_text="EPISODE",
	ep_text="EPISODE:01",
	title_text="Angel Attack",
	title_align="center",
	canvas_w=1920,
	canvas_h=1080,
	bg_color="#000000",
	text_color="#ffffff",
	glow_color="#ffa500",
)

with open("title-card.png", "wb") as output_file:
	output_file.write(png_bytes)
```

## Project Layout

```text
.
|-- main.py
|-- pyproject.toml
|-- templates/
|   `-- index.html
`-- README.md
```

## Server Notes

- `main.py` contains both the FastAPI app and the Pillow-based rendering pipeline.
- The `generate_image()` function is the core rendering entry point.
- Input sanitization is minimal but present for integers, floats, and hex colors.
- The preview image is always returned as PNG bytes.

## Endpoints

- `GET /`: serves the HTML interface
- `WS /ws`: accepts generator settings and returns base64-encoded PNG data

## Known Limitations

- The exact output depends on available system fonts.
- Rendering is optimized for interactive use, not large batch jobs.
- There is no persistence layer, export history, or preset management yet.

## Development Ideas

- Add a download button in the UI
- Add preset themes and saved layouts
- Expose a REST endpoint for headless generation
- Package a CLI for batch rendering
