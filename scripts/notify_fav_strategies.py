import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener import (
    build_universe,
    filter_above_ma,
    filter_buy_signals_from_board,
    filter_buy_signals_from_trades,
    format_watchlist_report,
    get_board_start,
    send_telegram_message,
)


def load_fav_strategies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [item for item in data if item.get("enabled", True)]


def main():
    cfg_path = ROOT / "config" / "fav_strategies.json"
    rules = load_fav_strategies(cfg_path)
    if not rules:
        print("활성화된 관심기법이 없습니다.")
        return

    # bt2.py의 strategies, load, load_price, run_all, build_signal_board, names, u 를
    # 모듈 임포트 시 Streamlit UI가 실행되지 않도록 분리한 뒤 호출하세요.
    import bt2  # noqa: F401

    strategies = getattr(bt2, "STRATEGIES", {}) or getattr(bt2, "strategies", {})
    names = getattr(bt2, "NAMES", {}) or getattr(bt2, "names", {})
    universe_df = getattr(bt2, "UNIVERSE_DF", None)
    load_price = getattr(bt2, "load_price")
    load_data = getattr(bt2, "load")
    run_all = getattr(bt2, "run_all")
    build_signal_board = getattr(bt2, "build_signal_board")
    kma = int(os.getenv("KOSPI_MA_DAYS", "120"))

    start_dt = get_board_start(365)
    results = []

    for rule in rules:
        strat_name = rule["strategy"]
        if strat_name not in strategies:
            print(f"[SKIP] 전략 없음: {strat_name}")
            continue

        min_cap = int(rule.get("min_cap", 3000))
        top_n = int(rule.get("top_n", 300))
        above_ma200 = bool(rule.get("above_ma200", False))

        pool = build_universe(universe_df, min_cap, top_n, [])
        cfg = {
            "start": start_dt,
            "up": strategies[strat_name],
            "down": strategies[strat_name],
            "up_n": strat_name,
        }
        data = load_data(load_price, [(c, names[c]) for c in pool if c in names], start_dt, kma)
        trades = run_all(data, cfg, cfg["up"], cfg["down"])
        board = build_signal_board(load_price, trades, cfg, data)

        df = filter_buy_signals_from_board(board)
        if len(df) == 0:
            df = filter_buy_signals_from_trades(trades, names, strat_name)
        if above_ma200 and len(df) > 0:
            df = filter_above_ma(df, data, ma_len=200)

        results.append(
            {
                "strategy": rule.get("name") or strat_name,
                "min_cap": min_cap,
                "top_n": top_n,
                "above_ma200": above_ma200,
                "df": df,
            }
        )

    msg = format_watchlist_report(results, date.today().isoformat())
    print(msg)
    sent = send_telegram_message(msg)
    print(f"텔레그램 전송 결과: {sent}")


if __name__ == "__main__":
    main()
