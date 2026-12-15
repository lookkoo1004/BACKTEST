import FinanceDataReader as fdr
import pandas as pd
import streamlit as st

st.set_page_config(page_title="첫 테스트 앱", layout="wide")
st.title("Keltner Channel 첫 백테스트 웹 앱")

ticker = st.text_input("종목코드", value="000660")
start_date = st.text_input("시작일", value="2020-01-01")
ema_len = st.number_input("EMA 기간", value=20, min_value=5, max_value=100)
atr_len = st.number_input("ATR 기간", value=20, min_value=5, max_value=100)
mult = st.number_input("하단선 배수", value=2.5, min_value=0.5, max_value=5.0, step=0.1)

df = fdr.DataReader(ticker, start_date)

if df is not None and not df.empty:
    d = df.rename(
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
    )[["open", "high", "low", "close"]].dropna()

    prev_c = d["close"].shift(1)
    tr = pd.concat(
        [d["high"] - d["low"], (d["high"] - prev_c).abs(), (d["low"] - prev_c).abs()],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(int(atr_len)).mean()

    d["kc_mid"] = d["close"].ewm(span=int(ema_len), adjust=False).mean()
    d["kc_lower"] = d["kc_mid"] - float(mult) * atr
    d["하단선_아래_매수신호"] = d["close"] < d["kc_lower"]

    st.success(f"불러오기 성공! 총 {len(d)}거래일 / 신호 발생 {int(d['하단선_아래_매수신호'].sum())}일")
    st.line_chart(d[["close", "kc_mid", "kc_lower"]].tail(180))
    st.dataframe(d.tail(20), use_container_width=True)
else:
    st.error("데이터를 불러오지 못했습니다. 종목코드를 확인해 주세요.")
