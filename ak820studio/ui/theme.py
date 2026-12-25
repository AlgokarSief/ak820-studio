"""Dark theme, matching the Kumara RGB Studio look."""
from __future__ import annotations

BG = "#0b0d12"
SIDEBAR = "#0f131b"
PANEL = "#141821"
PANEL_2 = "#1a1f2a"
BORDER = "#252b37"
TEXT = "#e8ecf3"
MUTED = "#8b94a7"
CYAN = "#22d3ee"
PURPLE = "#a78bfa"
ORANGE = "#fb923c"
GREEN = "#22c55e"
RED = "#ef4444"
AMBER = "#f59e0b"

FONT = "'Segoe UI', 'Inter', 'DejaVu Sans', sans-serif"


def stylesheet() -> str:
    return f"""
    QWidget {{
        background: {BG};
        color: {TEXT};
        font-family: {FONT};
        font-size: 13px;
    }}
    QLabel, QCheckBox {{ background: transparent; }}
    QFrame#Card {{
        background: {PANEL};
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    QLabel#CardTitle {{
        color: {MUTED};
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 1px;
    }}
    QLabel#Hero {{
        font-size: 26px;
        font-weight: 700;
    }}
    QLabel#Muted {{ color: {MUTED}; }}
    QLabel#Mono {{ font-family: 'Consolas', 'DejaVu Sans Mono', monospace; color: {MUTED}; }}

    QFrame#Sidebar {{
        background: {SIDEBAR};
        border-right: 1px solid {BORDER};
    }}
    QLabel#Brand {{
        font-size: 16px;
        font-weight: 800;
        letter-spacing: 0.5px;
    }}
    QLabel#BrandSub {{ color: {MUTED}; font-size: 11px; }}

    QPushButton#Nav {{
        text-align: left;
        padding: 11px 14px;
        border: 1px solid transparent;
        border-radius: 9px;
        color: {MUTED};
        font-weight: 600;
        background: transparent;
    }}
    QPushButton#Nav:hover {{ background: {PANEL}; color: {TEXT}; }}
    QPushButton#Nav:checked {{
        background: {PANEL_2};
        color: {TEXT};
        border: 1px solid {BORDER};
    }}

    QPushButton {{
        background: {PANEL_2};
        border: 1px solid {BORDER};
        border-radius: 8px;
        padding: 8px 14px;
        color: {TEXT};
    }}
    QPushButton:hover {{ border-color: #38404f; background: #202634; }}
    QPushButton:checked {{ border: 1px solid {PURPLE}; background: #221d33; color: {TEXT}; }}
    QPushButton:disabled {{ color: #4b5364; border-color: #1d222c; background: #12161e; }}
    QPushButton#Primary {{
        background: {GREEN};
        border: 1px solid {GREEN};
        color: #06210f;
        font-weight: 700;
    }}
    QPushButton#Primary:hover {{ background: #2ee06a; }}
    QPushButton#Primary:disabled {{ background: #1b3a26; border-color: #1b3a26; color: #5c7d68; }}
    QPushButton#Danger {{ color: {RED}; border-color: #4a2226; }}
    QPushButton#Danger:hover {{ background: #2a1417; }}

    QPushButton#Effect {{
        text-align: left;
        padding: 10px 12px;
        border-radius: 9px;
        color: {TEXT};
        background: {PANEL_2};
    }}
    QPushButton#Effect:checked {{
        border: 1px solid {PURPLE};
        background: #221d33;
    }}
    QPushButton#Swatch {{
        border-radius: 8px;
        border: 2px solid transparent;
        min-width: 26px;
        max-width: 26px;
        min-height: 26px;
        max-height: 26px;
        padding: 0px;
    }}
    QPushButton#Swatch:checked {{ border: 2px solid {TEXT}; }}

    QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; background: {PANEL}; top: -1px; }}
    QTabBar::tab {{
        background: transparent; color: {MUTED}; padding: 8px 18px;
        border: 1px solid transparent; border-top-left-radius: 8px; border-top-right-radius: 8px;
        font-weight: 600;
    }}
    QTabBar::tab:selected {{ color: {TEXT}; background: {PANEL}; border-color: {BORDER}; border-bottom-color: {PANEL}; }}

    QSlider::groove:horizontal {{ height: 5px; background: #232936; border-radius: 3px; }}
    QSlider::sub-page:horizontal {{ background: {PURPLE}; border-radius: 3px; }}
    QSlider::handle:horizontal {{
        background: {TEXT}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px;
    }}
    QProgressBar {{
        background: #1b2130; border: 1px solid {BORDER}; border-radius: 7px;
        height: 12px; text-align: center; color: {TEXT};
    }}
    QProgressBar::chunk {{ background: {CYAN}; border-radius: 6px; }}

    QCheckBox {{ color: {TEXT}; spacing: 8px; }}
    QCheckBox::indicator {{
        width: 16px; height: 16px; border-radius: 4px;
        border: 1px solid {BORDER}; background: {PANEL_2};
    }}
    QCheckBox::indicator:checked {{ background: {CYAN}; border-color: {CYAN}; }}

    QLineEdit, QComboBox {{
        background: {PANEL_2}; border: 1px solid {BORDER}; border-radius: 8px;
        padding: 7px 10px; color: {TEXT};
    }}
    QScrollArea {{ border: none; }}
    QTextEdit {{
        background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px;
        color: {MUTED}; font-family: 'Consolas', 'DejaVu Sans Mono', monospace; font-size: 11px;
    }}
    """
