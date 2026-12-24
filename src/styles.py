"""Industry-grade, animated, responsive CSS for StudyLens (Desktop + Tablet/Mobile App Shell)."""

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');

:root {
    --bg-canvas: #F1F5F9;
    --bg-surface: #FFFFFF;
    --bg-subtle: #F8FAFC;
    --border-light: #E2E8F0;
    --border-focus: #818CF8;
    --ink-primary: #0F172A;
    --ink-secondary: #475569;
    --ink-muted: #64748B;
    --brand-primary: #4F46E5;
    --brand-secondary: #7C3AED;
    --brand-soft: #EEF2FF;
    --emerald: #10B981;
    --emerald-soft: #ECFDF5;
    --amber: #F59E0B;
    --amber-soft: #FFFBEB;
    --rose: #EF4444;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
    --shadow-md: 0 4px 16px -2px rgba(15, 23, 42, 0.08), 0 2px 6px -1px rgba(15, 23, 42, 0.04);
    --shadow-brand: 0 8px 24px -4px rgba(79, 70, 229, 0.28);
}

@keyframes fadeSlideUp {
    from {
        opacity: 0;
        transform: translateY(10px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes pulseRing {
    0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.65); }
    70% { transform: scale(1); box-shadow: 0 0 0 6px rgba(16, 185, 129, 0); }
    100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(16, 185, 129, 0); }
}

@keyframes gradientFlow {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--ink-primary);
    -webkit-font-smoothing: antialiased;
}

.stApp {
    background: radial-gradient(circle at top right, #EEF2FF 0%, #F1F5F9 45%, #F8FAFC 100%);
}

.block-container {
    max-width: 1160px !important;
    padding-top: 1.25rem !important;
    padding-bottom: 3.5rem !important;
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    animation: fadeSlideUp 0.35s ease-out;
}

footer, #MainMenu, [data-testid="stDeployButton"] {
    display: none !important;
}

[data-testid="stHeader"] {
    background: transparent !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #FFFFFF !important;
    border-right: 1px solid var(--border-light) !important;
}

/* Hero Topbar */
.sl-hero {
    background: linear-gradient(125deg, #1E1B4B 0%, #312E81 42%, #4F46E5 100%);
    background-size: 200% 200%;
    animation: gradientFlow 12s ease infinite;
    border-radius: 16px;
    padding: 1.25rem 1.5rem;
    margin-bottom: 1.15rem;
    color: #FFFFFF;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex-wrap: wrap;
    box-shadow: var(--shadow-brand);
}

.sl-hero-left {
    display: flex;
    flex-direction: column;
    gap: 4px;
}

.sl-brand-row {
    display: flex;
    align-items: center;
    gap: 10px;
}

.sl-logo-badge {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.16);
    border: 1px solid rgba(255, 255, 255, 0.28);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-weight: 800;
    font-size: 1.05rem;
    color: #FFFFFF;
}

.sl-wordmark {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.55rem;
    font-weight: 800;
    letter-spacing: -0.03em;
    color: #FFFFFF;
}

.sl-pro-tag {
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 2px 8px;
    border-radius: 999px;
    background: rgba(16, 185, 129, 0.22);
    border: 1px solid rgba(16, 185, 129, 0.5);
    color: #A7F3D0;
}

.sl-tagline {
    font-size: 0.85rem;
    color: #CBD5E1;
}

.sl-hero-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}

.sl-glass-pill {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    background: rgba(255, 255, 255, 0.13);
    border: 1px solid rgba(255, 255, 255, 0.22);
    color: #F8FAFC;
    backdrop-filter: blur(8px);
}

.sl-live-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #10B981;
    animation: pulseRing 2s infinite;
}

.sl-live-dot.ai {
    background: #38BDF8;
}

.sl-avatar-chip {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 4px 12px 4px 5px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.18);
    border: 1px solid rgba(255, 255, 255, 0.28);
    font-size: 0.78rem;
    font-weight: 600;
    color: #FFFFFF;
}

.sl-avatar-circle {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: #4F46E5;
    border: 1.5px solid #FFFFFF;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.72rem;
    font-weight: 700;
    color: #FFFFFF;
    overflow: hidden;
}

.sl-avatar-circle img {
    width: 100%;
    height: 100%;
    object-fit: cover;
}

/* KPI Grid */
.sl-kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
    margin: 0.75rem 0 1.25rem 0;
    animation: fadeSlideUp 0.4s ease-out;
}

.sl-kpi-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-radius: 14px;
    padding: 14px 16px;
    box-shadow: var(--shadow-sm);
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
    position: relative;
    overflow: hidden;
}

.sl-kpi-card::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 3px;
    background: linear-gradient(90deg, var(--brand-primary), var(--brand-secondary));
    opacity: 0.85;
}

.sl-kpi-card:hover {
    transform: translateY(-2px);
    box-shadow: var(--shadow-md);
    border-color: var(--border-focus);
}

.sl-kpi-label {
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--ink-muted);
    font-weight: 700;
    margin-bottom: 6px;
}

.sl-kpi-value {
    font-family: 'JetBrains Mono', monospace;
    font-size: 1.35rem;
    font-weight: 600;
    color: var(--ink-primary);
}

/* Section Headers */
.sl-section-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-radius: 14px;
    padding: 1.1rem 1.25rem;
    margin-bottom: 1rem;
    box-shadow: var(--shadow-sm);
    animation: fadeSlideUp 0.3s ease-out;
}

.sl-section-title {
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 1.2rem;
    font-weight: 700;
    color: var(--ink-primary);
    margin: 0 0 2px 0;
}

.sl-section-sub {
    font-size: 0.86rem;
    color: var(--ink-secondary);
    margin: 0;
}

/* Buttons & Inputs */
.stButton > button {
    border-radius: 10px !important;
    border: 1px solid var(--border-light) !important;
    background: var(--bg-surface) !important;
    color: var(--ink-primary) !important;
    font-weight: 600 !important;
    font-size: 0.85rem !important;
    padding: 0.5rem 1rem !important;
    box-shadow: var(--shadow-sm) !important;
    transition: all 0.18s cubic-bezier(0.4, 0, 0.2, 1) !important;
}

.stButton > button:hover {
    transform: translateY(-1px);
    border-color: var(--brand-primary) !important;
    color: var(--brand-primary) !important;
    box-shadow: var(--shadow-md) !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%) !important;
    color: #FFFFFF !important;
    border: none !important;
    box-shadow: 0 4px 12px rgba(79, 70, 229, 0.25) !important;
}

.stButton > button[kind="primary"]:hover {
    background: linear-gradient(135deg, #4338CA 0%, #4F46E5 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 6px 18px rgba(79, 70, 229, 0.35) !important;
}

[data-testid="stFileUploader"] section {
    background: var(--bg-surface) !important;
    border: 2px dashed #CBD5E1 !important;
    border-radius: 14px !important;
    padding: 1.25rem !important;
    transition: border-color 0.2s ease, background-color 0.2s ease !important;
}

[data-testid="stFileUploader"] section:hover {
    border-color: var(--brand-primary) !important;
    background: var(--brand-soft) !important;
}

[data-testid="stExpander"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-light) !important;
    border-radius: 12px !important;
    box-shadow: var(--shadow-sm) !important;
}

[data-testid="stChatMessage"] {
    background: var(--bg-surface) !important;
    border: 1px solid var(--border-light) !important;
    border-radius: 14px !important;
    padding: 1rem 1.15rem !important;
    margin-bottom: 0.75rem !important;
    box-shadow: var(--shadow-sm) !important;
    animation: fadeSlideUp 0.25s ease-out;
}

/* 3D Interactive Flashcard */
.sl-flashcard-wrap {
    perspective: 1000px;
    margin: 0.75rem 0 1rem 0;
}

.sl-flashcard {
    background: linear-gradient(145deg, #FFFFFF 0%, #F8FAFC 100%);
    border: 1px solid var(--border-light);
    border-left: 5px solid var(--brand-primary);
    border-radius: 16px;
    padding: 2rem 1.5rem;
    min-height: 190px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    box-shadow: var(--shadow-md);
    animation: fadeSlideUp 0.3s ease-out;
}

.sl-flashcard.back {
    background: linear-gradient(145deg, #EEF2FF 0%, #FFFFFF 100%);
    border-left: 5px solid var(--emerald);
}

.sl-card-tag {
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--brand-primary);
    background: var(--brand-soft);
    padding: 4px 10px;
    border-radius: 999px;
    margin-bottom: 14px;
}

.sl-flashcard.back .sl-card-tag {
    color: #047857;
    background: var(--emerald-soft);
}

.sl-card-text {
    font-size: 1.15rem;
    font-weight: 600;
    line-height: 1.5;
    color: var(--ink-primary);
    max-width: 680px;
}

/* History Card */
.sl-history-item {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-radius: 12px;
    padding: 0.9rem 1.1rem;
    margin-bottom: 0.7rem;
    box-shadow: var(--shadow-sm);
    transition: border-color 0.2s ease, transform 0.2s ease;
}

.sl-history-item:hover {
    border-color: var(--brand-primary);
    transform: translateX(3px);
}

.sl-history-meta {
    font-size: 0.75rem;
    color: var(--ink-muted);
    font-family: 'JetBrains Mono', monospace;
    margin-bottom: 4px;
}

/* Desktop Navigation Bar */
.st-key-nav_bar {
    background: var(--bg-surface);
    border: 1px solid var(--border-light);
    border-radius: 14px;
    padding: 6px;
    margin-bottom: 1.25rem;
    box-shadow: var(--shadow-sm);
}

.st-key-nav_bar [data-testid="stHorizontalBlock"] {
    gap: 6px !important;
}

.st-key-nav_bar .stButton > button {
    width: 100%;
    border: none !important;
    box-shadow: none !important;
    background: transparent !important;
    color: var(--ink-secondary) !important;
    font-size: 0.84rem !important;
    font-weight: 600 !important;
    padding: 0.55rem 0.4rem !important;
    border-radius: 10px !important;
    white-space: nowrap !important;
}

.st-key-nav_bar .stButton > button:hover {
    transform: none !important;
    background: var(--bg-subtle) !important;
    color: var(--brand-primary) !important;
}

.st-key-nav_bar .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #4F46E5 0%, #6366F1 100%) !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 10px rgba(79, 70, 229, 0.24) !important;
}

/* ==========================================================================
   TABLET & MOBILE APP SHELL (<= 1024px)
   Native Bottom Navigation Bar + App Spacing
   ========================================================================== */
@media (max-width: 1024px) {
    .block-container {
        padding-top: 0.85rem !important;
        padding-bottom: 6.5rem !important;
        padding-left: 0.85rem !important;
        padding-right: 0.85rem !important;
    }

    .sl-hero {
        padding: 1rem 1.1rem;
        border-radius: 14px;
    }

    .sl-wordmark {
        font-size: 1.35rem;
    }

    .sl-tagline {
        display: none;
    }

    .sl-kpi-grid {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 8px;
    }

    .st-key-nav_bar {
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        z-index: 9999 !important;
        margin: 0 !important;
        border-radius: 18px 18px 0 0 !important;
        border: none !important;
        border-top: 1px solid var(--border-light) !important;
        background: rgba(255, 255, 255, 0.96) !important;
        backdrop-filter: blur(16px) !important;
        -webkit-backdrop-filter: blur(16px) !important;
        box-shadow: 0 -6px 24px rgba(15, 23, 42, 0.08) !important;
        padding: 7px 6px calc(8px + env(safe-area-inset-bottom)) 6px !important;
    }

    .st-key-nav_bar [data-testid="stHorizontalBlock"] {
        display: flex !important;
        flex-direction: row !important;
        flex-wrap: nowrap !important;
        align-items: center !important;
        justify-content: space-between !important;
        gap: 3px !important;
    }

    .st-key-nav_bar [data-testid="stColumn"] {
        flex: 1 1 0 !important;
        min-width: 0 !important;
        width: auto !important;
    }

    .st-key-nav_bar .stButton > button {
        font-size: 0.7rem !important;
        padding: 0.48rem 0.1rem !important;
        border-radius: 10px !important;
        line-height: 1.15 !important;
        overflow: hidden !important;
        text-overflow: ellipsis !important;
    }

    .st-key-nav_bar .stButton > button[kind="primary"] {
        background: var(--brand-soft) !important;
        color: var(--brand-primary) !important;
        box-shadow: none !important;
        border: 1px solid #C7D2FE !important;
    }

    [data-testid="stChatInput"] {
        margin-bottom: 4.5rem !important;
    }
}

@media (max-width: 480px) {
    .st-key-nav_bar .stButton > button {
        font-size: 0.64rem !important;
        padding: 0.42rem 0.05rem !important;
    }
}
</style>
"""
