"""UI rendering helpers, gradient theme presets, CSS styling, and HTML timetable builders."""

from __future__ import annotations

import html
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Tuple

from data.models import Classroom, Faculty, Laboratory, TimetableEntry, ValidationResult

DEFAULT_THEME_NAME = "Cosmic Midnight"

THEME_PRESETS: Dict[str, Dict[str, Any]] = {
    "Cosmic Midnight": {
        "is_dark": True,
        "bg_grad": (
            "radial-gradient(circle at 12% 10%, rgba(99, 102, 241, 0.20), transparent 36%), "
            "radial-gradient(circle at 88% 15%, rgba(168, 85, 247, 0.16), transparent 34%), "
            "radial-gradient(circle at 50% 90%, rgba(14, 165, 233, 0.12), transparent 40%), "
            "linear-gradient(160deg, #070b16 0%, #0d1326 52%, #12112b 100%)"
        ),
        "sidebar_grad": "linear-gradient(180deg, rgba(13, 19, 38, 0.94) 0%, rgba(17, 17, 41, 0.96) 100%)",
        "hero_grad": "linear-gradient(135deg, rgba(99, 102, 241, 0.24) 0%, rgba(14, 165, 233, 0.14) 50%, rgba(168, 85, 247, 0.22) 100%)",
        "title_grad": "linear-gradient(90deg, #e0e7ff 0%, #7dd3fc 52%, #d8b4fe 100%)",
        "card_bg": "rgba(18, 25, 48, 0.70)",
        "card_border": "rgba(129, 140, 248, 0.24)",
        "input_bg": "rgba(15, 23, 42, 0.78)",
        "text_primary": "#f1f5f9",
        "text_muted": "#94a3b8",
        "accent_1": "#6366f1",
        "accent_2": "#a855f7",
        "accent_glow": "rgba(99, 102, 241, 0.35)",
        "theory_accent": "#38bdf8",
        "theory_bg": "linear-gradient(135deg, rgba(56, 189, 248, 0.14) 0%, rgba(99, 102, 241, 0.10) 100%)",
        "theory_border": "rgba(56, 189, 248, 0.26)",
        "theory_badge_bg": "rgba(56, 189, 248, 0.20)",
        "theory_badge_fg": "#7dd3fc",
        "lab_accent": "#c084fc",
        "lab_bg": "linear-gradient(135deg, rgba(168, 85, 247, 0.18) 0%, rgba(236, 72, 153, 0.10) 100%)",
        "lab_border": "rgba(192, 132, 252, 0.28)",
        "lab_badge_bg": "rgba(168, 85, 247, 0.24)",
        "lab_badge_fg": "#e9d5ff",
        "table_head_grad": "linear-gradient(90deg, rgba(79, 70, 229, 0.28) 0%, rgba(14, 165, 233, 0.20) 100%)",
        "lunch_grad": "linear-gradient(90deg, rgba(245, 158, 11, 0.14) 0%, rgba(251, 191, 36, 0.08) 50%, rgba(245, 158, 11, 0.14) 100%)",
        "lunch_text": "#fbbf24",
        "chart_workload": ["#38bdf8", "#a855f7"],
        "chart_util": ["#6366f1", "#1e293b"],
        "kpi_stripes": ["#6366f1", "#38bdf8", "#a855f7", "#10b981", "#f59e0b", "#ec4899"],
    },
    "Aurora Ocean": {
        "is_dark": True,
        "bg_grad": (
            "radial-gradient(circle at 15% 12%, rgba(20, 184, 166, 0.20), transparent 38%), "
            "radial-gradient(circle at 85% 20%, rgba(14, 165, 233, 0.16), transparent 36%), "
            "radial-gradient(circle at 50% 92%, rgba(16, 185, 129, 0.12), transparent 42%), "
            "linear-gradient(160deg, #041118 0%, #071e26 52%, #0a2626 100%)"
        ),
        "sidebar_grad": "linear-gradient(180deg, rgba(6, 24, 32, 0.95) 0%, rgba(9, 34, 36, 0.96) 100%)",
        "hero_grad": "linear-gradient(135deg, rgba(20, 184, 166, 0.24) 0%, rgba(14, 165, 233, 0.16) 55%, rgba(16, 185, 129, 0.18) 100%)",
        "title_grad": "linear-gradient(90deg, #ccfbf1 0%, #5eead4 50%, #38bdf8 100%)",
        "card_bg": "rgba(10, 32, 41, 0.72)",
        "card_border": "rgba(45, 212, 191, 0.24)",
        "input_bg": "rgba(7, 25, 34, 0.80)",
        "text_primary": "#ecfeff",
        "text_muted": "#94a3b8",
        "accent_1": "#0d9488",
        "accent_2": "#0284c7",
        "accent_glow": "rgba(20, 184, 166, 0.35)",
        "theory_accent": "#2dd4bf",
        "theory_bg": "linear-gradient(135deg, rgba(45, 212, 191, 0.15) 0%, rgba(14, 165, 233, 0.10) 100%)",
        "theory_border": "rgba(45, 212, 191, 0.28)",
        "theory_badge_bg": "rgba(20, 184, 166, 0.22)",
        "theory_badge_fg": "#5eead4",
        "lab_accent": "#38bdf8",
        "lab_bg": "linear-gradient(135deg, rgba(56, 189, 248, 0.17) 0%, rgba(99, 102, 241, 0.12) 100%)",
        "lab_border": "rgba(56, 189, 248, 0.28)",
        "lab_badge_bg": "rgba(56, 189, 248, 0.22)",
        "lab_badge_fg": "#bae6fd",
        "table_head_grad": "linear-gradient(90deg, rgba(13, 148, 136, 0.30) 0%, rgba(2, 132, 199, 0.22) 100%)",
        "lunch_grad": "linear-gradient(90deg, rgba(245, 158, 11, 0.14) 0%, rgba(251, 191, 36, 0.08) 50%, rgba(245, 158, 11, 0.14) 100%)",
        "lunch_text": "#fbbf24",
        "chart_workload": ["#2dd4bf", "#38bdf8"],
        "chart_util": ["#14b8a6", "#164e63"],
        "kpi_stripes": ["#14b8a6", "#38bdf8", "#10b981", "#6366f1", "#f59e0b", "#22d3ee"],
    },
    "Sunset Horizon": {
        "is_dark": True,
        "bg_grad": (
            "radial-gradient(circle at 14% 10%, rgba(244, 63, 94, 0.18), transparent 36%), "
            "radial-gradient(circle at 86% 18%, rgba(245, 158, 11, 0.14), transparent 34%), "
            "radial-gradient(circle at 50% 92%, rgba(168, 85, 247, 0.15), transparent 40%), "
            "linear-gradient(160deg, #130914 0%, #1e1022 52%, #191228 100%)"
        ),
        "sidebar_grad": "linear-gradient(180deg, rgba(24, 12, 28, 0.95) 0%, rgba(29, 16, 38, 0.96) 100%)",
        "hero_grad": "linear-gradient(135deg, rgba(244, 63, 94, 0.22) 0%, rgba(245, 158, 11, 0.14) 52%, rgba(168, 85, 247, 0.20) 100%)",
        "title_grad": "linear-gradient(90deg, #ffe4e6 0%, #fda4af 46%, #fcd34d 100%)",
        "card_bg": "rgba(33, 18, 40, 0.72)",
        "card_border": "rgba(251, 113, 133, 0.24)",
        "input_bg": "rgba(28, 14, 34, 0.80)",
        "text_primary": "#fff1f2",
        "text_muted": "#cbd5e1",
        "accent_1": "#e11d48",
        "accent_2": "#d97706",
        "accent_glow": "rgba(244, 63, 94, 0.34)",
        "theory_accent": "#fb7185",
        "theory_bg": "linear-gradient(135deg, rgba(251, 113, 133, 0.16) 0%, rgba(245, 158, 11, 0.09) 100%)",
        "theory_border": "rgba(251, 113, 133, 0.28)",
        "theory_badge_bg": "rgba(244, 63, 94, 0.22)",
        "theory_badge_fg": "#fecdd3",
        "lab_accent": "#fbbf24",
        "lab_bg": "linear-gradient(135deg, rgba(245, 158, 11, 0.16) 0%, rgba(168, 85, 247, 0.13) 100%)",
        "lab_border": "rgba(251, 191, 36, 0.28)",
        "lab_badge_bg": "rgba(245, 158, 11, 0.22)",
        "lab_badge_fg": "#fde68a",
        "table_head_grad": "linear-gradient(90deg, rgba(225, 29, 72, 0.28) 0%, rgba(217, 119, 6, 0.20) 100%)",
        "lunch_grad": "linear-gradient(90deg, rgba(251, 191, 36, 0.16) 0%, rgba(244, 63, 94, 0.10) 50%, rgba(251, 191, 36, 0.16) 100%)",
        "lunch_text": "#fcd34d",
        "chart_workload": ["#fb7185", "#fbbf24"],
        "chart_util": ["#f43f5e", "#3b1d3e"],
        "kpi_stripes": ["#f43f5e", "#f59e0b", "#a855f7", "#ec4899", "#10b981", "#38bdf8"],
    },
    "Academic Daylight": {
        "is_dark": False,
        "bg_grad": (
            "radial-gradient(circle at 12% 10%, rgba(99, 102, 241, 0.14), transparent 36%), "
            "radial-gradient(circle at 88% 16%, rgba(14, 165, 233, 0.12), transparent 34%), "
            "linear-gradient(160deg, #f8fafc 0%, #eef2ff 52%, #f0f9ff 100%)"
        ),
        "sidebar_grad": "linear-gradient(180deg, rgba(255, 255, 255, 0.92) 0%, rgba(241, 245, 249, 0.96) 100%)",
        "hero_grad": "linear-gradient(135deg, rgba(99, 102, 241, 0.15) 0%, rgba(14, 165, 233, 0.12) 52%, rgba(168, 85, 247, 0.12) 100%)",
        "title_grad": "linear-gradient(90deg, #1e1b4b 0%, #3730a3 52%, #6d28d9 100%)",
        "card_bg": "rgba(255, 255, 255, 0.84)",
        "card_border": "rgba(99, 102, 241, 0.20)",
        "input_bg": "#ffffff",
        "text_primary": "#0f172a",
        "text_muted": "#475569",
        "accent_1": "#4f46e5",
        "accent_2": "#0284c7",
        "accent_glow": "rgba(79, 70, 229, 0.24)",
        "theory_accent": "#2563eb",
        "theory_bg": "linear-gradient(135deg, rgba(219, 234, 254, 0.92) 0%, rgba(224, 231, 255, 0.85) 100%)",
        "theory_border": "rgba(59, 130, 246, 0.34)",
        "theory_badge_bg": "rgba(37, 99, 235, 0.14)",
        "theory_badge_fg": "#1d4ed8",
        "lab_accent": "#7c3aed",
        "lab_bg": "linear-gradient(135deg, rgba(243, 232, 255, 0.94) 0%, rgba(237, 233, 254, 0.88) 100%)",
        "lab_border": "rgba(139, 92, 246, 0.34)",
        "lab_badge_bg": "rgba(124, 58, 237, 0.14)",
        "lab_badge_fg": "#6d28d9",
        "table_head_grad": "linear-gradient(90deg, rgba(79, 70, 229, 0.14) 0%, rgba(14, 165, 233, 0.12) 100%)",
        "lunch_grad": "linear-gradient(90deg, rgba(245, 158, 11, 0.18) 0%, rgba(254, 243, 199, 0.90) 50%, rgba(245, 158, 11, 0.18) 100%)",
        "lunch_text": "#b45309",
        "chart_workload": ["#4f46e5", "#7c3aed"],
        "chart_util": ["#4f46e5", "#cbd5e1"],
        "kpi_stripes": ["#4f46e5", "#0284c7", "#7c3aed", "#059669", "#d97706", "#db2777"],
    },
}


def get_theme_names() -> List[str]:
    """Return available UI theme names in display order."""
    return list(THEME_PRESETS.keys())


def get_theme_config(theme_name: str = DEFAULT_THEME_NAME) -> Dict[str, Any]:
    """Return configuration dict for the selected theme name."""
    return THEME_PRESETS.get(theme_name, THEME_PRESETS[DEFAULT_THEME_NAME])


def get_custom_css(theme_name: str = DEFAULT_THEME_NAME) -> str:
    """Return theme-specific gradient and glassmorphic CSS styles."""
    t = get_theme_config(theme_name)
    is_dark = t["is_dark"]

    light_mode_overrides = ""
    if not is_dark:
        light_mode_overrides = f"""
        [data-testid="stAppViewContainer"],
        [data-testid="stAppViewContainer"] p,
        [data-testid="stAppViewContainer"] span,
        [data-testid="stAppViewContainer"] label,
        [data-testid="stAppViewContainer"] h1,
        [data-testid="stAppViewContainer"] h2,
        [data-testid="stAppViewContainer"] h3,
        [data-testid="stAppViewContainer"] h4,
        [data-testid="stAppViewContainer"] h5,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3 {{
            color: {t['text_primary']};
        }}
        [data-testid="stSidebar"] .stCaption,
        [data-testid="stAppViewContainer"] .stCaption {{
            color: {t['text_muted']} !important;
        }}
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {t['input_bg']} !important;
            color: {t['text_primary']} !important;
            border-color: {t['card_border']} !important;
        }}
        [data-baseweb="select"] svg {{
            fill: {t['text_primary']} !important;
        }}
        """

    secondary_btn_bg = "rgba(255, 255, 255, 0.06)" if is_dark else "rgba(255, 255, 255, 0.85)"
    secondary_btn_hover = "rgba(255, 255, 255, 0.12)" if is_dark else "rgba(238, 242, 255, 0.98)"
    expander_bg = "rgba(15, 23, 42, 0.55)" if is_dark else "rgba(255, 255, 255, 0.78)"
    tab_bg = "rgba(255, 255, 255, 0.04)" if is_dark else "rgba(255, 255, 255, 0.65)"
    cell_border = "rgba(148, 163, 184, 0.18)" if is_dark else "rgba(100, 116, 139, 0.22)"
    time_cell_bg = "rgba(148, 163, 184, 0.06)" if is_dark else "rgba(241, 245, 249, 0.85)"

    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');

    :root {{
        --tt-text: {t['text_primary']};
        --tt-muted: {t['text_muted']};
        --tt-card-bg: {t['card_bg']};
        --tt-card-border: {t['card_border']};
        --tt-accent-1: {t['accent_1']};
        --tt-accent-2: {t['accent_2']};
        --tt-accent-glow: {t['accent_glow']};
    }}

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    }}

    [data-testid="stAppViewContainer"] {{
        background: {t['bg_grad']} !important;
        background-attachment: fixed !important;
        color: var(--tt-text);
    }}

    [data-testid="stHeader"] {{
        background: transparent !important;
    }}

    [data-testid="stSidebar"] {{
        background: {t['sidebar_grad']} !important;
        border-right: 1px solid var(--tt-card-border) !important;
        backdrop-filter: blur(14px);
    }}

    .block-container {{
        padding-top: 1.35rem;
        padding-bottom: 2.5rem;
    }}

    {light_mode_overrides}

    /* Buttons */
    .stButton > button, .stDownloadButton > button {{
        border-radius: 11px !important;
        font-weight: 600 !important;
        transition: all 0.2s ease !important;
        border: 1px solid var(--tt-card-border) !important;
    }}
    .stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, {t['accent_1']} 0%, {t['accent_2']} 100%) !important;
        color: #ffffff !important;
        border: none !important;
        box-shadow: 0 6px 20px -4px {t['accent_glow']} !important;
    }}
    .stButton > button[kind="primary"]:hover {{
        transform: translateY(-1px);
        box-shadow: 0 10px 24px -4px {t['accent_glow']} !important;
        filter: brightness(1.07);
    }}
    .stButton > button:not([kind="primary"]),
    .stDownloadButton > button {{
        background: {secondary_btn_bg} !important;
        backdrop-filter: blur(8px);
    }}
    .stButton > button:not([kind="primary"]):hover,
    .stDownloadButton > button:hover {{
        background: {secondary_btn_hover} !important;
        border-color: {t['accent_1']} !important;
        transform: translateY(-1px);
    }}

    /* Expanders & Tabs */
    [data-testid="stExpander"] {{
        background: {expander_bg} !important;
        border: 1px solid var(--tt-card-border) !important;
        border-radius: 14px !important;
        backdrop-filter: blur(10px);
    }}
    [data-baseweb="tab-list"] {{
        background: {tab_bg};
        padding: 0.35rem;
        border-radius: 14px;
        border: 1px solid var(--tt-card-border);
        gap: 0.35rem;
    }}
    [data-baseweb="tab"] {{
        border-radius: 10px !important;
        padding: 0.45rem 0.95rem !important;
        font-weight: 600 !important;
    }}
    [aria-selected="true"][data-baseweb="tab"] {{
        background: linear-gradient(135deg, {t['accent_1']} 0%, {t['accent_2']} 100%) !important;
        color: #ffffff !important;
    }}
    [data-baseweb="tab-highlight"] {{
        display: none !important;
    }}

    /* Hero Banner */
    .tt-hero {{
        position: relative;
        overflow: hidden;
        background: {t['hero_grad']};
        border: 1px solid var(--tt-card-border);
        border-radius: 18px;
        padding: 1.5rem 1.8rem;
        margin-bottom: 1.2rem;
        backdrop-filter: blur(14px);
        box-shadow: 0 14px 36px -12px rgba(0, 0, 0, 0.35);
    }}
    .tt-hero-top {{
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        flex-wrap: wrap;
        gap: 1rem;
    }}
    .tt-hero-eyebrow {{
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: {t['theory_accent']};
        margin-bottom: 0.35rem;
    }}
    .tt-hero-title {{
        font-size: 2.05rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        margin: 0;
        line-height: 1.15;
        background: {t['title_grad']};
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}
    .tt-hero-sub {{
        font-size: 0.96rem;
        color: var(--tt-muted);
        margin: 0.42rem 0 0.95rem 0;
    }}
    .tt-pill-row {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.55rem;
        align-items: center;
    }}
    .tt-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.38rem;
        font-size: 0.77rem;
        font-weight: 600;
        padding: 0.3rem 0.82rem;
        border-radius: 999px;
        border: 1px solid var(--tt-card-border);
        background: var(--tt-card-bg);
        color: var(--tt-text);
    }}
    .tt-pill-green {{
        background: rgba(16, 185, 129, 0.15);
        border-color: rgba(16, 185, 129, 0.40);
        color: #10b981;
    }}
    .tt-pill-amber {{
        background: rgba(245, 158, 11, 0.15);
        border-color: rgba(245, 158, 11, 0.40);
        color: #f59e0b;
    }}
    .tt-pill-indigo {{
        background: rgba(99, 102, 241, 0.16);
        border-color: rgba(99, 102, 241, 0.38);
    }}

    /* Section Headers */
    .tt-section-hdr {{
        display: flex;
        align-items: center;
        gap: 0.65rem;
        margin: 0.9rem 0 0.55rem 0;
        padding-bottom: 0.35rem;
        border-bottom: 1px solid var(--tt-card-border);
    }}
    .tt-section-bar {{
        width: 4px;
        height: 22px;
        border-radius: 99px;
        background: linear-gradient(180deg, {t['accent_1']}, {t['accent_2']});
    }}
    .tt-section-title {{
        font-size: 1.15rem;
        font-weight: 700;
        letter-spacing: -0.01em;
    }}

    /* KPI Cards */
    .kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(152px, 1fr));
        gap: 0.8rem;
        margin: 0.65rem 0 1.05rem 0;
    }}
    .kpi-card {{
        position: relative;
        overflow: hidden;
        background: var(--tt-card-bg);
        border: 1px solid var(--tt-card-border);
        border-radius: 14px;
        padding: 0.95rem 1.05rem;
        backdrop-filter: blur(10px);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .kpi-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 24px -10px {t['accent_glow']};
    }}
    .kpi-stripe {{
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
    }}
    .kpi-label {{
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: var(--tt-muted);
        margin-bottom: 0.3rem;
    }}
    .kpi-val {{
        font-family: 'JetBrains Mono', 'Plus Jakarta Sans', monospace;
        font-size: 1.6rem;
        font-weight: 700;
        line-height: 1.15;
        color: var(--tt-text);
    }}
    .kpi-sub {{
        font-size: 0.76rem;
        color: var(--tt-muted);
        margin-top: 0.25rem;
    }}

    /* Onboarding Cards */
    .onboard-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
        gap: 0.9rem;
        margin: 0.6rem 0 0.8rem 0;
    }}
    .onboard-card {{
        background: var(--tt-card-bg);
        border: 1px solid var(--tt-card-border);
        border-radius: 14px;
        padding: 1rem 1.1rem;
    }}
    .onboard-step {{
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        background: linear-gradient(135deg, {t['accent_1']}, {t['accent_2']});
        color: #ffffff;
        margin-bottom: 0.45rem;
    }}

    /* Legend & Profile Strip */
    .legend-bar {{
        display: flex;
        flex-wrap: wrap;
        gap: 1rem;
        align-items: center;
        margin: 0.4rem 0 0.85rem 0;
        font-size: 0.82rem;
        color: var(--tt-muted);
    }}
    .legend-dot {{
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 3px;
        margin-right: 6px;
    }}
    .profile-strip {{
        display: flex;
        flex-wrap: wrap;
        gap: 0.65rem 1.35rem;
        align-items: center;
        background: var(--tt-card-bg);
        border: 1px solid var(--tt-card-border);
        border-radius: 12px;
        padding: 0.7rem 1rem;
        margin-bottom: 0.8rem;
        font-size: 0.83rem;
    }}

    /* HTML Timetable Matrix */
    .tt-grid-wrapper {{
        overflow-x: auto;
        border-radius: 16px;
        border: 1px solid var(--tt-card-border);
        background: var(--tt-card-bg);
        backdrop-filter: blur(12px);
        box-shadow: 0 12px 32px -12px rgba(0, 0, 0, 0.30);
        margin-bottom: 1.15rem;
    }}
    .tt-table {{
        width: 100%;
        border-collapse: collapse;
        table-layout: fixed;
        min-width: 820px;
        font-size: 0.82rem;
        color: var(--tt-text);
    }}
    .tt-table th {{
        background: {t['table_head_grad']};
        padding: 0.78rem 0.6rem;
        text-align: center;
        font-weight: 700;
        font-size: 0.82rem;
        letter-spacing: 0.03em;
        border-bottom: 1px solid var(--tt-card-border);
        border-right: 1px solid {cell_border};
    }}
    .tt-table th:first-child {{
        width: 128px;
        text-align: left;
        padding-left: 0.9rem;
    }}
    .tt-table td {{
        vertical-align: top;
        padding: 0.48rem;
        border-bottom: 1px solid {cell_border};
        border-right: 1px solid {cell_border};
    }}
    .tt-time-cell {{
        background: {time_cell_bg};
        padding: 0.7rem 0.8rem !important;
        vertical-align: middle !important;
    }}
    .tt-period-num {{
        font-weight: 700;
        font-size: 0.84rem;
    }}
    .tt-period-time {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        color: var(--tt-muted);
        margin-top: 3px;
    }}
    .tt-slot-card {{
        border-radius: 10px;
        padding: 0.55rem 0.65rem;
        margin-bottom: 0.38rem;
        border: 1px solid {t['theory_border']};
        border-left: 4px solid {t['theory_accent']};
        background: {t['theory_bg']};
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    .tt-slot-card:hover {{
        transform: translateY(-1px);
        box-shadow: 0 6px 14px -6px rgba(0, 0, 0, 0.28);
    }}
    .tt-slot-card:last-child {{
        margin-bottom: 0;
    }}
    .tt-slot-lab {{
        border-color: {t['lab_border']};
        border-left: 4px solid {t['lab_accent']};
        background: {t['lab_bg']};
    }}
    .tt-slot-conflict {{
        border-color: rgba(239, 68, 68, 0.45);
        border-left: 4px solid #ef4444;
        background: rgba(239, 68, 68, 0.16);
    }}
    .tt-slot-top {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 4px;
        margin-bottom: 4px;
    }}
    .tt-code {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.68rem;
        font-weight: 700;
        color: var(--tt-muted);
    }}
    .tt-type-badge {{
        font-size: 0.64rem;
        font-weight: 700;
        padding: 1px 7px;
        border-radius: 999px;
        text-transform: uppercase;
        letter-spacing: 0.04em;
    }}
    .tt-badge-theory {{
        background: {t['theory_badge_bg']};
        color: {t['theory_badge_fg']};
    }}
    .tt-badge-lab {{
        background: {t['lab_badge_bg']};
        color: {t['lab_badge_fg']};
    }}
    .tt-subj {{
        font-weight: 700;
        font-size: 0.83rem;
        line-height: 1.25;
        margin-bottom: 4px;
    }}
    .tt-meta {{
        font-size: 0.73rem;
        color: var(--tt-muted);
        line-height: 1.35;
    }}
    .tt-free {{
        text-align: center;
        padding: 1.15rem 0.25rem;
        font-size: 0.74rem;
        color: var(--tt-muted);
        opacity: 0.48;
    }}
    .tt-lunch-row td {{
        background: {t['lunch_grad']};
        text-align: center;
        font-weight: 700;
        font-size: 0.77rem;
        letter-spacing: 0.10em;
        color: {t['lunch_text']};
        padding: 0.5rem !important;
        border-bottom: 1px solid rgba(245, 158, 11, 0.28);
    }}

    /* Audit Cards */
    .audit-banner-pass {{
        background: linear-gradient(135deg, rgba(16, 185, 129, 0.16) 0%, rgba(20, 184, 166, 0.10) 100%);
        border: 1px solid rgba(16, 185, 129, 0.40);
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        margin-bottom: 1rem;
    }}
    .audit-banner-fail {{
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.18) 0%, rgba(244, 63, 94, 0.10) 100%);
        border: 1px solid rgba(239, 68, 68, 0.42);
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        margin-bottom: 1rem;
    }}
    .audit-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 0.7rem;
        margin-bottom: 1rem;
    }}
    .audit-card {{
        background: var(--tt-card-bg);
        border: 1px solid var(--tt-card-border);
        border-radius: 12px;
        padding: 0.75rem 0.95rem;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }}
    .audit-count-ok {{
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 0.84rem;
        color: #10b981;
        background: rgba(16, 185, 129, 0.16);
        padding: 2px 10px;
        border-radius: 999px;
    }}
    .audit-count-err {{
        font-family: 'JetBrains Mono', monospace;
        font-weight: 700;
        font-size: 0.84rem;
        color: #ef4444;
        background: rgba(239, 68, 68, 0.16);
        padding: 2px 10px;
        border-radius: 999px;
    }}
    </style>
    """


def compute_dataset_summary(
    faculty_list: List[Faculty],
    classrooms: List[Classroom],
    laboratories: List[Laboratory],
) -> Dict[str, Any]:
    """Summarize loaded academic entities for UI KPI cards."""
    unique_faculty = len({f.name.strip() for f in faculty_list if f.name})
    total_assignments = len(faculty_list)
    total_hours = sum(f.required_hours for f in faculty_list)
    theory_hours = sum(f.required_hours for f in faculty_list if f.theory_or_lab.lower() != "lab")
    lab_hours = sum(f.required_hours for f in faculty_list if f.theory_or_lab.lower() == "lab")
    semesters = sorted({f.semester for f in faculty_list if f.semester})
    sections = sorted({(f.semester or "-", f.section or "A") for f in faculty_list})

    return {
        "faculty_count": unique_faculty,
        "assignment_count": total_assignments,
        "total_hours": total_hours,
        "theory_hours": theory_hours,
        "lab_hours": lab_hours,
        "classroom_count": len(classrooms),
        "lab_count": len(laboratories),
        "semester_count": len(semesters),
        "section_count": len(sections),
        "semesters": semesters,
    }


def build_section_stats_html(entries: List[TimetableEntry], working_days: List[str]) -> str:
    """Render a compact metadata strip for the currently selected class section."""
    theory_hrs = sum(1 for e in entries if e.session_type.lower() != "lab")
    lab_hrs = sum(1 for e in entries if e.session_type.lower() == "lab")
    rooms_used = len({e.room for e in entries if e.room})
    day_counts = Counter(e.day for e in entries)
    busiest = max(day_counts.items(), key=lambda x: x[1])[0] if day_counts else "—"
    active_days = sum(1 for d in working_days if day_counts.get(d, 0) > 0)

    return (
        "<div class='profile-strip'>"
        f"<span>📘 <strong>Theory:</strong> {theory_hrs} hrs</span>"
        f"<span>🧪 <strong>Lab:</strong> {lab_hrs} hrs</span>"
        f"<span>📅 <strong>Active Days:</strong> {active_days}/{len(working_days)}</span>"
        f"<span>🔥 <strong>Peak Day:</strong> {html.escape(busiest)}</span>"
        f"<span>🏫 <strong>Rooms Used:</strong> {rooms_used}</span>"
        "</div>"
    )


def build_faculty_profile_html(
    fac_name: str,
    entries: List[TimetableEntry],
    faculty_list: List[Faculty],
) -> str:
    """Render a compact faculty profile summary strip above their weekly timetable."""
    matching = [f for f in faculty_list if f.name == fac_name]
    dept = matching[0].department if matching and matching[0].department else "Department"
    desig = matching[0].designation if matching and matching[0].designation else "Faculty"
    max_load = max((f.max_weekly_workload for f in matching), default=18)
    unavail = sorted({u for f in matching for u in f.unavailable_slots if u})
    sems = ", ".join(sorted({f"{e.semester} Sem ({e.section})" for e in entries})) or "—"
    unavail_str = ", ".join(unavail) if unavail else "None"

    return (
        "<div class='profile-strip'>"
        f"<span>🏛️ <strong>{html.escape(dept)}</strong> · {html.escape(desig)}</span>"
        f"<span>⏱️ <strong>Load:</strong> {len(entries)}/{max_load} hrs/wk</span>"
        f"<span>🎓 <strong>Classes:</strong> {html.escape(sems)}</span>"
        f"<span>🚫 <strong>Unavailable:</strong> {html.escape(unavail_str)}</span>"
        "</div>"
    )


def build_room_profile_html(
    room_name: str,
    entries: List[TimetableEntry],
    classrooms: List[Classroom],
    laboratories: List[Laboratory],
    total_slots: int,
) -> str:
    """Render a compact room/laboratory specification strip above its schedule."""
    cr = next((c for c in classrooms if c.room_number == room_name), None)
    lab = next((l for l in laboratories if l.lab_name == room_name), None)
    occ_pct = (len(entries) / total_slots * 100) if total_slots > 0 else 0.0

    if cr:
        details = (
            f"<span>🏫 <strong>{html.escape(cr.room_name or cr.room_number)}</strong></span>"
            f"<span>📍 <strong>Location:</strong> {html.escape(cr.building or 'Main')} · {html.escape(cr.floor or '-')}</span>"
            f"<span>👥 <strong>Capacity:</strong> {cr.capacity} seats</span>"
        )
    elif lab:
        details = (
            f"<span>🧪 <strong>{html.escape(lab.lab_type)}</strong></span>"
            f"<span>📍 <strong>Room:</strong> {html.escape(lab.room_number or lab.lab_id)}</span>"
            f"<span>👥 <strong>Seats:</strong> {lab.capacity}</span>"
            f"<span>🛠️ <strong>Equipment:</strong> {html.escape(lab.equipment or 'Standard')}</span>"
        )
    else:
        details = f"<span>🏫 <strong>{html.escape(room_name)}</strong></span>"

    return (
        "<div class='profile-strip'>"
        f"{details}"
        f"<span>📊 <strong>Occupancy:</strong> {len(entries)}/{total_slots} slots ({occ_pct:.1f}%)</span>"
        "</div>"
    )


def build_timetable_grid_html(
    entries: List[TimetableEntry],
    working_days: List[str],
    time_slots: List[Tuple[int, str, str]],
    lunch_after_period: int = 4,
    mode: str = "section",
) -> str:
    """Build a responsive, color-coded HTML weekly timetable matrix."""
    slot_map: Dict[Tuple[str, int], List[TimetableEntry]] = defaultdict(list)
    for entry in entries:
        slot_map[(entry.day.strip().lower(), entry.period)].append(entry)

    headers = ["<th>Time / Period</th>"] + [
        f"<th>{html.escape(day)}</th>" for day in working_days
    ]
    rows_html: List[str] = []

    for period_num, start_t, end_t in time_slots:
        cells_html = [
            f"<td class='tt-time-cell'>"
            f"<div class='tt-period-num'>Period {period_num}</div>"
            f"<div class='tt-period-time'>{html.escape(start_t)} – {html.escape(end_t)}</div>"
            f"</td>"
        ]

        for day in working_days:
            matched = slot_map.get((day.strip().lower(), period_num), [])
            if not matched:
                cells_html.append("<td><div class='tt-free'>— Free —</div></td>")
                continue

            is_conflict = len(matched) > 1
            cards: List[str] = []
            for item in matched:
                is_lab = item.session_type.lower() == "lab"
                card_cls = "tt-slot-card"
                if is_conflict:
                    card_cls += " tt-slot-conflict"
                elif is_lab:
                    card_cls += " tt-slot-lab"

                badge_cls = "tt-type-badge " + ("tt-badge-lab" if is_lab else "tt-badge-theory")
                code_label = html.escape(item.course_code or item.session_type)
                subj_label = html.escape(item.subject)
                type_label = html.escape(item.session_type)

                if mode == "faculty":
                    meta_line_1 = f"🎓 {html.escape(item.semester)} Sem · Sec {html.escape(item.section)}"
                    meta_line_2 = f"📍 {html.escape(item.room)}"
                elif mode == "room":
                    meta_line_1 = f"🎓 {html.escape(item.semester)} Sem · Sec {html.escape(item.section)}"
                    meta_line_2 = f"👤 {html.escape(item.faculty)}"
                else:
                    meta_line_1 = f"👤 {html.escape(item.faculty)}"
                    meta_line_2 = f"📍 {html.escape(item.room)}"

                cards.append(
                    f"<div class='{card_cls}'>"
                    f"<div class='tt-slot-top'>"
                    f"<span class='tt-code'>{code_label}</span>"
                    f"<span class='{badge_cls}'>{type_label}</span>"
                    f"</div>"
                    f"<div class='tt-subj'>{subj_label}</div>"
                    f"<div class='tt-meta'>{meta_line_1}<br/>{meta_line_2}</div>"
                    f"</div>"
                )
            cells_html.append(f"<td>{''.join(cards)}</td>")

        rows_html.append(f"<tr>{''.join(cells_html)}</tr>")

        if lunch_after_period > 0 and period_num == lunch_after_period and period_num < len(time_slots):
            col_span = len(working_days) + 1
            rows_html.append(
                f"<tr class='tt-lunch-row'><td colspan='{col_span}'>🍽️ &nbsp; LUNCH BREAK</td></tr>"
            )

    return (
        "<div class='tt-grid-wrapper'>"
        "<table class='tt-table'>"
        f"<thead><tr>{''.join(headers)}</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table>"
        "</div>"
    )


def build_validation_audit_html(val: Optional[ValidationResult]) -> str:
    """Render deterministic constraint audit cards and PASS/FAIL banner."""
    if val is None:
        return "<div class='tt-pill'>Validation has not been executed yet.</div>"

    banner_cls = "audit-banner-pass" if val.is_valid else "audit-banner-fail"
    status_icon = "✅" if val.is_valid else "❌"
    status_label = "ALL HARD CONSTRAINTS SATISFIED (PASS)" if val.is_valid else "VALIDATION FAILED — CONFLICTS DETECTED"
    hard_n = len(val.hard_conflicts)
    soft_n = len(val.soft_conflicts)

    banner_html = (
        f"<div class='{banner_cls}'>"
        f"<div style='font-size:1.05rem;font-weight:700;'>{status_icon} {status_label}</div>"
        f"<div style='font-size:0.86rem;opacity:0.85;margin-top:4px;'>"
        f"Hard Conflicts: <strong>{hard_n}</strong> &nbsp;|&nbsp; Soft Optimization Notices: <strong>{soft_n}</strong>"
        f"</div>"
        f"</div>"
    )

    cards_html: List[str] = []
    for metric, count in val.summary_counts.items():
        badge_cls = "audit-count-ok" if count == 0 else "audit-count-err"
        cards_html.append(
            f"<div class='audit-card'>"
            f"<span style='font-size:0.85rem;font-weight:600;'>{html.escape(metric)}</span>"
            f"<span class='{badge_cls}'>{count}</span>"
            f"</div>"
        )

    return f"{banner_html}<div class='audit-grid'>{''.join(cards_html)}</div>"
