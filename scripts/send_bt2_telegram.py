import os
import urllib.parse
import urllib.request
import json

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bt2


def main() -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 또는 TELEGRAM_CHAT_ID가 비어 있습니다.")

    strategy = os.environ.get("BT2_STRATEGY", "KC(20,2)+RSI(2,10) 2")
    cap = float(os.environ.get("BT2_CAP", "3000"))
    limit = int(os.environ.get("BT2_LIMIT", "300"))
    start = os.environ.get("BT2_START", "2020-01-01")
    kma = int(os.environ.get("BT2_KMA", "120"))
    skip_non_trading = os.environ.get("SKIP_NON_TRADING_DAY", "1") == "1"

    if skip_non_trading and hasattr(bt2, "is_trading_day"):
        if not bt2.is_trading_day():
            print("Skip: non-trading day")
            return

    lines = [
        "📋 LK STOCK ANALYSIS · BT2 현황판",
        f"기법: {strategy} · 시총 {int(cap):,}억↑ · 상위 {limit}종목 · KMA {kma}",
    ]

    if hasattr(bt2, "get_signal_board"):
        board = bt2.get_signal_board(strategy=strategy, min_cap=cap, limit=limit, start=start, kma=kma)
        lines.append(json.dumps(board, ensure_ascii=False)[:1500])
    else:
        presets = getattr(bt2, "PRESETS", None)
        lines.append(f"bt2 로드 완료 (PRESETS={type(presets).__name__})")

    text = "\n".join(lines)[:4000]
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
        print("Telegram response:", body)


if __name__ == "__main__":
    main()
