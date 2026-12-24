"""Minimal, editorial-grade responsive CSS for StudyLens (Desktop + Tablet/Mobile App Shell)."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Newsreader:opsz,wght@6..72,500;6..72,600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --bg-canvas: #F8F8F7;
    --bg-surface: #FFFFFF;
    --bg-subtle: #F2F2F0;
    --border-hairline: #E5E5E3;
    --border-strong: #D0D0CC;
    --ink-primary: #161615;
    --ink-secondary: #5C5C58;
    --ink-muted: #8C8C86;
    --accent: #1E40AF;
    --accent-soft: #EFF6FF;
    --accent-border: #BFDBFE;
}

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--ink-primary);
    -webkit-font-smoothing: antialiased;
}

/* Canvas & main container */
.stApp {
    background-color: var(--bg-canvas);
}

.block-container {
    max-width: 1060px !important;
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
}

/* Hide default Streamlit footer & deploy clutter, keep sidebar toggle */
footer, #MainMenu, [data-testid="stDeployButton"] {
    display: none !important;
}

[data-testid="stHeader"] {
    background: transparent !important;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background-color: var(--bg-surface) !important;
    border-right: 1px solid var(--border-hairline) !important;
}

[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem !important;
}

/* Remove all generic heavy shadows across Streamlit widgets */
*, *::before, *::after {
    box-shadow: none !important;
}

/* Editorial Header */
.sl-topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 0 0 1rem 0;
    margin-bottom: 1rem;
    border-bottom: 1px solid var(--border-hairline);
    flex-wrap: wrap;
}

.sl-brand {
    display: flex;
    align-items: baseline;
    gap: 10px;
}

.sl-wordmark {
    font-family: 'Newsreader', Georgia, serif;
    font-size: 1.75rem;
    font-weight: 600;
    letter-spacing: -0.02em;
    color: var(--ink-primary);
    line-height: 1.1;
}

.sl-tagline {
    font-size: 0.85rem;
    color: var(--ink-secondary);
    font-weight: 400;
}

.sl-status-group {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
}

.sl-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 4px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 500;
    border: 1px solid var(--border-hairline);
    background: var(--bg-surface);
    color: var(--ink-secondary);
}

.sl-pill-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #16A34A;
}

.sl-pill-dot.ai {
    background: var(--accent);
}

/* Compact Metrics Strip */
.sl-metrics-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    margin: 0.75rem 0 1.25rem 0;
}

.sl-metric-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: 10px;
    padding: 12px 14px;
}

.sl-metric-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: var(--ink-muted);
    font-weight: 600;
    margin-bottom: 4px;
}

.sl-metric-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.15rem;
    font-weight: 500;
    color: var(--ink-primary);
}

/* Section Headings */
.sl-section-title {
    font-family: 'Newsreader', Georgia, serif;
    font-size: 1.3rem;
    font-weight: 500;
    color: var(--ink-primary);
    margin: 0 0 0.25rem 0;
}

.sl-section-sub {
    font-size: 0.875rem;
    color: var(--ink-secondary);
    margin-bottom: 1rem;
}

/* Inputs, Buttons & File Uploader */
.stButton > button {
    border-radius: 8px !important;
    border: 1px solid var(--border-hairline) !important;
    background-color: var(--bg-surface) !important;
    color: var(--ink-primary) !important;
    font-weight: 500 !important;
    font-size: 0.875rem !important;
    padding: 0.45rem 0.9rem !important;
    transition: background-color 0.15s ease, border-color 0.15s ease !important;
}

.stButton > button:hover {
    border-color: var(--border-strong) !important;
    background-color: var(--bg-subtle) !important;
}

.stButton > button[kind="primary"] {
    background-color: var(--ink-primary) !important;
    color: #FFFFFF !important;
    border-color: var(--ink-primary) !important;
}

.stButton > button[kind="primary"]:hover {
    background-color: #2C2C2A !important;
}

[data-testid="stFileUploader"] section {
    background-color: var(--bg-surface) !important;
    border: 1px dashed var(--border-strong) !important;
    border-radius: 10px !important;
    padding: 1rem !important;
}

[data-testid="stExpander"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: 10px !important;
}

/* Chat messages */
[data-testid="stChatMessage"] {
    background-color: var(--bg-surface) !important;
    border: 1px solid var(--border-hairline) !important;
    border-radius: 10px !important;
    padding: 0.9rem 1rem !important;
    margin-bottom: 0.65rem !important;
}

/* Desktop Navigation Bar (Segmented Control look) */
.st-key-nav_bar {
    background: var(--bg-surface);
    border: 1px solid var(--border-hairline);
    border-radius: 10px;
    padding: 4px;
    margin-bottom: 1.25rem;
}

.st-key-nav_bar [data-testid="stHorizontalBlock"] {
    gap: 4px !important;
}

.st-key-nav_bar .stButton > button {
    width: 100%;
    border: none !important;
    background: transparent !important;
    color: var(--ink-secondary) !important;
    font-size: 0.85rem !important;
    font-weight: 500 !important;
    padding: 0.5rem 0.4rem !important;
    border-radius: 7px !important;
    white-space: nowrap !important;
}

.st-key-nav_bar .stButton > button:hover {
    background: var(--bg-subtle) !important;
    color: var(--ink-primary) !important;
}

.st-key-nav_bar .stButton > button[kind="primary"] {
    background: var(--ink-primary) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
}

/* ==========================================================================
   TABLET & MOBILE APP SHELL (<= 1024px)
   Fixed Bottom Navigation Bar + App-like spacing
   ========================================================================== */
@media (max-width: 1024px) {
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 6.5rem !important;
        padding-left: 0.9rem !important;
        padding-right: 0.9rem !important;
    }

    .sl-wordmark {
        font-size: 1.45rem;
    }

    .sl-tagline {
        display: none;
    }

    .sl-metrics-strip {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
    }

    /* Native App-Style Fixed Bottom Navigation */
    .st-key-nav_bar {
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        z-index: 9999 !important;
        margin: 0 !important;
        border-radius: 0 !important;
        border: none !important;
        border-top: 1px solid var(--border-hairline) !important;
        background: rgba(255, 255, 255, 0.96) !important;
        backdrop-filter: blur(12px) !important;
        -webkit-backdrop-filter: blur(12px) !important;
        padding: 6px 8px calc(8px + env(safe-area-inset-bottom)) 8px !important;
    }

    /* Force 5 columns to stay in a single horizontal row on mobile/tablet */
    .st-key-nav_bar [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 4px !important;
    }

    .st-key-nav_bar [data-testid="stColumn"] {
        flex: 1 1 0 !important;
        min-width: 0 !important;
        width: auto !important;
    }

    .st-key-nav_bar .stButton > button {
        font-size: 0.72rem !important;
        padding: 0.45rem 0.15rem !important;
        border-radius: 8px !important;
        line-height: 1.2 !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }

    .st-key-nav_bar .stButton > button[kind="primary"] {
        background: var(--accent-soft) !important;
        color: var(--accent) !important;
        border: 1px solid var(--accent-border) !important;
    }

    /* Lift chat input above bottom nav bar */
    [data-testid="stChatInput"] {
        margin-bottom: 4.5rem !important;
    }
}

@media (max-width: 480px) {
    .st-key-nav_bar .stButton > button {
        font-size: 0.68rem !important;
        padding: 0.4rem 0.1rem !important;
    }
}
</style>
"""
