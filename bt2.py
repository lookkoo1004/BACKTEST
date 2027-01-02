"""백테스트2: 찾기 → 검증·개선 → 종목별 비교 → 오늘의 신호"""
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from screener import (
    build_universe,
    filter_above_ma,
    filter_buy_signals_from_board,
    filter_buy_signals_from_trades,
    get_board_start,
)

# ───────── 지표 (새 지표는 함수 하나 + @ind 한 줄) ─────────
IND = {}  # 이름: (함수, 기본 n, 기본 k)


def ind(name, n, k=0.0):
    def wrap(f):
        IND[name] = (f, n, k)
        return f
    return wrap


def _atr(d, n):
    pc = d.close.shift()
    tr = pd.concat([d.high - d.low, (d.high - pc).abs(), (d.low - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()  # 영웅문 방식


def _rsi(c, n):
    x = c.diff()
    up = x.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 * up / (up + dn)


# 함수는 (신호, 기준선 또는 None)을 돌려줌
@ind("켈트너 하단터치", 20, 2.0)
def kc_low(d, n, k):
    line = d.close.ewm(span=n, adjust=False).mean() - k * _atr(d, n)
    return d.low <= line, line


@ind("켈트너 상단터치", 20, 2.0)
def kc_up(d, n, k):
    line = d.close.ewm(span=n, adjust=False).mean() + k * _atr(d, n)
    return d.high >= line, None


@ind("볼린저 하단터치", 20, 2.0)
def bb_low(d, n, k):
    line = d.close.rolling(n).mean() - k * d.close.rolling(n).std(ddof=0)
    return d.low <= line, line


@ind("볼린저 상단터치", 20, 2.0)
def bb_up(d, n, k):
    return d.high >= d.close.rolling(n).mean() + k * d.close.rolling(n).std(ddof=0), None


@ind("엔벨로프 하단터치", 20, 20.0)
def env_low(d, n, k):
    line = d.close.rolling(n).mean() * (1 - k / 100)
    return d.low <= line, line


@ind("RSI 이하", 2, 10.0)
def rsi_low(d, n, k):
    return _rsi(d.close, n) <= k, None


@ind("RSI 이상", 14, 70.0)
def rsi_high(d, n, k):
    return _rsi(d.close, n) >= k, None


@ind("이평선 위", 200)
def above_ma(d, n, k):
    return d.close > d.close.rolling(n).mean(), None


@ind("이평선 이탈", 50)
def below_ma(d, n, k):
    return d.close < d.close.rolling(n).mean(), None


@ind("정배열(단기 n, 장기 k)", 50, 150.0)
def aligned(d, n, k):
    s, l = d.close.rolling(n).mean(), d.close.rolling(int(k)).mean()
    return (d.close > s) & (s > l), None


@ind("신고가 돌파", 20)
def breakout(d, n, k):
    return d.close > d.high.rolling(n).max().shift(), None


@ind("신저가 이탈", 10)
def breakdown(d, n, k):
    return d.close < d.low.rolling(n).min().shift(), None


@ind("거래량 급증(k배)", 50, 1.5)
def vol_up(d, n, k):
    return d.volume > d.volume.rolling(n).mean().shift() * k, None


@ind("상대강도 우위(코스피 대비 k%p)", 120, 0.0)
def rel_str(d, n, k):
    return (d.close.pct_change(n) - d.kospi.pct_change(n)) * 100 > k, None


@ind("상승장악형", 200, 0.0)
def bullish_engulfing(d, n, k):
    ma_n = 200 if not n or int(n) < 2 else int(n)
    ma = d.close.rolling(ma_n).mean()
    above_ma = d.close > ma

    prev_open = d.open.shift(1)
    prev_close = d.close.shift(1)
    prev_bear = prev_close < prev_open

    cur_bull = d.close > d.open
    engulfs_body = (d.open < prev_close) & (d.close > prev_open)

    sig = above_ma & prev_bear & cur_bull & engulfs_body
    return sig.fillna(False), ma


@ind("진입봉 고가 돌파", 2)
def entry_high(d, n, k):
    return pd.Series(False, index=d.index), None  # run()에서 판단


@ind("진입봉 저가 이탈", 2)
def entry_low(d, n, k):
    return pd.Series(False, index=d.index), None  # run()에서 판단


@ind("적삼병 바닥", 60, 8.0)
def three_soldiers(d, n, k):
    """최근 n봉 최저가가 k봉 안 + 양봉 3개 연속 + 종가가 차례로 상승."""
    bottom = d.low.rolling(int(k)).min() <= d.low.rolling(n).min()
    bull, up = d.close > d.open, d.close > d.close.shift(1)
    three = bull & bull.shift(1, fill_value=False) & bull.shift(2, fill_value=False) & up & up.shift(1, fill_value=False)
    return bottom & three, None


@ind("바닥 저가 이탈", 8)
def bottom_break(d, n, k):
    return pd.Series(False, index=d.index), None  # 진입 시점의 바닥은 run()에서 판단


def _disparity(x, n):
    return x / x.rolling(n).mean() * 100  # 이격도 = 종가 ÷ n일 이평 × 100


@ind("이격도 이하", 25, 80.0)
def disp_low(d, n, k):
    return _disparity(d.close, n) < k, None


@ind("이격도 이상", 25, 90.0)
def disp_high(d, n, k):
    return _disparity(d.close, n) > k, None


@ind("지수 이격도 이하", 25, 95.0)
def index_disp_low(d, n, k):
    return _disparity(d.kospi, n) <= k, None


def S(buy, sell=(), tp=0.0, sl=8.0, hold=0, adds=()):
    return dict(buy=[list(x) for x in buy], sell=[list(x) for x in sell],
                tp=tp, sl=sl, hold=hold, adds=list(adds))


# 대가 기법은 핵심 아이디어만 옮긴 간이판
PRESETS = {
    "내 방식(켈트너 분할매수)": S([("켈트너 하단터치", 20, 2)], tp=5.2, sl=10, hold=10, adds=[7, 14]),
    "RSI2 눌림목(코너스식)": S([("RSI 이하", 2, 10), ("이평선 위", 200, 0)], [("이평선 위", 5, 0)], sl=10, hold=10),
    "볼린저 반등": S([("볼린저 하단터치", 20, 2)], [("볼린저 상단터치", 20, 2)], sl=8, hold=20),
    "20일 돌파(터틀식)": S([("신고가 돌파", 20, 0)], [("신저가 이탈", 10, 0)]),
    "추세추종(미너비니식)": S([("정배열(단기 n, 장기 k)", 50, 150), ("신고가 돌파", 60, 0),
                        ("상대강도 우위(코스피 대비 k%p)", 120, 0)], [("이평선 이탈", 50, 0)]),
    "신고가+거래량(오닐식)": S([("신고가 돌파", 120, 0), ("거래량 급증(k배)", 50, 1.5)], tp=20, hold=60),
    "적삼병 바닥매매": S([("적삼병 바닥", 60, 8)], [("진입봉 고가 돌파", 2, 0), ("바닥 저가 이탈", 8, 0)],
                   sl=0, hold=20),
    "BNF 이격도 역추세": S([("이격도 이하", 25, 80), ("지수 이격도 이하", 25, 95)], [("이격도 이상", 25, 90)],
                     sl=15, hold=10),
}


# ───────── 데이터 · 계산 ─────────
@st.cache_data(ttl=3600)
def listing():
    """최근 14일 저장 파일 중 시총이 채워진 가장 최신 것을 사용."""
    base = "https://raw.githubusercontent.com/FinanceData/fdr_krx_data_cache/master/data/listing/krx/"
    for back in range(15):
        day = date.today() - timedelta(days=back)
        try:
            df = pd.read_csv(f"{base}{day:%Y-%m-%d}.csv", dtype={"Code": str})
        except Exception:
            continue
        df = df[df["Market"].astype(str).str.match("KOSPI|KOSDAQ")]
        df = df.assign(cap=pd.to_numeric(df["Marcap"], errors="coerce") / 1e8)
        df = df[df["cap"] > 0]
        if len(df) > 1000:  # 비어 있거나 덜 채워진 파일은 건너뜀
            return df.sort_values("cap", ascending=False)[["Code", "Name", "cap"]]
    raise ValueError("최근 14일의 시가총액 파일을 불러오지 못했습니다. 잠시 후 새로고침하세요.")


def signals(d, s):
    buy = pd.Series(bool(s["buy"]), index=d.index)
    line = None
    for name, n, k in s["buy"]:
        sig, ln = IND[name][0](d, int(n), k)
        buy &= sig.fillna(False)
        line = ln if ln is not None else line
    sell = pd.Series(False, index=d.index)
    for name, n, k in s["sell"]:
        sell |= IND[name][0](d, int(n), k)[0].fillna(False)
    return buy.to_numpy(), sell.to_numpy(), line


def run(d, bull, up, down, start, fee=0.2):
    """up/down: 강세·약세장 전략(None이면 매수 안 함). 청산은 진입한 전략을 따름."""
    sg = [signals(d, s) if s else None for s in (up, down)]
    o, h, l, c = (d[x].to_numpy() for x in ("open", "high", "low", "close"))
    out, pos = [], None

    def row(i, px, why):
        s = pos["s"]
        ret = (px / pos["avg"] - 1) * 100 - fee
        return {"진입일": d.index[pos["i"]], "청산일": d.index[i], "차수": pos["stage"],
                "평균가": pos["avg"], "청산가": px, "수익률(%)": ret,
                "손익(만원)": 1000 * pos["stage"] * ret / 100, "사유": why,
                "시장": "강세" if pos["m"] == 0 else "약세",
                "익절가": pos["avg"] * (1 + s["tp"] / 100) if s["tp"] else np.nan,
                "손절가": pos["avg"] * (1 - s["sl"] / 100) if s["sl"] else np.nan,
                "추가매수가": pos["first"] * (1 - s["adds"][pos["stage"] - 1] / 100)
                if pos["stage"] <= len(s["adds"]) else np.nan}

    for i in range(int(d.index.searchsorted(start)), len(d)):
        if pos is None:
            m = 0 if bull[i] else 1
            if sg[m] and sg[m][0][i]:
                pos = dict(i=i, m=m, s=(up, down)[m], avg=c[i], first=c[i], stage=1, qty=1 / c[i])
            continue
        s, added = pos["s"], False
        while pos["stage"] <= len(s["adds"]) and c[i] <= pos["first"] * (1 - s["adds"][pos["stage"] - 1] / 100):
            pos["qty"] += 1 / c[i]
            pos["stage"] += 1
            pos["avg"] = pos["stage"] / pos["qty"]
            added = True
        if added:
            continue
        stop, target = pos["avg"] * (1 - s["sl"] / 100), pos["avg"] * (1 + s["tp"] / 100)
        px = why = None
        if s["sl"] and l[i] <= stop:
            px, why = min(o[i], stop), "손절"
        elif s["hold"] and i - pos["i"] >= s["hold"]:
            px, why = c[i], "만기"
        elif sg[pos["m"]][1][i] or (
                any(x[0] == "진입봉 고가 돌파" for x in s["sell"]) and c[i] > h[pos["i"]]) or (
                any(x[0] == "진입봉 저가 이탈" for x in s["sell"]) and c[i] < l[pos["i"]]):
            px, why = c[i], "지표매도"
        elif s["tp"] and h[i] >= target:
            px, why = target, "익절"
        # 바닥 = 진입봉까지 n봉의 최저 저가. 종가가 그 아래면 손절
        for name, n, _ in s["sell"]:
            if name == "바닥 저가 이탈" and why != "손절" and c[i] < l[max(0, pos["i"] - int(n) + 1):pos["i"] + 1].min():
                px, why = c[i], "바닥손절"
        if why:
            out.append(row(i, px, why))
            pos = None
    if pos:
        out.append(row(len(d) - 1, c[-1], "보유중"))
    return out


def run_all(data, cfg, up, down):
    rows = []
    for (code, name), d in data.items():
        bull = (d.kospi > d.kma).to_numpy()
        rows += [dict(종목=name, 코드=code, **r) for r in run(d, bull, up, down, cfg["start"])]
    return pd.DataFrame(rows)


def stats(t):
    t = t[t["사유"] != "보유중"] if len(t) else t
    if not len(t):
        return {"거래": 0, "승률(%)": 0.0, "평균(%)": 0.0, "손익비율": 0.0, "총손익(만원)": 0}
    p = t["손익(만원)"]
    loss = -p[p < 0].sum()
    return {"거래": len(t), "승률(%)": round((p > 0).mean() * 100, 1), "평균(%)": round(t["수익률(%)"].mean(), 2),
            "손익비율": round(p[p > 0].sum() / loss, 2) if loss else 99.0, "총손익(만원)": round(p.sum())}


def load(load_price, picks, start, kma):
    a = (start - timedelta(days=500)).strftime("%Y-%m-%d")
    b = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    k = load_price("^KS11", a, b)
    if k is None or k.empty:
        st.error("코스피 지수를 불러오지 못했습니다. 잠시 후 다시 실행하세요.")
        st.stop()
    kc = k["close"].astype(float)
    kc.index = pd.to_datetime(kc.index).tz_localize(None)
    data, bar = {}, st.progress(0.0)
    for n, (code, name) in enumerate(picks, 1):
        d = load_price(code, a, b)
        if d is not None and len(d) > 60:
            d = d.copy()
            d["kospi"] = kc.reindex(d.index, method="ffill")
            d["kma"] = kc.rolling(kma).mean().reindex(d.index, method="ffill")
            data[(code, name)] = d
        bar.progress(n / len(picks), text=f"{n}/{len(picks)} {name}")
    bar.empty()
    return data


def chart(d, t, strat, start, key):
    v = d[d.index >= start]
    fig = go.Figure(go.Candlestick(x=v.index, open=v.open, high=v.high, low=v.low, close=v.close,
                                   name="주가", increasing_line_color="#fb7185",
                                   decreasing_line_color="#38bdf8"))
    line = signals(d, strat)[2]
    if line is not None:
        fig.add_scatter(x=v.index, y=line[v.index], name="매수 기준선", line=dict(color="#fbbf24"))
    if len(t):
        done = t[t["사유"] != "보유중"]
        fig.add_scatter(x=t["진입일"], y=d.close.reindex(t["진입일"]), mode="markers", name="매수",
                        marker=dict(symbol="triangle-up", size=12, color="#2dd4bf"))
        fig.add_scatter(x=done["청산일"], y=done["청산가"], mode="markers", name="매도",
                        marker=dict(symbol="triangle-down", size=12, color="#f59e0b"))
    fig.update_layout(template="plotly_dark", height=460, xaxis_rangeslider_visible=False,
                      margin=dict(l=8, r=8, t=8, b=8))
    st.plotly_chart(fig, use_container_width=True, key=key)


def show(df, **kw):
    st.dataframe(df, use_container_width=True, hide_index=True, **kw)


def report(d, t, cfg, name, code, key="res"):
    with st.expander(f"📄 {name} ({code}) 상세 리포트 (눌러서 접기/펼치기)", expanded=True):
        last = t.iloc[-1]
        if last["사유"] == "보유중":
            st.info("보유 중(가상) · " + " · ".join(
                f"{k} {last[k]:,.0f}" for k in ("평균가", "익절가", "손절가", "추가매수가") if pd.notna(last[k])))
        else:
            st.info(f"보유 없음 · 마지막 청산 {last['청산일']:%Y-%m-%d} ({last['사유']})")
        metrics(stats(t))
        a, b, c = st.tabs(["차트", "거래 내역", "누적·연도별"])
        with a:
            chart(d, t, cfg["up"], cfg["start"], f"b2_fig_{key}_{code}")
        x = t.copy()
        seg = [d.loc[s:e] for s, e in zip(x["진입일"], x["청산일"])]
        x["보유일"] = [len(v) - 1 for v in seg]
        x["최고(%)"] = [(v.high.iloc[1:].max() / v.close.iloc[0] - 1) * 100 for v in seg]
        x["최저(%)"] = [(v.low.iloc[1:].min() / v.close.iloc[0] - 1) * 100 for v in seg]
        done = x[x["사유"] != "보유중"]
        with c:
            if len(done):
                cum = done.sort_values("청산일").set_index("청산일")["손익(만원)"].cumsum()
                drop = (cum - cum.cummax().clip(lower=0)).min()
                years = pd.DataFrame([dict(연도=str(y), **stats(g)) for y, g in done.groupby(done["진입일"].dt.year)])
                best, worst = years.loc[years["총손익(만원)"].idxmax()], years.loc[years["총손익(만원)"].idxmin()]
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("누적 손익", f"{cum.iloc[-1]:+,.0f}만원")
                m2.metric("가장 크게 줄었던 폭", f"{drop:,.0f}만원")
                m3.metric("최고의 해", f"{best['연도']}년", f"{best['총손익(만원)']:+,}만원", delta_color="off")
                m4.metric("가장 낮은 해", f"{worst['연도']}년", f"{worst['총손익(만원)']:+,}만원", delta_color="off")

                st.markdown("**누적 손익(만원)**")
                fig = go.Figure(go.Scatter(x=cum.index, y=cum, mode="lines+markers", fill="tozeroy",
                                           line=dict(color="#fbbf24", width=2), fillcolor="rgba(251,191,36,0.15)",
                                           marker=dict(size=7, color=np.where(
                                               done.sort_values("청산일")["손익(만원)"] > 0, "#ef4444", "#3b82f6"))))
                fig.update_layout(template="plotly_dark", height=260, margin=dict(l=8, r=8, t=8, b=8))
                st.plotly_chart(fig, use_container_width=True, key=f"b2_cum_{key}_{code}")

                st.markdown("**연도별 손익(만원)**")
                total = years["총손익(만원)"]
                fig = go.Figure(go.Bar(x=years["연도"], y=total, text=[f"{v:+,}" for v in total],
                                       textposition="outside", cliponaxis=False,
                                       marker_color=np.where(total > 0, "#ef4444", "#3b82f6")))
                fig.update_layout(template="plotly_dark", height=280, margin=dict(l=8, r=8, t=28, b=8),
                                  xaxis_type="category")
                st.plotly_chart(fig, use_container_width=True, key=f"b2_year_{key}_{code}")

                def paint_year(row):
                    rgb = "239,68,68" if row["총손익(만원)"] > 0 else "59,130,246"
                    return [f"background-color: rgba({rgb},0.55); color:#fff; font-weight:700"
                            if col == "총손익(만원)" else f"background-color: rgba({rgb},0.10)" for col in row.index]

                show(years.style.apply(paint_year, axis=1).format(
                    {"승률(%)": "{:.1f}", "평균(%)": "{:+.2f}", "손익비율": "{:.2f}", "총손익(만원)": "{:+,.0f}"}))
            else:
                st.info("청산된 거래가 없습니다.")
        with b:
            x["청산일"] = x["청산일"].dt.strftime("%Y-%m-%d").mask(x["사유"] == "보유중", "보유중")
            x["진입일"] = x["진입일"].dt.strftime("%Y-%m-%d")
            x = x[["진입일", "청산일", "차수", "평균가", "청산가", "수익률(%)", "손익(만원)",
                   "사유", "보유일", "최고(%)", "최저(%)"]].round(2)
            x.insert(2, "결과", np.where(x["청산일"] == "보유중",
                                        np.where(x["수익률(%)"] > 0, "▲ 평가익", "▼ 평가손"),
                                        np.where(x["수익률(%)"] > 0, "▲ 수익", "▼ 손실")))
            win = x["수익률(%)"] > 0
            done_x = x[x["청산일"] != "보유중"]
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("수익 거래", f"{(done_x['수익률(%)'] > 0).sum()}회")
            m2.metric("손실 거래", f"{(done_x['수익률(%)'] <= 0).sum()}회")
            m3.metric("최대 수익", f"{done_x['수익률(%)'].max():+.1f}%" if len(done_x) else "-")
            m4.metric("최대 손실", f"{done_x['수익률(%)'].min():+.1f}%" if len(done_x) else "-")
            fig = go.Figure(go.Bar(x=x["진입일"], y=x["수익률(%)"],
                                   marker_color=np.where(win, "#ef4444", "#3b82f6")))
            fig.update_layout(template="plotly_dark", height=220, margin=dict(l=8, r=8, t=8, b=8),
                              xaxis_type="category", yaxis_ticksuffix="%")
            st.plotly_chart(fig, use_container_width=True, key=f"b2_bar_{key}_{code}")

            def paint(row):
                rgb = "239,68,68" if row["수익률(%)"] > 0 else "59,130,246"
                return [f"background-color: rgba({rgb},0.55); color:#fff; font-weight:700"
                        if col in ("결과", "수익률(%)", "손익(만원)") else f"background-color: rgba({rgb},0.10)"
                        for col in row.index]

            styled = x.iloc[::-1].style.apply(paint, axis=1).format(
                {"평균가": "{:,.0f}", "청산가": "{:,.0f}", "수익률(%)": "{:+.2f}%", "손익(만원)": "{:+,.1f}",
                 "최고(%)": "{:+.1f}", "최저(%)": "{:+.1f}"}, na_rep="-")
            show(styled)
            st.download_button("CSV 다운로드", x.to_csv(index=False).encode("utf-8-sig"),
                               f"{code}_trades.csv", "text/csv", key=f"b2_csv_{key}_{code}")


def metrics(m):
    for col, (k, v) in zip(st.columns(5), m.items()):
        col.metric(k, f"{v:,}")


# ───────── 사이드패널 ─────────
def summary(s, title):
    if not s:
        return f'<div class="lk-line"><b>{title}</b> 매수 안 함</div>'
    def names(rows):
        return " AND ".join(f"{n}({int(p)}" + (f", {k:g})" if k else ")") for n, p, k in rows)
    def line(kind, label, text):
        return f'<div class="lk-line"><span class="lk-pill-{kind}">{label}</span>{text}</div>'
    html = f'<div class="lk-subsec-title">{title}</div>' if title else ""
    html += line("buy", "1차 매수", f"<b>10,000,000원</b> · {names(s['buy'])}")
    for i, x in enumerate(s["adds"], 2):
        html += line("buy", f"{i}차 매수", f"<b>10,000,000원</b> · 1차 매수가 -{x:g}% (종가)")
    sell = ([f"익절 +{s['tp']:g}%"] if s["tp"] else []) + [names([r]) for r in s["sell"]]
    html += line("sell", "매도", " 또는 ".join(sell) or "청산 기준만 적용")
    exit_txt = f"손절 {'-%g%%' % s['sl'] if s['sl'] else 'OFF'} · 최대보유일 {'%g일' % s['hold'] if s['hold'] else 'OFF'}"
    return html + f'<div class="lk-footnote">공통 청산/비용: {exit_txt} · 비용 0.20%</div>'


def merged(mine):
    out = {k: v for k, v in {**PRESETS, **mine}.items() if v}
    return out or dict(PRESETS)


def save_mine(save, mine):
    save("bt2_strategies", mine)
    st.session_state["b2_mine"] = mine
    valid = list(merged(mine)) + ["강세장과 동일", "매수 안 함"]
    for k in ("b2_up", "b2_dn", "b2_base", "b2_board_strat", "b2_scr_strat", "b2_chart"):
        if k in st.session_state and st.session_state[k] not in valid:
            del st.session_state[k]
    # 편집칸이 저장된 값을 다시 읽도록 초기화
    for k in list(st.session_state):
        if str(k).startswith(("b2n", "b2k", "b2tp", "b2sl", "b2h", "b2a", "b2_buy_", "b2_sell_", "b2_name", "b2_sure_")):
            del st.session_state[k]


def editor(strategies, save):
    def _clamp_int(val, lo, hi, default):
        try:
            v = int(val)
        except (TypeError, ValueError):
            v = default
        return max(lo, min(hi, v))

    def _clamp_float(val, lo, hi, default):
        try:
            v = float(val)
        except (TypeError, ValueError):
            v = default
        if v != v:  # NaN 방어
            v = default
        return max(lo, min(hi, v))

    with st.expander("🛠 전략 만들기 · 수정 · 삭제"):
        strat_keys = list(strategies)
        base_n = st.selectbox("불러올 전략", strat_keys, key="b2_base")
        base = strategies[base_n]
        mine = dict(st.session_state.get("b2_mine") or {})
        st.caption("저장 = 새 전략 추가 · 수정 = 덮어쓰기")

        ind_keys = list(IND)
        new = {}
        for side, title in (("buy", "매수 조건(모두 만족)"), ("sell", "매도 조건(하나라도)")):
            raw_side = base.get(side) or []
            old = {x[0]: x for x in raw_side if isinstance(x, (list, tuple)) and len(x) >= 1}
            default_vals = [k for k in old if k in IND]
            new[side] = []

            for name in st.multiselect(title, ind_keys, default_vals, key=f"b2_{side}_{base_n}"):
                src = old.get(name) if name in old else IND.get(name, [name, 20, 0.0])
                n0 = src[1] if len(src) > 1 else 20
                k0 = src[2] if len(src) > 2 else 0.0

                if name in ("상승장악형",):
                    n = 0
                else:
                    n = st.number_input(
                        f"{name} · 기간",
                        min_value=2,
                        max_value=250,
                        value=_clamp_int(n0, 2, 250, 20),
                        key=f"b2n{side}{base_n}{name}",
                    )

                k = st.number_input(
                    f"{name} · 값",
                    min_value=-100.0,
                    max_value=300.0,
                    value=_clamp_float(k0, -100.0, 300.0, 0.0),
                    key=f"b2k{side}{base_n}{name}",
                )
                new[side].append([name, int(n), float(k)])

        new["tp"] = st.number_input(
            "익절 %(0=없음)",
            min_value=0.0,
            max_value=100.0,
            value=_clamp_float(base.get("tp"), 0.0, 100.0, 0.0),
            key=f"b2tp{base_n}",
        )
        new["sl"] = st.number_input(
            "손절 %(0=없음)",
            min_value=0.0,
            max_value=50.0,
            value=_clamp_float(base.get("sl"), 0.0, 50.0, 0.0),
            key=f"b2sl{base_n}",
        )
        new["hold"] = st.number_input(
            "최대 보유일(0=없음)",
            min_value=0,
            max_value=500,
            value=_clamp_int(base.get("hold"), 0, 500, 0),
            key=f"b2h{base_n}",
        )

        adds_src = base.get("adds") or []
        txt = st.text_input(
            "추가매수 하락률(예: 7,14)",
            ",".join(f"{float(x):g}" for x in adds_src),
            key=f"b2a{base_n}",
        )
        name = st.text_input("전략 이름", base_n, key=f"b2_name{base_n}").strip()

        c1, c2, c3 = st.columns(3)
        add = c1.button("저장", key="b2_save", use_container_width=True)
        edit = c2.button("수정", key="b2_edit", use_container_width=True)
        sure = st.checkbox("삭제 확인", key=f"b2_sure_{base_n}")
        drop = c3.button("삭제", key="b2_delbtn", disabled=not (sure and len(strategies) > 1), use_container_width=True)

        def remove(n):
            if n in PRESETS:
                mine[n] = None
            else:
                mine.pop(n, None)

        if any(n in mine for n in PRESETS) and st.button("기본 전략 처음 상태로", key="b2_restore"):
            for n in PRESETS:
                mine.pop(n, None)
            save_mine(save, mine)
            st.rerun()

        if drop:
            remove(base_n)
            st.session_state["b2_mine"] = mine
            save_mine(save, mine)
            st.rerun()

        if add or edit:
            try:
                new["adds"] = [float(x) for x in txt.split(",") if x.strip()]
            except ValueError:
                st.warning("추가매수는 숫자로 입력하세요.")
                return
            if not name or not new["buy"]:
                st.warning("이름과 매수 조건이 필요합니다.")
                return
            if name in strategies and not (edit and name == base_n):
                st.warning("같은 이름이 있습니다. 덮어쓰려면 그 전략을 불러와 '수정'을 누르세요.")
                return
            if edit and name != base_n:
                remove(base_n)
            mine[name] = new
            st.session_state["b2_mine"] = mine
            save_mine(save, mine)
            st.rerun()


# ───────── 검증·개선 ─────────
def verify(t, done, cfg, data, save):
    mid = cfg["start"] + (pd.Timestamp(date.today()) - cfg["start"]) * 0.6
    halves = lambda x: (stats(x[x["진입일"] < mid]), stats(x[x["진입일"] >= mid]))
    a, b = halves(t)
    st.markdown("#### 1. 이 기법, 믿을 만한가?")
    checks = [("거래가 충분한가 (기간마다 30건 이상)", min(a["거래"], b["거래"]) >= 30),
              (f"앞 기간도 수익인가 (평균 {a['평균(%)']:+}%)", a["평균(%)"] > 0),
              (f"최근 기간도 수익인가 (평균 {b['평균(%)']:+}%)", b["평균(%)"] > 0)]
    for label, ok in checks:
        st.write("✅" if ok else "❌", label)
    if all(ok for _, ok in checks):
        st.success("통과. 소액으로 실전 확인을 해볼 수 있습니다.")
    else:
        st.error("아직 실전에 쓰기 이릅니다. 아래 2, 3번을 확인하세요.")

    st.markdown("#### 2. 어디서 잃고 있나?")
    tips = []
    bear = done[done["시장"] == "약세"]["손익(만원)"].sum()
    if bear < 0:
        tips.append(f"약세장에서 {bear:,.0f}만원 → 약세장 기법을 '매수 안 함'으로 시험")
    deep = done[done["차수"] > 1]["손익(만원)"].sum()
    if deep < 0:
        tips.append(f"추가매수한 거래에서 {deep:,.0f}만원 → 추가매수 간격을 넓히거나 없애기")
    cut = (done["사유"] == "손절").mean() * 100 if len(done) else 0
    if cut >= 25:
        tips.append(f"손절이 {cut:.0f}% → 매수 조건에 '이평선 위(200)' 추가 시험")
    for x in tips or ["뚜렷하게 손실이 몰린 곳은 없습니다."]:
        st.warning(x)

    st.markdown("#### 3. 무엇을 바꾸면 좋아지나?")
    if st.button("자동으로 찾아보기", type="primary", key="b2_opt"):
        tries = {"익절 1.5배": ("tp", 1.5), "익절 0.7배": ("tp", 0.7), "손절 0.7배": ("sl", 0.7),
                 "손절 1.5배": ("sl", 1.5), "보유일 2배": ("hold", 2), "보유일 절반": ("hold", .5),
                 "추가매수 없애기": ("adds", 0)}
        best = None
        for label, (key, m) in tries.items():
            def mod(s):
                if not s:
                    return s
                v = [] if key == "adds" else int(s[key] * m) if key == "hold" else round(s[key] * m, 2)
                return {**s, key: v}
            up, down = mod(cfg["up"]), mod(cfg["down"])
            if (up, down) == (cfg["up"], cfg["down"]):
                continue
            x, y = halves(run_all(data, cfg, up, down))
            if x["평균(%)"] > a["평균(%)"] and y["평균(%)"] > b["평균(%)"]:
                if best is None or y["평균(%)"] > best[2]["평균(%)"]:
                    best = (label, x, y, up)
        st.session_state["b2_best"] = best or "없음"
    best = st.session_state.get("b2_best")
    if best == "없음":
        st.info("앞·최근 기간이 모두 좋아지는 변경이 없습니다. 매수 조건을 바꿔보세요.")
    elif best:
        label, x, y, up = best
        st.success(f"추천: **{label}**")
        show(pd.DataFrame({"구분": ["현재", "변경 후"], "앞 평균(%)": [a["평균(%)"], x["평균(%)"]],
                           "최근 평균(%)": [b["평균(%)"], y["평균(%)"]]}))
        if st.button("추천 설정을 내 기법으로 저장", key="b2_apply"):
            mine = dict(st.session_state["b2_mine"])
            mine[f"{cfg['up_n']} + {label}"] = up
            save_mine(save, mine)
            st.rerun()
        st.caption("과거 데이터로 고른 값이라 앞으로도 좋다는 보장은 없습니다.")

    with st.expander("자세한 숫자 보기"):
        for key in ("시장", "차수", "사유"):
            show(pd.DataFrame([{key: k, **stats(g)} for k, g in done.groupby(key)]))


# ───────── 본문 ─────────
CSS = """<style>
:root {--lk-top-offset: 112px;}
.st-key-lk_nav {position: fixed; top: 56px; left: 0; right: 0; width: 100% !important; z-index: 1001;
    background: #0b0e14; padding: 10px 28px; border-bottom: 1px solid rgba(148,163,184,0.22);
    overflow-x: auto;}
.st-key-lk_nav [role="radiogroup"] {flex-wrap: nowrap;}
div[data-testid="stColumn"]:first-child {position: static !important; max-height: none !important;}
div[data-testid="stColumn"]:has(.st-key-b2_panel) {position: sticky !important; top: 118px;
    align-self: flex-start; max-height: calc(100vh - 126px) !important; overflow-y: auto;}
@media (max-width: 768px) {
    div[data-testid="stColumn"]:has(.st-key-b2_panel) {position: static !important; max-height: none !important;}
}
</style>"""


def render(load_price, gs_load, gs_save):
    st.markdown(CSS, unsafe_allow_html=True)
    if "b2_mine" not in st.session_state:
        st.session_state["b2_mine"] = gs_load("bt2_strategies") or {}
    strategies = merged(st.session_state["b2_mine"])
    try:
        u = listing()
    except Exception as e:
        st.error(f"종목 목록 조회 실패: {e}")
        return
    names = dict(zip(u.Code, u.Name))

    left, right = st.columns([1.15, 3], gap="large")
    with left, st.container(key="b2_panel"):
        run_btn = st.button("▶ 백테스트 실행", type="primary", use_container_width=True, key="b2_run")
        with st.expander("📈 종목 설정", expanded=True):
            cap = st.selectbox("시가총액(억) 이상", [3000, 5000, 10000, 50000, 100000], index=2, key="b2_cap")
            limit = st.number_input("최대 종목 수", 10, 1500, 100, 10, key="b2_limit")
            start = pd.Timestamp(st.date_input("시작일", date(2020, 1, 1), key="b2_start"))
            extra = st.multiselect("직접 추가", list(names), format_func=lambda x: f"{names[x]} {x}", key="b2_extra")
        with st.expander("🎯 적용 기법", expanded=True):
            up_n = st.selectbox("강세장 기법", list(strategies), key="b2_up")
            dn_n = st.selectbox("약세장 기법", ["강세장과 동일", "매수 안 함"] + list(strategies), key="b2_dn")
            kma = st.number_input("강세장 = 코스피 > N일선", 5, 250, 120, key="b2_kma")
        up = strategies[up_n]
        down = up if dn_n == "강세장과 동일" else strategies.get(dn_n)
        editor(strategies, gs_save)

    with right:
        with st.expander("매수 / 매도 관련 요약", expanded=True):
            same = dn_n == "강세장과 동일"
            html = summary(up, "" if same else "강세장") + ("" if same else summary(down, "약세장"))
            st.markdown(html, unsafe_allow_html=True)

        with st.expander("📋 기법 현황판 (독립 조회)", expanded=False):
            c1, c2, c3, c4 = st.columns([2.2, 1.2, 1.1, 1.0])
            strat_names = list(strategies)
            default_idx = strat_names.index(up_n) if up_n in strat_names else 0
            board_strat_n = c1.selectbox("현황판 기법", strat_names, index=default_idx, key="b2_board_strat")
            board_cap = c2.selectbox("시총(억)↑", [3000, 5000, 10000, 50000, 100000], index=2, key="b2_board_cap")
            board_n = c3.selectbox("상위 N종목", [30, 50, 100, 200, 300], index=1, key="b2_board_n")
            scan_btn = c4.button("즉시 조회", use_container_width=True, key="b2_board_scan")

            board_days = 365
            board_start = pd.Timestamp(date.today() - timedelta(days=board_days))
            watch_codes = [c for c in (st.session_state.get("b2_watch") or gs_load("bt2_watch") or []) if c in names]
            cache_key = (board_strat_n, board_cap, board_n, board_days, tuple(watch_codes), date.today().isoformat())
            cache = st.session_state.get("b2_board_cache")

            if scan_btn or (cache and cache[0] == cache_key):
                if scan_btn or cache is None:
                    pool = list(dict.fromkeys(watch_codes + list(u[u.cap >= board_cap].Code.head(board_n))))
                    cfg_b = dict(start=board_start, up=strategies[board_strat_n], down=strategies[board_strat_n], up_n=board_strat_n)
                    data_b = load(load_price, [(c, names[c]) for c in pool], board_start, int(kma))
                    t_b = run_all(data_b, cfg_b, cfg_b["up"], cfg_b["down"])
                    st.session_state["b2_board_cache"] = (cache_key, cfg_b, data_b, t_b)
                else:
                    _, cfg_b, data_b, t_b = cache

                st.caption(f"기법: {board_strat_n} · 시총 {board_cap:,}억↑ · 최근 {board_days}일 · {len(data_b)}종목(관심 포함)")
                status_board(t_b, cfg_b, data_b, key="b2_board_tbl")
            else:
                st.caption(f"선택 기준: {board_strat_n} / 시총 {board_cap:,}억↑ / 상위 {board_n}종목 · 최근 {board_days}일")
                st.info("'즉시 조회'를 누르면 왼쪽 백테스트 실행 없이 현황판을 불러옵니다.")

        with st.expander("🔍 매수조건 검색기 (시총·기법·상위N)", expanded=False):
            s1, s2, s3, s4 = st.columns([2.2, 1.2, 1.1, 1.0])
            strat_names = list(strategies)
            default_idx = strat_names.index(up_n) if up_n in strat_names else 0
            scr_strat_n = s1.selectbox("검색 기법", strat_names, index=default_idx, key="b2_scr_strat")
            scr_cap = s2.selectbox("시총(억)↑", [3000, 5000, 10000, 50000, 100000], index=2, key="b2_scr_cap")
            scr_n = s3.selectbox("상위 N종목", [30, 50, 100, 200, 300], index=1, key="b2_scr_n")
            scr_btn = s4.button("매수 검색", use_container_width=True, key="b2_scr_btn")

            scr_above_ma200 = st.checkbox("종목 200일선 위만", value=(scr_strat_n == "상승장악형"), key="b2_scr_ma200")

            scr_days = 365
            scr_start = get_board_start(scr_days)
            watch_codes = [c for c in (st.session_state.get("b2_watch") or gs_load("bt2_watch") or []) if c in names]
            scr_key = (scr_strat_n, scr_cap, scr_n, scr_days, scr_above_ma200, tuple(watch_codes), date.today().isoformat())
            scr_cache = st.session_state.get("b2_scr_cache")

            if scr_btn or (scr_cache and scr_cache[0] == scr_key):
                if scr_btn or scr_cache is None:
                    pool = build_universe(u, scr_cap, scr_n, watch_codes)
                    cfg_s = dict(
                        start=scr_start,
                        up=strategies[scr_strat_n],
                        down=strategies[scr_strat_n],
                        up_n=scr_strat_n,
                    )
                    data_s = load(load_price, [(c, names[c]) for c in pool if c in names], scr_start, int(kma))
                    t_s = run_all(data_s, cfg_s, cfg_s["up"], cfg_s["down"])
                    board_s = build_signal_board(load_price, t_s, cfg_s, data_s)
                    buy_df = filter_buy_signals_from_board(board_s)
                    if len(buy_df) == 0:
                        buy_df = filter_buy_signals_from_trades(t_s, names, scr_strat_n)
                    if scr_above_ma200 and len(buy_df) > 0:
                        buy_df = filter_above_ma(buy_df, data_s, ma_len=200)
                    st.session_state["b2_scr_cache"] = (scr_key, len(data_s), buy_df)
                else:
                    _, _, buy_df = scr_cache

                pool_len = st.session_state["b2_scr_cache"][1]
                ma_label = " · 200일선↑" if scr_above_ma200 else ""
                st.caption(f"기법: {scr_strat_n} · 시총 {scr_cap:,}억↑ · 상위 {scr_n} · 최근 {scr_days}일 · {pool_len}종목{ma_label}")
                st.metric("매수조건 충족 종목", f"{len(buy_df)}개")
                if len(buy_df):
                    st.dataframe(buy_df, use_container_width=True, hide_index=True)
                    st.download_button(
                        "CSV 다운로드",
                        buy_df.to_csv(index=False).encode("utf-8-sig"),
                        file_name=f"buy_signals_{date.today().isoformat()}.csv",
                        mime="text/csv",
                        key="b2_scr_dl",
                    )
                else:
                    st.info("선택한 조건에서 오늘 기준 매수신호 종목이 없습니다.")
            else:
                st.caption(f"선택 기준: {scr_strat_n} / 시총 {scr_cap:,}억↑ / 상위 {scr_n}종목 · 최근 {scr_days}일")
                st.info("'매수 검색'을 누르면 왼쪽 백테스트 실행 없이 매수신호 종목만 조회합니다.")

        body(load_price, gs_load, gs_save, u, names, strategies, run_btn,
             (cap, limit, start, extra, up_n, dn_n, kma, up, down))


def body(load_price, gs_load, gs_save, u, names, strategies, run_btn, opt):
    cap, limit, start, extra, up_n, dn_n, kma, up, down = opt
    if run_btn:
        sel = u[u.cap >= cap]
        codes = list(dict.fromkeys(extra + list(sel.Code.head(int(limit)))))
        cfg = dict(start=start, up=up, down=down, up_n=up_n, label=f"강세 {up_n} / 약세 {dn_n}")
        data = load(load_price, [(x, names[x]) for x in codes], start, int(kma))
        st.session_state["b2_res"] = (cfg, data, run_all(data, cfg, up, down))
        st.session_state.pop("b2_best", None)

    t1, t2, t3, t4, t5 = st.tabs(["📊 결과", "🔍 검증·개선", "⚖️ 기법 비교", "🔔 오늘의 신호", "⭐ 관심종목"])
    with t5:
        watch_tab(load_price, gs_load, gs_save, names, dict(start=start, up=up, down=down), int(kma))
    res = st.session_state.get("b2_res")
    if res is None or not len(res[2]):
        with t1:
            st.info("왼쪽에서 설정하고 '백테스트 실행'을 누르세요." if res is None
                    else "거래가 없습니다. 조건을 완화해 보세요.")
        return
    cfg, data, t = res
    with t1:
        st.caption(f"실행한 조건: {cfg['label']} · {len(data)}종목 · 설정을 바꾸면 다시 실행")
    done = t[t["사유"] != "보유중"].sort_values("청산일")
    with t1:
        metrics(stats(t))
        if len(done):
            st.line_chart(done.groupby("청산일")["손익(만원)"].sum().cumsum(), height=240)
        rank = pd.DataFrame([dict(종목=n, 코드=c, **stats(g)) for (n, c), g in t.groupby(["종목", "코드"])])
        rank = rank.sort_values("총손익(만원)", ascending=False).reset_index(drop=True)
        st.caption("표 왼쪽 칸을 누르면 아래에 상세 리포트가 나옵니다.")
        ev = st.dataframe(rank, use_container_width=True, hide_index=True, height=300,
                          on_select="rerun", selection_mode="single-row", key="b2_rank")
        picked = ev.selection.rows
        if picked and picked[0] < len(rank):
            name, code = rank.loc[picked[0], ["종목", "코드"]]
            report(data[(code, name)], t[t["코드"] == code], cfg, name, code)
    with t2:
        verify(t, done, cfg, data, gs_save)
    with t3:
        key = st.selectbox("종목", list(data), format_func=lambda x: x[1], key="b2_stock")
        rows = {n: run_all({key: data[key]}, cfg, s, s) for n, s in strategies.items()}
        show(pd.DataFrame([dict(기법=n, **stats(x)) for n, x in rows.items()])
             .sort_values("총손익(만원)", ascending=False))
        pick = st.selectbox("차트에 표시할 기법", list(strategies), key="b2_chart")
        chart(data[key], rows[pick], strategies[pick], cfg["start"], "b2_fig_cmp")
    with t4:
        signal_board(t, cfg, data)


def watch_tab(load_price, gs_load, gs_save, names, cfg, kma):
    if "b2_watch" not in st.session_state:
        st.session_state["b2_watch"] = gs_load("bt2_watch") or []
    saved = [c for c in st.session_state["b2_watch"] if c in names]
    picks = st.multiselect("관심종목 (이름이나 코드로 검색)", list(names), saved,
                           format_func=lambda x: f"{names[x]} {x}", key="b2_watch_sel")
    if st.button("관심종목 저장", key="b2_watch_save"):
        gs_save("bt2_watch", picks)
        st.session_state["b2_watch"] = picks
        st.success("저장했습니다.")
    if not picks:
        st.info("종목을 추가하고 '관심종목 저장'을 누르세요.")
        return
    data = load(load_price, [(c, names[c]) for c in picks], cfg["start"], kma)
    t = run_all(data, cfg, cfg["up"], cfg["down"])
    st.caption("왼쪽에서 고른 전략 기준의 현재 상태입니다.")
    signal_board(t, cfg, data, "b2_near_watch")
    if data and len(t):
        key = st.selectbox("상세 리포트 볼 종목", list(data), format_func=lambda x: x[1], key="b2_watch_one")
        one = t[t["코드"] == key[0]]
        if len(one):
            report(data[key], one, cfg, key[1], key[0], "watch")
        else:
            st.info("이 기간에 거래가 없습니다.")


def status_board(t, cfg, data, key="b2_exp_board"):
    if not data:
        st.info("표시할 종목 데이터가 없습니다.")
        return
    rows = []
    for (code, name), d in data.items():
        last = d.index[-1]
        close = float(d.close.iloc[-1])
        x = t[t["코드"] == code] if len(t) else t
        r = x.iloc[-1] if len(x) else None
        s = cfg["up"] if d.kospi.iloc[-1] > d.kma.iloc[-1] else cfg["down"]
        line = signals(d, s)[2] if s else None

        state, stage, reason = "매수대기", "-", "-"
        pnl_pct = avg_px = tp_px = sl_px = add_px = gap_pct = np.nan

        if r is not None and r["사유"] == "보유중":
            state = "매수신호" if r["진입일"] == last else "보유"
            stage = f"{int(r['차수'])}차"
            pnl_pct = r["수익률(%)"]
            avg_px, tp_px, sl_px, add_px = r["평균가"], r["익절가"], r["손절가"], r["추가매수가"]
            hit_add = pd.notna(add_px) and close <= add_px
            reason = ("당일 진입" if state == "매수신호" else f"보유({r['시장']})") + (" · 추매구간" if hit_add else "")
        elif r is not None and r["청산일"] == last:
            state = f"매도({r['사유']})"
            stage = f"{int(r['차수'])}차"
            pnl_pct = r["수익률(%)"]
            reason = r["사유"]
        elif line is not None and pd.notna(line.iloc[-1]):
            gap_pct = (close / line.iloc[-1] - 1) * 100
            if 0 <= gap_pct <= 3.0:
                state = "매수근접"
                reason = f"기준선 +{gap_pct:.1f}%"

        rows.append({
            "상태": state, "종목": name, "차수": stage, "현재가": close,
            "평균가": avg_px, "수익률(%)": pnl_pct, "익절가": tp_px,
            "손절가": sl_px, "추가매수가": add_px, "기준선까지(%)": gap_pct, "사유": reason,
        })

    df = pd.DataFrame(rows)
    kind = df["상태"].map(lambda v: "매도/청산" if v.startswith("매도") else v)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("매수신호", f"{(kind == '매수신호').sum()}개")
    c2.metric("보유", f"{(kind == '보유').sum()}개")
    c3.metric("매도/청산", f"{(kind == '매도/청산').sum()}개")
    c4.metric("매수근접", f"{(kind == '매수근접').sum()}개")

    opts = ["매수신호", "보유", "매도/청산", "매수근접", "매수대기"]
    picked = st.multiselect("표시할 상태", opts, default=["매수신호", "보유", "매도/청산", "매수근접"],
                          key=f"{key}_filter")
    view = df[kind.isin(picked)].copy()
    prio = {"매도/청산": 0, "매수신호": 1, "매수근접": 2, "보유": 3, "매수대기": 4}
    view["_p"] = kind.loc[view.index].map(prio).fillna(9)
    view = view.sort_values(["_p", "종목"]).drop(columns=["_p"])

    fmt = {"현재가": "{:,.0f}", "평균가": "{:,.0f}", "익절가": "{:,.0f}",
           "손절가": "{:,.0f}", "추가매수가": "{:,.0f}", "수익률(%)": "{:+.2f}%",
           "기준선까지(%)": "{:+.1f}%"}
    show(view.style.format(fmt, na_rep="-"), height=min(360, 42 + 35 * max(1, len(view))))


def signal_board(t, cfg, data, key="b2_near"):
    if not data:
        st.info("표시할 종목 데이터가 없습니다.")
        return
    near = st.slider("근접 기준(%)", 1, 10, 3, key=key)
    board = []
    for (code, name), d in data.items():
        last = d.index[-1]
        x = t[t["코드"] == code] if len(t) else t
        r = x.iloc[-1] if len(x) else None
        s = cfg["up"] if d.kospi.iloc[-1] > d.kma.iloc[-1] else cfg["down"]
        line = signals(d, s)[2] if s else None
        row = {"상태": "매수대기", "종목": name, "손익": "-", "수익률(%)": np.nan,
               "기준일": last.date(), "현재가": d.close.iloc[-1]}
        if r is not None and r["사유"] == "보유중":
            row["상태"] = "매수신호" if r["진입일"] == last else "보유"
            row.update({k: round(r[k]) for k in ("평균가", "익절가", "손절가", "추가매수가") if pd.notna(r[k])})
        elif r is not None and r["청산일"] == last:
            row["상태"] = f"청산({r['사유']})"
        elif line is not None:
            gap = (d.close.iloc[-1] / line.iloc[-1] - 1) * 100
            row["기준선까지(%)"] = round(gap, 1)
            if 0 <= gap <= near:
                row["상태"] = "매수근접"
        if row["상태"] == "보유" or row["상태"].startswith("청산"):
            row["수익률(%)"] = r["수익률(%)"]
            row["손익"] = "▲ 수익" if r["수익률(%)"] > 0 else "▼ 손실"
        board.append(row)
    board = pd.DataFrame(board)
    order = {"매수신호": 0, "매수근접": 1, "보유": 2, "매수대기": 4}
    board = board.sort_values("상태", key=lambda s: s.map(order).fillna(3))
    holding = board[board["상태"] == "보유"]["수익률(%)"]
    a, b, c, e = st.columns(4)
    a.metric("보유 종목", f"{len(holding)}개")
    b.metric("수익 중", f"{(holding > 0).sum()}개")
    c.metric("손실 중", f"{(holding <= 0).sum()}개")
    e.metric("평균 수익률", f"{holding.mean():+.2f}%" if len(holding) else "-")

    def pnl_color(v):
        up = v == "▲ 수익" or (isinstance(v, float) and v > 0)
        down = v == "▼ 손실" or (isinstance(v, float) and v <= 0)
        if up:
            return "color:#fff; background-color:rgba(239,68,68,0.55); font-weight:700"
        if down:
            return "color:#fff; background-color:rgba(59,130,246,0.55); font-weight:700"
        return ""

    def state_color(v):
        colors = {"매수신호": "#fbbf24", "매수근접": "#a78bfa", "보유": "#2dd4bf"}
        return f"color:{colors[v]}; font-weight:700" if v in colors else ""

    prices = [x for x in ("현재가", "평균가", "익절가", "손절가", "추가매수가") if x in board]
    fmt = {x: "{:,.0f}" for x in prices}
    fmt["수익률(%)"] = "{:+.2f}%"
    if "기준선까지(%)" in board:
        fmt["기준선까지(%)"] = "{:+.1f}%"
    styled = (board.style.map(pnl_color, subset=["손익", "수익률(%)"])
              .map(state_color, subset=["상태"]).format(fmt, na_rep="-"))
    show(styled, height=min(500, 40 + 36 * len(board)))
    st.caption("빨강 = 수익, 파랑 = 손실. 보유와 손익은 백테스트상 가상 매매 기준이라 실제 잔고와 다릅니다.")


def build_signal_board(load_price, trades_df, cfg, data):
    """status_board()와 동일한 기준으로 카운트·종목 목록을 반환 (UI 비의존)."""
    counts = {"매수신호": 0, "보유": 0, "매도/청산": 0, "매수근접": 0}
    items = {"매수신호": [], "보유": [], "매도/청산": [], "매수근접": []}
    if not data:
        return {"counts": counts, "items": items, "total": 0}

    for (code, name), d in data.items():
        last = d.index[-1]
        close = float(d.close.iloc[-1])
        x = trades_df[trades_df["코드"] == code] if len(trades_df) else trades_df
        r = x.iloc[-1] if len(x) else None
        s = cfg["up"] if d.kospi.iloc[-1] > d.kma.iloc[-1] else cfg["down"]
        line = signals(d, s)[2] if s else None

        if r is not None and r["사유"] == "보유중":
            is_new = r["진입일"] == last
            bucket = "매수신호" if is_new else "보유"
            counts[bucket] += 1
            pnl = float(r["수익률(%)"])
            tag = f"{name}({int(r['차수'])}차 {pnl:+.1f}%)"
            if pd.notna(r["추가매수가"]) and close <= r["추가매수가"]:
                tag += "·추매"
            items[bucket].append(tag)
        elif r is not None and r["청산일"] == last:
            counts["매도/청산"] += 1
            items["매도/청산"].append(f"{name}({r['사유']} {float(r['수익률(%)']):+.1f}%)")
        elif line is not None and pd.notna(line.iloc[-1]):
            gap_pct = (close / float(line.iloc[-1]) - 1) * 100
            if 0 <= gap_pct <= 3.0:
                counts["매수근접"] += 1
                items["매수근접"].append(f"{name}(+{gap_pct:.1f}%)")

    return {"counts": counts, "items": items, "total": len(data)}
