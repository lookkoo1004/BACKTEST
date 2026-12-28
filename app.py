from datetime import date, datetime, timedelta, timezone
import importlib
import json
import os
import re
from typing import Any
import numpy as np
import pandas as pd
import streamlit as st
import analysis

def _kst_today() -> date:
    return (datetime.now(timezone.utc) + timedelta(hours=9)).date()

try:
    import yfinance as yf
except Exception:
    yf = None

try:
    import backend as _ext_backend
    _ext_backend = importlib.reload(_ext_backend)
except Exception:
    _ext_backend = None

def _get_backend_attr(name: str, default: Any = None) -> Any:
    if _ext_backend is not None and hasattr(_ext_backend, name):
        return getattr(_ext_backend, name)
    return default

BT_EVAL_SINGLE_RULE = _get_backend_attr("eval_single_rule")
BT_COMBINE_RULES = _get_backend_attr("combine_rules")
BT_RUN_BACKTEST_MULTI = _get_backend_attr("run_backtest_multi")
BT_COMPUTE_MA = _get_backend_attr("compute_ma")
BT_COMPUTE_RSI = _get_backend_attr("compute_rsi")
BT_COMPUTE_TD_SETUP = _get_backend_attr("compute_td_setup")
BT_COMPUTE_KC = _get_backend_attr("compute_kc")
BT_COMPUTE_ENV = _get_backend_attr("compute_env")
BT_COMPUTE_CCI = _get_backend_attr("compute_cci")

BT_EVAL_SINGLE_RULE = _get_backend_attr("eval_single_rule")
BT_COMBINE_RULES = _get_backend_attr("combine_rules")
BT_RUN_BACKTEST_MULTI = _get_backend_attr("run_backtest_multi")
BT_COMPUTE_MA = _get_backend_attr("compute_ma")
BT_COMPUTE_RSI = _get_backend_attr("compute_rsi")
BT_COMPUTE_TD_SETUP = _get_backend_attr("compute_td_setup")
BT_COMPUTE_KC = _get_backend_attr("compute_kc")
BT_COMPUTE_ENV = _get_backend_attr("compute_env")
BT_COMPUTE_CCI = _get_backend_attr("compute_cci")


# ==========================================================
# [0. 페이지 설정 및 전역 스타일]
# ==========================================================
st.set_page_config(page_title="LK STOCK ANALYSIS", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --lk-top-offset: 64px;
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
        --lk-lh-body: 1.52;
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
        font-size: 13px !important;
    }
    header[data-testid="stHeader"] {
        background: transparent !important;
        height: 0px !important;
        min-height: 0px !important;
    }
    .block-container {
        padding-top: var(--lk-top-offset) !important;
        padding-bottom: 3rem;
    }
    .lk-top-header {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 56px;
        z-index: 1000;
        background: rgba(11, 14, 20, 0.95);
        backdrop-filter: blur(14px);
        border-bottom: 1px solid var(--lk-border-subtle);
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 28px;
    }
    /* 제목 크기 유지 */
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
        margin-left: 10px;
        padding: 2px 9px;
        border-radius: 999px;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.01em;
        color: var(--lk-accent-teal);
        background: var(--lk-accent-teal-soft);
        border: 1px solid var(--lk-accent-teal-border);
        vertical-align: middle;
    }
    .lk-subnav-bar {
        position: fixed;
        top: 56px;
        left: 0;
        right: 0;
        height: 44px;
        z-index: 1001;
        background: rgba(15, 20, 31, 0.97);
        backdrop-filter: blur(14px);
        border-bottom: 1px solid var(--lk-border-strong);
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 0 28px;
    }
    .lk-subnav-item {
        display: inline-flex;
        align-items: center;
        height: 100%;
        padding: 0 14px;
        font-size: 0.92rem;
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
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        color: var(--lk-text-secondary) !important;
        letter-spacing: -0.005em !important;
        line-height: 1.35 !important;
    }
    button[role="tab"] {
        font-size: 0.82rem !important;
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
        border-radius: 9px !important;
        color: var(--lk-text-primary) !important;
        font-size: 0.82rem !important;
        font-weight: 500 !important;
    }
    div[data-baseweb="input"] input,
    div[data-baseweb="base-input"] input,
    div[data-baseweb="select"] span {
        color: var(--lk-text-primary) !important;
        font-size: 0.82rem !important;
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
        border-radius: 9px !important;
        font-size: 0.8rem !important;
        font-weight: 700 !important;
        letter-spacing: var(--lk-ls-heading) !important;
        line-height: 1.3 !important;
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
        border-radius: 14px !important;
        margin-bottom: 14px !important;
        box-shadow: 0 12px 28px rgba(0, 0, 0, 0.36);
    }
    div[data-testid="stExpander"] summary {
        font-size: 0.92rem !important;
        font-weight: 800 !important;
        letter-spacing: var(--lk-ls-heading) !important;
        line-height: 1.35 !important;
        color: var(--lk-text-primary) !important;
        padding: 10px 14px !important;
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
    }
    div[data-testid="stExpander"] summary p {
        font-size: 0.92rem !important;
        font-weight: 800 !important;
        margin: 0 !important;
    }
    [data-testid="stDataFrame"] table,
    [data-testid="stDataFrame"] th,
    [data-testid="stDataFrame"] td {
        font-size: 0.78rem !important;
        line-height: 1.3 !important;
    }
    .lk-subsec-title {
        font-size: 0.85rem;
        font-weight: 700;
        color: var(--lk-text-primary);
        letter-spacing: var(--lk-ls-heading);
        line-height: 1.35;
        margin-top: 12px;
        margin-bottom: 8px;
    }
    .lk-kpi-grid {
        display: grid;
        grid-template-columns: repeat(5, 1fr);
        gap: 10px;
    }
    .lk-kpi-cell {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-subtle);
        border-radius: 11px;
        padding: 12px 14px;
    }
    .lk-kpi-lbl {
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--lk-text-secondary);
        margin-bottom: 4px;
        line-height: 1.35;
    }
    .lk-kpi-num {
        font-size: 1.06rem;
        font-weight: 800;
        color: var(--lk-text-primary);
        letter-spacing: var(--lk-ls-display);
        line-height: 1.25;
    }
    .lk-pill-buy, .lk-pill-sell {
        display: inline-block;
        border-radius: 7px;
        padding: 2px 8px;
        font-size: 0.7rem;
        font-weight: 700;
        margin-right: 6px;
        line-height: 1.3;
    }
    .lk-pill-buy {
        background: var(--lk-accent-teal-soft);
        color: var(--lk-accent-teal);
        border: 1px solid var(--lk-accent-teal-border);
    }
    .lk-pill-sell {
        background: var(--lk-accent-amber-soft);
        color: var(--lk-accent-amber-bright);
        border: 1px solid var(--lk-accent-amber-border);
    }
    .lk-line {
        font-size: 0.82rem;
        font-weight: 500;
        color: var(--lk-text-primary);
        margin-bottom: 7px;
        line-height: var(--lk-lh-body);
    }
    .lk-footnote {
        font-size: 0.72rem;
        color: var(--lk-text-secondary);
        margin-top: 8px;
        line-height: 1.45;
    }
    .lk-diag-note {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-subtle);
        border-left: 4px solid var(--lk-accent-amber);
        border-radius: 10px;
        padding: 12px 14px;
        font-size: 0.8rem;
        line-height: var(--lk-lh-body);
        color: var(--lk-text-primary);
        margin-top: 12px;
    }
    .lk-full-strat-name {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-strong);
        border-radius: 9px;
        padding: 8px 11px;
        margin-top: 8px;
        font-size: 0.76rem;
        font-weight: 600;
        line-height: 1.45;
        color: var(--lk-text-primary);
        word-break: break-all;
    }
    .lk-detail-banner {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-accent-amber-border);
        border-radius: 11px;
        padding: 10px 14px;
        margin-bottom: 12px;
        font-size: 0.84rem;
        font-weight: 700;
        color: var(--lk-accent-amber-bright);
    }
    .lk-pos { color: var(--lk-accent-teal) !important; }
    .lk-neg { color: var(--lk-accent-red) !important; }
    .lk-gold { color: var(--lk-accent-amber-bright) !important; }

    @media (max-width: 768px) {
        div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"]:first-child {
            position: static; max-height: none; overflow-y: visible; padding-right: 0;
        }
        .lk-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)) !important; }
        .lk-brand-title { font-size: 1.15rem; }
        .lk-idx-sticky-box { position: static !important; overflow-x: auto; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

NAV_TABS = ["지수분석", "백테스트", "백테스트2", "포트폴리오", "주도주분석", "자산배분"]
if "lk_nav" not in st.session_state:
    qp = st.query_params.get("tab", "백테스트")
    st.session_state["lk_nav"] = qp if qp in NAV_TABS else "백테스트"

st.markdown(
    '<div class="lk-top-header"><div><span class="lk-brand-title">LK STOCK ANALYSIS</span></div></div>',
    unsafe_allow_html=True,
)

def require_password():
    import hmac
    if st.session_state.get("lk_auth"):
        return
    pw = st.text_input("비밀번호", type="password")
    if pw and hmac.compare_digest(pw.encode(), str(st.secrets["APP_PASSWORD"]).encode()):
        st.session_state["lk_auth"] = True
        st.rerun()
    if pw:
        st.error("비밀번호가 틀렸어요.")
    st.stop()

require_password()

# 메뉴를 옮겨도 백테스트 설정 유지
keep_keys = ["bt_use_tp", "bt_tp_pct", "bt_use_sl", "bt_sl_pct", "bt_use_max_hold",
             "bt_max_hold", "bt_fee_pct", "bt_start_date", "bt_end_date",
             "bt_buy2_drop", "bt_buy3_drop"]
keep_keys += [f"bt_buy{n}_{x}" for n in (1, 2, 3) for x in ("amt", "choice")]
keep_keys += [f"bt_sell{n}_{x}" for n in (1, 2, 3) for x in ("mode", "ratio", "tp")]
for k in keep_keys:
    if k in st.session_state:
        st.session_state[k] = st.session_state[k]

active_tab = st.radio("메뉴", NAV_TABS, horizontal=True, label_visibility="collapsed", key="lk_nav")
st.query_params["tab"] = active_tab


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
    ("007660", "이수페타시스", "KOSPI"),
    ("036930", "원익IPS", "KOSDAQ"),
    ("036920", "주성엔지니어링", "KOSDAQ"),
    ("0126Z0", "삼성에피스홀딩스", "KOSPI"),
    ("207940", "삼성바이오로직스", "KOSPI"),
    ("068270", "셀트리온", "KOSPI"),
    ("196170", "알테오젠", "KOSDAQ"),
    ("000250", "삼천당제약", "KOSDAQ"),
    ("326030", "SK바이오팜", "KOSPI"),
    ("000100", "유한양행", "KOSPI"),
    ("298380", "에이비엘바이오", "KOSDAQ"),
    ("087010", "펩트론", "KOSDAQ"),
    ("141080", "리가켐바이오", "KOSDAQ"),
    ("347850", "디앤디파마텍", "KOSDAQ"),
    ("950160", "코오롱티슈진", "KOSDAQ"),
    ("302440", "SK바이오사이언스", "KOSPI"),
    ("249420", "일동제약", "KOSPI"),
    ("015760", "한국전력", "KOSPI"),
    ("034020", "두산에너빌리티", "KOSPI"),
    ("052690", "한전기술", "KOSPI"),
    ("336260", "두산퓨얼셀", "KOSPI"),
    ("010060", "OCI홀딩스", "KOSPI"),
    ("009830", "한화솔루션", "KOSPI"),
    ("322000", "HD현대에너지솔루션", "KOSPI"),
    ("267260", "HD현대일렉트릭", "KOSPI"),
    ("298040", "효성중공업", "KOSPI"),
    ("010120", "LS ELECTRIC", "KOSPI"),
    ("001440", "대한전선", "KOSPI"),
    ("062040", "산일전기", "KOSPI"),
    ("103590", "일진전기", "KOSPI"),
    ("373220", "LG에너지솔루션", "KOSPI"),
    ("051910", "LG화학", "KOSPI"),
    ("096770", "SK이노베이션", "KOSPI"),
    ("005490", "POSCO홀딩스", "KOSPI"),
    ("003670", "포스코퓨처엠", "KOSPI"),
    ("086520", "에코프로", "KOSDAQ"),
    ("247540", "에코프로비엠", "KOSDAQ"),
    ("450080", "에코프로머티", "KOSPI"),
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
    ("064400", "LG씨엔에스", "KOSPI"),
    ("454910", "두산로보틱스", "KOSPI"),
    ("108490", "로보티즈", "KOSDAQ"),
    ("466100", "클로봇", "KOSDAQ"),
    ("022100", "포스코DX", "KOSPI"),
    ("005380", "현대차", "KOSPI"),
    ("307950", "현대오토에버", "KOSPI"),
    ("319400", "현대무벡스", "KOSDAQ"),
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
    "005930": "반도체", "000660": "반도체", "000990": "반도체", "042700": "반도체",
    "489790": "반도체", "009150": "반도체", "095340": "반도체", "058470": "반도체",
    "090460": "반도체", "036930": "반도체", "036920": "반도체",
    "0126Z0": "바이오·제약", "207940": "바이오·제약", "068270": "바이오·제약",
    "196170": "바이오·제약", "000170": "바이오·제약", "326030": "바이오·제약",
    "000100": "바이오·제약", "298380": "바이오·제약", "058650": "바이오·제약",
    "141080": "바이오·제약", "347850": "바이오·제약", "950160": "바이오·제약",
    "302440": "바이오·제약", "000230": "바이오·제약",
    "015760": "원전·전력·에너지", "034020": "원전·전력·에너지", "052690": "원전·전력·에너지",
    "336260": "원전·전력·에너지", "456040": "원전·전력·에너지", "009830": "원전·전력·에너지",
    "245620": "원전·전력·에너지", "267260": "원전·전력·에너지", "298040": "원전·전력·에너지",
    "010120": "원전·전력·에너지", "001440": "원전·전력·에너지", "062040": "원전·전력·에너지",
    "115820": "원전·전력·에너지",
    "373220": "2차전지·소재", "051910": "2차전지·소재", "096770": "2차전지·소재",
    "005490": "2차전지·소재", "003670": "2차전지·소재", "247540": "2차전지·소재",
    "086520": "2차전지·소재", "457190": "2차전지·소재", "006400": "2차전지·소재",
    "010130": "2차전지·소재", "066970": "2차전지·소재",
    "028050": "건설·로봇·모빌리티·기타", "047050": "건설·로봇·모빌리티·기타",
    "000720": "건설·로봇·모빌리티·기타", "028260": "건설·로봇·모빌리티·기타",
    "047040": "건설·로봇·모빌리티·기타", "277810": "건설·로봇·모빌리티·기타",
    "066570": "건설·로봇·모빌리티·기타", "208340": "건설·로봇·모빌리티·기타",
    "454910": "건설·로봇·모빌리티·기타", "076110": "건설·로봇·모빌리티·기타",
    "466100": "건설·로봇·모빌리티·기타", "022100": "건설·로봇·모빌리티·기타",
    "005380": "건설·로봇·모빌리티·기타", "307950": "건설·로봇·모빌리티·기타",
    "012800": "건설·로봇·모빌리티·기타", "090430": "건설·로봇·모빌리티·기타",
    "278470": "건설·로봇·모빌리티·기타", "214450": "건설·로봇·모빌리티·기타",
    "010140": "조선·방산", "042660": "조선·방산", "329180": "조선·방산",
    "009540": "조선·방산", "082740": "조선·방산", "071970": "조선·방산",
    "443060": "조선·방산", "012450": "조선·방산", "272210": "조선·방산",
    "064350": "조선·방산", "079550": "조선·방산", "047810": "조선·방산",
    "035420": "플랫폼·식품·지주·금융", "035720": "플랫폼·식품·지주·금융",
    "003230": "플랫폼·식품·지주·금융", "402340": "플랫폼·식품·지주·금융",
    "267250": "플랫폼·식품·지주·금융", "000150": "플랫폼·식품·지주·금융",
    "000880": "플랫폼·식품·지주·금융", "003550": "플랫폼·식품·지주·금융",
    "000810": "플랫폼·식품·지주·금융", "005830": "플랫폼·식품·지주·금융",
    "105560": "플랫폼·식품·지주·금융", "024110": "플랫폼·식품·지주·금융",
    "316140": "플랫폼·식품·지주·금융", "086790": "플랫폼·식품·지주·금융",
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
    "주식": [("SPY", "SPY · S&P 500 ETF"), ("QQQ", "QQQ · Nasdaq 100 ETF"), ("IWM", "IWM · Russell 2000 ETF"), ("069500", "069500 · KODEX 200"), ("IWD", "IWD · Russell 1000 Value ETF")],
    "채권": [("IEF", "IEF · 7-10Y Treasury ETF"), ("TLT", "TLT · 20Y+ Treasury ETF"), ("SHY", "SHY · 1-3Y Treasury ETF"), ("BND", "BND · Total Bond ETF")],
    "대체자산": [("GLD", "GLD · Gold ETF"), ("SLV", "SLV · Silver ETF"), ("USO", "USO · Crude Oil ETF"), ("BTC-USD", "BTC-USD · Bitcoin")],
}
ALLOC_ETF_INFO = {ticker: (label, cat) for cat, items in ALLOC_ETF_CATALOG.items() for ticker, label in items}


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
    return pd.DataFrame({"open": open_p, "high": high, "low": low, "close": close, "volume": vol}, index=idx)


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
    return pd.DataFrame()


def builtin_get_stocks() -> list[tuple[str, str, str]]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "fetch_kospi_kosdaq_5000b_stocks", None)):
        try:
            res = _ext_backend.fetch_kospi_kosdaq_5000b_stocks()
            if res and len(res) > 0:
                return list(res)
        except Exception:
            pass
    return list(DEFAULT_STOCK_UNIVERSE)

@st.cache_resource
def _gs_sheet():
    import gspread
    gc = gspread.service_account_from_dict(dict(st.secrets["gcp_service_account"]))
    return gc.open_by_key(st.secrets["SHEET_ID"]).sheet1

def gs_load(key):
    ws = _gs_sheet()
    cell = ws.find(key, in_column=1)
    return json.loads(ws.cell(cell.row, 2).value) if cell else None

def gs_save(key, data):
    ws = _gs_sheet()
    text = json.dumps(data, ensure_ascii=False, default=str)
    cell = ws.find(key, in_column=1)
    if cell:
        ws.update_cell(cell.row, 2, text)
    else:
        ws.append_row([key, text], value_input_option="RAW")

def builtin_load_strategies() -> dict[str, Any]:
    return gs_load("strategies") or {}


def builtin_save_strategies(data: dict[str, Any]) -> None:
    gs_save("strategies", data)


def render_lk_line_chart(df_lines: pd.DataFrame, height: int = 420, yaxis_suffix: str = "%", fill_zero: bool = False, key: str | None = None) -> None:
    if df_lines is None or df_lines.empty:
        st.info("표시할 차트 데이터가 없습니다.")
        return
    work = df_lines.copy()
    work.index = pd.to_datetime(work.index)
    work = work.sort_index().ffill()
    try:
        import plotly.graph_objects as go
        palette = ["#38bdf8", "#2dd4bf", "#fbbf24", "#fb7185", "#a78bfa", "#34d399"]
        fig = go.Figure()
        for i, col in enumerate(work.columns):
            color = palette[i % len(palette)]
            trace_kwargs: dict[str, Any] = dict(
                x=work.index, y=work[col], name=str(col), mode="lines",
                line=dict(width=2.2, color=color),
                hovertemplate="%{x|%Y-%m-%d}<br>%{fullData.name}: %{y:+.2f}" + (yaxis_suffix if yaxis_suffix else "") + "<extra></extra>",
            )
            if fill_zero and i == 0:
                trace_kwargs["fill"] = "tozeroy"
                trace_kwargs["fillcolor"] = "rgba(56, 189, 248, 0.16)"
            fig.add_trace(go.Scatter(**trace_kwargs))
        fig.update_layout(
            template="plotly_dark", height=height, margin=dict(l=8, r=8, t=12, b=8),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17, 22, 34, 0.55)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            xaxis=dict(showgrid=False, color="#94a3b8"),
            yaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94a3b8", ticksuffix=yaxis_suffix),
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key=key)
    except Exception as e:
        st.caption(f"Plotly 폴백 사용 중: {e}")
        st.line_chart(work, height=height, use_container_width=True)


def load_index_trend_series(index_key: str, start_str: str, end_str: str) -> tuple[str, pd.Series]:
    meta = next((item for item in INDEX_UNIVERSE if item["key"] == index_key), INDEX_UNIVERSE[0])
    df_idx = load_ohlcv_cached(meta["yf_ticker"], start_str, end_str)
    if df_idx is None or df_idx.empty or "close" not in df_idx.columns:
        return meta["label"], pd.Series(dtype=float)
    s_close = pd.to_numeric(df_idx["close"], errors="coerce").dropna().astype(float)
    s_close.index = pd.to_datetime(s_close.index)
    s_close = s_close[~s_close.index.duplicated(keep="last")].sort_index()
    return meta["label"], s_close


@st.cache_data(ttl=60 * 60 * 12)
def _load_fred_raw(series_id: str) -> pd.Series:
    import io
    import requests
    sid = str(series_id).strip().upper()
    errors: list[str] = []
    urls = [f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"]
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "text/csv,*/*;q=0.8"}
    for url in urls:
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            resp.raise_for_status()
            df_m = pd.read_csv(io.StringIO(resp.text))
            if df_m.shape[1] >= 2:
                vals = pd.to_numeric(df_m.iloc[:, 1], errors="coerce")
                idx = pd.to_datetime(df_m.iloc[:, 0], errors="coerce")
                s = pd.Series(vals.values, index=idx).dropna()
                s = s[~s.index.duplicated(keep="last")].sort_index()
                if not s.empty:
                    return s
        except Exception as e:
            errors.append(f"FRED:{type(e).__name__}:{e}")
    yf_tk = {"FEDFUNDS": "^IRX", "T10Y2Y": None}.get(sid)
    if yf_tk and yf is not None:
        try:
            df_y = yf.download(yf_tk, period="5y", interval="1mo", progress=False, auto_adjust=True, threads=False)
            if df_y is not None and not df_y.empty:
                c_col = "Close" if "Close" in df_y.columns else df_y.columns[0]
                s = pd.to_numeric(df_y[c_col], errors="coerce").dropna()
                s.index = pd.to_datetime(s.index).tz_localize(None)
                s = s[~s.index.duplicated(keep="last")].sort_index()
                if not s.empty:
                    return s
        except Exception as e:
            errors.append(f"YF:{type(e).__name__}:{e}")
    for path in (f"us_macro_{sid}.csv", "us_macro_fallback.csv"):
        if os.path.exists(path):
            try:
                df_fb = pd.read_csv(path)
                date_col = "date" if "date" in df_fb.columns else df_fb.columns[0]
                val_col = sid if sid in df_fb.columns else df_fb.columns[1]
                vals = pd.to_numeric(df_fb[val_col], errors="coerce")
                idx = pd.to_datetime(df_fb[date_col], errors="coerce")
                s = pd.Series(vals.values, index=idx).dropna()
                s = s[~s.index.duplicated(keep="last")].sort_index()
                if not s.empty:
                    return s
            except Exception as e:
                errors.append(f"CSV:{e}")
    raise RuntimeError(f"{sid} 조회 실패 -> " + " | ".join(errors[:2]))


def _snap_at_months_ago(s: pd.Series, ref_dt: pd.Timestamp, months_back: int) -> float | None:
    if s is None or s.empty:
        return None
    target = ref_dt - pd.DateOffset(months=months_back)
    sub = s[s.index <= target]
    return float(sub.iloc[-1]) if not sub.empty else None


@st.cache_data(ttl=60 * 60 * 12)
def build_us_macro_matrix(neutral_rate: float = 2.50) -> tuple[pd.DataFrame, str]:
    try:
        ffr = _load_fred_raw("FEDFUNDS")
        cpi_raw = _load_fred_raw("CPIAUCSL")
        ppi_raw = _load_fred_raw("PPIACO")
        unrate = _load_fred_raw("UNRATE")
        hpi_raw = _load_fred_raw("CSUSHPINSA")
        t10y2y = _load_fred_raw("T10Y2Y")
        loans = _load_fred_raw("TOTLL")
        deposits = _load_fred_raw("DPSACBW027SBOG")
    except Exception as e:
        return pd.DataFrame(), f"FRED 조회 실패: {e}"
    cpi_yoy = cpi_raw.pct_change(12) * 100.0
    ppi_yoy = ppi_raw.pct_change(12) * 100.0
    hpi_yoy = hpi_raw.pct_change(12) * 100.0
    aligned_cp = pd.concat({"cpi": cpi_yoy, "ppi": ppi_yoy}, axis=1).dropna()
    margin_s = aligned_cp["cpi"] - aligned_cp["ppi"]
    aligned_ld = pd.concat({"loans": loans, "dep": deposits}, axis=1).dropna()
    aligned_ld = aligned_ld[aligned_ld["dep"] > 0]
    ldr_s = (aligned_ld["loans"] / aligned_ld["dep"]) * 100.0
    series_map_m = {
        "기준금리": ffr, "CPI": cpi_yoy, "PPI": ppi_yoy, "채산성": margin_s,
        "실업률": unrate, "주택가격": hpi_yoy, "장단기금리차": t10y2y, "예대율": ldr_s,
    }
    ref_dt = max((s.index[-1] for s in series_map_m.values() if s is not None and not s.empty), default=pd.Timestamp.today())
    offsets = [("현재", 0), ("6개월전", 6), ("1년전", 12), ("2년전", 24), ("3년전", 36)]

    def _fmt_val(col: str, v: float | None) -> str:
        if v is None or np.isnan(v):
            return "-"
        if col == "채산성":
            return f"{v:+.2f}%p"
        if col in ("장단기금리차", "주택가격"):
            return f"{v:+.2f}%"
        return f"{v:.2f}%"

    def _judge(col: str, v: float | None) -> str:
        if v is None or np.isnan(v):
            return "-"
        if col == "기준금리":
            return "긴축" if v > neutral_rate + 0.5 else ("완화" if v < neutral_rate - 0.5 else "보통")
        if col in ("CPI", "PPI"):
            return "악화" if v > 4.0 else "양호"
        if col == "채산성":
            return "악화" if v <= -2.0 else "양호"
        if col == "실업률":
            return "양호" if v <= 6.0 else "악화"
        if col in ("주택가격", "장단기금리차"):
            return "양호" if v >= 0.0 else "악화"
        if col == "예대율":
            return "악화" if v >= 90.0 else "양호"
        return "-"

    cols = ["시점", "기준금리", "CPI", "PPI", "채산성", "실업률", "주택가격", "장단기금리차", "예대율"]
    rows: list[dict[str, str]] = []
    for lbl, m_back in offsets:
        row = {"시점": lbl}
        for c in cols[1:]:
            row[c] = _fmt_val(c, _snap_at_months_ago(series_map_m[c], ref_dt, m_back))
        rows.append(row)
    judge_row = {"시점": "판정"}
    for c in cols[1:]:
        judge_row[c] = _judge(c, _snap_at_months_ago(series_map_m[c], ref_dt, 0))
    rows.append(judge_row)
    return pd.DataFrame(rows, columns=cols), ref_dt.strftime("%Y.%m")


def render_index_trend_regime_chart(index_label: str, close_series: pd.Series, height: int = 300, key: str | None = None) -> None:
    if close_series is None or len(close_series) == 0:
        st.info("추세 구분 차트를 그릴 지수 데이터가 없습니다.")
        return
    s = pd.Series(close_series).dropna().copy()
    s.index = pd.to_datetime(s.index)
    s = s[~s.index.duplicated(keep="last")].sort_index().astype(float)
    if s.empty:
        st.info("추세 구분 차트를 그릴 지수 데이터가 없습니다.")
        return
    ma20 = s.rolling(20, min_periods=20).mean()
    ma60 = s.rolling(60, min_periods=60).mean()
    ma120 = s.rolling(120, min_periods=120).mean()
    valid = ma20.notna() & ma60.notna() & ma120.notna()
    regime = pd.Series("보합추세", index=s.index)
    regime[valid & (ma20 > ma60) & (ma60 > ma120)] = "상승추세"
    regime[valid & (ma20 < ma60) & (ma60 < ma120)] = "하락추세"
    cur_regime = str(regime.iloc[-1])
    badge_styles = {
        "상승추세": ("#2dd4bf", "rgba(45,212,191,0.14)", "rgba(45,212,191,0.45)"),
        "하락추세": ("#fb7185", "rgba(251,113,133,0.14)", "rgba(251,113,133,0.45)"),
        "보합추세": ("#fbbf24", "rgba(245,158,11,0.15)", "rgba(245,158,11,0.48)"),
    }
    fg, bg, bd = badge_styles.get(cur_regime, badge_styles["보합추세"])
    st.markdown(
        f'<div class="lk-subsec-title" style="display:flex;align-items:center;gap:8px;">'
        f'<span>{index_label} 추세 구분 (MA20 / MA60 / MA120)</span>'
        f'<span style="padding:2px 9px;border-radius:999px;font-size:0.72rem;font-weight:700;'
        f'color:{fg};background:{bg};border:1px solid {bd};">{cur_regime}</span></div>',
        unsafe_allow_html=True,
    )
    try:
        import plotly.graph_objects as go
        fig = go.Figure()
        spans: list[tuple[pd.Timestamp, pd.Timestamp, str]] = []
        seg_start, seg_state = s.index[0], str(regime.iloc[0])
        for dt_i, st_i in zip(s.index[1:], regime.iloc[1:]):
            if str(st_i) != seg_state:
                spans.append((seg_start, dt_i, seg_state))
                seg_start, seg_state = dt_i, str(st_i)
        spans.append((seg_start, s.index[-1], seg_state))
        band_colors = {"상승추세": "rgba(45, 212, 191, 0.11)", "하락추세": "rgba(251, 113, 133, 0.11)", "보합추세": "rgba(245, 158, 11, 0.06)"}
        for x0, x1, st_name in spans:
            fig.add_vrect(x0=x0, x1=x1, fillcolor=band_colors.get(st_name, "rgba(148,163,184,0.05)"), layer="below", line_width=0)
        fig.add_trace(go.Scatter(x=s.index, y=s, name=f"{index_label} 종가", mode="lines", line=dict(width=2.2, color="#f8fafc")))
        fig.add_trace(go.Scatter(x=s.index, y=ma20, name="MA20", mode="lines", line=dict(width=1.6, color="#2dd4bf")))
        fig.add_trace(go.Scatter(x=s.index, y=ma60, name="MA60", mode="lines", line=dict(width=1.6, color="#fbbf24")))
        fig.add_trace(go.Scatter(x=s.index, y=ma120, name="MA120", mode="lines", line=dict(width=1.8, color="#38bdf8", dash="dot")))
        fig.update_layout(
            template="plotly_dark", height=height, margin=dict(l=8, r=8, t=10, b=8),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17, 22, 34, 0.55)",
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            xaxis=dict(showgrid=False, color="#94a3b8"), yaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94a3b8"),
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False}, key=key)
    except Exception as e:
        st.caption(f"Plotly 폴백 사용 중: {e}")
        st.line_chart(pd.DataFrame({index_label: s, "MA20": ma20, "MA60": ma60, "MA120": ma120}), height=height, use_container_width=True)


def compute_kc_series(df: pd.DataFrame, ema_p: int = 20, atr_p: int = 20, mult: float = 2.5) -> tuple[pd.Series, pd.Series, pd.Series]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "compute_kc", None)):
        bands = _ext_backend.compute_kc(df, ema_period=int(ema_p), atr_period=int(atr_p), mult=float(mult))
        if isinstance(bands, pd.DataFrame):
            return bands["하단선"], bands["중심선"], bands["상단선"]
        return bands
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    mid = close.ewm(span=max(1, int(ema_p)), adjust=False).mean()
    prev_c = close.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev_c).abs(), (low - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.rolling(max(1, int(atr_p)), min_periods=1).mean()
    return mid - float(mult) * atr, mid, mid + float(mult) * atr


def compute_env_series(df: pd.DataFrame, period: int = 20, pct: float = 30.0) -> tuple[pd.Series, pd.Series, pd.Series]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "compute_env", None)):
        bands = _ext_backend.compute_env(df, period=int(period), pct=float(pct))
        if isinstance(bands, pd.DataFrame):
            return bands["하단선"], bands["중심선"], bands["상단선"]
        return bands
    close = df["close"].astype(float)
    mid = close.rolling(max(1, int(period)), min_periods=1).mean()
    ratio = float(pct) / 100.0
    return mid * (1.0 - ratio), mid, mid * (1.0 + ratio)


def compute_td_setup_series(df: pd.DataFrame) -> pd.DataFrame:
    if _ext_backend is not None and callable(getattr(_ext_backend, "compute_td_setup", None)):
        return _ext_backend.compute_td_setup(df)
    close = df["close"].astype(float)
    prev4 = close.shift(4)
    buy_cond = (close < prev4).fillna(False).to_numpy()
    sell_cond = (close > prev4).fillna(False).to_numpy()
    buy_cnt = np.zeros(len(df), dtype=int)
    sell_cnt = np.zeros(len(df), dtype=int)
    b = s = 0
    for i in range(len(df)):
        if buy_cond[i]:
            b += 1
            s = 0
        elif sell_cond[i]:
            s += 1
            b = 0
        else:
            b = s = 0
        buy_cnt[i] = b
        sell_cnt[i] = s
    return pd.DataFrame({"td_buy_count": buy_cnt, "td_sell_count": sell_cnt}, index=df.index)


def compute_rsi_series(df: pd.DataFrame, period: int = 14) -> pd.Series:
    if _ext_backend is not None and callable(getattr(_ext_backend, "compute_rsi", None)):
        return _ext_backend.compute_rsi(df, period=int(period))
    close = df["close"].astype(float)
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta.clip(upper=0.0))
    p = max(1, int(period))
    avg_gain = gain.ewm(alpha=1.0 / p, adjust=False, min_periods=p).mean()
    avg_loss = loss.ewm(alpha=1.0 / p, adjust=False, min_periods=p).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.where(avg_loss != 0.0, 100.0).where(avg_gain != 0.0, 0.0).fillna(50.0)


def compute_ma_series(df: pd.DataFrame, period: int = 20, ma_type: str = "SMA") -> pd.Series:
    if _ext_backend is not None and callable(getattr(_ext_backend, "compute_ma", None)):
        return _ext_backend.compute_ma(df, period=int(period), ma_type=str(ma_type))
    close = pd.to_numeric(df["close"], errors="coerce").astype(float)
    p = max(1, int(period))
    if str(ma_type).upper() == "EMA":
        return close.ewm(span=p, adjust=False).mean()
    return close.rolling(p, min_periods=1).mean()


def _apply_timing_shift(raw_sig: pd.Series, df: pd.DataFrame, timing: str) -> tuple[pd.Series, pd.Series]:
    close = df["close"].astype(float)
    open_p = df["open"].astype(float) if "open" in df.columns else close
    s_bool = raw_sig.fillna(False).astype(bool)
    if timing in ("터치 다음날 시가", "익일시가"):
        return s_bool.shift(1, fill_value=False), open_p
    if timing in ("터치 다음날 종가", "익일종가"):
        return s_bool.shift(1, fill_value=False), close
    return s_bool, close


def builtin_combine_rules(df: pd.DataFrame, rules: list[dict]) -> tuple[pd.Series, pd.Series, str]:
    if df is None or df.empty or not rules:
        empty_idx = df.index if (df is not None and hasattr(df, "index")) else []
        empty_s = pd.Series(False, index=empty_idx)
        empty_px = df["close"].astype(float) if (df is not None and not df.empty and "close" in df.columns) else pd.Series(dtype=float)
        return empty_s, empty_px, "미설정"
    if _ext_backend is not None and callable(getattr(_ext_backend, "combine_rules", None)):
        return _ext_backend.combine_rules(df, rules)
    close = df["close"].astype(float)
    return pd.Series(False, index=df.index), close.copy(), "미설정"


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
    if _ext_backend is not None and callable(getattr(_ext_backend, "run_backtest_multi", None)):
        return _ext_backend.run_backtest_multi(
            df,
            buy_stages=buy_stages,
            sell_stages=sell_stages,
            tp_pct=tp_pct,
            use_tp=use_tp,
            sl_pct=sl_pct,
            use_sl=use_sl,
            max_hold_days=max_hold_days,
            use_max_hold=use_max_hold,
            fee_pct=fee_pct,
        )
    return pd.DataFrame()


def builtin_calc_trade_metrics(trades_df: pd.DataFrame) -> dict[str, Any]:
    if _ext_backend is not None and callable(getattr(_ext_backend, "calc_trade_metrics", None)):
        m_ext = _ext_backend.calc_trade_metrics(trades_df)
        if isinstance(m_ext, dict) and "cum_ret" in m_ext:
            cum_v = float(m_ext.get("cum_ret", 0.0))
            if np.isfinite(cum_v) and abs(cum_v) < 999999.0:
                return m_ext

    empty = {
        "total_trades": 0, "tp_count": 0, "sl_count": 0,
        "win_count": 0, "loss_count": 0, "win_rate": 0.0,
        "cum_ret": 0.0, "mdd": 0.0, "payoff_ratio": 0.0, "avg_hold": 0.0,
    }
    if trades_df is None or trades_df.empty or "손익률(%)" not in trades_df.columns:
        return empty

    pnl = pd.to_numeric(trades_df["손익률(%)"], errors="coerce").dropna().to_numpy(dtype=float)
    pnl = pnl[np.isfinite(pnl)]
    total_trades = int(len(pnl))
    if total_trades == 0:
        return empty

    pnl_safe = np.clip(pnl, -95.0, 200.0)
    factors = np.clip(1.0 + pnl_safe / 100.0, 0.05, 3.0)
    eq = np.cumprod(factors)
    eq = np.where(np.isfinite(eq), eq, 1.0)

    cum_raw = float((eq[-1] - 1.0) * 100.0)
    if not np.isfinite(cum_raw) or abs(cum_raw) > 100_000.0:
        cum_raw = float(np.sum(pnl_safe))
    cum_ret = round(float(np.clip(cum_raw, -99.99, 100_000.0)), 2)

    peak = np.maximum.accumulate(eq)
    dd = np.where(peak > 0, (eq / peak - 1.0) * 100.0, 0.0)
    dd = dd[np.isfinite(dd)]
    mdd = round(float(np.clip(np.min(dd), -100.0, 0.0)), 2) if len(dd) > 0 else 0.0

    wins = pnl_safe[pnl_safe > 0]
    losses = pnl_safe[pnl_safe < 0]
    tp_count = int(len(wins))
    sl_count = int(len(losses))
    win_rate = round(float((tp_count / total_trades) * 100.0), 1)

    avg_win = float(np.mean(wins)) if len(wins) > 0 else 0.0
    avg_loss = float(np.abs(np.mean(losses))) if len(losses) > 0 else 0.0
    payoff_ratio = round(float(np.clip(avg_win / avg_loss, 0.0, 99.99)), 2) if avg_loss > 0 else 0.0

    avg_hold = (
        round(float(pd.to_numeric(trades_df["보유기간(일)"], errors="coerce").mean()), 1)
        if "보유기간(일)" in trades_df.columns else 0.0
    )

    return {
        "total_trades": total_trades,
        "tp_count": tp_count,
        "sl_count": sl_count,
        "win_count": tp_count,
        "loss_count": sl_count,
        "win_rate": win_rate,
        "cum_ret": cum_ret,
        "mdd": mdd,
        "payoff_ratio": payoff_ratio,
        "avg_hold": avg_hold,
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
    period_highs, period_lows, max_up_pcts, max_dn_pcts = [], [], [], []
    for _, row in out.iterrows():
        edt = pd.to_datetime(row[entry_col], errors="coerce")
        xdt = pd.to_datetime(row[exit_col], errors="coerce")
        if pd.isna(edt) or pd.isna(xdt):
            period_highs.append(np.nan); period_lows.append(np.nan); max_up_pcts.append(np.nan); max_dn_pcts.append(np.nan)
            continue
        e_norm, x_norm = edt.normalize(), xdt.normalize()
        if x_norm < e_norm:
            e_norm, x_norm = x_norm, e_norm
        seg_h, seg_l = high_s.loc[e_norm:x_norm], low_s.loc[e_norm:x_norm]
        ref_px = float(row[entry_px_col]) if entry_px_col and pd.notna(row.get(entry_px_col)) else np.nan
        if (np.isnan(ref_px) or ref_px <= 0) and not p_view.empty:
            pos_arr = p_view.index.get_indexer([e_norm], method="nearest")
            if len(pos_arr) > 0 and pos_arr[0] >= 0:
                ref_px = float(p_view["close"].iloc[pos_arr[0]])
        if not seg_h.empty and not seg_l.empty:
            h_val, l_val = float(seg_h.max()), float(seg_l.min())
        elif exit_px_col and pd.notna(row.get(exit_px_col)):
            base_v = ref_px if ref_px > 0 else float(row[exit_px_col])
            h_val, l_val = max(base_v, float(row[exit_px_col])), min(base_v, float(row[exit_px_col]))
        else:
            h_val, l_val = np.nan, np.nan
        period_highs.append(h_val); period_lows.append(l_val)
        if ref_px and ref_px > 0 and pd.notna(h_val) and pd.notna(l_val):
            max_up_pcts.append(((h_val - ref_px) / ref_px) * 100.0)
            max_dn_pcts.append(((l_val - ref_px) / ref_px) * 100.0)
        else:
            max_up_pcts.append(np.nan); max_dn_pcts.append(np.nan)
    out["구간최고가"] = period_highs; out["구간최저가"] = period_lows
    out["최고상승률(%)"] = max_up_pcts; out["최대낙폭(%)"] = max_dn_pcts
    return out


def _sim_tp_metrics(up_vals: np.ndarray, pnl_vals: np.ndarray, cand_tp: float, fee_pct: float) -> dict:
    n_trades = min(len(up_vals), len(pnl_vals))
    if n_trades == 0:
        return {"cum_pct": 0.0, "hit_cnt": 0, "total_cnt": 0, "win_rate": 0.0}
    sim_rets, hit_cnt = [], 0
    for idx_t in range(n_trades):
        if float(up_vals[idx_t]) >= cand_tp:
            hit_cnt += 1
            sim_rets.append(cand_tp - float(fee_pct))
        else:
            sim_rets.append(float(pnl_vals[idx_t]))
    arr = np.array(sim_rets, dtype=float)
    return {
        "cum_pct": round(float((np.prod(1.0 + arr / 100.0) - 1.0) * 100.0), 2),
        "hit_cnt": hit_cnt, "total_cnt": n_trades,
        "win_rate": round(float((hit_cnt / n_trades) * 100.0), 1),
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
    up_vals, pnl_vals = up_series.iloc[:n_pairs].to_numpy(dtype=float), pnl_series.iloc[:n_pairs].to_numpy(dtype=float)
    tp_rows = []
    for cand_int in range(5, 16):
        m_i = _sim_tp_metrics(up_vals, pnl_vals, float(cand_int), fee_pct)
        tp_rows.append({"목표익절": f"{cand_int}%", "익절도달": f"{m_i['hit_cnt']}/{m_i['total_cnt']}회", "예상승률": m_i["win_rate"], "예상누적손익률": m_i["cum_pct"], "_tp_num": float(cand_int)})
    range_df = pd.DataFrame(tp_rows)
    best_row = range_df.loc[range_df["예상누적손익률"].idxmax()]
    best_tp = float(best_row["_tp_num"])
    notes = ["목표익절 5%~15% 구간을 표시하며, 예상승률은 익절 도달 횟수(도달/전체) 기준으로 산출됩니다."]
    if best_tp > current_tp_pct + 0.5:
        notes.append(f"현재 익절({current_tp_pct:.1f}%)보다 {best_tp:.0f}% 구간에서 수익 여력이 더 크게 나타납니다.")
    elif best_tp < current_tp_pct - 0.5:
        notes.append(f"목표가 도달 전 되밀림이 있어 익절 기준을 {best_tp:.0f}% 수준으로 맞추는 편이 유리합니다.")
    else:
        notes.append(f"현재 익절 기준({current_tp_pct:.1f}%)이 주요 구간({best_tp:.0f}%)과 유사한 수준입니다.")
    return {
        "best_tp": best_tp, "best_cum": float(best_row["예상누적손익률"]), "best_win": float(best_row["예상승률"]),
        "best_hits_label": str(best_row["익절도달"]), "max_rise_val": float(up_series.max()),
        "min_fall_val": float(dn_series.min()) if not dn_series.empty else 0.0,
        "avg_rise_val": float(up_series.mean()), "avg_fall_val": float(dn_series.mean()) if not dn_series.empty else 0.0,
        "filtered_tp_df": range_df.drop(columns=["_tp_num"]).reset_index(drop=True), "notes": notes,
    }


def style_tp_grid_table(df_tp: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        cum_v = float(row.get("예상누적손익률", 0.0))
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name == "예상누적손익률":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if cum_v > 0 else ("color: #fb7185; font-weight: 700;" if cum_v < 0 else "")
            elif col_name == "예상승률":
                styles[idx] = "color: #2dd4bf; font-weight: 700;"
            elif col_name == "목표익절":
                styles[idx] = "font-weight: 700; color: #fbbf24;"
        return styles
    return df_tp.style.apply(_row_style, axis=1).format({"예상승률": "{:.1f}%", "예상누적손익률": "{:+.2f}%"})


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


def style_trades_table(df_trades: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        verdict = str(row.get("판정", ""))
        pnl = float(row.get("손익률(%)", 0.0))
        is_profit = (verdict == "익절") or (verdict != "손절" and pnl > 0)
        is_loss = (verdict == "손절") or (verdict != "익절" and pnl < 0)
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
    fmt_map = {"투자금액(원)": "{:,.0f}", "평균진입가": "{:,.0f}", "청산가": "{:,.0f}", "구간최고가": "{:,.0f}", "구간최저가": "{:,.0f}", "최고상승률(%)": "{:+.2f}%", "최대낙폭(%)": "{:+.2f}%", "보유기간(일)": "{:.0f}", "손익률(%)": "{:+.2f}%"}
    return df_trades.style.apply(_row_style, axis=1).format({k: v for k, v in fmt_map.items() if k in df_trades.columns}, na_rep="-")


def style_vertical_stock_table(df_comp: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        win_v, cum_v = float(row.get("승률(%)", 0.0)), float(row.get("누적 손익률(%)", 0.0))
        tp_v, sl_v = int(row.get("익절 횟수", 0)), int(row.get("손절 횟수", 0))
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
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if cum_v > 0 else ("color: #fb7185; font-weight: 700;" if cum_v < 0 else "")
        return styles
    return df_comp.style.apply(_row_style, axis=1).format({"총 거래횟수": "{:.0f}회", "익절 횟수": "{:.0f}회", "손절 횟수": "{:.0f}회", "승률(%)": "{:.1f}%", "누적 손익률(%)": "{:+.2f}%"})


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
        cum_s = pd.to_numeric(sec_df.get("누적 손익률(%)"), errors="coerce")
        cum_s = cum_s[np.isfinite(cum_s)]
        avg_cum = float(cum_s.mean()) if not cum_s.empty else 0.0
        tot_trades = pd.to_numeric(sec_df.get("총 거래횟수"), errors="coerce").fillna(0).sum()
        st.markdown(f'<div class="lk-subsec-title">{sec} ({len(sec_df)}종목 · 총 {int(tot_trades)}회 · 평균 승률 {avg_win:.1f}% · 평균 누적 {avg_cum:+.2f}%)</div>', unsafe_allow_html=True)
        ev = st.dataframe(
            style_vertical_stock_table(sec_df[display_cols]), use_container_width=True, hide_index=True,
            height=min(520, 44 + len(sec_df) * 36), on_select="rerun", selection_mode="single-row", key=f"bt_sector_table_{s_idx}_{sec}",
        )
        if ev is not None and hasattr(ev, "selection"):
            s_rows = list(getattr(ev.selection, "rows", []) or [])
            if s_rows and 0 <= int(s_rows[0]) < len(sec_df):
                selected_code = str(sec_df.iloc[int(s_rows[0])]["_code"])
    return selected_code


def style_index_analysis_table(df_idx: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        styles = [""] * len(row)
        for idx, col_name in enumerate(list(row.index)):
            if col_name == "지수명":
                styles[idx] = "font-weight: 700; color: #f8fafc;"
            elif col_name in ("전일등락률(%)", "기간수익률(%)"):
                v = float(row.get(col_name, 0.0))
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if v > 0 else ("color: #fb7185; font-weight: 700;" if v < 0 else "")
            elif col_name == "전고점대비(%)":
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if float(row.get(col_name, 0.0)) >= -3.0 else "color: #fb7185; font-weight: 700;"
            elif col_name == "MDD(%)":
                styles[idx] = "color: #fb7185; font-weight: 700;" if float(row.get(col_name, 0.0)) < 0 else "color: #94a3b8; font-weight: 700;"
            elif col_name in ("MA20이격(%)", "MA200이격(%)"):
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if float(row.get(col_name, 0.0)) >= 0 else "color: #fb7185; font-weight: 700;"
            elif col_name == "이평배열":
                s = str(row.get(col_name, ""))
                styles[idx] = "color: #2dd4bf; font-weight: 700;" if "정배열" in s else ("color: #fb7185; font-weight: 700;" if "역배열" in s else "color: #fbbf24; font-weight: 700;")
        return styles
    return df_idx.style.apply(_row_style, axis=1).format({"현포인트": "{:,.2f}", "전일등락률(%)": "{:+.2f}%", "기간수익률(%)": "{:+.2f}%", "전고점대비(%)": "{:+.2f}%", "MDD(%)": "{:+.2f}%", "MA20이격(%)": "{:+.2f}%", "MA200이격(%)": "{:+.2f}%"})


def run_single_stock_backtest(
    df_s: pd.DataFrame, buy1_rules: list[dict], buy1_amt: float,
    buy2_choice: str, buy2_mode: str, buy2_drop: float, buy2_amt: float, buy2_rules: list[dict],
    buy3_choice: str, buy3_mode: str, buy3_drop: float, buy3_amt: float, buy3_rules: list[dict],
    sell_stages_payload: list[dict], tp_pct: float, use_tp: bool, sl_pct: float, use_sl: bool,
    max_hold: int, use_max_hold: bool, fee_pct: float,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    if df_s is None or df_s.empty:
        return pd.DataFrame(), builtin_calc_trade_metrics(pd.DataFrame())

    close_s = pd.to_numeric(df_s["close"], errors="coerce").astype(float)
    b1_sig_s, b1_px_s, _ = builtin_combine_rules(df_s, buy1_rules)
    stages_s: list[dict] = [
        {
            "stage": 1,
            "signal": b1_sig_s,
            "exec_price": b1_px_s,
            "amount_krw": float(buy1_amt),
            "mode": "지표 조건으로 매수",
            "trigger_on": "signal",
            "exec_price_mode": "rule",
        }
    ]

    if buy2_choice != "선택 안 함":
        if buy2_mode == "1차 평단가 대비 하락률(%)":
            stages_s.append({
                "stage": 2,
                "mode": "1차 평단가 대비 하락률(%)",
                "drop_pct": float(buy2_drop),
                "amount_krw": float(buy2_amt),
                "ref_price": "avg_px",        # 누적 평단가 기준(1차 기준 원하면 "first_entry_px")
                "trigger_on": "close",        # 종가 기준 판정
                "exec_price_mode": "close",   # 종가 체결
                "exec_price": close_s,
            })
        elif buy2_rules:
            b2_sig_s, b2_px_s, _ = builtin_combine_rules(df_s, buy2_rules)
            stages_s.append({
                "stage": 2,
                "signal": b2_sig_s,
                "exec_price": b2_px_s,
                "amount_krw": float(buy2_amt),
                "mode": "지표 조건으로 매수",
                "trigger_on": "signal",
                "exec_price_mode": "rule",
            })

    if buy3_choice != "선택 안 함":
        if buy3_mode == "1차 평단가 대비 하락률(%)":
            stages_s.append({
                "stage": 3,
                "mode": "1차 평단가 대비 하락률(%)",
                "drop_pct": float(buy3_drop),
                "amount_krw": float(buy3_amt),
                "ref_price": "avg_px",        # 누적 평단가 기준(1차 기준 원하면 "first_entry_px")
                "trigger_on": "close",        # 종가 기준 판정
                "exec_price_mode": "close",   # 종가 체결
                "exec_price": close_s,
            })
        elif buy3_rules:
            b3_sig_s, b3_px_s, _ = builtin_combine_rules(df_s, buy3_rules)
            stages_s.append({
                "stage": 3,
                "signal": b3_sig_s,
                "exec_price": b3_px_s,
                "amount_krw": float(buy3_amt),
                "mode": "지표 조건으로 매수",
                "trigger_on": "signal",
                "exec_price_mode": "rule",
            })

    sell_stages_built: list[dict] = []
    for s_cfg in (sell_stages_payload or []):
        item_s = dict(s_cfg)
        s_rules = list(item_s.get("rules") or [])
        ind_rules = [r for r in s_rules if r.get("mode") == "지표 목표" or "indicator" in r]
        if ind_rules:
            s_sig, s_px, _ = builtin_combine_rules(df_s, ind_rules)
            item_s["signal"] = s_sig
            item_s["exec_price"] = s_px
        elif item_s.get("mode") == "지표 목표":
            item_s["signal"] = pd.Series(False, index=df_s.index)
            item_s["exec_price"] = close_s
        sell_stages_built.append(item_s)

    t_df_s = builtin_run_backtest_multi(
        df=df_s, buy_stages=stages_s, sell_stages=sell_stages_built,
        tp_pct=float(tp_pct), use_tp=bool(use_tp), sl_pct=float(sl_pct), use_sl=bool(use_sl),
        max_hold_days=int(max_hold), use_max_hold=bool(use_max_hold), fee_pct=float(fee_pct),
    )
    enriched_s = enrich_trades_with_holding_extremes(t_df_s, df_s)
    return enriched_s, builtin_calc_trade_metrics(enriched_s)


def run_multi_stock_vertical_table(
    compare_stocks: list[tuple[str, str, str]], start_str: str, end_str: str,
    buy1_rules: list[dict], buy1_amt: float, buy2_choice: str, buy2_mode: str, buy2_drop: float, buy2_amt: float, buy2_rules: list[dict],
    buy3_choice: str, buy3_mode: str, buy3_drop: float, buy3_amt: float, buy3_rules: list[dict],
    sell_stages_payload: list[dict], tp_pct: float, use_tp: bool, sl_pct: float, use_sl: bool, max_hold: int, use_max_hold: bool, fee_pct: float,
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for c_code, c_name, c_mkt in compare_stocks:
        df_s = load_ohlcv_cached(c_code, start_str, end_str)
        if df_s is None or df_s.empty:
            rows.append({"종목명": c_name, "시장": c_mkt, "_code": c_code, "총 거래횟수": 0, "익절 횟수": 0, "손절 횟수": 0, "승률(%)": 0.0, "누적 손익률(%)": 0.0})
            continue
        enriched_s, m_s = run_single_stock_backtest(df_s, buy1_rules, buy1_amt, buy2_choice, buy2_mode, buy2_drop, buy2_amt, buy2_rules, buy3_choice, buy3_mode, buy3_drop, buy3_amt, buy3_rules, sell_stages_payload, tp_pct, use_tp, sl_pct, use_sl, max_hold, use_max_hold, fee_pct)
        tot_c = int(m_s.get("total_trades", 0))
        if enriched_s is not None and not enriched_s.empty and "판정" in enriched_s.columns:
            tp_c, sl_c = int((enriched_s["판정"].astype(str) == "익절").sum()), int((enriched_s["판정"].astype(str) == "손절").sum())
            if tp_c == 0 and sl_c == 0 and tot_c > 0:
                tp_c, sl_c = int(m_s.get("tp_count", 0)), int(m_s.get("sl_count", 0))
        else:
            tp_c, sl_c = int(m_s.get("tp_count", 0)), int(m_s.get("sl_count", 0))
        rows.append({"종목명": c_name, "시장": c_mkt, "_code": c_code, "총 거래횟수": tot_c, "익절 횟수": tp_c, "손절 횟수": sl_c, "승률(%)": round(float(m_s.get("win_rate", 0.0)), 1), "누적 손익률(%)": round(float(m_s.get("cum_ret", 0.0)), 2)})
    return pd.DataFrame(rows)


# ==========================================================
# [0-3. 전략 이름·조건 빌더·세션 상태 헬퍼]
# ==========================================================
def _line_abbr(line_choice: str) -> str:
    return {"하단선": "LB", "중심선": "MB", "상단선": "UB"}.get(line_choice, line_choice)


def _act_abbr(action_type: str) -> str:
    return {"돌파": "BO", "터치": "T"}.get(action_type, action_type)


def _timing_abbr(timing: str) -> str:
    return {"터치 당일 종가": "종가", "종가": "종가", "터치 다음날 시가": "익일시가", "터치 다음날 종가": "익일종가"}.get(timing, timing)


def _cci_zone_label(item: dict) -> str:
    if "cci_threshold" in item:
        return f"{float(item.get('cci_threshold', -200.0)):g} {item.get('cci_dir', '이하')}"
    return str(item.get("cci_zone", "-200 이하"))


def _cci_abbr(item: dict) -> str:
    period = int(item.get("cci_period", 20))
    if "cci_threshold" in item:
        thr = float(item.get("cci_threshold", -200.0))
        op_sym = "<=" if item.get("cci_dir", "이하") == "이하" else ">="
        return f"CCI{period}{op_sym}{thr:g}"
    return f"CCI{period}_{str(item.get('cci_zone', '-200 이하')).replace(' ', '')}"


def format_rule_item(item: dict) -> str:
    ma200_tag = " [200MA↑]" if bool(item.get("ma200_filter", False)) else ""
    tm = item.get("timing", "종가")
    if item.get("entry_type") == "평단가 하락":
        return f"1차평단가 -{float(item.get('drop_pct', 5.0)):.1f}% → {tm}"
    ind_n = item.get("indicator", "")
    if ind_n == "켈트너채널":
        return f"켈트너채널[{item.get('line_choice', '하단선')}] (EMA{item.get('kc_ema', 20)}/ATR{item.get('kc_atr', 20)}/x{item.get('kc_mult', 2.5):g}) {item.get('action_type', '터치')}{ma200_tag} → {tm}"
    if ind_n == "엔벨로프":
        return f"엔벨로프[{item.get('line_choice', '하단선')}] ({item.get('env_period', 20)}일/{item.get('env_pct', 30.0):g}%) {item.get('action_type', '터치')}{ma200_tag} → {tm}"
    if ind_n == "TD":
        m_lbl = "==" if item.get("td_match", "정확히") == "정확히" else ">="
        return f"TD ({item.get('td_side', '매수')} {m_lbl}{int(item.get('td_bar', 9))}봉){ma200_tag} → {tm}"
    if ind_n == "RSI":
        return f"RSI ({int(item.get('rsi_period', 14))}일 {float(item.get('rsi_threshold', 30.0)):g} {item.get('rsi_dir', '이하')}){ma200_tag} → {tm}"
    if ind_n == "이평선":
        return f"{item.get('ma_type', 'SMA')}{int(item.get('ma_period', 20))} {item.get('ma_dir', '하향이탈')}{ma200_tag} → {tm}"
    return f"CCI ({item.get('cci_period', 20)}일/{_cci_zone_label(item)}){ma200_tag} → {tm}"


def format_sell_rule_item(item: dict) -> str:
    mode_s = item.get("mode", "익절 목표")
    ratio_s = float(item.get("ratio_pct", 0.0))
    if mode_s == "익절 목표":
        return f"비중 {ratio_s:.0f}% · 익절 +{float(item.get('tp_pct', 5.2)):.1f}%"
    ma200_tag = " [200MA↑]" if bool(item.get("ma200_filter", False)) else ""
    ind_n = item.get("indicator", "켈트너채널")
    if ind_n == "켈트너채널":
        desc_i = f"켈트너채널[{item.get('line_choice', '상단선')}] (EMA{item.get('kc_ema', 20)}/ATR{item.get('kc_atr', 20)}/x{item.get('kc_mult', 2.5):g}) {item.get('action_type', '터치')}"
    elif ind_n == "엔벨로프":
        desc_i = f"엔벨로프[{item.get('line_choice', '상단선')}] ({item.get('env_period', 20)}일/{item.get('env_pct', 30.0):g}%) {item.get('action_type', '터치')}"
    elif ind_n == "TD":
        m_lbl = "==" if item.get("td_match", "정확히") == "정확히" else ">="
        desc_i = f"TD ({item.get('td_side', '매도')} {m_lbl}{int(item.get('td_bar', 9))}봉)"
    elif ind_n == "RSI":
        desc_i = f"RSI ({int(item.get('rsi_period', 14))}일 {float(item.get('rsi_threshold', 70.0)):g} {item.get('rsi_dir', '이상')})"
    elif ind_n == "이평선":
        desc_i = f"{item.get('ma_type', 'SMA')}{int(item.get('ma_period', 20))} {item.get('ma_dir', '상향돌파')}"
    else:
        desc_i = f"CCI ({item.get('cci_period', 20)}일/{_cci_zone_label(item)})"
    return f"비중 {ratio_s:.0f}% · {desc_i}{ma200_tag} → {item.get('timing', '종가')}"


def _clean_pct_token(val: str) -> str:
    s = str(val).replace("%", "").strip()
    m = re.search(r"([+-]?\d+(?:\.\d+)?)", s)
    if not m:
        return s
    formatted = f"{float(m.group(1)):g}"
    if formatted.startswith("+"):
        formatted = formatted[1:]
    if not formatted.startswith("-") and m.group(0).startswith("-"):
        formatted = f"-{formatted}"
    return formatted


def build_auto_strategy_name(
    buy1_rules: list[dict], buy2_rules: list[dict], buy3_rules: list[dict],
    sell1_rules: list[dict], sell2_rules: list[dict], sell3_rules: list[dict],
    s1_mode: str, s1_ratio: float, s1_tp: float,
    s2_mode: str, s2_ratio: float, s2_tp: float,
    s3_mode: str, s3_ratio: float, s3_tp: float,
    existing_names: set[str] | None = None,
) -> str:
    b1_ind = [r for r in buy1_rules if r.get("entry_type") != "평단가 하락"]
    if b1_ind:
        r0 = b1_ind[0]
        ind_n = r0.get("indicator", "")
        act_c = _act_abbr(r0.get("action_type", "터치"))
        tm_raw = r0.get("timing", "종가")
        tm_suffix = "" if tm_raw in ("종가", "터치 당일 종가") else f"_{_timing_abbr(tm_raw)}"
        if ind_n == "켈트너채널":
            b1_str = f"KC{int(r0.get('kc_ema', 20))}_{_line_abbr(r0.get('line_choice', '하단선'))}_{act_c}{tm_suffix}"
        elif ind_n == "엔벨로프":
            b1_str = f"ENV{int(r0.get('env_period', 20))}_{_line_abbr(r0.get('line_choice', '하단선'))}_{act_c}{tm_suffix}"
        elif ind_n == "TD":
            b1_str = f"TD_{r0.get('td_side', '매수')}{int(r0.get('td_bar', 9))}{tm_suffix}"
        elif ind_n == "RSI":
            b1_str = f"RSI{int(r0.get('rsi_period', 14))}_{float(r0.get('rsi_threshold', 30.0)):g}{tm_suffix}"
        elif ind_n == "이평선":
            b1_str = f"{r0.get('ma_type', 'SMA')}{int(r0.get('ma_period', 20))}_{r0.get('ma_dir', '하향이탈')}{tm_suffix}"
        else:
            b1_str = f"{_cci_abbr(r0)}{tm_suffix}"
    else:
        b1_str = "NONE"

    extra_parts, seen_extra = [], set()
    for extra_rules in (buy2_rules, buy3_rules):
        for r in extra_rules:
            if r.get("entry_type") == "평단가 하락":
                token = f"-{abs(float(r.get('drop_pct', 5.0))):g}"
            elif r.get("indicator") == "켈트너채널":
                token = f"KC_{_line_abbr(r.get('line_choice', '하단선'))}_{_act_abbr(r.get('action_type', '터치'))}"
            elif r.get("indicator") == "엔벨로프":
                token = f"ENV_{_line_abbr(r.get('line_choice', '하단선'))}_{_act_abbr(r.get('action_type', '터치'))}"
            elif r.get("indicator") == "TD":
                token = f"TD_{r.get('td_side', '매수')}{int(r.get('td_bar', 9))}"
            elif r.get("indicator") == "RSI":
                token = f"RSI{int(r.get('rsi_period', 14))}_{float(r.get('rsi_threshold', 30.0)):g}"
            elif r.get("indicator") == "이평선":
                token = f"{r.get('ma_type', 'SMA')}{int(r.get('ma_period', 20))}"
            elif r.get("indicator") == "CCI":
                token = _cci_abbr(r)
            else:
                continue
            token = token.replace("%", "")
            if token and token not in seen_extra:
                seen_extra.add(token)
                extra_parts.append(token)

    b_tag = f"[B:{(f'{b1_str}/' + '/'.join(extra_parts) if extra_parts else b1_str).replace('%', '')}]"
    s_parts, seen_sell = [], set()
    for s_rules, s_md, s_rt, s_t in [(sell1_rules, s1_mode, s1_ratio, s1_tp), (sell2_rules, s2_mode, s2_ratio, s2_tp), (sell3_rules, s3_mode, s3_ratio, s3_tp)]:
        if s_rules:
            for item in s_rules:
                if float(item.get("ratio_pct", s_rt)) <= 0:
                    continue
                md_v = item.get("mode", s_md)
                if md_v == "익절 목표":
                    token = f"TP{_clean_pct_token(str(float(item.get('tp_pct', s_t))))}"
                else:
                    ind_n = item.get("indicator", "KC")
                    act_c = _act_abbr(item.get("action_type", "터치"))
                    if ind_n == "켈트너채널":
                        token = f"KC_{_line_abbr(item.get('line_choice', '상단선'))}_{act_c}"
                    elif ind_n == "엔벨로프":
                        token = f"ENV_{_line_abbr(item.get('line_choice', '상단선'))}_{act_c}"
                    elif ind_n == "TD":
                        token = f"TD_{item.get('td_side', '매도')}{int(item.get('td_bar', 9))}"
                    elif ind_n == "RSI":
                        token = f"RSI{int(item.get('rsi_period', 14))}_{float(item.get('rsi_threshold', 70.0)):g}"
                    elif ind_n == "이평선":
                        token = f"{item.get('ma_type', 'SMA')}{int(item.get('ma_period', 20))}"
                    else:
                        token = _cci_abbr(item)
                token = token.replace("%", "")
                if token and token not in seen_sell:
                    seen_sell.add(token)
                    s_parts.append(token)
        elif s_rt > 0:
            token = (f"TP{_clean_pct_token(str(s_t))}" if s_md == "익절 목표" else "IND").replace("%", "")
            if token and token not in seen_sell:
                seen_sell.add(token)
                s_parts.append(token)

    s_tag = f"[S:{'/'.join(s_parts).replace('%', '') if s_parts else 'AUTO'}]"
    base_name = f"{b_tag} {s_tag}".replace("%", "")
    if not existing_names or base_name not in existing_names:
        return base_name
    idx = 2
    while f"{base_name}_#{idx}" in existing_names:
        idx += 1
    return f"{base_name}_#{idx}"


def render_buy_stage_builder(
    ref_index: pd.Index, ref_close: pd.Series, ref_df: pd.DataFrame,
    stage_num: int, prefix: str, target_key: str, amt_key: str, choice_key: str, drop_key: str, timing_key: str,
) -> tuple[str, float, float, str, pd.Series, pd.Series]:
    allow_avg_drop = stage_num >= 2
    base_inds = ["켈트너채널", "엔벨로프", "CCI", "TD", "RSI", "이평선"]
    choices = (["선택 안 함", "평단가 하락"] + base_inds) if allow_avg_drop else (["선택 안 함"] + base_inds)
    default_choice = st.session_state.get(choice_key, "선택 안 함")
    if default_choice not in choices:
        default_choice = "선택 안 함"

    cur_amt = float(st.session_state.get(amt_key, DEFAULT_BUY_AMT_KRW))
    cur_drop = float(st.session_state.get(drop_key, 5.0 if stage_num == 2 else 10.0))

    c_amt, c_sel = st.columns([1.15, 1.35])
    with c_amt:
        amt_val = float(st.number_input("금액(원)", min_value=100_000.0, max_value=1_000_000_000.0, value=cur_amt, step=500_000.0, key=amt_key))
    with c_sel:
        selected_entry = st.selectbox("진입기준", options=choices, index=choices.index(default_choice), key=choice_key)

    sig = pd.Series(False, index=ref_index)
    exec_px_s = ref_close.copy()
    drop_val = cur_drop

    if selected_entry == "평단가 하락" and allow_avg_drop:
        d1, d2 = st.columns([1.0, 1.45])
        with d1:
            drop_val = float(st.number_input("하락률(%)", min_value=0.1, max_value=90.0, value=cur_drop, step=0.5, key=drop_key))
        with d2:
            op_d = st.selectbox("연결", ["AND", "OR"], key=f"{prefix}_drop_op")
        if st.button("+ 조건 추가", key=f"{prefix}_add_drop_btn", use_container_width=True):
            st.session_state[target_key].append({"entry_type": "평단가 하락", "drop_pct": float(drop_val), "timing": "종가", "op": op_d})
            st.rerun()

    elif selected_entry in base_inds:
        detail_payload: dict = {"entry_type": "지표", "indicator": selected_entry}
        if selected_entry == "켈트너채널":
            p1, p2, p3 = st.columns(3)
            kc_ema = p1.number_input("EMA", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
            kc_atr = p2.number_input("ATR", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
            kc_mult = p3.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
            detail_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult)})
            l1, l2 = st.columns(2)
            line_choice = l1.selectbox("기준선", ["하단선", "중심선", "상단선"], key=f"{prefix}_line")
            action_type = l2.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            detail_payload.update({"line_choice": line_choice, "action_type": action_type})
        elif selected_entry == "엔벨로프":
            p1, p2 = st.columns(2)
            env_period = p1.number_input("기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
            env_pct = p2.number_input("배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
            detail_payload.update({"env_period": int(env_period), "env_pct": float(env_pct)})
            l1, l2 = st.columns(2)
            line_choice = l1.selectbox("기준선", ["하단선", "중심선", "상단선"], key=f"{prefix}_line")
            action_type = l2.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            detail_payload.update({"line_choice": line_choice, "action_type": action_type})
        elif selected_entry == "TD":
            p1, p2, p3 = st.columns(3)
            td_side = p1.selectbox("TD방향", ["매수", "매도"], key=f"{prefix}_td_side")
            td_bar = int(p2.selectbox("진입봉", [9, 10], index=0, key=f"{prefix}_td_bar"))
            td_match = p3.selectbox("판정", ["정확히", "이상"], key=f"{prefix}_td_match")
            detail_payload.update({"td_side": td_side, "td_bar": td_bar, "td_match": td_match})
        elif selected_entry == "RSI":
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            rsi_period = p1.number_input("RSI기간", min_value=2, max_value=240, value=2, step=1, key=f"{prefix}_rsi_period")
            rsi_dir = p2.selectbox("구분", ["이하", "이상"], key=f"{prefix}_rsi_dir")
            rsi_thr = p3.number_input("기준값", min_value=1.0, max_value=99.0, value=5.0, step=1.0, key=f"{prefix}_rsi_thr")
            detail_payload.update({"rsi_period": int(rsi_period), "rsi_dir": rsi_dir, "rsi_threshold": float(rsi_thr)})
        elif selected_entry == "이평선":
            p1, p2, p3 = st.columns([1.0, 1.0, 1.2])
            ma_type = p1.selectbox("이평구분", ["SMA", "EMA"], key=f"{prefix}_ma_type")
            ma_period = p2.number_input("이평기간", min_value=2, max_value=240, value=200, step=1, key=f"{prefix}_ma_period")
            ma_dir = p3.selectbox("조건", ["이상", "이하", "상향돌파", "하향이탈"], key=f"{prefix}_ma_dir")
            detail_payload.update({"ma_type": ma_type, "ma_period": int(ma_period), "ma_dir": ma_dir})
        else:
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            cci_period = p1.number_input("CCI기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
            cci_dir = p2.selectbox("구분", ["이하", "이상"], key=f"{prefix}_cci_dir")
            cci_thr = p3.number_input("기준값", min_value=-1000.0, max_value=1000.0, value=-200.0, step=10.0, key=f"{prefix}_cci_thr")
            detail_payload.update({"cci_period": int(cci_period), "cci_dir": cci_dir, "cci_threshold": float(cci_thr), "cci_zone": f"{float(cci_thr):g} {cci_dir}"})

        f1, f2 = st.columns([1.45, 1.0])
        ma200_filter = bool(f1.checkbox("200일선 이상만 발동", value=False, key=f"{prefix}_ma200"))
        op = f2.selectbox("연결", ["AND", "OR"], key=f"{prefix}_op")
        if st.button("+ 조건 추가", key=f"{prefix}_add_btn", use_container_width=True):
            detail_payload.update({"timing": "종가", "ma200_filter": ma200_filter, "op": op})
            st.session_state[target_key].append(detail_payload)
            st.rerun()

    current_rules = st.session_state[target_key]
    if not current_rules:
        return "지표 조건으로 매수", amt_val, drop_val, "미설정", sig, exec_px_s

    remove_idx = None
    for idx_r, item in enumerate(current_rules):
        op_prefix = "" if idx_r == 0 else f"**{item.get('op', 'AND')}** · "
        rc1, rc2 = st.columns([3.6, 1.0])
        rc1.caption(f"{idx_r + 1}. {op_prefix}{format_rule_item(item)}")
        if rc2.button("삭제", key=f"{prefix}_del_{idx_r}", use_container_width=True):
            remove_idx = idx_r
    if remove_idx is not None:
        st.session_state[target_key].pop(remove_idx)
        st.rerun()
    if st.button("초기화", key=f"{prefix}_clr_btn", use_container_width=True):
        st.session_state[target_key] = []
        st.rerun()

    indicator_rules = [r for r in current_rules if r.get("entry_type") != "평단가 하락"]
    drop_rules = [r for r in current_rules if r.get("entry_type") == "평단가 하락"]
    ind_expr = ""
    if indicator_rules and ref_df is not None and not ref_df.empty:
        sig, exec_px_s, ind_expr = builtin_combine_rules(ref_df, indicator_rules)
    if drop_rules:
        last_d = drop_rules[-1]
        drop_val = float(last_d.get("drop_pct", drop_val))
        drop_expr = f"1차평단가 -{drop_val:.1f}% (종가)"
    else:
        drop_expr = ""
    final_expr = f"{drop_expr} + {ind_expr}" if (drop_expr and ind_expr) else (drop_expr or ind_expr or "미설정")
    final_mode = "1차 평단가 대비 하락률(%)" if drop_expr else "지표 조건으로 매수"
    st.code(final_expr, language=None)
    return final_mode, amt_val, drop_val, final_expr, sig, exec_px_s


def render_sell_stage_builder(
    ref_index: pd.Index, ref_close: pd.Series, ref_df: pd.DataFrame,
    prefix: str, target_key: str, default_mode: str, default_ratio: float, default_tp: float,
    mode_key: str, ratio_key: str, tp_key: str,
) -> tuple[str, float, float, pd.Series, pd.Series, str]:
    cur_mode = st.session_state.get(mode_key, default_mode)
    if cur_mode not in ("익절 목표", "지표 목표"):
        cur_mode = "익절 목표"
    cur_ratio = float(st.session_state.get(ratio_key, default_ratio))
    cur_tp = float(st.session_state.get(tp_key, default_tp))

    sm, sr, stp = st.columns([1.2, 1.0, 1.1])
    sell_mode = sm.selectbox("매도기준", ["익절 목표", "지표 목표"], index=0 if cur_mode == "익절 목표" else 1, key=mode_key)
    sell_ratio = float(sr.number_input("비중(%)", min_value=0.0, max_value=100.0, value=cur_ratio, step=5.0, key=ratio_key))
    sell_tp = float(stp.number_input("익절목표(%)", min_value=0.1, max_value=200.0, value=cur_tp, step=0.1, key=tp_key)) if sell_mode == "익절 목표" else cur_tp

    ind_sig = pd.Series(False, index=ref_index)
    ind_px = ref_close.copy()
    ind_payload: dict = {}

    if sell_mode == "지표 목표":
        ind = st.selectbox("지표", ["이평선", "RSI", "TD", "켈트너채널", "엔벨로프", "CCI"], key=f"{prefix}_ind")
        ind_payload = {"indicator": ind}

        if ind == "이평선":
            p1, p2, p3 = st.columns([1.0, 1.0, 1.2])
            ma_type = p1.selectbox("이평구분", ["SMA", "EMA"], key=f"{prefix}_ma_type")
            ma_period = p2.number_input("이평기간", min_value=2, max_value=240, value=5, step=1, key=f"{prefix}_ma_period")
            ma_dir = p3.selectbox("조건", ["이상", "상향돌파", "하향이탈", "이하"], key=f"{prefix}_ma_dir")
            ind_payload.update({"ma_type": ma_type, "ma_period": int(ma_period), "ma_dir": ma_dir})
        elif ind == "RSI":
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            rsi_period = p1.number_input("RSI기간", min_value=2, max_value=240, value=14, step=1, key=f"{prefix}_rsi_period")
            rsi_dir = p2.selectbox("구분", ["이상", "이하"], key=f"{prefix}_rsi_dir")
            rsi_thr = p3.number_input("기준값", min_value=1.0, max_value=99.0, value=70.0, step=1.0, key=f"{prefix}_rsi_thr")
            ind_payload.update({"rsi_period": int(rsi_period), "rsi_dir": rsi_dir, "rsi_threshold": float(rsi_thr)})
        elif ind == "TD":
            p1, p2, p3 = st.columns(3)
            td_side = p1.selectbox("TD방향", ["매도", "매수"], key=f"{prefix}_td_side")
            td_bar = int(p2.selectbox("진입봉", [9, 10], index=0, key=f"{prefix}_td_bar"))
            td_match = p3.selectbox("판정", ["정확히", "이상"], key=f"{prefix}_td_match")
            ind_payload.update({"td_side": td_side, "td_bar": td_bar, "td_match": td_match})
        elif ind == "켈트너채널":
            p1, p2, p3 = st.columns(3)
            kc_ema = p1.number_input("EMA", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
            kc_atr = p2.number_input("ATR", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
            kc_mult = p3.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
            l1, l2 = st.columns(2)
            line_choice = l1.selectbox("기준선", ["상단선", "중심선", "하단선"], key=f"{prefix}_line")
            action_type = l2.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            ind_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult), "line_choice": line_choice, "action_type": action_type})
        elif ind == "엔벨로프":
            p1, p2 = st.columns(2)
            env_period = p1.number_input("기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
            env_pct = p2.number_input("배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
            l1, l2 = st.columns(2)
            line_choice = l1.selectbox("기준선", ["상단선", "중심선", "하단선"], key=f"{prefix}_line")
            action_type = l2.selectbox("터치/돌파", ["터치", "돌파"], key=f"{prefix}_act")
            ind_payload.update({"env_period": int(env_period), "env_pct": float(env_pct), "line_choice": line_choice, "action_type": action_type})
        else:
            p1, p2, p3 = st.columns([1.0, 1.0, 1.1])
            cci_period = p1.number_input("CCI기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
            cci_dir = p2.selectbox("구분", ["이상", "이하"], key=f"{prefix}_cci_dir")
            cci_thr = p3.number_input("기준값", min_value=-1000.0, max_value=1000.0, value=200.0, step=10.0, key=f"{prefix}_cci_thr")
            ind_payload.update({"cci_period": int(cci_period), "cci_dir": cci_dir, "cci_threshold": float(cci_thr), "cci_zone": f"{float(cci_thr):g} {cci_dir}"})

        f1, f2 = st.columns([1.4, 1.0])
        ma200_filter = bool(f1.checkbox("200일선 이상만 발동", value=False, key=f"{prefix}_ma200"))
        op = f2.selectbox("연결", ["AND", "OR"], key=f"{prefix}_op")
        ind_payload.update({"timing": "종가", "ma200_filter": ma200_filter, "op": op})

    if st.button("+ 매도 조건 추가", key=f"{prefix}_add_sell_btn", use_container_width=True):
        entry_item = {"mode": sell_mode, "ratio_pct": float(sell_ratio), "tp_pct": float(sell_tp)}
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
            rc1.caption(f"{idx_r + 1}. {op_prefix}{format_sell_rule_item(item)}")
            if rc2.button("삭제", key=f"{prefix}_del_{idx_r}", use_container_width=True):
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
        ind_expr = ""
        if ind_items and ref_df is not None and not ref_df.empty:
            ind_sig, ind_px, ind_expr = builtin_combine_rules(ref_df, ind_items)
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
    for k_name in ["bt_buy1_rules", "bt_buy2_rules", "bt_buy3_rules", "bt_sell1_rules", "bt_sell2_rules", "bt_sell3_rules"]:
        if k_name not in st.session_state:
            st.session_state[k_name] = []
    defaults = {
        "bt_buy1_amt": DEFAULT_BUY_AMT_KRW, "bt_buy1_choice": "선택 안 함",
        "bt_buy2_choice": "선택 안 함", "bt_buy2_mode": "지표 조건으로 매수", "bt_buy2_amt": DEFAULT_BUY_AMT_KRW, "bt_buy2_drop": 5.0, "bt_buy2_drop_timing": "종가",
        "bt_buy3_choice": "선택 안 함", "bt_buy3_mode": "지표 조건으로 매수", "bt_buy3_amt": DEFAULT_BUY_AMT_KRW, "bt_buy3_drop": 10.0, "bt_buy3_drop_timing": "종가",
        "bt_sell1_mode": "익절 목표", "bt_sell1_ratio": 100.0, "bt_sell1_tp": 5.2,
        "bt_sell2_mode": "익절 목표", "bt_sell2_ratio": 0.0, "bt_sell2_tp": 10.0,
        "bt_sell3_mode": "익절 목표", "bt_sell3_ratio": 0.0, "bt_sell3_tp": 15.0,
        "bt_use_tp": True, "bt_tp_pct": 5.2, "bt_use_sl": True, "bt_sl_pct": 10.0,
        "bt_use_max_hold": True, "bt_max_hold": 10, "bt_loaded_strat_name": "", "bt_selected_detail_ticker": "",
    }
    for d_k, d_v in defaults.items():
        if d_k not in st.session_state:
            st.session_state[d_k] = d_v


def load_backtest_payload_into_state(payload: dict) -> None:
    if not payload:
        return
    for r_k in ["bt_buy1_rules", "bt_buy2_rules", "bt_buy3_rules", "bt_sell1_rules", "bt_sell2_rules", "bt_sell3_rules"]:
        st.session_state[r_k] = list(payload.get(r_k, []))
    state_updates = {
        "bt_buy1_amt": float(payload.get("bt_buy1_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy1_choice": payload.get("bt_buy1_choice", "선택 안 함"),
        "bt_buy2_choice": payload.get("bt_buy2_choice", "선택 안 함"),
        "bt_buy2_mode": payload.get("bt_buy2_mode", "지표 조건으로 매수"),
        "bt_buy2_amt": float(payload.get("bt_buy2_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy2_drop": float(payload.get("bt_buy2_drop", 5.0)),
        "bt_buy2_drop_timing": payload.get("bt_buy2_drop_timing", "종가"),
        "bt_buy3_choice": payload.get("bt_buy3_choice", "선택 안 함"),
        "bt_buy3_mode": payload.get("bt_buy3_mode", "지표 조건으로 매수"),
        "bt_buy3_amt": float(payload.get("bt_buy3_amt", DEFAULT_BUY_AMT_KRW)),
        "bt_buy3_drop": float(payload.get("bt_buy3_drop", 10.0)),
        "bt_buy3_drop_timing": payload.get("bt_buy3_drop_timing", "종가"),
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
# [1. 지수분석 탭 - 좌측 고정 지수현황표 + 본문 지수 흐름 차트]
# ==========================================================
if active_tab == "지수분석":
    st.markdown('<div class="lk-detail-banner">지수분석 · 주요 지수 현황 및 흐름</div>', unsafe_allow_html=True)

    st.markdown(
        """
        <style>
        .lk-idx-sticky-box {
            position: sticky;
            top: calc(var(--lk-top-offset) + 2px);
            z-index: 20;
            background: var(--lk-bg-surface);
            border: 1px solid var(--lk-border-strong);
            border-radius: 12px;
            padding: 10px 10px 8px 10px;
            margin-bottom: 12px;
            box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
        }
        .lk-idx-sticky-title {
            font-size: 0.78rem;
            font-weight: 800;
            color: var(--lk-accent-amber-bright);
            margin-bottom: 6px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .lk-idx-mini-tbl {
            width: 100%;
            border-collapse: collapse;
            font-size: 0.69rem;
            font-variant-numeric: tabular-nums;
        }
        .lk-idx-mini-tbl th {
            color: var(--lk-text-secondary);
            font-weight: 700;
            text-align: right;
            padding: 5px 4px;
            border-bottom: 1px solid var(--lk-border-strong);
            white-space: nowrap;
        }
        .lk-idx-mini-tbl th:first-child {
            text-align: left;
        }
        .lk-idx-mini-tbl td {
            padding: 5px 4px;
            text-align: right;
            border-bottom: 1px solid rgba(148, 163, 184, 0.08);
            white-space: nowrap;
            color: var(--lk-text-primary);
        }
        .lk-idx-mini-tbl td:first-child {
            text-align: left;
            font-weight: 700;
        }
        .lk-idx-pos { color: #2dd4bf !important; font-weight: 700; }
        .lk-idx-neg { color: #fb7185 !important; font-weight: 700; }
        .lk-idx-flat { color: #94a3b8 !important; font-weight: 600; }
        .lk-chart-sub {
            font-size: 0.72rem;
            color: var(--lk-text-secondary);
        }

        </style>
        """,
        unsafe_allow_html=True,
    )

    left_idx, main_idx = st.columns([1.22, 2.78], gap="large")

    with left_idx:
        with st.expander("지수 조회 설정", expanded=False):
            idx_start = st.date_input("시작일", value=date(2020, 1, 1), key="idx_start_dt")
            idx_end = st.date_input("마감일", value=date.today(), key="idx_end_dt")
            group_opts = ["전체"] + sorted({str(x.get("group", "")) for x in INDEX_UNIVERSE if x.get("group")})
            idx_group = st.selectbox("시장/그룹 필터", options=group_opts, key="idx_group_filter")

    filtered_univ = [
        x for x in INDEX_UNIVERSE
        if idx_group == "전체" or str(x.get("group", "")) == idx_group
    ] or list(INDEX_UNIVERSE)

    fetch_start_s = (min(idx_start, date.today() - timedelta(days=400)) - timedelta(days=30)).strftime("%Y-%m-%d")
    fetch_end_s = (max(idx_end, date.today()) + timedelta(days=2)).strftime("%Y-%m-%d")

    def _pct_since(s: pd.Series, cut_ts: pd.Timestamp) -> float | None:
        sub = s[s.index >= cut_ts]
        if len(sub) < 2 or float(sub.iloc[0]) == 0:
            return None
        return float((sub.iloc[-1] / sub.iloc[0] - 1.0) * 100.0)

    def _fmt_cls(v: float | None) -> tuple[str, str]:
        if v is None or np.isnan(v):
            return "-", "lk-idx-flat"
        cls = "lk-idx-pos" if v > 0 else ("lk-idx-neg" if v < 0 else "lk-idx-flat")
        return f"{v:+.2f}%", cls

    series_map: dict[str, pd.Series] = {}
    summary_rows: list[dict[str, Any]] = []

    ref_today = pd.Timestamp(max(idx_end, date.today()))
    cut_1w = ref_today - timedelta(days=7)
    cut_6m = ref_today - timedelta(days=183)
    ytd_prev_end = pd.Timestamp(ref_today.year, 1, 1) - timedelta(days=1)

    for item in filtered_univ:
        label = str(item.get("label", item.get("key", "")))
        ticker = str(item.get("yf_ticker") or item.get("key") or "")
        df_i = load_ohlcv_cached(ticker, fetch_start_s, fetch_end_s)
        if df_i is None or df_i.empty or "close" not in df_i.columns:
            continue
        s_c = pd.to_numeric(df_i["close"], errors="coerce").dropna()
        if s_c.empty:
            continue
        s_c.index = pd.to_datetime(s_c.index).tz_localize(None)
        s_c = s_c[~s_c.index.duplicated(keep="last")].sort_index()
        series_map[label] = s_c

        last_px = float(s_c.iloc[-1])
        ret_1w = _pct_since(s_c, cut_1w)
        ret_6m = _pct_since(s_c, cut_6m)

        ytd_sub = s_c[s_c.index <= ytd_prev_end]
        if not ytd_sub.empty and float(ytd_sub.iloc[-1]) != 0:
            ret_ytd = float((last_px / float(ytd_sub.iloc[-1]) - 1.0) * 100.0)
        else:
            ret_ytd = _pct_since(s_c, pd.Timestamp(ref_today.year, 1, 1))

        peak_px = float(s_c.max())
        from_high = float((last_px / peak_px - 1.0) * 100.0) if peak_px > 0 else None

        ma20_last = float(s_c.rolling(20, min_periods=20).mean().iloc[-1]) if len(s_c) >= 20 else np.nan
        ma60_last = float(s_c.rolling(60, min_periods=60).mean().iloc[-1]) if len(s_c) >= 60 else np.nan
        ma120_last = float(s_c.rolling(120, min_periods=120).mean().iloc[-1]) if len(s_c) >= 120 else np.nan

        if not (np.isnan(ma20_last) or np.isnan(ma60_last) or np.isnan(ma120_last)):
            if ma20_last > ma60_last > ma120_last:
                trend_lbl = "상승"
            elif ma20_last < ma60_last < ma120_last:
                trend_lbl = "하락"
            else:
                trend_lbl = "보합"
        else:
            trend_lbl = "보합"

        summary_rows.append({
            "지수": label,
            "종가": f"{last_px:,.2f}",
            "주간": ret_1w,
            "6개월": ret_6m,
            "YTD": ret_ytd,
            "고점대비": from_high,
            "추세": trend_lbl,
        })

    with left_idx:
        trend_cls_map = {
            "상승": "lk-idx-pos",
            "하락": "lk-idx-neg",
            "보합": "lk-idx-flat",
        }
        rows_html = []
        for r in summary_rows:
            w_txt, w_cls = _fmt_cls(r["주간"])
            m6_txt, m6_cls = _fmt_cls(r["6개월"])
            y_txt, y_cls = _fmt_cls(r["YTD"])
            h_txt, h_cls = _fmt_cls(r["고점대비"])
            t_txt = str(r.get("추세", "보합"))
            t_cls = trend_cls_map.get(t_txt, "lk-idx-flat")
            rows_html.append(
                f"<tr>"
                f"<td>{r['지수']}</td>"
                f"<td>{r['종가']}</td>"
                f"<td class='{w_cls}'>{w_txt}</td>"
                f"<td class='{m6_cls}'>{m6_txt}</td>"
                f"<td class='{y_cls}'>{y_txt}</td>"
                f"<td class='{h_cls}'>{h_txt}</td>"
                f"<td class='{t_cls}'>{t_txt}</td>"
                f"</tr>"
            )
        tbl_html = (
            '<div class="lk-idx-sticky-box">'
            '<div class="lk-idx-sticky-title"><span>주요 지수 현황</span><span class="lk-chart-sub">기준일 '
            f'{ref_today.strftime("%m.%d")}</span></div>'
            '<table class="lk-idx-mini-tbl">'
            '<thead><tr><th>지수</th><th>종가</th><th>주간</th><th>6개월</th><th>YTD</th><th>고점대비</th><th>추세</th></tr></thead>'
            f'<tbody>{"".join(rows_html)}</tbody>'
            '</table></div>'
        )
        st.markdown(tbl_html, unsafe_allow_html=True)

        st.markdown(
            '<div class="lk-footnote">추세 기준: MA20 &gt; MA60 &gt; MA120 상승 · MA20 &lt; MA60 &lt; MA120 하락 · 그 외 보합</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div class="lk-subsec-title">미국 거시지표 현황</div>', unsafe_allow_html=True)
        neutral_rate = st.number_input(
            "중립금리(%)",
            min_value=0.0,
            max_value=10.0,
            value=2.50,
            step=0.25,
            key="us_macro_neutral_rate",
        )
        macro_df, macro_ym = build_us_macro_matrix(neutral_rate=float(neutral_rate))
        if macro_df.empty:
            st.caption(macro_ym or "미국 거시지표 데이터를 불러오지 못했습니다.")
        else:
            m_cls_map = {
                "양호": "lk-idx-pos",
                "완화": "lk-idx-pos",
                "보통": "lk-idx-flat",
                "긴축": "lk-idx-neg",
                "악화": "lk-idx-neg",
            }
            m_cols = list(macro_df.columns)
            th_html = "".join(f"<th>{c}</th>" for c in m_cols)
            tr_html = []
            for _, r_m in macro_df.iterrows():
                is_judge = str(r_m["시점"]) == "판정"
                tds = []
                for c in m_cols:
                    txt = str(r_m[c])
                    cls = m_cls_map.get(txt, "") if is_judge else ""
                    cls_attr = f" class='{cls}'" if cls else ""
                    tds.append(f"<td{cls_attr}>{txt}</td>")
                tr_html.append(f"<tr>{''.join(tds)}</tr>")

            m_tbl_html = (
                '<div class="lk-idx-sticky-box" style="position:static;box-shadow:none;">'
                f'<div class="lk-idx-sticky-title"><span>미국 매크로</span><span class="lk-chart-sub">기준 {macro_ym}</span></div>'
                '<div style="overflow-x:auto;">'
                '<table class="lk-idx-mini-tbl">'
                f"<thead><tr>{th_html}</tr></thead>"
                f"<tbody>{''.join(tr_html)}</tbody>"
                "</table></div></div>"
            )
            st.markdown(m_tbl_html, unsafe_allow_html=True)
            st.markdown(
                '<div class="lk-footnote">'
                "판정 기준: 기준금리(중립±0.5%p 밖 긴축/완화) · CPI/PPI(&gt;4% 악화) · 채산성(CPI-PPI &lt;=-2%p 악화) · "
                "실업률(&lt;=6% 양호) · 주택가격 YoY(&gt;=0% 양호) · 장단기금리차(&gt;=0% 양호) · 예대율(&gt;=90% 악화)"
                "</div>",
                unsafe_allow_html=True,
            )

    with main_idx:
        with st.expander("지수 흐름 차트", expanded=True):
            st.caption("ETF쇼핑 스타일 · 기간/기준 토글 반영")

            if not series_map:
                st.warning("지수 시세 데이터를 불러오지 못했습니다.")
            else:
                all_labels = list(series_map.keys())
                default_picks = [x for x in ["코스피", "S&P 500", "나스닥", "환율(원/달러)"] if x in all_labels] or all_labels[:3]

                c_rng, c_mode, c_picks = st.columns([1.3, 1.0, 2.2])
                with c_rng:
                    rng_choice = st.radio(
                        "기간",
                        options=["1M", "3M", "6M", "YTD", "1Y", "3Y", "ALL"],
                        index=3,
                        horizontal=True,
                        label_visibility="collapsed",
                        key="idx_flow_range",
                    )
                with c_mode:
                    scale_mode = st.selectbox(
                        "표시 기준",
                        options=["정규화 수익률(%)", "원지수(pt/원)"],
                        index=0,
                        label_visibility="collapsed",
                        key="idx_flow_scale",
                    )
                with c_picks:
                    picked_labels = st.multiselect(
                        "비교 지수",
                        options=all_labels,
                        default=default_picks,
                        label_visibility="collapsed",
                        key="idx_flow_picks",
                    )

                if not picked_labels:
                    picked_labels = default_picks

                range_days = {"1M": 31, "3M": 92, "6M": 183, "1Y": 365, "3Y": 1095}
                plot_dict: dict[str, pd.Series] = {}
                for lbl in picked_labels:
                    s = series_map.get(lbl)
                    if s is None or s.empty:
                        continue
                    if rng_choice == "YTD":
                        sub = s[s.index >= pd.Timestamp(ref_today.year, 1, 1)]
                    elif rng_choice == "ALL":
                        sub = s[s.index >= pd.Timestamp(idx_start)]
                    else:
                        sub = s[s.index >= ref_today - timedelta(days=range_days[rng_choice])]
                    if sub.empty:
                        sub = s
                    if scale_mode == "정규화 수익률(%)":
                        base_v = float(sub.iloc[0])
                        plot_dict[lbl] = ((sub / base_v) - 1.0) * 100.0 if base_v != 0 else sub
                    else:
                        plot_dict[lbl] = sub

                plot_df = pd.DataFrame(plot_dict).sort_index().ffill()
                if plot_df.empty:
                    st.info("선택한 기간에 표시할 차트 데이터가 없습니다.")
                else:
                    try:
                        import plotly.graph_objects as go

                        palette = ["#38bdf8", "#2dd4bf", "#fbbf24", "#fb7185", "#a78bfa", "#34d399"]
                        fig = go.Figure()
                        for i, col in enumerate(plot_df.columns):
                            fig.add_trace(
                                go.Scatter(
                                    x=plot_df.index,
                                    y=plot_df[col],
                                    name=col,
                                    mode="lines",
                                    line=dict(width=2.2, color=palette[i % len(palette)]),
                                    hovertemplate="%{x|%Y-%m-%d}<br>%{fullData.name}: %{y:+.2f}"
                                    + ("%" if scale_mode == "정규화 수익률(%)" else "")
                                    + "<extra></extra>",
                                )
                            )
                        fig.update_layout(
                            template="plotly_dark",
                            height=520,
                            margin=dict(l=8, r=8, t=12, b=8),
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(17, 22, 34, 0.55)",
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                            xaxis=dict(showgrid=False, color="#94a3b8"),
                            yaxis=dict(
                                gridcolor="rgba(148,163,184,0.12)",
                                color="#94a3b8",
                                ticksuffix="%" if scale_mode == "정규화 수익률(%)" else "",
                            ),
                            hovermode="x unified",
                        )
                        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
                    except Exception as e:
                        st.caption(f"Plotly 폴백 사용 중: {e}")
                        st.line_chart(plot_df, height=520, use_container_width=True)

        with st.expander("상승/하락 추세 구분 차트 (MA20 / MA60 / MA120)", expanded=True):
            st.caption("단일 지수 + 20/60/120일 이평선 · 3개 정배열=상승추세, 3개 역배열=하락추세, 그 외=보합추세")

            if not series_map:
                st.warning("추세 구분 차트를 그릴 지수 시세 데이터가 없습니다.")
            else:
                trend_labels = list(series_map.keys())
                default_t_idx = trend_labels.index("코스피") if "코스피" in trend_labels else 0
                c_t_sel, c_t_rng = st.columns([1.4, 2.6])
                with c_t_sel:
                    sel_trend_lbl = st.selectbox(
                        "추세 구분 지수",
                        options=trend_labels,
                        index=default_t_idx,
                        label_visibility="collapsed",
                        key="idx_trend_regime_pick",
                    )
                with c_t_rng:
                    t_rng_choice = st.radio(
                        "추세 조회 기간",
                        options=["6M", "1Y", "3Y", "ALL"],
                        index=2,
                        horizontal=True,
                        label_visibility="collapsed",
                        key="idx_trend_regime_range",
                    )

                s_raw = series_map[sel_trend_lbl].dropna().sort_index()
                t_days_map = {"6M": 183, "1Y": 365, "3Y": 1095}
                if t_rng_choice == "ALL":
                    s_view = s_raw[s_raw.index >= pd.Timestamp(idx_start)]
                else:
                    s_view = s_raw[s_raw.index >= ref_today - timedelta(days=t_days_map[t_rng_choice])]
                if s_view.empty:
                    s_view = s_raw

                ma20 = s_view.rolling(20, min_periods=20).mean()
                ma60 = s_view.rolling(60, min_periods=60).mean()
                ma120 = s_view.rolling(120, min_periods=120).mean()

                valid_ma = ma20.notna() & ma60.notna() & ma120.notna()
                regime_s = pd.Series("보합추세", index=s_view.index)
                regime_s[valid_ma & (ma20 > ma60) & (ma60 > ma120)] = "상승추세"
                regime_s[valid_ma & (ma20 < ma60) & (ma60 < ma120)] = "하락추세"

                cur_regime = str(regime_s.iloc[-1])
                if cur_regime == "상승추세":
                    b_fg, b_bg, b_bd = "#10b981", "rgba(16,185,129,0.16)", "rgba(16,185,129,0.5)"
                elif cur_regime == "하락추세":
                    b_fg, b_bg, b_bd = "#fb7185", "rgba(251,113,133,0.14)", "rgba(251,113,133,0.45)"
                else:
                    b_fg, b_bg, b_bd = "#fbbf24", "rgba(245,158,11,0.15)", "rgba(245,158,11,0.48)"

                st.markdown(
                    f'<div class="lk-subsec-title" style="display:flex;align-items:center;gap:8px;">'
                    f'<span>{sel_trend_lbl}</span>'
                    f'<span style="padding:2px 9px;border-radius:999px;font-size:0.72rem;font-weight:700;'
                    f'color:{b_fg};background:{b_bg};border:1px solid {b_bd};">{cur_regime}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

                try:
                    import plotly.graph_objects as go

                    spans: list[tuple[pd.Timestamp, pd.Timestamp, str]] = []
                    seg_start = s_view.index[0]
                    seg_state = str(regime_s.iloc[0])
                    for dt_i, st_i in zip(s_view.index[1:], regime_s.iloc[1:]):
                        st_str = str(st_i)
                        if st_str != seg_state:
                            spans.append((seg_start, dt_i, seg_state))
                            seg_start = dt_i
                            seg_state = st_str
                    spans.append((seg_start, s_view.index[-1], seg_state))

                    band_colors = {
                        "상승추세": "rgba(16, 185, 129, 0.12)",
                        "하락추세": "rgba(251, 113, 133, 0.12)",
                        "보합추세": "rgba(245, 158, 11, 0.06)",
                    }

                    fig_t = go.Figure()
                    for x0, x1, st_name in spans:
                        fig_t.add_vrect(
                            x0=x0, x1=x1,
                            fillcolor=band_colors.get(st_name, "rgba(148,163,184,0.05)"),
                            layer="below", line_width=0,
                        )
                    fig_t.add_trace(
                        go.Scatter(
                            x=s_view.index, y=s_view, name=f"{sel_trend_lbl} 종가",
                            mode="lines", line=dict(width=3.0, color="#10b981"),
                            hovertemplate="%{x|%Y-%m-%d}<br>종가: %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_t.add_trace(
                        go.Scatter(
                            x=s_view.index, y=ma20, name="MA20",
                            mode="lines", line=dict(width=2.2, color="#fbbf24"),
                            hovertemplate="%{x|%Y-%m-%d}<br>MA20: %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_t.add_trace(
                        go.Scatter(
                            x=s_view.index, y=ma60, name="MA60",
                            mode="lines", line=dict(width=2.2, color="#38bdf8"),
                            hovertemplate="%{x|%Y-%m-%d}<br>MA60: %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_t.add_trace(
                        go.Scatter(
                            x=s_view.index, y=ma120, name="MA120",
                            mode="lines", line=dict(width=2.4, color="#f43f5e", dash="dash"),
                            hovertemplate="%{x|%Y-%m-%d}<br>MA120: %{y:,.2f}<extra></extra>",
                        )
                    )
                    fig_t.update_layout(
                        template="plotly_dark",
                        height=500,
                        margin=dict(l=8, r=8, t=12, b=8),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(17, 22, 34, 0.55)",
                        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
                        xaxis=dict(showgrid=False, color="#94a3b8"),
                        yaxis=dict(gridcolor="rgba(148,163,184,0.12)", color="#94a3b8"),
                        hovermode="x unified",
                    )
                    st.plotly_chart(fig_t, use_container_width=True, config={"displayModeBar": False}, key="idx_trend_regime_chart")
                except Exception as e:
                    st.caption(f"Plotly 폴백 사용 중: {e}")
                    st.line_chart(
                        pd.DataFrame({sel_trend_lbl: s_view, "MA20": ma20, "MA60": ma60, "MA120": ma120}),
                        height=500,
                        use_container_width=True,
                    )

    st.stop()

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
elif active_tab == "백테스트2":
    import bt2
    bt2.render(load_ohlcv_cached, gs_load, gs_save)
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
            ind_name = str(r.get("indicator", ""))
            txt = str(r)
            if ind_name == "켈트너채널" or "KC" in txt or "켈트너" in txt or "Keltner" in txt:
                has_kc = True
                for k in ("kc_ema", "ema_len", "ma_len", "length", "period"):
                    if k in r and r[k]:
                        try:
                            ema_len = int(r[k])
                            break
                        except Exception:
                            pass
                for k in ("kc_atr", "atr_len", "atr_period"):
                    if k in r and r[k]:
                        try:
                            atr_len = int(r[k])
                            break
                        except Exception:
                            pass
                for k in ("kc_mult", "mult", "multiplier", "factor"):
                    if k in r and r[k]:
                        try:
                            mult = float(r[k])
                            break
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
        atr = tr.rolling(max(1, atr_len), min_periods=1).mean()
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
                        st_num = int(float(str(last_tr.get(stage_col, 1)).replace("차", "")))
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
                        "bt_use_tp": bool(st.session_state.get("bt_use_tp", True)),
                        "bt_tp_pct": float(st.session_state.get("bt_tp_pct", 5.2)),
                        "bt_use_sl": bool(st.session_state.get("bt_use_sl", True)),
                        "bt_sl_pct": float(st.session_state.get("bt_sl_pct", 10.0)),
                        "bt_use_max_hold": bool(st.session_state.get("bt_use_max_hold", True)),
                        "bt_max_hold": int(st.session_state.get("bt_max_hold", 10)),
                    }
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
               _today_kst = _kst_today()
               if st.session_state.get("bt_end_date") == date(2026, 12, 17):
                   st.session_state["bt_end_date"] = _today_kst
               end_date = st.date_input("종료일", value=_today_kst, key="bt_end_date")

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

        buy2_amt_eff = float(st.session_state.get("bt_buy2_amt", buy2_amt))
        buy2_drop_eff = float(st.session_state.get("bt_buy2_drop", buy2_drop))
        buy3_amt_eff = float(st.session_state.get("bt_buy3_amt", buy3_amt))
        buy3_drop_eff = float(st.session_state.get("bt_buy3_drop", buy3_drop))

        sell_stages_payload: list[dict] = []
        for n, st_mode, st_ratio, st_tp in [
            (1, s1_mode, s1_ratio, s1_tp),
            (2, s2_mode, s2_ratio, s2_tp),
            (3, s3_mode, s3_ratio, s3_tp),
        ]:
            if float(st_ratio) > 0:
                item_s = {"mode": st_mode, "ratio_pct": float(st_ratio), "tp_pct": float(st_tp)}
                if st_mode == "지표 목표":
                    item_s["rules"] = [r for r in st.session_state.get(f"bt_sell{n}_rules", []) if r.get("mode") == "지표 목표"]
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
                    f'<strong>{buy2_amt_eff:,.0f}원</strong> · {buy2_expr}</div>'
                )
            if st.session_state.get("bt_buy3_choice", "선택 안 함") != "선택 안 함":
                b_lines.append(
                    f'<div class="lk-line"><span class="lk-pill-buy">3차 매수</span>'
                    f'<strong>{buy3_amt_eff:,.0f}원</strong> · {buy3_expr}</div>'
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
                all_trades = []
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
                            buy2_drop=buy2_drop_eff,
                            buy2_amt=buy2_amt_eff,
                            buy2_rules=st.session_state.get("bt_buy2_rules", []),
                            buy3_choice=st.session_state.get("bt_buy3_choice", "선택 안 함"),
                            buy3_mode=buy3_mode,
                            buy3_drop=buy3_drop_eff,
                            buy3_amt=buy3_amt_eff,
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
                        if enriched_s is not None and not enriched_s.empty:
                            all_trades.append(enriched_s.assign(종목명=c_name, 코드=c_code))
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
                st.session_state["bt_all_trades"] = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()

            res_df = st.session_state.get("bt_multi_vertical_df")
            if res_df is None or res_df.empty:
                st.info(f"전체 {len(stock_items_all)}개 종목이 준비되었습니다. 좌측 '3. 종목 비교 설정'의 **'선택 종목 비교 실행'** 버튼을 눌러 한 번에 조회하세요.")
            else:
                res_df = res_df.copy()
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
                    selected_sector = st.selectbox("섹터 구분", options=sector_options, key="bt_res_sector_select")
                with f_col2:
                    selected_status = st.selectbox("상태 구분", options=status_options, key="bt_res_status_select")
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
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">평균 거래 횟수</div><div class="lk-kpi-num">{avg_trades:.1f}회</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">평균 익절 횟수</div><div class="lk-kpi-num lk-pos">{avg_tp:.1f}회</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">평균 손절 횟수</div><div class="lk-kpi-num lk-neg">{avg_sl:.1f}회</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">평균 승률</div><div class="lk-kpi-num lk-pos">{avg_win:.1f}%</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">평균 누적 수익률</div><div class="lk-kpi-num {avg_ret_cls}">{avg_ret:+.2f}%</div></div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                show_cols = [
                    "종목명", "섹터", "시장", "총 거래횟수", "익절 횟수", "손절 횟수",
                    "승률(%)", "누적 손익률(%)", "상태", "괴리율",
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
        analysis.render(st.session_state.get("bt_all_trades"), load_ohlcv_cached, end_str)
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
                buy2_drop=buy2_drop_eff,
                buy2_amt=buy2_amt_eff,
                buy2_rules=st.session_state.get("bt_buy2_rules", []),
                buy3_choice=st.session_state.get("bt_buy3_choice", "선택 안 함"),
                buy3_mode=buy3_mode,
                buy3_drop=buy3_drop_eff,
                buy3_amt=buy3_amt_eff,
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
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">총 거래 횟수</div><div class="lk-kpi-num">{tot_tr}회</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">승률</div><div class="lk-kpi-num lk-pos">{win_rt:.1f}%</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">누적 손익률</div><div class="lk-kpi-num {cum_cls}">{cum_rt:+.2f}%</div></div>
                            <div class="lk-kpi-cell"><div class="lk-kpi-lbl">MDD / 손익비</div><div class="lk-kpi-num lk-neg">{mdd_v:.2f}% / {payoff_v:.2f}</div></div>
                        </div>
                        <div class="lk-footnote">대상 종목: {d_name} ({d_code}) · {d_mkt} · 평균 보유기간: {avg_h_v:.1f}일</div>
                        """,
                        unsafe_allow_html=True,
                    )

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

            with st.expander("유효성 평가 분석", expanded=True):
                if not enriched_d.empty:
                    diag_d = analyze_strategy_validity(enriched_d, current_tp_pct=float(tp_pct), fee_pct=float(fee_pct))
                    render_validity_analysis_content(diag_d)
                else:
                    st.caption("체결된 거래 내역이 없어 유효성 평가 분석을 표시할 수 없습니다.")


# ==========================================================
# [4. 자산배분]
# ==========================================================

elif active_tab == "자산배분":
    left_a, right_a = st.columns([1.3, 3.2], gap="large")
    all_tk = list(ALLOC_ETF_INFO.keys())

    with left_a:
        with st.expander("자산배분 설정", expanded=True):
            a_start = st.date_input("시작일", value=date(2020, 1, 1), key="al_s_dt")
            a_end = st.date_input("마감일", value=_kst_today(), key="al_e_dt")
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

                failed = [t for t in picked_etfs if t not in series_map]
                if failed:
                    st.warning(f"조회 실패로 계산에서 제외: {', '.join(failed)}")

                # 선택한 자산의 데이터가 모두 있는 날부터 계산
                px = pd.DataFrame(series_map).sort_index().ffill().dropna()

                if len(px) < 2:
                    st.info("계산할 데이터가 부족합니다. 기간이나 ETF를 확인해 주세요.")
                else:
                    ret = px.pct_change().fillna(0.0)
                    w0 = np.ones(len(px.columns)) / len(px.columns)
                    freq = {"월별": "M", "분기별": "Q", "연별": "Y"}.get(rebal)
                    per = px.index.to_period(freq) if freq else None

                    w, val, values = w0.copy(), float(cap), []
                    for i, r in enumerate(ret.values):
                        if per is not None and i > 0 and per[i] != per[i - 1]:
                            val *= 1 - float(fee) / 100 * np.abs(w - w0).sum()  # 사고판 금액에 수수료
                            w = w0.copy()
                        grown = w * (1 + r)
                        val *= grown.sum()
                        w = grown / grown.sum()
                        values.append(val)

                    eq = np.array(values)
                    cum_pct = ((eq[-1] / float(cap)) - 1.0) * 100.0
                    peak_eq = np.maximum.accumulate(eq)
                    mdd_a = float(((eq / peak_eq) - 1.0).min() * 100.0)

                    st.markdown(
                        f'<div class="lk-kpi-grid">'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">최종 평가금</div><div class="lk-kpi-num">{eq[-1]:,.0f}원</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">누적 수익률</div><div class="lk-kpi-num {"lk-pos" if cum_pct >= 0 else "lk-neg"}">{cum_pct:+.2f}%</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">MDD</div><div class="lk-kpi-num lk-neg">{mdd_a:+.2f}%</div></div>'
                        f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">편입 자산 수</div><div class="lk-kpi-num">{len(px.columns)}개</div></div>'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    st.caption(f"계산 기간: {px.index[0]:%Y-%m-%d} ~ {px.index[-1]:%Y-%m-%d}")
                    st.line_chart(pd.DataFrame({"포트폴리오": eq}, index=px.index))

# ==========================================================
# [5. 포트폴리오 탭 - 좌측 패널(계좌/기입) + 본문 요약/시각화/표]
# ==========================================================
REB_PORTFOLIOS_FILE = "lk_rebalance_portfolios.json"

REB_EXTRA_UNIVERSE: list[tuple[str, str, str]] = [
    ("QQQ", "Invesco QQQ Trust", "US_ETF"),
    ("IVV", "iShares Core S&P 500 ETF", "US_ETF"),
    ("IEF", "iShares 7-10 Year Treasury ETF", "US_ETF"),
    ("GLDM", "SPDR Gold MiniShares Trust", "US_ETF"),
    ("411060", "ACE KRX금현물", "KR_ETF"),
    ("486290", "ACE 미국배당다우존스", "KR_ETF"),
    ("483280", "TIGER 미국배당다우존스", "KR_ETF"),
    ("494300", "KODEX 미국배당다우존스", "KR_ETF"),
    ("148070", "KIWOOM 국고채10년", "KR_ETF"),
    ("133690", "TIGER 미국나스닥100", "KR_ETF"),
    ("102110", "TIGER 200", "KR_ETF"),
    ("309230", "ACE 미국WideMoat동일가중", "KR_ETF"),
    ("251350", "KODEX MSCI선진국", "KR_ETF"),
    ("182480", "TIGER 미국MSCI리츠(합성 H)", "KR_ETF"),
]


def _reb_normalize_code(code: str, name: str = "") -> str:
    c = str(code or "").strip().upper()
    n = str(name or "").strip()
    if c in ("합성 H", "합성H", "") or ("MSCI리츠" in n and c != "182480"):
        return "182480"
    return c


def _reb_extract_code(selected_search: str, code_to_name: dict[str, str]) -> tuple[str, str]:
    s = str(selected_search or "").strip()
    m = re.search(r"\(([0-9A-Za-z.-]+)\)\s*·", s)
    if m:
        code = m.group(1).strip().upper()
    else:
        all_parens = re.findall(r"\(([^()]+)\)", s)
        code = all_parens[-1].strip().upper() if all_parens else ""
    code = _reb_normalize_code(code, s)
    name = code_to_name.get(code) or re.sub(r"\s*\([^()]+\)\s*·.*$", "", s).strip()
    return code, name


def _reb_merged_universe() -> list[tuple[str, str, str]]:
    base = get_stocks_cached() if "get_stocks_cached" in globals() else DEFAULT_STOCK_UNIVERSE
    seen: set[str] = set()
    merged: list[tuple[str, str, str]] = []
    for code, name, mkt in list(REB_EXTRA_UNIVERSE) + list(base):
        c = str(code).strip().upper()
        if c and c not in seen:
            seen.add(c)
            merged.append((c, str(name).strip(), str(mkt).strip()))
    return merged


def _load_reb_portfolios() -> dict[str, Any]:
    data = gs_load("portfolios") or {"기본 계좌": {"cash": 0.0, "holdings": []}}
    for payload in data.values():
        for row in payload.get("holdings", []):
            row["코드"] = _reb_normalize_code(row.get("코드", ""), row.get("종목명", ""))
    return data


def _save_reb_portfolios(data: dict[str, Any]) -> None:
    gs_save("portfolios", data)


def _reb_fetch_price(code: str, fallback_px: float, name: str = "") -> float:
    clean_code = _reb_normalize_code(code, name)
    if not clean_code:
        return float(fallback_px or 0.0)
    end_s = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    start_s = (date.today() - timedelta(days=20)).strftime("%Y-%m-%d")
    try:
        df_px = load_ohlcv_cached(clean_code, start_s, end_s)
        if df_px is not None and not df_px.empty and "close" in df_px.columns:
            vals = pd.to_numeric(df_px["close"], errors="coerce").dropna()
            if not vals.empty and float(vals.iloc[-1]) > 0:
                return float(vals.iloc[-1])
    except Exception:
        pass
    return float(fallback_px or 0.0)


def _style_reb_holdings_table(df_view: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        styles = [""] * len(row)
        pnl_pct = float(row.get("수익률", 0.0) or 0.0)
        pnl_amt = float(row.get("수익금", 0.0) or 0.0)
        w_diff = float(row.get("비중차이", 0.0) or 0.0)
        cur_w = float(row.get("비중", 0.0) or 0.0)
        tgt_w = float(row.get("목표비중", 0.0) or 0.0)

        for idx, col in enumerate(row.index):
            if col == "종목명":
                styles[idx] = "font-weight: 800; color: #f8fafc;"
            elif col == "코드":
                styles[idx] = "color: #94a3b8; font-weight: 600;"
            elif col in ("수익률", "수익금"):
                v = pnl_pct if col == "수익률" else pnl_amt
                if v > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 800; background: rgba(45, 212, 191, 0.09);"
                elif v < 0:
                    styles[idx] = "color: #fb7185; font-weight: 800; background: rgba(251, 113, 133, 0.09);"
            elif col == "목표비중":
                styles[idx] = "color: #e2e8f0; font-weight: 600;"
            elif col == "비중":
                if abs(cur_w - tgt_w) >= 5.0:
                    styles[idx] = "color: #fbbf24; font-weight: 800; background: rgba(245, 158, 11, 0.14);"
                elif cur_w > tgt_w:
                    styles[idx] = "color: #fb7185; font-weight: 700; background: rgba(251, 113, 133, 0.09);"
                elif cur_w < tgt_w:
                    styles[idx] = "color: #2dd4bf; font-weight: 700; background: rgba(45, 212, 191, 0.09);"
                else:
                    styles[idx] = "color: #cbd5e1; font-weight: 700;"
            elif col == "비중차이":
                if w_diff > 0:
                    styles[idx] = "color: #2dd4bf; font-weight: 800; background: rgba(45, 212, 191, 0.14);"
                elif w_diff < 0:
                    styles[idx] = "color: #fbbf24; font-weight: 800; background: rgba(245, 158, 11, 0.14);"
                else:
                    styles[idx] = "color: #94a3b8; font-weight: 600;"
        return styles

    return df_view.style.apply(_row_style, axis=1).format({
        "평가금액": "{:,.0f}",
        "수익률": "{:+.2f}%",
        "수익금": "{:+,.0f}",
        "현재주가": "{:,.0f}",
        "평단가": "{:,.0f}",
        "수량": "{:,.4f}",
        "목표비중": "{:.2f}%",
        "비중": "{:.2f}%",
        "비중차이": "{:+.2f}%p",
    })


if active_tab == "포트폴리오":
    st.markdown('<div class="lk-detail-banner">포트폴리오 · 리밸런싱 시트</div>', unsafe_allow_html=True)

    if "lk_reb_portfolios" not in st.session_state:
        st.session_state["lk_reb_portfolios"] = _load_reb_portfolios()
    store = st.session_state["lk_reb_portfolios"]

    for payload in store.values():
        if isinstance(payload, dict):
            for row in payload.get("holdings", []):
                row["코드"] = _reb_normalize_code(row.get("코드", ""), row.get("종목명", ""))

    acct_names = list(store.keys())
    cur_acct = st.session_state.get("lk_reb_active_acct")
    if cur_acct not in store:
        cur_acct = acct_names[0]
        st.session_state["lk_reb_active_acct"] = cur_acct

    left_panel, main_panel = st.columns([1.05, 2.95], gap="large")

    with left_panel:
        with st.expander("1. 포트폴리오 관리", expanded=True):
            tab_load, tab_create = st.tabs(["계좌 불러오기", "계좌 생성"])

            with tab_load:
                picked_acct = st.selectbox(
                    "저장된 계좌",
                    options=acct_names,
                    index=acct_names.index(cur_acct),
                    key="reb_acct_select",
                )
                if picked_acct != cur_acct:
                    st.session_state["lk_reb_active_acct"] = picked_acct
                    st.rerun()

                c_save, c_del = st.columns(2)
                with c_save:
                    if st.button("저장", use_container_width=True, key="reb_btn_save_acct"):
                        _save_reb_portfolios(store)
                        st.success("저장 완료")
                with c_del:
                    if st.button("삭제", use_container_width=True, key="reb_btn_del_acct"):
                        if len(store) <= 1:
                            st.warning("최소 1개 계좌 필요")
                        else:
                            del store[picked_acct]
                            st.session_state["lk_reb_active_acct"] = next(iter(store.keys()))
                            _save_reb_portfolios(store)
                            st.rerun()

            with tab_create:
                new_acct_name = st.text_input(
                    "새 계좌 이름",
                    placeholder="예: ISA, 연금저축",
                    key="reb_new_acct_name",
                )
                if st.button("계좌 생성", use_container_width=True, key="reb_btn_create_acct"):
                    name_clean = (new_acct_name or "").strip()
                    if not name_clean:
                        st.warning("계좌 이름을 입력하세요.")
                    elif name_clean in store:
                        st.warning("이미 있는 계좌입니다.")
                    else:
                        store[name_clean] = {"cash": 0.0, "holdings": []}
                        st.session_state["lk_reb_active_acct"] = name_clean
                        _save_reb_portfolios(store)
                        st.rerun()

        acct_data = store.setdefault(picked_acct, {"cash": 0.0, "holdings": []})
        holdings: list[dict[str, Any]] = acct_data.setdefault("holdings", [])

        with st.expander("2. 종목 검색 / 입력", expanded=True):
            universe = _reb_merged_universe()
            code_to_name = {str(c).strip().upper(): str(n).strip() for c, n, _ in universe}
            search_options = [f"{name} ({code}) · {mkt}" for code, name, mkt in universe]

            selected_search = st.selectbox("종목 검색", options=search_options, key="reb_search_pick")
            in_avg = st.number_input("평단가", min_value=0.0, value=0.0, step=100.0, key="reb_input_avg")
            in_qty = st.number_input("보유수량", min_value=0.0, value=0.0, step=1.0, key="reb_input_qty")

            if st.button("기록", use_container_width=True, key="reb_btn_record"):
                clean_code, clean_name = _reb_extract_code(selected_search, code_to_name)

                if not clean_code:
                    st.warning("종목을 선택하세요.")
                elif in_qty <= 0:
                    st.warning("보유수량은 0보다 커야 합니다.")
                else:
                    merged = False
                    for row in holdings:
                        row_code = _reb_normalize_code(row.get("코드", ""), row.get("종목명", ""))
                        if row_code == clean_code:
                            old_qty = float(row.get("수량", 0.0) or 0.0)
                            old_avg = float(row.get("평단가", 0.0) or 0.0)
                            new_qty = old_qty + float(in_qty)
                            new_avg = (
                                ((old_qty * old_avg) + (float(in_qty) * float(in_avg))) / new_qty
                                if new_qty > 0
                                else float(in_avg)
                            )
                            row["종목명"] = clean_name
                            row["코드"] = clean_code
                            row["거래일"] = date.today().strftime("%Y-%m-%d")
                            row["수량"] = new_qty
                            row["평단가"] = new_avg
                            merged = True
                            break
                    if not merged:
                        holdings.append({
                            "종목명": clean_name,
                            "코드": clean_code,
                            "거래일": date.today().strftime("%Y-%m-%d"),
                            "평단가": float(in_avg),
                            "수량": float(in_qty),
                            "목표비중": 0.0,
                        })
                    _save_reb_portfolios(store)
                    st.rerun()

    with main_panel:
        if not holdings:
            st.info(f"**{picked_acct}** 계좌에 보유 종목이 없습니다. 좌측 '2. 종목 검색 / 입력'에서 기록해 주세요.")
            st.stop()

        universe_now = _reb_merged_universe()
        name_map = {str(c).strip().upper(): str(n).strip() for c, n, _ in universe_now}

        enriched_rows = []
        total_eval = 0.0
        total_cost = 0.0

        for h in holdings:
            name_raw = str(h.get("종목명", "") or "").strip()
            code = _reb_normalize_code(h.get("코드", ""), name_raw)
            h["코드"] = code
            name = name_raw or name_map.get(code, code)
            avg_px = float(pd.to_numeric(h.get("평단가", 0.0), errors="coerce") or 0.0)
            qty = float(pd.to_numeric(h.get("수량", 0.0), errors="coerce") or 0.0)
            target_w = float(pd.to_numeric(h.get("목표비중", 0.0), errors="coerce") or 0.0)
            cur_px = _reb_fetch_price(code, avg_px, name)

            eval_amt = cur_px * qty
            cost_amt = avg_px * qty
            pnl_amt = eval_amt - cost_amt
            pnl_pct = ((pnl_amt / cost_amt) * 100.0) if cost_amt > 0 else 0.0

            total_eval += eval_amt
            total_cost += cost_amt
            enriched_rows.append({
                "종목명": name,
                "코드": code,
                "평가금액": eval_amt,
                "목표비중": target_w,
                "평단가": avg_px,
                "수량": qty,
                "현재주가": cur_px,
                "수익률": pnl_pct,
                "수익금": pnl_amt,
            })

        total_pnl = total_eval - total_cost
        total_pnl_pct = ((total_pnl / total_cost) * 100.0) if total_cost > 0 else 0.0
        target_sum = sum(r["목표비중"] for r in enriched_rows)

        with st.expander(f"결과 요약 및 보유 종목 · {picked_acct}", expanded=True):
            st.markdown(
                f'<div class="lk-kpi-grid">'
                f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">총평가액</div><div class="lk-kpi-num">{total_eval:,.0f}원</div></div>'
                f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">총수익금</div><div class="lk-kpi-num {"lk-pos" if total_pnl >= 0 else "lk-neg"}">{total_pnl:+,.0f}원</div></div>'
                f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">총수익률</div><div class="lk-kpi-num {"lk-pos" if total_pnl_pct >= 0 else "lk-neg"}">{total_pnl_pct:+.2f}%</div></div>'
                f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">목표비중 합계</div><div class="lk-kpi-num {"lk-gold" if abs(target_sum - 100.0) > 0.01 else "lk-pos"}">{target_sum:.1f}%</div></div>'
                f'</div>',
                unsafe_allow_html=True,
            )

            table_rows = []
            for r in enriched_rows:
                cur_w = (r["평가금액"] / total_eval * 100.0) if total_eval > 0 else 0.0
                weight_diff = round(float(r["목표비중"]) - cur_w, 2)

                table_rows.append({
                    "종목명": r["종목명"],
                    "코드": r["코드"],
                    "평가금액": round(r["평가금액"], 0),
                    "수익률": round(r["수익률"], 2),
                    "수익금": round(r["수익금"], 0),
                    "현재주가": round(r["현재주가"], 2),
                    "평단가": round(r["평단가"], 2),
                    "수량": round(r["수량"], 4),
                    "목표비중": round(r["목표비중"], 2),
                    "비중": round(cur_w, 2),
                    "비중차이": weight_diff,
                })

            display_cols = [
                "종목명", "코드", "평가금액", "수익률", "수익금",
                "현재주가", "평단가", "수량", "목표비중", "비중", "비중차이",
            ]
            df_view = pd.DataFrame(table_rows, columns=display_cols)

            st.markdown('<div class="lk-subsec-title">보유 종목</div>', unsafe_allow_html=True)
            try:
                st.dataframe(_style_reb_holdings_table(df_view), use_container_width=True, hide_index=True)
            except Exception:
                st.dataframe(df_view, use_container_width=True, hide_index=True)

            with st.expander("목표비중 입력 / 종목 수정·삭제 / 순서 변경", expanded=False):
                st.caption("표에서 행을 클릭해 선택한 뒤 [▲ 위로] / [▼ 아래로]로 순서를 바꾸세요.")

                order_df = pd.DataFrame([
                    {
                        "순번": i + 1,
                        "종목명": r.get("종목명", ""),
                        "코드": r.get("코드", ""),
                        "목표비중": float(r.get("목표비중", 0.0) or 0.0),
                        "수량": float(r.get("수량", 0.0) or 0.0),
                        "평단가": float(r.get("평단가", 0.0) or 0.0),
                    }
                    for i, r in enumerate(holdings)
                ])

                ev_order = st.dataframe(
                    order_df,
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    key=f"reb_order_table_{picked_acct}",
                )

                sel_rows = []
                if ev_order is not None and hasattr(ev_order, "selection"):
                    sel_rows = list(getattr(ev_order.selection, "rows", []) or [])
                sel_idx = int(sel_rows[0]) if sel_rows else None

                c_info, c_up, c_dn = st.columns([6.0, 1.0, 1.0])
                with c_info:
                    if sel_idx is not None and 0 <= sel_idx < len(holdings):
                        st.markdown(
                            f"선택됨: **{sel_idx + 1}. {holdings[sel_idx].get('종목명', '')}** "
                            f"<span style='color:#94a3b8;'>({holdings[sel_idx].get('코드', '')})</span>",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown("<span style='color:#94a3b8;'>이동할 행을 표에서 선택하세요.</span>", unsafe_allow_html=True)
                with c_up:
                    if st.button(
                        "▲ 위로",
                        key=f"reb_tbl_up_{picked_acct}",
                        disabled=(sel_idx is None or sel_idx <= 0),
                        use_container_width=True,
                    ):
                        holdings[sel_idx - 1], holdings[sel_idx] = holdings[sel_idx], holdings[sel_idx - 1]
                        _save_reb_portfolios(store)
                        st.rerun()
                with c_dn:
                    if st.button(
                        "▼ 아래로",
                        key=f"reb_tbl_dn_{picked_acct}",
                        disabled=(sel_idx is None or sel_idx >= len(holdings) - 1),
                        use_container_width=True,
                    ):
                        holdings[sel_idx + 1], holdings[sel_idx] = holdings[sel_idx], holdings[sel_idx + 1]
                        _save_reb_portfolios(store)
                        st.rerun()

                st.divider()
                edit_df = st.data_editor(
                    pd.DataFrame(holdings),
                    num_rows="dynamic",
                    use_container_width=True,
                    hide_index=True,
                    key=f"reb_holdings_editor_{picked_acct}",
                )
                if st.button("목표비중·수정 반영 및 저장", key="reb_btn_apply_edit"):
                    edited_rows = edit_df.to_dict(orient="records")
                    for row in edited_rows:
                        row["코드"] = _reb_normalize_code(row.get("코드", ""), row.get("종목명", ""))
                    acct_data["holdings"] = edited_rows
                    _save_reb_portfolios(store)
                    st.rerun()

        with st.expander("수익률 분석", expanded=True):
            codes_avail = [r["코드"] for r in enriched_rows if r["코드"]]
            qty_map = {r["코드"]: float(r["수량"]) for r in enriched_rows if r["코드"]}

            if not codes_avail:
                st.info("분석할 보유 종목이 없습니다.")
            else:
                fetch_years = 10
                start_dt = (date.today() - timedelta(days=365 * fetch_years + 45)).strftime("%Y-%m-%d")
                end_dt = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")

                close_map: dict[str, pd.Series] = {}
                for c in codes_avail:
                    df_h = load_ohlcv_cached(c, start_dt, end_dt)
                    if df_h is not None and not df_h.empty and "close" in df_h.columns:
                        s_c = pd.to_numeric(df_h["close"], errors="coerce").dropna()
                        s_c.index = pd.to_datetime(s_c.index).tz_localize(None)
                        close_map[c] = s_c[~s_c.index.duplicated(keep="last")].sort_index()

                if not close_map:
                    st.info("시세 데이터를 불러오지 못했습니다.")
                else:
                    px_df = pd.DataFrame(close_map).sort_index().ffill().dropna(how="all")
                    px_df = px_df[px_df > 0].dropna(how="all")

                    if px_df.empty:
                        st.info("유효한 시세 데이터가 없습니다.")
                    else:
                        # 목표비중 벡터 구성(합계 > 0이면 정규화, 아니면 현재 평가금액 비중/균등 비중 폴백)
                        cols_px = list(px_df.columns)
                        tgt_map = {
                            str(r.get("코드", "") or "").strip().upper(): max(0.0, float(r.get("목표비중", 0.0) or 0.0))
                            for r in enriched_rows
                        }
                        tgt_sum = sum(tgt_map.get(c, 0.0) for c in cols_px)
                        if tgt_sum > 0:
                            w_target = np.array([tgt_map.get(c, 0.0) / tgt_sum for c in cols_px], dtype=float)
                        else:
                            eval_map = {
                                str(r.get("코드", "") or "").strip().upper(): max(0.0, float(r.get("평가금액", 0.0) or 0.0))
                                for r in enriched_rows
                            }
                            e_sum = sum(eval_map.get(c, 0.0) for c in cols_px)
                            if e_sum > 0:
                                w_target = np.array([eval_map.get(c, 0.0) / e_sum for c in cols_px], dtype=float)
                            else:
                                w_target = np.full(len(cols_px), 1.0 / max(len(cols_px), 1), dtype=float)

                        def _is_period_end(prev_dt: pd.Timestamp, cur_dt: pd.Timestamp, mode: str) -> bool:
                            if mode == "월":
                                return (prev_dt.year, prev_dt.month) != (cur_dt.year, cur_dt.month)
                            if mode == "분기":
                                return (prev_dt.year, (prev_dt.month - 1) // 3) != (cur_dt.year, (cur_dt.month - 1) // 3)
                            if mode == "반기":
                                return (prev_dt.year, (prev_dt.month - 1) // 6) != (cur_dt.year, (cur_dt.month - 1) // 6)
                            if mode == "연":
                                return prev_dt.year != cur_dt.year
                            return False

                        def _build_rebal_series_period_end(
                            prices_df: pd.DataFrame,
                            weights: np.ndarray,
                            mode: str,
                        ) -> pd.Series:
                            idx = prices_df.index
                            n_rows, n_cols = prices_df.shape
                            if n_rows == 0 or n_cols == 0:
                                return pd.Series(dtype=float)

                            px_filled = prices_df.ffill().bfill()
                            rets = px_filled.pct_change().fillna(0.0).to_numpy(dtype=float)

                            # 최초 유효 거래일 기준 초기 비중 배분
                            port_val = 100.0
                            cur_w = weights.copy()
                            out = np.empty(n_rows, dtype=float)
                            out[0] = port_val

                            for i in range(1, n_rows):
                                # 직전 거래일이 주기 말일이었다면(즉 i번째 거래일 시작 시점) 리밸런싱 반영
                                if _is_period_end(idx[i - 1], idx[i], mode):
                                    cur_w = weights.copy()
                                r_i = rets[i]
                                grown = cur_w * (1.0 + r_i)
                                step_grow = float(np.sum(grown))
                                port_val *= step_grow if step_grow > 0 else 1.0
                                cur_w = grown / step_grow if step_grow > 0 else weights.copy()
                                out[i] = port_val

                            return pd.Series(out, index=idx)

                        # 0. 리밸런싱 구분 선택창
                        reb_mode = st.selectbox(
                            "리밸런싱 구분",
                            options=["Buy & Hold", "월", "분기", "반기", "연"],
                            index=2,
                            format_func=lambda m: "Buy & Hold" if m == "Buy & Hold" else f"{m}말 리밸런싱",
                            key="reb_period_mode",
                        )

                        if reb_mode == "Buy & Hold":
                            val_series = pd.Series(0.0, index=px_df.index)
                            for c in cols_px:
                                val_series = val_series + px_df[c].ffill().fillna(0.0) * qty_map.get(c, 0.0)
                            val_series = val_series[val_series > 0].dropna()
                        else:
                            val_series = _build_rebal_series_period_end(px_df, w_target, reb_mode)
                            val_series = val_series[val_series > 0].dropna()

                        if val_series.empty:
                            st.info("유효한 평가금액 시계열이 없습니다.")
                        else:
                            def _period_ret_pct(s: pd.Series, days: int) -> float | None:
                                cut = pd.Timestamp(date.today() - timedelta(days=days))
                                sub = s[s.index >= cut]
                                if len(sub) < 2 or float(sub.iloc[0]) <= 0:
                                    return None
                                return float((sub.iloc[-1] / sub.iloc[0] - 1.0) * 100.0)

                            # 연환산 수익률(CAGR, 최대 10년 반영 시계열 기준)
                            cagr_pct: float | None = None
                            if len(val_series) >= 2 and float(val_series.iloc[0]) > 0:
                                yrs = max((val_series.index[-1] - val_series.index[0]).days / 365.25, 1 / 365.25)
                                cagr_pct = float(((val_series.iloc[-1] / val_series.iloc[0]) ** (1.0 / yrs) - 1.0) * 100.0)

                            # 최대낙폭(MDD, 최대 10년 반영 시계열 기준)
                            mdd_all_pct = float(((val_series / val_series.cummax()) - 1.0).min() * 100.0)

                            # 월별 수익률 시리즈
                            m_ret = val_series.resample("ME").last().pct_change().dropna() * 100.0
                            cur_ym = pd.Timestamp(date.today()).to_period("M")
                            m_ret_cur_month = m_ret[m_ret.index.to_period("M") == cur_ym]
                            if not m_ret_cur_month.empty:
                                month_ret_pct: float | None = float(m_ret_cur_month.iloc[-1])
                            else:
                                prev_m_last = val_series[val_series.index < pd.Timestamp(date.today().replace(day=1))]
                                month_ret_pct = (
                                    float((val_series.iloc[-1] / prev_m_last.iloc[-1] - 1.0) * 100.0)
                                    if not prev_m_last.empty and float(prev_m_last.iloc[-1]) > 0
                                    else None
                                )

                            # 올해 수익률(YTD, 전년 말일 대비)
                            ytd_base = val_series[val_series.index < pd.Timestamp(date.today().year, 1, 1)]
                            ytd_ret_pct: float | None = (
                                float((val_series.iloc[-1] / ytd_base.iloc[-1] - 1.0) * 100.0)
                                if not ytd_base.empty and float(ytd_base.iloc[-1]) > 0
                                else None
                            )

                            best_m_pct = float(m_ret.max()) if not m_ret.empty else None
                            worst_m_pct = float(m_ret.min()) if not m_ret.empty else None
                            ret_1y = _period_ret_pct(val_series, 365)
                            ret_3y = _period_ret_pct(val_series, 365 * 3)
                            ret_5y = _period_ret_pct(val_series, 365 * 5)

                            def _fmt_kpi(v: float | None) -> tuple[str, str]:
                                if v is None or np.isnan(v):
                                    return "-", ""
                                txt = f"{v:+.2f}%"
                                cls = "lk-pos" if v > 0 else ("lk-neg" if v < 0 else "")
                                return txt, cls

                            actual_yrs = max((val_series.index[-1] - val_series.index[0]).days / 365.25, 0.0)
                            mode_badge = "Buy & Hold" if reb_mode == "Buy & Hold" else f"{reb_mode}말 리밸런싱"
                            period_range_txt = (
                                f"{val_series.index[0].strftime('%Y.%m')} ~ {val_series.index[-1].strftime('%Y.%m')} "
                                f"· {mode_badge} · 최대 10년 ({actual_yrs:.1f}년 반영)"
                            )

                            kpi_specs = [
                                ("연환산 수익률 (최대 10Y)", *_fmt_kpi(cagr_pct)),
                                ("최대낙폭 (최대 10Y)", *_fmt_kpi(mdd_all_pct)),
                                ("이번달 수익률 (전월말 기준)", *_fmt_kpi(month_ret_pct)),
                                ("올해 수익률 (전년말 기준)", *_fmt_kpi(ytd_ret_pct)),
                                ("월최고 수익률 (최대 10Y)", *_fmt_kpi(best_m_pct)),
                                ("월최저 수익률 (최대 10Y)", *_fmt_kpi(worst_m_pct)),
                                ("1년 수익률 (최근 365일)", *_fmt_kpi(ret_1y)),
                                ("3년 수익률 (최근 3년)", *_fmt_kpi(ret_3y)),
                                ("5년 수익률 (최근 5년)", *_fmt_kpi(ret_5y)),
                            ]
                            cards_html = "".join(
                                f'<div class="lk-kpi-cell">'
                                f'<div class="lk-kpi-lbl">{lbl}</div>'
                                f'<div class="lk-kpi-num {cls}">{txt}</div>'
                                f'</div>'
                                for lbl, txt, cls in kpi_specs
                            )

                            # 1. 수익률 요약 (최상단)
                            st.markdown(
                                f'<div class="lk-subsec-title">수익률 요약 '
                                f'<span style="color:#94a3b8; font-weight:500; font-size:0.72rem;">· {period_range_txt}</span></div>',
                                unsafe_allow_html=True,
                            )
                            st.markdown(
                                f'<div class="lk-kpi-grid" style="grid-template-columns: repeat(3, minmax(0, 1fr)); margin-bottom: 6px;">'
                                f'{cards_html}</div>',
                                unsafe_allow_html=True,
                            )
                            st.markdown(
                                '<div class="lk-footnote">'
                                '※ 월/분기/반기/연 선택 시 각 주기 말일 종가 기준으로 목표비중 리밸런싱이 반영되며, '
                                '최대 10Y 항목은 실제 반영 기간 기준입니다. 이번달·올해는 각각 전월말/전년말 대비, 1·3·5년은 최근 경과 기간 대비입니다.'
                                '</div>',
                                unsafe_allow_html=True,
                            )

                           # 2. 누적 수익률 차트 + 바로 밑에 분석기간/대조군 한 줄 배치
                            st.markdown('<div class="lk-subsec-title">포트폴리오 합산 누적 수익률(%) vs 대조군</div>', unsafe_allow_html=True)
                            ctrl_years = st.session_state.get("reb_ana_years", 5)
                            ctrl_bench = st.session_state.get("reb_ana_benchmarks", ["S&P 500", "코스피"])

                            cut_ts = pd.Timestamp(date.today() - timedelta(days=365 * int(ctrl_years)))
                            val_cut = val_series[val_series.index >= cut_ts]
                            if val_cut.empty:
                                val_cut = val_series

                            base_v = float(val_cut.iloc[0]) if float(val_cut.iloc[0]) > 0 else 1.0
                            port_cum_pct = ((val_cut / base_v) - 1.0) * 100.0
                            dd_pct = ((val_cut / val_cut.cummax()) - 1.0) * 100.0

                            comp_dict: dict[str, pd.Series] = {"포트폴리오": port_cum_pct}
                            bench_tickers = {
                                "S&P 500": "^GSPC",
                                "코스피": "^KS11",
                            }
                            for b_label in ctrl_bench:
                                b_sym = bench_tickers.get(b_label)
                                if not b_sym:
                                    continue
                                df_b = load_ohlcv_cached(b_sym, start_dt, end_dt)
                                if df_b is not None and not df_b.empty and "close" in df_b.columns:
                                    s_b = pd.to_numeric(df_b["close"], errors="coerce").dropna()
                                    s_b.index = pd.to_datetime(s_b.index).tz_localize(None)
                                    s_b = s_b[~s_b.index.duplicated(keep="last")].sort_index()
                                    s_b = s_b.reindex(val_cut.index).ffill()
                                    if not s_b.dropna().empty and float(s_b.dropna().iloc[0]) > 0:
                                        b_base = float(s_b.dropna().iloc[0])
                                        comp_dict[b_label] = ((s_b / b_base) - 1.0) * 100.0

                            comp_df = pd.DataFrame(comp_dict).ffill()
                            render_lk_line_chart(
                                comp_df,
                                height=420,
                                yaxis_suffix="%",
                                fill_zero=False,
                                key="pf_cum_return_chart",
                            )

                            c_yr, c_bn = st.columns([1.0, 2.0])
                            with c_yr:
                                lookback_years = st.selectbox(
                                    "분석 기간(합산 수익률·MDD)",
                                    options=[1, 3, 5, 10],
                                    index=[1, 3, 5, 10].index(ctrl_years) if ctrl_years in [1, 3, 5, 10] else 2,
                                    format_func=lambda y: f"최근 {y}년",
                                    key="reb_ana_years",
                                )
                            with c_bn:
                                show_benchmarks = st.multiselect(
                                    "누적 수익률 대조군",
                                    options=["S&P 500", "코스피"],
                                    default=[b for b in ctrl_bench if b in ("S&P 500", "코스피")],
                                    key="reb_ana_benchmarks",
                                )

                            # 3. 월별 수익률표 (최근 10년, %)
                            st.markdown('<div class="lk-subsec-title">월별 수익률표 (최근 10년, %)</div>', unsafe_allow_html=True)
                            years_all = sorted(m_ret.index.year.unique().tolist())
                            target_years = years_all[-10:] if len(years_all) >= 10 else years_all

                            month_cols = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
                            heat_rows: dict[Any, dict[str, float]] = {}
                            for y in target_years:
                                row_d = {m: np.nan for m in month_cols}
                                sub = m_ret[m_ret.index.year == y]
                                for dt_i, v_i in sub.items():
                                    row_d[month_cols[dt_i.month - 1]] = round(float(v_i), 1)
                                heat_rows[str(y)] = row_d

                            heat_df = pd.DataFrame.from_dict(heat_rows, orient="index")[month_cols]
                            avg_row = {
                                m: round(float(heat_df[m].mean(skipna=True)), 1) if heat_df[m].notna().any() else np.nan
                                for m in month_cols
                            }
                            heat_df.loc["평균"] = avg_row

                            def _style_heatmap(df_h: pd.DataFrame):
                                def _cell_css(val: Any) -> str:
                                    if pd.isna(val):
                                        return "color: #64748b; background: transparent;"
                                    v = float(val)
                                    alpha = min(0.55, max(0.10, abs(v) / 10.0))
                                    if v > 0:
                                        return f"background-color: rgba(45, 212, 191, {alpha:.2f}); color: #ecfdf5; font-weight: 700;"
                                    if v < 0:
                                        return f"background-color: rgba(251, 113, 133, {alpha:.2f}); color: #fff1f2; font-weight: 700;"
                                    return "background-color: rgba(148, 163, 184, 0.14); color: #cbd5e1;"

                                styled = df_h.style.map(_cell_css).format("{:+.1f}", na_rep="-")
                                styled = styled.set_properties(
                                    subset=pd.IndexSlice[["평균"], :],
                                    **{"font-weight": "800", "border-top": "1px solid rgba(245,158,11,0.45)"},
                                )
                                return styled

                            st.dataframe(_style_heatmap(heat_df), use_container_width=True)

                            # 4. MDD 추이
                            st.markdown('<div class="lk-subsec-title">MDD 추이 (고점 대비 낙폭, %)</div>', unsafe_allow_html=True)
                            st.area_chart(pd.DataFrame({"MDD(%)": dd_pct}), height=210, use_container_width=True)

    st.stop()

