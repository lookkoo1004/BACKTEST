# backend.py (이평선/RSI/TD 지원 + 200일선 필터 + 10봉째 만기청산 충돌 방지 + 복리 폭발 방지 + 매도가 스케일 방어 반영)
from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
import re
from typing import Any

import numpy as np
import pandas as pd
import requests
import yfinance as yf

DEFAULT_BUY_AMT_KRW = 10_000_000.0
LEADER_MIN_TURNOVER_KRW = 100_000_000_000.0
LEADER_MIN_CHG_PCT = 5.0

STRATEGIES_FILE = "lk_saved_strategies.json"
ALLOC_STRATEGIES_FILE = "lk_alloc_saved_strategies.json"

INDEX_UNIVERSE: list[dict[str,ㅁ str]] = [
    {"key": "KOSPI", "label": "코스피", "group": "국내증시", "yf_ticker": "^KS11", "krx_code": "KOSPI", "unit": "pt"},
    {"key": "KOSDAQ", "label": "코스닥", "group": "국내증시", "yf_ticker": "^KQ11", "krx_code": "KOSDAQ", "unit": "pt"},
    {"key": "SP500", "label": "S&P 500", "group": "해외증시", "yf_ticker": "^GSPC", "krx_code": "", "unit": "pt"},
    {"key": "NASDAQ", "label": "나스닥", "group": "해외증시", "yf_ticker": "^IXIC", "krx_code": "", "unit": "pt"},
    {"key": "USDKRW", "label": "환율(원/달러)", "group": "거시·원자재", "yf_ticker": "USDKRW=X", "krx_code": "", "unit": "원"},
    {"key": "CRUDE", "label": "원유(WTI)", "group": "거시·원자재", "yf_ticker": "CL=F", "krx_code": "", "unit": "$"},
    {"key": "GOLD", "label": "금(Gold)", "group": "거시·원자재", "yf_ticker": "GC=F", "krx_code": "", "unit": "$"},
    {"key": "BTC", "label": "비트코인", "group": "암호화폐", "yf_ticker": "BTC-USD", "krx_code": "", "unit": "$"},
]

ALLOC_ETF_CATALOG: dict[str, list[tuple[str, str]]] = {
    "주식": [
        ("SPY", "SPY · S&P 500 ETF"),
        ("QQQ", "QQQ · Nasdaq 100 ETF"),
        ("IWM", "IWM · Russell 2000 ETF"),
        ("EFA", "EFA · Developed ex-US ETF"),
        ("EEM", "EEM · Emerging Markets ETF"),
        ("069500", "069500 · KODEX 200"),
    ],
    "채권": [
        ("IEF", "IEF · 7-10Y Treasury ETF"),
        ("TLT", "TLT · 20Y+ Treasury ETF"),
        ("SHY", "SHY · 1-3Y Treasury ETF"),
        ("BND", "BND · Total Bond ETF"),
        ("LQD", "LQD · Investment Grade Corp ETF"),
    ],
    "대체자산": [
        ("GLD", "GLD · Gold ETF"),
        ("SLV", "SLV · Silver ETF"),
        ("USO", "USO · Crude Oil ETF"),
        ("VNQ", "VNQ · Real Estate ETF"),
        ("DBC", "DBC · Commodities ETF"),
        ("BTC-USD", "BTC-USD · Bitcoin"),
    ],
}

ALLOC_ETF_INFO: dict[str, tuple[str, str]] = {
    ticker: (label, cat)
    for cat, items in ALLOC_ETF_CATALOG.items()
    for ticker, label in items
}

SECTOR_KEYWORDS: dict[str, list[str]] = {
    "반도체": ["반도체", "하이닉스", "삼성전자", "한미반도체", "리노공업", "이오테크닉스", "주성엔지니어링", "원익IPS", "칩", "웨이퍼", "HBM", "파운드리"],
    "2차전지": ["배터리", "에코프로", "엘앤에프", "포스코퓨처엠", "LG에너지솔루션", "삼성SDI", "SK이노베이션", "양극재", "음극재", "전해액", "리튬"],
    "AI·소프트웨어": ["AI", "인공지능", "소프트웨어", "클라우드", "네이버", "카카오", "엔씨", "크래프톤", "플랫폼", "데이터센터", "보안"],
    "방산·우주": ["한화에어로스페이스", "현대로템", "LIG넥스원", "한국항공우주", "방산", "항공", "우주", "위성", "미사일"],
    "조선·해운": ["HD한국조선해양", "HD현대중공업", "한화오션", "삼성중공업", "조선", "선박", "해운", "HMM", "LNG선"],
    "자동차·모빌리티": ["현대차", "기아", "현대모비스", "자동차", "자율주행", "모빌리티", "부품", "전장"],
    "바이오·헬스케어": ["삼성바이오로직스", "셀트리온", "알테오젠", "바이오", "제약", "신약", "헬스케어", "의료기기"],
    "금융·지주": ["KB금융", "신한지주", "하나금융지주", "우리금융지주", "메리츠금융지주", "증권", "보험", "은행", "지주"],
    "에너지·전력": ["한국전력", "두산에너빌리티", "효성중공업", "LS ELECTRIC", "전력", "원전", "태양광", "풍력", "변압기"],
}


def _default_strategies() -> dict[str, dict[str, Any]]:
    return {
        "KC20_하단_기본": {
            "bt_buy1_rules": [
                {
                    "entry_type": "지표",
                    "indicator": "켈트너채널",
                    "kc_ema": 20,
                    "kc_atr": 20,
                    "kc_mult": 2.5,
                    "line_choice": "하단선",
                    "action_type": "터치",
                    "timing": "종가",
                    "ma200_filter": False,
                    "op": "AND",
                }
            ],
            "bt_buy2_rules": [],
            "bt_buy3_rules": [],
            "bt_sell1_rules": [{"mode": "익절 목표", "ratio_pct": 100.0, "tp_pct": 5.2}],
            "bt_sell2_rules": [],
            "bt_sell3_rules": [],
            "bt_buy1_amt": DEFAULT_BUY_AMT_KRW,
            "bt_buy1_choice": "켈트너채널",
            "bt_buy2_choice": "선택 안 함",
            "bt_buy2_mode": "지표 조건으로 매수",
            "bt_buy2_amt": DEFAULT_BUY_AMT_KRW,
            "bt_buy2_drop": 5.0,
            "bt_buy2_drop_timing": "종가",
            "bt_buy3_choice": "선택 안 함",
            "bt_buy3_mode": "지표 조건으로 매수",
            "bt_buy3_amt": DEFAULT_BUY_AMT_KRW,
            "bt_buy3_drop": 10.0,
            "bt_buy3_drop_timing": "종가",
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
            "bt_fee_pct": 0.20,
        }
    }


def load_strategies_from_disk() -> dict[str, dict[str, Any]]:
    if not os.path.exists(STRATEGIES_FILE):
        return _default_strategies()
    try:
        with open(STRATEGIES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data:
            return data
    except Exception:
        pass
    return _default_strategies()


def save_strategies_to_disk(data: dict[str, dict[str, Any]]) -> None:
    try:
        with open(STRATEGIES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _default_alloc_strategies() -> dict[str, dict[str, Any]]:
    return {
        "60/40 균형형(SPY/IEF)": {
            "start_ym": "2020-01",
            "end_ym": datetime.today().strftime("%Y-%m"),
            "rebal_freq": "월별",
            "rebal_day": 1,
            "fee_pct": 0.10,
            "alloc_method": "고정비중",
            "capital_krw": DEFAULT_BUY_AMT_KRW,
            "selected_etfs": ["SPY", "IEF"],
        },
        "올웨더 코어(QQQ/IEF/GLD)": {
            "start_ym": "2020-01",
            "end_ym": datetime.today().strftime("%Y-%m"),
            "rebal_freq": "분기별",
            "rebal_day": 1,
            "fee_pct": 0.10,
            "alloc_method": "동일비중",
            "capital_krw": DEFAULT_BUY_AMT_KRW,
            "selected_etfs": ["QQQ", "IEF", "GLD"],
        },
    }


def load_alloc_strategies_from_disk() -> dict[str, dict[str, Any]]:
    if not os.path.exists(ALLOC_STRATEGIES_FILE):
        return _default_alloc_strategies()
    try:
        with open(ALLOC_STRATEGIES_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data:
            return data
    except Exception:
        pass
    return _default_alloc_strategies()


def save_alloc_strategies_to_disk(data: dict[str, dict[str, Any]]) -> None:
    try:
        with open(ALLOC_STRATEGIES_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _normalize_ohlcv_df(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

    out = df.copy()
    if isinstance(out.columns, pd.MultiIndex):
        out.columns = [str(c[0]).lower() for c in out.columns]
    else:
        out.columns = [str(c).lower() for c in out.columns]

    rename_map = {
        "시가": "open",
        "고가": "high",
        "저가": "low",
        "종가": "close",
        "거래량": "volume",
        "adj close": "adj_close",
    }
    out = out.rename(columns={k: v for k, v in rename_map.items() if k in out.columns})

    for col in ["open", "high", "low", "close", "volume"]:
        if col not in out.columns:
            out[col] = 0.0 if col == "volume" else np.nan
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out = out.dropna(subset=["close"]).copy()
    out["open"] = out["open"].fillna(out["close"])
    out["high"] = out["high"].fillna(pd.concat([out["open"], out["close"]], axis=1).max(axis=1))
    out["low"] = out["low"].fillna(pd.concat([out["open"], out["close"]], axis=1).min(axis=1))
    out["volume"] = out["volume"].fillna(0.0)

    idx = pd.to_datetime(out.index, errors="coerce")
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_convert(None)
    out.index = idx.normalize()
    out = out[~out.index.isna()]
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out[["open", "high", "low", "close", "volume"]]


def _fetch_naver_stock_ohlcv(code: str, start_str: str, end_str: str) -> pd.DataFrame:
    s_dt = pd.to_datetime(start_str).strftime("%Y%m%d")
    e_dt = pd.to_datetime(end_str).strftime("%Y%m%d")
    url = (
        f"https://api.finance.naver.com/siseJson.naver"
        f"?symbol={code}&requestType=1&startTime={s_dt}&endTime={e_dt}&timeframe=day"
    )
    headers = {"User-Agent": "Mozilla/5.0"}
    resp = requests.get(url, headers=headers, timeout=10)
    resp.raise_for_status()
    raw_txt = resp.text.strip().replace("'", '"')
    raw_txt = re.sub(r",\s*\]", "]", raw_txt)
    rows = json.loads(raw_txt)
    if not isinstance(rows, list) or len(rows) < 2:
        return pd.DataFrame()
    cols = [str(c).strip() for c in rows[0]]
    df = pd.DataFrame(rows[1:], columns=cols)
    if "날짜" not in df.columns:
        return pd.DataFrame()
    df["dt"] = pd.to_datetime(df["날짜"].astype(str).str.strip(), format="%Y%m%d", errors="coerce")
    df = df.dropna(subset=["dt"]).set_index("dt")
    return _normalize_ohlcv_df(df)


def _fetch_yahoo_ohlcv(yf_symbol: str, start_str: str, end_str: str) -> pd.DataFrame:
    df = yf.download(
        tickers=yf_symbol,
        start=start_str,
        end=end_str,
        progress=False,
        auto_adjust=True,
        threads=False,
    )
    return _normalize_ohlcv_df(df)


def fetch_ohlcv(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    tk = str(ticker or "").strip()
    if not tk:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

    is_kr_code = bool(re.fullmatch(r"\d{6}", tk))
    if is_kr_code:
        try:
            df_kr = _fetch_naver_stock_ohlcv(tk, start_str, end_str)
            if not df_kr.empty:
                return df_kr
        except Exception:
            pass
        for suffix in (".KS", ".KQ"):
            try:
                df_yf = _fetch_yahoo_ohlcv(f"{tk}{suffix}", start_str, end_str)
                if not df_yf.empty:
                    return df_yf
            except Exception:
                continue
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])

    try:
        return _fetch_yahoo_ohlcv(tk, start_str, end_str)
    except Exception:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])


def fetch_kospi_kosdaq_5000b_stocks() -> list[tuple[str, str, str]]:
    core_list: list[tuple[str, str, str]] = [
        ("005930", "삼성전자", "KOSPI"),
        ("000660", "SK하이닉스", "KOSPI"),
        ("373220", "LG에너지솔루션", "KOSPI"),
        ("207940", "삼성바이오로직스", "KOSPI"),
        ("005380", "현대차", "KOSPI"),
        ("000270", "기아", "KOSPI"),
        ("068270", "셀트리온", "KOSPI"),
        ("005490", "POSCO홀딩스", "KOSPI"),
        ("055550", "신한지주", "KOSPI"),
        ("105560", "KB금융", "KOSPI"),
        ("012450", "한화에어로스페이스", "KOSPI"),
        ("042660", "한화오션", "KOSPI"),
        ("009540", "HD한국조선해양", "KOSPI"),
        ("329180", "HD현대중공업", "KOSPI"),
        ("035420", "NAVER", "KOSPI"),
        ("035720", "카카오", "KOSPI"),
        ("015760", "한국전력", "KOSPI"),
        ("034020", "두산에너빌리티", "KOSPI"),
        ("028260", "삼성물산", "KOSPI"),
        ("064350", "현대로템", "KOSPI"),
        ("247540", "에코프로비엠", "KOSDAQ"),
        ("086520", "에코프로", "KOSDAQ"),
        ("196170", "알테오젠", "KOSDAQ"),
        ("042700", "한미반도체", "KOSPI"),
        ("403870", "HPSP", "KOSDAQ"),
        ("058470", "리노공업", "KOSDAQ"),
        ("214150", "클래시스", "KOSDAQ"),
        ("277810", "레인보우로보틱스", "KOSDAQ"),
    ]

    try:
        from pykrx import stock as krx_stock  # type: ignore

        today_str = datetime.today().strftime("%Y%m%d")
        fetched: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        for mkt_name in ("KOSPI", "KOSDAQ"):
            tickers = krx_stock.get_market_ticker_list(today_str, market=mkt_name)
            if not tickers:
                prev_str = (datetime.today() - timedelta(days=5)).strftime("%Y%m%d")
                tickers = krx_stock.get_market_ticker_list(prev_str, market=mkt_name)
            for tk in (tickers or [])[:250]:
                if tk not in seen:
                    seen.add(tk)
                    nm = krx_stock.get_market_ticker_name(tk) or tk
                    fetched.append((tk, nm, mkt_name))
        if fetched:
            return fetched
    except Exception:
        pass

    return core_list


def infer_sector_name(stock_name: str) -> str:
    nm = str(stock_name or "")
    for sec, kws in SECTOR_KEYWORDS.items():
        if any(kw.lower() in nm.lower() for kw in kws):
            return sec
    return "기타"


def build_index_analysis_data(
    start_str: str,
    end_str: str,
    yf_symbol: str = "^KS11",
    index_label: str = "코스피",
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    df = fetch_ohlcv(yf_symbol, start_str, end_str)
    if df.empty and yf_symbol == "^KS11":
        df = fetch_ohlcv("069500", start_str, end_str)

    if df.empty:
        return pd.DataFrame(), pd.DataFrame(), {}

    close_s = df["close"].astype(float)
    vol_s = df["volume"].astype(float)
    chg_s = close_s.pct_change() * 100.0

    ma_periods = [20, 60, 150, 200]
    ma_cols: dict[str, pd.Series] = {}
    for p in ma_periods:
        ma_cols[f"MA{p}"] = close_s.rolling(window=p, min_periods=max(5, p // 2)).mean()

    cum_peak_s = close_s.cummax()
    dd_pct_s = ((close_s - cum_peak_s) / cum_peak_s.replace(0, np.nan)) * 100.0

    work = pd.DataFrame(
        {
            "일자": df.index.strftime("%Y-%m-%d"),
            "종가": close_s,
            "등락률(%)": chg_s.fillna(0.0),
            "MA20": ma_cols["MA20"],
            "MA60": ma_cols["MA60"],
            "MA150": ma_cols["MA150"],
            "MA200": ma_cols["MA200"],
            "전고점대비하락률(%)": dd_pct_s.fillna(0.0),
            "거래량": vol_s,
        }
    )

    latest_row = work.iloc[-1]
    prev_row = work.iloc[-2] if len(work) >= 2 else latest_row

    latest_date = str(latest_row["일자"])
    latest_close = float(latest_row["종가"])
    latest_chg = float(latest_row["등락률(%)"])

    peak_idx = close_s.idxmax()
    peak_close_val = float(close_s.loc[peak_idx])
    peak_close_date = pd.Timestamp(peak_idx).strftime("%Y-%m-%d")
    dd_from_peak_pt = latest_close - peak_close_val
    dd_from_peak_pct = ((latest_close - peak_close_val) / peak_close_val * 100.0) if peak_close_val else 0.0

    ma_details: list[dict[str, Any]] = []
    ma_summary_rows: list[dict[str, Any]] = []
    for p in ma_periods:
        col_nm = f"MA{p}"
        cur_ma = float(latest_row[col_nm]) if pd.notna(latest_row[col_nm]) else np.nan
        prev_ma = float(prev_row[col_nm]) if pd.notna(prev_row[col_nm]) else cur_ma
        diff_pt = (latest_close - cur_ma) if pd.notna(cur_ma) and cur_ma != 0 else np.nan
        diff_pct = ((latest_close - cur_ma) / cur_ma * 100.0) if pd.notna(cur_ma) and cur_ma != 0 else np.nan
        slope_dir = "▲ 상승" if (pd.notna(cur_ma) and pd.notna(prev_ma) and cur_ma >= prev_ma) else "▼ 하락"

        ma_details.append(
            {
                "label": col_nm,
                "value": cur_ma,
                "diff_pt": diff_pt,
                "diff_pct": diff_pct,
                "slope_dir": slope_dir,
            }
        )
        ma_summary_rows.append(
            {
                "이동평균": col_nm,
                "이평선값": round(cur_ma, 2) if pd.notna(cur_ma) else np.nan,
                "상승/하락": slope_dir,
                "괴리율(%)": round(float(diff_pct), 2) if pd.notna(diff_pct) else np.nan,
                "괴리폭(pt)": round(float(diff_pt), 2) if pd.notna(diff_pt) else np.nan,
            }
        )

    ma_summary_df = pd.DataFrame(ma_summary_rows)
    daily_desc_df = work.iloc[::-1].reset_index(drop=True)

    meta: dict[str, Any] = {
        "index_label": index_label,
        "latest_date": latest_date,
        "latest_close": latest_close,
        "latest_chg": latest_chg,
        "peak_close_val": peak_close_val,
        "peak_close_date": peak_close_date,
        "dd_from_peak_pct": dd_from_peak_pct,
        "dd_from_peak_pt": dd_from_peak_pt,
        "ma_details": ma_details,
    }
    return daily_desc_df, ma_summary_df, meta


def build_overview_indices_snapshot(start_str: str, end_str: str) -> list[dict[str, Any]]:
    snapshot: list[dict[str, Any]] = []
    lookback_start = (pd.to_datetime(start_str) - timedelta(days=15)).strftime("%Y-%m-%d")

    for spec in INDEX_UNIVERSE:
        df_i = fetch_ohlcv(spec["yf_ticker"], lookback_start, end_str)
        if df_i.empty or len(df_i) < 1:
            snapshot.append(
                {
                    "key": spec["key"],
                    "label": spec["label"],
                    "group": spec["group"],
                    "unit": spec["unit"],
                    "price": np.nan,
                    "chg_pct": np.nan,
                    "dd_pct": np.nan,
                    "date_str": "-",
                }
            )
            continue

        c_s = df_i["close"].astype(float)
        cur_p = float(c_s.iloc[-1])
        prev_p = float(c_s.iloc[-2]) if len(c_s) >= 2 else cur_p
        chg_p = ((cur_p - prev_p) / prev_p * 100.0) if prev_p != 0 else 0.0

        df_win = df_i.loc[pd.to_datetime(start_str):pd.to_datetime(end_str)]
        base_s = df_win["close"].astype(float) if not df_win.empty else c_s
        peak_p = float(base_s.cummax().iloc[-1]) if not base_s.empty else cur_p
        dd_p = ((cur_p - peak_p) / peak_p * 100.0) if peak_p != 0 else 0.0

        snapshot.append(
            {
                "key": spec["key"],
                "label": spec["label"],
                "group": spec["group"],
                "unit": spec["unit"],
                "price": cur_p,
                "chg_pct": chg_p,
                "dd_pct": dd_p,
                "date_str": df_i.index[-1].strftime("%m-%d"),
            }
        )

    return snapshot


def build_leading_sectors_daily(
    stock_items: list[tuple[str, str, str]],
    start_str: str,
    end_str: str,
    limit_count: int = 60,
    min_turnover_krw: float = LEADER_MIN_TURNOVER_KRW,
    min_chg_pct: float = LEADER_MIN_CHG_PCT,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    detail_rows: list[dict[str, Any]] = []

    for code, name, market in stock_items[: int(limit_count)]:
        df = fetch_ohlcv(code, start_str, end_str)
        if df.empty or len(df) < 2:
            continue

        close_s = df["close"].astype(float)
        vol_s = df["volume"].astype(float)
        chg_s = close_s.pct_change() * 100.0
        turnover_s = close_s * vol_s

        mask = (chg_s >= float(min_chg_pct)) & (turnover_s >= float(min_turnover_krw))
        hit_dates = df.index[mask]
        if len(hit_dates) == 0:
            continue

        sector_nm = infer_sector_name(name)
        for dt_idx in hit_dates:
            detail_rows.append(
                {
                    "일자": pd.Timestamp(dt_idx).strftime("%Y-%m-%d"),
                    "섹터명": sector_nm,
                    "종목명": name,
                    "종목코드": code,
                    "시장": market,
                    "등락률(%)": round(float(chg_s.loc[dt_idx]), 2),
                    "거래대금(억)": round(float(turnover_s.loc[dt_idx]) / 100_000_000.0, 1),
                    "종가": round(float(close_s.loc[dt_idx]), 0),
                }
            )

    if not detail_rows:
        return pd.DataFrame(), pd.DataFrame()

    detail_df = pd.DataFrame(detail_rows).sort_values(["일자", "거래대금(억)"], ascending=[False, False]).reset_index(drop=True)

    summary_rows: list[dict[str, Any]] = []
    for sec_nm, grp in detail_df.groupby("섹터명"):
        summary_rows.append(
            {
                "섹터명": sec_nm,
                "포착횟수": int(len(grp)),
                "포착종목수": int(grp["종목코드"].nunique()),
                "평균등락률(%)": round(float(grp["등락률(%)"].mean()), 2),
                "평균거래대금(억)": round(float(grp["거래대금(억)"].mean()), 1),
                "대표종목": str(grp.sort_values("거래대금(억)", ascending=False)["종목명"].iloc[0]),
            }
        )

    summary_df = pd.DataFrame(summary_rows).sort_values(["포착횟수", "평균거래대금(억)"], ascending=[False, False]).reset_index(drop=True)
    return summary_df, detail_df


def compute_kc(df: pd.DataFrame, ema_period: int = 20, atr_period: int = 20, mult: float = 2.5) -> pd.DataFrame:
    high = df["high"].astype(float)
    low = df["low"].astype(float)
    close = df["close"].astype(float)
    prev_close = close.shift(1)

    tr = pd.concat(
        [
            high - low,
            (high - prev_close).abs(),
            (low - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    mid = close.ewm(span=max(1, int(ema_period)), adjust=False).mean()
    atr = tr.ewm(span=max(1, int(atr_period)), adjust=False).mean()
    upper = mid + float(mult) * atr
    lower = mid - float(mult) * atr
    return pd.DataFrame({"하단선": lower, "중심선": mid, "상단선": upper}, index=df.index)


def compute_env(df: pd.DataFrame, period: int = 20, pct: float = 30.0) -> pd.DataFrame:
    close = df["close"].astype(float)
    mid = close.rolling(window=max(1, int(period)), min_periods=1).mean()
    ratio = float(pct) / 100.0
    return pd.DataFrame(
        {
            "하단선": mid * (1.0 - ratio),
            "중심선": mid,
            "상단선": mid * (1.0 + ratio),
        },
        index=df.index,
    )


def compute_cci(df: pd.DataFrame, period: int = 20) -> pd.Series:
    tp = (df["high"].astype(float) + df["low"].astype(float) + df["close"].astype(float)) / 3.0
    n = max(1, int(period))
    sma_tp = tp.rolling(window=n, min_periods=1).mean()
    mad = tp.rolling(window=n, min_periods=1).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
    denom = 0.015 * mad.replace(0, np.nan)
    return ((tp - sma_tp) / denom).fillna(0.0)


def compute_rsi(df: pd.DataFrame, period: int = 2) -> pd.Series:
    close = df["close"].astype(float)
    n = max(1, int(period))
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = (-delta.clip(upper=0.0))
    avg_gain = gain.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    avg_loss = loss.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()
    rs = avg_gain / avg_loss.replace(0.0, np.nan)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    return rsi.fillna(50.0)


def compute_ma(df: pd.DataFrame, period: int = 20, ma_type: str = "SMA") -> pd.Series:
    close = df["close"].astype(float)
    n = max(1, int(period))
    m_t = str(ma_type or "SMA").upper()
    if m_t == "EMA":
        return close.ewm(span=n, adjust=False).mean()
    return close.rolling(window=n, min_periods=n).mean()


def compute_td_setup(df: pd.DataFrame) -> pd.DataFrame:
    close = df["close"].astype(float)
    c4 = close.shift(4)
    buy_cnt = np.zeros(len(df), dtype=int)
    sell_cnt = np.zeros(len(df), dtype=int)
    b_run = 0
    s_run = 0
    c_arr = close.to_numpy()
    c4_arr = c4.to_numpy()
    for i in range(len(df)):
        if i >= 4 and np.isfinite(c4_arr[i]):
            if c_arr[i] < c4_arr[i]:
                b_run += 1
                s_run = 0
            elif c_arr[i] > c4_arr[i]:
                s_run += 1
                b_run = 0
            else:
                b_run = 0
                s_run = 0
        buy_cnt[i] = b_run
        sell_cnt[i] = s_run
    return pd.DataFrame({"td_buy_count": buy_cnt, "td_sell_count": sell_cnt}, index=df.index)


def _apply_timing_shift(raw_sig: pd.Series, raw_px: pd.Series, df: pd.DataFrame, timing: str) -> tuple[pd.Series, pd.Series]:
    sig = raw_sig.fillna(False).astype(bool)
    t_norm = str(timing or "종가").strip()
    if t_norm in ("터치 다음날 시가", "익일 시가"):
        shifted_sig = sig.shift(1, fill_value=False)
        exec_px = df["open"].astype(float)
    elif t_norm in ("터치 다음날 종가", "익일 종가"):
        shifted_sig = sig.shift(1, fill_value=False)
        exec_px = df["close"].astype(float)
    else:
        shifted_sig = sig
        exec_px = df["close"].astype(float) if raw_px is None else raw_px.astype(float)
    return shifted_sig, exec_px


def _resolve_sell_exit_price(df: pd.DataFrame, idx: int, avg_entry: float, stage_cfg: dict[str, Any], fallback_px: float) -> float:
    px_obj = stage_cfg.get("exec_price")
    cand_px = fallback_px
    if px_obj is not None:
        try:
            if isinstance(px_obj, pd.Series):
                aligned = px_obj.reindex(df.index)
                v = float(aligned.iloc[idx])
            else:
                v = float(px_obj[idx])
            if np.isfinite(v) and v > 0:
                cand_px = v
        except Exception:
            cand_px = fallback_px
    if avg_entry > 0 and (cand_px > avg_entry * 3.0 or cand_px < avg_entry * 0.2):
        return fallback_px
    return cand_px


def eval_single_rule(df: pd.DataFrame, rule: dict[str, Any]) -> tuple[pd.Series, pd.Series, str]:
    ind = rule.get("indicator", "켈트너채널")
    line_choice = rule.get("line_choice", "하단선")
    action_type = rule.get("action_type", "터치")
    timing = rule.get("timing", "종가")
    use_ma200 = bool(rule.get("ma200_filter", False))

    close = df["close"].astype(float)
    prev_close = close.shift(1)

    if ind == "이평선":
        ma_period = int(rule.get("ma_period", 5))
        ma_type = str(rule.get("ma_type", "SMA")).upper()
        ma_dir = rule.get("ma_dir", "이상")
        ma_s = compute_ma(df, ma_period, ma_type)
        prev_ma = ma_s.shift(1)
        if ma_dir == "상향돌파":
            raw_sig = (close >= ma_s) & (prev_close < prev_ma)
        elif ma_dir == "하향이탈":
            raw_sig = (close <= ma_s) & (prev_close > prev_ma)
        elif ma_dir == "이하":
            raw_sig = close <= ma_s
        else:
            raw_sig = close >= ma_s
        expr = f"{ma_type}{ma_period} {ma_dir} (종가)"
    elif ind == "RSI":
        rsi_period = int(rule.get("rsi_period", 2))
        rsi_thr = float(rule.get("rsi_threshold", 5.0))
        rsi_dir = rule.get("rsi_dir", "이하")
        rsi_s = compute_rsi(df, rsi_period)
        raw_sig = (rsi_s <= rsi_thr) if rsi_dir == "이하" else (rsi_s >= rsi_thr)
        expr = f"RSI({rsi_period}) {rsi_dir} {rsi_thr:g} (종가)"
    elif ind == "TD":
        td_df = compute_td_setup(df)
        td_side = rule.get("td_side", "매수")
        td_bar = int(rule.get("td_bar", 9))
        td_match = rule.get("td_match", "정확히")
        cnt_s = td_df["td_buy_count"] if td_side == "매수" else td_df["td_sell_count"]
        raw_sig = (cnt_s == td_bar) if td_match == "정확히" else (cnt_s >= td_bar)
        expr = f"TD({td_side} {'==' if td_match == '정확히' else '>='}{td_bar}) (종가)"
    elif ind == "엔벨로프":
        env_period = int(rule.get("env_period", 20))
        env_pct = float(rule.get("env_pct", 30.0))
        bands = compute_env(df, env_period, env_pct)
        line_s = bands[line_choice if line_choice in bands.columns else "하단선"]
        prev_line = line_s.shift(1)
        if action_type == "돌파":
            raw_sig = (close > line_s) & (prev_close <= prev_line)
        else:
            if line_choice == "하단선":
                raw_sig = (df["low"].astype(float) <= line_s) | (close <= line_s)
            elif line_choice == "상단선":
                raw_sig = (df["high"].astype(float) >= line_s) | (close >= line_s)
            else:
                raw_sig = (close - line_s).abs() / line_s.replace(0, np.nan) <= 0.005
        expr = f"ENV({env_period},{env_pct:g}%)[{line_choice}] {action_type} (종가)"
    elif ind == "켈트너채널":
        kc_ema = int(rule.get("kc_ema", 20))
        kc_atr = int(rule.get("kc_atr", 20))
        kc_mult = float(rule.get("kc_mult", 2.5))
        bands = compute_kc(df, kc_ema, kc_atr, kc_mult)
        line_s = bands[line_choice if line_choice in bands.columns else "하단선"]
        prev_line = line_s.shift(1)
        if action_type == "돌파":
            raw_sig = (close > line_s) & (prev_close <= prev_line)
        else:
            if line_choice == "하단선":
                raw_sig = (df["low"].astype(float) <= line_s) | (close <= line_s)
            elif line_choice == "상단선":
                raw_sig = (df["high"].astype(float) >= line_s) | (close >= line_s)
            else:
                raw_sig = (close - line_s).abs() / line_s.replace(0, np.nan) <= 0.005
        expr = f"KC({kc_ema},{kc_atr},{kc_mult:g})[{line_choice}] {action_type} (종가)"
    else:
        cci_period = int(rule.get("cci_period", 20))
        cci_s = compute_cci(df, cci_period)
        prev_cci = cci_s.shift(1)
        if "cci_threshold" in rule:
            thr = float(rule.get("cci_threshold", -200.0))
            c_dir = rule.get("cci_dir", "이하")
        else:
            zone_txt = str(rule.get("cci_zone", "-200 이하"))
            parts = zone_txt.split()
            thr = float(parts[0]) if parts else -200.0
            c_dir = parts[1] if len(parts) > 1 else "이하"

        if c_dir == "이상":
            raw_sig = (cci_s >= thr) & (prev_cci < thr)
            expr = f"CCI({cci_period}) >= {thr:g} (종가)"
        else:
            raw_sig = (cci_s <= thr) & (prev_cci > thr)
            expr = f"CCI({cci_period}) <= {thr:g} (종가)"

    if use_ma200:
        ma200_s = compute_ma(df, 200, "SMA")
        raw_sig = raw_sig & (close >= ma200_s)
        expr = f"{expr} [200MA↑]"

    final_sig, final_px = _apply_timing_shift(raw_sig, close, df, timing)
    return final_sig, final_px, expr


def combine_rules(df: pd.DataFrame, rules: list[dict[str, Any]]) -> tuple[pd.Series, pd.Series, str]:
    if df.empty or not rules:
        return pd.Series(False, index=df.index), df["close"].astype(float) if not df.empty else pd.Series(dtype=float), ""

    comb_sig: pd.Series | None = None
    comb_px: pd.Series = df["close"].astype(float).copy()
    expr_parts: list[str] = []

    for r in rules:
        s_i, p_i, e_i = eval_single_rule(df, r)
        op = r.get("op", "AND")
        if comb_sig is None:
            comb_sig = s_i
            comb_px = p_i
            expr_parts.append(e_i)
        else:
            if op == "OR":
                comb_sig = comb_sig | s_i
            else:
                comb_sig = comb_sig & s_i
            comb_px = pd.Series(np.where(s_i, p_i, comb_px), index=df.index).astype(float)
            expr_parts.append(f"{op} {e_i}")

    return comb_sig.fillna(False).astype(bool), comb_px, " ".join(expr_parts)


def run_backtest_multi(
    df: pd.DataFrame,
    buy_stages: list[dict[str, Any]],
    sell_stages: list[dict[str, Any]],
    tp_pct: float = 5.2,
    use_tp: bool = True,
    sl_pct: float = 10.0,
    use_sl: bool = True,
    max_hold_days: int = 10,
    use_max_hold: bool = True,
    fee_pct: float = 0.20,
) -> pd.DataFrame:
    if df.empty or not buy_stages:
        return pd.DataFrame()

    b1_cfg = buy_stages[0]
    b1_sig = b1_cfg["signal"].reindex(df.index).fillna(False).astype(bool)
    b1_px = b1_cfg["exec_price"].reindex(df.index).astype(float)
    b1_amt = float(b1_cfg["amount_krw"])

    extra_buys = buy_stages[1:]
    trades: list[dict[str, Any]] = []

    in_pos = False
    entry_idx = 0
    total_shares = 0.0
    total_invested = 0.0
    first_entry_price = 0.0
    stage_filled: set[int] = set()
    partial_sold_stages: set[int] = set()
    realized_cash = 0.0

    n_bars = len(df)
    dates = df.index
    highs = df["high"].astype(float).to_numpy()
    lows = df["low"].astype(float).to_numpy()
    closes = df["close"].astype(float).to_numpy()

    for i in range(n_bars):
        dt_now = dates[i]
        h_now, l_now, c_now = highs[i], lows[i], closes[i]

        if not in_pos:
            if bool(b1_sig.iloc[i]) and np.isfinite(c_now) and c_now > 0:
                px_in_raw = float(b1_px.iloc[i]) if pd.notna(b1_px.iloc[i]) else c_now
                px_in = px_in_raw if (np.isfinite(px_in_raw) and px_in_raw > 0) else c_now
                sh = b1_amt / px_in
                if sh > 0 and np.isfinite(sh):
                    in_pos = True
                    entry_idx = i
                    total_shares = sh
                    total_invested = b1_amt
                    first_entry_price = px_in
                    stage_filled = {0}
                    partial_sold_stages = set()
                    realized_cash = 0.0
            continue

        avg_px = total_invested / total_shares if total_shares > 0 else first_entry_price
        bought_this_bar = False

        if i > entry_idx:
            for idx_eb, eb_cfg in enumerate(extra_buys, start=1):
                if idx_eb in stage_filled:
                    continue
                eb_mode = eb_cfg.get("mode", "지표 조건으로 매수")
                eb_amt = float(eb_cfg.get("amount_krw", DEFAULT_BUY_AMT_KRW))
                triggered_eb = False
                px_eb = c_now

                if eb_mode == "1차 평단가 대비 하락률(%)":
                    drop_p = float(eb_cfg.get("drop_pct", 5.0))
                    ref_mode = eb_cfg.get("ref_price", "first_entry_px")
                    ref_px = avg_px if (ref_mode == "avg_px" and total_shares > 0) else first_entry_price
                    target_drop_px = ref_px * (1.0 - drop_p / 100.0)
                    trigger_on = eb_cfg.get("trigger_on", "close")
                    exec_mode = eb_cfg.get("exec_price_mode", "close")

                    cond_hit = (c_now <= target_drop_px) if trigger_on == "close" else (l_now <= target_drop_px)
                    if np.isfinite(c_now) and c_now > 0 and cond_hit:
                        triggered_eb = True
                        px_eb = c_now if exec_mode == "close" else min(c_now, target_drop_px)
                else:
                    eb_sig_obj = eb_cfg.get("signal")
                    if eb_sig_obj is not None:
                        eb_sig_s = pd.Series(eb_sig_obj).reindex(df.index).fillna(False).astype(bool)
                        if bool(eb_sig_s.iloc[i]):
                            triggered_eb = True
                            px_eb = _resolve_sell_exit_price(df, i, avg_px, eb_cfg, c_now)

                if triggered_eb and np.isfinite(px_eb) and px_eb > 0 and total_shares > 0:
                    add_sh = eb_amt / px_eb
                    total_shares += add_sh
                    total_invested += eb_amt
                    avg_px = total_invested / total_shares
                    stage_filled.add(idx_eb)
                    bought_this_bar = True

        hold_days = max(1, i - entry_idx)
        exit_reason = ""
        exit_px = c_now

        if i > entry_idx and not bought_this_bar:
            if use_max_hold and hold_days >= int(max_hold_days):
                exit_reason = "만기청산"
                exit_px = c_now
            else:
                for idx_s, s_cfg in enumerate(sell_stages):
                    if idx_s in partial_sold_stages or total_shares <= 0:
                        continue
                    s_mode = s_cfg.get("mode", "익절 목표")
                    s_ratio = min(100.0, max(0.0, float(s_cfg.get("ratio_pct", 0.0))))
                    if s_ratio <= 0:
                        continue

                    sell_hit = False
                    s_px = c_now
                    if s_mode == "익절 목표":
                        s_tp = float(s_cfg.get("tp_pct", tp_pct))
                        tgt_px = avg_px * (1.0 + s_tp / 100.0)
                        if h_now >= tgt_px:
                            sell_hit = True
                            s_px = tgt_px
                    else:
                        s_sig_obj = s_cfg.get("signal")
                        if s_sig_obj is not None:
                            s_sig_s = pd.Series(s_sig_obj).reindex(df.index).fillna(False).astype(bool)
                            if bool(s_sig_s.iloc[i]):
                                sell_hit = True
                                s_px = _resolve_sell_exit_price(df, i, avg_px, s_cfg, c_now)

                    if sell_hit and np.isfinite(s_px) and s_px > 0:
                        if s_ratio >= 99.99:
                            realized_cash += total_shares * s_px
                            total_shares = 0.0
                            exit_reason = "지표매도" if s_mode != "익절 목표" else "익절"
                            exit_px = s_px
                            break
                        sell_sh = total_shares * (s_ratio / 100.0)
                        if sell_sh > 0:
                            realized_cash += sell_sh * s_px
                            total_shares = max(0.0, total_shares - sell_sh)
                            partial_sold_stages.add(idx_s)

                if not exit_reason:
                    if total_shares <= 1e-9:
                        exit_reason = "익절"
                        exit_px = avg_px
                    elif use_tp:
                        tp_target_px = avg_px * (1.0 + float(tp_pct) / 100.0)
                        if h_now >= tp_target_px:
                            exit_reason = "익절"
                            exit_px = tp_target_px
                    if not exit_reason and bool(use_sl) and float(sl_pct) > 0:
                        sl_target_px = avg_px * (1.0 - float(sl_pct) / 100.0)
                        if l_now <= sl_target_px:
                            exit_reason = "손절"
                            exit_px = sl_target_px

        if exit_reason and total_invested > 0 and np.isfinite(exit_px) and exit_px > 0:
            total_proceeds = realized_cash + (total_shares * exit_px)
            gross_pnl_pct = ((total_proceeds - total_invested) / total_invested * 100.0)
            net_pnl_pct = float(np.clip(gross_pnl_pct - float(fee_pct), -99.99, 9999.0))
            verdict = "익절" if net_pnl_pct > 0 else ("손절" if exit_reason == "손절" or net_pnl_pct < 0 else "보합")

            trades.append(
                {
                    "진입일": dates[entry_idx].strftime("%Y-%m-%d"),
                    "청산일": dt_now.strftime("%Y-%m-%d"),
                    "차수": f"{len(stage_filled)}차",
                    "비중(%)": 100.0,
                    "투자금액(원)": round(total_invested, 0),
                    "평균진입가": round(avg_px, 2),
                    "청산가": round(exit_px, 2),
                    "보유기간(일)": hold_days,
                    "청산사유": exit_reason,
                    "판정": verdict,
                    "손익률(%)": round(net_pnl_pct, 2),
                }
            )
            in_pos = False
            total_shares = 0.0
            total_invested = 0.0
            realized_cash = 0.0

    return pd.DataFrame(trades)


def calc_trade_metrics(trades_df: pd.DataFrame) -> dict[str, float]:
    if trades_df is None or trades_df.empty:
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

    pnl_all = pd.to_numeric(trades_df["손익률(%)"], errors="coerce").dropna()
    pnl_all = pnl_all[np.isfinite(pnl_all)]
    total_trades = len(pnl_all)
    if total_trades == 0:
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

    tp_count = int((trades_df["청산사유"] == "익절").sum()) if "청산사유" in trades_df.columns else int((pnl_all > 0).sum())
    sl_count = int((trades_df["청산사유"] == "손절").sum()) if "청산사유" in trades_df.columns else int((pnl_all < 0).sum())
    wins = pnl_all[pnl_all > 0]
    losses = pnl_all[pnl_all < 0]

    win_rate = float((len(wins) / total_trades) * 100.0) if total_trades > 0 else 0.0

    pnl_safe = pnl_all.clip(lower=-99.0, upper=900.0)
    factors = np.clip(1.0 + pnl_safe.to_numpy(dtype=float) / 100.0, 0.01, 10.0)
    eq_arr = np.cumprod(factors)
    eq_arr = np.where(np.isfinite(eq_arr), eq_arr, 1.0)
    eq = pd.Series(eq_arr)

    cum_ret_raw = float((eq.iloc[-1] - 1.0) * 100.0) if not eq.empty else 0.0
    cum_ret = float(np.clip(cum_ret_raw, -99.99, 999999.0)) if np.isfinite(cum_ret_raw) else 0.0

    peak = eq.cummax().replace(0, np.nan)
    dd = (eq - peak) / peak * 100.0
    dd_clean = dd[np.isfinite(dd)]
    mdd = float(np.clip(dd_clean.min(), -100.0, 0.0)) if not dd_clean.empty else 0.0

    avg_hold = float(pd.to_numeric(trades_df["보유기간(일)"], errors="coerce").mean()) if "보유기간(일)" in trades_df.columns else 0.0
    avg_win = float(wins.mean()) if not wins.empty else 0.0
    avg_loss_abs = float(abs(losses.mean())) if not losses.empty else 0.0
    payoff_ratio = (avg_win / avg_loss_abs) if avg_loss_abs > 0 else (99.99 if avg_win > 0 else 0.0)

    return {
        "total_trades": total_trades,
        "tp_count": tp_count,
        "sl_count": sl_count,
        "win_rate": round(win_rate, 2),
        "cum_ret": round(cum_ret, 2),
        "avg_hold": round(avg_hold, 1),
        "mdd": round(mdd, 2),
        "payoff_ratio": round(payoff_ratio, 2),
    }


def month_range_bounds(start_ym: str, end_ym: str) -> tuple[datetime, datetime]:
    s_yr, s_mo = [int(x) for x in str(start_ym).split("-")[:2]]
    e_yr, e_mo = [int(x) for x in str(end_ym).split("-")[:2]]
    s_dt = datetime(s_yr, s_mo, 1)
    if e_mo == 12:
        e_dt = datetime(e_yr, 12, 31)
    else:
        e_dt = datetime(e_yr, e_mo + 1, 1) - timedelta(days=1)
    if e_dt < s_dt:
        e_dt = s_dt
    return s_dt, e_dt


def slice_series_by_horizon(series: pd.Series, horizon: str) -> pd.Series:
    if series is None or series.empty or horizon == "MAX":
        return series if series is not None else pd.Series(dtype=float)
    end_ts = series.index.max()
    days_map = {"1Y": 365, "5Y": 365 * 5, "10Y": 365 * 10}
    days = days_map.get(horizon)
    if not days:
        return series
    cutoff = end_ts - timedelta(days=days)
    sliced = series.loc[series.index >= cutoff]
    return sliced if not sliced.empty else series


def simulate_asset_allocation(
    price_map: dict[str, pd.Series],
    target_weights: dict[str, float],
    initial_capital_krw: float,
    rebal_freq: str = "월별",
    rebal_day: int = 1,
    fee_pct: float = 0.10,
) -> dict[str, Any] | None:
    if not price_map or not target_weights:
        return None

    aligned = pd.DataFrame(price_map).sort_index().ffill().dropna(how="all")
    if aligned.empty or len(aligned) < 2:
        return None

    tickers = [t for t in target_weights.keys() if t in aligned.columns and target_weights[t] > 0]
    if not tickers:
        return None

    aligned = aligned[tickers].dropna(how="any")
    if aligned.empty or len(aligned) < 2:
        return None

    w_arr = np.array([float(target_weights[t]) for t in tickers], dtype=float)
    w_sum = float(w_arr.sum())
    if w_sum <= 0:
        w_arr = np.ones(len(tickers), dtype=float) / len(tickers)
    else:
        w_arr = w_arr / w_sum

    fee_rate = float(fee_pct) / 100.0
    port_vals: list[float] = []
    rebal_count = 0

    cap = float(initial_capital_krw) * (1.0 - fee_rate)
    first_px = aligned.iloc[0].to_numpy(dtype=float)
    shares = (cap * w_arr) / np.where(first_px > 0, first_px, 1.0)
    port_vals.append(float(np.sum(shares * first_px)))

    prev_dt = aligned.index[0]
    for i in range(1, len(aligned)):
        dt_now = aligned.index[i]
        px_now = aligned.iloc[i].to_numpy(dtype=float)
        cur_val = float(np.sum(shares * px_now))

        should_rebal = False
        if rebal_freq == "월별":
            if (dt_now.year, dt_now.month) != (prev_dt.year, prev_dt.month) and dt_now.day >= int(rebal_day):
                should_rebal = True
        elif rebal_freq == "분기별":
            q_now = (dt_now.month - 1) // 3
            q_prev = (prev_dt.month - 1) // 3
            if (dt_now.year, q_now) != (prev_dt.year, q_prev) and dt_now.day >= int(rebal_day):
                should_rebal = True
        elif rebal_freq == "연별":
            if dt_now.year != prev_dt.year and (dt_now.month > 1 or dt_now.day >= int(rebal_day)):
                should_rebal = True

        if should_rebal and cur_val > 0:
            cur_w = (shares * px_now) / cur_val
            turnover = float(np.sum(np.abs(cur_w - w_arr))) / 2.0
            cost = cur_val * turnover * fee_rate
            net_val = max(0.0, cur_val - cost)
            shares = (net_val * w_arr) / np.where(px_now > 0, px_now, 1.0)
            cur_val = net_val
            rebal_count += 1

        port_vals.append(cur_val)
        prev_dt = dt_now

    val_s = pd.Series(port_vals, index=aligned.index, dtype=float)
    final_val = float(val_s.iloc[-1])
    init_val = float(initial_capital_krw)

    total_ret_pct = ((final_val - init_val) / init_val * 100.0) if init_val > 0 else 0.0
    total_log_ret_pct = float(np.log(final_val / init_val) * 100.0) if init_val > 0 and final_val > 0 else 0.0
    log_cum_ret_series = pd.Series(np.log(val_s / init_val) * 100.0, index=val_s.index)

    n_years = max((val_s.index[-1] - val_s.index[0]).days / 365.25, 1 / 12.0)
    cagr_pct = float(((final_val / init_val) ** (1.0 / n_years) - 1.0) * 100.0) if init_val > 0 and final_val > 0 else 0.0

    daily_ret = val_s.pct_change().dropna()
    vol_ann_pct = float(daily_ret.std() * np.sqrt(252.0) * 100.0) if not daily_ret.empty else 0.0
    sharpe_val = float((cagr_pct / 100.0) / (vol_ann_pct / 100.0)) if vol_ann_pct > 0 else 0.0

    peak_s = val_s.cummax()
    dd_pct_series = ((val_s - peak_s) / peak_s.replace(0, np.nan)) * 100.0
    mdd_val = float(dd_pct_series.min()) if not dd_pct_series.empty else 0.0

    monthly_val = val_s.resample("ME").last().dropna()
    monthly_ret_series = (monthly_val.pct_change().dropna() * 100.0)
    win_months_pct = float((monthly_ret_series > 0).mean() * 100.0) if not monthly_ret_series.empty else 0.0

    yearly_val = val_s.resample("YE").last().dropna()
    yearly_rows: list[dict[str, Any]] = []
    prev_y_val = init_val
    for dt_y, v_y in yearly_val.items():
        y_ret = ((float(v_y) - prev_y_val) / prev_y_val * 100.0) if prev_y_val > 0 else 0.0
        yearly_rows.append({"연도": str(dt_y.year), "연간수익률(%)": round(y_ret, 2), "연말평가금(원)": round(float(v_y), 0)})
        prev_y_val = float(v_y)
    yearly_df = pd.DataFrame(yearly_rows)

    m_mat_records: dict[int, dict[str, Any]] = {}
    for dt_m, r_m in monthly_ret_series.items():
        yr_i = int(dt_m.year)
        mo_s = f"{int(dt_m.month):02d}월"
        if yr_i not in m_mat_records:
            m_mat_records[yr_i] = {"연도": str(yr_i)}
        m_mat_records[yr_i][mo_s] = round(float(r_m), 2)
    mo_cols = [f"{m_i:02d}월" for m_i in range(1, 13)]
    monthly_matrix_df = (
        pd.DataFrame([m_mat_records[k] for k in sorted(m_mat_records.keys())]).reindex(columns=["연도"] + mo_cols)
        if m_mat_records
        else pd.DataFrame()
    )

    dd_table_df = pd.DataFrame(
        [
            {
                "구간": "전체 기간 최대낙폭(MDD)",
                "최대하락률(%)": round(mdd_val, 2),
                "저점일": dd_pct_series.idxmin().strftime("%Y-%m-%d") if not dd_pct_series.empty else "-",
            }
        ]
    )

    return {
        "final_val": final_val,
        "total_ret_pct": total_ret_pct,
        "total_log_ret_pct": total_log_ret_pct,
        "cagr_pct": cagr_pct,
        "vol_ann_pct": vol_ann_pct,
        "sharpe_val": sharpe_val,
        "mdd_val": mdd_val,
        "win_months_pct": win_months_pct,
        "rebal_count": rebal_count,
        "log_cum_ret_series": log_cum_ret_series,
        "monthly_ret_series": monthly_ret_series,
        "dd_pct_series": dd_pct_series,
        "yearly_df": yearly_df,
        "monthly_matrix_df": monthly_matrix_df,
        "dd_table_df": dd_table_df,
    }
