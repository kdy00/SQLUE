"""Colors, fonts and ttk styles for the SQLUE window (butter + pastel).

Only look-and-feel lives here. No game logic.
"""

import tkinter.font as tkfont
from tkinter import ttk
from types import SimpleNamespace

BG = "#fff9e8"  # window background (butter cream)
PANEL = "#ffefb8"  # left panel background (butter)
CARD = "#fffdf6"  # input and table background
ROW_ALT = "#fff3cf"  # every second table row
HEADER = "#ffe28a"  # table header, small buttons
SELECT = "#ffd9df"  # selected table row (pastel pink)
BORDER = "#f0d58a"  # thin borders
ACCENT = "#ffcf5c"  # button background
ACCENT_DARK = "#f5bb35"  # button hover, tab underline, bubble border, focus border
TITLE = "#d99100"  # the big SQLUE title
LABEL = "#8a5a12"  # small headings and active tab
TEXT = "#4a3b2a"
MUTED = "#a08c6a"
OK = "#2f9e6b"
ERROR = "#e0566b"
BUBBLE_BG = "#fffefb"
BUBBLE_TEXT = "#4a3b2a"
BUBBLE_TITLE = "#c27a00"

# The first family that exists on the computer is used.
_UI_FONTS = ("Malgun Gothic", "Apple SD Gothic Neo", "Segoe UI", "Noto Sans CJK KR", "DejaVu Sans")
_MONO_FONTS = ("Consolas", "Menlo", "DejaVu Sans Mono", "Courier New")
_TITLE_FONTS = ("Georgia", "Noto Serif", "DejaVu Serif", "Times New Roman")


def _pick(root, candidates):
    available = set(tkfont.families(root))
    for name in candidates:
        if name in available:
            return name
    return tkfont.nametofont("TkDefaultFont").actual("family")


def load_fonts(root):
    """Create the fonts used by the window (needs a Tk root)."""
    ui, mono, title = (_pick(root, f) for f in (_UI_FONTS, _MONO_FONTS, _TITLE_FONTS))

    def font(family, size, weight="normal"):
        return tkfont.Font(root=root, family=family, size=size, weight=weight)

    return SimpleNamespace(
        ui=font(ui, 10),
        ui_bold=font(ui, 10, "bold"),
        label=font(ui, 9, "bold"),
        heading=font(ui, 14, "bold"),
        small=font(ui, 9),
        mono=font(mono, 11),
        title=font(title, 24, "bold"),
    )


def apply_style(root):
    """Set the ttk styles (table, buttons, scrollbars) and the window color."""
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")  # the only built-in theme that allows custom colors

    style.configure(
        "Sqlue.Treeview",
        background=CARD, fieldbackground=CARD, foreground=TEXT,
        rowheight=26, borderwidth=0, relief="flat",
        bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
    )
    style.map(
        "Sqlue.Treeview",
        background=[("selected", SELECT)], foreground=[("selected", TEXT)],
    )
    style.configure(
        "Sqlue.Treeview.Heading",
        background=HEADER, foreground=LABEL, relief="flat", borderwidth=0,
        padding=(8, 6),
    )
    style.map("Sqlue.Treeview.Heading", background=[("active", HEADER)])

    style.configure(
        "Gold.TButton",
        background=ACCENT, foreground=TEXT, borderwidth=0, focusthickness=0,
        padding=(18, 6),
    )
    style.map("Gold.TButton", background=[("active", ACCENT_DARK), ("pressed", ACCENT_DARK)])

    for orient in ("Vertical", "Horizontal"):
        style.configure(
            f"Sqlue.{orient}.TScrollbar",
            background=HEADER, troughcolor=BG, bordercolor=BG,
            lightcolor=HEADER, darkcolor=HEADER, arrowcolor=LABEL, relief="flat",
        )
        style.map(f"Sqlue.{orient}.TScrollbar", background=[("active", SELECT)])
