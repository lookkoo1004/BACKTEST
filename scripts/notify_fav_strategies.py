"""config/fav_strategies.json에 고른 전략의 '오늘 매수신호'를 텔레그램으로 전송."""
import html
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

import backend  # noqa: E402
import bt2  # noqa: E402


def load_saved() -> dict:
    """사이트에서 저장한 전략(구글 시트 bt2_strategies)."""
    raw_key = os.environ.get("GCP_SERVICE_ACCOUNT_JSON", "").strip()
    sheet_id = os.environ.get("SHEET_ID", "").strip()
    if not raw_key or not sheet_id:
        return {}
    try:
        import gspread
        key = json.loads(raw_key)
        ws = gspread.service_account_from_dict(key).open_by_key(sheet_id).sheet1
        cell = ws.find("bt2_strategies", in_column=1)
        if not cell:
            return {}
        val = ws.cell(cell.row, 2).value
        return json.loads(val) if val else {}
    except Exception as exc:
        print(f"[WARN] load_saved failed: {exc}")
        return {}


def send(text: str) -> None:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("[WARN] Telegram env missing; skip send")
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    body = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
    }).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=body), timeout=30) as resp:
        print("Telegram", resp.status)


def load_rules(path: Path) -> list[dict]:
    """config/fav_strategies.json 로드 및 JSONDecodeError 안내."""
    if not path.exists():
        print(f"[WARN] {path} not found")
        return []
    raw = path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        msg = (
            "❌ <b>관심기법 설정 JSON 파싱 오류</b>\n"
            f"<code>{html.escape(str(path.relative_to(ROOT)))}</code>\n"
            f"• 위치: {exc.lineno}행 {exc.colno}열 (pos {exc.pos})\n"
            f"• 사유: {html.escape(exc.msg)}"
        )
        try:
            send(msg)
        except Exception as send_exc:
            print(f"[WARN] error alert send failed: {send_exc}")
        raise RuntimeError(
            f"Invalid JSON in {path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    if not isinstance(data, list):
        raise ValueError(f"{path} must contain a JSON list of rules.")
    return [r for r in data if isinstance(r, dict) and r.get("enabled", True)]


def main() -> None:
    rules = load_rules(ROOT / "config" / "fav_strategies.json")
    if not rules:
        return

    strategies = {**bt2.PRESETS, **load_saved()}
    today = datetime.now(timezone(timedelta(hours=9))).date()
    start = pd.Timestamp(today - timedelta(days=365))
    a = (start - timedelta(days=365)).strftime("%Y-%m-%d")
    b = (today + timedelta(days=1)).strftime("%Y-%m-%d")

    kospi = backend.fetch_ohlcv("^KS11", a, b)
    if kospi is None or kospi.empty:
        raise RuntimeError("코스피 데이터를 불러오지 못했습니다.")
    base_day = kospi.index[-1]
    universe = getattr(bt2.listing, "__wrapped__", bt2.listing)()
    cache = {}

    def price(code):
        if code not in cache:
            try:
                d = backend.fetch_ohlcv(code, a, b)
            except Exception:
                d = None
            if d is not None and len(d) > 60:
                d = d.copy()
                d["kospi"] = kospi["close"].reindex(d.index, method="ffill")
            else:
                d = None
            cache[code] = d
        return cache[code]

    sections = []
    for rule in rules:
        name = rule.get("strategy", "(이름 없음)")
        strat = strategies.get(name)
        if strat is None:  # 다른 전략으로 대신 계산하지 않음
            sections.append(f"⚠️ <b>{html.escape(name)}</b>\n• 저장된 전략을 찾지 못했어요. 이름을 확인하세요.")
            continue

        min_cap = rule.get("min_cap", 3000)
        top_n = rule.get("top_n", 300)
        pool = universe[universe["cap"] >= min_cap].head(top_n)
        hits, checked = [], 0

        for code, stock in zip(pool["Code"], pool["Name"]):
            d = price(code)
            if d is None or d.index[-1] != base_day:
                continue
            checked += 1
            try:
                sig = bt2.signals(d, strat)[0][-1]
                if not sig:
                    continue
                close, prev = d["close"].iloc[-1], d["close"].iloc[-2]
                trades = bt2.run(d, [True] * len(d), strat, strat, start)
                held = bool(trades) and trades[-1]["사유"] == "보유중" and trades[-1]["진입일"] != base_day
                line = (
                    f"• <b>{html.escape(stock)}</b> {close:,.0f}원 ({(close / prev - 1) * 100:+.1f}%)"
                    + (" · 보유중" if held else "")
                )
                hits.append(line)
            except Exception as exc:
                print(f"[WARN] {name} / {code} ({stock}) skipped: {exc}")

        head = (
            f"🟢 <b>{html.escape(name)} ({len(hits)})</b>\n"
            f"<i>시총 {min_cap:,}억↑ · 상위 {top_n} · {checked}종목 검사</i>"
        )
        sections.append(head + "\n" + ("\n".join(hits) if hits else "• 없음"))

    title = f"<b>🎯 관심기법 매수신호</b>\n<code>기준일 {base_day:%Y-%m-%d} 종가</code>"
    if base_day.date() != today:
        title += "\n⚠️ 오늘 시세가 아닙니다 (휴장 또는 미반영)"

    # 줄 단위로 나눠 4000자 제한을 넘지 않게 전송
    message = title
    for line in "\n\n".join(sections).split("\n"):
        sep = "\n\n" if message == title else "\n"
        if len(message) + len(sep) + len(line) > 3800:
            send(message)
            message = title
            sep = "\n\n"
        message += sep + line
    send(message)


if __name__ == "__main__":
    main()
