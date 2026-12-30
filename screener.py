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
        return pd.DataFrame(columns=["종목", "원본항목"])
    items = (board.get("items") or {}).get("매수신호") or []
    rows = []
    for raw in items:
        s = str(raw)
        name = s.split("·")[0].strip() if "·" in s else s.strip()
        rows.append({"종목": name, "상세": s})
    return pd.DataFrame(rows)


def filter_buy_signals_from_trades(trades_df: pd.DataFrame | None, names: dict, strategy_name: str = "") -> pd.DataFrame:
    """run_all() 거래내역 기준 최근 기준일 매수/진입 신호만 추림(폴백용)."""
    cols = ["코드", "종목", "기준일", "기준가", "기법"]
    if trades_df is None or len(trades_df) == 0:
        return pd.DataFrame(columns=cols)

    df = trades_df.copy()
    code_col = next((c for c in ("code", "Code", "종목코드") if c in df.columns), None)
    if code_col is None:
        return pd.DataFrame(columns=cols)

    date_col = next((c for c in ("entry_date", "진입일", "date", "Date") if c in df.columns), None)
    latest_dt = None
    if date_col:
        dt_series = pd.to_datetime(df[date_col], errors="coerce")
        if dt_series.notna().any():
            latest_dt = dt_series.max()
            df = df[dt_series == latest_dt]

    rows = []
    for _, r in df.iterrows():
        code = str(r[code_col])
        price = r.get("entry_price") or r.get("close") or r.get("현재가")
        rows.append(
            {
                "코드": code,
                "종목": names.get(code, r.get("name") or r.get("Name") or code),
                "기준일": latest_dt.strftime("%Y-%m-%d") if latest_dt is not None else "",
                "기준가": round(float(price), 0) if pd.notna(price) else None,
                "기법": strategy_name,
            }
        )
    return pd.DataFrame(rows, columns=cols).drop_duplicates(subset=["코드"])


def get_board_start(days: int = 365) -> pd.Timestamp:
    return pd.Timestamp(date.today() - timedelta(days=int(days)))