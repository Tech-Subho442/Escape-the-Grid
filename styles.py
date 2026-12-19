"""
styles.py
=========
Centralized HTML/CSS design system for "ESCAPE THE GRID" (Phase 4).

Theme Direction:
  - Futuristic dark-navy gaming dashboard
  - Charcoal / black elevated card surfaces
  - Neon cyan (#00E5FF) & electric green (#00FF9C) accents
  - Subtle glowing borders & smooth hover transitions
  - Responsive CSS Grid maze renderer (exact 1:1 cells, zero overflow)
"""

from __future__ import annotations

# Design tokens for maze cells and status badges
CELL_COLORS: dict[str, str] = {
    "WALL": "#0A101D",       # Deep charcoal wall
    "PATH": "#334866",       # Contrasting cool-slate corridor tile
    "VISITED": "#1E3A5F",    # Subtle cyan-tinted player trail
    "START": "#00FF9C",      # Neon electric green
    "EXIT": "#FF3B5C",       # Bright vivid red
    "PLAYER": "#00E5FF",     # Bright neon cyan
    "SOLUTION": "#FFD166",   # Glowing yellow AI BFS path
    "HINT": "#FACC15",       # Next-step BFS hint pulse
}

STATUS_COLORS: dict[str, tuple[str, str]] = {
    "IDLE": ("#94A3B8", "rgba(148, 163, 184, 0.16)"),
    "PLAYING": ("#00E5FF", "rgba(0, 229, 255, 0.15)"),
    "WON": ("#00FF9C", "rgba(0, 255, 156, 0.16)"),
}


def get_base_css() -> str:
    """Return the complete futuristic dashboard stylesheet for Streamlit."""
    return """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@500;700&family=Orbitron:wght@600;700;800&display=swap');

        :root {
            --bg-deep: #060B18;
            --bg-surface: #0D1526;
            --bg-card: #111C33;
            --bg-card-hover: #16233F;
            --border-subtle: rgba(148, 163, 184, 0.16);
            --border-cyan: rgba(0, 229, 255, 0.38);
            --accent-cyan: #00E5FF;
            --accent-green: #00FF9C;
            --accent-red: #FF3B5C;
            --accent-yellow: #FFD166;
            --text-primary: #F1F5F9;
            --text-secondary: #94A3B8;
            --font-display: 'Orbitron', 'Segoe UI', system-ui, sans-serif;
            --font-body: 'Inter', 'Segoe UI', system-ui, sans-serif;
            --font-mono: 'JetBrains Mono', 'Consolas', monospace;
        }

        /* Global App Background & Typography */
        .stApp {
            background:
                radial-gradient(circle at 12% 0%, rgba(0, 229, 255, 0.08), transparent 36%),
                radial-gradient(circle at 88% 8%, rgba(0, 255, 156, 0.06), transparent 32%),
                linear-gradient(180deg, #050914 0%, #070E1F 55%, #050A16 100%);
            color: var(--text-primary);
            font-family: var(--font-body);
        }

        /* Blend Streamlit's default top header bar cleanly into dark navy theme */
        header[data-testid="stHeader"] {
            background: rgba(5, 9, 20, 0.92);
            border-bottom: 1px solid rgba(148, 163, 184, 0.12);
        }

        .main .block-container {
            padding-top: 1rem;
            padding-bottom: 2rem;
            max-width: 1380px;
        }

        /* Sidebar Surface */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #080E1E 0%, #0B1426 100%);
            border-right: 1px solid var(--border-subtle);
        }

        section[data-testid="stSidebar"] h2,
        section[data-testid="stSidebar"] h3,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] label,
        section[data-testid="stSidebar"] span {
            color: var(--text-primary);
        }

        /* Header Banner */
        .etg-header {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            padding: 1.15rem 1.5rem;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(13, 21, 38, 0.96) 0%, rgba(17, 28, 51, 0.96) 100%);
            border: 1px solid var(--border-cyan);
            box-shadow: 0 0 28px rgba(0, 229, 255, 0.09), inset 0 1px 0 rgba(255, 255, 255, 0.05);
            margin-bottom: 1.15rem;
        }

        .etg-header-left {
            display: flex;
            flex-direction: column;
            gap: 0.25rem;
        }

        .etg-badge-row {
            display: flex;
            align-items: center;
            gap: 0.5rem;
            flex-wrap: wrap;
        }

        .etg-ai-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            padding: 0.18rem 0.65rem;
            border-radius: 999px;
            font-family: var(--font-mono);
            font-size: 0.7rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: #04131B;
            background: linear-gradient(90deg, #00E5FF 0%, #00FF9C 100%);
            box-shadow: 0 0 12px rgba(0, 229, 255, 0.35);
        }

        .etg-tech-pill {
            font-family: var(--font-mono);
            font-size: 0.68rem;
            color: var(--text-secondary);
            padding: 0.16rem 0.55rem;
            border-radius: 999px;
            border: 1px solid var(--border-subtle);
            background: rgba(15, 23, 42, 0.65);
        }

        .etg-title {
            margin: 0.1rem 0 0 0;
            font-family: var(--font-display);
            font-size: clamp(1.45rem, 2.6vw, 2.05rem);
            font-weight: 800;
            letter-spacing: 0.08em;
            color: #F8FAFC;
            text-shadow: 0 0 18px rgba(0, 229, 255, 0.28);
            line-height: 1.15;
        }

        .etg-subtitle {
            margin: 0;
            font-family: var(--font-mono);
            font-size: 0.78rem;
            letter-spacing: 0.14em;
            color: var(--accent-cyan);
            opacity: 0.9;
        }

        .etg-status-pill {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            padding: 0.45rem 0.95rem;
            border-radius: 999px;
            font-family: var(--font-mono);
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            border: 1px solid currentColor;
            white-space: nowrap;
        }

        .etg-status-dot {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background: currentColor;
            box-shadow: 0 0 8px currentColor;
        }

        /* Elevated Panel / Card Surfaces */
        .etg-panel {
            background: linear-gradient(180deg, rgba(13, 21, 38, 0.92) 0%, rgba(11, 18, 33, 0.96) 100%);
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.9rem;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.28);
        }

        .etg-panel-title {
            font-family: var(--font-display);
            font-size: 0.86rem;
            font-weight: 700;
            letter-spacing: 0.1em;
            color: var(--accent-cyan);
            margin: 0 0 0.7rem 0;
            text-transform: uppercase;
            display: flex;
            align-items: center;
            gap: 0.45rem;
        }

        /* Statistic Cards Grid */
        .etg-stats-row {
            display: grid;
            grid-template-columns: repeat(5, minmax(0, 1fr));
            gap: 0.65rem;
            margin-bottom: 1rem;
        }

        .etg-stat-card {
            background: linear-gradient(180deg, #111C33 0%, #0D1628 100%);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 0.75rem 0.85rem;
            transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
        }

        .etg-stat-card:hover {
            border-color: var(--border-cyan);
            transform: translateY(-1px);
            box-shadow: 0 0 16px rgba(0, 229, 255, 0.12);
        }

        .etg-stat-label {
            font-family: var(--font-mono);
            font-size: 0.67rem;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: var(--text-secondary);
            margin-bottom: 0.3rem;
        }

        .etg-stat-value {
            font-family: var(--font-display);
            font-size: 1.2rem;
            font-weight: 700;
            color: var(--text-primary);
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .etg-stat-accent-cyan { color: var(--accent-cyan); }
        .etg-stat-accent-green { color: var(--accent-green); }
        .etg-stat-accent-yellow { color: var(--accent-yellow); }

        /* Maze Board Frame & Responsive CSS Grid */
        .etg-maze-frame {
            background: linear-gradient(180deg, #09101E 0%, #070C17 100%);
            border: 1px solid rgba(0, 229, 255, 0.28);
            border-radius: 14px;
            padding: 14px;
            box-shadow: 0 0 30px rgba(0, 229, 255, 0.08), inset 0 0 24px rgba(0, 0, 0, 0.55);
            width: 100%;
            box-sizing: border-box;
            overflow: hidden;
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
            border-radius: 4px;
            font-family: var(--font-mono);
            font-weight: 800;
            line-height: 1;
            box-sizing: border-box;
            user-select: none;
            transition: transform 0.14s ease, box-shadow 0.14s ease;
        }

        .etg-cell-wall {
            background: #0A101D;
            border: 1px solid rgba(30, 41, 59, 0.72);
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.02);
        }

        .etg-cell-path {
            background: #2C3F5B;
            border: 1px solid rgba(100, 116, 139, 0.28);
        }

        .etg-cell-visited {
            background: #1C3E61;
            border: 1px solid rgba(0, 229, 255, 0.28);
            color: rgba(0, 229, 255, 0.72);
        }

        .etg-cell-solution {
            background: linear-gradient(135deg, #FFD166 0%, #F59E0B 100%);
            border: 1px solid #FEF08A;
            color: #1F1500;
            box-shadow: 0 0 10px rgba(255, 209, 102, 0.48);
        }

        .etg-cell-hint {
            background: linear-gradient(135deg, rgba(250, 204, 21, 0.9) 0%, rgba(0, 229, 255, 0.85) 100%);
            border: 2px solid #FEF08A;
            color: #05111D;
            box-shadow: 0 0 14px rgba(250, 204, 21, 0.65);
            animation: etg-pulse 1.25s ease-in-out infinite;
        }

        .etg-cell-start {
            background: linear-gradient(135deg, #00FF9C 0%, #05C47C 100%);
            border: 1px solid #A7F3D0;
            color: #032116;
            box-shadow: 0 0 12px rgba(0, 255, 156, 0.52);
        }

        .etg-cell-exit {
            background: linear-gradient(135deg, #FF3B5C 0%, #E11D48 100%);
            border: 1px solid #FECDD3;
            color: #FFFFFF;
            box-shadow: 0 0 14px rgba(255, 59, 92, 0.58);
        }

        .etg-cell-player {
            background: linear-gradient(135deg, #00E5FF 0%, #0284C7 100%);
            border: 2px solid #E0F2FE;
            color: #02131F;
            box-shadow: 0 0 16px rgba(0, 229, 255, 0.82);
            transform: scale(1.03);
            z-index: 2;
        }

        @keyframes etg-pulse {
            0%, 100% { box-shadow: 0 0 8px rgba(250, 204, 21, 0.45); }
            50% { box-shadow: 0 0 18px rgba(250, 204, 21, 0.92); }
        }

        /* Feedback Bar Under Maze */
        .etg-feedback-bar {
            margin-top: 0.65rem;
            padding: 0.55rem 0.9rem;
            border-radius: 10px;
            background: rgba(15, 23, 42, 0.82);
            border: 1px solid var(--border-subtle);
            font-family: var(--font-mono);
            font-size: 0.78rem;
            color: #CBD5E1;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 0.75rem;
            flex-wrap: wrap;
        }

        /* Progress Bar */
        .etg-progress-wrap {
            margin-top: 0.5rem;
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
            height: 8px;
            border-radius: 999px;
            background: rgba(30, 41, 59, 0.85);
            overflow: hidden;
            border: 1px solid rgba(148, 163, 184, 0.14);
        }

        .etg-progress-fill {
            height: 100%;
            border-radius: 999px;
            background: linear-gradient(90deg, #00E5FF 0%, #00FF9C 100%);
            transition: width 0.25s ease;
            box-shadow: 0 0 10px rgba(0, 229, 255, 0.5);
        }

        /* Idle Welcome Screen */
        .etg-hero {
            padding: 2.2rem 2rem;
            border-radius: 16px;
            background:
                radial-gradient(circle at 80% 20%, rgba(0, 229, 255, 0.12), transparent 40%),
                radial-gradient(circle at 20% 80%, rgba(0, 255, 156, 0.08), transparent 40%),
                linear-gradient(135deg, #0B1325 0%, #101B32 100%);
            border: 1px solid var(--border-cyan);
            box-shadow: 0 12px 36px rgba(0, 0, 0, 0.36);
            text-align: center;
            margin-bottom: 1.2rem;
        }

        .etg-hero h2 {
            font-family: var(--font-display);
            font-size: clamp(1.35rem, 2.4vw, 1.9rem);
            color: #F8FAFC;
            margin: 0.35rem 0 0.6rem 0;
            letter-spacing: 0.06em;
        }

        .etg-hero p {
            color: #CBD5E1;
            max-width: 680px;
            margin: 0 auto 1.15rem auto;
            font-size: 0.96rem;
            line-height: 1.55;
        }

        .etg-feature-grid {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 1.1rem;
            text-align: left;
        }

        .etg-feature-card {
            background: rgba(10, 17, 32, 0.75);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 0.9rem 1rem;
        }

        .etg-feature-card strong {
            display: block;
            color: var(--accent-cyan);
            font-family: var(--font-display);
            font-size: 0.8rem;
            letter-spacing: 0.06em;
            margin-bottom: 0.3rem;
        }

        .etg-feature-card span {
            color: #94A3B8;
            font-size: 0.82rem;
            line-height: 1.45;
        }

        /* Victory Card */
        .etg-victory {
            padding: 1.15rem 1.35rem;
            border-radius: 14px;
            background: linear-gradient(135deg, rgba(0, 255, 156, 0.14) 0%, rgba(0, 229, 255, 0.12) 100%);
            border: 1px solid rgba(0, 255, 156, 0.65);
            box-shadow: 0 0 28px rgba(0, 255, 156, 0.16);
            margin-bottom: 1rem;
        }

        .etg-victory-title {
            font-family: var(--font-display);
            font-size: 1.15rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            color: var(--accent-green);
            margin: 0 0 0.3rem 0;
        }

        .etg-victory-sub {
            color: #E2E8F0;
            font-size: 0.9rem;
            margin: 0 0 0.7rem 0;
        }

        .etg-victory-metrics {
            display: flex;
            flex-wrap: wrap;
            gap: 0.6rem;
        }

        .etg-v-chip {
            padding: 0.3rem 0.7rem;
            border-radius: 8px;
            background: rgba(6, 11, 24, 0.65);
            border: 1px solid rgba(0, 255, 156, 0.35);
            font-family: var(--font-mono);
            font-size: 0.76rem;
            color: #F1F5F9;
        }

        /* AI Dashboard Metrics Grid */
        .etg-ai-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
            gap: 0.55rem;
            margin-bottom: 0.85rem;
        }

        .etg-ai-item {
            background: rgba(9, 15, 29, 0.85);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 0.6rem 0.75rem;
        }

        .etg-ai-item-label {
            font-family: var(--font-mono);
            font-size: 0.65rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: var(--text-secondary);
        }

        .etg-ai-item-value {
            font-family: var(--font-mono);
            font-size: 1.02rem;
            font-weight: 700;
            color: #F8FAFC;
            margin-top: 0.2rem;
        }

        /* How The AI Thinks Stepper */
        .etg-think-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.55rem;
        }

        .etg-think-step {
            display: flex;
            align-items: flex-start;
            gap: 0.55rem;
            padding: 0.6rem 0.7rem;
            border-radius: 10px;
            background: rgba(9, 15, 29, 0.72);
            border: 1px solid var(--border-subtle);
            font-size: 0.8rem;
            color: #CBD5E1;
            line-height: 1.38;
        }

        .etg-step-num {
            flex: 0 0 22px;
            height: 22px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-family: var(--font-mono);
            font-size: 0.72rem;
            font-weight: 700;
            background: rgba(0, 229, 255, 0.16);
            color: var(--accent-cyan);
            border: 1px solid rgba(0, 229, 255, 0.45);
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
            color: #CBD5E1;
        }

        .etg-swatch {
            width: 14px;
            height: 14px;
            border-radius: 3px;
            flex-shrink: 0;
        }

        /* Coordinate Chips */
        .etg-coord-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.45rem;
            margin-top: 0.6rem;
        }

        .etg-coord-chip {
            padding: 0.25rem 0.55rem;
            border-radius: 7px;
            background: rgba(9, 15, 29, 0.85);
            border: 1px solid var(--border-subtle);
            font-family: var(--font-mono);
            font-size: 0.73rem;
            color: #CBD5E1;
        }

        /* Streamlit Button Polish (safe, non-destructive) */
        div.stButton > button {
            border-radius: 10px;
            padding: 0.48rem 0.55rem;
            font-family: var(--font-mono);
            font-weight: 700;
            font-size: 0.76rem;
            letter-spacing: 0.04em;
            background: linear-gradient(180deg, #16233E 0%, #101A2F 100%);
            color: #F1F5F9;
            border: 1px solid rgba(0, 229, 255, 0.3);
            white-space: nowrap;
            transition: transform 0.16s ease, border-color 0.16s ease, box-shadow 0.16s ease, background 0.16s ease;
        }

        div.stButton > button p,
        div.stButton > button span,
        div.stButton > button div {
            font-family: var(--font-mono);
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.04em;
        }

        div.stButton > button:hover:not(:disabled) {
            border-color: #00E5FF;
            background: linear-gradient(180deg, #1B2D52 0%, #13213D 100%);
            box-shadow: 0 0 14px rgba(0, 229, 255, 0.28);
            transform: translateY(-1px);
            color: #FFFFFF;
        }

        div.stButton > button[kind="primary"],
        div.stButton > button[data-testid="stBaseButton-primary"] {
            background: linear-gradient(90deg, #00E5FF 0%, #00FF9C 100%);
            color: #031520 !important;
            border: 1px solid transparent;
            box-shadow: 0 0 16px rgba(0, 229, 255, 0.26);
        }

        div.stButton > button[kind="primary"] p,
        div.stButton > button[kind="primary"] span,
        div.stButton > button[kind="primary"] div,
        div.stButton > button[data-testid="stBaseButton-primary"] p,
        div.stButton > button[data-testid="stBaseButton-primary"] span,
        div.stButton > button[data-testid="stBaseButton-primary"] div {
            color: #031520 !important;
            font-weight: 800 !important;
        }

        div.stButton > button[kind="primary"]:hover:not(:disabled),
        div.stButton > button[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
            box-shadow: 0 0 22px rgba(0, 255, 156, 0.48);
            filter: brightness(1.06);
            color: #021018 !important;
        }

        div.stButton > button:disabled {
            opacity: 0.38;
            border-color: rgba(148, 163, 184, 0.18);
            box-shadow: none;
        }

        /* Watch AI Solve Bar & Hint Box */
        .etg-hint-box {
            margin-top: 0.65rem;
            padding: 0.65rem 0.9rem;
            border-radius: 10px;
            background: rgba(250, 204, 21, 0.12);
            border: 1px solid rgba(250, 204, 21, 0.55);
            font-family: var(--font-mono);
            font-size: 0.78rem;
            color: #FEF08A;
            line-height: 1.45;
        }

        .etg-watch-box {
            margin-top: 0.65rem;
            padding: 0.65rem 0.9rem;
            border-radius: 10px;
            background: rgba(0, 229, 255, 0.1);
            border: 1px solid rgba(0, 229, 255, 0.45);
            font-family: var(--font-mono);
            font-size: 0.78rem;
            color: #E0F2FE;
        }

        /* Algorithm Comparison Grid */
        .etg-compare-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.6rem;
        }

        .etg-compare-card {
            background: rgba(9, 15, 29, 0.82);
            border: 1px solid var(--border-subtle);
            border-radius: 10px;
            padding: 0.7rem 0.85rem;
        }

        .etg-compare-tag {
            display: inline-block;
            font-family: var(--font-mono);
            font-size: 0.62rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            padding: 0.12rem 0.45rem;
            border-radius: 999px;
            margin-bottom: 0.35rem;
            text-transform: uppercase;
        }

        .etg-tag-gen {
            background: rgba(0, 229, 255, 0.16);
            color: var(--accent-cyan);
            border: 1px solid rgba(0, 229, 255, 0.38);
        }

        .etg-tag-solve {
            background: rgba(255, 209, 102, 0.16);
            color: var(--accent-yellow);
            border: 1px solid rgba(255, 209, 102, 0.4);
        }

        .etg-compare-card strong {
            display: block;
            font-family: var(--font-display);
            font-size: 0.82rem;
            color: #F8FAFC;
            margin-bottom: 0.25rem;
            letter-spacing: 0.06em;
        }

        .etg-compare-card span {
            display: block;
            font-size: 0.79rem;
            color: #94A3B8;
            line-height: 1.42;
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
                padding: 0.95rem 1rem;
            }
            .etg-maze-frame {
                padding: 8px;
            }
        }
    </style>
    """
