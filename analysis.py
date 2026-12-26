"""전 종목 거래 분석 화면. app.py에서 analysis.render(...)로 호출."""
from datetime import timedelta

import numpy as np
import pandas as pd
import streamlit as st


def _summary(df: pd.DataFrame, key: str) -> pd.DataFrame:
    rows = []
    for name, g in df.groupby(key):
        pnl = g["손익금(원)"]
        loss = -pnl[pnl < 0].sum()
        rows.append({
            key: name,
            "거래": len(g),
            "승률(%)": round((pnl > 0).mean() * 100, 1),
            "평균손익률(%)": round(g["손익률(%)"].mean(), 2),
            "총손익(원)": f"{pnl.sum():+,.0f}",
            # 번 돈 ÷ 잃은 돈. 1보다 작으면 손해
            "손익비율": round(pnl[pnl > 0].sum() / loss, 2) if loss > 0 else np.nan,
        })
    return pd.DataFrame(rows)


def _market_state(entry: pd.Series, load_price, end_str: str) -> np.ndarray:
    start = (entry.min() - timedelta(days=250)).strftime("%Y-%m-%d")
    px = load_price("^KS11", start, end_str)
    if px is None or px.empty:
        return np.full(len(entry), "확인불가")
    c = px["close"].astype(float)
    c.index = pd.to_datetime(c.index).tz_localize(None).normalize()
    c = c[~c.index.duplicated(keep="last")].sort_index()
    m20, m60, m120 = (c.rolling(n).mean() for n in (20, 60, 120))
    state = pd.Series("보합", index=c.index)
    state[(m20 > m60) & (m60 > m120)] = "상승"
    state[(m20 < m60) & (m60 < m120)] = "하락"
    return state.reindex(entry, method="ffill").fillna("확인불가").to_numpy()


def render(trades: pd.DataFrame | None, load_price, end_str: str) -> None:
    with st.expander("전 종목 거래 분석", expanded=False):
        if trades is None or trades.empty:
            st.info("'선택 종목 비교 실행'을 누르면 분석이 표시됩니다.")
            return

        df = trades.copy()
        df["손익금(원)"] = df["투자금액(원)"] * df["손익률(%)"] / 100
        entry = pd.to_datetime(df["진입일"])
        df["시장상황"] = _market_state(entry, load_price, end_str)
        df["연도"] = entry.dt.year.astype(str)
        df["구간"] = np.where(entry.dt.year <= 2023, "2023년까지", "2024년부터")

        done = df[df["청산사유"] != "보유중"]
        st.caption(f"청산 {len(done):,}건 · 보유중 {len(df) - len(done):,}건(통계에서 제외). "
                   "조건을 바꾸면 비교 실행을 다시 눌러야 반영됩니다.")

        # 동시 보유: 진입일마다 열려 있는 거래를 합산
        end = pd.to_datetime(df["청산일"], errors="coerce").fillna(pd.Timestamp(end_str))
        peak_n, peak_amt, peak_day = 0, 0.0, None
        for d in entry.unique():
            open_now = (entry <= d) & (end >= d)
            amt = df.loc[open_now, "투자금액(원)"].sum()
            peak_n = max(peak_n, int(open_now.sum()))
            if amt > peak_amt:
                peak_amt, peak_day = amt, pd.Timestamp(d)

        c1, c2, c3 = st.columns(3)
        c1.metric("총손익", f"{done['손익금(원)'].sum():+,.0f}원")
        c2.metric("최대 동시 보유", f"{peak_n}건")
        c3.metric("최대 필요자금(상한)", f"{peak_amt:,.0f}원")
        if peak_day is not None:
            st.caption(f"자금이 가장 많이 필요했던 때: {peak_day:%Y-%m-%d}. "
                       "추가 매수까지 처음부터 산 것으로 계산해 실제보다 크게 나올 수 있습니다.")

        if done.empty:
            return

        for title, key in [("차수별", "차수"), ("진입일의 코스피 상황별", "시장상황"),
                           ("기간 나눠 보기", "구간"), ("연도별", "연도"), ("청산사유별", "청산사유")]:
            st.markdown(f"**{title}**")
            st.dataframe(_summary(done, key), use_container_width=True, hide_index=True)

        cols = ["종목명", "진입일", "청산일", "차수", "시장상황", "청산사유", "손익률(%)", "손익금(원)"]
        st.markdown("**손실이 큰 거래 20건**")
        worst = done[done["손익금(원)"] < 0].nsmallest(20, "손익금(원)")
        st.dataframe(worst[cols], use_container_width=True, hide_index=True)

        st.download_button("전체 거래 CSV 다운로드", df.to_csv(index=False).encode("utf-8-sig"),
                           file_name="lk_all_trades.csv", mime="text/csv", key="all_trades_csv")
