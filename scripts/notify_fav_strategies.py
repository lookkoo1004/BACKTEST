import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import screener
from screener import (
    build_universe,
    filter_above_ma,
    filter_buy_signals_from_board,
    filter_buy_signals_from_trades,
    get_board_start,
)


def send_telegram_message(text: str) -> bool:
    token = (os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        print("[WARN] TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 비어 있습니다.")
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    ok_all = True
    chunk_size = 3900

    for i in range(0, len(text), chunk_size):
        chunk = text[i : i + chunk_size]
        payload = urllib.parse.urlencode(
            {
                "chat_id": chat_id,
                "text": chunk,
                "disable_web_page_preview": "true",
            }
        ).encode("utf-8")
        req = urllib.request.Request(url, data=payload, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                if resp.status != 200:
                    print(f"[ERROR] Telegram HTTP {resp.status}: {body}")
                    ok_all = False
        except urllib.error.URLError as exc:
            print(f"[ERROR] Telegram 전송 실패: {exc}")
            ok_all = False

    return ok_all


def load_fav_strategies(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return [item for item in data if item.get("enabled", True)]


def _extract_buy_items(board: dict | None, df) -> list[str]:
    items: list[str] = []
    if isinstance(board, dict):
        raw_items = (board.get("items") or {}).get("매수신호")
        if isinstance(raw_items, (list, tuple)):
            items = [str(x).strip() for x in raw_items if str(x).strip()]

    if not items and df is not None and len(df) > 0:
        if "종목" in df.columns:
            items = [str(x).strip() for x in df["종목"].tolist() if str(x).strip()]
        else:
            items = [str(x).strip() for x in df.iloc[:, 0].tolist() if str(x).strip()]
    return items


def build_buy_only_telegram_messages(
    results: list[dict],
    run_date: str | None = None,
    kma: int = 120,
    days: int = 365,
) -> list[str]:
    day_str = run_date or date.today().isoformat()
    messages: list[str] = []

    for item in results:
        strat_label = str(item.get("name") or item.get("strategy") or "").strip()
        cap = int(item.get("min_cap", 0))
        top_n = int(item.get("top_n", 0))
        ma_on = bool(item.get("above_ma200", False))
        pool_len = item.get("pool_len")
        buy_items = _extract_buy_items(item.get("board"), item.get("df"))

        pool_txt = f" · {pool_len}종목" if pool_len is not None else ""
        ma_txt = " · 200MA↑" if ma_on else ""

        header_lines = [
            "📋 LK STOCK ANALYSIS · BT2",
            f"{day_str} · {strat_label}",
            f"시총 {cap:,}억↑ · 상위 {top_n} · KMA {kma} · 최근 {days}일{pool_txt}{ma_txt}",
            "━━━━━━━━━━━━━━━━━━━━",
            f"🟢 매수신호 ({len(buy_items)})",
        ]
        prefix = "\n".join(header_lines) + "\n"
        body_lines = [f"· {x}" for x in buy_items] if buy_items else ["· 없음"]

        chunks: list[str] = []
        cur = prefix
        for line in body_lines:
            if len(cur) + len(line) + 1 > 3900:
                chunks.append(cur.rstrip())
                cur = prefix + line + "\n"
            else:
                cur += line + "\n"
        chunks.append(cur.rstrip())
        messages.extend(chunks)

    return messages


def _resolve_load_price(bt2_mod) -> object:
    candidates = [
        "load_price",
        "load_ohlcv",
        "fetch_price",
        "fetch_ohlcv",
        "get_price",
        "get_ohlcv",
    ]
    for mod in (bt2_mod, screener):
        for name in candidates:
            fn = getattr(mod, name, None)
            if callable(fn):
                return fn

    bt2_attrs = [k for k in dir(bt2_mod) if "price" in k.lower() or "load" in k.lower() or "ohlcv" in k.lower()]
    scr_attrs = [k for k in dir(screener) if "price" in k.lower() or "load" in k.lower() or "ohlcv" in k.lower()]
    raise AttributeError(
        f"가격 로딩 함수를 찾지 못했습니다. bt2 후보={bt2_attrs}, screener 후보={scr_attrs}"
    )


def main():
    cfg_path = ROOT / "config" / "fav_strategies.json"
    rules = load_fav_strategies(cfg_path)
    if not rules:
        print("활성화된 관심기법이 없습니다.")
        return

    import bt2  # noqa: F401

    strategies = getattr(bt2, "STRATEGIES", {}) or getattr(bt2, "strategies", {})
    names = getattr(bt2, "NAMES", {}) or getattr(bt2, "names", {})
    universe_df = getattr(bt2, "UNIVERSE_DF", None) or getattr(screener, "UNIVERSE_DF", None)
    load_price = _resolve_load_price(bt2)
    load_data = getattr(bt2, "load", None) or getattr(screener, "load", None)
    run_all = getattr(bt2, "run_all", None) or getattr(screener, "run_all", None)
    build_signal_board = getattr(bt2, "build_signal_board", None) or getattr(screener, "build_signal_board", None)
    kma = int(os.getenv("KOSPI_MA_DAYS", "120"))

    days = 365
    start_dt = get_board_start(days)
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
                "name": rule.get("name") or strat_name,
                "strategy": strat_name,
                "min_cap": min_cap,
                "top_n": top_n,
                "above_ma200": above_ma200,
                "pool_len": len(data),
                "board": board,
                "df": df,
            }
        )

    msgs = build_buy_only_telegram_messages(results, date.today().isoformat(), kma=kma, days=days)
    if not msgs:
        print("전송할 메시지가 없습니다.")
        return

    for idx, msg in enumerate(msgs, start=1):
        print(f"--- MSG {idx}/{len(msgs)} ---")
        print(msg)
        sent = send_telegram_message(msg)
        print(f"텔레그램 전송 결과: {sent}")


if __name__ == "__main__":
    main()
