from datetime import date, timedelta
import pandas as pd


def build_universe(listing_df: pd.DataFrame, min_cap: float, top_n: int, watch_codes: list[str] | None = None):
    watch_codes = list(dict.fromkeys(watch_codes or []))
    if listing_df is None or len(listing_df) == 0:
        return []
    sub = listing_df[listing_df["cap"] >= float(min_cap)].head(int(top_n))
    codes = list(dict.fromkeys(watch_codes + list(sub["Code"])))
    return codes


def filter_buy_signals_from_board(board: dict | None) -> pd.DataFrame:
    """build_signal_board() 결과에서 '매수신호' 항목만 테이블로 정리."""
    if not board:
        return pd.DataFrame(columns=["종목", "상세"])
    items = (board.get("items") or {}).get("매수신호") or []
    rows = []
    for raw in items:
        s = str(raw)
        name = s.split("(")[0].split("·")[0].strip()
        rows.append({"종목": name, "상세": s})
    return pd.DataFrame(rows, columns=["종목", "상세"])


def filter_buy_signals_from_trades(trades_df: pd.DataFrame | None, names: dict, strategy_name: str = "") -> pd.DataFrame:
    """run_all() 거래내역 기준 최근 기준일 매수/진입 신호만 추림(폴백용)."""
    cols = ["코드", "종목", "기준일", "기준가", "기법"]
    if trades_df is None or len(trades_df) == 0:
        return pd.DataFrame(columns=cols)

    df = trades_df.copy()
    code_col = next((c for c in ("코드", "code", "Code", "종목코드") if c in df.columns), None)
    if code_col is None:
        return pd.DataFrame(columns=cols)

    date_col = next((c for c in ("진입일", "entry_date", "date", "Date") if c in df.columns), None)
    latest_dt = None
    if date_col:
        dt_series = pd.to_datetime(df[date_col], errors="coerce")
        if dt_series.notna().any():
            latest_dt = dt_series.max()
            df = df[dt_series == latest_dt]

    rows = []
    for _, r in df.iterrows():
        code = str(r[code_col])
        price = (
            r.get("평균가")
            if "평균가" in r
            else r.get("entry_price") or r.get("close") or r.get("현재가")
        )
        rows.append(
            {
                "코드": code,
                "종목": names.get(code, r.get("종목") or r.get("name") or r.get("Name") or code),
                "기준일": latest_dt.strftime("%Y-%m-%d") if latest_dt is not None else "",
                "기준가": round(float(price), 0) if pd.notna(price) else None,
                "기법": strategy_name,
            }
        )
    return pd.DataFrame(rows, columns=cols).drop_duplicates(subset=["코드"])


def filter_above_ma(buy_df: pd.DataFrame, data: dict, ma_len: int = 200) -> pd.DataFrame:
    """각 종목의 최근 종가가 해당 종목의 N일 이동평균선 위인 행만 남김."""
    if buy_df is None or len(buy_df) == 0:
        return buy_df
    name_to_df = {name: d for (_, name), d in (data or {}).items()}
    keep = []
    for _, row in buy_df.iterrows():
        raw_name = str(row.get("종목", ""))
        base_name = raw_name.split("(")[0].split("·")[0].strip()
        d = name_to_df.get(base_name)
        if d is None or "close" not in d or len(d) < ma_len:
            keep.append(False)
            continue
        ma = d["close"].rolling(int(ma_len)).mean()
        last_close = float(d["close"].iloc[-1])
        last_ma = ma.iloc[-1]
        keep.append(bool(pd.notna(last_ma) and last_close > float(last_ma)))
    return buy_df[keep].reset_index(drop=True)


def get_board_start(days: int = 365) -> pd.Timestamp:
    return pd.Timestamp(date.today() - timedelta(days=int(days)))