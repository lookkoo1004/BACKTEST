from datetime import date, timedelta
import FinanceDataReader as fdr
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="LK BACK TEST", layout="wide")

st.markdown(
    """
    <style>
    .lk-summary-card {
        background: linear-gradient(145deg, #161b22 0%, #1f2630 100%);
        border: 1px solid #30363d;
        border-radius: 12px;
        padding: 14px 16px;
        margin-top: 8px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
    }
    .lk-card-header {
        font-size: 0.98rem;
        font-weight: 700;
        color: #f0f6fc;
        margin-bottom: 10px;
        padding-bottom: 6px;
        border-bottom: 1px solid #30363d;
    }
    .lk-meta-row {
        font-size: 0.84rem;
        line-height: 1.45;
        color: #c9d1d9;
        margin-bottom: 6px;
    }
    .lk-badge-buy {
        display: inline-block;
        background: rgba(56, 139, 253, 0.18);
        color: #79c0ff;
        border: 1px solid rgba(56, 139, 253, 0.4);
        border-radius: 6px;
        padding: 1px 6px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-right: 4px;
    }
    .lk-badge-sell1 {
        display: inline-block;
        background: rgba(210, 153, 34, 0.18);
        color: #e3b341;
        border: 1px solid rgba(210, 153, 34, 0.4);
        border-radius: 6px;
        padding: 1px 6px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-right: 4px;
    }
    .lk-badge-sell2 {
        display: inline-block;
        background: rgba(163, 113, 247, 0.18);
        color: #d2a8ff;
        border: 1px solid rgba(163, 113, 247, 0.4);
        border-radius: 6px;
        padding: 1px 6px;
        font-size: 0.76rem;
        font-weight: 600;
        margin-right: 4px;
    }
    .lk-kpi-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px;
        margin-top: 10px;
    }
    .lk-kpi-box {
        background: #0d1117;
        border: 1px solid #262c36;
        border-radius: 9px;
        padding: 9px 10px;
    }
    .lk-kpi-label {
        font-size: 0.74rem;
        color: #8b949e;
        margin-bottom: 3px;
    }
    .lk-kpi-val {
        font-size: 1.05rem;
        font-weight: 700;
        color: #f0f6fc;
    }
    .lk-pos { color: #ff6b6b !important; }
    .lk-neg { color: #58a6ff !important; }
    .lk-gold { color: #f2cc60 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("LK BACK TEST")

FALLBACK_STOCKS = [
    ("005930", "삼성전자"),
    ("086790", "하나금융지주"),
    ("000660", "SK하이닉스"),
    ("035420", "NAVER"),
    ("035720", "카카오"),
    ("051910", "LG화학"),
    ("207940", "삼성바이오로직스"),
    ("005380", "현대차"),
    ("000270", "기아"),
    ("105560", "KB금융"),
]


@st.cache_data(ttl=86400)
def get_krx_stocks() -> list[tuple[str, str]]:
    try:
        krx = fdr.StockListing("KRX")
        if krx is not None and not krx.empty and "Code" in krx.columns and "Name" in krx.columns:
            codes = krx["Code"].astype(str).str.strip()
            names = krx["Name"].astype(str).str.strip()
            items = [(c, n) for c, n in zip(codes, names) if c and n]
            if items:
                return items
    except Exception:
        pass
    return FALLBACK_STOCKS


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


def eval_single_rule(df: pd.DataFrame, rule: dict) -> tuple[pd.Series, str]:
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
    return sig.fillna(False), label


def combine_rules(df: pd.DataFrame, rules: list[dict]) -> tuple[pd.Series, str]:
    if not rules:
        return pd.Series(False, index=df.index), ""

    combined = None
    expr_parts: list[str] = []

    for i, r in enumerate(rules):
        sig, lbl = eval_single_rule(df, r)
        op = r.get("op", "AND") if i > 0 else ""
        if combined is None:
            combined = sig.copy()
            expr_parts.append(f"({lbl})")
        else:
            if op == "OR":
                combined = combined | sig
            else:
                combined = combined & sig
            expr_parts.append(f"{op} ({lbl})")

    return combined.fillna(False), " ".join(expr_parts)


def run_backtest(
    d: pd.DataFrame,
    buy_signal: pd.Series,
    sell1_mode: str,
    sell1_signal: pd.Series,
    sell1_tp_pct: float,
    sell2_mode: str,
    sell2_signal: pd.Series,
    sell2_tp_pct: float,
    tp_pct: float,
    use_tp: bool,
    sl_pct: float,
    use_sl: bool,
    max_hold_days: int,
    use_max_hold: bool,
    fee_pct: float,
) -> pd.DataFrame:
    if d.empty:
        return pd.DataFrame()

    rows = d.reset_index()
    date_col = rows.columns[0]
    n = len(rows)
    trades = []

    in_pos = False
    entry_idx = None
    entry_dt = None
    entry_price = 0.0

    for i in range(n):
        row = rows.iloc[i]
        dt = pd.to_datetime(row[date_col]).date()
        c = float(row["close"])
        h = float(row["high"])
        l = float(row["low"])
        b_sig = bool(buy_signal.iloc[i])
        s1_sig = bool(sell1_signal.iloc[i])
        s2_sig = bool(sell2_signal.iloc[i])

        if not in_pos:
            if b_sig and i < n - 1:
                in_pos = True
                entry_idx = i
                entry_dt = dt
                entry_price = c
        else:
            hold_days = i - entry_idx
            ret_high_pct = (h / entry_price - 1.0) * 100.0
            ret_low_pct = (l / entry_price - 1.0) * 100.0

            exit_reason = None
            exit_price = c

            s1_tp_hit = (sell1_mode == "무조건 익절 목표로만 매도") and (ret_high_pct >= abs(sell1_tp_pct))
            s2_tp_hit = (sell2_mode == "무조건 익절 목표로만 매도") and (ret_high_pct >= abs(sell2_tp_pct))
            s1_cond_hit = (sell1_mode == "지표 조건으로 매도") and s1_sig
            s2_cond_hit = (sell2_mode == "지표 조건으로 매도") and s2_sig

            if use_sl and ret_low_pct <= -abs(sl_pct):
                exit_reason = f"손절(-{abs(sl_pct):.1f}%)"
                exit_price = entry_price * (1.0 - abs(sl_pct) / 100.0)
            elif s1_tp_hit:
                exit_reason = f"1차익절(+{abs(sell1_tp_pct):.1f}%)"
                exit_price = entry_price * (1.0 + abs(sell1_tp_pct) / 100.0)
            elif s1_cond_hit:
                exit_reason = "1차매도(조건)"
                exit_price = c
            elif s2_tp_hit:
                exit_reason = f"2차익절(+{abs(sell2_tp_pct):.1f}%)"
                exit_price = entry_price * (1.0 + abs(sell2_tp_pct) / 100.0)
            elif s2_cond_hit:
                exit_reason = "2차매도(조건)"
                exit_price = c
            elif use_tp and ret_high_pct >= abs(tp_pct):
                exit_reason = f"익절(+{abs(tp_pct):.1f}%)"
                exit_price = entry_price * (1.0 + abs(tp_pct) / 100.0)
            elif use_max_hold and hold_days >= int(max_hold_days):
                exit_reason = f"{int(max_hold_days)}일청산"
                exit_price = c
            elif i == n - 1:
                exit_reason = "기간만료청산"
                exit_price = c

            if exit_reason is not None:
                gross_pct = (exit_price / entry_price - 1.0) * 100.0
                net_pct = gross_pct - float(fee_pct)
                trades.append(
                    {
                        "진입일": entry_dt,
                        "진입가": round(entry_price, 0),
                        "청산일": dt,
                        "청산가": round(exit_price, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": exit_reason,
                        "손익률(%)": round(net_pct, 2),
                    }
                )
                in_pos = False
                entry_idx = None
                entry_dt = None
                entry_price = 0.0

    return pd.DataFrame(trades)


stocks = get_krx_stocks()
code_to_name = {c: n for c, n in stocks}
name_to_code = {n: c for c, n in stocks}
stock_labels = [f"{n} ({c})" for c, n in stocks]
label_to_code = {f"{n} ({c})": c for c, n in stocks}
code_to_label = {c: f"{n} ({c})" for c, n in stocks}

if "ticker_val" not in st.session_state:
    st.session_state["ticker_val"] = "005930"
if "stock_name_val" not in st.session_state:
    st.session_state["stock_name_val"] = code_to_name.get("005930", "삼성전자")
if "stock_search_label" not in st.session_state:
    st.session_state["stock_search_label"] = code_to_label.get("005930", stock_labels[0] if stock_labels else "")

if "buy_rules" not in st.session_state:
    st.session_state["buy_rules"] = []
if "sell1_rules" not in st.session_state:
    st.session_state["sell1_rules"] = []
if "sell2_rules" not in st.session_state:
    st.session_state["sell2_rules"] = []


def on_search_select():
    chosen_label = st.session_state.get("stock_search_label", "")
    if chosen_label in label_to_code:
        c = label_to_code[chosen_label]
        st.session_state["ticker_val"] = c
        st.session_state["stock_name_val"] = code_to_name.get(c, "")


def on_ticker_change():
    c = st.session_state.get("ticker_val", "").strip()
    st.session_state["ticker_val"] = c
    if c in code_to_name:
        st.session_state["stock_name_val"] = code_to_name[c]
        st.session_state["stock_search_label"] = code_to_label[c]


def on_name_change():
    n = st.session_state.get("stock_name_val", "").strip()
    st.session_state["stock_name_val"] = n
    if n in name_to_code:
        c = name_to_code[n]
        st.session_state["ticker_val"] = c
        st.session_state["stock_search_label"] = code_to_label[c]
    else:
        matches = [(c, nm) for c, nm in stocks if n and n.lower() in nm.lower()]
        if len(matches) == 1:
            c, nm = matches[0]
            st.session_state["ticker_val"] = c
            st.session_state["stock_name_val"] = nm
            st.session_state["stock_search_label"] = code_to_label[c]


with st.sidebar:
    st.subheader("종목 정보")
    if stock_labels:
        st.selectbox(
            "종목명 자동완성 검색",
            options=stock_labels,
            key="stock_search_label",
            on_change=on_search_select,
            help="입력창을 클릭한 뒤 종목명이나 코드를 타이핑하면 자동완성 목록이 필터링됩니다.",
        )

    ticker = st.text_input("종목코드", key="ticker_val", on_change=on_ticker_change).strip()
    stock_name = st.text_input("종목명", key="stock_name_val", on_change=on_name_change).strip()

    col_d1, col_d2 = st.columns(2)
    with col_d1:
        start_date = st.date_input("시작일", value=date(2020, 1, 1))
    with col_d2:
        end_date = st.date_input("마감일", value=date.today())

    fee_pct = st.number_input("왕복 거래비용(%)", min_value=0.0, max_value=5.0, value=0.20, step=0.05)

    st.divider()
    summary_placeholder = st.empty()

df_raw = load_ohlcv(ticker, start_date.strftime("%Y-%m-%d"), (end_date + timedelta(days=1)).strftime("%Y-%m-%d"))

if df_raw.empty:
    st.warning("종목 데이터를 불러오지 못했습니다. 종목코드와 시작일·마감일을 확인해 주세요.")
    st.stop()

df = df_raw.copy()
display_name = stock_name if stock_name else ticker
st.caption(f"대상 종목: **{display_name} ({ticker})** | 기간: **{start_date} ~ {end_date}** | 데이터: **{len(df)}거래일**")


def render_rule_builder(prefix: str, target_key: str, default_price_hint: float) -> tuple[pd.Series, str]:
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
        return pd.Series(False, index=df.index), "미설정"

    remove_idx = None
    for idx_r, item in enumerate(current_rules):
        op_prefix = "" if idx_r == 0 else f"**{item.get('op', 'AND')}** · "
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

    if remove_idx is not None:
        st.session_state[target_key].pop(remove_idx)
        st.rerun()

    sig, expr_str = combine_rules(df, current_rules)
    st.code(expr_str, language=None)
    return sig, expr_str


def render_sell_stage(stage_label: str, prefix: str, target_key: str, default_tp: float, default_price_hint: float) -> tuple[str, pd.Series, float, str]:
    st.subheader(stage_label)
    sell_mode = st.radio(
        f"{stage_label} 실행 방식",
        ["지표 조건으로 매도", "무조건 익절 목표로만 매도"],
        horizontal=True,
        key=f"{prefix}_mode",
    )

    if sell_mode == "무조건 익절 목표로만 매도":
        tp_only_pct = st.number_input(
            f"{stage_label} 익절 목표(%)",
            min_value=0.1,
            max_value=200.0,
            value=default_tp,
            step=0.1,
            key=f"{prefix}_tp_only",
        )
        summary_str = f"무조건 익절 +{float(tp_only_pct):.1f}%"
        return sell_mode, pd.Series(False, index=df.index), float(tp_only_pct), summary_str

    sig, expr_str = render_rule_builder(prefix, target_key, default_price_hint)
    return sell_mode, sig, default_tp, expr_str


latest_close = float(df["close"].iloc[-1])
tab_buy, tab_sell = st.tabs(["매수 기준", "매도 기준"])

with tab_buy:
    buy_sig, buy_expr = render_rule_builder("buy", "buy_rules", latest_close)

with tab_sell:
    sell1_mode, sell1_sig, sell1_tp_pct, sell1_expr = render_sell_stage("1차 매도", "sell1", "sell1_rules", 5.2, latest_close)
    st.divider()
    sell2_mode, sell2_sig, sell2_tp_pct, sell2_expr = render_sell_stage("2차 매도", "sell2", "sell2_rules", 10.0, latest_close)

    st.divider()
    p1, p2, p3 = st.columns(3)
    with p1:
        use_tp = st.checkbox("익절 목표 사용", value=True)
        tp_pct = st.number_input("익절 기준(%)", min_value=0.1, max_value=200.0, value=5.2, step=0.1, disabled=not use_tp)
    with p2:
        use_sl = st.checkbox("손절 기준 사용", value=True)
        sl_pct = st.number_input("손절 기준(%)", min_value=0.1, max_value=90.0, value=10.0, step=0.5, disabled=not use_sl)
    with p3:
        use_max_hold = st.checkbox("최대 보유기간 사용", value=True)
        max_hold_days = st.number_input("최대 보유일(거래일)", min_value=1, max_value=240, value=10, step=1, disabled=not use_max_hold)

trades_df = run_backtest(
    df,
    buy_signal=buy_sig,
    sell1_mode=sell1_mode,
    sell1_signal=sell1_sig,
    sell1_tp_pct=float(sell1_tp_pct),
    sell2_mode=sell2_mode,
    sell2_signal=sell2_sig,
    sell2_tp_pct=float(sell2_tp_pct),
    tp_pct=float(tp_pct),
    use_tp=bool(use_tp),
    sl_pct=float(sl_pct),
    use_sl=bool(use_sl),
    max_hold_days=int(max_hold_days),
    use_max_hold=bool(use_max_hold),
    fee_pct=float(fee_pct),
)

if not trades_df.empty:
    total_trades = len(trades_df)
    tp_count = int(trades_df["청산사유"].str.contains("익절").sum())
    sl_count = int(trades_df["청산사유"].str.startswith("손절").sum())
    win_rate = float((trades_df["손익률(%)"] > 0).mean() * 100.0)
    cum_ret = float(((1.0 + trades_df["손익률(%)"] / 100.0).prod() - 1.0) * 100.0)
    avg_hold = float(trades_df["보유기간(일)"].mean())
else:
    total_trades = 0
    tp_count = 0
    sl_count = 0
    win_rate = 0.0
    cum_ret = 0.0
    avg_hold = 0.0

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

with summary_placeholder.container():
    st.markdown(
        f"""
        <div class="lk-summary-card">
            <div class="lk-card-header">결과 요약창</div>
            <div class="lk-meta-row"><strong>종목명:</strong> {display_name} ({ticker})</div>
            <div class="lk-meta-row"><span class="lk-badge-buy">매수</span> {buy_expr}</div>
            <div class="lk-meta-row"><span class="lk-badge-sell1">1차매도</span> {sell1_expr}</div>
            <div class="lk-meta-row"><span class="lk-badge-sell2">2차매도</span> {sell2_expr}</div>
            <div class="lk-meta-row" style="color:#8b949e; font-size:0.78rem;">공통 청산: {extra_txt}</div>
            <div class="lk-kpi-grid">
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">총거래횟수</div>
                    <div class="lk-kpi-val">{total_trades}회</div>
                </div>
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">승률</div>
                    <div class="lk-kpi-val {win_cls}">{win_rate:.2f}%</div>
                </div>
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">누적수익률</div>
                    <div class="lk-kpi-val {ret_cls}">{cum_ret:+.2f}%</div>
                </div>
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">평균 보유기간</div>
                    <div class="lk-kpi-val">{avg_hold:.1f}일</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()
st.subheader("백테스트 결과 요약")
m1, m2, m3, m4, m5, m6 = st.columns(6)
m1.metric("총 거래 횟수", f"{total_trades}회")
m2.metric("익절 횟수", f"{tp_count}회")
m3.metric("손절 횟수", f"{sl_count}회")
m4.metric("승률", f"{win_rate:.2f}%")
m5.metric("누적 손익률", f"{cum_ret:+.2f}%")
m6.metric("평균 보유기간", f"{avg_hold:.1f}일")

st.divider()
st.subheader("차트")
chart_tab1, chart_tab2 = st.tabs(["누적 손익률 추이", "종가 추이"])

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
    st.line_chart(df[["close"]].tail(240))

st.divider()
st.subheader("상세 거래 내역")
if not trades_df.empty:
    st.dataframe(trades_df, use_container_width=True, hide_index=True)
else:
    st.info("현재 조건으로 발생한 거래 내역이 없습니다.")
