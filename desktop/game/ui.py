"""Shared widgets and formatting so every screen looks the same."""
from ursina import Button, Entity, Text, camera, color, window

from .config import ACCENT, PANEL, TEXT


def format_time(seconds):
    if seconds is None:
        return "--:--.--"
    hundredths = int(round(seconds * 100))
    return f"{hundredths // 6000:02d}:{hundredths // 100 % 60:02d}.{hundredths % 100:02d}"


def ordinal(n):
    return f"{n}{ {1: 'ST', 2: 'ND', 3: 'RD'}.get(n, 'TH')}"


def panel(parent, position, scale, tint=PANEL, z=1):
    return Entity(parent=parent, model="quad", color=tint, scale=scale,
                  position=(position[0], position[1], z))


def label(parent, text, position=(0, 0), size=1.0, tint=TEXT, origin=(0, 0)):
    return Text(parent=parent, text=text, position=(position[0], position[1], -1),
                scale=size, color=tint, origin=origin)


def button(parent, text, position, on_click, primary=False, width=0.34, height=0.07):
    base = ACCENT if primary else color.rgb32(36, 46, 76)
    widget = Button(parent=parent, text=text, position=(position[0], position[1], -1),
                    scale=(width, height), color=base,
                    highlight_color=base.tint(0.15), pressed_color=base.tint(-0.15),
                    radius=0.18, on_click=on_click)
    widget.text_color = color.rgb32(20, 20, 28) if primary else TEXT
    return widget


def half_width():
    """Half of the screen width in UI units (height is always 1)."""
    return window.aspect_ratio / 2


def new_screen():
    return Entity(parent=camera.ui)
