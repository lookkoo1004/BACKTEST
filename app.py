from datetime import date, timedelta
import inspect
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

MIN_CAP_KRW = 500_000_000_000  # 시가총액 5,000억 원

FALLBACK_STOCKS = [
    ("005930", "삼성전자", "KOSPI", 1),
    ("000660", "SK하이닉스", "KOSPI", 1),
    ("003670", "포스코퓨처엠", "KOSPI", 1),
    ("086790", "하나금융지주", "KOSPI", 1),
    ("005380", "현대차", "KOSPI", 1),
    ("000270", "기아", "KOSPI", 1),
    ("105560", "KB금융", "KOSPI", 1),
    ("035420", "NAVER", "KOSPI", 1),
    ("051910", "LG화학", "KOSPI", 1),
    ("207940", "삼성바이오로직스", "KOSPI", 1),
]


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
                if med < 1e10:
                    if med < 1e7:
                        return s * 100_000_000.0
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
    for mkt_name in ["KOSPI", "KOSDAQ"]:
        try:
            mdf = fdr.StockListing(mkt_name)
            collected.extend(_parse_market_df(mdf, mkt_name))
        except Exception:
            pass

    if not collected:
        try:
            krx = fdr.StockListing("KRX")
            rows = _parse_market_df(krx, "KRX")
            collected.extend([r for r in rows if "KOSPI" in r[2].upper() or "KOSDAQ" in r[2].upper() or r[2] == "KRX"])
        except Exception:
            pass

    if not collected:
        return [(c, n, m) for c, n, m, _ in FALLBACK_STOCKS]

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
        else:
            # 추가 분할 매수 차수 체크 (지표 조건 또는 1차 매수 평단가 대비 하락률%)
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

            s2_tp_hit = sell2_active and (sell2_mode == "무조건 익절 목표로만 매도") and (ret_high_pct >= abs(sell2_tp_pct))
            s2_cond_hit = sell2_active and (sell2_mode == "지표 조건으로 매도") and s2_sig
            s2_triggered = s2_tp_hit or s2_cond_hit

            if use_sl and ret_low_pct <= -abs(sl_pct):
                sl_px = avg_entry_price * (1.0 - abs(sl_pct) / 100.0)
                sl_ret = (sl_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += rem_share_ratio * sl_ret
                reason_str = f"손절(-{abs(sl_pct):.1f}%)" if not partial_notes else f"{'/'.join(partial_notes)}+손절"
                net_pct = weighted_gross_ret - float(fee_pct)
                trades.append(
                    {
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(sl_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": round(net_pct, 2),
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

            if sell2_active and s2_triggered and rem_share_ratio > 1e-5:
                part2_frac = min(rem_share_ratio, float(sell2_ratio_pct) / 100.0)
                p2_px = (avg_entry_price * (1.0 + abs(sell2_tp_pct) / 100.0)) if s2_tp_hit else s2_px
                p2_ret = (p2_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += part2_frac * p2_ret
                rem_share_ratio = round(rem_share_ratio - part2_frac, 6)
                partial_notes.append(f"2차({part2_frac*100:.0f}%)")

            if rem_share_ratio <= 1e-5:
                final_px = s2_px if (sell2_active and s2_triggered) else s1_px
                reason_str = " + ".join(partial_notes)
                net_pct = weighted_gross_ret - float(fee_pct)
                trades.append(
                    {
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": round(net_pct, 2),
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
                net_pct = weighted_gross_ret - float(fee_pct)
                trades.append(
                    {
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_exit_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": round(net_pct, 2),
                    }
                )
                in_pos = False

    return pd.DataFrame(trades)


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
    tp_count = int(trades_df["청산사유"].str.contains("익절|1차|2차").sum())
    sl_count = int(trades_df["청산사유"].str.contains("손절").sum())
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


for key_name in ["buy1_rules", "buy2_rules", "buy3_rules", "sell1_rules", "sell2_rules"]:
    if key_name not in st.session_state:
        st.session_state[key_name] = []

stocks = get_kospi_kosdaq_5000b_stocks()
code_to_name = {c: n for c, n, _ in stocks}
stock_labels = [f"{n} ({c}) · {m}" for c, n, m in stocks]
label_to_code = {f"{n} ({c}) · {m}": c for c, n, m in stocks}
code_to_label = {c: f"{n} ({c}) · {m}" for c, n, m in stocks}

default_label = code_to_label.get("000270", code_to_label.get("005930", stock_labels[0] if stock_labels else ""))
if "stock_search_select" not in st.session_state or st.session_state["stock_search_select"] not in label_to_code:
    st.session_state["stock_search_select"] = default_label

supports_accept_new = "accept_new_options" in inspect.signature(st.selectbox).parameters

with st.sidebar:
    st.subheader("종목 정보")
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
            placeholder="클릭 후 바로 입력 (예: 포스코퓨처엠, 003670)",
            key="stock_quick_filter",
        ).strip()
        q_low = filter_txt.lower()
        view_labels = [lbl for lbl in stock_labels if q_low in lbl.lower()] if q_low else stock_labels
        if not view_labels:
            view_labels = stock_labels
        picked_lbl = st.selectbox(
            "종목명 검색",
            options=view_labels,
            key="stock_search_select",
            help="목록을 드래그/스크롤해 선택할 수 있습니다.",
        )
        ticker = label_to_code.get(picked_lbl, "000270")
        stock_name = code_to_name.get(ticker, ticker)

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
    st.warning("종목 데이터를 불러오지 못했습니다. 종목과 시작일·마감일을 확인해 주세요.")
    st.stop()

df = df_raw.copy()
display_name = stock_name if stock_name else ticker
st.caption(f"대상 종목: **{display_name} ({ticker})** | 기간: **{start_date} ~ {end_date}** | 데이터: **{len(df)}거래일**")


def render_rule_builder(prefix: str, target_key: str, default_price_hint: float) -> tuple[pd.Series, pd.Series, str]:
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

    sig, exec_px_s, expr_str = combine_rules(df, current_rules)
    st.code(expr_str, language=None)
    return sig, exec_px_s, expr_str


def render_buy_tranche(
    stage_label: str,
    prefix: str,
    target_key: str,
    default_amount_krw: float,
    default_drop_pct: float,
    default_price_hint: float,
    allow_drop_mode: bool = False,
    enabled: bool = True,
) -> dict:
    st.subheader(stage_label)
    if not enabled:
        st.caption("이전 차수 조건이 설정되지 않아 이 차수는 비활성화되어 있습니다.")
        return {
            "enabled": False,
            "has_rules": False,
            "mode": "지표 조건으로 매수",
            "drop_pct": float(default_drop_pct),
            "amount_krw": 0.0,
            "signal": pd.Series(False, index=df.index),
            "exec_price": df["close"].copy(),
            "summary": "미작동",
        }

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

    sig, exec_px_s, expr_str = render_rule_builder(prefix, target_key, default_price_hint)
    has_rules = len(st.session_state[target_key]) > 0
    summary = f"{int(amt_krw):,}원 · {expr_str}" if has_rules else "미설정"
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


def render_sell_stage(
    stage_label: str,
    prefix: str,
    target_key: str,
    default_tp: float,
    default_ratio: int,
    default_price_hint: float,
    enabled: bool = True,
) -> tuple[str, pd.Series, pd.Series, float, int, str]:
    st.subheader(stage_label)
    if not enabled:
        st.caption("1차 매도 비중이 100%로 설정되어 2차 매도는 작동하지 않습니다.")
        return "지표 조건으로 매도", pd.Series(False, index=df.index), df["close"].copy(), default_tp, 0, "미작동(1차 100% 청산)"

    m_col, r_col = st.columns([3.0, 1.5])
    with m_col:
        sell_mode = st.radio(
            f"{stage_label} 실행 방식",
            ["지표 조건으로 매도", "무조건 익절 목표로만 매도"],
            horizontal=True,
            key=f"{prefix}_mode",
        )
    with r_col:
        ratio_pct = int(
            st.selectbox(
                f"{stage_label} 매도 비중",
                options=[25, 50, 75, 100],
                index=[25, 50, 75, 100].index(default_ratio) if default_ratio in [25, 50, 75, 100] else 1,
                format_func=lambda v: f"{v}%",
                key=f"{prefix}_ratio_25",
            )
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
        summary_str = f"무조건 익절 +{float(tp_only_pct):.1f}% ({ratio_pct}%)"
        return sell_mode, pd.Series(False, index=df.index), df["close"].copy(), float(tp_only_pct), ratio_pct, summary_str

    sig, exec_px_s, expr_str = render_rule_builder(prefix, target_key, default_price_hint)
    full_summary = f"[{ratio_pct}%] {expr_str}" if expr_str != "미설정" else "미설정"
    return sell_mode, sig, exec_px_s, default_tp, ratio_pct, full_summary


latest_close = float(df["close"].iloc[-1])
tab_buy, tab_sell = st.tabs(["매수 기준", "매도 기준"])

with tab_buy:
    b1_info = render_buy_tranche(
        "1차 매수",
        "buy1",
        "buy1_rules",
        default_amount_krw=5_000_000.0,
        default_drop_pct=5.0,
        default_price_hint=latest_close,
        allow_drop_mode=False,
        enabled=True,
    )
    st.divider()
    b2_info = render_buy_tranche(
        "2차 매수",
        "buy2",
        "buy2_rules",
        default_amount_krw=3_000_000.0,
        default_drop_pct=5.0,
        default_price_hint=latest_close,
        allow_drop_mode=True,
        enabled=b1_info["has_rules"],
    )
    st.divider()
    b3_info = render_buy_tranche(
        "3차 매수",
        "buy3",
        "buy3_rules",
        default_amount_krw=2_000_000.0,
        default_drop_pct=10.0,
        default_price_hint=latest_close,
        allow_drop_mode=True,
        enabled=(b1_info["has_rules"] and b2_info["has_rules"]),
    )

active_buy_stages: list[dict] = []
if b1_info["has_rules"]:
    active_buy_stages.append(b1_info)
    if b2_info["has_rules"]:
        active_buy_stages.append(b2_info)
        if b3_info["has_rules"]:
            active_buy_stages.append(b3_info)

with tab_sell:
    sell1_mode, sell1_sig, sell1_exec_px, sell1_tp_pct, sell1_ratio_pct, sell1_expr = render_sell_stage(
        "1차 매도", "sell1", "sell1_rules", 5.2, 50, latest_close, enabled=True
    )
    st.divider()
    sell2_is_active = sell1_ratio_pct < 100
    sell2_mode, sell2_sig, sell2_exec_px, sell2_tp_pct, sell2_ratio_pct, sell2_expr = render_sell_stage(
        "2차 매도", "sell2", "sell2_rules", 10.0, 50, latest_close, enabled=sell2_is_active
    )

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
    sell2_ratio_pct=float(sell2_ratio_pct),
    tp_pct=float(tp_pct),
    use_tp=bool(use_tp),
    sl_pct=float(sl_pct),
    use_sl=bool(use_sl),
    max_hold_days=int(max_hold_days),
    use_max_hold=bool(use_max_hold),
    fee_pct=float(fee_pct),
)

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
if b1_info["has_rules"] and b2_info["has_rules"]:
    buy_summary_parts.append(f"2차: {b2_info['summary']}")
    if b3_info["has_rules"]:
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

with summary_placeholder.container():
    st.markdown(
        f"""
        <div class="lk-summary-card">
            <div class="lk-card-header">결과 요약창</div>
            <div class="lk-meta-row"><strong>종목명:</strong> {display_name} ({ticker})</div>
            <div class="lk-meta-row"><span class="lk-badge-buy">매수</span> {buy_summary_html}</div>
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
                    <div class="lk-kpi-label">MDD</div>
                    <div class="lk-kpi-val {mdd_cls}">{mdd_val:.2f}%</div>
                </div>
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">평균 보유기간</div>
                    <div class="lk-kpi-val">{avg_hold:.1f}일</div>
                </div>
                <div class="lk-kpi-box">
                    <div class="lk-kpi-label">손익비</div>
                    <div class="lk-kpi-val">{payoff_val:.2f}</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.divider()
st.subheader("백테스트 결과 요약")
m1, m2, m3, m4, m5, m6, m7, m8 = st.columns(8)
m1.metric("총 거래 횟수", f"{total_trades}회")
m2.metric("익절/분할 횟수", f"{tp_count}회")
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
    reasons = sorted(trades_df["청산사유"].astype(str).unique().tolist())
    selected_reasons = st.multiselect("청산사유 필터", options=reasons, default=reasons, key="trade_reason_filter")
    filtered_trades = trades_df[trades_df["청산사유"].astype(str).isin(selected_reasons)] if selected_reasons else trades_df
    st.dataframe(filtered_trades, use_container_width=True, hide_index=True)

    csv_bytes = filtered_trades.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="상세 거래 내역 CSV 다운로드",
        data=csv_bytes,
        file_name=f"lk_backtest_{ticker}_{start_date}_{end_date}.csv",
        mime="text/csv",
    )
else:
    st.info("현재 조건으로 발생한 거래 내역이 없습니다.")
