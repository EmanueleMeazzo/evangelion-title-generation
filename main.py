import base64
import io

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# Default canvas dimensions (16:9 @ 1920x1080)
DEFAULT_W = 1920
DEFAULT_H = 1080

# Default Y positions as percentage of canvas height
DEFAULT_TOP_Y = 6.667
DEFAULT_MID_Y = 21.926
DEFAULT_BOT_Y = 35.852
DEFAULT_EP_Y = 62.963
DEFAULT_TITLE_Y = 78.519

# Squash factors
TOP_SQUASH = 0.62
MID_SQUASH = 0.62
BOT_SQUASH = 1.0
EP_SQUASH = 0.76
TITLE_SQUASH = 0.74

# Default colors
DEFAULT_BG_COLOR = "#000000"
DEFAULT_TEXT_COLOR = "#ffffff"
DEFAULT_GLOW_COLOR = "#ffa500"

GLOW_BLUR_RADIUS = 6
FINAL_BLUR_RADIUS = 1


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _load_font(family: str, size: int) -> ImageFont.FreeTypeFont:
    candidates = {
        "times": ["timesbd.ttf", "Times New Roman Bold.ttf", "times.ttf", "Times New Roman.ttf"],
        "arial": ["arialbd.ttf", "Arial Bold.ttf", "arial.ttf", "Arial.ttf"],
    }
    for name in candidates.get(family, [family]):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def _get_fonts(canvas_h: int):
    return {
        "sm_head": _load_font("times", int(canvas_h * 0.188)),
        "lg_head": _load_font("times", int(canvas_h * 0.308)),
        "ep": _load_font("arial", int(canvas_h * 0.095)),
        "title": _load_font("times", int(canvas_h * 0.095)),
    }


def _draw_squashed_text(
    canvas: Image.Image,
    text: str,
    y: int,
    font: ImageFont.FreeTypeFont,
    squash: float,
    align: str,
    left_margin: int,
    right_boundary: int,
    max_width: int,
    text_color: tuple[int, int, int],
    glow_color: tuple[int, int, int],
):
    if not text.strip():
        return

    lines = text.split("\n")
    m_width = int(font.getlength("M"))

    for i, line in enumerate(lines):
        if not line.strip():
            continue
        line_y = y + i * m_width

        natural_w = int(font.getlength(line))
        if natural_w <= 0:
            continue

        if natural_w * squash >= max_width:
            target_w = max_width
        else:
            target_w = int(natural_w * squash)

        ascent, descent = font.getmetrics()
        text_h = ascent + descent

        pad = GLOW_BLUR_RADIUS * 3
        tmp_w = natural_w + pad * 2 + 20
        tmp_h = text_h + pad * 2
        tmp = Image.new("RGBA", (tmp_w, tmp_h), (0, 0, 0, 0))
        tmp_draw = ImageDraw.Draw(tmp)

        tmp_draw.text((pad, pad), line, font=font, fill=(*glow_color, 200), anchor="lt")
        glow_layer = tmp.filter(ImageFilter.GaussianBlur(radius=GLOW_BLUR_RADIUS))

        glow_draw = ImageDraw.Draw(glow_layer)
        glow_draw.text((pad, pad), line, font=font, fill=(*text_color, 255), anchor="lt")

        scale_x = target_w / natural_w if natural_w > 0 else 1
        scaled_w = int(tmp_w * scale_x)
        scaled_pad = int(pad * scale_x)
        squashed = glow_layer.resize((scaled_w, tmp_h), Image.LANCZOS)

        if align == "right":
            x = right_boundary - target_w - scaled_pad
        elif align == "center":
            x = (left_margin + right_boundary) // 2 - target_w // 2 - scaled_pad
        else:
            x = left_margin - scaled_pad

        canvas.paste(squashed, (x, line_y - pad), squashed)


def generate_image(
    top_text: str = "NEON GENESIS",
    mid_text: str = "EVANGELION",
    bot_text: str = "EPISODE",
    ep_text: str = "EPISODE:26",
    title_text: str = "Take care of yourself.",
    title_align: str = "left",
    canvas_w: int = DEFAULT_W,
    canvas_h: int = DEFAULT_H,
    bg_color: str = DEFAULT_BG_COLOR,
    text_color: str = DEFAULT_TEXT_COLOR,
    glow_color: str = DEFAULT_GLOW_COLOR,
    top_y_pct: float = DEFAULT_TOP_Y,
    mid_y_pct: float = DEFAULT_MID_Y,
    bot_y_pct: float = DEFAULT_BOT_Y,
    ep_y_pct: float = DEFAULT_EP_Y,
    title_y_pct: float = DEFAULT_TITLE_Y,
) -> bytes:
    bg_rgb = _hex_to_rgb(bg_color)
    text_rgb = _hex_to_rgb(text_color)
    glow_rgb = _hex_to_rgb(glow_color)

    left_margin = canvas_w // 15
    right_boundary = canvas_w - left_margin
    max_width = right_boundary - left_margin

    top_y = int(canvas_h * top_y_pct / 100)
    mid_y = int(canvas_h * mid_y_pct / 100)
    bot_y = int(canvas_h * bot_y_pct / 100)
    ep_y = int(canvas_h * ep_y_pct / 100)
    title_y = int(canvas_h * title_y_pct / 100)

    img = Image.new("RGB", (canvas_w, canvas_h), bg_rgb)
    fonts = _get_fonts(canvas_h)

    draw_args = dict(
        left_margin=left_margin,
        right_boundary=right_boundary,
        max_width=max_width,
        text_color=text_rgb,
        glow_color=glow_rgb,
    )

    _draw_squashed_text(img, top_text.upper(), top_y, fonts["sm_head"], TOP_SQUASH, "left", **draw_args)
    _draw_squashed_text(img, mid_text.upper(), mid_y, fonts["sm_head"], MID_SQUASH, "left", **draw_args)
    _draw_squashed_text(img, bot_text.upper(), bot_y, fonts["lg_head"], BOT_SQUASH, "left", **draw_args)
    _draw_squashed_text(img, ep_text.upper(), ep_y, fonts["ep"], EP_SQUASH, "left", **draw_args)
    _draw_squashed_text(img, title_text, title_y, fonts["title"], TITLE_SQUASH, title_align, **draw_args)

    img = img.filter(ImageFilter.GaussianBlur(radius=FINAL_BLUR_RADIUS))

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _safe_int(val, default: int) -> int:
    try:
        v = int(val)
        return v if v > 0 else default
    except (ValueError, TypeError):
        return default


def _safe_float(val, default: float) -> float:
    try:
        v = float(val)
        return v if 0 <= v <= 100 else default
    except (ValueError, TypeError):
        return default


def _safe_color(val, default: str) -> str:
    if isinstance(val, str) and len(val) == 7 and val.startswith("#"):
        try:
            int(val[1:], 16)
            return val
        except ValueError:
            pass
    return default


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            data = await ws.receive_json()
            png_bytes = generate_image(
                top_text=data.get("topText", "NEON GENESIS"),
                mid_text=data.get("midText", "EVANGELION"),
                bot_text=data.get("botText", "EPISODE"),
                ep_text=data.get("epText", "EPISODE:26"),
                title_text=data.get("titleText", "Take care of yourself."),
                title_align=data.get("titleAlign", "left"),
                canvas_w=_safe_int(data.get("canvasW"), DEFAULT_W),
                canvas_h=_safe_int(data.get("canvasH"), DEFAULT_H),
                bg_color=_safe_color(data.get("bgColor"), DEFAULT_BG_COLOR),
                text_color=_safe_color(data.get("textColor"), DEFAULT_TEXT_COLOR),
                glow_color=_safe_color(data.get("glowColor"), DEFAULT_GLOW_COLOR),
                top_y_pct=_safe_float(data.get("topYPct"), DEFAULT_TOP_Y),
                mid_y_pct=_safe_float(data.get("midYPct"), DEFAULT_MID_Y),
                bot_y_pct=_safe_float(data.get("botYPct"), DEFAULT_BOT_Y),
                ep_y_pct=_safe_float(data.get("epYPct"), DEFAULT_EP_Y),
                title_y_pct=_safe_float(data.get("titleYPct"), DEFAULT_TITLE_Y),
            )
            await ws.send_text(base64.b64encode(png_bytes).decode())
    except WebSocketDisconnect:
        pass
