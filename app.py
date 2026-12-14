import FinanceDataReader as fdr
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

st.set_page_config(
    page_title="Keltner Channel 백테스트",
    page_icon="📈",
    layout="wide",
)

st.title("📈 Keltner Channel 매수·매도 백테스트")
st.caption("종목과 Keltner Channel 기준을 선택하면 기준 요약, 성과 표, 차트를 바로 확인할 수 있습니다.")

# ---------------------------------------------------------
# 1. 사이드바: 종목 및 전략 기준 선택
# ---------------------------------------------------------
PRESET_TICKERS = {
    "삼성전자 (005930)": "005930",
    "SK하이닉스 (000660)": "000660",
    "현대차 (005380)": "005380",
    "삼성전기 (009150)": "009150",
    "NAVER (035420)": "035420",
}

with st.sidebar:
    st.header("⚙️ 종목 및 전략 설정")
    selected_label = st.selectbox("관심 종목 선택", list(PRESET_TICKERS.keys()), index=0)
    custom_ticker = st.text_input("종목코드 직접 입력 (선택 시 우선 적용)", value="").strip()
    ticker = custom_ticker if custom_ticker else PRESET_TICKERS[selected_label]

    start_date = st.text_input("시작일 (YYYY-MM-DD)", value="2020-01-01")

    st.divider()
    st.subheader("매수 / 매도 기준")
    kc_ema_period = st.number_input("EMA / 중심선 기간", min_value=5, max_value=120, value=20, step=1)
    kc_atr_period = st.number_input("ATR 기간", min_value=5, max_value=120, value=20, step=1)
    kc_mult = st.slider("하단선 ATR 배수", min_value=1.0, max_value=4.0, value=3.0, step=0.5)
    touch_mode = st.selectbox("하단/중심선 터치 기준", ["장중 또는 종가(high/low/close)", "종가 기준만(close)"])
    sell_mode = st.selectbox(
        "매도 기준",
        ["KC중심선터치후첫음봉", "KC중심선터치후첫음봉(수익구간만)"],
    )
    fee_tax_pct = st.number_input("왕복 거래비용 (%)", min_value=0.0, max_value=2.0, value=0.20, step=0.05)


# ---------------------------------------------------------
# 2. 데이터 로드 및 Keltner Channel 계산 (캐시 적용)
# ---------------------------------------------------------
@st.cache_data(ttl=3600)
def load_and_calc(tk: str, s_date: str, ema_p: int, atr_p: int, mult: float) -> pd.DataFrame:
    df = fdr.DataReader(tk, s_date)
    if df is None or df.empty:
        return pd.DataFrame()

    d = df.copy().rename(
        columns={
            "Open": "open", "High": "high", "Low": "low",
            "Close": "close", "Volume": "volume",
            "시가": "open", "고가": "high", "저가": "low",
            "종가": "close", "거래량": "volume",
        }
    )
    d.index = pd.to_datetime(d.index)
    d = d[["open", "high", "low", "close", "volume"]].dropna().sort_index()

    prev_close = d["close"].shift(1)
    tr = pd.concat(
        [
            d["high"] - d["low"],
            (d["high"] - prev_close).abs(),
            (d["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(atr_p).mean()

    d["kc_mid"] = d["close"].ewm(span=ema_p, adjust=False).mean()
    d["kc_lower"] = d["kc_mid"] - mult * atr
    return d


# ---------------------------------------------------------
# 3. 백테스트 실행
# ---------------------------------------------------------
def run_backtest(data: pd.DataFrame):
    d = data.dropna(subset=["open", "high", "low", "close", "kc_mid", "kc_lower"]).copy()
    in_pos = False
    touched_mid = False
    entry_date = None
    entry_price = 0.0
    hold_bars = 0
    trades = []

    use_close_only = touch_mode.startswith("종가 기준만")
    profit_only = sell_mode.endswith("(수익구간만)")

    for dt, row in d.iterrows():
        o = float(row["open"])
        h = float(row["high"])
        l = float(row["low"])
        c = float(row["close"])
        mid = float(row["kc_mid"])
        low_band = float(row["kc_lower"])

        is_red = c < o
        buy_hit = (c <= low_band) if use_close_only else ((l <= low_band) or (c <= low_band))
        mid_hit = (c >= mid) if use_close_only else ((h >= mid) or (c >= mid))

        if not in_pos:
            if buy_hit:
                in_pos = True
                touched_mid = False
                entry_date = dt
                entry_price = c
                hold_bars = 1
        else:
            hold_bars += 1
            if mid_hit:
                touched_mid = True

            cur_ret = (c / entry_price - 1.0) * 100.0
            profit_ok = (not profit_only) or (cur_ret > 0)

            if touched_mid and is_red and profit_ok:
                net_ret = cur_ret - fee_tax_pct
                trades.append(
                    {
                        "진입일": entry_date.strftime("%Y-%m-%d"),
                        "진입가": round(entry_price, 0),
                        "청산일": dt.strftime("%Y-%m-%d"),
                        "청산가": round(c, 0),
                        "보유일": hold_bars,
                        "청산사유": "KC중심선터치후첫음봉",
                        "총수익률(%)": round(cur_ret, 2),
                        "순수익률(%)": round(net_ret, 2),
                    }
                )
                in_pos = False
                touched_mid = False
                entry_date = None
                entry_price = 0.0
                hold_bars = 0

    trades_df = pd.DataFrame(trades)
    if trades_df.empty:
        return {
            "종목코드": ticker,
            "거래횟수": 0,
            "승률(%)": 0.0,
            "누적수익률(%)": 0.0,
            "최대낙폭MDD(%)": 0.0,
        }, trades_df

    eq = (1.0 + trades_df["순수익률(%)"] / 100.0).cumprod()
    dd = (eq / eq.cummax() - 1.0) * 100.0
    summary = {
        "종목코드": ticker,
        "거래횟수": int(len(trades_df)),
        "승률(%)": round(float((trades_df["순수익률(%)"] > 0).mean() * 100.0), 2),
        "누적수익률(%)": round(float((eq.iloc[-1] - 1.0) * 100.0), 2),
        "최대낙폭MDD(%)": round(float(dd.min()), 2),
    }
    return summary, trades_df


# ---------------------------------------------------------
# 4. 화면 출력 (기준 요약 → 성과 요약 → 차트 → 거래 상세 내역)
# ---------------------------------------------------------
raw_df = load_and_calc(ticker, start_date, int(kc_ema_period), int(kc_atr_period), float(kc_mult))

if raw_df.empty:
    st.error("종목 데이터를 불러오지 못했습니다. 종목코드나 시작일을 확인해 주세요.")
    st.stop()

st.subheader("📋 매수/매도 기준 요약")
rule_df = pd.DataFrame(
    [
        {"구분": "종목 / 기간", "기준 설명": f"{ticker} / {start_date} ~ 최근 일봉"},
        {"구분": "매수 기준", "기준 설명": f"Keltner Channel ({kc_ema_period}, {kc_mult}, ATR {kc_atr_period}) 하단선 터치 시 당일 종가 매수"},
        {"구분": "매도 기준", "기준 설명": f"{sell_mode} (중심선 EMA {kc_ema_period} 터치 후 첫 음봉 종가 청산)"},
        {"구분": "터치 / 비용", "기준 설명": f"{touch_mode} · 왕복 거래비용 {fee_tax_pct:.2f}% 반영"},
    ]
)
st.table(rule_df)

summary, trades_df = run_backtest(raw_df)

st.subheader("📊 성과 요약")
m1, m2, m3, m4 = st.columns(4)
m1.metric("거래횟수", f"{summary['거래횟수']}건")
m2.metric("승률", f"{summary['승률(%)']:.2f}%")
m3.metric("누적수익률", f"{summary['누적수익률(%)']:+.2f}%")
m4.metric("최대낙폭 (MDD)", f"{summary['최대낙폭MDD(%)']:.2f}%")

if trades_df.empty:
    st.info("선택한 조건으로 발생한 거래가 없습니다. 배수나 기간을 조절해 보세요.")
    st.stop()

eq = (1.0 + trades_df["순수익률(%)"] / 100.0).cumprod()
cum_pct = (eq - 1.0) * 100.0
dd_pct = (eq / eq.cummax() - 1.0) * 100.0
x_labels = [f"#{i+1} ({d})" for i, d in enumerate(trades_df["청산일"])]

st.subheader("📉 누적수익률 및 최대낙폭(MDD) 추이")
fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    vertical_spacing=0.08,
    row_heights=[0.65, 0.35],
    subplot_titles=("누적수익률 (%)", "낙폭 / MDD (%)"),
)
fig.add_trace(
    go.Scatter(x=x_labels, y=cum_pct, mode="lines+markers", name="누적수익률(%)"),
    row=1,
    col=1,
)
fig.add_trace(
    go.Scatter(
        x=x_labels,
        y=dd_pct,
        mode="lines+markers",
        fill="tozeroy",
        name="낙폭(%)",
    ),
    row=2,
    col=1,
)
fig.update_layout(height=520, hovermode="x unified", showlegend=False)
st.plotly_chart(fig, use_container_width=True)

st.subheader("🧾 거래 상세 내역")
st.dataframe(trades_df, use_container_width=True, hide_index=True)