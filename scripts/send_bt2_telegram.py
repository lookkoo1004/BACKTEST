import html
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bt2  # noqa: E402


def _find_price_loader():
    for mod_name in ("backend", "app", "analysis"):
        try:
            mod = __import__(mod_name)
        except Exception:
            continue
        for fn_name in ("load_price", "get_price", "fetch_ohlcv", "get_ohlcv"):
            fn = getattr(mod, fn_name, None)
            if callable(fn):
                return fn
    return None


def _load_data_headless(load_price, picks, start_ts, kma: int, warmup_days: int = 500):
    import pandas as pd

    a = (start_ts - timedelta(days=warmup_days)).strftime("%Y-%m-%d")
    b = (date.today() + timedelta(days=1)).strftime("%Y-%m-%d")
    k = load_price("^KS11", a, b)
    if k is None or getattr(k, "empty", True):
        raise RuntimeError("코스피(^KS11) 데이터를 불러오지 못했습니다.")

    kc = k["close"].astype(float)
    kc.index = pd.to_datetime(kc.index).tz_localize(None)
    data = {}
    for code, name in picks:
        d = load_price(code, a, b)
        if d is not None and len(d) > 60:
            d = d.copy()
            d["kospi"] = kc.reindex(d.index, method="ffill")
            d["kma"] = kc.rolling(kma).mean().reindex(d.index, method="ffill")
            data[(code, name)] = d
    return data


def _fmt_section(emoji: str, title: str, rows: list[str], limit: int = 12) -> str:
    if not rows:
        return f"{emoji} <b>{html.escape(title)} (0)</b>\n• 없음"
    shown = rows[:limit]
    extra = f"\n• <i>외 {len(rows) - limit}개</i>" if len(rows) > limit else ""
    body = "\n".join(f"• {r}" for r in shown)
    return f"{emoji} <b>{html.escape(title)} ({len(rows)})</b>\n{body}{extra}"


def _build_card_html(
    today_str: str,
    strategy: str,
    cap: float,
    limit: int,
    kma: int,
    board_days: int,
    total: int,
    counts: dict,
    items: dict,
) -> str:
    header = (
        f"<b>📋 LK STOCK ANALYSIS · BT2</b>\n"
        f"<code>{html.escape(today_str)} · {html.escape(strategy)}</code>\n"
        f"시총 {int(cap):,}억↑ · 상위 {limit} · KMA {kma} · 최근 {board_days}일 · {total}종목\n"
        f"──────────────────────"
    )
    summary = (
        f"신호 <b>{counts.get('매수신호', 0)}</b> · "
        f"보유 <b>{counts.get('보유', 0)}</b> · "
        f"청산 <b>{counts.get('매도/청산', 0)}</b> · "
        f"근접 <b>{counts.get('매수근접', 0)}</b>"
    )

    def esc_list(vals):
        return [html.escape(str(v)) for v in vals]

    sec_buy = _fmt_section("🟢", "매수신호", esc_list(items.get("매수신호", [])))
    sec_sell = _fmt_section("🔴", "매도/청산", esc_list(items.get("매도/청산", [])))
    sec_near = _fmt_section("🟡", "매수근접", esc_list(items.get("매수근접", [])))
    sec_hold = _fmt_section("🔵", "보유", esc_list(items.get("보유", [])), limit=15)

    return "\n\n".join([header, summary, sec_buy, sec_sell, sec_near, sec_hold])[:4000]


def main() -> None:
    import pandas as pd

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 비어 있습니다.")

    strategy = os.environ.get("BT2_STRATEGY", "KC(20,2)+RSI(2,10) 2")
    cap = float(os.environ.get("BT2_CAP", "3000"))
    limit = int(os.environ.get("BT2_LIMIT", "300"))
    board_days = int(os.environ.get("BT2_BOARD_DAYS", "365"))
    warmup_days = int(os.environ.get("BT2_WARMUP_DAYS", "365"))
    kma = int(os.environ.get("BT2_KMA", "120"))

    start_ts = pd.Timestamp(date.today() - timedelta(days=board_days))
    today_str = date.today().isoformat()

    loader = _find_price_loader()
    if loader is None or not hasattr(bt2, "build_signal_board"):
        presets = getattr(bt2, "PRESETS", {})
        text = (
            f"<b>📋 LK STOCK ANALYSIS · BT2</b>\n"
            f"⚠️ 로더/집계함수 미연결 (PRESETS={len(presets)}개)"
        )
    else:
        listing_fn = getattr(bt2.listing, "__wrapped__", bt2.listing)
        u = listing_fn()
        sub = u[u["cap"] >= cap].head(limit)
        picks = list(zip(sub["Code"], sub["Name"]))
        data = _load_data_headless(loader, picks, start_ts, kma, warmup_days=warmup_days)

        import notify_fav_strategies as nf
        names = {**bt2.PRESETS, **nf.load_saved()}
        if not names.get(strategy):
            raise SystemExit("저장된 전략: " + " | ".join(k for k, v in names.items() if v))
        strat = names[strategy]
        cfg = {"start": start_ts, "up": strat, "down": strat, "up_n": strategy}
        trades_df = bt2.run_all(data, cfg, strat, strat)
        board = bt2.build_signal_board(loader, trades_df, cfg, data)

        text = _build_card_html(
            today_str=today_str,
            strategy=strategy,
            cap=cap,
            limit=limit,
            kma=kma,
            board_days=board_days,
            total=board["total"],
            counts=board["counts"],
            items=board["items"],
        )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }
    data_payload = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data_payload, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        print("Telegram response:", resp.read().decode("utf-8"))


if __name__ == "__main__":
    main()
