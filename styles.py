"""
styles.py
=========
Centralized HTML/CSS theme for "Escape the Grid".

Design Direction:
  - Matte graphite & warm charcoal surfaces (no neon glows or harsh gradients)
  - Muted steel-blue primary accent & forest-green / terracotta landmarks
  - Clean DM Sans + JetBrains Mono typography
  - Responsive CSS Grid maze renderer (exact 1:1 tiles, zero overflow)
"""

from __future__ import annotations

# Tactile, low-glare color tokens for maze tiles
CELL_COLORS: dict[str, str] = {
    "WALL": "#0F1114",       # Deep matte graphite
    "PATH": "#3B424D",       # Soft slate corridor tile
    "VISITED": "#2A3E4C",    # Quiet steel-blue player trail
    "START": "#2E7D5B",      # Grounded forest green
    "EXIT": "#B84A4A",       # Muted terracotta red
    "PLAYER": "#3C82A3",     # Clear cobalt-slate tile
    "SOLUTION": "#C99A3B",   # Warm brass / ochre BFS route
    "HINT": "#D6A845",       # Subtle amber hint marker
}

STATUS_COLORS: dict[str, tuple[str, str]] = {
    "IDLE": ("#A1A8B3", "#232830"),
    "PLAYING": ("#7CB8CC", "#1E2E36"),
    "WON": ("#6EC199", "#1D3229"),
}


def get_base_css() -> str:
    """Return the calm, handcrafted dark stylesheet for Streamlit."""
    return """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap');

        :root {
            --bg-app: #141619;
            --bg-surface: #1B1E23;
            --bg-card: #20242A;
            --bg-card-hover: #262B33;
            --border: #2E343D;
            --border-strong: #3E4652;
            --accent: #4A8FA3;
            --accent-hover: #58A0B5;
            --accent-green: #58AD86;
            --accent-red: #C85C5C;
            --accent-amber: #C99A3B;
            --text-primary: #E6E8EC;
            --text-secondary: #98A1AE;
            --text-muted: #707987;
            --font-sans: 'DM Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
            --font-mono: 'JetBrains Mono', 'Consolas', monospace;
        }

        /* Base app canvas */
        .stApp {
            background: var(--bg-app);
            color: var(--text-primary);
            font-family: var(--font-sans);
        }

        header[data-testid="stHeader"] {
            background: var(--bg-app);
            border-bottom: 1px solid #22262D;
        }

        .main .block-container {
            padding-top: 1.1rem;
            padding-bottom: 2.2rem;
            max-width: 1320px;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background: var(--bg-surface);
            border-right: 1px solid var(--border);
        }

        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span {
            color: var(--text-primary);
            font-family: var(--font-sans);
        }

        /* Header */
        .etg-header {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding: 1.1rem 1.4rem;
            border-radius: 10px;
            background: var(--bg-surface);
            border: 1px solid var(--border);
            margin-bottom: 1rem;
        }

        .etg-header-left {
            display: flex;
            flex-direction: column;
            gap: 0.2rem;
        }

        .etg-badge-row {
            display: flex;
            align-items: center;
            gap: 0.45rem;
            flex-wrap: wrap;
        }

        .etg-ai-badge {
            display: inline-flex;
            align-items: center;
            padding: 0.16rem 0.55rem;
            border-radius: 5px;
            font-family: var(--font-mono);
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.06em;
            color: #E6F2F6;
            background: #243842;
            border: 1px solid #385563;
        }

        .etg-tech-pill {
            font-family: var(--font-mono);
            font-size: 0.68rem;
            color: var(--text-secondary);
            padding: 0.16rem 0.5rem;
            border-radius: 5px;
            border: 1px solid var(--border);
            background: var(--bg-card);
        }

        .etg-title {
            margin: 0.15rem 0 0 0;
            font-family: var(--font-sans);
            font-size: clamp(1.4rem, 2.3vw, 1.85rem);
            font-weight: 700;
            letter-spacing: -0.015em;
            color: var(--text-primary);
            line-height: 1.15;
        }

        .etg-subtitle {
            margin: 0;
            font-family: var(--font-sans);
            font-size: 0.88rem;
            color: var(--text-secondary);
        }

        .etg-status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.36rem 0.8rem;
            border-radius: 6px;
            font-family: var(--font-mono);
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.04em;
            border: 1px solid rgba(255, 255, 255, 0.08);
            white-space: nowrap;
        }

        .etg-status-dot {
            width: 7px;
            height: 7px;
            border-radius: 50%;
            background: currentColor;
        }

        /* Panels & Sections */
        .etg-panel {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.9rem;
        }

        .etg-panel-title {
            font-family: var(--font-mono);
            font-size: 0.72rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            color: var(--text-secondary);
            margin: 0 0 0.65rem 0;
            text-transform: uppercase;
        }

        /* Stat Cards Row */
        .etg-stats-row {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 0.6rem;
            margin-bottom: 1rem;
        }

        .etg-stat-card {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 0.7rem 0.85rem;
            transition: border-color 0.15s ease;
        }

        .etg-stat-card:hover {
            border-color: var(--border-strong);
        }

        .etg-stat-label {
            font-family: var(--font-sans);
            font-size: 0.74rem;
            font-weight: 500;
            color: var(--text-secondary);
            margin-bottom: 0.2rem;
        }

        .etg-stat-value {
            font-family: var(--font-mono);
            font-size: 1.18rem;
            font-weight: 700;
            color: var(--text-primary);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .etg-stat-accent-cyan { color: #7CB8CC; }
        .etg-stat-accent-green { color: #6EC199; }
        .etg-stat-accent-yellow { color: #D6AC54; }

        /* Maze Board Frame & Responsive CSS Grid */
        .etg-maze-frame {
            background: #101216;
            border: 1px solid var(--border);
            border-radius: 10px;
            padding: 12px;
            width: 100%;
            box-sizing: border-box;
            overflow: hidden;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.26);
        }

        .etg-maze-grid {
            display: grid;
            gap: 2px;
            width: 100%;
            margin: 0 auto;
            box-sizing: border-box;
        }

        .etg-cell {
            aspect-ratio: 1 / 1;
            width: 100%;
            display: flex;
            align-items: center;
            justify-content: center;
            border-radius: 3px;
            font-family: var(--font-mono);
            font-weight: 700;
            line-height: 1;
            box-sizing: border-box;
            user-select: none;
            transition: background-color 0.12s ease;
        }

        .etg-cell-wall {
            background: #0F1114;
            border: 1px solid #1C2026;
        }

        .etg-cell-path {
            background: #3B424D;
            border: 1px solid #454D5A;
        }

        .etg-cell-visited {
            background: #2A3E4C;
            border: 1px solid #354E5F;
            color: #88B8CC;
        }

        .etg-cell-solution {
            background: #C99A3B;
            border: 1px solid #DBB15C;
            color: #1F1707;
        }

        .etg-cell-hint {
            background: #D6A845;
            border: 2px solid #F2D68A;
            color: #1A1406;
            animation: etg-soft-pulse 1.5s ease-in-out infinite;
        }

        .etg-cell-start {
            background: #2E7D5B;
            border: 1px solid #409972;
            color: #F0FAF5;
        }

        .etg-cell-exit {
            background: #B84A4A;
            border: 1px solid #CC6262;
            color: #FFF5F5;
        }

        .etg-cell-player {
            background: #3C82A3;
            border: 2px solid #D8EEF6;
            color: #FFFFFF;
            z-index: 2;
        }

        @keyframes etg-soft-pulse {
            0%, 100% { opacity: 0.9; }
            50% { opacity: 1; }
        }

        /* Feedback Bar Under Maze */
        .etg-feedback-bar {
            margin-top: 0.6rem;
            padding: 0.52rem 0.85rem;
            border-radius: 7px;
            background: var(--bg-surface);
            border: 1px solid var(--border);
            font-family: var(--font-mono);
            font-size: 0.76rem;
            color: #C7CDD6;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            flex-wrap: wrap;
        }

        /* Progress Bar */
        .etg-progress-wrap {
            margin-top: 0.55rem;
        }

        .etg-progress-meta {
            display: flex;
            justify-content: space-between;
            font-family: var(--font-mono);
            font-size: 0.7rem;
            color: var(--text-secondary);
            margin-bottom: 0.25rem;
        }

        .etg-progress-track {
            width: 100%;
            height: 6px;
            border-radius: 999px;
            background: #232830;
            overflow: hidden;
        }

        .etg-progress-fill {
            height: 100%;
            border-radius: 999px;
            background: #4A8FA3;
            transition: width 0.2s ease;
        }

        /* Idle Welcome Screen */
        .etg-hero {
            padding: 2rem 1.8rem;
            border-radius: 10px;
            background: var(--bg-surface);
            border: 1px solid var(--border);
            text-align: center;
            margin-bottom: 1.1rem;
        }

        .etg-hero h2 {
            font-family: var(--font-sans);
            font-size: clamp(1.3rem, 2.2vw, 1.7rem);
            font-weight: 700;
            color: var(--text-primary);
            margin: 0.45rem 0 0.5rem 0;
            letter-spacing: -0.01em;
        }

        .etg-hero p {
            color: var(--text-secondary);
            max-width: 640px;
            margin: 0 auto 1.1rem auto;
            font-size: 0.94rem;
            line-height: 1.55;
        }

        .etg-feature-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.7rem;
            margin-top: 1.1rem;
            text-align: left;
        }

        .etg-feature-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 8px;
            padding: 0.85rem 0.95rem;
        }

        .etg-feature-card strong {
            display: block;
            color: var(--text-primary);
            font-family: var(--font-sans);
            font-size: 0.84rem;
            font-weight: 600;
            margin-bottom: 0.28rem;
        }

        .etg-feature-card span {
            color: var(--text-secondary);
            font-size: 0.81rem;
            line-height: 1.45;
        }

        /* Victory Card */
        .etg-victory {
            padding: 1rem 1.2rem;
            border-radius: 10px;
            background: #1B2B24;
            border: 1px solid #35634E;
            margin-bottom: 1rem;
        }

        .etg-victory-title {
            font-family: var(--font-sans);
            font-size: 1.08rem;
            font-weight: 700;
            color: #7AD1A6;
            margin: 0 0 0.25rem 0;
        }

        .etg-victory-sub {
            color: #C7D4CE;
            font-size: 0.88rem;
            margin: 0 0 0.65rem 0;
        }

        .etg-victory-metrics {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }

        .etg-v-chip {
            padding: 0.26rem 0.65rem;
            border-radius: 6px;
            background: #14201B;
            border: 1px solid #2D5242;
            font-family: var(--font-mono);
            font-size: 0.74rem;
            color: #E6F2EC;
        }

        /* AI Dashboard Metrics Grid */
        .etg-ai-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(140px, 1fr));
            gap: 0.5rem;
            margin-bottom: 0.75rem;
        }

        .etg-ai-item {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 7px;
            padding: 0.55rem 0.7rem;
        }

        .etg-ai-item-label {
            font-family: var(--font-sans);
            font-size: 0.7rem;
            color: var(--text-secondary);
        }

        .etg-ai-item-value {
            font-family: var(--font-mono);
            font-size: 0.98rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-top: 0.16rem;
        }

        /* Step-by-step Walkthrough */
        .etg-think-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.5rem;
        }

        .etg-think-step {
            display: flex;
            align-items: flex-start;
            gap: 0.55rem;
            padding: 0.58rem 0.7rem;
            border-radius: 7px;
            background: var(--bg-card);
            border: 1px solid var(--border);
            font-size: 0.81rem;
            color: #C7CDD6;
            line-height: 1.4;
        }

        .etg-step-num {
            flex: 0 0 21px;
            height: 21px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-mono);
            font-size: 0.7rem;
            font-weight: 600;
            background: #243842;
            color: #8FC6D8;
            border: 1px solid #385563;
        }

        /* Algorithm Comparison Grid */
        .etg-compare-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.55rem;
        }

        .etg-compare-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 7px;
            padding: 0.68rem 0.8rem;
        }

        .etg-compare-tag {
            display: inline-block;
            font-family: var(--font-mono);
            font-size: 0.62rem;
            font-weight: 600;
            letter-spacing: 0.06em;
            padding: 0.1rem 0.42rem;
            border-radius: 4px;
            margin-bottom: 0.32rem;
            text-transform: uppercase;
        }

        .etg-tag-gen {
            background: #21343D;
            color: #8FC6D8;
            border: 1px solid #345261;
        }

        .etg-tag-solve {
            background: #362E1D;
            color: #E0BD6E;
            border: 1px solid #574828;
        }

        .etg-compare-card strong {
            display: block;
            font-family: var(--font-sans);
            font-size: 0.84rem;
            font-weight: 600;
            color: var(--text-primary);
            margin-bottom: 0.2rem;
        }

        .etg-compare-card span {
            display: block;
            font-size: 0.79rem;
            color: var(--text-secondary);
            line-height: 1.42;
        }

        /* Hint & Playback Boxes */
        .etg-hint-box {
            margin-top: 0.6rem;
            padding: 0.6rem 0.85rem;
            border-radius: 7px;
            background: #2E2719;
            border: 1px solid #63512B;
            font-family: var(--font-mono);
            font-size: 0.76rem;
            color: #F0D99E;
            line-height: 1.45;
        }

        .etg-watch-box {
            margin-top: 0.6rem;
            padding: 0.55rem 0.8rem;
            border-radius: 7px;
            background: #1D2C34;
            border: 1px solid #345161;
            font-family: var(--font-mono);
            font-size: 0.76rem;
            color: #D5E8F0;
        }

        /* Sidebar Legend Swatches */
        .etg-legend {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 0.42rem 0.5rem;
            margin-top: 0.3rem;
        }

        .etg-legend-item {
            display: flex;
            align-items: center;
            gap: 0.42rem;
            font-size: 0.78rem;
            color: #C7CDD6;
        }

        .etg-swatch {
            width: 13px;
            height: 13px;
            border-radius: 3px;
            flex-shrink: 0;
        }

        /* Coordinate Chips */
        .etg-coord-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.42rem;
            margin-top: 0.65rem;
        }

        .etg-coord-chip {
            padding: 0.24rem 0.55rem;
            border-radius: 5px;
            background: var(--bg-card);
            border: 1px solid var(--border);
            font-family: var(--font-mono);
            font-size: 0.72rem;
            color: var(--text-secondary);
        }

        /* Clean, flat-tactile Streamlit buttons */
        div.stButton > button {
            border-radius: 7px;
            padding: 0.46rem 0.55rem;
            font-family: var(--font-sans);
            font-weight: 600;
            font-size: 0.8rem;
            letter-spacing: 0.02em;
            background: var(--bg-card);
            color: var(--text-primary);
            border: 1px solid var(--border-strong);
            white-space: nowrap;
            transition: background-color 0.14s ease, border-color 0.14s ease;
        }

        div.stButton > button p,
        div.stButton > button span,
        div.stButton > button div {
            font-family: var(--font-sans);
            font-size: 0.8rem;
            font-weight: 600;
            letter-spacing: 0.02em;
        }

        div.stButton > button:hover:not(:disabled) {
            background: var(--bg-card-hover);
            border-color: #5C6778;
            color: #FFFFFF;
        }

        div.stButton > button[kind="primary"],
        div.stButton > button[data-testid="stBaseButton-primary"] {
            background: var(--accent);
            color: #FFFFFF !important;
            border: 1px solid var(--accent-hover);
        }

        div.stButton > button[kind="primary"] p,
        div.stButton > button[kind="primary"] span,
        div.stButton > button[kind="primary"] div,
        div.stButton > button[data-testid="stBaseButton-primary"] p,
        div.stButton > button[data-testid="stBaseButton-primary"] span,
        div.stButton > button[data-testid="stBaseButton-primary"] div {
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }

        div.stButton > button[kind="primary"]:hover:not(:disabled),
        div.stButton > button[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
            background: var(--accent-hover);
            border-color: #6DB2C7;
        }

        div.stButton > button:disabled {
            opacity: 0.4;
            border-color: var(--border);
        }

        /* Hide tiny keyboard listener iframe cleanly without stopping scripts */
        iframe[height="1"],
        div[data-testid="stIframe"] {
            border: 0 !important;
            outline: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            height: 0 !important;
            min-height: 0 !important;
            position: fixed !important;
            bottom: 0 !important;
            right: 0 !important;
            opacity: 0 !important;
            pointer-events: none !important;
        }

        /* Responsive Breakpoints */
        @media (max-width: 1024px) {
            .etg-stats-row {
                grid-template-columns: repeat(3, minmax(0, 1fr));
            }
            .etg-think-grid,
            .etg-compare-grid {
                grid-template-columns: 1fr;
            }
        }

        @media (max-width: 720px) {
            .etg-stats-row {
                grid-template-columns: repeat(2, minmax(0, 1fr));
            }
            .etg-feature-grid {
                grid-template-columns: 1fr;
            }
            .etg-header {
                padding: 0.9rem 1rem;
            }
            .etg-maze-frame {
                padding: 8px;
            }
        }
    </style>
    """
