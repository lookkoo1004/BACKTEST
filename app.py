from datetime import date, timedelta
import json
import os
import re
from typing import Any
import numpy as np
import pandas as pd
import streamlit as st

try:
    import yfinance as yf
except Exception:
    yf = None

try:
    import backend as _ext_backend
except Exception:
    _ext_backend = None

st.set_page_config(page_title="LK STOCK ANALYSIS", layout="wide")

st.markdown(
    """
    <style>
    :root {
        --lk-top-offset: 112px;
        --lk-bg-canvas: #0b0e14;
        --lk-bg-surface: #111622;
        --lk-bg-elevated: #171e2e;
        --lk-bg-hover: #1e273b;
        --lk-border-subtle: rgba(148, 163, 184, 0.14);
        --lk-border-strong: rgba(148, 163, 184, 0.24);
        --lk-text-primary: #f8fafc;
        --lk-text-secondary: #94a3b8;
        --lk-accent-amber: #f59e0b;
        --lk-accent-amber-bright: #fbbf24;
        --lk-accent-teal: #2dd4bf;
        --lk-accent-red: #fb7185;
    }
    .stApp {
        background-color: var(--lk-bg-canvas) !important;
        color: var(--lk-text-primary) !important;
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
        height: 54px;
        z-index: 1000;
        background: rgba(11, 14, 20, 0.96);
        border-bottom: 1px solid var(--lk-border-subtle);
        display: flex;
        align-items: center;
        padding: 0 28px;
        gap: 12px;
    }
    .lk-brand-title {
        font-size: 1.35rem;
        font-weight: 800;
        color: var(--lk-text-primary);
    }
    .lk-brand-badge {
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        color: var(--lk-accent-teal);
        background: rgba(45, 212, 191, 0.14);
        border: 1px solid rgba(45, 212, 191, 0.4);
    }
    .lk-subnav-bar {
        position: fixed;
        top: 54px;
        left: 0;
        right: 0;
        height: 44px;
        z-index: 1001;
        background: rgba(15, 20, 31, 0.98);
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
        font-weight: 700;
        color: var(--lk-text-secondary) !important;
        text-decoration: none !important;
        border-bottom: 3px solid transparent;
    }
    .lk-subnav-item.active {
        color: var(--lk-accent-amber-bright) !important;
        border-bottom-color: var(--lk-accent-amber);
    }
    .lk-kpi-grid {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 12px;
        margin-bottom: 14px;
    }
    .lk-kpi-cell {
        background: var(--lk-bg-elevated);
        border: 1px solid var(--lk-border-subtle);
        border-radius: 12px;
        padding: 14px 16px;
    }
    .lk-kpi-lbl {
        font-size: 0.8rem;
        color: var(--lk-text-secondary);
        margin-bottom: 6px;
    }
    .lk-kpi-num {
        font-size: 1.2rem;
        font-weight: 800;
    }
    .lk-pos { color: var(--lk-accent-teal); }
    .lk-neg { color: var(--lk-accent-red); }
    </style>
    """,
    unsafe_allow_html=True,
)

NAV_TABS = ["지수분석", "주도주분석", "백테스트", "자산배분"]
qp_tab = st.query_params.get("tab", "백테스트")
if qp_tab not in NAV_TABS:
    qp_tab = "백테스트"
st.session_state["lk_active_tab"] = qp_tab

links_html = "".join(
    f'<a class="lk-subnav-item {"active" if t == qp_tab else ""}" href="?tab={t}" target="_self">{t}</a>'
    for t in NAV_TABS
)
st.markdown(
    f'<div class="lk-top-header"><span class="lk-brand-title">LK STOCK ANALYSIS</span>'
    f'<span class="lk-brand-badge">{qp_tab}</span></div>'
    f'<div class="lk-subnav-bar">{links_html}</div>',
    unsafe_allow_html=True,
)

DEFAULT_BUY_AMT_KRW = 10_000_000.0
STRATEGIES_FILE = "lk_saved_strategies.json"
DEFAULT_STOCK_UNIVERSE: list[tuple[str, str, str]] = [
    ("005930", "삼성전자", "KOSPI"),
    ("000660", "SK하이닉스", "KOSPI"),
    ("042700", "한미반도체", "KOSPI"),
    ("207940", "삼성바이오로직스", "KOSPI"),
    ("068270", "셀트리온", "KOSPI"),
    ("034020", "두산에너빌리티", "KOSPI"),
    ("012450", "한화에어로스페이스", "KOSPI"),
    ("005380", "현대차", "KOSPI"),
    ("247540", "에코프로", "KOSDAQ"),
    ("196170", "알테오젠", "KOSDAQ"),
]

SECTOR_MAP: dict[str, str] = {
    "005930": "반도체",
    "000660": "반도체",
    "042700": "반도체",
    "207940": "바이오·제약",
    "068270": "바이오·제약",
    "196170": "바이오·제약",
    "034020": "원전·전력",
    "012450": "조선·방산",
    "005380": "모빌리티",
    "247540": "2차전지",
}

INDEX_UNIVERSE = [
    {"key": "KOSPI", "label": "코스피", "yf_ticker": "^KS11"},
    {"key": "KOSDAQ", "label": "코스닥", "yf_ticker": "^KQ11"},
    {"key": "SP500", "label": "S&P 500", "yf_ticker": "^GSPC"},
    {"key": "NASDAQ", "label": "나스닥", "yf_ticker": "^IXIC"},
    {"key": "USDKRW", "label": "원/달러", "yf_ticker": "USDKRW=X"},
]

def _to_yf_symbol(ticker: str) -> str:
    t = str(ticker).strip()
    if not t:
        return "^KS11"
    if t.startswith("^") or t.endswith("=X") or t.endswith(".KS") or t.endswith(".KQ"):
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
    rng = np.random.default_rng(sum(ord(ch) for ch in str(ticker)) % 100000)
    base_px = 70000.0 if re.fullmatch(r"[0-9A-Za-z]{6}", str(ticker)) else 250.0
    rets = rng.normal(0.0005, 0.018, size=len(idx))
    close = base_px * np.cumprod(1.0 + rets)
    open_p = np.roll(close, 1)
    open_p[0] = base_px
    high = np.maximum(open_p, close) * (1.0 + rng.uniform(0.001, 0.015, size=len(idx)))
    low = np.minimum(open_p, close) * (1.0 - rng.uniform(0.001, 0.015, size=len(idx)))
    vol = rng.integers(500_000, 10_000_000, size=len(idx))
    return pd.DataFrame({"open": open_p, "high": high, "low": low, "close": close, "volume": vol}, index=idx)

@st.cache_data(ttl=3600)
def load_ohlcv_cached(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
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

def compute_kc_lower(df: pd.DataFrame, ema_p: int = 20, atr_p: int = 20, mult: float = 2.5) -> pd.Series:
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    mid = close.ewm(span=max(1, int(ema_p)), adjust=False).mean()
    prev_c = close.shift(1)
    tr = pd.concat([(high - low).abs(), (high - prev_c).abs(), (low - prev_c).abs()], axis=1).max(axis=1)
    atr = tr.rolling(max(1, int(atr_p)), min_periods=1).mean()
    return mid - float(mult) * atr

def run_backtest(
    df: pd.DataFrame,
    ema_p: int,
    atr_p: int,
    mult: float,
    tp_pct: float,
    sl_pct: float,
    max_hold: int,
    fee_pct: float,
) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    close = df["close"].astype(float)
    high = df["high"].astype(float) if "high" in df.columns else close
    low = df["low"].astype(float) if "low" in df.columns else close
    lb = compute_kc_lower(df, ema_p, atr_p, mult)
    sig = (low <= lb).fillna(False).to_numpy()

    trades: list[dict[str, Any]] = []
    in_pos = False
    entry_i = 0
    entry_px = 0.0
    idx_list = list(df.index)

    for i in range(len(idx_list)):
        if not in_pos:
            if sig[i] and close.iloc[i] > 0:
                in_pos = True
                entry_i = i
                entry_px = float(close.iloc[i])
            continue
        hold_d = max(1, i - entry_i)
        tp_px = entry_px * (1.0 + tp_pct / 100.0)
        sl_px = entry_px * (1.0 - sl_pct / 100.0)
        exit_px = None
        reason = None
        if high.iloc[i] >= tp_px:
            exit_px, reason = tp_px, "익절"
        elif low.iloc[i] <= sl_px:
            exit_px, reason = sl_px, "손절"
        elif hold_d >= max_hold or i == len(idx_list) - 1:
            exit_px, reason = float(close.iloc[i]), "청산"
        if exit_px is not None:
            ret_pct = ((exit_px / entry_px) - 1.0) * 100.0 - fee_pct
            trades.append({
                "진입일": pd.to_datetime(idx_list[entry_i]).strftime("%Y-%m-%d"),
                "청산일": pd.to_datetime(idx_list[i]).strftime("%Y-%m-%d"),
                "진입가": round(entry_px, 2),
                "청산가": round(exit_px, 2),
                "보유일": hold_d,
                "사유": reason,
                "손익률(%)": round(ret_pct, 2),
            })
            in_pos = False
    return pd.DataFrame(trades)

with st.sidebar:
    st.header("백테스트 설정")
    stock_map = {f"{name} ({code})": (code, name, mkt) for code, name, mkt in DEFAULT_STOCK_UNIVERSE}
    sel_label = st.selectbox("종목", list(stock_map.keys()), index=0)
    code, name, mkt = stock_map[sel_label]
    start_d = st.date_input("시작일", date.today() - timedelta(days=365 * 2))
    end_d = st.date_input("종료일", date.today())
    ema_p = st.number_input("KC EMA", min_value=5, max_value=120, value=20)
    atr_p = st.number_input("KC ATR", min_value=5, max_value=120, value=20)
    mult = st.number_input("KC 배수", min_value=0.5, max_value=6.0, value=2.5, step=0.1)
    tp_pct = st.number_input("익절(%)", min_value=1.0, max_value=50.0, value=5.2, step=0.1)
    sl_pct = st.number_input("손절(%)", min_value=1.0, max_value=50.0, value=10.0, step=0.5)
    max_hold = st.number_input("최대 보유일", min_value=1, max_value=120, value=10)
    fee_pct = st.number_input("수수료(%)", min_value=0.0, max_value=3.0, value=0.2, step=0.05)

if qp_tab == "백테스트":
    st.subheader(f"{name} ({code}) · {mkt} 백테스트")
    df_px = load_ohlcv_cached(code, str(start_d), str(end_d + timedelta(days=1)))
    trades_df = run_backtest(df_px, ema_p, atr_p, mult, tp_pct, sl_pct, max_hold, fee_pct)

    if trades_df.empty:
        st.info("조건에 맞는 거래 내역이 없습니다.")
    else:
        pnl = trades_df["손익률(%)"].to_numpy(dtype=float)
        win_rate = float((pnl > 0).mean() * 100.0)
        cum_ret = float((np.prod(1.0 + pnl / 100.0) - 1.0) * 100.0)
        eq = np.cumprod(1.0 + pnl / 100.0)
        mdd = float(((eq / np.maximum.accumulate(eq)) - 1.0).min() * 100.0)
        st.markdown(
            f'<div class="lk-kpi-grid">'
            f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">총 거래</div><div class="lk-kpi-num">{len(trades_df)}회</div></div>'
            f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">승률</div><div class="lk-kpi-num lk-pos">{win_rate:.1f}%</div></div>'
            f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">누적 손익률</div><div class="lk-kpi-num {"lk-pos" if cum_ret >= 0 else "lk-neg"}">{cum_ret:+.2f}%</div></div>'
            f'<div class="lk-kpi-cell"><div class="lk-kpi-lbl">MDD</div><div class="lk-kpi-num lk-neg">{mdd:.2f}%</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(trades_df, use_container_width=True, hide_index=True)
        st.line_chart(df_px["close"])

    st.divider()
    st.subheader("다종목 요약 비교")
    comp_rows = []
    for c_code, c_name, c_mkt in DEFAULT_STOCK_UNIVERSE:
        df_c = load_ohlcv_cached(c_code, str(start_d), str(end_d + timedelta(days=1)))
        t_c = run_backtest(df_c, ema_p, atr_p, mult, tp_pct, sl_pct, max_hold, fee_pct)
        if t_c.empty:
            comp_rows.append({"종목": c_name, "시장": c_mkt, "거래": 0, "승률(%)": 0.0, "누적(%)": 0.0})
        else:
            p_c = t_c["손익률(%)"].to_numpy(dtype=float)
            comp_rows.append({
                "종목": c_name,
                "시장": c_mkt,
                "거래": len(t_c),
                "승률(%)": round(float((p_c > 0).mean() * 100.0), 1),
                "누적(%)": round(float((np.prod(1.0 + p_c / 100.0) - 1.0) * 100.0), 2),
            })
    st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

elif qp_tab == "지수분석":
    st.subheader("주요 지수 추이")
    rows = []
    for item in INDEX_UNIVERSE:
        df_i = load_ohlcv_cached(item["yf_ticker"], str(start_d), str(end_d + timedelta(days=1)))
        if not df_i.empty and len(df_i) >= 2:
            c_last = float(df_i["close"].iloc[-1])
            c_prev = float(df_i["close"].iloc[-2])
            c_first = float(df_i["close"].iloc[0])
            rows.append({
                "지수": item["label"],
                "현재가": round(c_last, 2),
                "전일비(%)": round((c_last / c_prev - 1.0) * 100.0, 2),
                "기간수익(%)": round((c_last / c_first - 1.0) * 100.0, 2),
            })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

elif qp_tab == "주도주분석":
    st.subheader("섹터별 대표 종목 현황")
    sec_rows = [
        {"섹터": SECTOR_MAP.get(c, "기타"), "종목명": n, "코드": c, "시장": m}
        for c, n, m in DEFAULT_STOCK_UNIVERSE
    ]
    st.dataframe(pd.DataFrame(sec_rows), use_container_width=True, hide_index=True)

else:
    st.subheader("자산배분 시뮬레이션")
    w_eq = st.slider("주식 비중(%)", 0, 100, 60)
    w_bd = st.slider("채권 비중(%)", 0, 100 - w_eq, 30)
    w_gd = 100 - w_eq - w_bd
    st.write(f"주식 {w_eq}% · 채권 {w_bd}% · 금/대체 {w_gd}%")
    spy = load_ohlcv_cached("SPY", str(start_d), str(end_d + timedelta(days=1)))["close"]
    ief = load_ohlcv_cached("IEF", str(start_d), str(end_d + timedelta(days=1)))["close"]
    gld = load_ohlcv_cached("GLD", str(start_d), str(end_d + timedelta(days=1)))["close"]
    comb = pd.concat([spy, ief, gld], axis=1).ffill().dropna()
    comb.columns = ["SPY", "IEF", "GLD"]
    norm = comb / comb.iloc[0]
    port = (norm["SPY"] * w_eq + norm["IEF"] * w_bd + norm["GLD"] * w_gd) / 100.0
    st.line_chart(port.rename("포트폴리오 지수"))
