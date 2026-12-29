import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

# 저장소 루트(bt2.py 위치)를 import 경로에 추가
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import bt2


def fetch_price_fdr(code: str, start_str: str, end_str: str):
    import FinanceDataReader as fdr

    df = fdr.DataReader(code, start_str, end_str)
    if df is None or df.empty:
        return None
    df = df.rename(columns={c: c.lower() for c in df.columns})
    df.index = pd.to_datetime(df.index).tz_localize(None)
    needed = ["open", "high", "low", "close", "volume"]
    if not all(col in df.columns for col in needed):
        return None
    return df[needed].dropna()


def resolve_strategy(strat_name: str):
    if strat_name in bt2.PRESETS:
        return bt2.PRESETS[strat_name], strat_name
    fallback_name = next(iter(bt2.PRESETS))
    return bt2.PRESETS[fallback_name], f"{fallback_name} (대체)"


def build_board(strat_name: str, cap: int, limit: int, start_str: str, kma: int):
    import FinanceDataReader as fdr

    listing = fdr.StockListing("KRX")
    listing = listing[listing["Market"].astype(str).str.match("KOSPI|KOSDAQ")]
    listing = listing.assign(cap=pd.to_numeric(listing["Marcap"], errors="coerce") / 1e8).dropna(subset=["cap"])
    listing = listing.sort_values("cap", ascending=False)
    sel = listing[listing["cap"] >= cap]
    picks = list(zip(sel["Code"].head(limit), sel["Name"].head(limit)))

    today_kst = datetime.now(ZoneInfo("Asia/Seoul")).date()
    start_ts = pd.Timestamp(start_str)
    a = (start_ts - timedelta(days=500)).strftime("%Y-%m-%d")
    b = (today_kst + timedelta(days=1)).strftime("%Y-%m-%d")

    k = fetch_price_fdr("^KS11", a, b)
    if k is None or k.empty:
        raise RuntimeError("코스피(^KS11) 시세 조회 실패")
    kc = k["close"].astype(float)
    bar_date = pd.Timestamp(kc.index[-1]).date()

    data = {}
    for code, name in picks:
        try:
            d = fetch_price_fdr(code, a, b)
        except Exception:
            continue
        if d is not None and len(d) > 60:
            d = d.copy()
            d["kospi"] = kc.reindex(d.index, method="ffill")
            d["kma"] = kc.rolling(kma).mean().reindex(d.index, method="ffill")
            data[(code, name)] = d

    strat, resolved_name = resolve_strategy(strat_name)
    cfg = dict(start=start_ts, up=strat, down=strat, up_n=resolved_name)
    trades = bt2.run_all(data, cfg, strat, strat)

    rows = []
    for (code, name), d in data.items():
        last = d.index[-1]
        close = float(d.close.iloc[-1])
        x = trades[trades["코드"] == code] if len(trades) else pd.DataFrame()
        r = x.iloc[-1] if len(x) else None
        s = cfg["up"] if d.kospi.iloc[-1] > d.kma.iloc[-1] else cfg["down"]
        line = bt2.signals(d, s)[2] if s else None

        state, stage, pnl = "매수대기", "-", np.nan
        if r is not None and r["사유"] == "보유중":
            state = "매수신호" if r["진입일"] == last else "보유"
            stage = f"{int(r['차수'])}차"
            pnl = (close / float(r["평균가"]) - 1) * 100 - 0.2
        elif r is not None and r["청산일"] == last:
            state = f"매도({r['사유']})"
            stage = f"{int(r['차수'])}차"
            pnl = r["수익률(%)"]
        elif line is not None and pd.notna(line.iloc[-1]):
            gap = (close / float(line.iloc[-1]) - 1) * 100
            if 0 <= gap <= 3.0:
                state = "매수근접"

        if state != "매수대기":
            rows.append({
                "상태": state,
                "종목": name,
                "차수": stage,
                "현재가": close,
                "수익률(%)": pnl,
            })

    return bar_date, resolved_name, len(data), pd.DataFrame(rows)


def send_telegram(token: str, chat_id: str, text: str):
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text[:4000],
        "disable_web_page_preview": "true",
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, method="POST")
    with urllib.request.urlopen(req, timeout=20) as resp:
        res = json.loads(resp.read().decode("utf-8"))
        if not res.get("ok"):
            raise RuntimeError(f"Telegram API error: {res}")


def main():
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    strat_name = os.environ.get("BT2_STRATEGY", "KC(20,2)+RSI(2,10) 2")
    cap = int(os.environ.get("BT2_CAP", "3000"))
    limit = int(os.environ.get("BT2_LIMIT", "300"))
    start_str = os.environ.get("BT2_START", "2020-01-01")
    kma = int(os.environ.get("BT2_KMA", "120"))
    skip_non_trading = os.environ.get("SKIP_NON_TRADING_DAY", "1") == "1"

    now_kst = datetime.now(ZoneInfo("Asia/Seoul"))
    bar_date, resolved_name, total, df = build_board(strat_name, cap, limit, start_str, kma)

    if skip_non_trading and bar_date != now_kst.date():
        print(f"Skip: bar_date={bar_date} != today_kst={now_kst.date()}")
        return

    buy_cnt = int((df["상태"] == "매수신호").sum()) if len(df) else 0
    hold_cnt = int((df["상태"] == "보유").sum()) if len(df) else 0
    sell_cnt = int(df["상태"].astype(str).str.startswith("매도").sum()) if len(df) else 0
    near_cnt = int((df["상태"] == "매수근접").sum()) if len(df) else 0

    lines = [
        f"📌 BT2 기법 현황판 (15:30 종가 기준 · {bar_date})",
        f"발송: {now_kst:%Y-%m-%d %H:%M KST}",
        f"세팅: {resolved_name} | 시총 {cap:,}억↑ | 상위 {limit}종목(유효 {total}종목)",
        f"요약: 매수신호 {buy_cnt} · 보유 {hold_cnt} · 매도/청산 {sell_cnt} · 매수근접 {near_cnt}",
    ]

    sections = [
        ("🟢 매수신호", lambda d: d["상태"] == "매수신호"),
        ("🔴 매도/청산", lambda d: d["상태"].astype(str).str.startswith("매도")),
        ("🟣 매수근접", lambda d: d["상태"] == "매수근접"),
        ("🔵 보유", lambda d: d["상태"] == "보유"),
    ]

    if len(df):
        for label, pred in sections:
            sub = df[pred(df)]
            if sub.empty:
                continue
            lines.append(f"\n{label} ({len(sub)})")
            for _, r in sub.head(15).iterrows():
                pnl_txt = f" ({r['수익률(%)']:+.2f}%)" if pd.notna(r["수익률(%)"]) else ""
                lines.append(f"• {r['종목']} [{r['차수']}] {r['현재가']:,.0f}원{pnl_txt}")

    send_telegram(token, chat_id, "\n".join(lines))


if __name__ == "__main__":
    main()