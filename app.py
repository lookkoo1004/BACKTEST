from datetime import date, timedelta
<<<<<<< HEAD
import json
import os
import re
from typing import Any
=======
import inspect
import json
from pathlib import Path
import FinanceDataReader as fdr
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
import numpy as np
import pandas as pd
import streamlit as st

<<<<<<< HEAD
try:
    import yfinance as yf
except Exception:
    yf = None

try:
    import backend as _ext_backend
except Exception:
    _ext_backend = None


# ==========================================================
# [0. 페이지 설정 및 전역 스타일]
# ==========================================================
st.set_page_config(page_title="LK STOCK ANALYSIS", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --lk-top-offset: 122px;
        --lk-bg-canvas: #0b0e14;
        --lk-bg-surface: #111622;
        --lk-bg-elevated: #171e2e;
        --lk-bg-hover: #1e273b;
        --lk-border-subtle: rgba(148, 163, 184, 0.12);
        --lk-border-strong: rgba(148, 163, 184, 0.22);
        --lk-text-primary: #f8fafc;
        --lk-text-secondary: #94a3b8;
        --lk-text-muted: #64748b;
        --lk-accent-amber: #f59e0b;
        --lk-accent-amber-bright: #fbbf24;
        --lk-accent-amber-soft: rgba(245, 158, 11, 0.15);
        --lk-accent-amber-border: rgba(245, 158, 11, 0.48);
        --lk-accent-teal: #2dd4bf;
        --lk-accent-teal-soft: rgba(45, 212, 191, 0.14);
        --lk-accent-teal-border: rgba(45, 212, 191, 0.45);
        --lk-accent-blue: #38bdf8;
        --lk-accent-blue-soft: rgba(56, 189, 248, 0.14);
        --lk-accent-blue-border: rgba(56, 189, 248, 0.45);
        --lk-accent-red: #fb7185;
        --lk-accent-red-soft: rgba(251, 113, 133, 0.14);
        --lk-lh-tight: 1.25;
        --lk-lh-body: 1.62;
        --lk-ls-display: -0.03em;
        --lk-ls-heading: -0.02em;
        --lk-ls-body: -0.005em;
    }

    .stApp,
    .stApp p,
    .stApp label,
    .stApp input,
    .stApp button,
    .stApp select,
    .stApp textarea,
    .stApp li,
    .stApp td,
    .stApp th,
    [data-testid="stMarkdownContainer"] div,
    [data-testid="stMarkdownContainer"] span {
        font-variant-numeric: tabular-nums lining-nums;
        letter-spacing: var(--lk-ls-body);
        line-height: var(--lk-lh-body);
        -webkit-font-smoothing: antialiased;
        -moz-osx-font-smoothing: grayscale;
    }

    [data-testid="stIconMaterial"],
    .material-icons,
    .material-symbols-outlined,
    .material-symbols-rounded,
    span[class*="icon"] {
        font-family: 'Material Symbols Rounded', 'Material Icons' !important;
        letter-spacing: normal !important;
        font-variant-numeric: normal !important;
    }

    .stApp {
        background-color: var(--lk-bg-canvas) !important;
        color: var(--lk-text-primary) !important;
        font-size: 15px !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 0px !important;
        min-height: 0px !important;
    }

    .block-container {
        padding-top: var(--lk-top-offset) !important;
        padding-bottom: 3.5rem;
    }

    .lk-top-header {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 60px;
        z-index: 1000;
        background: rgba(11, 14, 20, 0.95);
        backdrop-filter: blur(14px);
        border-bottom: 1px solid var(--lk-border-subtle);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 32px;
    }

    .lk-brand-title {
        font-size: 1.52rem;
        font-weight: 800;
        color: var(--lk-text-primary);
        letter-spacing: var(--lk-ls-display);
        line-height: var(--lk-lh-tight);
        white-space: nowrap;
        user-select: none;
    }

    .lk-brand-badge {
        display: inline-flex;
        align-items: center;
        margin-left: 12px;
        padding: 3px 11px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        color: var(--lk-accent-teal);
        background: var(--lk-accent-teal-soft);
        border: 1px solid var(--lk-accent-teal-border);
        vertical-align: middle;
    }

    .lk-subnav-bar {
        position: fixed;
        top: 60px;
        left: 0;
        right: 0;
        height: 50px;
        z-index: 1001;
        background: rgba(15, 20, 31, 0.97);
        backdrop-filter: blur(14px);
        border-bottom: 1px solid var(--lk-border-strong);
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0 32px;
    }

    .lk-subnav-item {
        display: inline-flex;
        align-items: center;
        height: 100%;
        padding: 0 18px;
        font-size: 1.08rem;
        font-weight: 700;
        letter-spacing: var(--lk-ls-heading);
        color: var(--lk-text-secondary) !important;
        border-bottom: 3px solid transparent;
        white-space: nowrap;
        cursor: pointer;
        user-select: none;
        text-decoration: none !important;
        transition: color 0.16s ease, border-color 0.16s ease;
    }

    .lk-subnav-item:hover {
        color: var(--lk-text-primary) !important;
    }

    .lk-subnav-item.active {
        color: var(--lk-accent-amber-bright) !important;
        font-weight: 800;
        border-bottom-color: var(--lk-accent-amber);
    }

    a.lk-nav-link {
        text-decoration: none;
    }

    label, .stCheckbox label p, .stRadio label p, .stSelectbox label p,
    .stNumberInput label p, .stTextInput label p, .stDateInput label p,
    .stMultiSelect label p {
        font-size: 0.84rem !important;
        font-weight: 600 !important;
        color: var(--lk-text-secondary) !important;
        letter-spacing: -0.005em !important;
        line-height: 1.45 !important;
    }

    button[role="tab"] {
        font-size: 0.92rem !important;
        font-weight: 700 !important;
        letter-spacing: var(--lk-ls-heading) !important;
        color: var(--lk-text-secondary) !important;
    }

    button[role="tab"][aria-selected="true"] {
        color: var(--lk-accent-amber-bright) !important;
        font-weight: 700 !important;
    }

    div[data-baseweb="tab-highlight"] {
        background-color: var(--lk-accent-amber) !important;
    }

    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div,
    div[data-baseweb="base-input"] {
        background-color: var(--lk-bg-elevated) !important;
        border-color: var(--lk-border-strong) !important;
        border-radius: 10px !important;
        color: var(--lk-text-primary) !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }

    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    div[data-baseweb="select"] span {
        color: var(--lk-text-primary) !important;
        font-size: 0.9rem !important;
        font-weight: 500 !important;
    }

    div[data-baseweb="input"]:focus-within,
    div[data-baseweb="select"] > div:focus-within,
    div[data-baseweb="base-input"]:focus-within {
        border-color: var(--lk-accent-amber) !important;
        box-shadow: 0 0 0 1px var(--lk-accent-amber-border) !important;
    }

    .stButton > button, .stDownloadButton > button {
        background-color: var(--lk-bg-elevated) !important;
        color: var(--lk-text-primary) !important;
        border: 1px solid var(--lk-border-strong) !important;
        border-radius: 10px !important;
        font-size: 0.88rem !important;
        font-weight: 700 !important;
        letter-spacing: var(--lk-ls-heading) !important;
        line-height: 1.35 !important;
        transition: all 0.15s ease !important;
    }

    .stButton > button:hover, .stDownloadButton > button:hover {
        background-color: var(--lk-bg-hover) !important;
        border-color: var(--lk-accent-amber-border) !important;
    }

    span[data-testid="stCheckbox"] input:checked + div {
        background-color: var(--lk-accent-amber) !important;
        border-color: var(--lk-accent-amber) !important;
    }

    div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:first-child {
        position: sticky;
        top: calc(var(--lk-top-offset) + 4px);
        max-height: calc(100vh - var(--lk-top-offset) - 16px);
        overflow-y: auto;
        padding-right: 6px;
    }

    div[data-testid="stExpander"] {
        background-color: var(--lk-bg-surface) !important;
        border: 1px solid var(--lk-border-strong) !important;
        border-radius: 16px !important;
        margin-bottom: 16px !important;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.36);
    }

    div[data-testid="stExpander"] summary {
        font-size: 1.06rem !important;
        font-weight: 800 !important;
        letter-spacing: var(--lk-ls-heading) !important;
        line-height: 1.4 !important;
        color: var(--lk-text-primary) !important;
        padding: 12px 16px !important;
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
    }

    div[data-testid="stExpander"] summary p {
        font-size: 1.06rem !important;
        font-weight: 800 !important;
        margin: 0 !important;
    }

    .lk-subsec-title {
        font-size: 0.96rem;
        font-weight: 700;
        color: var(--lk-text-primary);
        letter-spacing: var(--lk-ls-heading);
        line-height: 1.4;
        margin-top: 14px;
        margin-bottom: 10px;
    }

    .lk-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
    }

    .lk-kpi-cell {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-subtle);
        border-radius: 12px;
        padding: 14px 16px;
    }

    .lk-kpi-lbl {
        font-size: 0.78rem;
        font-weight: 600;
        color: var(--lk-text-secondary);
        margin-bottom: 6px;
        line-height: 1.4;
    }

    .lk-kpi-num {
        font-size: 1.26rem;
        font-weight: 800;
        color: var(--lk-text-primary);
        letter-spacing: var(--lk-ls-display);
        line-height: 1.25;
    }

    .lk-pill-buy {
        display: inline-block;
        background: var(--lk-accent-teal-soft);
        color: var(--lk-accent-teal);
        border: 1px solid var(--lk-accent-teal-border);
        border-radius: 7px;
        padding: 2px 9px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 8px;
        line-height: 1.35;
    }

    .lk-pill-sell {
        display: inline-block;
        background: var(--lk-accent-amber-soft);
        color: var(--lk-accent-amber-bright);
        border: 1px solid var(--lk-accent-amber-border);
        border-radius: 7px;
        padding: 2px 9px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 8px;
        line-height: 1.35;
    }

    .lk-line {
        font-size: 0.92rem;
        font-weight: 500;
        color: var(--lk-text-primary);
        margin-bottom: 9px;
        line-height: var(--lk-lh-body);
    }

    .lk-footnote {
        font-size: 0.78rem;
        color: var(--lk-text-secondary);
        margin-top: 10px;
        line-height: 1.55;
    }

    .lk-diag-note {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-subtle);
        border-left: 4px solid var(--lk-accent-amber);
        border-radius: 10px;
        padding: 14px 16px;
        font-size: 0.9rem;
        line-height: var(--lk-lh-body);
        color: var(--lk-text-primary);
        margin-top: 14px;
    }

    .lk-full-strat-name {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-strong);
        border-radius: 10px;
        padding: 9px 12px;
        margin-top: 10px;
        font-size: 0.82rem;
        font-weight: 600;
        line-height: 1.55;
        color: var(--lk-text-primary);
        word-break: break-all;
    }

    .lk-detail-banner {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-accent-amber-border);
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 14px;
        font-size: 0.92rem;
        font-weight: 700;
        color: var(--lk-accent-amber-bright);
    }

    .lk-pos { color: var(--lk-accent-teal) !important; }
    .lk-neg { color: var(--lk-accent-red) !important; }
    .lk-gold { color: var(--lk-accent-amber-bright) !important; }
=======
st.set_page_config(page_title="LK STOCK ANALYSIS", layout="wide")

STRATEGY_FILE_PATH = Path(__file__).resolve().parent / "lk_saved_strategies.json"

DEFAULT_BUY_AMT_KRW = 10_000_000.0

st.markdown(
    """
    <style>
    .lk-summary-card {
        background: linear-gradient(155deg, #141a23 0%, #1c2430 100%);
        border: 1px solid #3b4656;
        border-radius: 12px;
        padding: 14px 16px;
        margin-top: 8px;
        margin-bottom: 12px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
    }
    .lk-card-header {
        font-size: 1.02rem;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 10px;
        padding-bottom: 7px;
        border-bottom: 1px solid #303b4a;
        letter-spacing: -0.01em;
    }
    .lk-meta-row {
        font-size: 0.84rem;
        line-height: 1.5;
        color: #d6dde6;
        margin-bottom: 6px;
    }
    .lk-badge-buy {
        display: inline-block;
        background: rgba(56, 139, 253, 0.22);
        color: #8cc2ff;
        border: 1px solid rgba(56, 139, 253, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-badge-sell1 {
        display: inline-block;
        background: rgba(210, 153, 34, 0.22);
        color: #f0c452;
        border: 1px solid rgba(210, 153, 34, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-badge-sell2 {
        display: inline-block;
        background: rgba(163, 113, 247, 0.22);
        color: #ddb8ff;
        border: 1px solid rgba(163, 113, 247, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-kpi-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px;
        margin-top: 11px;
    }
    .lk-kpi-box {
        background: #0c1016;
        border: 1px solid #2d3748;
        border-radius: 9px;
        padding: 9px 11px;
    }
    .lk-kpi-label {
        font-size: 0.74rem;
        color: #9ba7b4;
        margin-bottom: 3px;
        font-weight: 600;
    }
    .lk-kpi-val {
        font-size: 1.05rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.3;
    }
    .lk-kpi-sub {
        font-size: 0.76rem;
        font-weight: 700;
        margin-top: 2px;
    }
    .lk-ma-mini-list {
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid #283241;
    }
    .lk-ma-mini-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.80rem;
        padding: 4px 0;
        border-bottom: 1px dashed #222b38;
    }
    .lk-ma-mini-row:last-child {
        border-bottom: none;
    }
    .lk-pos { color: #4ade80 !important; }
    .lk-neg { color: #f87171 !important; }
    .lk-gold { color: #facc15 !important; }
    .lk-side-panel {
        background: #11161d;
        border: 1px solid #2a313c;
        border-radius: 12px;
        padding: 14px 14px 16px 14px;
        margin-bottom: 12px;
    }
    .lk-side-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #f0f6fc;
        margin-bottom: 10px;
        padding-bottom: 6px;
        border-bottom: 1px solid #262c36;
    }
    .lk-inline-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #f0f6fc;
        margin: 0;
        padding-top: 2px;
    }
    .lk-ma-card {
        background: #131922;
        border: 1px solid #2c3645;
        border-radius: 10px;
        padding: 11px 12px;
    }
    .lk-ma-card-title {
        font-size: 0.80rem;
        color: #9ba7b4;
        font-weight: 700;
        margin-bottom: 4px;
    }
    .lk-ma-card-val {
        font-size: 1.05rem;
        font-weight: 800;
        color: #f8fafc;
        margin-bottom: 2px;
    }
    .lk-ma-card-sub {
        font-size: 0.82rem;
        font-weight: 700;
    }
    div[data-testid="stRadio"] > div {
        padding-top: 2px;
    }
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
    </style>
    """,
    unsafe_allow_html=True,
)

<<<<<<< HEAD
NAV_TABS = ["지수분석", "주도주분석", "백테스트", "자산배분"]
qp_tab = st.query_params.get("tab", "백테스트")
if qp_tab not in NAV_TABS:
    qp_tab = "백테스트"
st.session_state["lk_active_tab"] = qp_tab
active_tab = st.session_state["lk_active_tab"]

links_html = "".join(
    f'<a class="lk-nav-link lk-subnav-item {"active" if t_name == active_tab else ""}" href="?tab={t_name}" target="_self">{t_name}</a>'
    for t_name in NAV_TABS
)

st.markdown(
    f'<div class="lk-top-header"><div><span class="lk-brand-title">LK STOCK ANALYSIS</span><span class="lk-brand-badge">{active_tab}</span></div></div>'
    f'<div class="lk-subnav-bar">{links_html}</div>',
    unsafe_allow_html=True,
)


# ==========================================================
# [0-1. 내장 백엔드 / 데이터 조회 / 백테스트 엔진]
# ==========================================================
DEFAULT_BUY_AMT_KRW = 10_000_000.0
STRATEGIES_FILE = "lk_saved_strategies.json"

DEFAULT_STOCK_UNIVERSE: list[tuple[str, str, str]] = [
    ("005930", "삼성전자", "KOSPI"),
    ("000660", "SK하이닉스", "KOSPI"),
    ("000990", "DB하이텍", "KOSPI"),
    ("042700", "한미반도체", "KOSPI"),
    ("489790", "한화비전", "KOSPI"),
    ("009150", "삼성전기", "KOSPI"),
    ("095340", "ISC", "KOSDAQ"),
    ("058470", "리노공업", "KOSDAQ"),
    ("090460", "이수페타시스", "KOSPI"),
    ("036930", "원익IPS", "KOSDAQ"),
    ("036920", "주성엔지니어링", "KOSDAQ"),
    ("0126Z0", "삼성에피스홀딩스", "KOSPI"),
    ("207940", "삼성바이오로직스", "KOSPI"),
    ("068270", "셀트리온", "KOSPI"),
    ("196170", "알테오젠", "KOSDAQ"),
    ("000170", "삼천당제약", "KOSPI"),
    ("326030", "SK바이오팜", "KOSPI"),
    ("000100", "유한양행", "KOSPI"),
    ("298380", "에이비엘바이오", "KOSDAQ"),
    ("058650", "펩트론", "KOSDAQ"),
    ("141080", "리가켐바이오", "KOSDAQ"),
    ("347850", "디앤디파마텍", "KOSDAQ"),
    ("950160", "코오롱티슈진", "KOSDAQ"),
    ("302440", "SK바이오사이언스", "KOSPI"),
    ("000230", "일동제약", "KOSPI"),
    ("015760", "한국전력", "KOSPI"),
    ("034020", "두산에너빌리티", "KOSPI"),
    ("052690", "한전기술", "KOSPI"),
    ("336260", "두산퓨얼셀", "KOSPI"),
    ("456040", "OCI홀딩스", "KOSPI"),
    ("009830", "한화솔루션", "KOSPI"),
    ("245620", "HD현대에너지솔루션", "KOSPI"),
    ("267260", "HD현대일렉트릭", "KOSPI"),
    ("298040", "효성중공업", "KOSPI"),
    ("010120", "LS ELECTRIC", "KOSPI"),
    ("001440", "대한전선", "KOSPI"),
    ("062040", "산일전기", "KOSPI"),
    ("115820", "일진전기", "KOSPI"),
    ("373220", "LG에너지솔루션", "KOSPI"),
    ("051910", "LG화학", "KOSPI"),
    ("096770", "SK이노베이션", "KOSPI"),
    ("005490", "POSCO홀딩스", "KOSPI"),
    ("003670", "포스코퓨처엠", "KOSPI"),
    ("247540", "에코프로", "KOSDAQ"),
    ("086520", "에코프로비엠", "KOSDAQ"),
    ("457190", "에코프로머티", "KOSPI"),
    ("006400", "삼성SDI", "KOSPI"),
    ("010130", "고려아연", "KOSPI"),
    ("066970", "엘앤에프", "KOSPI"),
    ("028050", "삼성E&A", "KOSPI"),
    ("047050", "포스코인터내셔널", "KOSPI"),
    ("000720", "현대건설", "KOSPI"),
    ("028260", "삼성물산", "KOSPI"),
    ("047040", "대우건설", "KOSPI"),
    ("277810", "레인보우로보틱스", "KOSDAQ"),
    ("066570", "LG전자", "KOSPI"),
    ("208340", "LG씨엔에스", "KOSPI"),
    ("454910", "두산로보틱스", "KOSPI"),
    ("076110", "로보티즈", "KOSDAQ"),
    ("466100", "클로봇", "KOSDAQ"),
    ("022100", "포스코DX", "KOSPI"),
    ("005380", "현대차", "KOSPI"),
    ("307950", "현대오토에버", "KOSPI"),
    ("012800", "현대무벡스", "KOSDAQ"),
    ("090430", "아모레퍼시픽", "KOSPI"),
    ("278470", "에이피알", "KOSPI"),
    ("214450", "파마리서치", "KOSDAQ"),
    ("010140", "삼성중공업", "KOSPI"),
    ("042660", "한화오션", "KOSPI"),
    ("329180", "HD현대중공업", "KOSPI"),
    ("009540", "HD한국조선해양", "KOSPI"),
    ("082740", "한화엔진", "KOSPI"),
    ("071970", "HD현대마린엔진", "KOSPI"),
    ("443060", "HD현대마린솔루션", "KOSPI"),
    ("012450", "한화에어로스페이스", "KOSPI"),
    ("272210", "한화시스템", "KOSPI"),
    ("064350", "현대로템", "KOSPI"),
    ("079550", "LIG넥스원", "KOSPI"),
    ("047810", "한국항공우주", "KOSPI"),
    ("035420", "NAVER", "KOSPI"),
    ("035720", "카카오", "KOSPI"),
    ("003230", "삼양식품", "KOSPI"),
    ("402340", "SK스퀘어", "KOSPI"),
    ("267250", "HD현대", "KOSPI"),
    ("000150", "두산", "KOSPI"),
    ("000880", "한화", "KOSPI"),
    ("003550", "LG", "KOSPI"),
    ("000810", "삼성화재", "KOSPI"),
    ("005830", "DB손해보험", "KOSPI"),
    ("105560", "KB금융", "KOSPI"),
    ("024110", "기업은행", "KOSPI"),
    ("316140", "우리금융지주", "KOSPI"),
    ("086790", "하나금융지주", "KOSPI"),
    ("055550", "신한지주", "KOSPI"),
]

SECTOR_MAP: dict[str, str] = {
    # 반도체
    "005930": "반도체",
    "000660": "반도체",
    "000990": "반도체",
    "042700": "반도체",
    "489790": "반도체",
    "009150": "반도체",
    "095340": "반도체",
    "058470": "반도체",
    "090460": "반도체",
    "036930": "반도체",
    "036920": "반도체",
    # 바이오·제약
    "0126Z0": "바이오·제약",
    "207940": "바이오·제약",
    "068270": "바이오·제약",
    "196170": "바이오·제약",
    "000170": "바이오·제약",
    "326030": "바이오·제약",
    "000100": "바이오·제약",
    "298380": "바이오·제약",
    "058650": "바이오·제약",
    "141080": "바이오·제약",
    "347850": "바이오·제약",
    "950160": "바이오·제약",
    "302440": "바이오·제약",
    "000230": "바이오·제약",
    # 원전·전력·에너지
    "015760": "원전·전력·에너지",
    "034020": "원전·전력·에너지",
    "052690": "원전·전력·에너지",
    "336260": "원전·전력·에너지",
    "456040": "원전·전력·에너지",
    "009830": "원전·전력·에너지",
    "245620": "원전·전력·에너지",
    "267260": "원전·전력·에너지",
    "298040": "원전·전력·에너지",
    "010120": "원전·전력·에너지",
    "001440": "원전·전력·에너지",
    "062040": "원전·전력·에너지",
    "115820": "원전·전력·에너지",
    # 2차전지·소재
    "373220": "2차전지·소재",
    "051910": "2차전지·소재",
    "096770": "2차전지·소재",
    "005490": "2차전지·소재",
    "003670": "2차전지·소재",
    "247540": "2차전지·소재",
    "086520": "2차전지·소재",
    "457190": "2차전지·소재",
    "006400": "2차전지·소재",
    "010130": "2차전지·소재",
    "066970": "2차전지·소재",
    # 건설·로봇·모빌리티·기타
    "028050": "건설·로봇·모빌리티·기타",
    "047050": "건설·로봇·모빌리티·기타",
    "000720": "건설·로봇·모빌리티·기타",
    "028260": "건설·로봇·모빌리티·기타",
    "047040": "건설·로봇·모빌리티·기타",
    "277810": "건설·로봇·모빌리티·기타",
    "066570": "건설·로봇·모빌리티·기타",
    "208340": "건설·로봇·모빌리티·기타",
    "454910": "건설·로봇·모빌리티·기타",
    "076110": "건설·로봇·모빌리티·기타",
    "466100": "건설·로봇·모빌리티·기타",
    "022100": "건설·로봇·모빌리티·기타",
    "005380": "건설·로봇·모빌리티·기타",
    "307950": "건설·로봇·모빌리티·기타",
    "012800": "건설·로봇·모빌리티·기타",
    "090430": "건설·로봇·모빌리티·기타",
    "278470": "건설·로봇·모빌리티·기타",
    "214450": "건설·로봇·모빌리티·기타",
    # 조선·방산
    "010140": "조선·방산",
    "042660": "조선·방산",
    "329180": "조선·방산",
    "009540": "조선·방산",
    "082740": "조선·방산",
    "071970": "조선·방산",
    "443060": "조선·방산",
    "012450": "조선·방산",
    "272210": "조선·방산",
    "064350": "조선·방산",
    "079550": "조선·방산",
    "047810": "조선·방산",
    # 플랫폼·식품·지주·금융
    "035420": "플랫폼·식품·지주·금융",
    "035720": "플랫폼·식품·지주·금융",
    "003230": "플랫폼·식품·지주·금융",
    "402340": "플랫폼·식품·지주·금융",
    "267250": "플랫폼·식품·지주·금융",
    "000150": "플랫폼·식품·지주·금융",
    "000880": "플랫폼·식품·지주·금융",
    "003550": "플랫폼·식품·지주·금융",
    "000810": "플랫폼·식품·지주·금융",
    "005830": "플랫폼·식품·지주·금융",
    "105560": "플랫폼·식품·지주·금융",
    "024110": "플랫폼·식품·지주·금융",
    "316140": "플랫폼·식품·지주·금융",
    "086790": "플랫폼·식품·지주·금융",
    "055550": "플랫폼·식품·지주·금융",
}


def get_stock_sector(code: str) -> str:
    return SECTOR_MAP.get(str(code).strip(), "기타")


INDEX_UNIVERSE = [
    {"key": "KOSPI", "label": "코스피", "group": "국내증시", "yf_ticker": "^KS11", "unit": "pt"},
    {"key": "KOSDAQ", "label": "코스닥", "group": "국내증시", "yf_ticker": "^KQ11", "unit": "pt"},
    {"key": "SP500", "label": "S&P 500", "group": "해외증시", "yf_ticker": "^GSPC", "unit": "pt"},
    {"key": "NASDAQ", "label": "나스닥", "group": "해외증시", "yf_ticker": "^IXIC", "unit": "pt"},
    {"key": "USDKRW", "label": "환율(원/달러)", "group": "거시·원자재", "yf_ticker": "USDKRW=X", "unit": "원"},
    {"key": "CRUDE", "label": "원유(WTI)", "group": "거시·원자재", "yf_ticker": "CL=F", "unit": "$"},
    {"key": "GOLD", "label": "금(Gold)", "group": "거시·원자재", "yf_ticker": "GC=F", "unit": "$"},
    {"key": "BTC", "label": "비트코인", "group": "암호화폐", "yf_ticker": "BTC-USD", "unit": "$"},
]

ALLOC_ETF_CATALOG = {
    "주식": [
        ("SPY", "SPY · S&P 500 ETF"),
        ("QQQ", "QQQ · Nasdaq 100 ETF"),
        ("IWM", "IWM · Russell 2000 ETF"),
        ("069500", "069500 · KODEX 200"),
    ],
    "채권": [
        ("IEF", "IEF · 7-10Y Treasury ETF"),
        ("TLT", "TLT · 20Y+ Treasury ETF"),
        ("SHY", "SHY · 1-3Y Treasury ETF"),
        ("BND", "BND · Total Bond ETF"),
    ],
    "대체자산": [
        ("GLD", "GLD · Gold ETF"),
        ("SLV", "SLV · Silver ETF"),
        ("USO", "USO · Crude Oil ETF"),
        ("BTC-USD", "BTC-USD · Bitcoin"),
    ],
}
ALLOC_ETF_INFO = {
    ticker: (label, cat)
    for cat, items in ALLOC_ETF_CATALOG.items()
    for ticker, label in items
}


def _to_yf_symbol(ticker: str) -> str:
    t = str(ticker).strip()
    if not t:
        return "^KS11"
    if t.startswith("^") or t.endswith("=X") or t.endswith("=F") or "-USD" in t or t.endswith(".KS") or t.endswith(".KQ"):
        return t
    if re.fullmatch(r"[0-9A-Za-z]{6}", t):
        mkt = next((m for c, _, m in DEFAULT_STOCK_UNIVERSE if c == t), "KOSPI")
        return f"{t}.KQ" if mkt == "KOSDAQ" else f"{t}.KS"
    return t


def _synthetic_ohlcv(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    s_dt = pd.to_datetime(start_str)
    e_dt = pd.to_datetime(end_str) - timedelta(days=1)
    if e_dt < s_dt:
        e_dt = s_dt + timedelta(days=30)
    idx = pd.bdate_range(s_dt, e_dt)
    if len(idx) == 0:
        idx = pd.date_range(s_dt, periods=60, freq="B")
    seed = sum(ord(ch) for ch in str(ticker)) % 100000
    rng = np.random.default_rng(seed)
    base_px = 70000.0 if re.fullmatch(r"[0-9A-Za-z]{6}", str(ticker)) else 250.0
    rets = rng.normal(0.0005, 0.018, size=len(idx))
    close = base_px * np.cumprod(1.0 + rets)
    open_p = np.roll(close, 1)
    open_p[0] = base_px
    high = np.maximum(open_p, close) * (1.0 + rng.uniform(0.001, 0.015, size=len(idx)))
    low = np.minimum(open_p, close) * (1.0 - rng.uniform(0.001, 0.015, size=len(idx)))
    vol = rng.integers(500_000, 15_000_000, size=len(idx))
    return pd.DataFrame(
        {"open": open_p, "high": high, "low": low, "close": close, "volume": vol},
        index=idx,
    )


def builtin_fetch_ohlcv(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    if _ext_backend is not None and callable(getattr(_ext_backend, "fetch_ohlcv", None)):
        try:
            df_ext = _ext_backend.fetch_ohlcv(ticker, start_str, end_str)
            if df_ext is not None and not df_ext.empty:
                work = df_ext.copy()
                work.columns = [str(c).lower() for c in work.columns]
                if "close" in work.columns:
                    work.index = pd.to_datetime(work.index)
                    return work.sort_index()
        except Exception:
            pass

    if yf is not None:
        try:
            sym = _to_yf_symbol(ticker)
            df_y = yf.download(sym, start=start_str, end=end_str, progress=False, auto_adjust=True)
            if df_y is not None and not df_y.empty:
                if isinstance(df_y.columns, pd.MultiIndex):
                    df_y.columns = [str(c[0]).lower() for c in df_y.columns]
                else:
                    df_y.columns = [str(c).lower() for c in df_y.columns]
                if "close" in df_y.columns:
                    df_y.index = pd.to_datetime(df_y.index)
                    return df_y[["open", "high", "low", "close", "volume"]].dropna().sort_index()
        except Exception:
            pass

    return _synthetic_ohlcv(ticker, start_str, end_str)


def builtin_get_stocks() -> list[tuple[str, str, str]]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "fetch_kospi_kosdaq_5000b_stocks", None)):
        try:
            res = _ext_backend.fetch_kospi_kosdaq_5000b_stocks()
            if res and len(res) > 0:
                return list(res)
        except Exception:
            pass
    return list(DEFAULT_STOCK_UNIVERSE)


def builtin_load_strategies() -> dict[str, Any]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "load_strategies_from_disk", None)):
        try:
            d = _ext_backend.load_strategies_from_disk()
            if isinstance(d, dict) and d:
                return dict(d)
        except Exception:
            pass
    if os.path.exists(STRATEGIES_FILE):
        try:
            with open(STRATEGIES_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
    return {}


def builtin_save_strategies(data: dict[str, Any]) -> None:
    if _ext_backend is not None and callable(getattr(_ext_backend, "save_strategies_to_disk", None)):
        try:
            _ext_backend.save_strategies_to_disk(data)
        except Exception:
            pass
    try:
        with open(STRATEGIES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
=======
# 최상단 타이틀
st.title("LK STOCK ANALYSIS")

MIN_CAP_KRW = 500_000_000_000  # 시가총액 5,000억 원
LEADER_MIN_TURNOVER_KRW = 100_000_000_000
LEADER_MIN_CHG_PCT = 5.0

SECTOR_KEYWORDS: dict[str, list[str]] = {
    "로봇": ["로봇", "로보틱스", "레인보우", "에스피지", "두산로보틱스", "뉴로메카", "티로보틱스", "유일로보틱스", "하이젠", "로보티즈", "클로봇"],
    "보안": ["보안", "시큐어", "안랩", "지니언스", "엑스게이트", "코나아이", "아톤", "한국정보인증", "라온시큐어", "윈스"],
    "2차전지": ["배터리", "전지", "에코프로", "LG에너지솔루션", "삼성SDI", "포스코퓨처엠", "엘앤에프", "대주전자재료", "고려아연", "천보", "POSCO홀딩스", "LG화학", "SK이노베이션"],
    "반도체": ["반도체", "하이닉스", "삼성전자", "한미반도체", "주성엔지니어링", "이수페타시스", "리노공업", "HPSP", "DB하이텍", "테크윙", "원익IPS", "ISC", "삼성전기", "한화비전", "LG전자", "LG씨엔에스", "포스코DX"],
    "AI": ["AI", "인공지능", "삼성SDS", "에스피소프트", "이스트소프트", "폴라리스오피스", "솔트룩스", "플리토", "NAVER", "카카오", "SK스퀘어"],
    "가상화폐": ["가상화폐", "블록체인", "두나무", "위메이드", "갤럭시아머니트리", "한화투자증권", "우리기술투자", "다날"],
    "제약바이오": ["제약", "바이오", "셀트리온", "삼성바이오로직스", "알테오젠", "HLB", "유한양행", "SK바이오팜", "삼천당제약", "에이비엘바이오", "펩트론", "리가켐바이오", "디앤디파마텍", "코오롱티슈진", "SK바이오사이언스", "일동제약", "파마리서치", "에이피알", "아모레퍼시픽"],
    "방산": ["방산", "에어로스페이스", "현대로템", "LIG넥스원", "한화시스템", "풍산", "한국항공우주", "한화에어로스페이스"],
    "에너지전달/생산": ["전력", "일렉트릭", "중공업", "에너빌리티", "비나텍", "LS ELECTRIC", "효성중공업", "HD현대일렉트릭", "두산에너빌리티", "한국전력", "한전기술", "두산퓨얼셀", "OCI홀딩스", "한화솔루션", "HD현대에너지", "대한전선", "산일전기", "일진전기", "HD현대중공업", "HD한국조선해양", "한화엔진", "HD현대마린엔진", "HD현대마린솔루션", "한화오션", "삼성중공업"],
    "금융지주사": ["금융", "KB금융", "신한지주", "하나금융", "우리금융", "삼성생명", "미래에셋증권", "한국금융지주", "기업은행", "삼성화재", "DB손해보험"],
}

FALLBACK_STOCKS = [
    ("005930", "삼성전자", "KOSPI", 100),
    ("000660", "SK하이닉스", "KOSPI", 99),
    ("000990", "DB하이텍", "KOSPI", 98),
    ("042700", "한미반도체", "KOSPI", 97),
    ("489790", "한화비전", "KOSPI", 96),
    ("009150", "삼성전기", "KOSPI", 95),
    ("095340", "ISC", "KOSDAQ", 94),
    ("058470", "리노공업", "KOSDAQ", 93),
    ("007660", "이수페타시스", "KOSPI", 92),
    ("240810", "원익IPS", "KOSDAQ", 91),
    ("036930", "주성엔지니어링", "KOSDAQ", 90),
    ("207940", "삼성바이오로직스", "KOSPI", 89),
    ("068270", "셀트리온", "KOSPI", 88),
    ("196170", "알테오젠", "KOSDAQ", 87),
    ("000250", "삼천당제약", "KOSDAQ", 86),
    ("326030", "SK바이오팜", "KOSPI", 85),
    ("000100", "유한양행", "KOSPI", 84),
    ("298380", "에이비엘바이오", "KOSDAQ", 83),
    ("087010", "펩트론", "KOSDAQ", 82),
    ("141080", "리가켐바이오", "KOSDAQ", 81),
    ("347850", "디앤디파마텍", "KOSDAQ", 80),
    ("950160", "코오롱티슈진", "KOSDAQ", 79),
    ("302440", "SK바이오사이언스", "KOSPI", 78),
    ("249420", "일동제약", "KOSPI", 77),
    ("015760", "한국전력", "KOSPI", 76),
    ("034020", "두산에너빌리티", "KOSPI", 75),
    ("052690", "한전기술", "KOSPI", 74),
    ("336260", "두산퓨얼셀", "KOSPI", 73),
    ("010060", "OCI홀딩스", "KOSPI", 72),
    ("009830", "한화솔루션", "KOSPI", 71),
    ("322000", "HD현대에너지솔루션", "KOSPI", 70),
    ("267260", "HD현대일렉트릭", "KOSPI", 69),
    ("298040", "효성중공업", "KOSPI", 68),
    ("010120", "LS ELECTRIC", "KOSPI", 67),
    ("001440", "대한전선", "KOSPI", 66),
    ("062040", "산일전기", "KOSPI", 65),
    ("103590", "일진전기", "KOSPI", 64),
    ("373220", "LG에너지솔루션", "KOSPI", 63),
    ("051910", "LG화학", "KOSPI", 62),
    ("096770", "SK이노베이션", "KOSPI", 61),
    ("005490", "POSCO홀딩스", "KOSPI", 60),
    ("003670", "포스코퓨처엠", "KOSPI", 59),
    ("086520", "에코프로", "KOSDAQ", 58),
    ("247540", "에코프로비엠", "KOSDAQ", 57),
    ("450080", "에코프로머티", "KOSPI", 56),
    ("006400", "삼성SDI", "KOSPI", 55),
    ("010130", "고려아연", "KOSPI", 54),
    ("066970", "엘앤에프", "KOSPI", 53),
    ("028050", "삼성E&A", "KOSPI", 52),
    ("047050", "포스코인터내셔널", "KOSPI", 51),
    ("000720", "현대건설", "KOSPI", 50),
    ("028260", "삼성물산", "KOSPI", 49),
    ("047040", "대우건설", "KOSPI", 48),
    ("277810", "레인보우로보틱스", "KOSDAQ", 47),
    ("066570", "LG전자", "KOSPI", 46),
    ("064400", "LG씨엔에스", "KOSPI", 45),
    ("454910", "두산로보틱스", "KOSPI", 44),
    ("108490", "로보티즈", "KOSDAQ", 43),
    ("466100", "클로봇", "KOSDAQ", 42),
    ("022100", "포스코DX", "KOSDAQ", 41),
    ("005380", "현대차", "KOSPI", 40),
    ("307950", "현대오토에버", "KOSPI", 39),
    ("319400", "현대무벡스", "KOSDAQ", 38),
    ("090430", "아모레퍼시픽", "KOSPI", 37),
    ("278470", "에이피알", "KOSPI", 36),
    ("214450", "파마리서치", "KOSDAQ", 35),
    ("010140", "삼성중공업", "KOSPI", 34),
    ("042660", "한화오션", "KOSPI", 33),
    ("329180", "HD현대중공업", "KOSPI", 32),
    ("009540", "HD한국조선해양", "KOSPI", 31),
    ("082740", "한화엔진", "KOSPI", 30),
    ("071970", "HD현대마린엔진", "KOSPI", 29),
    ("443060", "HD현대마린솔루션", "KOSPI", 28),
    ("012450", "한화에어로스페이스", "KOSPI", 27),
    ("272210", "한화시스템", "KOSPI", 26),
    ("064350", "현대로템", "KOSPI", 25),
    ("079550", "LIG넥스원", "KOSPI", 24),
    ("047810", "한국항공우주", "KOSPI", 23),
    ("035420", "NAVER", "KOSPI", 22),
    ("035720", "카카오", "KOSPI", 21),
    ("003230", "삼양식품", "KOSPI", 20),
    ("402340", "SK스퀘어", "KOSPI", 19),
    ("267250", "HD현대", "KOSPI", 18),
    ("000150", "두산", "KOSPI", 17),
    ("000880", "한화", "KOSPI", 16),
    ("003550", "LG", "KOSPI", 15),
    ("000810", "삼성화재", "KOSPI", 14),
    ("005830", "DB손해보험", "KOSPI", 13),
    ("105560", "KB금융", "KOSPI", 12),
    ("024110", "기업은행", "KOSPI", 11),
    ("316140", "우리금융지주", "KOSPI", 10),
    ("086790", "하나금융지주", "KOSPI", 9),
    ("055550", "신한지주", "KOSPI", 8),
]


def load_strategies_from_disk() -> dict[str, dict]:
    if not STRATEGY_FILE_PATH.exists():
        return {}
    try:
        raw = json.loads(STRATEGY_FILE_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_strategies_to_disk(strategies: dict[str, dict]) -> None:
    try:
        STRATEGY_FILE_PATH.write_text(json.dumps(strategies, ensure_ascii=False, indent=2), encoding="utf-8")
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
    except Exception:
        pass


<<<<<<< HEAD
def compute_kc_series(df: pd.DataFrame, ema_p: int = 20, atr_p: int = 20, mult: float = 2.5) -> tuple[pd.Series, pd.Series, pd.Series]:
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    mid = close.ewm(span=max(1, int(ema_p)), adjust=False).mean()
    prev_c = close.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev_c).abs(), (low - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.rolling(max(1, int(atr_p)), min_periods=1).mean()
    upper = mid + float(mult) * atr
    lower = mid - float(mult) * atr
    return lower, mid, upper


def compute_env_series(df: pd.DataFrame, period: int = 20, pct: float = 30.0) -> tuple[pd.Series, pd.Series, pd.Series]:
    close = df["close"].astype(float)
    mid = close.rolling(max(1, int(period)), min_periods=1).mean()
    ratio = float(pct) / 100.0
    lower = mid * (1.0 - ratio)
    upper = mid * (1.0 + ratio)
    return lower, mid, upper


def compute_cci_series(df: pd.DataFrame, period: int = 20) -> pd.Series:
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    tp = (high + low + close) / 3.0
    p = max(1, int(period))
    sma_tp = tp.rolling(p, min_periods=1).mean()
    mad = tp.rolling(p, min_periods=1).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True).replace(0, np.nan)
    return ((tp - sma_tp) / (0.015 * mad)).fillna(0.0)


def _apply_timing_shift(raw_sig: pd.Series, df: pd.DataFrame, timing: str) -> tuple[pd.Series, pd.Series]:
    close = df["close"].astype(float)
    open_p = df["open"].astype(float) if "open" in df.columns else close
    s_bool = raw_sig.fillna(False).astype(bool)
    if timing == "터치 다음날 시가":
        return s_bool.shift(1, fill_value=False), open_p
    if timing == "터치 다음날 종가":
        return s_bool.shift(1, fill_value=False), close
    return s_bool, close


def builtin_combine_rules(df: pd.DataFrame, rules: list[dict]) -> tuple[pd.Series, pd.Series, str]:
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close

    if not rules:
        return pd.Series(False, index=df.index), close.copy(), "미설정"

    combined_sig = pd.Series(False, index=df.index)
    exec_px = close.copy()
    expr_parts: list[str] = []

    for idx_r, r in enumerate(rules):
        ind = r.get("indicator", "켈트너채널")
        line_c = r.get("line_choice", "하단선")
        act_t = r.get("action_type", "터치")
        timing = r.get("timing", "터치 당일 종가")
        op = r.get("op", "AND")

        if ind == "켈트너채널":
            lb, mb, ub = compute_kc_series(df, int(r.get("kc_ema", 20)), int(r.get("kc_atr", 20)), float(r.get("kc_mult", 2.5)))
            target_line = lb if line_c == "하단선" else (ub if line_c == "상단선" else mb)
            desc = f"KC[{line_c}]({int(r.get('kc_ema', 20))}/{int(r.get('kc_atr', 20))}/x{float(r.get('kc_mult', 2.5)):g}) {act_t}→{timing}"
        elif ind == "엔벨로프":
            lb, mb, ub = compute_env_series(df, int(r.get("env_period", 20)), float(r.get("env_pct", 30.0)))
            target_line = lb if line_c == "하단선" else (ub if line_c == "상단선" else mb)
            desc = f"ENV[{line_c}]({int(r.get('env_period', 20))}일/{float(r.get('env_pct', 30.0)):g}%) {act_t}→{timing}"
        else:
            cci_s = compute_cci_series(df, int(r.get("cci_period", 20)))
            thr = float(r.get("cci_threshold", -200.0))
            c_dir = r.get("cci_dir", "이하")
            raw_c = (cci_s <= thr) if c_dir == "이하" else (cci_s >= thr)
            s_shifted, px_shifted = _apply_timing_shift(raw_c, df, timing)
            combined_sig = s_shifted if idx_r == 0 else ((combined_sig | s_shifted) if op == "OR" else (combined_sig & s_shifted))
            exec_px = np.where(s_shifted, px_shifted, exec_px)
            exec_px = pd.Series(exec_px, index=df.index)
            desc = f"CCI({int(r.get('cci_period', 20))}일 {thr:g} {c_dir})→{timing}"
            expr_parts.append(desc if idx_r == 0 else f"{op} {desc}")
            continue

        if line_c == "하단선":
            raw_s = (low <= target_line) if act_t == "터치" else (close < target_line)
        elif line_c == "상단선":
            raw_s = (high >= target_line) if act_t == "터치" else (close > target_line)
        else:
            prev_c = close.shift(1).fillna(close)
            raw_s = ((low <= target_line) & (high >= target_line)) if act_t == "터치" else (((prev_c < target_line) & (close >= target_line)) | ((prev_c > target_line) & (close <= target_line)))

        s_shifted, px_shifted = _apply_timing_shift(raw_s, df, timing)
        combined_sig = s_shifted if idx_r == 0 else ((combined_sig | s_shifted) if op == "OR" else (combined_sig & s_shifted))
        exec_px = np.where(s_shifted, px_shifted, exec_px)
        exec_px = pd.Series(exec_px, index=df.index)
        expr_parts.append(desc if idx_r == 0 else f"{op} {desc}")

    return combined_sig.fillna(False).astype(bool), exec_px.astype(float), " ".join(expr_parts)


def builtin_run_backtest_multi(
    df: pd.DataFrame,
    buy_stages: list[dict],
    sell_stages: list[dict],
    tp_pct: float = 5.2,
    use_tp: bool = True,
    sl_pct: float = 10.0,
    use_sl: bool = True,
    max_hold_days: int = 10,
    use_max_hold: bool = True,
    fee_pct: float = 0.20,
) -> pd.DataFrame:
    if df is None or df.empty or not buy_stages:
        return pd.DataFrame()

    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    idx_list = list(df.index)
    n_rows = len(idx_list)

    st1 = buy_stages[0]
    sig1 = pd.Series(st1.get("signal", False), index=df.index).fillna(False).to_numpy(dtype=bool)
    px1_arr = pd.Series(st1.get("exec_price", close), index=df.index).fillna(close).to_numpy(dtype=float)
    amt1 = float(st1.get("amount_krw", DEFAULT_BUY_AMT_KRW))

    extra_stages = buy_stages[1:]
    trades: list[dict] = []

    in_pos = False
    entry_i = 0
    entry_px = 0.0
    total_amt = 0.0
    total_shares = 0.0
    next_extra_idx = 0

    for i in range(n_rows):
        dt_now = pd.to_datetime(idx_list[i])
        c_now = float(close.iloc[i])
        h_now = float(high.iloc[i])
        l_now = float(low.iloc[i])

        if not in_pos:
            if sig1[i] and px1_arr[i] > 0 and amt1 > 0:
                in_pos = True
                entry_i = i
                entry_px = float(px1_arr[i])
                total_amt = amt1
                total_shares = amt1 / entry_px
                next_extra_idx = 0
            continue

        if next_extra_idx < len(extra_stages):
            ex_st = extra_stages[next_extra_idx]
            ex_amt = float(ex_st.get("amount_krw", DEFAULT_BUY_AMT_KRW))
            if ex_st.get("mode") == "1차 평단가 대비 하락률(%)":
                drop_p = float(ex_st.get("drop_pct", 5.0))
                trig_px = entry_px * (1.0 - drop_p / 100.0)
                if l_now <= trig_px and trig_px > 0 and ex_amt > 0:
                    add_px = min(trig_px, c_now) if c_now > 0 else trig_px
                    add_sh = ex_amt / add_px
                    total_amt += ex_amt
                    total_shares += add_sh
                    entry_px = total_amt / total_shares
                    next_extra_idx += 1
            else:
                ex_sig = pd.Series(ex_st.get("signal", False), index=df.index).fillna(False).to_numpy(dtype=bool)
                ex_px_s = pd.Series(ex_st.get("exec_price", close), index=df.index).fillna(close).to_numpy(dtype=float)
                if ex_sig[i] and ex_px_s[i] > 0 and ex_amt > 0:
                    add_px = float(ex_px_s[i])
                    add_sh = ex_amt / add_px
                    total_amt += ex_amt
                    total_shares += add_sh
                    entry_px = total_amt / total_shares
                    next_extra_idx += 1

        hold_d = max(1, i - entry_i)
        tp_target_px = entry_px * (1.0 + float(tp_pct) / 100.0) if use_tp else None
        sl_target_px = entry_px * (1.0 - float(sl_pct) / 100.0) if use_sl else None

        exit_px = None
        exit_reason = None
        verdict = None

        if tp_target_px is not None and h_now >= tp_target_px:
            exit_px = tp_target_px
            exit_reason = "익절"
            verdict = "익절"
        elif sl_target_px is not None and l_now <= sl_target_px:
            exit_px = sl_target_px
            exit_reason = "손절"
            verdict = "손절"
        elif use_max_hold and hold_d >= int(max_hold_days):
            exit_px = c_now
            exit_reason = "만기청산"
            net_r = ((exit_px / entry_px) - 1.0) * 100.0 - float(fee_pct)
            verdict = "익절" if net_r >= 0 else "손절"
        elif i == n_rows - 1:
            exit_px = c_now
            exit_reason = "기간종료"
            net_r = ((exit_px / entry_px) - 1.0) * 100.0 - float(fee_pct)
            verdict = "익절" if net_r >= 0 else "손절"

        if exit_px is not None and entry_px > 0:
            raw_ret = ((exit_px / entry_px) - 1.0) * 100.0 - float(fee_pct)
            trades.append(
                {
                    "진입일": pd.to_datetime(idx_list[entry_i]).strftime("%Y-%m-%d"),
                    "청산일": dt_now.strftime("%Y-%m-%d"),
                    "차수": f"{1 + next_extra_idx}차",
                    "비중(%)": 100.0,
                    "투자금액(원)": round(total_amt, 0),
                    "평균진입가": round(entry_px, 2),
                    "청산가": round(exit_px, 2),
                    "보유기간(일)": int(hold_d),
                    "청산사유": exit_reason,
                    "판정": verdict,
                    "손익률(%)": round(float(raw_ret), 2),
                }
            )
            in_pos = False
            entry_i = 0
            entry_px = 0.0
            total_amt = 0.0
            total_shares = 0.0
            next_extra_idx = 0

    return pd.DataFrame(trades)


def builtin_calc_trade_metrics(trades_df: pd.DataFrame) -> dict[str, Any]:
    if trades_df is None or trades_df.empty or "손익률(%)" not in trades_df.columns:
        return {
            "total_trades": 0,
            "tp_count": 0,
            "sl_count": 0,
            "win_count": 0,
            "loss_count": 0,
            "win_rate": 0.0,
            "cum_ret": 0.0,
            "mdd": 0.0,
            "payoff_ratio": 0.0,
            "avg_hold": 0.0,
        }

    pnl = pd.to_numeric(trades_df["손익률(%)"], errors="coerce").dropna().to_numpy(dtype=float)
    total_trades = int(len(pnl))
    if total_trades == 0:
        return {
            "total_trades": 0,
            "tp_count": 0,
            "sl_count": 0,
            "win_count": 0,
            "loss_count": 0,
            "win_rate": 0.0,
            "cum_ret": 0.0,
            "mdd": 0.0,
            "payoff_ratio": 0.0,
            "avg_hold": 0.0,
        }

    if "판정" in trades_df.columns:
        verdicts = trades_df["판정"].astype(str).tolist()
        tp_count = sum(1 for v, r in zip(verdicts, pnl) if v == "익절" or (v != "손절" and r > 0))
        sl_count = sum(1 for v, r in zip(verdicts, pnl) if v == "손절" or (v != "익절" and r <= 0))
    else:
        tp_count = int(np.sum(pnl > 0))
        sl_count = int(np.sum(pnl <= 0))

    win_rate = float((tp_count / total_trades) * 100.0)
    eq = np.cumprod(1.0 + pnl / 100.0)
    cum_ret = float((eq[-1] - 1.0) * 100.0)
    peak = np.maximum.accumulate(eq)
    dd = ((eq / peak) - 1.0) * 100.0
    mdd = float(np.min(dd)) if len(dd) > 0 else 0.0

    wins = pnl[pnl > 0]
    losses = np.abs(pnl[pnl < 0])
    avg_win = float(np.mean(wins)) if len(wins) > 0 else 0.0
    avg_loss = float(np.mean(losses)) if len(losses) > 0 else 0.0
    payoff_ratio = float(avg_win / avg_loss) if avg_loss > 0 else (float(avg_win) if avg_win > 0 else 0.0)

    avg_hold = (
        float(pd.to_numeric(trades_df["보유기간(일)"], errors="coerce").dropna().mean())
        if "보유기간(일)" in trades_df.columns and not trades_df["보유기간(일)"].dropna().empty
        else 0.0
    )

    return {
        "total_trades": total_trades,
        "tp_count": int(tp_count),
        "sl_count": int(sl_count),
        "win_count": int(tp_count),
        "loss_count": int(sl_count),
        "win_rate": round(win_rate, 1),
        "cum_ret": round(cum_ret, 2),
        "mdd": round(mdd, 2),
        "payoff_ratio": round(payoff_ratio, 2),
        "avg_hold": round(avg_hold, 1),
    }


@st.cache_data(ttl=86400)
def get_stocks_cached() -> list[tuple[str, str, str]]:
    return builtin_get_stocks()


@st.cache_data(ttl=3600)
def load_ohlcv_cached(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    return builtin_fetch_ohlcv(ticker, start_str, end_str)


# ==========================================================
# [0-2. 테이블 스타일·유효성 분석·다종목 비교 헬퍼]
# ==========================================================
def enrich_trades_with_holding_extremes(trades_df: pd.DataFrame, price_df: pd.DataFrame) -> pd.DataFrame:
    if trades_df is None or trades_df.empty or price_df is None or price_df.empty:
        return pd.DataFrame() if trades_df is None else trades_df.copy()

    out = trades_df.copy()
    entry_col = next((c for c in ["진입일", "매수일", "시작일"] if c in out.columns), None)
    exit_col = next((c for c in ["청산일", "매도일", "종료일"] if c in out.columns), None)
    entry_px_col = next((c for c in ["평균진입가", "진입가", "매수가"] if c in out.columns), None)
    exit_px_col = next((c for c in ["청산가", "매도가"] if c in out.columns), None)

    if not entry_col or not exit_col:
        return out

    p_view = price_df.copy()
    p_view.index = pd.to_datetime(p_view.index).normalize()
    p_view = p_view[~p_view.index.duplicated(keep="last")].sort_index()
    high_s = p_view["high"] if "high" in p_view.columns else p_view["close"]
    low_s = p_view["low"] if "low" in p_view.columns else p_view["close"]

    period_highs: list[float] = []
    period_lows: list[float] = []
    max_up_pcts: list[float] = []
    max_dn_pcts: list[float] = []

    for _, row in out.iterrows():
        edt = pd.to_datetime(row[entry_col], errors="coerce")
        xdt = pd.to_datetime(row[exit_col], errors="coerce")
        if pd.isna(edt) or pd.isna(xdt):
            period_highs.append(np.nan)
            period_lows.append(np.nan)
            max_up_pcts.append(np.nan)
            max_dn_pcts.append(np.nan)
            continue

        e_norm = edt.normalize()
        x_norm = xdt.normalize()
        if x_norm < e_norm:
            e_norm, x_norm = x_norm, e_norm

        seg_h = high_s.loc[e_norm:x_norm]
        seg_l = low_s.loc[e_norm:x_norm]

        ref_px = np.nan
        if entry_px_col and pd.notna(row.get(entry_px_col)):
            try:
                ref_px = float(row[entry_px_col])
            except Exception:
                ref_px = np.nan

        if (np.isnan(ref_px) or ref_px <= 0) and not p_view.empty:
            pos_arr = p_view.index.get_indexer([e_norm], method="nearest")
            if len(pos_arr) > 0 and pos_arr[0] >= 0:
                ref_px = float(p_view["close"].iloc[pos_arr[0]])

        if not seg_h.empty and not seg_l.empty:
            h_val = float(seg_h.max())
            l_val = float(seg_l.min())
        elif exit_px_col and pd.notna(row.get(exit_px_col)):
            base_v = ref_px if ref_px > 0 else float(row[exit_px_col])
            h_val = max(base_v, float(row[exit_px_col]))
            l_val = min(base_v, float(row[exit_px_col]))
        else:
            h_val = np.nan
            l_val = np.nan

        period_highs.append(h_val)
        period_lows.append(l_val)
        if ref_px and ref_px > 0 and pd.notna(h_val) and pd.notna(l_val):
            max_up_pcts.append(((h_val - ref_px) / ref_px) * 100.0)
            max_dn_pcts.append(((l_val - ref_px) / ref_px) * 100.0)
        else:
            max_up_pcts.append(np.nan)
            max_dn_pcts.append(np.nan)

    out["구간최고가"] = period_highs
    out["구간최저가"] = period_lows
    out["최고상승률(%)"] = max_up_pcts
    out["최대낙폭(%)"] = max_dn_pcts
    return out


def _sim_tp_metrics(up_vals: np.ndarray, pnl_vals: np.ndarray, cand_tp: float, fee_pct: float) -> dict:
    n_trades = min(len(up_vals), len(pnl_vals))
    if n_trades == 0:
        return {"cum_pct": 0.0, "hit_cnt": 0, "total_cnt": 0, "win_rate": 0.0}
    sim_rets: list[float] = []
    hit_cnt = 0
    for idx_t in range(n_trades):
        max_up = float(up_vals[idx_t])
        actual_pnl = float(pnl_vals[idx_t])
        if max_up >= cand_tp:
            hit_cnt += 1
            sim_rets.append(cand_tp - float(fee_pct))
        else:
            sim_rets.append(actual_pnl)
    arr = np.array(sim_rets, dtype=float)
    cum_comp_pct = float((np.prod(1.0 + arr / 100.0) - 1.0) * 100.0)
    hit_win_rate = float((hit_cnt / n_trades) * 100.0)
    return {
        "cum_pct": round(cum_comp_pct, 2),
        "hit_cnt": hit_cnt,
        "total_cnt": n_trades,
        "win_rate": round(hit_win_rate, 1),
    }


def analyze_strategy_validity(enriched_trades: pd.DataFrame, current_tp_pct: float, fee_pct: float) -> dict:
    if enriched_trades.empty or "최고상승률(%)" not in enriched_trades.columns:
        return {}
    up_series = pd.to_numeric(enriched_trades["최고상승률(%)"], errors="coerce").dropna()
    dn_series = pd.to_numeric(enriched_trades["최대낙폭(%)"], errors="coerce").dropna()
    pnl_series = pd.to_numeric(enriched_trades["손익률(%)"], errors="coerce").dropna()
    n_pairs = min(len(up_series), len(pnl_series))
    if n_pairs == 0:
        return {}

    up_vals = up_series.iloc[:n_pairs].to_numpy(dtype=float)
    pnl_vals = pnl_series.iloc[:n_pairs].to_numpy(dtype=float)

    tp_rows = []
    for cand_int in range(5, 16):
        m_i = _sim_tp_metrics(up_vals, pnl_vals, float(cand_int), fee_pct)
        tp_rows.append(
            {
                "목표익절": f"{cand_int}%",
                "익절도달": f"{m_i['hit_cnt']}/{m_i['total_cnt']}회",
                "예상승률": m_i["win_rate"],
                "예상누적손익률": m_i["cum_pct"],
                "_tp_num": float(cand_int),
            }
        )
    range_df = pd.DataFrame(tp_rows)
    best_row = range_df.loc[range_df["예상누적손익률"].idxmax()]
    best_tp = float(best_row["_tp_num"])
    best_cum = float(best_row["예상누적손익률"])
    best_win = float(best_row["예상승률"])
    best_hits_label = str(best_row["익절도달"])

    max_rise_val = float(up_series.max())
    min_fall_val = float(dn_series.min()) if not dn_series.empty else 0.0
    avg_rise_val = float(up_series.mean())
    avg_fall_val = float(dn_series.mean()) if not dn_series.empty else 0.0

    notes = [
        "목표익절 5%~15% 구간을 표시하며, 예상승률은 익절 도달 횟수(도달/전체) 기준으로 산출됩니다.",
    ]
    if best_tp > current_tp_pct + 0.5:
        notes.append(f"현재 익절({current_tp_pct:.1f}%)보다 {best_tp:.0f}% 구간에서 수익 여력이 더 크게 나타납니다.")
    elif best_tp < current_tp_pct - 0.5:
        notes.append(f"목표가 도달 전 되밀림이 있어 익절 기준을 {best_tp:.0f}% 수준으로 맞추는 편이 유리합니다.")
    else:
        notes.append(f"현재 익절 기준({current_tp_pct:.1f}%)이 주요 구간({best_tp:.0f}%)과 유사한 수준입니다.")

    return {
        "best_tp": best_tp,
        "best_cum": best_cum,
        "best_win": best_win,
        "best_hits_label": best_hits_label,
        "max_rise_val": max_rise_val,
        "min_fall_val": min_fall_val,
        "avg_rise_val": avg_rise_val,
        "avg_fall_val": avg_fall_val,
        "filtered_tp_df": range_df.drop(columns=["_tp_num"]).reset_index(drop=True),
        "notes": notes,
    }


def style_tp_grid_table(df_tp: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        cum_v = float(row.get("예상누적손익률", 0.0))
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name == "예상누적손익률":
                if cum_v > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif cum_v < 0:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
            elif col_name == "예상승률":
                styles[idx] = "color: #2dd4bf; font-weight: 700;"
            elif col_name == "목표익절":
                styles[idx] = "font-weight: 700; color: #fbbf24;"
        return styles

    return df_tp.style.apply(_row_style, axis=1).format(
        {
            "예상승률": "{:.1f}%",
            "예상누적손익률": "{:+.2f}%",
        }
    )


def render_validity_analysis_content(diag: dict):
    if not diag:
        return
    st.markdown(
        f'<div class="lk-kpi-grid">'
        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">최대 상승</div><div class="lk-kpi-num lk-pos">+{diag["max_rise_val"]:.2f}%</div></div>'
        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">최대 하락</div><div class="lk-kpi-num lk-neg">{diag["min_fall_val"]:+.2f}%</div></div>'
        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">보유기간 평균 상승률</div><div class="lk-kpi-num lk-pos">+{diag["avg_rise_val"]:.2f}%</div></div>'
        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">보유기간 평균 낙폭</div><div class="lk-kpi-num lk-neg">{diag["avg_fall_val"]:+.2f}%</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    filtered_tp_df = diag.get("filtered_tp_df")
    st.markdown('<div class="lk-subsec-title">익절 구간 분석표 (5% ~ 15%)</div>', unsafe_allow_html=True)
    if filtered_tp_df is not None and not filtered_tp_df.empty:
        st.dataframe(style_tp_grid_table(filtered_tp_df), use_container_width=True, hide_index=True)
    notes_html = "<br/>".join(f"• {txt}" for txt in diag.get("notes", []))
    st.markdown(
        f'<div class="lk-diag-note"><strong>유효성 점검 요약</strong> (대표 구간 +{diag["best_tp"]:.0f}% · {diag["best_hits_label"]} · '
        f'예상승률 {diag["best_win"]:.1f}% · 예상누적 {diag["best_cum"]:+.2f}%)<br/>{notes_html}</div>',
        unsafe_allow_html=True,
    )
=======
def classify_sector(stock_name: str) -> str:
    upper_name = str(stock_name or "").upper()
    for sec, keywords in SECTOR_KEYWORDS.items():
        for kw in keywords:
            if kw.upper() in upper_name:
                return sec
    return "기타"


def _extract_marcap_krw(df: pd.DataFrame) -> pd.Series:
    candidate_cols = ["Marcap", "MarketCap", "marcap", "시가총액"]
    for col in candidate_cols:
        if col in df.columns:
            s = pd.to_numeric(
                df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
            if s.notna().any():
                med = float(s.dropna().median())
                if med < 1e7:
                    return s * 100_000_000.0
                if med < 1e10:
                    return s * 1_000_000.0
                return s
    return pd.Series(np.nan, index=df.index)


def _parse_market_df(df: pd.DataFrame, default_mkt: str) -> list[tuple[str, str, str, float]]:
    if df is None or df.empty:
        return []
    code_col = "Code" if "Code" in df.columns else ("Symbol" if "Symbol" in df.columns else None)
    name_col = "Name" if "Name" in df.columns else ("종목명" if "종목명" in df.columns else None)
    if not code_col or not name_col:
        return []

    mkt_col = None
    for c in ["Market", "Dept", "시장구분", "소속부"]:
        if c in df.columns:
            mkt_col = c
            break

    work = df.copy()
    work["_code"] = work[code_col].astype(str).str.strip().str.zfill(6)
    work["_name"] = work[name_col].astype(str).str.strip()
    work["_cap"] = _extract_marcap_krw(work)
    if mkt_col:
        work["_mkt"] = work[mkt_col].astype(str).str.strip().replace("", default_mkt)
    else:
        work["_mkt"] = default_mkt

    work = work[work["_code"].str.len() == 6]
    work = work[work["_name"] != ""]
    if work["_cap"].notna().any():
        work = work[work["_cap"] >= MIN_CAP_KRW]
    else:
        work["_cap"] = 0.0

    rows = []
    for _, r in work.iterrows():
        rows.append((r["_code"], r["_name"], r["_mkt"], float(r["_cap"]) if pd.notna(r["_cap"]) else 0.0))
    return rows


@st.cache_data(ttl=86400)
def get_kospi_kosdaq_5000b_stocks() -> list[tuple[str, str, str]]:
    collected: list[tuple[str, str, str, float]] = []

    for code, name, mkt, cap_rank in FALLBACK_STOCKS:
        collected.append((code, name, mkt, float(MIN_CAP_KRW) * 10.0 + float(cap_rank) * 1e9))

    try:
        krx = fdr.StockListing("KRX")
        for code, name, mkt, cap in _parse_market_df(krx, "KRX"):
            u_mkt = mkt.upper()
            if "KOSPI" in u_mkt or "KOSDAQ" in u_mkt or u_mkt in ("STK", "KSQ", "KRX"):
                mkt_norm = "KOSDAQ" if ("KOSDAQ" in u_mkt or "KSQ" in u_mkt) else "KOSPI"
                collected.append((code, name, mkt_norm, cap))
    except Exception:
        pass

    for mkt_name in ["KOSPI", "KOSDAQ"]:
        try:
            mdf = fdr.StockListing(mkt_name)
            for code, name, mkt, cap in _parse_market_df(mdf, mkt_name):
                collected.append((code, name, mkt_name, cap))
        except Exception:
            pass

    collected.sort(key=lambda x: x[3], reverse=True)
    deduped: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for code, name, mkt, _ in collected:
        if code not in seen:
            seen.add(code)
            mkt_short = "KOSPI" if "KOSPI" in mkt.upper() else ("KOSDAQ" if "KOSDAQ" in mkt.upper() else mkt)
            deduped.append((code, name, mkt_short))
    return deduped


@st.cache_data(ttl=3600)
def load_ohlcv(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    if not ticker:
        return pd.DataFrame()
    df = fdr.DataReader(ticker, start_str, end_str)
    if df is None or df.empty:
        return pd.DataFrame()
    d = df.copy().rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
            "시가": "open",
            "고가": "high",
            "저가": "low",
            "종가": "close",
            "거래량": "volume",
        }
    )
    d.index = pd.to_datetime(d.index)
    return d[["open", "high", "low", "close", "volume"]].dropna().sort_index()


@st.cache_data(ttl=1800)
def build_index_analysis_df(start_str: str, end_str: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    req_start_dt = pd.to_datetime(start_str) - timedelta(days=365)
    ks_full = load_ohlcv("KS11", req_start_dt.strftime("%Y-%m-%d"), end_str)
    if ks_full.empty:
        return pd.DataFrame(), pd.DataFrame(), {}

    full = pd.DataFrame(index=ks_full.index)
    full["일자"] = full.index.strftime("%Y-%m-%d")
    full["코스피종가"] = ks_full["close"].round(2)
    full["등락률(%)"] = (ks_full["close"].pct_change() * 100.0).round(2).fillna(0.0)
    full["MA20"] = ks_full["close"].rolling(20).mean().round(2)
    full["MA60"] = ks_full["close"].rolling(60).mean().round(2)
    full["MA150"] = ks_full["close"].rolling(150).mean().round(2)
    full["MA200"] = ks_full["close"].rolling(200).mean().round(2)
    full["거래량"] = ks_full["volume"].fillna(0).astype(np.int64)

    filtered = full[full.index >= pd.to_datetime(start_str)].copy()
    if filtered.empty:
        filtered = full.tail(60).copy()

    peak_close_idx = filtered["코스피종가"].idxmax()
    peak_close_val = float(filtered.loc[peak_close_idx, "코스피종가"])
    peak_close_date = str(filtered.loc[peak_close_idx, "일자"])

    peak_high_series = ks_full.loc[filtered.index, "high"]
    peak_high_idx = peak_high_series.idxmax()
    peak_high_val = float(peak_high_series.loc[peak_high_idx])
    peak_high_date = pd.to_datetime(peak_high_idx).strftime("%Y-%m-%d")

    latest_row_raw = filtered.iloc[-1]
    latest_close = float(latest_row_raw["코스피종가"])
    latest_date = str(latest_row_raw["일자"])
    latest_chg = float(latest_row_raw["등락률(%)"])
    latest_vol = int(latest_row_raw["거래량"])

    dd_from_peak_pt = latest_close - peak_close_val
    dd_from_peak_pct = ((latest_close / peak_close_val) - 1.0) * 100.0 if peak_close_val > 0 else 0.0

    running_max = filtered["코스피종가"].cummax()
    filtered["전고점대비하락률(%)"] = (((filtered["코스피종가"] / running_max) - 1.0) * 100.0).round(2)

    ma_summary_rows = []
    ma_detail_list = []
    for label, col_name in [("MA20", "MA20"), ("MA60", "MA60"), ("MA150", "MA150"), ("MA200", "MA200")]:
        ma_val = latest_row_raw[col_name]
        if pd.notna(ma_val) and float(ma_val) > 0:
            ma_f = float(ma_val)
            diff_pt = latest_close - ma_f
            diff_pct = (latest_close / ma_f - 1.0) * 100.0
            is_above = latest_close >= ma_f
            status_txt = "▲ 상승" if is_above else "▼ 하락"
            ma_summary_rows.append(
                {
                    "이동평균": label,
                    "이평선값": f"{ma_f:,.2f}",
                    "상승/하락": status_txt,
                    "괴리율(%)": f"{diff_pct:+.2f}%",
                    "괴리폭(pt)": f"{diff_pt:+.2f}",
                }
            )
            ma_detail_list.append(
                {
                    "label": label,
                    "val": ma_f,
                    "is_above": is_above,
                    "status": status_txt,
                    "diff_pct": diff_pct,
                    "diff_pt": diff_pt,
                }
            )
        else:
            ma_summary_rows.append(
                {
                    "이동평균": label,
                    "이평선값": "-",
                    "상승/하락": "-",
                    "괴리율(%)": "-",
                    "괴리폭(pt)": "-",
                }
            )
            ma_detail_list.append(
                {
                    "label": label,
                    "val": np.nan,
                    "is_above": None,
                    "status": "-",
                    "diff_pct": np.nan,
                    "diff_pt": np.nan,
                }
            )

    ma_summary_df = pd.DataFrame(ma_summary_rows)

    meta = {
        "latest_date": latest_date,
        "latest_close": latest_close,
        "latest_chg": latest_chg,
        "latest_vol": latest_vol,
        "peak_close_val": peak_close_val,
        "peak_close_date": peak_close_date,
        "peak_high_val": peak_high_val,
        "peak_high_date": peak_high_date,
        "dd_from_peak_pt": dd_from_peak_pt,
        "dd_from_peak_pct": dd_from_peak_pct,
        "ma_details": ma_detail_list,
    }

    return filtered.iloc[::-1].reset_index(drop=True), ma_summary_df, meta


def style_index_table(df_idx: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        chg = float(row.get("등락률(%)", 0.0))
        dd_pct = float(row.get("전고점대비하락률(%)", 0.0))
        styles = [""] * len(row)
        col_list = list(row.index)
        for idx, col_name in enumerate(col_list):
            if col_name == "등락률(%)":
                if chg > 0:
                    styles[idx] = "background-color: rgba(22, 163, 74, 0.22); color: #4ade80; font-weight: 700;"
                elif chg < 0:
                    styles[idx] = "background-color: rgba(220, 38, 38, 0.22); color: #f87171; font-weight: 700;"
            elif col_name == "전고점대비하락률(%)":
                if dd_pct < -10.0:
                    styles[idx] = "background-color: rgba(220, 38, 38, 0.24); color: #f87171; font-weight: 700;"
                elif dd_pct < 0.0:
                    styles[idx] = "color: #fca5a5; font-weight: 600;"
                else:
                    styles[idx] = "color: #4ade80; font-weight: 700;"
        return styles

    fmt_map = {
        "코스피종가": "{:,.2f}",
        "등락률(%)": "{:+.2f}%",
        "MA20": "{:,.2f}",
        "MA60": "{:,.2f}",
        "MA150": "{:,.2f}",
        "MA200": "{:,.2f}",
        "전고점대비하락률(%)": "{:.2f}%",
        "거래량": "{:,.0f}",
    }
    valid_fmt = {k: v for k, v in fmt_map.items() if k in df_idx.columns}
    return df_idx.style.apply(_row_style, axis=1).format(valid_fmt)


@st.cache_data(ttl=1800)
def build_leading_sectors_daily(
    stock_items: list[tuple[str, str, str]],
    start_str: str,
    end_str: str,
    limit_count: int = 60,
    min_turnover_krw: float = LEADER_MIN_TURNOVER_KRW,
    min_chg_pct: float = LEADER_MIN_CHG_PCT,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    hit_rows = []
    for code, name, mkt in stock_items[:limit_count]:
        try:
            sub = load_ohlcv(code, start_str, end_str)
            if sub.empty or len(sub) < 2:
                continue
            prev_c = sub["close"].shift(1)
            chg_pct = (sub["close"] / prev_c - 1.0) * 100.0
            turnover = sub["close"] * sub["volume"]
            cond = (turnover >= float(min_turnover_krw)) & (chg_pct >= float(min_chg_pct))

            matched_idx = sub.index[cond.fillna(False)]
            sec_name = classify_sector(name)
            for dt_idx in matched_idx:
                hit_rows.append(
                    {
                        "DATE": pd.to_datetime(dt_idx).strftime("%Y-%m-%d"),
                        "종목코드": code,
                        "종목명": name,
                        "시장": mkt,
                        "섹터명": sec_name,
                        "등락률(%)": round(float(chg_pct.loc[dt_idx]), 2),
                        "거래대금(억)": int(round(float(turnover.loc[dt_idx]) / 100_000_000.0, 0)),
                        "종가": int(round(float(sub["close"].loc[dt_idx]), 0)),
                    }
                )
        except Exception:
            continue

    if not hit_rows:
        return pd.DataFrame(), pd.DataFrame()

    detail_df = pd.DataFrame(hit_rows).sort_values(["DATE", "거래대금(억)"], ascending=[False, False]).reset_index(drop=True)

    daily_summary_rows = []
    for dt_val, grp in detail_df.groupby("DATE", sort=False):
        sec_counts = grp["섹터명"].value_counts()
        top_sectors = list(sec_counts.items())
        top_sec_name = top_sectors[0][0] if top_sectors else "기타"
        top_sec_stocks = grp[grp["섹터명"] == top_sec_name]["종목명"].value_counts().head(3).to_dict()
        stock_pairs = [f"{k}({v})" for k, v in top_sec_stocks.items()]

        row_dict = {
            "DATE": dt_val,
            "Qty": int(len(grp)),
        }
        for s_idx in range(1, 6):
            if s_idx <= len(top_sectors):
                row_dict[f"주도섹터{s_idx}"] = top_sectors[s_idx - 1][0]
                row_dict[f"빈도{s_idx}"] = int(top_sectors[s_idx - 1][1])
            else:
                row_dict[f"주도섹터{s_idx}"] = ""
                row_dict[f"빈도{s_idx}"] = 0

        row_dict["대표섹터"] = top_sec_name
        row_dict["상위주도주"] = ", ".join(stock_pairs)
        daily_summary_rows.append(row_dict)

    summary_df = pd.DataFrame(daily_summary_rows).sort_values("DATE", ascending=False).reset_index(drop=True)
    return summary_df, detail_df


def compute_kc(df: pd.DataFrame, ema_len: int, atr_len: int, mult: float) -> dict[str, pd.Series]:
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(int(atr_len)).mean()
    mid = df["close"].ewm(span=int(ema_len), adjust=False).mean()
    lower = mid - float(mult) * atr
    upper = mid + float(mult) * atr
    return {"하단선": lower, "중심선": mid, "상단선": upper}


def compute_env(df: pd.DataFrame, period: int, pct: float) -> dict[str, pd.Series]:
    mid = df["close"].rolling(int(period)).mean()
    lower = mid * (1.0 - float(pct) / 100.0)
    upper = mid * (1.0 + float(pct) / 100.0)
    return {"하단선": lower, "중심선": mid, "상단선": upper}


def compute_cci(df: pd.DataFrame, period: int) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    sma = tp.rolling(int(period)).mean()
    mad = tp.rolling(int(period)).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
    return (tp - sma) / (0.015 * mad.replace(0, np.nan))


def eval_single_rule(df: pd.DataFrame, rule: dict) -> tuple[pd.Series, pd.Series, str]:
    indicator = rule.get("indicator", "켈트너채널")
    line_choice = rule.get("line_choice", "하단선")
    action_type = rule.get("action_type", "터치")
    timing = rule.get("timing", "터치 당일 종가")
    price_filter_mode = rule.get("price_filter_mode", "조건 무관")
    limit_price = float(rule.get("limit_price", 0.0))

    if indicator == "켈트너채널":
        kc_ema = int(rule.get("kc_ema", 20))
        kc_atr = int(rule.get("kc_atr", 20))
        kc_mult = float(rule.get("kc_mult", 2.5))
        bands = compute_kc(df, kc_ema, kc_atr, kc_mult)
        line = bands[line_choice]
        param_txt = f"EMA{kc_ema}/ATR{kc_atr}/x{kc_mult:g}"

        if action_type == "터치":
            raw_sig = (df["low"] <= line) & (df["high"] >= line)
        else:
            if line_choice == "상단선":
                raw_sig = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
            elif line_choice == "하단선":
                raw_sig = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
            else:
                cross_up = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
                cross_dn = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
                raw_sig = cross_up | cross_dn
        tag = f"KC({param_txt}, {line_choice})"

    elif indicator == "엔벨로프":
        env_period = int(rule.get("env_period", 20))
        env_pct = float(rule.get("env_pct", 30.0))
        bands = compute_env(df, env_period, env_pct)
        line = bands[line_choice]
        param_txt = f"{env_period}일/{env_pct:g}%"

        if action_type == "터치":
            raw_sig = (df["low"] <= line) & (df["high"] >= line)
        else:
            if line_choice == "상단선":
                raw_sig = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
            elif line_choice == "하단선":
                raw_sig = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
            else:
                cross_up = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
                cross_dn = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
                raw_sig = cross_up | cross_dn
        tag = f"ENV({param_txt}, {line_choice})"

    else:
        cci_period = int(rule.get("cci_period", 20))
        cci_zone = rule.get("cci_zone", "-200 이하")
        cci_series = compute_cci(df, cci_period)

        if cci_zone == "-200 이하":
            zone_mask = cci_series <= -200.0
            cross_mask = (cci_series.shift(1) > -200.0) & (cci_series <= -200.0)
        else:
            zone_mask = cci_series >= 200.0
            cross_mask = (cci_series.shift(1) < 200.0) & (cci_series >= 200.0)

        raw_sig = zone_mask if action_type == "터치" else cross_mask
        tag = f"CCI({cci_period}, {cci_zone}, {line_choice})"

    if timing == "터치 다음날 시가":
        sig = raw_sig.shift(1).fillna(False)
        exec_price = df["open"]
    elif timing == "터치 다음날 종가":
        sig = raw_sig.shift(1).fillna(False)
        exec_price = df["close"]
    else:
        sig = raw_sig.fillna(False)
        exec_price = df["close"]

    pf_txt = ""
    if price_filter_mode == "지정가 이하에서만 체결" and limit_price > 0:
        sig = sig & (exec_price <= limit_price)
        pf_txt = f" [≤{limit_price:,.0f}원]"
    elif price_filter_mode == "지정가 이상에서만 체결" and limit_price > 0:
        sig = sig & (exec_price >= limit_price)
        pf_txt = f" [≥{limit_price:,.0f}원]"

    label = f"{tag} {action_type} → {timing}{pf_txt}"
    return sig.fillna(False), exec_price.fillna(df["close"]), label


def combine_rules(df: pd.DataFrame, rules: list[dict]) -> tuple[pd.Series, pd.Series, str]:
    if not rules:
        return pd.Series(False, index=df.index), df["close"].copy(), ""

    combined = None
    chosen_price = df["close"].copy()
    expr_parts: list[str] = []

    for i, r in enumerate(rules):
        sig, r_price, lbl = eval_single_rule(df, r)
        op = r.get("op", "AND") if i > 0 else ""
        if combined is None:
            combined = sig.copy()
            chosen_price = np.where(sig, r_price, chosen_price)
            expr_parts.append(f"({lbl})")
        else:
            active_here = sig & (~combined if op == "OR" else True)
            chosen_price = np.where(active_here, r_price, chosen_price)
            if op == "OR":
                combined = combined | sig
            else:
                combined = combined & sig
            expr_parts.append(f"{op} ({lbl})")

    return combined.fillna(False), pd.Series(chosen_price, index=df.index), " ".join(expr_parts)


def run_backtest(
    d: pd.DataFrame,
    buy_stages: list[dict],
    sell1_mode: str,
    sell1_signal: pd.Series,
    sell1_exec_price: pd.Series,
    sell1_tp_pct: float,
    sell1_ratio_pct: float,
    sell2_active: bool,
    sell2_mode: str,
    sell2_signal: pd.Series,
    sell2_exec_price: pd.Series,
    sell2_tp_pct: float,
    sell2_sl_pct: float,
    sell2_ratio_pct: float,
    tp_pct: float,
    use_tp: bool,
    sl_pct: float,
    use_sl: bool,
    max_hold_days: int,
    use_max_hold: bool,
    fee_pct: float,
) -> pd.DataFrame:
    if d.empty or not buy_stages:
        return pd.DataFrame()

    rows = d.reset_index()
    date_col = rows.columns[0]
    n = len(rows)
    trades = []

    in_pos = False
    entry_idx = None
    entry_dt = None
    first_entry_price = 0.0
    total_invested = 0.0
    total_shares = 0.0
    next_stage_idx = 0
    buy_tranche_count = 0

    rem_share_ratio = 1.0
    weighted_gross_ret = 0.0
    partial_notes: list[str] = []
    sell1_ref_price: float | None = None

    for i in range(n):
        row = rows.iloc[i]
        dt = pd.to_datetime(row[date_col]).date()
        c = float(row["close"])
        h = float(row["high"])
        l = float(row["low"])

        s1_sig = bool(sell1_signal.iloc[i])
        s1_px = float(sell1_exec_price.iloc[i]) if pd.notna(sell1_exec_price.iloc[i]) and float(sell1_exec_price.iloc[i]) > 0 else c
        s2_sig = bool(sell2_signal.iloc[i]) if sell2_active else False
        s2_px = float(sell2_exec_price.iloc[i]) if (sell2_active and pd.notna(sell2_exec_price.iloc[i]) and float(sell2_exec_price.iloc[i]) > 0) else c

        if not in_pos:
            st0 = buy_stages[0]
            b0_sig = bool(st0["signal"].iloc[i])
            amt0 = float(st0["amount_krw"])
            if b0_sig and amt0 > 0 and i < n - 1:
                px0 = float(st0["exec_price"].iloc[i])
                px0 = px0 if (pd.notna(px0) and px0 > 0) else c
                in_pos = True
                entry_idx = i
                entry_dt = dt
                first_entry_price = px0
                total_invested = amt0
                total_shares = amt0 / px0
                next_stage_idx = 1
                buy_tranche_count = 1
                rem_share_ratio = 1.0
                weighted_gross_ret = 0.0
                partial_notes = []
                sell1_ref_price = None
        else:
            while next_stage_idx < len(buy_stages):
                st_k = buy_stages[next_stage_idx]
                amt_k = float(st_k["amount_krw"])
                if amt_k <= 0:
                    break

                mode_k = st_k.get("mode", "지표 조건으로 매수")
                triggered_k = False
                px_k = c

                if mode_k == "1차 평단가 대비 하락률(%)":
                    drop_pct = abs(float(st_k.get("drop_pct", 5.0)))
                    target_drop_px = first_entry_price * (1.0 - drop_pct / 100.0)
                    if l <= target_drop_px and first_entry_price > 0:
                        triggered_k = True
                        px_k = target_drop_px
                else:
                    if bool(st_k["signal"].iloc[i]):
                        triggered_k = True
                        px_raw = float(st_k["exec_price"].iloc[i])
                        px_k = px_raw if (pd.notna(px_raw) and px_raw > 0) else c

                if triggered_k:
                    added_shares = amt_k / px_k
                    total_invested += amt_k
                    total_shares += added_shares
                    buy_tranche_count += 1
                    next_stage_idx += 1
                else:
                    break

            avg_entry_price = total_invested / total_shares if total_shares > 0 else c
            hold_days = i - entry_idx
            ret_high_pct = (h / avg_entry_price - 1.0) * 100.0
            ret_low_pct = (l / avg_entry_price - 1.0) * 100.0

            s1_tp_hit = (sell1_mode == "무조건 익절 목표로만 매도") and (ret_high_pct >= abs(sell1_tp_pct))
            s1_cond_hit = (sell1_mode == "지표 조건으로 매도") and s1_sig
            s1_triggered = s1_tp_hit or s1_cond_hit

            if use_sl and ret_low_pct <= -abs(sl_pct):
                sl_px = avg_entry_price * (1.0 - abs(sl_pct) / 100.0)
                sl_ret = (sl_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += rem_share_ratio * sl_ret
                reason_str = f"손절(-{abs(sl_pct):.1f}%)" if not partial_notes else f"{'/'.join(partial_notes)}+손절"
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(sl_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False
                continue

            if s1_triggered and rem_share_ratio > 0:
                part1_frac = min(rem_share_ratio, float(sell1_ratio_pct) / 100.0)
                p1_px = (avg_entry_price * (1.0 + abs(sell1_tp_pct) / 100.0)) if s1_tp_hit else s1_px
                p1_ret = (p1_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += part1_frac * p1_ret
                rem_share_ratio = round(rem_share_ratio - part1_frac, 6)
                partial_notes.append(f"1차({part1_frac*100:.0f}%)")
                if sell1_ref_price is None:
                    sell1_ref_price = p1_px

            s2_triggered = False
            p2_px = c
            s2_tag = ""

            if sell2_active and rem_share_ratio > 1e-5 and sell1_ref_price is not None and sell1_ref_price > 0:
                if sell2_mode == "1차 매도가 대비 익절/손절(%)":
                    s2_tp_target_px = sell1_ref_price * (1.0 + abs(sell2_tp_pct) / 100.0)
                    s2_sl_target_px = sell1_ref_price * (1.0 - abs(sell2_sl_pct) / 100.0)
                    if h >= s2_tp_target_px:
                        s2_triggered = True
                        p2_px = s2_tp_target_px
                        s2_tag = f"2차익절(+{abs(sell2_tp_pct):.1f}%)"
                    elif l <= s2_sl_target_px:
                        s2_triggered = True
                        p2_px = s2_sl_target_px
                        s2_tag = f"2차손절(-{abs(sell2_sl_pct):.1f}%)"
                elif sell2_mode == "무조건 익절 목표로만 매도":
                    s2_tp_target_px = sell1_ref_price * (1.0 + abs(sell2_tp_pct) / 100.0)
                    if h >= s2_tp_target_px:
                        s2_triggered = True
                        p2_px = s2_tp_target_px
                        s2_tag = f"2차익절(+{abs(sell2_tp_pct):.1f}%)"
                elif sell2_mode == "지표 조건으로 매도":
                    if s2_sig:
                        s2_triggered = True
                        p2_px = s2_px
                        s2_tag = "2차조건"

            if s2_triggered and rem_share_ratio > 1e-5:
                part2_frac = min(rem_share_ratio, float(sell2_ratio_pct) / 100.0)
                p2_ret = (p2_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += part2_frac * p2_ret
                rem_share_ratio = round(rem_share_ratio - part2_frac, 6)
                partial_notes.append(f"{s2_tag}({part2_frac*100:.0f}%)")

            if rem_share_ratio <= 1e-5:
                final_px = p2_px if s2_triggered else s1_px
                reason_str = " + ".join(partial_notes)
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False
                continue

            final_exit_reason = None
            final_exit_px = c

            if use_tp and ret_high_pct >= abs(tp_pct):
                final_exit_reason = f"익절(+{abs(tp_pct):.1f}%)"
                final_exit_px = avg_entry_price * (1.0 + abs(tp_pct) / 100.0)
            elif use_max_hold and hold_days >= int(max_hold_days):
                final_exit_reason = f"{int(max_hold_days)}일청산"
                final_exit_px = c
            elif i == n - 1:
                final_exit_reason = "기간만료청산"
                final_exit_px = c

            if final_exit_reason is not None:
                rem_ret = (final_exit_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += rem_share_ratio * rem_ret
                reason_str = final_exit_reason if not partial_notes else f"{'/'.join(partial_notes)}+{final_exit_reason}"
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_exit_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False

    return pd.DataFrame(trades)
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7


def style_trades_table(df_trades: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        verdict = str(row.get("판정", ""))
        pnl = float(row.get("손익률(%)", 0.0))
        is_profit = (verdict == "익절") or (verdict != "손절" and pnl > 0)
        is_loss = (verdict == "손절") or (verdict != "익절" and pnl < 0)
<<<<<<< HEAD
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name in ("판정", "손익률(%)", "최고상승률(%)"):
                if col_name == "최고상승률(%)" and pd.notna(row.get("최고상승률(%)")) and float(row.get("최고상승률(%)", 0.0)) > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif is_profit:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif is_loss:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
            elif col_name == "최대낙폭(%)" and pd.notna(row.get("최대낙폭(%)")) and float(row.get("최대낙폭(%)", 0.0)) < 0:
                styles[idx] = "color: #fb7185; font-weight: 700;"
        return styles

    fmt_map = {
        "투자금액(원)": "{:,.0f}",
        "평균진입가": "{:,.0f}",
        "청산가": "{:,.0f}",
        "구간최고가": "{:,.0f}",
        "구간최저가": "{:,.0f}",
        "최고상승률(%)": "{:+.2f}%",
        "최대낙폭(%)": "{:+.2f}%",
        "보유기간(일)": "{:.0f}",
        "손익률(%)": "{:+.2f}%",
    }
    valid_fmt = {k: v for k, v in fmt_map.items() if k in df_trades.columns}
    return df_trades.style.apply(_row_style, axis=1).format(valid_fmt, na_rep="-")


def style_vertical_stock_table(df_comp: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        win_v = float(row.get("승률(%)", 0.0))
        cum_v = float(row.get("누적 손익률(%)", 0.0))
        tp_v = int(row.get("익절 횟수", 0))
        sl_v = int(row.get("손절 횟수", 0))
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name == "종목명":
                styles[idx] = "font-weight: 700; color: #f8fafc;"
            elif col_name == "익절 횟수" and tp_v > 0:
                styles[idx] = "color: #2dd4bf; font-weight: 700;"
            elif col_name == "손절 횟수" and sl_v > 0:
                styles[idx] = "color: #fb7185; font-weight: 700;"
            elif col_name == "승률(%)":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if win_v >= 60.0 else "color: #fbbf24; font-weight: 700;"
            elif col_name == "누적 손익률(%)":
                if cum_v > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif cum_v < 0:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
        return styles

    return df_comp.style.apply(_row_style, axis=1).format(
        {
            "총 거래횟수": "{:.0f}회",
            "익절 횟수": "{:.0f}회",
            "손절 횟수": "{:.0f}회",
            "승률(%)": "{:.1f}%",
            "누적 손익률(%)": "{:+.2f}%",
        }
    )


def render_sector_comparison_tables(comp_df: pd.DataFrame) -> str | None:
    if comp_df is None or comp_df.empty:
        st.info("다종목 비교 결과를 생성하지 못했습니다.")
        return None

    work = comp_df.copy()
    if "_code" not in work.columns:
        work["_code"] = ""
    work["섹터"] = work["_code"].apply(get_stock_sector)

    sector_order = list(dict.fromkeys(SECTOR_MAP.values()))
    if "기타" in work["섹터"].values and "기타" not in sector_order:
        sector_order.append("기타")

    display_cols = [c for c in ["종목명", "시장", "총 거래횟수", "익절 횟수", "손절 횟수", "승률(%)", "누적 손익률(%)"] if c in work.columns]
    selected_code: str | None = None

    for s_idx, sec in enumerate(sector_order):
        sec_df = work[work["섹터"] == sec].reset_index(drop=True)
        if sec_df.empty:
            continue

        avg_win = pd.to_numeric(sec_df.get("승률(%)"), errors="coerce").mean()
        avg_cum = pd.to_numeric(sec_df.get("누적 손익률(%)"), errors="coerce").mean()
        tot_trades = pd.to_numeric(sec_df.get("총 거래횟수"), errors="coerce").fillna(0).sum()

        st.markdown(
            f'<div class="lk-subsec-title">{sec} ({len(sec_df)}종목 · 총 {int(tot_trades)}회 · '
            f'평균 승률 {avg_win:.1f}% · 평균 누적 {avg_cum:+.2f}%)</div>',
            unsafe_allow_html=True,
        )

        tbl_h = min(520, 44 + len(sec_df) * 36)
        ev = st.dataframe(
            style_vertical_stock_table(sec_df[display_cols]),
            use_container_width=True,
            hide_index=True,
            height=tbl_h,
            on_select="rerun",
            selection_mode="single-row",
            key=f"bt_sector_table_{s_idx}_{sec}",
        )
        if ev is not None and hasattr(ev, "selection"):
            s_rows = list(getattr(ev.selection, "rows", []) or [])
            if s_rows:
                r_i = int(s_rows[0])
                if 0 <= r_i < len(sec_df):
                    selected_code = str(sec_df.iloc[r_i]["_code"])

    return selected_code


def style_index_analysis_table(df_idx: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        d1_v = float(row.get("전일등락률(%)", 0.0))
        p_v = float(row.get("기간수익률(%)", 0.0))
        hi_v = float(row.get("전고점대비(%)", 0.0))
        mdd_v = float(row.get("MDD(%)", 0.0))
        d20_v = float(row.get("MA20이격(%)", 0.0))
        d200_v = float(row.get("MA200이격(%)", 0.0))
        align_s = str(row.get("이평배열", ""))
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name == "지수명":
                styles[idx] = "font-weight: 700; color: #f8fafc;"
            elif col_name == "전일등락률(%)":
                if d1_v > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif d1_v < 0:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
            elif col_name == "기간수익률(%)":
                if p_v > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif p_v < 0:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
            elif col_name == "전고점대비(%)":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if hi_v >= -3.0 else "color: #fb7185; font-weight: 700;"
            elif col_name == "MDD(%)":
                styles[idx] = "color: #fb7185; font-weight: 700;" if mdd_v < 0 else "color: #94a3b8; font-weight: 700;"
            elif col_name == "MA20이격(%)":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if d20_v >= 0 else "color: #fb7185; font-weight: 700;"
            elif col_name == "MA200이격(%)":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if d200_v >= 0 else "color: #fb7185; font-weight: 700;"
            elif col_name == "이평배열":
                if "정배열" in align_s:
                    styles[idx] = "color: #2dd4bf; font-weight: 700;"
                elif "역배열" in align_s:
                    styles[idx] = "color: #fb7185; font-weight: 700;"
                else:
                    styles[idx] = "color: #fbbf24; font-weight: 700;"
        return styles

    return df_idx.style.apply(_row_style, axis=1).format(
        {
            "현포인트": "{:,.2f}",
            "전일등락률(%)": "{:+.2f}%",
            "기간수익률(%)": "{:+.2f}%",
            "전고점대비(%)": "{:+.2f}%",
            "MDD(%)": "{:+.2f}%",
            "MA20이격(%)": "{:+.2f}%",
            "MA200이격(%)": "{:+.2f}%",
        }
    )


def run_single_stock_backtest(
    df_s: pd.DataFrame,
    buy1_rules: list[dict],
    buy1_amt: float,
    buy2_choice: str,
    buy2_mode: str,
    buy2_drop: float,
    buy2_amt: float,
    buy2_rules: list[dict],
    buy3_choice: str,
    buy3_mode: str,
    buy3_drop: float,
    buy3_amt: float,
    buy3_rules: list[dict],
    sell_stages_payload: list[dict],
    tp_pct: float,
    use_tp: bool,
    sl_pct: float,
    use_sl: bool,
    max_hold: int,
    use_max_hold: bool,
    fee_pct: float,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if df_s is None or df_s.empty:
        return pd.DataFrame(), builtin_calc_trade_metrics(pd.DataFrame())

    b1_sig_s, b1_px_s, _ = builtin_combine_rules(df_s, buy1_rules)
    stages_s: list[dict] = [
        {
            "signal": b1_sig_s,
            "exec_price": b1_px_s,
            "amount_krw": float(buy1_amt),
        }
    ]
    if buy2_choice != "선택 안 함":
        if buy2_mode == "1차 평단가 대비 하락률(%)":
            stages_s.append({"mode": "1차 평단가 대비 하락률(%)", "drop_pct": float(buy2_drop), "amount_krw": float(buy2_amt)})
        elif buy2_rules:
            b2_sig_s, b2_px_s, _ = builtin_combine_rules(df_s, buy2_rules)
            stages_s.append({"signal": b2_sig_s, "exec_price": b2_px_s, "amount_krw": float(buy2_amt)})
    if buy3_choice != "선택 안 함":
        if buy3_mode == "1차 평단가 대비 하락률(%)":
            stages_s.append({"mode": "1차 평단가 대비 하락률(%)", "drop_pct": float(buy3_drop), "amount_krw": float(buy3_amt)})
        elif buy3_rules:
            b3_sig_s, b3_px_s, _ = builtin_combine_rules(df_s, buy3_rules)
            stages_s.append({"signal": b3_sig_s, "exec_price": b3_px_s, "amount_krw": float(buy3_amt)})

    t_df_s = builtin_run_backtest_multi(
        df=df_s,
        buy_stages=stages_s,
        sell_stages=sell_stages_payload,
        tp_pct=float(tp_pct),
        use_tp=bool(use_tp),
        sl_pct=float(sl_pct),
        use_sl=bool(use_sl),
        max_hold_days=int(max_hold),
        use_max_hold=bool(use_max_hold),
        fee_pct=float(fee_pct),
    )
    enriched_s = enrich_trades_with_holding_extremes(t_df_s, df_s)
    m_s = builtin_calc_trade_metrics(enriched_s)
    return enriched_s, m_s


def run_multi_stock_vertical_table(
    compare_stocks: list[tuple[str, str, str]],
    start_str: str,
    end_str: str,
    buy1_rules: list[dict],
    buy1_amt: float,
    buy2_choice: str,
    buy2_mode: str,
    buy2_drop: float,
    buy2_amt: float,
    buy2_rules: list[dict],
    buy3_choice: str,
    buy3_mode: str,
    buy3_drop: float,
    buy3_amt: float,
    buy3_rules: list[dict],
    sell_stages_payload: list[dict],
    tp_pct: float,
    use_tp: bool,
    sl_pct: float,
    use_sl: bool,
    max_hold: int,
    use_max_hold: bool,
    fee_pct: float,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    for c_code, c_name, c_mkt in compare_stocks:
        df_s = load_ohlcv_cached(c_code, start_str, end_str)
        if df_s is None or df_s.empty:
            rows.append(
                {
                    "종목명": c_name,
                    "시장": c_mkt,
                    "_code": c_code,
                    "총 거래횟수": 0,
                    "익절 횟수": 0,
                    "손절 횟수": 0,
                    "승률(%)": 0.0,
                    "누적 손익률(%)": 0.0,
                }
            )
            continue

        enriched_s, m_s = run_single_stock_backtest(
            df_s=df_s,
            buy1_rules=buy1_rules,
            buy1_amt=buy1_amt,
            buy2_choice=buy2_choice,
            buy2_mode=buy2_mode,
            buy2_drop=buy2_drop,
            buy2_amt=buy2_amt,
            buy2_rules=buy2_rules,
            buy3_choice=buy3_choice,
            buy3_mode=buy3_mode,
            buy3_drop=buy3_drop,
            buy3_amt=buy3_amt,
            buy3_rules=buy3_rules,
            sell_stages_payload=sell_stages_payload,
            tp_pct=tp_pct,
            use_tp=use_tp,
            sl_pct=sl_pct,
            use_sl=use_sl,
            max_hold=max_hold,
            use_max_hold=use_max_hold,
            fee_pct=fee_pct,
        )

        tot_c = int(m_s.get("total_trades", 0))
        if enriched_s is not None and not enriched_s.empty and "판정" in enriched_s.columns:
            tp_c = int((enriched_s["판정"].astype(str) == "익절").sum())
            sl_c = int((enriched_s["판정"].astype(str) == "손절").sum())
            if tp_c == 0 and sl_c == 0 and tot_c > 0:
                tp_c = int(m_s.get("tp_count", m_s.get("win_count", 0)))
                sl_c = int(m_s.get("sl_count", m_s.get("loss_count", 0)))
        else:
            tp_c = int(m_s.get("tp_count", m_s.get("win_count", 0)))
            sl_c = int(m_s.get("sl_count", m_s.get("loss_count", 0)))

        rows.append(
            {
                "종목명": c_name,
                "시장": c_mkt,
                "_code": c_code,
                "총 거래횟수": tot_c,
                "익절 횟수": tp_c,
                "손절 횟수": sl_c,
                "승률(%)": round(float(m_s.get("win_rate", 0.0)), 1),
                "누적 손익률(%)": round(float(m_s.get("cum_ret", 0.0)), 2),
            }
        )

    return pd.DataFrame(rows)


# ==========================================================
# [0-3. 전략 이름·조건 빌더·세션 상태 헬퍼]
# ==========================================================
def _line_abbr(line_choice: str) -> str:
    return {"하단선": "LB", "중심선": "MB", "상단선": "UB"}.get(line_choice, line_choice)


def _act_abbr(action_type: str) -> str:
    return {"돌파": "BO", "터치": "T"}.get(action_type, action_type)


def _timing_abbr(timing: str) -> str:
    return {
        "터치 당일 종가": "종가",
        "터치 다음날 시가": "익일시가",
        "터치 다음날 종가": "익일종가",
    }.get(timing, timing)


def _cci_zone_label(item: dict) -> str:
    if "cci_threshold" in item:
        thr = float(item.get("cci_threshold", -200.0))
        op_dir = item.get("cci_dir", "이하")
        return f"{thr:g} {op_dir}"
    return str(item.get("cci_zone", "-200 이하"))


def _cci_abbr(item: dict) -> str:
    period = int(item.get("cci_period", 20))
    if "cci_threshold" in item:
        thr = float(item.get("cci_threshold", -200.0))
        op_sym = "<=" if item.get("cci_dir", "이하") == "이하" else ">="
        return f"CCI{period}{op_sym}{thr:g}"
    return f"CCI{period}_{str(item.get('cci_zone', '-200 이하')).replace(' ', '')}"


def format_rule_item(item: dict) -> str:
    if item.get("entry_type") == "평단가 하락":
        drop_v = float(item.get("drop_pct", 5.0))
        tm_v = item.get("timing", "터치 당일 종가")
        return f"1차평단가 -{drop_v:.1f}% → {tm_v}"
    ind_n = item.get("indicator", "")
    if ind_n == "켈트너채널":
        sub_txt = f"EMA{item.get('kc_ema', 20)}/ATR{item.get('kc_atr', 20)}/x{item.get('kc_mult', 2.5):g}"
        return f"{ind_n}[{item.get('line_choice', '하단선')}] ({sub_txt}) {item.get('action_type', '터치')} → {item.get('timing', '터치 당일 종가')}"
    if ind_n == "엔벨로프":
        sub_txt = f"{item.get('env_period', 20)}일/{item.get('env_pct', 30.0):g}%"
        return f"{ind_n}[{item.get('line_choice', '하단선')}] ({sub_txt}) {item.get('action_type', '터치')} → {item.get('timing', '터치 당일 종가')}"
    sub_txt = f"{item.get('cci_period', 20)}일/{_cci_zone_label(item)}"
    return f"CCI ({sub_txt}) → {item.get('timing', '터치 당일 종가')}"


def format_sell_rule_item(item: dict) -> str:
    mode_s = item.get("mode", "익절 목표")
    ratio_s = float(item.get("ratio_pct", 0.0))
    if mode_s == "익절 목표":
        tp_s = float(item.get("tp_pct", 5.2))
        return f"비중 {ratio_s:.0f}% · 익절 +{tp_s:.1f}%"
    ind_n = item.get("indicator", "켈트너채널")
    if ind_n == "켈트너채널":
        sub_txt = f"EMA{item.get('kc_ema', 20)}/ATR{item.get('kc_atr', 20)}/x{item.get('kc_mult', 2.5):g}"
        desc_i = f"{ind_n}[{item.get('line_choice', '상단선')}] ({sub_txt}) {item.get('action_type', '터치')}"
    elif ind_n == "엔벨로프":
        sub_txt = f"{item.get('env_period', 20)}일/{item.get('env_pct', 30.0):g}%"
        desc_i = f"{ind_n}[{item.get('line_choice', '상단선')}] ({sub_txt}) {item.get('action_type', '터치')}"
    else:
        sub_txt = f"{item.get('cci_period', 20)}일/{_cci_zone_label(item)}"
        desc_i = f"CCI ({sub_txt})"
    return f"비중 {ratio_s:.0f}% · {desc_i} → {item.get('timing', '터치 당일 종가')}"


def _clean_pct_token(val: str) -> str:
    s = str(val).replace("%", "").strip()
    m = re.search(r"([+-]?\d+(?:\.\d+)?)", s)
    if not m:
        return s
    num = float(m.group(1))
    formatted = f"{num:g}"
    if formatted.startswith("+"):
        formatted = formatted[1:]
    if not formatted.startswith("-") and m.group(0).startswith("-"):
        formatted = f"-{formatted}"
    return formatted


def build_auto_strategy_name(
    buy1_rules: list[dict],
    buy2_rules: list[dict],
    buy3_rules: list[dict],
    sell1_rules: list[dict],
    sell2_rules: list[dict],
    sell3_rules: list[dict],
    s1_mode: str,
    s1_ratio: float,
    s1_tp: float,
    s2_mode: str,
    s2_ratio: float,
    s2_tp: float,
    s3_mode: str,
    s3_ratio: float,
    s3_tp: float,
    existing_names: set[str] | None = None,
) -> str:
    b1_ind = [r for r in buy1_rules if r.get("entry_type") != "평단가 하락"]
    if b1_ind:
        r0 = b1_ind[0]
        ind_n = r0.get("indicator", "")
        act_c = _act_abbr(r0.get("action_type", "터치"))
        tm_raw = r0.get("timing", "터치 당일 종가")
        tm_suffix = "" if tm_raw == "터치 당일 종가" else f"_{_timing_abbr(tm_raw)}"
        if ind_n == "켈트너채널":
            b1_str = f"KC{int(r0.get('kc_ema', 20))}_{_line_abbr(r0.get('line_choice', '하단선'))}_{act_c}{tm_suffix}"
        elif ind_n == "엔벨로프":
            b1_str = f"ENV{int(r0.get('env_period', 20))}_{_line_abbr(r0.get('line_choice', '하단선'))}_{act_c}{tm_suffix}"
        else:
            b1_str = f"{_cci_abbr(r0)}{tm_suffix}"
    else:
        b1_str = "NONE"

    extra_parts: list[str] = []
    seen_extra: set[str] = set()
    for extra_rules in (buy2_rules, buy3_rules):
        for r in extra_rules:
            if r.get("entry_type") == "평단가 하락":
                raw_drop = abs(float(r.get("drop_pct", 5.0)))
                token = f"-{raw_drop:g}"
            elif r.get("indicator") == "켈트너채널":
                token = f"KC_{_line_abbr(r.get('line_choice', '하단선'))}_{_act_abbr(r.get('action_type', '터치'))}"
            elif r.get("indicator") == "엔벨로프":
                token = f"ENV_{_line_abbr(r.get('line_choice', '하단선'))}_{_act_abbr(r.get('action_type', '터치'))}"
            elif r.get("indicator") == "CCI":
                token = _cci_abbr(r)
            else:
                continue
            token = token.replace("%", "")
            if token and token not in seen_extra:
                seen_extra.add(token)
                extra_parts.append(token)

    b_body = f"{b1_str}/{'/'.join(extra_parts)}" if extra_parts else b1_str
    b_body = b_body.replace("%", "")
    b_tag = f"[B:{b_body}]"

    s_parts: list[str] = []
    seen_sell: set[str] = set()
    for s_rules, s_md, s_rt, s_t in [
        (sell1_rules, s1_mode, s1_ratio, s1_tp),
        (sell2_rules, s2_mode, s2_ratio, s2_tp),
        (sell3_rules, s3_mode, s3_ratio, s3_tp),
    ]:
        if s_rules:
            for item in s_rules:
                rt_v = float(item.get("ratio_pct", s_rt))
                if rt_v <= 0:
                    continue
                md_v = item.get("mode", s_md)
                if md_v == "익절 목표":
                    tp_clean = _clean_pct_token(str(float(item.get("tp_pct", s_t))))
                    token = f"TP{tp_clean}"
                else:
                    ind_n = item.get("indicator", "KC")
                    act_c = _act_abbr(item.get("action_type", "터치"))
                    if ind_n == "켈트너채널":
                        token = f"KC_{_line_abbr(item.get('line_choice', '상단선'))}_{act_c}"
                    elif ind_n == "엔벨로프":
                        token = f"ENV_{_line_abbr(item.get('line_choice', '상단선'))}_{act_c}"
                    else:
                        token = _cci_abbr(item)
                token = token.replace("%", "")
                if token and token not in seen_sell:
                    seen_sell.add(token)
                    s_parts.append(token)
        elif s_rt > 0:
            if s_md == "익절 목표":
                tp_clean = _clean_pct_token(str(s_t))
                token = f"TP{tp_clean}"
            else:
                token = "IND"
            token = token.replace("%", "")
            if token and token not in seen_sell:
                seen_sell.add(token)
                s_parts.append(token)

    s_body = "/".join(s_parts).replace("%", "") if s_parts else "AUTO"
    s_tag = f"[S:{s_body}]"
    base_name = f"{b_tag} {s_tag}".replace("%", "")
    if not existing_names or base_name not in existing_names:
        return base_name
    idx = 2
    while f"{base_name}_#{idx}" in existing_names:
        idx += 1
    return f"{base_name}_#{idx}"


def render_buy_stage_builder(
    ref_index: pd.Index,
    ref_close: pd.Series,
    ref_df: pd.DataFrame,
    stage_num: int,
    prefix: str,
    target_key: str,
    amt_key: str,
    choice_key: str,
    drop_key: str,
    timing_key: str,
) -> tuple[str, float, float, str, pd.Series, pd.Series]:
    allow_avg_drop = stage_num >= 2
    choices = (
        ["선택 안 함", "평단가 하락", "켈트너채널", "엔벨로프", "CCI"]
        if allow_avg_drop
        else ["선택 안 함", "켈트너채널", "엔벨로프", "CCI"]
    )
    default_choice = st.session_state.get(choice_key, "선택 안 함")
    if default_choice not in choices:
        default_choice = "선택 안 함"

    cur_amt = float(st.session_state.get(amt_key, DEFAULT_BUY_AMT_KRW))
    cur_drop = float(st.session_state.get(drop_key, 5.0 if stage_num == 2 else 10.0))
    cur_drop_timing = st.session_state.get(timing_key, "터치 당일 종가")

    c_amt, c_sel = st.columns([1.15, 1.35])
    with c_amt:
        amt_val = float(
            st.number_input(
                "금액(원)",
                min_value=100_000.0,
                max_value=1_000_000_000.0,
                value=cur_amt,
                step=500_000.0,
                key=amt_key,
            )
        )
    with c_sel:
        selected_entry = st.selectbox(
            "진입기준",
            options=choices,
            index=choices.index(default_choice),
            key=choice_key,
        )

    sig = pd.Series(False, index=ref_index)
    exec_px_s = ref_close.copy()
    drop_val = cur_drop

    if selected_entry == "평단가 하락" and allow_avg_drop:
        d1, d2 = st.columns([1.0, 1.45])
        with d1:
            drop_val = float(
                st.number_input(
                    "하락률(%)",
                    min_value=0.1,
                    max_value=90.0,
                    value=cur_drop,
                    step=0.5,
                    key=drop_key,
                )
            )
        with d2:
            timing_opts = ["터치 당일 종가", "터치 다음날 시가", "터치 다음날 종가"]
            drop_timing_val = st.selectbox(
                "실행시점",
                timing_opts,
                index=timing_opts.index(cur_drop_timing if cur_drop_timing in timing_opts else "터치 당일 종가"),
                key=timing_key,
            )
        op_d = st.selectbox("연결", ["AND", "OR"], key=f"{prefix}_drop_op")
        if st.button("+ 조건 추가", key=f"{prefix}_add_drop_btn", use_container_width=True):
            st.session_state[target_key].append(
                {
                    "entry_type": "평단가 하락",
                    "drop_pct": float(drop_val),
                    "timing": drop_timing_val,
                    "op": op_d,
                }
            )
            st.rerun()

    elif selected_entry in ("켈트너채널", "엔벨로프", "CCI"):
        detail_payload: dict = {"entry_type": "지표", "indicator": selected_entry}
        if selected_entry == "켈트너채널":
            p1, p2, p3 = st.columns(3)
            with p1:
                kc_ema = st.number_input("EMA", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
            with p2:
                kc_atr = st.number_input("ATR", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
            with p3:
                kc_mult = st.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
            detail_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult)})
            l1, l2 = st.columns(2)
            with l1:
                line_choice = st.selectbox("기준선", ["하단선", "중심선", "상단선"], key=f"{prefix}_line")
            with l2:
                action_type = st.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            detail_payload.update({"line_choice": line_choice, "action_type": action_type})

        elif selected_entry == "엔벨로프":
            p1, p2 = st.columns(2)
            with p1:
                env_period = st.number_input("기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
            with p2:
                env_pct = st.number_input("배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
            detail_payload.update({"env_period": int(env_period), "env_pct": float(env_pct)})
            l1, l2 = st.columns(2)
            with l1:
                line_choice = st.selectbox("기준선", ["하단선", "중심선", "상단선"], key=f"{prefix}_line")
            with l2:
                action_type = st.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            detail_payload.update({"line_choice": line_choice, "action_type": action_type})

        else:
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            with p1:
                cci_period = st.number_input("CCI기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
            with p2:
                cci_dir = st.selectbox("구분", ["이하", "이상"], key=f"{prefix}_cci_dir")
            with p3:
                cci_thr = st.number_input("기준값", min_value=-1000.0, max_value=1000.0, value=-200.0, step=10.0, key=f"{prefix}_cci_thr")
            cci_zone_str = f"{float(cci_thr):g} {cci_dir}"
            detail_payload.update(
                {
                    "cci_period": int(cci_period),
                    "cci_dir": cci_dir,
                    "cci_threshold": float(cci_thr),
                    "cci_zone": cci_zone_str,
                    "line_choice": "하단선" if cci_dir == "이하" else "상단선",
                    "action_type": "터치",
                }
            )

        t1, t2 = st.columns([1.45, 1.0])
        with t1:
            timing = st.selectbox("실행시점", ["터치 당일 종가", "터치 다음날 시가", "터치 다음날 종가"], key=f"{prefix}_timing")
        with t2:
            op = st.selectbox("연결", ["AND", "OR"], key=f"{prefix}_op")

        if st.button("+ 조건 추가", key=f"{prefix}_add_btn", use_container_width=True):
            detail_payload.update({"timing": timing, "op": op})
            st.session_state[target_key].append(detail_payload)
            st.rerun()

    current_rules = st.session_state[target_key]
    if not current_rules:
        return "지표 조건으로 매수", amt_val, drop_val, "미설정", sig, exec_px_s
=======

        styles = [""] * len(row)
        col_list = list(row.index)
        for idx, col_name in enumerate(col_list):
            if col_name in ("판정", "손익률(%)"):
                if is_profit:
                    styles[idx] = (
                        "background-color: rgba(22, 163, 74, 0.24); "
                        "color: #4ade80; font-weight: 700;"
                    )
                elif is_loss:
                    styles[idx] = (
                        "background-color: rgba(220, 38, 38, 0.24); "
                        "color: #f87171; font-weight: 700;"
                    )
        return styles

    return (
        df_trades.style.apply(_row_style, axis=1)
        .format(
            {
                "투자금액(원)": "{:,.0f}",
                "평균진입가": "{:,.0f}",
                "청산가": "{:,.0f}",
                "보유기간(일)": "{:.0f}",
                "손익률(%)": "{:+.2f}%",
            }
        )
    )


def calc_metrics(trades_df: pd.DataFrame) -> dict[str, float | int]:
    if trades_df.empty:
        return {
            "total_trades": 0,
            "tp_count": 0,
            "sl_count": 0,
            "win_rate": 0.0,
            "cum_ret": 0.0,
            "avg_hold": 0.0,
            "mdd": 0.0,
            "payoff_ratio": 0.0,
        }

    total_trades = len(trades_df)
    tp_count = int((trades_df["판정"] == "익절").sum()) if "판정" in trades_df.columns else int((trades_df["손익률(%)"] > 0).sum())
    sl_count = int((trades_df["판정"] == "손절").sum()) if "판정" in trades_df.columns else int((trades_df["손익률(%)"] < 0).sum())
    win_rate = float((trades_df["손익률(%)"] > 0).mean() * 100.0)

    eq = (1.0 + trades_df["손익률(%)"] / 100.0).cumprod()
    cum_ret = float((eq.iloc[-1] - 1.0) * 100.0)
    peak = eq.cummax()
    dd = (eq / peak - 1.0) * 100.0
    mdd = float(dd.min()) if not dd.empty else 0.0

    wins = trades_df.loc[trades_df["손익률(%)"] > 0, "손익률(%)"]
    losses = trades_df.loc[trades_df["손익률(%)"] < 0, "손익률(%)"].abs()
    avg_win = float(wins.mean()) if not wins.empty else 0.0
    avg_loss = float(losses.mean()) if not losses.empty else 0.0
    payoff_ratio = (avg_win / avg_loss) if avg_loss > 0 else (avg_win if avg_win > 0 else 0.0)
    avg_hold = float(trades_df["보유기간(일)"].mean())

    return {
        "total_trades": total_trades,
        "tp_count": tp_count,
        "sl_count": sl_count,
        "win_rate": win_rate,
        "cum_ret": cum_ret,
        "avg_hold": avg_hold,
        "mdd": mdd,
        "payoff_ratio": payoff_ratio,
    }


def render_rule_builder(df: pd.DataFrame, prefix: str, target_key: str, default_price_hint: float) -> tuple[pd.Series, pd.Series, str]:
    c_ind, c_line, c_act = st.columns([1.5, 1.5, 1.5])
    with c_ind:
        ind = st.selectbox(
            "조건 정보 지표 선택",
            ["켈트너채널", "엔벨로프", "CCI"],
            key=f"{prefix}_ind",
        )
    with c_line:
        line_choice = st.selectbox(
            "기준선 선택",
            ["하단선", "중심선", "상단선"],
            key=f"{prefix}_line",
        )
    with c_act:
        action_type = st.selectbox(
            "터치 / 돌파",
            ["터치", "돌파"],
            key=f"{prefix}_act",
        )

    detail_payload: dict = {"indicator": ind, "line_choice": line_choice, "action_type": action_type}

    if ind == "켈트너채널":
        st.markdown("**켈트너채널 세부 정보**")
        p_c1, p_c2, p_c3 = st.columns(3)
        with p_c1:
            kc_ema = st.number_input("EMA 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
        with p_c2:
            kc_atr = st.number_input("ATR 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
        with p_c3:
            kc_mult = st.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
        detail_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult)})

    elif ind == "엔벨로프":
        st.markdown("**엔벨로프 세부 정보**")
        p_e1, p_e2 = st.columns(2)
        with p_e1:
            env_period = st.number_input("엔벨로프 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
        with p_e2:
            env_pct = st.number_input("엔벨로프 배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
        detail_payload.update({"env_period": int(env_period), "env_pct": float(env_pct)})

    else:
        st.markdown("**CCI 세부 정보**")
        p_i1, p_i2 = st.columns(2)
        with p_i1:
            cci_period = st.number_input("CCI 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
        with p_i2:
            cci_zone = st.selectbox("신호 방식(-200 이하 / 200 이상)", ["-200 이하", "200 이상"], key=f"{prefix}_cci_zone")
        detail_payload.update({"cci_period": int(cci_period), "cci_zone": cci_zone})

    c_t, c_pf, c_lp, c_op = st.columns([1.6, 1.7, 1.3, 1.1])
    with c_t:
        timing = st.selectbox(
            "실행 시점 선택",
            ["터치 당일 종가", "터치 다음날 시가", "터치 다음날 종가"],
            key=f"{prefix}_timing",
        )
    with c_pf:
        pf_mode = st.selectbox(
            "지정 가격 제한",
            ["조건 무관", "지정가 이하에서만 체결", "지정가 이상에서만 체결"],
            key=f"{prefix}_pf_mode",
        )
    with c_lp:
        lim_price = st.number_input(
            "지정 가격(원)",
            min_value=0.0,
            max_value=10000000.0,
            value=float(round(default_price_hint, 0)),
            step=100.0,
            disabled=(pf_mode == "조건 무관"),
            key=f"{prefix}_lim_price",
        )
    with c_op:
        op = st.selectbox("AND / OR", ["AND", "OR"], key=f"{prefix}_op")

    b1, b2, _ = st.columns([1.2, 1.3, 4.5])
    with b1:
        if st.button("+ 조건 추가", key=f"{prefix}_add_btn", use_container_width=True):
            detail_payload.update(
                {
                    "timing": timing,
                    "price_filter_mode": pf_mode,
                    "limit_price": float(lim_price),
                    "op": op,
                }
            )
            st.session_state[target_key].append(detail_payload)
            st.rerun()
    with b2:
        if st.button("조건 초기화", key=f"{prefix}_clr_btn", use_container_width=True):
            st.session_state[target_key] = []
            st.rerun()

    current_rules = st.session_state[target_key]
    if not current_rules:
        st.caption("추가된 조건이 없습니다.")
        return pd.Series(False, index=df.index), df["close"].copy(), "미설정"
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7

    remove_idx = None
    for idx_r, item in enumerate(current_rules):
        op_prefix = "" if idx_r == 0 else f"**{item.get('op', 'AND')}** · "
<<<<<<< HEAD
        rc1, rc2 = st.columns([3.6, 1.0])
        with rc1:
            st.caption(f"{idx_r + 1}. {op_prefix}{format_rule_item(item)}")
        with rc2:
            if st.button("삭제", key=f"{prefix}_del_{idx_r}", use_container_width=True):
                remove_idx = idx_r
=======
        ind_n = item.get("indicator", "")
        if ind_n == "켈트너채널":
            sub_txt = f"EMA {item.get('kc_ema', 20)}, ATR {item.get('kc_atr', 20)}, 배수 {item.get('kc_mult', 2.5):g}"
        elif ind_n == "엔벨로프":
            sub_txt = f"기간 {item.get('env_period', 20)}, 배수 {item.get('env_pct', 30.0):g}%"
        else:
            sub_txt = f"기간 {item.get('cci_period', 20)}, {item.get('cci_zone', '-200 이하')}"

        pf_txt = ""
        if item.get("price_filter_mode") != "조건 무관" and float(item.get("limit_price", 0.0)) > 0:
            pf_txt = f" | {item['price_filter_mode']}({float(item['limit_price']):,.0f}원)"

        line_txt = f" [{item.get('line_choice', '하단선')}]"
        desc = f"{op_prefix}**{ind_n}**{line_txt} ({sub_txt}) {item.get('action_type', '터치')} → *{item.get('timing', '터치 당일 종가')}*{pf_txt}"

        rc1, rc2 = st.columns([7.5, 1.0])
        with rc1:
            st.markdown(f"{idx_r + 1}. {desc}")
        with rc2:
            if st.button("삭제", key=f"{prefix}_del_{idx_r}"):
                remove_idx = idx_r

>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
    if remove_idx is not None:
        st.session_state[target_key].pop(remove_idx)
        st.rerun()

<<<<<<< HEAD
    if st.button("초기화", key=f"{prefix}_clr_btn", use_container_width=True):
        st.session_state[target_key] = []
        st.rerun()

    indicator_rules = [r for r in current_rules if r.get("entry_type") != "평단가 하락"]
    drop_rules = [r for r in current_rules if r.get("entry_type") == "평단가 하락"]

    if indicator_rules and ref_df is not None and not ref_df.empty:
        sig, exec_px_s, ind_expr = builtin_combine_rules(ref_df, indicator_rules)
    else:
        ind_expr = ""

    if drop_rules:
        last_d = drop_rules[-1]
        drop_val = float(last_d.get("drop_pct", drop_val))
        drop_expr = f"1차평단가 -{drop_val:.1f}% ({last_d.get('timing', '터치 당일 종가')})"
    else:
        drop_expr = ""

    if drop_expr and ind_expr:
        final_expr = f"{drop_expr} + {ind_expr}"
        final_mode = "1차 평단가 대비 하락률(%)"
    elif drop_expr:
        final_expr = drop_expr
        final_mode = "1차 평단가 대비 하락률(%)"
    else:
        final_expr = ind_expr or "미설정"
        final_mode = "지표 조건으로 매수"

    st.code(final_expr, language=None)
    return final_mode, amt_val, drop_val, final_expr, sig, exec_px_s


def render_sell_stage_builder(
    ref_index: pd.Index,
    ref_close: pd.Series,
    ref_df: pd.DataFrame,
    prefix: str,
    target_key: str,
    default_mode: str,
    default_ratio: float,
    default_tp: float,
    mode_key: str,
    ratio_key: str,
    tp_key: str,
) -> tuple[str, float, float, pd.Series, pd.Series, str]:
    cur_mode = st.session_state.get(mode_key, default_mode)
    if cur_mode not in ("익절 목표", "지표 목표"):
        cur_mode = "익절 목표"
    cur_ratio = float(st.session_state.get(ratio_key, default_ratio))
    cur_tp = float(st.session_state.get(tp_key, default_tp))

    sm, sr, stp = st.columns([1.2, 1.0, 1.1])
    with sm:
        sell_mode = st.selectbox("매도기준", ["익절 목표", "지표 목표"], index=0 if cur_mode == "익절 목표" else 1, key=mode_key)
    with sr:
        sell_ratio = float(st.number_input("비중(%)", min_value=0.0, max_value=100.0, value=cur_ratio, step=5.0, key=ratio_key))
    with stp:
        if sell_mode == "익절 목표":
            sell_tp = float(st.number_input("익절목표(%)", min_value=0.1, max_value=200.0, value=cur_tp, step=0.1, key=tp_key))
        else:
            sell_tp = cur_tp

    ind_sig = pd.Series(False, index=ref_index)
    ind_px = ref_close.copy()
    ind_payload: dict = {}

    if sell_mode == "지표 목표":
        r1_1, r1_2, r1_3 = st.columns(3)
        with r1_1:
            ind = st.selectbox("지표", ["켈트너채널", "엔벨로프", "CCI"], key=f"{prefix}_ind")
        with r1_2:
            line_choice = st.selectbox("기준선", ["상단선", "중심선", "하단선"], key=f"{prefix}_line")
        with r1_3:
            action_type = st.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
        ind_payload = {"indicator": ind, "line_choice": line_choice, "action_type": action_type}

        if ind == "켈트너채널":
            p1, p2, p3 = st.columns(3)
            with p1:
                kc_ema = st.number_input("EMA", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
            with p2:
                kc_atr = st.number_input("ATR", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
            with p3:
                kc_mult = st.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
            ind_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult)})
        elif ind == "엔벨로프":
            p1, p2 = st.columns(2)
            with p1:
                env_period = st.number_input("기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
            with p2:
                env_pct = st.number_input("배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
            ind_payload.update({"env_period": int(env_period), "env_pct": float(env_pct)})
        else:
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            with p1:
                cci_period = st.number_input("CCI기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
            with p2:
                cci_dir = st.selectbox("구분", ["이상", "이하"], key=f"{prefix}_cci_dir")
            with p3:
                cci_thr = st.number_input("기준값", min_value=-1000.0, max_value=1000.0, value=200.0, step=10.0, key=f"{prefix}_cci_thr")
            cci_zone_str = f"{float(cci_thr):g} {cci_dir}"
            ind_payload.update(
                {
                    "cci_period": int(cci_period),
                    "cci_dir": cci_dir,
                    "cci_threshold": float(cci_thr),
                    "cci_zone": cci_zone_str,
                }
            )

        t1, t2 = st.columns([1.4, 1.0])
        with t1:
            timing = st.selectbox("실행시점", ["터치 당일 종가", "터치 다음날 시가", "터치 다음날 종가"], key=f"{prefix}_timing")
        with t2:
            op = st.selectbox("연결", ["AND", "OR"], key=f"{prefix}_op")
        ind_payload.update({"timing": timing, "op": op})

    if st.button("+ 매도 조건 추가", key=f"{prefix}_add_sell_btn", use_container_width=True):
        entry_item = {
            "mode": sell_mode,
            "ratio_pct": float(sell_ratio),
            "tp_pct": float(sell_tp),
        }
        if sell_mode == "지표 목표":
            entry_item.update(ind_payload)
        st.session_state[target_key].append(entry_item)
        st.rerun()

    saved_sell_rules = st.session_state[target_key]
    if saved_sell_rules:
        remove_idx = None
        for idx_r, item in enumerate(saved_sell_rules):
            op_prefix = "" if idx_r == 0 else f"**{item.get('op', 'AND')}** · "
            rc1, rc2 = st.columns([3.6, 1.0])
            with rc1:
                st.caption(f"{idx_r + 1}. {op_prefix}{format_sell_rule_item(item)}")
            with rc2:
                if st.button("삭제", key=f"{prefix}_del_{idx_r}", use_container_width=True):
                    remove_idx = idx_r
        if remove_idx is not None:
            st.session_state[target_key].pop(remove_idx)
            st.rerun()

        if st.button("초기화", key=f"{prefix}_clr_btn", use_container_width=True):
            st.session_state[target_key] = []
            st.rerun()

        last_rule = saved_sell_rules[-1]
        eff_mode = last_rule.get("mode", sell_mode)
        eff_ratio = float(last_rule.get("ratio_pct", sell_ratio))
        eff_tp = float(last_rule.get("tp_pct", sell_tp))
        ind_items = [r for r in saved_sell_rules if r.get("mode") == "지표 목표"]
        if ind_items and ref_df is not None and not ref_df.empty:
            ind_sig, ind_px, ind_expr = builtin_combine_rules(ref_df, ind_items)
        else:
            ind_expr = ""
        summary_line = " / ".join(format_sell_rule_item(r) for r in saved_sell_rules)
        st.code(summary_line, language=None)
        return eff_mode, eff_ratio, eff_tp, ind_sig, ind_px, ind_expr or summary_line

    if sell_mode == "지표 목표" and ind_payload and ref_df is not None and not ref_df.empty:
        ind_sig, ind_px, ind_expr = builtin_combine_rules(ref_df, [ind_payload])
        return sell_mode, sell_ratio, sell_tp, ind_sig, ind_px, ind_expr

    return sell_mode, sell_ratio, sell_tp, ind_sig, ind_px, ""


def init_backtest_state() -> None:
    if "saved_strategies" not in st.session_state:
        st.session_state["saved_strategies"] = builtin_load_strategies()

    for k_name in [
        "bt_buy1_rules",
        "bt_buy2_rules",
        "bt_buy3_rules",
        "bt_sell1_rules",
        "bt_sell2_rules",
        "bt_sell3_rules",
    ]:
        if k_name not in st.session_state:
            st.session_state[k_name] = []

    defaults = {
        "bt_buy1_amt": DEFAULT_BUY_AMT_KRW,
        "bt_buy1_choice": "선택 안 함",
        "bt_buy2_choice": "선택 안 함",
        "bt_buy2_mode": "지표 조건으로 매수",
        "bt_buy2_amt": DEFAULT_BUY_AMT_KRW,
        "bt_buy2_drop": 5.0,
        "bt_buy2_drop_timing": "터치 당일 종가",
        "bt_buy3_choice": "선택 안 함",
        "bt_buy3_mode": "지표 조건으로 매수",
        "bt_buy3_amt": DEFAULT_BUY_AMT_KRW,
        "bt_buy3_drop": 10.0,
        "bt_buy3_drop_timing": "터치 당일 종가",
        "bt_sell1_mode": "익절 목표",
        "bt_sell1_ratio": 100.0,
        "bt_sell1_tp": 5.2,
        "bt_sell2_mode": "익절 목표",
        "bt_sell2_ratio": 0.0,
        "bt_sell2_tp": 10.0,
        "bt_sell3_mode": "익절 목표",
        "bt_sell3_ratio": 0.0,
        "bt_sell3_tp": 15.0,
        "bt_use_tp": True,
        "bt_tp_pct": 5.2,
        "bt_use_sl": True,
        "bt_sl_pct": 10.0,
        "bt_use_max_hold": True,
        "bt_max_hold": 10,
        "bt_loaded_strat_name": "",
        "bt_selected_detail_ticker": "",
    }
    for d_k, d_v in defaults.items():
        if d_k not in st.session_state:
            st.session_state[d_k] = d_v


def load_backtest_payload_into_state(payload: dict) -> None:
    if not payload:
        return
    for r_k in [
        "bt_buy1_rules",
        "bt_buy2_rules",
        "bt_buy3_rules",
        "bt_sell1_rules",
        "bt_sell2_rules",
        "bt_sell3_rules",
    ]:
        st.session_state[r_k] = list(payload.get(r_k, []))

    state_updates = {
        "bt_buy1_amt": float(payload.get("bt_buy1_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy1_choice": payload.get("bt_buy1_choice", "선택 안 함"),
        "bt_buy2_choice": payload.get("bt_buy2_choice", "선택 안 함"),
        "bt_buy2_mode": payload.get("bt_buy2_mode", "지표 조건으로 매수"),
        "bt_buy2_amt": float(payload.get("bt_buy2_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy2_drop": float(payload.get("bt_buy2_drop", 5.0)),
        "bt_buy2_drop_timing": payload.get("bt_buy2_drop_timing", "터치 당일 종가"),
        "bt_buy3_choice": payload.get("bt_buy3_choice", "선택 안 함"),
        "bt_buy3_mode": payload.get("bt_buy3_mode", "지표 조건으로 매수"),
        "bt_buy3_amt": float(payload.get("bt_buy3_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy3_drop": float(payload.get("bt_buy3_drop", 10.0)),
        "bt_buy3_drop_timing": payload.get("bt_buy3_drop_timing", "터치 당일 종가"),
        "bt_sell1_mode": payload.get("bt_sell1_mode", "익절 목표"),
        "bt_sell1_ratio": float(payload.get("bt_sell1_ratio", 100.0)),
        "bt_sell1_tp": float(payload.get("bt_sell1_tp", 5.2)),
        "bt_sell2_mode": payload.get("bt_sell2_mode", "익절 목표"),
        "bt_sell2_ratio": float(payload.get("bt_sell2_ratio", 0.0)),
        "bt_sell2_tp": float(payload.get("bt_sell2_tp", 10.0)),
        "bt_sell3_mode": payload.get("bt_sell3_mode", "익절 목표"),
        "bt_sell3_ratio": float(payload.get("bt_sell3_ratio", 0.0)),
        "bt_sell3_tp": float(payload.get("bt_sell3_tp", 15.0)),
        "bt_use_tp": bool(payload.get("bt_use_tp", True)),
        "bt_tp_pct": float(payload.get("bt_tp_pct", 5.2)),
        "bt_use_sl": bool(payload.get("bt_use_sl", True)),
        "bt_sl_pct": float(payload.get("bt_sl_pct", 10.0)),
        "bt_use_max_hold": bool(payload.get("bt_use_max_hold", True)),
        "bt_max_hold": int(payload.get("bt_max_hold", 10)),
    }
    for k_u, v_u in state_updates.items():
        st.session_state[k_u] = v_u


# ==========================================================
# [1. 지수분석]
# ==========================================================
if active_tab == "지수분석":
    left_c, right_c = st.columns([1.35, 3.15], gap="large")
    all_idx_labels = [s["label"] for s in INDEX_UNIVERSE]
    idx_map = {s["label"]: s for s in INDEX_UNIVERSE}

    with left_c:
        with st.expander("1. 지수 목록 및 정렬 설정", expanded=True):
            s_dt = st.date_input("시작일", value=date(2020, 1, 1), key="idx_s_dt")
            e_dt = st.date_input("마감일", value=date.today(), key="idx_e_dt")
            group_filter = st.selectbox(
                "시장/그룹 필터",
                options=["전체", "국내증시", "해외증시", "거시·원자재", "암호화폐"],
                index=0,
                key="idx_group_filter",
            )
            sort_metric = st.selectbox(
                "정렬 기준",
                options=[
                    "전일등락률(%)",
                    "기간수익률(%)",
                    "현포인트",
                    "전고점대비(%)",
                    "MDD(%)",
                    "MA20이격(%)",
                    "MA200이격(%)",
                    "지수명",
                ],
                index=0,
                key="idx_sort_metric",
            )
            sort_order = st.radio(
                "정렬 방향",
                options=["내림차순", "오름차순"],
                index=0,
                horizontal=True,
                key="idx_sort_order",
            )
            ma_base_p = st.selectbox(
                "기준 이평선",
                options=[20, 60, 150, 200],
                index=0,
                format_func=lambda x: f"MA{x}",
                key="idx_ma_base",
            )
            picked_lbl = st.selectbox(
                "상세 분석 지수",
                options=all_idx_labels,
                index=0,
                key="idx_sel_lbl",
            )
            chart_cols = st.multiselect(
                "차트 표시선",
                options=["지수", "MA20", "MA60", "MA150", "MA200"],
                default=["지수", "MA20", "MA60", "MA200"],
                key="idx_cols",
            )

    s_str = s_dt.strftime("%Y-%m-%d")
    e_str = (e_dt + timedelta(days=1)).strftime("%Y-%m-%d")

    summary_rows: list[dict[str, Any]] = []
    for spec in INDEX_UNIVERSE:
        if group_filter != "전체" and spec["group"] != group_filter:
            continue
        df_tmp = load_ohlcv_cached(spec["yf_ticker"], s_str, e_str)
        if df_tmp is None or df_tmp.empty:
            continue
        c_s = df_tmp["close"].astype(float)
        cur_v = float(c_s.iloc[-1])
        prev_v = float(c_s.iloc[-2]) if len(c_s) >= 2 else cur_v
        first_v = float(c_s.iloc[0])
        peak_v = float(c_s.cummax().iloc[-1])

        d1_pct = ((cur_v / prev_v) - 1.0) * 100.0 if prev_v else 0.0
        p_pct = ((cur_v / first_v) - 1.0) * 100.0 if first_v else 0.0
        hi_pct = ((cur_v / peak_v) - 1.0) * 100.0 if peak_v else 0.0
        dd_series = ((c_s / c_s.cummax()) - 1.0) * 100.0
        mdd_val = float(dd_series.min()) if len(dd_series) > 0 else 0.0

        ma20_v = float(c_s.rolling(20, min_periods=1).mean().iloc[-1])
        ma60_v = float(c_s.rolling(60, min_periods=1).mean().iloc[-1])
        ma150_v = float(c_s.rolling(150, min_periods=1).mean().iloc[-1])
        ma200_v = float(c_s.rolling(200, min_periods=1).mean().iloc[-1])

        d20_pct = ((cur_v / ma20_v) - 1.0) * 100.0 if ma20_v else 0.0
        d200_pct = ((cur_v / ma200_v) - 1.0) * 100.0 if ma200_v else 0.0

        if cur_v >= ma20_v >= ma60_v >= ma200_v:
            align_lbl = "정배열"
        elif cur_v <= ma20_v <= ma60_v <= ma200_v:
            align_lbl = "역배열"
        else:
            align_lbl = "혼조"

        summary_rows.append(
            {
                "지수명": spec["label"],
                "구분": spec["group"],
                "현포인트": round(cur_v, 2),
                "전일등락률(%)": round(d1_pct, 2),
                "기간수익률(%)": round(p_pct, 2),
                "전고점대비(%)": round(hi_pct, 2),
                "MDD(%)": round(mdd_val, 2),
                "MA20이격(%)": round(d20_pct, 2),
                "MA200이격(%)": round(d200_pct, 2),
                "이평배열": align_lbl,
                "_ma20": ma20_v,
                "_ma60": ma60_v,
                "_ma150": ma150_v,
                "_ma200": ma200_v,
                "_peak": peak_v,
            }
        )

    summary_df = pd.DataFrame(summary_rows)
    if not summary_df.empty:
        ascending_flag = sort_order == "오름차순"
        summary_df = summary_df.sort_values(by=sort_metric, ascending=ascending_flag).reset_index(drop=True)

    with left_c:
        with st.expander("2. 전체 인덱스 정렬 리스트", expanded=True):
            if not summary_df.empty:
                st.caption(f"정렬: {sort_metric} ({sort_order}) · {len(summary_df)}개 지수")
                st.dataframe(
                    summary_df[["지수명", "현포인트", "전일등락률(%)", "전고점대비(%)", "MDD(%)"]],
                    use_container_width=True,
                    hide_index=True,
                    height=330,
                )
            else:
                st.caption("표시할 지수 데이터가 없습니다.")

    spec = idx_map[picked_lbl]
    df_i = load_ohlcv_cached(spec["yf_ticker"], s_str, e_str)
    picked_row = (
        summary_df[summary_df["지수명"] == picked_lbl].iloc[0]
        if not summary_df.empty and (summary_df["지수명"] == picked_lbl).any()
        else None
    )

    with right_c:
        with st.expander(f"전체 지수 비교 ({sort_metric} · {sort_order})", expanded=True):
            if not summary_df.empty:
                show_idx_cols = [
                    "지수명",
                    "구분",
                    "현포인트",
                    "전일등락률(%)",
                    "기간수익률(%)",
                    "전고점대비(%)",
                    "MDD(%)",
                    "MA20이격(%)",
                    "MA200이격(%)",
                    "이평배열",
                ]
                st.dataframe(
                    style_index_analysis_table(summary_df[show_idx_cols]),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("전체 지수 요약 데이터가 없습니다.")

        with st.expander(f"{picked_lbl} ({spec['group']}) · 이평선(MA{ma_base_p}) 기준 분석 및 차트", expanded=True):
            if df_i is not None and not df_i.empty and picked_row is not None:
                cur_p = float(picked_row["현포인트"])
                d1_p = float(picked_row["전일등락률(%)"])
                hi_p = float(picked_row["전고점대비(%)"])
                mdd_p = float(picked_row["MDD(%)"])
                base_ma_val = float(picked_row[f"_ma{int(ma_base_p)}"])
                ma_gap_pct = ((cur_p / base_ma_val) - 1.0) * 100.0 if base_ma_val else 0.0
                ma_pos_txt = f"MA{int(ma_base_p)} 상회 ({ma_gap_pct:+.2f}%)" if cur_p >= base_ma_val else f"MA{int(ma_base_p)} 하회 ({ma_gap_pct:+.2f}%)"

                st.markdown(
                    f'<div class="lk-kpi-grid">'
                    f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">현포인트</div><div class="lk-kpi-num">{cur_p:,.2f}</div></div>'
                    f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">전일등락률</div><div class="lk-kpi-num {"lk-pos" if d1_p >= 0 else "lk-neg"}">{d1_p:+.2f}%</div></div>'
                    f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">전고점 대비</div><div class="lk-kpi-num {"lk-pos" if hi_p >= -3.0 else "lk-neg"}">{hi_p:+.2f}%</div></div>'
                    f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">MDD</div><div class="lk-kpi-num lk-neg">{mdd_p:+.2f}%</div></div>'
                    f'</div>'
                    f'<div class="lk-footnote">기준 이평선(MA{int(ma_base_p)}): {base_ma_val:,.2f} · {ma_pos_txt} · 이평배열: {picked_row["이평배열"]} · 기간수익률: {float(picked_row["기간수익률(%)"]):+.2f}%</div>',
                    unsafe_allow_html=True,
                )

                work = pd.DataFrame(index=df_i.index)
                work["지수"] = df_i["close"].astype(float)
                for ma_p in (20, 60, 150, 200):
                    work[f"MA{ma_p}"] = work["지수"].rolling(ma_p, min_periods=1).mean()
                use_c = [c for c in chart_cols if c in work.columns]
                if use_c:
                    st.line_chart(work[use_c])
                tbl = work.reset_index().rename(columns={"index": "일자"}).sort_values("일자", ascending=False)
                st.dataframe(tbl.head(60), use_container_width=True, hide_index=True)
            else:
                st.info("선택한 지수 데이터를 불러오지 못했습니다.")


# ==========================================================
# [2. 주도주분석]
# ==========================================================
elif active_tab == "주도주분석":
    left_c, right_c = st.columns([1.3, 3.2], gap="large")
    stocks = get_stocks_cached()
    with left_c:
        with st.expander("주도주 조건 설정", expanded=True):
            mkt_sel = st.selectbox("시장", options=["전체", "KOSPI", "KOSDAQ"], key="ld_mkt")
            days_n = st.slider("조회 기간(일)", min_value=10, max_value=120, value=30, step=5, key="ld_days")

    s_str = (date.today() - timedelta(days=int(days_n) + 25)).strftime("%Y-%m-%d")
    e_str = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    rows = []
    for code, name, mkt in stocks:
        if mkt_sel != "전체" and mkt != mkt_sel:
            continue
        df_s = load_ohlcv_cached(code, s_str, e_str)
        if df_s is None or len(df_s) < 2:
            continue
        c_now = float(df_s["close"].iloc[-1])
        c_prev = float(df_s["close"].iloc[-2])
        chg_1d = ((c_now / c_prev) - 1.0) * 100.0 if c_prev else 0.0
        base_i = max(0, len(df_s) - int(days_n))
        c_base = float(df_s["close"].iloc[base_i])
        ret_n = ((c_now / c_base) - 1.0) * 100.0 if c_base else 0.0
        rows.append(
            {
                "종목코드": code,
                "종목명": name,
                "시장": mkt,
                "현재가": round(c_now, 2),
                "전일대비(%)": round(chg_1d, 2),
                f"{days_n}일수익률(%)": round(ret_n, 2),
            }
        )

    with right_c:
        with st.expander("주도주 분석 결과", expanded=True):
            if rows:
                st.dataframe(
                    pd.DataFrame(rows).sort_values(by="전일대비(%)", ascending=False).reset_index(drop=True),
                    use_container_width=True,
                    hide_index=True,
                )
            else:
                st.info("표시할 주도주 데이터가 없습니다.")

# ==========================================================
# [3. 백테스트]
# ==========================================================
elif active_tab == "백테스트":
    init_backtest_state()
    bt_side, bt_main = st.columns([1.42, 3.08], gap="large")

    saved_map = st.session_state.setdefault("saved_strategies", {})
    saved_names = sorted(list(saved_map.keys()))

    stock_items_all = list(DEFAULT_STOCK_UNIVERSE)

    def _normalize_sector_group(raw_sec: str) -> str:
        s = str(raw_sec or "").strip()
        if "반도체" in s:
            return "반도체"
        if "바이오" in s or "제약" in s:
            return "제약바이오"
        if "2차전지" in s or "전지" in s:
            return "2차전지"
        if "로봇" in s:
            return "로봇"
        if "건설" in s:
            return "건설"
        return s if s else "기타"

    def _calc_kc_lower_target(df_s: pd.DataFrame, rules: list[dict]) -> float | None:
        """1차 매수 규칙에 KC/켈트너 하단선 조건이 있으면 최신 봉 기준 하단선 값을 산출."""
        if df_s is None or df_s.empty or "close" not in df_s.columns:
            return None
        ema_len = 20
        atr_len = 20
        mult = 2.5
        has_kc = False
        for r in (rules or []):
            txt = str(r)
            if "KC" in txt or "켈트너" in txt or "Keltner" in txt:
                has_kc = True
                for k in ("ema_len", "ma_len", "length", "period"):
                    if k in r and r[k]:
                        try:
                            ema_len = int(r[k])
                            break
                        except Exception:
                            pass
                for k in ("atr_len", "atr_period", "mult", "multiplier", "factor"):
                    if k in r and r[k]:
                        try:
                            val = float(r[k])
                            if k in ("mult", "multiplier", "factor"):
                                mult = val
                            else:
                                atr_len = int(val)
                        except Exception:
                            pass
        if not has_kc or len(df_s) < max(ema_len, atr_len):
            return None

        close_s = df_s["close"].astype(float)
        high_s = df_s["high"].astype(float) if "high" in df_s.columns else close_s
        low_s = df_s["low"].astype(float) if "low" in df_s.columns else close_s

        mid = close_s.ewm(span=max(1, ema_len), adjust=False).mean()
        prev_close = close_s.shift(1)
        tr = pd.concat(
            [
                (high_s - low_s).abs(),
                (high_s - prev_close).abs(),
                (low_s - prev_close).abs(),
            ],
            axis=1,
        ).max(axis=1)
        atr = tr.rolling(max(1, atr_len)).mean()
        lower = mid - mult * atr
        val_last = float(lower.iloc[-1])
        return val_last if pd.notna(val_last) and val_last > 0 else None

    def _infer_stock_status_and_gap(
        df_s: pd.DataFrame,
        enriched_s: pd.DataFrame | None,
        buy1_rules: list[dict],
    ) -> tuple[str, str, float]:
        """(상태, 괴리율 텍스트, 정렬용 거리값(%)) 반환."""
        last_close = float(df_s["close"].iloc[-1]) if (df_s is not None and not df_s.empty and "close" in df_s.columns) else 0.0
        kc_lower = _calc_kc_lower_target(df_s, buy1_rules)

        status = "매수대기"
        if enriched_s is not None and not enriched_s.empty:
            last_tr = enriched_s.iloc[-1]
            exit_col = next((c for c in ["청산일", "매도일", "exit_date", "판정"] if c in enriched_s.columns), None)
            stage_col = next((c for c in ["매수차수", "진입차수", "차수", "stage"] if c in enriched_s.columns), None)
            is_open = False
            if exit_col is not None:
                v_ex = last_tr.get(exit_col)
                if pd.isna(v_ex) or str(v_ex).strip() in ("", "미청산", "보유중", "None", "nan"):
                    is_open = True
            if is_open:
                st_num = 1
                if stage_col is not None:
                    try:
                        st_num = int(float(last_tr.get(stage_col, 1)))
                    except Exception:
                        st_num = 1
                if st_num <= 1:
                    status = "보유중 (2차 매수대기)"
                elif st_num == 2:
                    status = "보유중 (3차 매수대기)"
                else:
                    status = "보유중 (청산대기)"

        if kc_lower is not None and last_close > 0:
            gap_pct = ((kc_lower - last_close) / last_close) * 100.0
            if status == "매수대기" and gap_pct >= 0:
                status = "매수 신호"
            gap_label = f"{gap_pct:+.1f}% ({kc_lower:,.0f})"
            return status, gap_label, round(gap_pct, 2)

        return status, "지표 대기", 999.0

    def _style_bt_result_table(df_in: pd.DataFrame):
        base_styled = style_vertical_stock_table(df_in)
        target_df = base_styled.data if hasattr(base_styled, "data") else df_in

        def _row_status_style(row: pd.Series) -> list[str]:
            st_val = str(row.get("상태", "")).strip()
            css_val = ""
            if st_val == "매수 신호":
                css_val = "color: #fbbf24; font-weight: 700;"
            elif st_val.startswith("보유중"):
                css_val = "color: #38bdf8; font-weight: 700;"
            return [css_val if col == "상태" else "" for col in row.index]

        if "상태" in target_df.columns:
            if hasattr(base_styled, "apply"):
                return base_styled.apply(_row_status_style, axis=1)
            return target_df.style.apply(_row_status_style, axis=1)
        return base_styled

    start_date_val = st.session_state.get("bt_start_date", date(2020, 1, 1))
    end_date_val = st.session_state.get("bt_end_date", date(2026, 12, 17))
    ref_df = load_ohlcv_cached(
        "005930",
        start_date_val.strftime("%Y-%m-%d"),
        (end_date_val + timedelta(days=1)).strftime("%Y-%m-%d"),
    )
    if ref_df is not None and not ref_df.empty:
        ref_index = ref_df.index
        ref_close = ref_df["close"].astype(float)
    else:
        ref_index = pd.date_range(start_date_val, periods=20, freq="B")
        ref_close = pd.Series(70000.0, index=ref_index)

    with bt_side:
        with st.expander("1. 전략 불러오기", expanded=True):
            st_tab_create, st_tab_load = st.tabs(["전략 생성", "전략 불러오기"])

            with st_tab_create:
                n_col, s_col = st.columns([2.35, 0.95], vertical_alignment="bottom")
                with n_col:
                    new_strat_name = st.text_input(
                        "전략 이름",
                        value="",
                        placeholder="비워두면 조건 기반 자동 생성",
                        key="new_strategy_name_input",
                    ).strip()
                with s_col:
                    save_clicked = st.button("저장", key="save_strategy_btn", use_container_width=True)

                if save_clicked:
                    auto_name = build_auto_strategy_name(
                        buy1_rules=st.session_state.get("bt_buy1_rules", []),
                        buy2_rules=st.session_state.get("bt_buy2_rules", []),
                        buy3_rules=st.session_state.get("bt_buy3_rules", []),
                        sell1_rules=st.session_state.get("bt_sell1_rules", []),
                        sell2_rules=st.session_state.get("bt_sell2_rules", []),
                        sell3_rules=st.session_state.get("bt_sell3_rules", []),
                        s1_mode=st.session_state.get("bt_sell1_mode", "익절 목표"),
                        s1_ratio=float(st.session_state.get("bt_sell1_ratio", 100.0)),
                        s1_tp=float(st.session_state.get("bt_sell1_tp", 5.2)),
                        s2_mode=st.session_state.get("bt_sell2_mode", "익절 목표"),
                        s2_ratio=float(st.session_state.get("bt_sell2_ratio", 0.0)),
                        s2_tp=float(st.session_state.get("bt_sell2_tp", 10.0)),
                        s3_mode=st.session_state.get("bt_sell3_mode", "익절 목표"),
                        s3_ratio=float(st.session_state.get("bt_sell3_ratio", 0.0)),
                        s3_tp=float(st.session_state.get("bt_sell3_tp", 15.0)),
                        existing_names=set(saved_map.keys()),
                    )
                    final_strat_name = new_strat_name if new_strat_name else auto_name
                    payload = {
                        "bt_buy1_rules": list(st.session_state.get("bt_buy1_rules", [])),
                        "bt_buy2_rules": list(st.session_state.get("bt_buy2_rules", [])),
                        "bt_buy3_rules": list(st.session_state.get("bt_buy3_rules", [])),
                        "bt_sell1_rules": list(st.session_state.get("bt_sell1_rules", [])),
                        "bt_sell2_rules": list(st.session_state.get("bt_sell2_rules", [])),
                        "bt_sell3_rules": list(st.session_state.get("bt_sell3_rules", [])),
                        "bt_buy1_amt": float(st.session_state.get("bt_buy1_amt", DEFAULT_BUY_AMT_KRW)),
                        "bt_buy1_choice": st.session_state.get("bt_buy1_choice", "선택 안 함"),
                        "bt_buy2_choice": st.session_state.get("bt_buy2_choice", "선택 안 함"),
                        "bt_buy2_mode": st.session_state.get("bt_buy2_mode", "지표 조건으로 매수"),
                        "bt_buy2_amt": float(st.session_state.get("bt_buy2_amt", DEFAULT_BUY_AMT_KRW)),
                        "bt_buy2_drop": float(st.session_state.get("bt_buy2_drop", 5.0)),
                        "bt_buy2_drop_timing": st.session_state.get("bt_buy2_drop_timing", "터치 당일 종가"),
                        "bt_buy3_choice": st.session_state.get("bt_buy3_choice", "선택 안 함"),
                        "bt_buy3_mode": st.session_state.get("bt_buy3_mode", "지표 조건으로 매수"),
                        "bt_buy3_amt": float(st.session_state.get("bt_buy3_amt", DEFAULT_BUY_AMT_KRW)),
                        "bt_buy3_drop": float(st.session_state.get("bt_buy3_drop", 10.0)),
                        "bt_buy3_drop_timing": st.session_state.get("bt_buy3_drop_timing", "터치 당일 종가"),
                        "bt_sell1_mode": st.session_state.get("bt_sell1_mode", "익절 목표"),
                        "bt_sell1_ratio": float(st.session_state.get("bt_sell1_ratio", 100.0)),
                        "bt_sell1_tp": float(st.session_state.get("bt_sell1_tp", 5.2)),
                        "bt_sell2_mode": st.session_state.get("bt_sell2_mode", "익절 목표"),
                        "bt_sell2_ratio": float(st.session_state.get("bt_sell2_ratio", 0.0)),
                        "bt_sell2_tp": float(st.session_state.get("bt_sell2_tp", 10.0)),
                        "bt_sell3_mode": st.session_state.get("bt_sell3_mode", "익절 목표"),
                        "bt_sell3_ratio": float(st.session_state.get("bt_sell3_ratio", 0.0)),
                        "bt_sell3_tp": float(st.session_state.get("bt_sell3_tp", 15.0)),
=======
    sig, exec_px_s, expr_str = combine_rules(df, current_rules)
    st.code(expr_str, language=None)
    return sig, exec_px_s, expr_str


def render_buy_tranche(
    df: pd.DataFrame,
    stage_label: str,
    prefix: str,
    target_key: str,
    default_amount_krw: float,
    default_drop_pct: float,
    default_price_hint: float,
    allow_drop_mode: bool = False,
    allow_toggle: bool = False,
    force_disabled: bool = False,
) -> dict:
    if allow_toggle:
        h_title, h_radio = st.columns([1.4, 2.6])
        with h_title:
            st.markdown(f'<p class="lk-inline-title">{stage_label}</p>', unsafe_allow_html=True)
        with h_radio:
            if force_disabled:
                st.radio(
                    f"{stage_label}_toggle",
                    ["사용함", "사용 안함"],
                    index=1,
                    horizontal=True,
                    disabled=True,
                    label_visibility="collapsed",
                    key=f"{prefix}_use_radio_locked",
                )
                return {
                    "enabled": False,
                    "has_rules": False,
                    "mode": "지표 조건으로 매수",
                    "drop_pct": float(default_drop_pct),
                    "amount_krw": 0.0,
                    "signal": pd.Series(False, index=df.index),
                    "exec_price": df["close"].copy(),
                    "summary": "사용 안함",
                }

            use_choice = st.radio(
                f"{stage_label}_toggle",
                ["사용함", "사용 안함"],
                index=0,
                horizontal=True,
                label_visibility="collapsed",
                key=f"{prefix}_use_radio",
            )
            if use_choice == "사용 안함":
                return {
                    "enabled": False,
                    "has_rules": False,
                    "mode": "지표 조건으로 매수",
                    "drop_pct": float(default_drop_pct),
                    "amount_krw": 0.0,
                    "signal": pd.Series(False, index=df.index),
                    "exec_price": df["close"].copy(),
                    "summary": "사용 안함",
                }
    else:
        st.subheader(stage_label)

    if allow_drop_mode:
        m_col, a_col = st.columns([2.2, 1.4])
        with m_col:
            buy_mode = st.radio(
                f"{stage_label} 진입 기준",
                ["지표 조건으로 매수", "1차 평단가 대비 하락률(%)"],
                horizontal=True,
                key=f"{prefix}_mode",
            )
        with a_col:
            amt_krw = st.number_input(
                f"{stage_label} 매수 금액(원)",
                min_value=100_000.0,
                max_value=1_000_000_000.0,
                value=float(default_amount_krw),
                step=500_000.0,
                key=f"{prefix}_amt_krw",
            )
        if buy_mode == "1차 평단가 대비 하락률(%)":
            drop_pct = float(
                st.number_input(
                    f"{stage_label} 하락 기준(%)",
                    min_value=0.1,
                    max_value=90.0,
                    value=float(default_drop_pct),
                    step=0.5,
                    key=f"{prefix}_drop_pct",
                )
            )
            st.caption(f"1차 매수 평단가 대비 **{drop_pct:.1f}%** 하락 시 **{int(amt_krw):,}원** 추가 매수합니다.")
            return {
                "enabled": True,
                "has_rules": True,
                "mode": buy_mode,
                "drop_pct": drop_pct,
                "amount_krw": float(amt_krw),
                "signal": pd.Series(False, index=df.index),
                "exec_price": df["close"].copy(),
                "summary": f"{int(amt_krw):,}원 · 1차 평단가 -{drop_pct:.1f}%",
            }
    else:
        amt_krw = st.number_input(
            f"{stage_label} 매수 금액(원)",
            min_value=100_000.0,
            max_value=1_000_000_000.0,
            value=float(default_amount_krw),
            step=500_000.0,
            key=f"{prefix}_amt_krw",
        )

    sig, exec_px_s, expr_str = render_rule_builder(df, prefix, target_key, default_price_hint)
    has_rules = len(st.session_state[target_key]) > 0
    summary = f"{int(amt_krw):,}원 · {expr_str}" if has_rules else "조건 미추가(대기)"
    return {
        "enabled": True,
        "has_rules": has_rules,
        "mode": "지표 조건으로 매수",
        "drop_pct": float(default_drop_pct),
        "amount_krw": float(amt_krw),
        "signal": sig,
        "exec_price": exec_px_s,
        "summary": summary,
    }


for key_name in ["buy1_rules", "buy2_rules", "buy3_rules", "sell1_rules", "sell2_rules"]:
    if key_name not in st.session_state:
        st.session_state[key_name] = []

if "saved_strategies" not in st.session_state:
    st.session_state["saved_strategies"] = load_strategies_from_disk()

stocks = get_kospi_kosdaq_5000b_stocks()
code_to_name = {c: n for c, n, _ in stocks}
stock_labels = [f"{n} ({c}) · {m}" for c, n, m in stocks]
label_to_code = {f"{n} ({c}) · {m}": c for c, n, m in stocks}
code_to_label = {c: f"{n} ({c}) · {m}" for c, n, m in stocks}
default_label = code_to_label.get("000270", code_to_label.get("005930", stock_labels[0] if stock_labels else ""))
if "stock_search_select" not in st.session_state or st.session_state["stock_search_select"] not in label_to_code:
    st.session_state["stock_search_select"] = default_label

supports_accept_new = "accept_new_options" in inspect.signature(st.selectbox).parameters

tab_index, tab_leaders, tab_backtest = st.tabs(["지수분석", "주도주분석", "백테스트"])

# ---------------------------------------------------------
# 1. 지수분석
# ---------------------------------------------------------
with tab_index:
    idx_side, idx_main = st.columns([1.2, 3.3], gap="large")

    with idx_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">지수분석 사이드 설정</div>', unsafe_allow_html=True)
        idx_start = st.date_input("지수 조회 시작일", value=date(2020, 1, 1), key="idx_start_date")
        idx_end = st.date_input("지수 조회 마감일", value=date.today(), key="idx_end_date")
        idx_rows_n = st.slider("테이블 표시 일수", min_value=10, max_value=120, value=30, step=5, key="idx_rows_slider")
        idx_chart_cols = st.multiselect(
            "차트 표시 항목",
            options=["코스피종가", "MA20", "MA60", "MA150", "MA200"],
            default=["코스피종가", "MA20", "MA60", "MA150", "MA200"],
            key="idx_chart_cols",
        )
        st.markdown("</div>", unsafe_allow_html=True)
        idx_summary_placeholder = st.empty()

    with idx_main:
        st.subheader("지수분석 (KOSPI)")
        idx_df, ma_summary_df, idx_meta = build_index_analysis_df(
            idx_start.strftime("%Y-%m-%d"),
            (idx_end + timedelta(days=1)).strftime("%Y-%m-%d"),
        )
        if not idx_df.empty and idx_meta:
            latest_close_v = float(idx_meta["latest_close"])
            latest_chg_v = float(idx_meta["latest_chg"])
            peak_close_v = float(idx_meta["peak_close_val"])
            peak_close_d = str(idx_meta["peak_close_date"])
            dd_pct_v = float(idx_meta["dd_from_peak_pct"])
            dd_pt_v = float(idx_meta["dd_from_peak_pt"])
            ma_details = idx_meta["ma_details"]

            with idx_summary_placeholder.container():
                dd_cls = "lk-neg" if dd_pct_v < 0 else "lk-pos"
                chg_cls = "lk-pos" if latest_chg_v > 0 else ("lk-neg" if latest_chg_v < 0 else "")

                ma_rows_html = "".join(
                    (
                        f'<div class="lk-ma-mini-row">'
                        f'<span><strong>{md["label"]}</strong> <span class="{"lk-pos" if md["is_above"] else "lk-neg"}">{md["status"]}</span></span>'
                        f'<span class="{"lk-pos" if md["is_above"] else "lk-neg"}"><strong>{md["diff_pct"]:+.2f}%</strong> ({md["diff_pt"]:+.2f}pt)</span>'
                        f'</div>'
                    )
                    if pd.notna(md["diff_pct"])
                    else (
                        f'<div class="lk-ma-mini-row">'
                        f'<span><strong>{md["label"]}</strong></span>'
                        f'<span>-</span>'
                        f'</div>'
                    )
                    for md in ma_details
                )

                card_html = (
                    f'<div class="lk-summary-card">'
                    f'<div class="lk-card-header">지수 요약창 (KOSPI)</div>'
                    f'<div class="lk-meta-row"><strong>기준일:</strong> {idx_meta["latest_date"]}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-buy">최고점</span> {peak_close_v:,.2f}pt ({peak_close_d})</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell1">거래량</span> {int(idx_meta["latest_vol"]):,}주</div>'
                    f'<div class="lk-kpi-grid">'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">코스피 종가</div>'
                    f'<div class="lk-kpi-val">{latest_close_v:,.2f}</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">전일 대비</div>'
                    f'<div class="lk-kpi-val {chg_cls}">{latest_chg_v:+.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box" style="grid-column: span 2;">'
                    f'<div class="lk-kpi-label">전고점 대비 하락률</div>'
                    f'<div class="lk-kpi-val {dd_cls}">{dd_pct_v:.2f}% ({dd_pt_v:+.2f}pt)</div>'
                    f'</div>'
                    f'</div>'
                    f'<div class="lk-ma-mini-list">'
                    f'<div class="lk-kpi-label" style="margin-bottom:5px;">이동평균선 상승/하락 및 괴리율</div>'
                    f'{ma_rows_html}'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

            im1, im2, im3, im4 = st.columns(4)
            im1.metric("기준일", str(idx_meta["latest_date"]))
            im2.metric("코스피 종가", f"{latest_close_v:,.2f}", f"{latest_chg_v:+.2f}%")
            im3.metric(
                "전고점 대비 하락률",
                f"{dd_pct_v:.2f}% ({dd_pt_v:+.2f}pt)",
                f"최고점 {peak_close_v:,.2f} ({peak_close_d})",
            )
            im4.metric("거래량", f"{int(idx_meta['latest_vol']):,}")

            st.divider()
            st.subheader("이동평균선 상승/하락 및 괴리율 현황")
            ma_cards_cols = st.columns(4)
            for idx_m, md in enumerate(ma_details):
                with ma_cards_cols[idx_m]:
                    if pd.notna(md["val"]) and pd.notna(md["diff_pct"]):
                        c_cls = "lk-pos" if md["is_above"] else "lk-neg"
                        ma_card_html = (
                            f'<div class="lk-ma-card">'
                            f'<div class="lk-ma-card-title">{md["label"]} · <span class="{c_cls}">{md["status"]}</span></div>'
                            f'<div class="lk-ma-card-val">{md["val"]:,.2f}</div>'
                            f'<div class="lk-ma-card-sub {c_cls}">괴리율 {md["diff_pct"]:+.2f}% ({md["diff_pt"]:+.2f}pt)</div>'
                            f'</div>'
                        )
                        st.markdown(ma_card_html, unsafe_allow_html=True)
                    else:
                        ma_card_empty_html = (
                            f'<div class="lk-ma-card">'
                            f'<div class="lk-ma-card-title">{md["label"]}</div>'
                            f'<div class="lk-ma-card-val">-</div>'
                            f'<div class="lk-ma-card-sub" style="color:#9ba7b4;">데이터 부족</div>'
                            f'</div>'
                        )
                        st.markdown(ma_card_empty_html, unsafe_allow_html=True)

            st.markdown("")
            st.dataframe(ma_summary_df, use_container_width=True, hide_index=True)

            st.divider()
            st.subheader("지수 추이 및 낙폭 시각화")
            v_tab1, v_tab2, v_tab3 = st.tabs(["종가 및 이동평균선", "전고점 대비 낙폭(%)", "이평선 괴리율(%)"])

            with v_tab1:
                if idx_chart_cols:
                    avail_cols = [c for c in idx_chart_cols if c in idx_df.columns]
                    if avail_cols:
                        chart_d = idx_df.iloc[::-1].set_index("일자")[avail_cols]
                        st.line_chart(chart_d)
                else:
                    st.info("표시할 차트 항목을 선택해 주세요.")

            with v_tab2:
                dd_chart_df = idx_df.iloc[::-1].set_index("일자")[["전고점대비하락률(%)"]]
                st.area_chart(dd_chart_df)

            with v_tab3:
                disp_rows = [
                    {"이동평균": md["label"], "괴리율(%)": round(float(md["diff_pct"]), 2)}
                    for md in ma_details
                    if pd.notna(md["diff_pct"])
                ]
                if disp_rows:
                    disp_df = pd.DataFrame(disp_rows).set_index("이동평균")
                    st.bar_chart(disp_df)
                else:
                    st.info("괴리율을 계산할 이동평균 데이터가 부족합니다.")

            st.divider()
            st.subheader("일별 코스피 및 이동평균·낙폭 내역")
            st.dataframe(style_index_table(idx_df.head(int(idx_rows_n))), use_container_width=True, hide_index=True)
        else:
            st.info("선택한 기간의 지수 데이터를 불러오지 못했습니다.")

# ---------------------------------------------------------
# 2. 주도주분석
# ---------------------------------------------------------
with tab_leaders:
    ld_side, ld_main = st.columns([1.15, 3.35], gap="large")

    with ld_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">주도주분석 사이드 설정</div>', unsafe_allow_html=True)
        leader_mkt = st.selectbox("시장 구분", ["전체", "KOSPI", "KOSDAQ"], key="lsa_mkt")
        leader_scan_n = st.slider("스캔 종목 수(시총 상위)", min_value=20, max_value=120, value=60, step=10, key="lsa_scan_n")
        leader_days_back = st.slider("최근 조회 기간(일)", min_value=15, max_value=180, value=60, step=15, key="lsa_days_back")
        leader_turnover_억 = st.number_input("최소 거래대금(억 원)", min_value=100, max_value=10000, value=1000, step=100, key="lsa_turnover_억")
        leader_min_chg = st.number_input("최소 상승률(%)", min_value=1.0, max_value=30.0, value=5.0, step=0.5, key="lsa_min_chg")
        leader_sec_filter = st.selectbox("섹터 필터", ["전체"] + list(SECTOR_KEYWORDS.keys()) + ["기타"], key="lsa_sec_filter")
        st.markdown("</div>", unsafe_allow_html=True)

    with ld_main:
        st.subheader("주도주분석 (LEADING SECTORS ANALYSIS)")
        st.caption(
            f"적용 기준: **거래대금 {int(leader_turnover_억):,}억 원 이상** · **상승률 +{float(leader_min_chg):.1f}% 이상**"
        )
        pool_for_lsa = stocks
        if leader_mkt == "KOSPI":
            pool_for_lsa = [s for s in stocks if s[2] == "KOSPI"]
        elif leader_mkt == "KOSDAQ":
            pool_for_lsa = [s for s in stocks if s[2] == "KOSDAQ"]

        lsa_end = date.today()
        lsa_start = lsa_end - timedelta(days=int(leader_days_back))
        lsa_summary_df, lsa_detail_df = build_leading_sectors_daily(
            pool_for_lsa,
            lsa_start.strftime("%Y-%m-%d"),
            (lsa_end + timedelta(days=1)).strftime("%Y-%m-%d"),
            limit_count=int(leader_scan_n),
            min_turnover_krw=float(leader_turnover_억) * 100_000_000.0,
            min_chg_pct=float(leader_min_chg),
        )

        if not lsa_summary_df.empty:
            st.markdown("**일별 주도섹터 및 주도주 요약**")
            st.dataframe(lsa_summary_df, use_container_width=True, hide_index=True)

            st.markdown("**기간 내 주도 섹터 출현 빈도**")
            st.bar_chart(lsa_detail_df["섹터명"].value_counts().head(10))

            st.markdown("**조건 충족 종목 상세 내역**")
            view_detail = lsa_detail_df.copy()
            if leader_sec_filter != "전체":
                view_detail = view_detail[view_detail["섹터명"] == leader_sec_filter]
            st.dataframe(view_detail, use_container_width=True, hide_index=True)
        else:
            st.info("선택한 조건을 충족하는 주도주 데이터가 없습니다.")

# ---------------------------------------------------------
# 3. 백테스트
# ---------------------------------------------------------
with tab_backtest:
    bt_side, bt_main = st.columns([1.2, 3.3], gap="large")

    with bt_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">백테스트 사이드 설정</div>', unsafe_allow_html=True)
        st.caption(f"시총 5,000억+ 조회 종목: **{len(stocks)}개**")

        if supports_accept_new:
            raw_choice = st.selectbox(
                "종목명 검색",
                options=stock_labels,
                key="stock_search_select",
                accept_new_options=True,
                help="클릭 후 지우지 않고 바로 글자를 입력해 검색하거나, 목록을 내려서 선택할 수 있습니다.",
            )
            chosen_str = str(raw_choice or "").strip()
            if chosen_str in label_to_code:
                ticker = label_to_code[chosen_str]
                stock_name = code_to_name.get(ticker, ticker)
            else:
                q_low = chosen_str.lower()
                matched_labels = [lbl for lbl in stock_labels if q_low and q_low in lbl.lower()]
                if matched_labels:
                    picked = matched_labels[0]
                    ticker = label_to_code[picked]
                    stock_name = code_to_name.get(ticker, ticker)
                elif chosen_str.isdigit() and len(chosen_str) == 6:
                    ticker = chosen_str
                    stock_name = code_to_name.get(ticker, ticker)
                else:
                    ticker = label_to_code.get(default_label, "000270")
                    stock_name = code_to_name.get(ticker, ticker)
        else:
            filter_txt = st.text_input(
                "종목명 / 코드 빠른 필터",
                value="",
                placeholder="예: 에코프로, 포스코홀딩스, 086520",
                key="stock_quick_filter",
            ).strip()
            q_low = filter_txt.lower()
            view_labels = [lbl for lbl in stock_labels if q_low in lbl.lower()] if q_low else stock_labels
            if not view_labels:
                view_labels = stock_labels
            picked_lbl = st.selectbox("종목명 검색", options=view_labels, key="stock_search_select")
            ticker = label_to_code.get(picked_lbl, "000270")
            stock_name = code_to_name.get(ticker, ticker)

        col_d1, col_d2 = st.columns(2)
        with col_d1:
            start_date = st.date_input("시작일", value=date(2020, 1, 1), key="bt_start_date")
        with col_d2:
            end_date = st.date_input("마감일", value=date.today(), key="bt_end_date")

        fee_pct = st.number_input("왕복 거래비용(%)", min_value=0.0, max_value=5.0, value=0.20, step=0.05, key="bt_fee_pct")
        st.markdown("</div>", unsafe_allow_html=True)
        bt_summary_placeholder = st.empty()

    with bt_main:
        with st.expander("매수 · 매도 전략 저장 / 불러오기", expanded=True):
            saved_map = st.session_state["saved_strategies"]
            saved_names = sorted(list(saved_map.keys()))

            sc1, sc2, sc3 = st.columns([2.2, 1.0, 1.0])
            with sc1:
                new_strat_name = st.text_input(
                    "저장할 전략 이름",
                    value="",
                    placeholder="예: KC20하단_분할매수_10익절",
                    key="new_strategy_name_input",
                ).strip()
            with sc2:
                st.write("")
                st.write("")
                if st.button("현재 전략 저장", key="save_strategy_btn", use_container_width=True):
                    target_n = new_strat_name or f"전략_{len(saved_names) + 1}"
                    saved_map[target_n] = {
                        "buy1_rules": list(st.session_state["buy1_rules"]),
                        "buy2_rules": list(st.session_state["buy2_rules"]),
                        "buy3_rules": list(st.session_state["buy3_rules"]),
                        "sell1_rules": list(st.session_state["sell1_rules"]),
                        "sell2_rules": list(st.session_state["sell2_rules"]),
                        "buy1_amt_krw": float(st.session_state.get("buy1_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy2_use_radio": st.session_state.get("buy2_use_radio", "사용함"),
                        "buy2_mode": st.session_state.get("buy2_mode", "지표 조건으로 매수"),
                        "buy2_amt_krw": float(st.session_state.get("buy2_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy2_drop_pct": float(st.session_state.get("buy2_drop_pct", 5.0)),
                        "buy3_use_radio": st.session_state.get("buy3_use_radio", "사용함"),
                        "buy3_mode": st.session_state.get("buy3_mode", "지표 조건으로 매수"),
                        "buy3_amt_krw": float(st.session_state.get("buy3_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy3_drop_pct": float(st.session_state.get("buy3_drop_pct", 10.0)),
                        "sell1_mode": st.session_state.get("sell1_mode", "무조건 익절 목표로만 매도"),
                        "sell1_ratio_25": int(st.session_state.get("sell1_ratio_25", 100)),
                        "sell1_tp_only": float(st.session_state.get("sell1_tp_only", 5.2)),
                        "sell2_use_radio": st.session_state.get("sell2_use_radio", "사용 안함"),
                        "sell2_mode": st.session_state.get("sell2_mode", "무조건 익절 목표로만 매도"),
                        "sell2_ratio_25": int(st.session_state.get("sell2_ratio_25", 50)),
                        "sell2_tp_only": float(st.session_state.get("sell2_tp_only", 10.0)),
                        "sell2_sl_only": float(st.session_state.get("sell2_sl_only", 5.0)),
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
                        "bt_use_tp": bool(st.session_state.get("bt_use_tp", True)),
                        "bt_tp_pct": float(st.session_state.get("bt_tp_pct", 5.2)),
                        "bt_use_sl": bool(st.session_state.get("bt_use_sl", True)),
                        "bt_sl_pct": float(st.session_state.get("bt_sl_pct", 10.0)),
                        "bt_use_max_hold": bool(st.session_state.get("bt_use_max_hold", True)),
                        "bt_max_hold": int(st.session_state.get("bt_max_hold", 10)),
                    }
<<<<<<< HEAD
                    saved_map[final_strat_name] = payload
                    st.session_state["saved_strategies"] = saved_map
                    st.session_state["bt_loaded_strat_name"] = final_strat_name
                    builtin_save_strategies(saved_map)
                    st.success(f"저장 완료: {final_strat_name}")
                    st.rerun()

            with st_tab_load:
                if saved_names:
                    cur_loaded = st.session_state.get("bt_loaded_strat_name", "")
                    def_idx = saved_names.index(cur_loaded) if cur_loaded in saved_names else 0
                    l_col, d_col = st.columns([2.35, 0.95], vertical_alignment="bottom")
                    with l_col:
                        picked_strat = st.selectbox(
                            "전략 리스트",
                            options=saved_names,
                            index=def_idx,
                            key="bt_strat_list_sel",
                        )
                    with d_col:
                        del_clicked = st.button("삭제", key="bt_del_strat_btn", use_container_width=True)

                    if del_clicked and picked_strat in saved_map:
                        saved_map.pop(picked_strat)
                        st.session_state["saved_strategies"] = saved_map
                        if st.session_state.get("bt_loaded_strat_name") == picked_strat:
                            st.session_state["bt_loaded_strat_name"] = ""
                        builtin_save_strategies(saved_map)
                        st.rerun()

                    if picked_strat != st.session_state.get("bt_loaded_strat_name"):
                        st.session_state["bt_loaded_strat_name"] = picked_strat
                        load_backtest_payload_into_state(saved_map[picked_strat])
                        st.rerun()

                    with st.expander("전체 전략명 목록 보기", expanded=False):
                        for s_nm in saved_names:
                            st.markdown(f'<div class="lk-full-strat-name">{s_nm}</div>', unsafe_allow_html=True)
                else:
                    st.caption("저장된 전략이 없습니다. '전략 생성' 탭에서 저장해 보세요.")

        with st.expander("2. 매수매도 조건 설정", expanded=False):
            bs_tab, ss_tab = st.tabs(["매수", "매도"])
            with bs_tab:
                t1, t2, t3 = st.tabs(["1차", "2차", "3차"])
                with t1:
                    buy1_mode, buy1_amt, _, buy1_expr, buy1_sig, buy1_px = render_buy_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        stage_num=1,
                        prefix="b1",
                        target_key="bt_buy1_rules",
                        amt_key="bt_buy1_amt",
                        choice_key="bt_buy1_choice",
                        drop_key="bt_buy2_drop",
                        timing_key="bt_buy2_drop_timing",
                    )
                with t2:
                    buy2_mode, buy2_amt, buy2_drop, buy2_expr, buy2_sig, buy2_px = render_buy_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        stage_num=2,
                        prefix="b2",
                        target_key="bt_buy2_rules",
                        amt_key="bt_buy2_amt",
                        choice_key="bt_buy2_choice",
                        drop_key="bt_buy2_drop",
                        timing_key="bt_buy2_drop_timing",
                    )
                with t3:
                    buy3_mode, buy3_amt, buy3_drop, buy3_expr, buy3_sig, buy3_px = render_buy_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        stage_num=3,
                        prefix="b3",
                        target_key="bt_buy3_rules",
                        amt_key="bt_buy3_amt",
                        choice_key="bt_buy3_choice",
                        drop_key="bt_buy3_drop",
                        timing_key="bt_buy3_drop_timing",
                    )

            with ss_tab:
                st1, st2, st3 = st.tabs(["1차", "2차", "3차"])
                with st1:
                    s1_mode, s1_ratio, s1_tp, s1_sig, s1_px, s1_expr = render_sell_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        prefix="s1",
                        target_key="bt_sell1_rules",
                        default_mode="익절 목표",
                        default_ratio=100.0,
                        default_tp=5.2,
                        mode_key="bt_sell1_mode",
                        ratio_key="bt_sell1_ratio",
                        tp_key="bt_sell1_tp",
                    )
                with st2:
                    s2_mode, s2_ratio, s2_tp, s2_sig, s2_px, s2_expr = render_sell_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        prefix="s2",
                        target_key="bt_sell2_rules",
                        default_mode="익절 목표",
                        default_ratio=0.0,
                        default_tp=10.0,
                        mode_key="bt_sell2_mode",
                        ratio_key="bt_sell2_ratio",
                        tp_key="bt_sell2_tp",
                    )
                with st3:
                    s3_mode, s3_ratio, s3_tp, s3_sig, s3_px, s3_expr = render_sell_stage_builder(
                        ref_index=ref_index,
                        ref_close=ref_close,
                        ref_df=ref_df,
                        prefix="s3",
                        target_key="bt_sell3_rules",
                        default_mode="익절 목표",
                        default_ratio=0.0,
                        default_tp=15.0,
                        mode_key="bt_sell3_mode",
                        ratio_key="bt_sell3_ratio",
                        tp_key="bt_sell3_tp",
                    )

            st.markdown('<div class="lk-subsec-title">공통 청산 기준</div>', unsafe_allow_html=True)
            c_tp_chk, c_tp_val = st.columns([1.0, 1.35])
            with c_tp_chk:
                use_tp = bool(st.checkbox("익절", value=bool(st.session_state.get("bt_use_tp", True)), key="bt_use_tp"))
            with c_tp_val:
                tp_pct = float(
                    st.number_input(
                        "익절(%)",
                        min_value=0.1,
                        max_value=200.0,
                        value=float(st.session_state.get("bt_tp_pct", 5.2)),
                        step=0.1,
                        key="bt_tp_pct",
                    )
                )

            c_sl_chk, c_sl_val = st.columns([1.0, 1.35])
            with c_sl_chk:
                use_sl = bool(st.checkbox("손절", value=bool(st.session_state.get("bt_use_sl", True)), key="bt_use_sl"))
            with c_sl_val:
                sl_pct = float(
                    st.number_input(
                        "손절(%)",
                        min_value=0.1,
                        max_value=95.0,
                        value=float(st.session_state.get("bt_sl_pct", 10.0)),
                        step=0.5,
                        key="bt_sl_pct",
                    )
                )

            c_mh_chk, c_mh_val = st.columns([1.0, 1.35])
            with c_mh_chk:
                use_max_hold = bool(
                    st.checkbox(
                        "최대보유일",
                        value=bool(st.session_state.get("bt_use_max_hold", True)),
                        key="bt_use_max_hold",
                    )
                )
            with c_mh_val:
                max_hold = int(
                    st.number_input(
                        "보유일(일)",
                        min_value=1,
                        max_value=365,
                        value=int(st.session_state.get("bt_max_hold", 10)),
                        step=1,
                        key="bt_max_hold",
                    )
                )

        with st.expander("3. 종목 비교 설정", expanded=True):
            d_col1, d_col2 = st.columns(2)
            with d_col1:
                start_date = st.date_input("시작일", value=date(2020, 1, 1), key="bt_start_date")
            with d_col2:
                end_date = st.date_input("종료일", value=date(2026, 12, 17), key="bt_end_date")

            fee_pct = float(
                st.number_input(
                    "거래비용(%)",
                    min_value=0.0,
                    max_value=5.0,
                    value=0.20,
                    step=0.05,
                    key="bt_fee_pct",
                )
            )

            run_side_btn = st.button(
                "선택 종목 비교 실행",
                type="primary",
                use_container_width=True,
                key="bt_btn_run_multi_compare_side",
            )

    with bt_main:
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = (end_date + timedelta(days=1)).strftime("%Y-%m-%d")

        sell_stages_payload: list[dict] = []
        for st_mode, st_ratio, st_tp, st_sig, st_px in [
            (s1_mode, s1_ratio, s1_tp, s1_sig, s1_px),
            (s2_mode, s2_ratio, s2_tp, s2_sig, s2_px),
            (s3_mode, s3_ratio, s3_tp, s3_sig, s3_px),
        ]:
            if float(st_ratio) > 0:
                item_s = {"mode": st_mode, "ratio_pct": float(st_ratio), "tp_pct": float(st_tp)}
                if st_mode == "지표 목표":
                    item_s["signal"] = st_sig
                    item_s["exec_price"] = st_px
                sell_stages_payload.append(item_s)
        if not sell_stages_payload:
            sell_stages_payload = [{"mode": "익절 목표", "ratio_pct": 100.0, "tp_pct": float(tp_pct)}]

        with st.expander("매수 / 매도 관련 요약", expanded=True):
            b_lines = [
                f'<div class="lk-line"><span class="lk-pill-buy">1차 매수</span>'
                f'<strong>{buy1_amt:,.0f}원</strong> · {buy1_expr}</div>'
            ]
            if st.session_state.get("bt_buy2_choice", "선택 안 함") != "선택 안 함":
                b_lines.append(
                    f'<div class="lk-line"><span class="lk-pill-buy">2차 매수</span>'
                    f'<strong>{buy2_amt:,.0f}원</strong> · {buy2_expr}</div>'
                )
            if st.session_state.get("bt_buy3_choice", "선택 안 함") != "선택 안 함":
                b_lines.append(
                    f'<div class="lk-line"><span class="lk-pill-buy">3차 매수</span>'
                    f'<strong>{buy3_amt:,.0f}원</strong> · {buy3_expr}</div>'
                )

            s_lines = []
            for idx_s, s_it in enumerate(sell_stages_payload, start=1):
                if s_it.get("mode") == "익절 목표":
                    s_desc = f"익절 목표 +{float(s_it.get('tp_pct', tp_pct)):.1f}%"
                else:
                    s_desc = s1_expr if idx_s == 1 else (s2_expr if idx_s == 2 else (s3_expr or "지표 목표"))
                s_lines.append(
                    f'<div class="lk-line"><span class="lk-pill-sell">{idx_s}차 매도</span>'
                    f'비중 <strong>{float(s_it.get("ratio_pct", 0.0)):.0f}%</strong> · {s_desc}</div>'
                )

            c_exit_txt = (
                f"익절 {'ON (+' + format(tp_pct, '.1f') + '%)' if use_tp else 'OFF'} · "
                f"손절 {'ON (-' + format(sl_pct, '.1f') + '%)' if use_sl else 'OFF'} · "
                f"최대보유일 {'ON (' + str(max_hold) + '일)' if use_max_hold else 'OFF'} · "
                f"비용 {fee_pct:.2f}%"
            )
            st.markdown(
                "".join(b_lines)
                + "".join(s_lines)
                + f'<div class="lk-footnote">공통 청산/비용: {c_exit_txt}</div>',
                unsafe_allow_html=True,
            )

        with st.expander(f"종목 비교 분석 ({len(stock_items_all)}종목 통합 뷰)", expanded=True):
            if run_side_btn:
                prog_bar = st.progress(0.0, text="94종목 백테스트 계산 중...")
                all_rows: list[dict[str, Any]] = []
                total_n = len(stock_items_all)
                b1_rules_cur = st.session_state.get("bt_buy1_rules", [])
                for idx_c, (c_code, c_name, c_mkt) in enumerate(stock_items_all, start=1):
                    raw_sec = get_stock_sector(c_code)
                    sec_grp = _normalize_sector_group(raw_sec)
                    try:
                        df_s = load_ohlcv_cached(c_code, start_str, end_str)
                        enriched_s, m_s = run_single_stock_backtest(
                            df_s=df_s,
                            buy1_rules=b1_rules_cur,
                            buy1_amt=float(buy1_amt),
                            buy2_choice=st.session_state.get("bt_buy2_choice", "선택 안 함"),
                            buy2_mode=buy2_mode,
                            buy2_drop=float(buy2_drop),
                            buy2_amt=float(buy2_amt),
                            buy2_rules=st.session_state.get("bt_buy2_rules", []),
                            buy3_choice=st.session_state.get("bt_buy3_choice", "선택 안 함"),
                            buy3_mode=buy3_mode,
                            buy3_drop=float(buy3_drop),
                            buy3_amt=float(buy3_amt),
                            buy3_rules=st.session_state.get("bt_buy3_rules", []),
                            sell_stages_payload=sell_stages_payload,
                            tp_pct=float(tp_pct),
                            use_tp=bool(use_tp),
                            sl_pct=float(sl_pct),
                            use_sl=bool(use_sl),
                            max_hold=int(max_hold),
                            use_max_hold=bool(use_max_hold),
                            fee_pct=float(fee_pct),
                        )
                        tot_c = int(m_s.get("total_trades", 0))
                        if enriched_s is not None and not enriched_s.empty and "판정" in enriched_s.columns:
                            tp_c = int((enriched_s["판정"].astype(str) == "익절").sum())
                            sl_c = int((enriched_s["판정"].astype(str) == "손절").sum())
                        else:
                            tp_c = int(m_s.get("tp_count", 0))
                            sl_c = int(m_s.get("sl_count", 0))
                        st_lbl, gap_lbl, gap_num = _infer_stock_status_and_gap(df_s, enriched_s, b1_rules_cur)
                        all_rows.append(
                            {
                                "종목명": c_name,
                                "섹터": sec_grp,
                                "시장": c_mkt,
                                "_code": c_code,
                                "총 거래횟수": tot_c,
                                "익절 횟수": tp_c,
                                "손절 횟수": sl_c,
                                "승률(%)": round(float(m_s.get("win_rate", 0.0)), 1),
                                "누적 손익률(%)": round(float(m_s.get("cum_ret", 0.0)), 2),
                                "상태": st_lbl,
                                "괴리율": gap_lbl,
                                "_gap_num": gap_num,
                            }
                        )
                    except Exception:
                        all_rows.append(
                            {
                                "종목명": c_name,
                                "섹터": sec_grp,
                                "시장": c_mkt,
                                "_code": c_code,
                                "총 거래횟수": 0,
                                "익절 횟수": 0,
                                "손절 횟수": 0,
                                "승률(%)": 0.0,
                                "누적 손익률(%)": 0.0,
                                "상태": "매수대기",
                                "괴리율": "-",
                                "_gap_num": 999.0,
                            }
                        )
                    prog_bar.progress(idx_c / total_n, text=f"백테스트 계산 중... ({idx_c}/{total_n}: {c_name})")
                prog_bar.empty()
                st.session_state["bt_multi_vertical_df"] = pd.DataFrame(all_rows)

            res_df = st.session_state.get("bt_multi_vertical_df")
            if res_df is None or res_df.empty:
                st.info(f"전체 {len(stock_items_all)}개 종목이 준비되었습니다. 좌측 '3. 종목 비교 설정'의 **'선택 종목 비교 실행'** 버튼을 눌러 한 번에 조회하세요.")
            else:
                if "상태" not in res_df.columns:
                    res_df["상태"] = res_df["현재 상태"] if "현재 상태" in res_df.columns else "매수대기"
                if "괴리율" not in res_df.columns:
                    res_df["괴리율"] = res_df["1차 매수까지"] if "1차 매수까지" in res_df.columns else "-"
                if "_gap_num" not in res_df.columns:
                    res_df["_gap_num"] = 999.0

                preferred_sectors = ["전체", "반도체", "제약바이오", "2차전지", "로봇", "건설"]
                existing_secs = [s for s in res_df["섹터"].dropna().astype(str).unique().tolist() if s not in preferred_sectors]
                sector_options = preferred_sectors + sorted(existing_secs)

                status_options = [
                    "전체",
                    "매수대기",
                    "매수 신호",
                    "보유중 (2차 매수대기)",
                    "보유중 (3차 매수대기)",
                    "보유중 (청산대기)",
                ]

                f_col1, f_col2, f_col3 = st.columns([1.2, 1.3, 1.3])
                with f_col1:
                    selected_sector = st.selectbox(
                        "섹터 구분",
                        options=sector_options,
                        key="bt_res_sector_select",
                    )
                with f_col2:
                    selected_status = st.selectbox(
                        "상태 구분",
                        options=status_options,
                        key="bt_res_status_select",
                    )
                with f_col3:
                    sort_pick = st.selectbox(
                        "정렬 기준",
                        options=["누적 손익률(%)", "승률(%)", "괴리율", "총 거래횟수", "익절 횟수", "손절 횟수", "종목명"],
                        key="bt_res_sort_col",
                    )

                view_df = res_df.copy()
                if selected_sector != "전체":
                    view_df = view_df[view_df["섹터"].astype(str) == selected_sector]
                if selected_status != "전체":
                    view_df = view_df[view_df["상태"].astype(str) == selected_status]

                if sort_pick == "괴리율":
                    view_df = view_df.sort_values(by="_gap_num", ascending=True).reset_index(drop=True)
                else:
                    asc_flag = sort_pick == "종목명"
                    view_df = view_df.sort_values(by=sort_pick, ascending=asc_flag).reset_index(drop=True)

                if not view_df.empty:
                    avg_trades = float(view_df["총 거래횟수"].mean())
                    avg_tp = float(view_df["익절 횟수"].mean())
                    avg_sl = float(view_df["손절 횟수"].mean())
                    avg_win = float(view_df["승률(%)"].mean())
                    avg_ret = float(view_df["누적 손익률(%)"].mean())
                    avg_ret_cls = "lk-pos" if avg_ret >= 0 else "lk-neg"

                    st.markdown(
                        f"""
                        <div class="lk-kpi-grid" style="grid-template-columns: repeat(5, minmax(0, 1fr));">
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">평균 거래 횟수</div>
                                <div class="lk-kpi-num">{avg_trades:.1f}회</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">평균 익절 횟수</div>
                                <div class="lk-kpi-num lk-pos">{avg_tp:.1f}회</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">평균 손절 횟수</div>
                                <div class="lk-kpi-num lk-neg">{avg_sl:.1f}회</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">평균 승률</div>
                                <div class="lk-kpi-num lk-pos">{avg_win:.1f}%</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">평균 누적 수익률</div>
                                <div class="lk-kpi-num {avg_ret_cls}">{avg_ret:+.2f}%</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                show_cols = [
                    "종목명",
                    "섹터",
                    "시장",
                    "총 거래횟수",
                    "익절 횟수",
                    "손절 횟수",
                    "승률(%)",
                    "누적 손익률(%)",
                    "상태",
                    "괴리율",
                ]
                st.caption(
                    f"섹터: {selected_sector} · 상태: {selected_status} · 표시 종목: {len(view_df)}개 / 전체 {len(res_df)}개 · "
                    f"정렬: {sort_pick} · 표 행을 클릭하면 아래에 상세 분석이 표시됩니다."
                )

                tbl_event = st.dataframe(
                    _style_bt_result_table(view_df[show_cols]),
                    use_container_width=True,
                    hide_index=True,
                    height=680,
                    on_select="rerun",
                    selection_mode="single-row",
                    key="bt_multi_result_table",
                )

                selected_rows = []
                if tbl_event is not None and hasattr(tbl_event, "selection"):
                    selected_rows = list(tbl_event.selection.rows or [])
                elif isinstance(tbl_event, dict):
                    selected_rows = list((tbl_event.get("selection") or {}).get("rows") or [])

                if selected_rows:
                    r_idx = selected_rows[0]
                    if 0 <= r_idx < len(view_df):
                        st.session_state["bt_selected_detail_ticker"] = str(view_df.iloc[r_idx]["_code"])

        picked_detail_code = st.session_state.get("bt_selected_detail_ticker", "")
        if picked_detail_code:
            detail_meta = next(
                (item for item in stock_items_all if item[0] == picked_detail_code),
                (picked_detail_code, picked_detail_code, "KOSPI"),
            )
            d_code, d_name, d_mkt = detail_meta
            df_d_price = load_ohlcv_cached(d_code, start_str, end_str)
            enriched_d, metrics_d = run_single_stock_backtest(
                df_s=df_d_price,
                buy1_rules=st.session_state.get("bt_buy1_rules", []),
                buy1_amt=float(buy1_amt),
                buy2_choice=st.session_state.get("bt_buy2_choice", "선택 안 함"),
                buy2_mode=buy2_mode,
                buy2_drop=float(buy2_drop),
                buy2_amt=float(buy2_amt),
                buy2_rules=st.session_state.get("bt_buy2_rules", []),
                buy3_choice=st.session_state.get("bt_buy3_choice", "선택 안 함"),
                buy3_mode=buy3_mode,
                buy3_drop=float(buy3_drop),
                buy3_amt=float(buy3_amt),
                buy3_rules=st.session_state.get("bt_buy3_rules", []),
                sell_stages_payload=sell_stages_payload,
=======
                    st.session_state["saved_strategies"] = saved_map
                    save_strategies_to_disk(saved_map)
                    st.success(f"'{target_n}' 전략을 저장했습니다.")
                    st.rerun()
            with sc3:
                st.write("")
                st.write("")
                if saved_names:
                    st.download_button(
                        label="전략 JSON 내보내기",
                        data=json.dumps(saved_map, ensure_ascii=False, indent=2).encode("utf-8"),
                        file_name="lk_saved_strategies.json",
                        mime="application/json",
                        use_container_width=True,
                    )

            if saved_names:
                lc1, lc2, lc3 = st.columns([2.2, 1.0, 1.0])
                with lc1:
                    picked_strat = st.selectbox("저장된 전략 선택", options=saved_names, key="load_strategy_select")
                with lc2:
                    st.write("")
                    st.write("")
                    if st.button("전략 불러오기", key="load_strategy_btn", use_container_width=True):
                        payload = saved_map.get(picked_strat, {})
                        for r_key in ["buy1_rules", "buy2_rules", "buy3_rules", "sell1_rules", "sell2_rules"]:
                            st.session_state[r_key] = list(payload.get(r_key, []))
                        for w_key in [
                            "buy1_amt_krw",
                            "buy2_use_radio",
                            "buy2_mode",
                            "buy2_amt_krw",
                            "buy2_drop_pct",
                            "buy3_use_radio",
                            "buy3_mode",
                            "buy3_amt_krw",
                            "buy3_drop_pct",
                            "sell1_mode",
                            "sell1_ratio_25",
                            "sell1_tp_only",
                            "sell2_use_radio",
                            "sell2_mode",
                            "sell2_ratio_25",
                            "sell2_tp_only",
                            "sell2_sl_only",
                            "bt_use_tp",
                            "bt_tp_pct",
                            "bt_use_sl",
                            "bt_sl_pct",
                            "bt_use_max_hold",
                            "bt_max_hold",
                        ]:
                            if w_key in payload:
                                st.session_state[w_key] = payload[w_key]
                        st.success(f"'{picked_strat}' 전략을 불러왔습니다.")
                        st.rerun()
                with lc3:
                    st.write("")
                    st.write("")
                    if st.button("선택 전략 삭제", key="del_strategy_btn", use_container_width=True):
                        saved_map.pop(picked_strat, None)
                        st.session_state["saved_strategies"] = saved_map
                        save_strategies_to_disk(saved_map)
                        st.rerun()

        df_raw = load_ohlcv(ticker, start_date.strftime("%Y-%m-%d"), (end_date + timedelta(days=1)).strftime("%Y-%m-%d"))
        if df_raw.empty:
            st.warning("종목 데이터를 불러오지 못했습니다. 종목과 시작일·마감일을 확인해 주세요.")
        else:
            df = df_raw.copy()
            display_name = stock_name if stock_name else ticker
            latest_close = float(df["close"].iloc[-1])
            st.caption(f"대상 종목: **{display_name} ({ticker})** | 기간: **{start_date} ~ {end_date}** | 데이터: **{len(df)}거래일**")

            sub_tab_buy, sub_tab_sell = st.tabs(["매수 기준", "매도 기준"])

            with sub_tab_buy:
                b1_info = render_buy_tranche(
                    df,
                    "1차 매수",
                    "buy1",
                    "buy1_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=5.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=False,
                    allow_toggle=False,
                    force_disabled=False,
                )
                st.divider()
                b2_info = render_buy_tranche(
                    df,
                    "2차 매수",
                    "buy2",
                    "buy2_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=5.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=True,
                    allow_toggle=True,
                    force_disabled=False,
                )
                st.divider()
                b3_info = render_buy_tranche(
                    df,
                    "3차 매수",
                    "buy3",
                    "buy3_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=10.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=True,
                    allow_toggle=True,
                    force_disabled=(not b2_info["enabled"]),
                )

            active_buy_stages: list[dict] = []
            if b1_info["has_rules"]:
                active_buy_stages.append(b1_info)
                if b2_info["enabled"] and b2_info["has_rules"]:
                    active_buy_stages.append(b2_info)
                    if b3_info["enabled"] and b3_info["has_rules"]:
                        active_buy_stages.append(b3_info)

            with sub_tab_sell:
                st.subheader("1차 매도")
                s1_mode_col, s1_ratio_col = st.columns([3.0, 1.5])
                with s1_mode_col:
                    sell1_mode = st.radio(
                        "1차 매도 실행 방식",
                        ["무조건 익절 목표로만 매도", "지표 조건으로 매도"],
                        index=0,
                        horizontal=True,
                        key="sell1_mode",
                    )
                with s1_ratio_col:
                    sell2_pre_choice = st.session_state.get("sell2_use_radio", "사용 안함")
                    if sell2_pre_choice != "사용함":
                        sell1_ratio_pct = 100
                        st.selectbox(
                            "1차 매도 비중",
                            options=[100],
                            index=0,
                            format_func=lambda v: f"{v}% (자동)",
                            disabled=True,
                            key="sell1_ratio_locked_100",
                        )
                    else:
                        sell1_ratio_pct = int(
                            st.selectbox(
                                "1차 매도 비중",
                                options=[25, 50, 75],
                                index=1,
                                format_func=lambda v: f"{v}%",
                                key="sell1_ratio_25",
                            )
                        )

                if sell1_mode == "무조건 익절 목표로만 매도":
                    sell1_tp_pct = float(
                        st.number_input(
                            "1차 매도 익절 목표(%)",
                            min_value=0.1,
                            max_value=200.0,
                            value=5.2,
                            step=0.1,
                            key="sell1_tp_only",
                        )
                    )
                    sell1_sig = pd.Series(False, index=df.index)
                    sell1_exec_px = df["close"].copy()
                    sell1_expr = f"무조건 익절 +{sell1_tp_pct:.1f}% ({sell1_ratio_pct}%)"
                else:
                    sell1_tp_pct = 5.2
                    sell1_sig, sell1_exec_px, s1_rule_str = render_rule_builder(df, "sell1", "sell1_rules", latest_close)
                    sell1_expr = f"[{sell1_ratio_pct}%] {s1_rule_str}" if s1_rule_str != "미설정" else "미설정"

                st.divider()
                s2_h_title, s2_h_radio = st.columns([1.4, 2.6])
                with s2_h_title:
                    st.markdown('<p class="lk-inline-title">2차 매도</p>', unsafe_allow_html=True)
                with s2_h_radio:
                    sell2_use = st.radio(
                        "2차 매도 사용 여부",
                        ["사용 안함", "사용함"],
                        index=0,
                        horizontal=True,
                        label_visibility="collapsed",
                        key="sell2_use_radio",
                    )
                sell2_is_active = sell2_use == "사용함"

                if not sell2_is_active:
                    sell2_mode = "무조건 익절 목표로만 매도"
                    sell2_sig = pd.Series(False, index=df.index)
                    sell2_exec_px = df["close"].copy()
                    sell2_tp_pct = 10.0
                    sell2_sl_pct = 5.0
                    sell2_ratio_pct = 0
                    sell2_expr = "사용 안함 (1차 100% 청산)"
                else:
                    sell2_ratio_pct = 100 - int(sell1_ratio_pct)
                    st.caption(f"1차 매도가 기준 남은 **{sell2_ratio_pct}%** 물량 익절/손절 목표")

                    s2_m_col, s2_tp_col, s2_sl_col = st.columns([2.0, 1.3, 1.3])
                    with s2_m_col:
                        sell2_mode = st.radio(
                            "2차 매도 실행 방식",
                            ["1차 매도가 대비 익절/손절(%)", "무조건 익절 목표로만 매도", "지표 조건으로 매도"],
                            index=0,
                            horizontal=False,
                            key="sell2_mode",
                        )
                    with s2_tp_col:
                        sell2_tp_pct = float(
                            st.number_input(
                                "2차 익절 목표(1차 매도가 대비 +%)",
                                min_value=0.1,
                                max_value=200.0,
                                value=5.0,
                                step=0.1,
                                disabled=(sell2_mode == "지표 조건으로 매도"),
                                key="sell2_tp_only",
                            )
                        )
                    with s2_sl_col:
                        sell2_sl_pct = float(
                            st.number_input(
                                "2차 손절 목표(1차 매도가 대비 -%)",
                                min_value=0.1,
                                max_value=90.0,
                                value=3.0,
                                step=0.1,
                                disabled=(sell2_mode != "1차 매도가 대비 익절/손절(%)"),
                                key="sell2_sl_only",
                            )
                        )

                    if sell2_mode == "1차 매도가 대비 익절/손절(%)":
                        sell2_sig = pd.Series(False, index=df.index)
                        sell2_exec_px = df["close"].copy()
                        sell2_expr = f"1차매도가 기준 익절 +{sell2_tp_pct:.1f}% / 손절 -{sell2_sl_pct:.1f}% ({sell2_ratio_pct}%)"
                    elif sell2_mode == "무조건 익절 목표로만 매도":
                        sell2_sig = pd.Series(False, index=df.index)
                        sell2_exec_px = df["close"].copy()
                        sell2_expr = f"1차매도가 기준 익절 +{sell2_tp_pct:.1f}% ({sell2_ratio_pct}%)"
                    else:
                        sell2_sig, sell2_exec_px, s2_rule_str = render_rule_builder(df, "sell2", "sell2_rules", latest_close)
                        sell2_expr = f"[{sell2_ratio_pct}%] {s2_rule_str}" if s2_rule_str != "미설정" else "미설정"

                st.divider()
                p1, p2, p3 = st.columns(3)
                with p1:
                    use_tp = st.checkbox("익절 목표 사용", value=True, key="bt_use_tp")
                    tp_pct = st.number_input("익절 기준(%)", min_value=0.1, max_value=200.0, value=5.2, step=0.1, disabled=not use_tp, key="bt_tp_pct")
                with p2:
                    use_sl = st.checkbox("손절 기준 사용", value=True, key="bt_use_sl")
                    sl_pct = st.number_input("손절 기준(%)", min_value=0.1, max_value=90.0, value=10.0, step=0.5, disabled=not use_sl, key="bt_sl_pct")
                with p3:
                    use_max_hold = st.checkbox("최대 보유기간 사용", value=True, key="bt_use_max_hold")
                    max_hold_days = st.number_input("최대 보유일(거래일)", min_value=1, max_value=240, value=10, step=1, disabled=not use_max_hold, key="bt_max_hold")

            trades_df = run_backtest(
                df,
                buy_stages=active_buy_stages,
                sell1_mode=sell1_mode,
                sell1_signal=sell1_sig,
                sell1_exec_price=sell1_exec_px,
                sell1_tp_pct=float(sell1_tp_pct),
                sell1_ratio_pct=float(sell1_ratio_pct),
                sell2_active=sell2_is_active,
                sell2_mode=sell2_mode,
                sell2_signal=sell2_sig,
                sell2_exec_price=sell2_exec_px,
                sell2_tp_pct=float(sell2_tp_pct),
                sell2_sl_pct=float(sell2_sl_pct),
                sell2_ratio_pct=float(sell2_ratio_pct),
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
                tp_pct=float(tp_pct),
                use_tp=bool(use_tp),
                sl_pct=float(sl_pct),
                use_sl=bool(use_sl),
<<<<<<< HEAD
                max_hold=int(max_hold),
=======
                max_hold_days=int(max_hold_days),
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
                use_max_hold=bool(use_max_hold),
                fee_pct=float(fee_pct),
            )

<<<<<<< HEAD
            with st.expander(f"선택 종목 상세 분석 · {d_name} ({d_code}) · {d_mkt}", expanded=True):
                with st.expander("결과 요약", expanded=True):
                    tot_tr = int(metrics_d.get("total_trades", 0))
                    win_rt = float(metrics_d.get("win_rate", 0.0))
                    cum_rt = float(metrics_d.get("cum_ret", 0.0))
                    mdd_v = float(metrics_d.get("mdd", 0.0))
                    payoff_v = float(metrics_d.get("payoff_ratio", 0.0))
                    avg_h_v = float(metrics_d.get("avg_hold", 0.0))
                    cum_cls = "lk-pos" if cum_rt >= 0 else "lk-neg"

                    st.markdown(
                        f"""
                        <div class="lk-kpi-grid">
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">총 거래 횟수</div>
                                <div class="lk-kpi-num">{tot_tr}회</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">승률</div>
                                <div class="lk-kpi-num lk-pos">{win_rt:.1f}%</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">누적 손익률</div>
                                <div class="lk-kpi-num {cum_cls}">{cum_rt:+.2f}%</div>
                            </div>
                            <div class="lk-kpi-cell">
                                <div class="lk-kpi-lbl">MDD / 손익비</div>
                                <div class="lk-kpi-num lk-neg">{mdd_v:.2f}% / {payoff_v:.2f}</div>
                            </div>
                        </div>
                        <div class="lk-footnote">대상 종목: {d_name} ({d_code}) · {d_mkt} · 평균 보유기간: {avg_h_v:.1f}일</div>
                        """,
                        unsafe_allow_html=True,
                    )

                with st.expander("유효성 평가 분석", expanded=True):
                    if not enriched_d.empty:
                        diag_d = analyze_strategy_validity(
                            enriched_d,
                            current_tp_pct=float(tp_pct),
                            fee_pct=float(fee_pct),
                        )
                        render_validity_analysis_content(diag_d)
                    else:
                        st.caption("체결된 거래 내역이 없어 유효성 평가 분석을 표시할 수 없습니다.")

                with st.expander("상세 거래 내역", expanded=True):
                    if not enriched_d.empty:
                        st.dataframe(style_trades_table(enriched_d), use_container_width=True, hide_index=True)
                        st.download_button(
                            label="CSV 다운로드",
                            data=enriched_d.to_csv(index=False).encode("utf-8-sig"),
                            file_name=f"lk_backtest_{d_code}_{start_date}_{end_date}.csv",
                            mime="text/csv",
                            key=f"bt_detail_csv_{d_code}",
                        )
                    else:
                        st.caption("상세 거래 내역이 없습니다.")


# ==========================================================
# [4. 자산배분]
# ==========================================================
else:
    left_a, right_a = st.columns([1.3, 3.2], gap="large")
    all_tk = list(ALLOC_ETF_INFO.keys())
    with left_a:
        with st.expander("자산배분 설정", expanded=True):
            a_start = st.date_input("시작일", value=date(2020, 1, 1), key="al_s_dt")
            a_end = st.date_input("마감일", value=date.today(), key="al_e_dt")
            rebal = st.selectbox("리밸런싱 주기", options=["월별", "분기별", "연별", "미실시"], key="al_rebal")
            cap = st.number_input("초기 투자금(원)", min_value=1_000_000.0, max_value=10_000_000_000.0, value=float(DEFAULT_BUY_AMT_KRW), step=1_000_000.0, key="al_cap")
            fee = st.number_input("리밸런싱 수수료(%)", min_value=0.0, max_value=3.0, value=0.10, step=0.05, key="al_fee")
            picked_etfs = st.multiselect(
                "포트폴리오 ETF",
                options=all_tk,
                default=[t for t in ["SPY", "IEF", "GLD"] if t in all_tk],
                format_func=lambda t: ALLOC_ETF_INFO.get(t, (t, "기타"))[0],
                key="al_etfs_ms",
            )

    with right_a:
        with st.expander("자산배분 결과 요약", expanded=True):
            if not picked_etfs:
                st.info("ETF를 1개 이상 선택해 주세요.")
            else:
                series_map = {}
                for t in picked_etfs:
                    df_e = load_ohlcv_cached(t, a_start.strftime("%Y-%m-%d"), (a_end + timedelta(days=1)).strftime("%Y-%m-%d"))
                    if df_e is not None and not df_e.empty and "close" in df_e.columns:
                        series_map[t] = df_e["close"].astype(float)
                if series_map:
                    px = pd.DataFrame(series_map).sort_index().ffill().dropna(how="all")
                    ret = px.pct_change().fillna(0.0)
                    w = np.ones(len(px.columns)) / len(px.columns)
                    p_ret = (ret.values @ w).astype(float)
                    if rebal != "미실시" and len(px) > 1:
                        per = px.index.to_period("M" if rebal == "월별" else ("Q" if rebal == "분기별" else "Y"))
                        mask = per != per.shift(1)
                        c_arr = np.where(mask, float(fee) / 100.0, 0.0)
                        c_arr[0] = 0.0
                        p_ret = p_ret - c_arr
                    eq = float(cap) * np.cumprod(1.0 + p_ret)
                    cum_pct = ((eq[-1] / float(cap)) - 1.0) * 100.0
                    peak_eq = np.maximum.accumulate(eq)
                    mdd_a = float((((eq / peak_eq) - 1.0) * 100.0).min()) if len(eq) > 0 else 0.0

                    st.markdown(
                        f'<div class="lk-kpi-grid">'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">최종 평가금</div><div class="lk-kpi-num">{eq[-1]:,.0f}원</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">누적 수익률</div><div class="lk-kpi-num {"lk-pos" if cum_pct >= 0 else "lk-neg"}">{cum_pct:+.2f}%</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">MDD</div><div class="lk-kpi-num lk-neg">{mdd_a:+.2f}%</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">편입 자산 수</div><div class="lk-kpi-num">{len(px.columns)}개</div></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    st.line_chart(pd.DataFrame({"포트폴리오": eq}, index=px.index))
                else:
                    st.info("선택한 ETF 데이터를 불러오지 못했습니다.")
=======
            metrics = calc_metrics(trades_df)
            total_trades = int(metrics["total_trades"])
            tp_count = int(metrics["tp_count"])
            sl_count = int(metrics["sl_count"])
            win_rate = float(metrics["win_rate"])
            cum_ret = float(metrics["cum_ret"])
            avg_hold = float(metrics["avg_hold"])
            mdd_val = float(metrics["mdd"])
            payoff_val = float(metrics["payoff_ratio"])

            buy_summary_parts = [f"1차: {b1_info['summary']}"]
            if b1_info["has_rules"]:
                if b2_info["enabled"] and b2_info["has_rules"]:
                    buy_summary_parts.append(f"2차: {b2_info['summary']}")
                    if b3_info["enabled"] and b3_info["has_rules"]:
                        buy_summary_parts.append(f"3차: {b3_info['summary']}")
            buy_summary_html = " / ".join(buy_summary_parts)

            exit_extras = []
            if use_tp:
                exit_extras.append(f"익절 +{tp_pct:.1f}%")
            if use_sl:
                exit_extras.append(f"손절 -{sl_pct:.1f}%")
            if use_max_hold:
                exit_extras.append(f"최대 {int(max_hold_days)}일")
            extra_txt = " / ".join(exit_extras) if exit_extras else "제한 없음"

            ret_cls = "lk-pos" if cum_ret > 0 else ("lk-neg" if cum_ret < 0 else "")
            win_cls = "lk-gold" if win_rate >= 50 else ""
            mdd_cls = "lk-neg" if mdd_val < 0 else ""

            with bt_summary_placeholder.container():
                bt_card_html = (
                    f'<div class="lk-summary-card">'
                    f'<div class="lk-card-header">결과 요약창</div>'
                    f'<div class="lk-meta-row"><strong>종목명:</strong> {display_name} ({ticker})</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-buy">매수</span> {buy_summary_html}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell1">1차매도</span> {sell1_expr}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell2">2차매도</span> {sell2_expr}</div>'
                    f'<div class="lk-meta-row" style="color:#9ba7b4; font-size:0.79rem;">공통 청산: {extra_txt}</div>'
                    f'<div class="lk-kpi-grid">'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">총거래횟수</div>'
                    f'<div class="lk-kpi-val">{total_trades}회</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">승률</div>'
                    f'<div class="lk-kpi-val {win_cls}">{win_rate:.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">누적수익률</div>'
                    f'<div class="lk-kpi-val {ret_cls}">{cum_ret:+.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">MDD</div>'
                    f'<div class="lk-kpi-val {mdd_cls}">{mdd_val:.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">평균 보유기간</div>'
                    f'<div class="lk-kpi-val">{avg_hold:.1f}일</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">손익비</div>'
                    f'<div class="lk-kpi-val">{payoff_val:.2f}</div>'
                    f'</div>'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(bt_card_html, unsafe_allow_html=True)

            st.divider()
            st.subheader("백테스트 결과 요약")
            m1, m2, m3, m4, m5, m6, m7, m8 = st.columns(8)
            m1.metric("총 거래 횟수", f"{total_trades}회")
            m2.metric("익절 횟수", f"{tp_count}회")
            m3.metric("손절 횟수", f"{sl_count}회")
            m4.metric("승률", f"{win_rate:.2f}%")
            m5.metric("누적 손익률", f"{cum_ret:+.2f}%")
            m6.metric("MDD", f"{mdd_val:.2f}%")
            m7.metric("평균 보유기간", f"{avg_hold:.1f}일")
            m8.metric("손익비", f"{payoff_val:.2f}")

            st.divider()
            st.subheader("차트")
            chart_tab1, chart_tab2 = st.tabs(["누적 손익률 추이", "종가 및 매수/매도 타점"])

            with chart_tab1:
                if not trades_df.empty:
                    eq_df = pd.DataFrame(
                        {
                            "거래순번": range(1, len(trades_df) + 1),
                            "누적손익률(%)": ((1.0 + trades_df["손익률(%)"] / 100.0).cumprod() - 1.0) * 100.0,
                        }
                    ).set_index("거래순번")
                    st.line_chart(eq_df)
                else:
                    st.info("표시할 거래 손익 데이터가 없습니다.")

            with chart_tab2:
                sub_df = df.tail(240).copy()
                plot_frame = pd.DataFrame({"종가": sub_df["close"]}, index=sub_df.index)

                all_active_rules = (
                    st.session_state["buy1_rules"]
                    + st.session_state["buy2_rules"]
                    + st.session_state["buy3_rules"]
                    + st.session_state["sell1_rules"]
                    + st.session_state["sell2_rules"]
                )
                for r in reversed(all_active_rules):
                    if r.get("indicator") == "켈트너채널":
                        kc_b = compute_kc(sub_df, int(r.get("kc_ema", 20)), int(r.get("kc_atr", 20)), float(r.get("kc_mult", 2.5)))
                        plot_frame["KC 상단"] = kc_b["상단선"]
                        plot_frame["KC 중심"] = kc_b["중심선"]
                        plot_frame["KC 하단"] = kc_b["하단선"]
                        break
                for r in reversed(all_active_rules):
                    if r.get("indicator") == "엔벨로프":
                        env_b = compute_env(sub_df, int(r.get("env_period", 20)), float(r.get("env_pct", 30.0)))
                        plot_frame["ENV 상단"] = env_b["상단선"]
                        plot_frame["ENV 하단"] = env_b["하단선"]
                        break

                if not trades_df.empty:
                    buy_markers = pd.Series(np.nan, index=sub_df.index)
                    sell_markers = pd.Series(np.nan, index=sub_df.index)
                    for _, tr in trades_df.iterrows():
                        edt = pd.to_datetime(tr["진입일"])
                        xdt = pd.to_datetime(tr["청산일"])
                        if edt in buy_markers.index:
                            buy_markers.loc[edt] = float(tr["평균진입가"])
                        if xdt in sell_markers.index:
                            sell_markers.loc[xdt] = float(tr["청산가"])
                    if buy_markers.notna().any():
                        plot_frame["매수 타점(▲)"] = buy_markers
                    if sell_markers.notna().any():
                        plot_frame["청산 타점(▼)"] = sell_markers

                st.line_chart(plot_frame)

            st.divider()
            st.subheader("상세 거래 내역")
            if not trades_df.empty:
                f_col1, f_col2 = st.columns([1.4, 2.6])
                with f_col1:
                    verdict_opts = ["전체", "익절", "손절"]
                    picked_verdict = st.selectbox("판정 필터", options=verdict_opts, key="trade_verdict_filter")
                with f_col2:
                    reasons = sorted(trades_df["청산사유"].astype(str).unique().tolist())
                    selected_reasons = st.multiselect("청산사유 필터", options=reasons, default=reasons, key="trade_reason_filter")

                filtered_trades = trades_df.copy()
                if picked_verdict != "전체":
                    filtered_trades = filtered_trades[filtered_trades["판정"] == picked_verdict]
                if selected_reasons:
                    filtered_trades = filtered_trades[filtered_trades["청산사유"].astype(str).isin(selected_reasons)]

                st.dataframe(style_trades_table(filtered_trades), use_container_width=True, hide_index=True)

                csv_bytes = filtered_trades.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    label="상세 거래 내역 CSV 다운로드",
                    data=csv_bytes,
                    file_name=f"lk_backtest_{ticker}_{start_date}_{end_date}.csv",
                    mime="text/csv",
                )
            else:
                st.info("현재 조건으로 발생한 거래 내역이 없습니다.")
>>>>>>> 0d76eeb6832a7d7005f30915af44260c87fac2a7
