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


def _load_data_headless(load_price, picks, start_ts, kma: int):
    import pandas as pd

    a = (start_ts - timedelta(days=500)).strftime("%Y-%m-%d")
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


def _fmt_bucket(label: str, names: list[str], limit: int = 12) -> str:
    if not names:
        return f"• {label}: 없음"
    shown = names[:limit]
    extra = f" 외 {len(names) - limit}개" if len(names) > limit else ""
    return f"• {label}: {', '.join(shown)}{extra}"


def main() -> None:
    import pandas as pd

    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 비어 있습니다.")

    strategy = os.environ.get("BT2_STRATEGY", "KC(20,2)+RSI(2,10) 2")
    cap = float(os.environ.get("BT2_CAP", "3000"))
    limit = int(os.environ.get("BT2_LIMIT", "300"))
    start_ts = pd.Timestamp(os.environ.get("BT2_START", "2020-01-01"))
    kma = int(os.environ.get("BT2_KMA", "120"))

    lines = [
        f"📋 LK STOCK ANALYSIS · BT2 현황판 ({date.today().isoformat()})",
        f"기법: {strategy} · 시총 {int(cap):,}억↑ · 상위 {limit}종목 · KMA {kma}",
    ]

    loader = _find_price_loader()
    if loader is None or not hasattr(bt2, "build_signal_board"):
        presets = getattr(bt2, "PRESETS", {})
        lines.append(f"⚠️ 로더/집계함수 미연결 (PRESETS={len(presets)}개)")
    else:
        listing_fn = getattr(bt2.listing, "__wrapped__", bt2.listing)
        u = listing_fn()
        sub = u[u["cap"] >= cap].head(limit)
        picks = list(zip(sub["Code"], sub["Name"]))
        data = _load_data_headless(loader, picks, start_ts, kma)

        strat = bt2.PRESETS.get(strategy) or next(iter(bt2.PRESETS.values()))
        cfg = {"start": start_ts, "up": strat, "down": strat, "up_n": strategy}
        trades_df = bt2.run_all(data, cfg, strat, strat)
        board = bt2.build_signal_board(loader, trades_df, cfg, data)
        c = board["counts"]
        it = board["items"]

        lines.append(
            f"매수신호 {c['매수신호']}개 · 보유 {c['보유']}개 · "
            f"매도/청산 {c['매도/청산']}개 · 매수근접 {c['매수근접']}개 ({board['total']}종목)"
        )
        lines.append(_fmt_bucket("매수신호", it["매수신호"]))
        lines.append(_fmt_bucket("매도/청산", it["매도/청산"]))
        lines.append(_fmt_bucket("매수근접", it["매수근접"]))
        lines.append(_fmt_bucket("보유", it["보유"], limit=15))

    text = "\n".join(lines)[:4000]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data_payload = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=data_payload, method="POST")
    with urllib.request.urlopen(req, timeout=60) as resp:
        print("Telegram response:", resp.read().decode("utf-8"))


if __name__ == "__main__":
    main()
