from datetime import date, timedelta
import inspect
import json
from pathlib import Path
import FinanceDataReader as fdr
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="LK STOCK ANALYSIS", layout="wide")

STRATEGY_FILE_PATH = Path(__file__).resolve().parent / "lk_saved_strategies.json"

DEFAULT_BUY_AMT_KRW = 10_000_000.0

st.markdown(
    """
    <style>
    .lk-summary-card {
        background: linear-gradient(155deg, #141a23 0%, #1c2430 100%);
        border: 1px solid #3b4656;
        border-radius: 12px;
        padding: 14px 16px;
        margin-top: 8px;
        margin-bottom: 12px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.35);
    }
    .lk-card-header {
        font-size: 1.02rem;
        font-weight: 800;
        color: #ffffff;
        margin-bottom: 10px;
        padding-bottom: 7px;
        border-bottom: 1px solid #303b4a;
        letter-spacing: -0.01em;
    }
    .lk-meta-row {
        font-size: 0.84rem;
        line-height: 1.5;
        color: #d6dde6;
        margin-bottom: 6px;
    }
    .lk-badge-buy {
        display: inline-block;
        background: rgba(56, 139, 253, 0.22);
        color: #8cc2ff;
        border: 1px solid rgba(56, 139, 253, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-badge-sell1 {
        display: inline-block;
        background: rgba(210, 153, 34, 0.22);
        color: #f0c452;
        border: 1px solid rgba(210, 153, 34, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-badge-sell2 {
        display: inline-block;
        background: rgba(163, 113, 247, 0.22);
        color: #ddb8ff;
        border: 1px solid rgba(163, 113, 247, 0.5);
        border-radius: 6px;
        padding: 1px 7px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-right: 5px;
    }
    .lk-kpi-grid {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 8px;
        margin-top: 11px;
    }
    .lk-kpi-box {
        background: #0c1016;
        border: 1px solid #2d3748;
        border-radius: 9px;
        padding: 9px 11px;
    }
    .lk-kpi-label {
        font-size: 0.74rem;
        color: #9ba7b4;
        margin-bottom: 3px;
        font-weight: 600;
    }
    .lk-kpi-val {
        font-size: 1.05rem;
        font-weight: 800;
        color: #f8fafc;
        line-height: 1.3;
    }
    .lk-kpi-sub {
        font-size: 0.76rem;
        font-weight: 700;
        margin-top: 2px;
    }
    .lk-ma-mini-list {
        margin-top: 10px;
        padding-top: 8px;
        border-top: 1px solid #283241;
    }
    .lk-ma-mini-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.80rem;
        padding: 4px 0;
        border-bottom: 1px dashed #222b38;
    }
    .lk-ma-mini-row:last-child {
        border-bottom: none;
    }
    .lk-pos { color: #4ade80 !important; }
    .lk-neg { color: #f87171 !important; }
    .lk-gold { color: #facc15 !important; }
    .lk-side-panel {
        background: #11161d;
        border: 1px solid #2a313c;
        border-radius: 12px;
        padding: 14px 14px 16px 14px;
        margin-bottom: 12px;
    }
    .lk-side-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #f0f6fc;
        margin-bottom: 10px;
        padding-bottom: 6px;
        border-bottom: 1px solid #262c36;
    }
    .lk-inline-title {
        font-size: 1.25rem;
        font-weight: 700;
        color: #f0f6fc;
        margin: 0;
        padding-top: 2px;
    }
    .lk-ma-card {
        background: #131922;
        border: 1px solid #2c3645;
        border-radius: 10px;
        padding: 11px 12px;
    }
    .lk-ma-card-title {
        font-size: 0.80rem;
        color: #9ba7b4;
        font-weight: 700;
        margin-bottom: 4px;
    }
    .lk-ma-card-val {
        font-size: 1.05rem;
        font-weight: 800;
        color: #f8fafc;
        margin-bottom: 2px;
    }
    .lk-ma-card-sub {
        font-size: 0.82rem;
        font-weight: 700;
    }
    div[data-testid="stRadio"] > div {
        padding-top: 2px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# 최상단 타이틀
st.title("LK STOCK ANALYSIS")

MIN_CAP_KRW = 500_000_000_000  # 시가총액 5,000억 원
LEADER_MIN_TURNOVER_KRW = 100_000_000_000
LEADER_MIN_CHG_PCT = 5.0

SECTOR_KEYWORDS: dict[str, list[str]] = {
    "로봇": ["로봇", "로보틱스", "레인보우", "에스피지", "두산로보틱스", "뉴로메카", "티로보틱스", "유일로보틱스", "하이젠", "로보티즈", "클로봇"],
    "보안": ["보안", "시큐어", "안랩", "지니언스", "엑스게이트", "코나아이", "아톤", "한국정보인증", "라온시큐어", "윈스"],
    "2차전지": ["배터리", "전지", "에코프로", "LG에너지솔루션", "삼성SDI", "포스코퓨처엠", "엘앤에프", "대주전자재료", "고려아연", "천보", "POSCO홀딩스", "LG화학", "SK이노베이션"],
    "반도체": ["반도체", "하이닉스", "삼성전자", "한미반도체", "주성엔지니어링", "이수페타시스", "리노공업", "HPSP", "DB하이텍", "테크윙", "원익IPS", "ISC", "삼성전기", "한화비전", "LG전자", "LG씨엔에스", "포스코DX"],
    "AI": ["AI", "인공지능", "삼성SDS", "에스피소프트", "이스트소프트", "폴라리스오피스", "솔트룩스", "플리토", "NAVER", "카카오", "SK스퀘어"],
    "가상화폐": ["가상화폐", "블록체인", "두나무", "위메이드", "갤럭시아머니트리", "한화투자증권", "우리기술투자", "다날"],
    "제약바이오": ["제약", "바이오", "셀트리온", "삼성바이오로직스", "알테오젠", "HLB", "유한양행", "SK바이오팜", "삼천당제약", "에이비엘바이오", "펩트론", "리가켐바이오", "디앤디파마텍", "코오롱티슈진", "SK바이오사이언스", "일동제약", "파마리서치", "에이피알", "아모레퍼시픽"],
    "방산": ["방산", "에어로스페이스", "현대로템", "LIG넥스원", "한화시스템", "풍산", "한국항공우주", "한화에어로스페이스"],
    "에너지전달/생산": ["전력", "일렉트릭", "중공업", "에너빌리티", "비나텍", "LS ELECTRIC", "효성중공업", "HD현대일렉트릭", "두산에너빌리티", "한국전력", "한전기술", "두산퓨얼셀", "OCI홀딩스", "한화솔루션", "HD현대에너지", "대한전선", "산일전기", "일진전기", "HD현대중공업", "HD한국조선해양", "한화엔진", "HD현대마린엔진", "HD현대마린솔루션", "한화오션", "삼성중공업"],
    "금융지주사": ["금융", "KB금융", "신한지주", "하나금융", "우리금융", "삼성생명", "미래에셋증권", "한국금융지주", "기업은행", "삼성화재", "DB손해보험"],
}

FALLBACK_STOCKS = [
    ("005930", "삼성전자", "KOSPI", 100),
    ("000660", "SK하이닉스", "KOSPI", 99),
    ("000990", "DB하이텍", "KOSPI", 98),
    ("042700", "한미반도체", "KOSPI", 97),
    ("489790", "한화비전", "KOSPI", 96),
    ("009150", "삼성전기", "KOSPI", 95),
    ("095340", "ISC", "KOSDAQ", 94),
    ("058470", "리노공업", "KOSDAQ", 93),
    ("007660", "이수페타시스", "KOSPI", 92),
    ("240810", "원익IPS", "KOSDAQ", 91),
    ("036930", "주성엔지니어링", "KOSDAQ", 90),
    ("207940", "삼성바이오로직스", "KOSPI", 89),
    ("068270", "셀트리온", "KOSPI", 88),
    ("196170", "알테오젠", "KOSDAQ", 87),
    ("000250", "삼천당제약", "KOSDAQ", 86),
    ("326030", "SK바이오팜", "KOSPI", 85),
    ("000100", "유한양행", "KOSPI", 84),
    ("298380", "에이비엘바이오", "KOSDAQ", 83),
    ("087010", "펩트론", "KOSDAQ", 82),
    ("141080", "리가켐바이오", "KOSDAQ", 81),
    ("347850", "디앤디파마텍", "KOSDAQ", 80),
    ("950160", "코오롱티슈진", "KOSDAQ", 79),
    ("302440", "SK바이오사이언스", "KOSPI", 78),
    ("249420", "일동제약", "KOSPI", 77),
    ("015760", "한국전력", "KOSPI", 76),
    ("034020", "두산에너빌리티", "KOSPI", 75),
    ("052690", "한전기술", "KOSPI", 74),
    ("336260", "두산퓨얼셀", "KOSPI", 73),
    ("010060", "OCI홀딩스", "KOSPI", 72),
    ("009830", "한화솔루션", "KOSPI", 71),
    ("322000", "HD현대에너지솔루션", "KOSPI", 70),
    ("267260", "HD현대일렉트릭", "KOSPI", 69),
    ("298040", "효성중공업", "KOSPI", 68),
    ("010120", "LS ELECTRIC", "KOSPI", 67),
    ("001440", "대한전선", "KOSPI", 66),
    ("062040", "산일전기", "KOSPI", 65),
    ("103590", "일진전기", "KOSPI", 64),
    ("373220", "LG에너지솔루션", "KOSPI", 63),
    ("051910", "LG화학", "KOSPI", 62),
    ("096770", "SK이노베이션", "KOSPI", 61),
    ("005490", "POSCO홀딩스", "KOSPI", 60),
    ("003670", "포스코퓨처엠", "KOSPI", 59),
    ("086520", "에코프로", "KOSDAQ", 58),
    ("247540", "에코프로비엠", "KOSDAQ", 57),
    ("450080", "에코프로머티", "KOSPI", 56),
    ("006400", "삼성SDI", "KOSPI", 55),
    ("010130", "고려아연", "KOSPI", 54),
    ("066970", "엘앤에프", "KOSPI", 53),
    ("028050", "삼성E&A", "KOSPI", 52),
    ("047050", "포스코인터내셔널", "KOSPI", 51),
    ("000720", "현대건설", "KOSPI", 50),
    ("028260", "삼성물산", "KOSPI", 49),
    ("047040", "대우건설", "KOSPI", 48),
    ("277810", "레인보우로보틱스", "KOSDAQ", 47),
    ("066570", "LG전자", "KOSPI", 46),
    ("064400", "LG씨엔에스", "KOSPI", 45),
    ("454910", "두산로보틱스", "KOSPI", 44),
    ("108490", "로보티즈", "KOSDAQ", 43),
    ("466100", "클로봇", "KOSDAQ", 42),
    ("022100", "포스코DX", "KOSDAQ", 41),
    ("005380", "현대차", "KOSPI", 40),
    ("307950", "현대오토에버", "KOSPI", 39),
    ("319400", "현대무벡스", "KOSDAQ", 38),
    ("090430", "아모레퍼시픽", "KOSPI", 37),
    ("278470", "에이피알", "KOSPI", 36),
    ("214450", "파마리서치", "KOSDAQ", 35),
    ("010140", "삼성중공업", "KOSPI", 34),
    ("042660", "한화오션", "KOSPI", 33),
    ("329180", "HD현대중공업", "KOSPI", 32),
    ("009540", "HD한국조선해양", "KOSPI", 31),
    ("082740", "한화엔진", "KOSPI", 30),
    ("071970", "HD현대마린엔진", "KOSPI", 29),
    ("443060", "HD현대마린솔루션", "KOSPI", 28),
    ("012450", "한화에어로스페이스", "KOSPI", 27),
    ("272210", "한화시스템", "KOSPI", 26),
    ("064350", "현대로템", "KOSPI", 25),
    ("079550", "LIG넥스원", "KOSPI", 24),
    ("047810", "한국항공우주", "KOSPI", 23),
    ("035420", "NAVER", "KOSPI", 22),
    ("035720", "카카오", "KOSPI", 21),
    ("003230", "삼양식품", "KOSPI", 20),
    ("402340", "SK스퀘어", "KOSPI", 19),
    ("267250", "HD현대", "KOSPI", 18),
    ("000150", "두산", "KOSPI", 17),
    ("000880", "한화", "KOSPI", 16),
    ("003550", "LG", "KOSPI", 15),
    ("000810", "삼성화재", "KOSPI", 14),
    ("005830", "DB손해보험", "KOSPI", 13),
    ("105560", "KB금융", "KOSPI", 12),
    ("024110", "기업은행", "KOSPI", 11),
    ("316140", "우리금융지주", "KOSPI", 10),
    ("086790", "하나금융지주", "KOSPI", 9),
    ("055550", "신한지주", "KOSPI", 8),
]


def load_strategies_from_disk() -> dict[str, dict]:
    if not STRATEGY_FILE_PATH.exists():
        return {}
    try:
        raw = json.loads(STRATEGY_FILE_PATH.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def save_strategies_to_disk(strategies: dict[str, dict]) -> None:
    try:
        STRATEGY_FILE_PATH.write_text(json.dumps(strategies, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def classify_sector(stock_name: str) -> str:
    upper_name = str(stock_name or "").upper()
    for sec, keywords in SECTOR_KEYWORDS.items():
        for kw in keywords:
            if kw.upper() in upper_name:
                return sec
    return "기타"


def _extract_marcap_krw(df: pd.DataFrame) -> pd.Series:
    candidate_cols = ["Marcap", "MarketCap", "marcap", "시가총액"]
    for col in candidate_cols:
        if col in df.columns:
            s = pd.to_numeric(
                df[col].astype(str).str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
            if s.notna().any():
                med = float(s.dropna().median())
                if med < 1e7:
                    return s * 100_000_000.0
                if med < 1e10:
                    return s * 1_000_000.0
                return s
    return pd.Series(np.nan, index=df.index)


def _parse_market_df(df: pd.DataFrame, default_mkt: str) -> list[tuple[str, str, str, float]]:
    if df is None or df.empty:
        return []
    code_col = "Code" if "Code" in df.columns else ("Symbol" if "Symbol" in df.columns else None)
    name_col = "Name" if "Name" in df.columns else ("종목명" if "종목명" in df.columns else None)
    if not code_col or not name_col:
        return []

    mkt_col = None
    for c in ["Market", "Dept", "시장구분", "소속부"]:
        if c in df.columns:
            mkt_col = c
            break

    work = df.copy()
    work["_code"] = work[code_col].astype(str).str.strip().str.zfill(6)
    work["_name"] = work[name_col].astype(str).str.strip()
    work["_cap"] = _extract_marcap_krw(work)
    if mkt_col:
        work["_mkt"] = work[mkt_col].astype(str).str.strip().replace("", default_mkt)
    else:
        work["_mkt"] = default_mkt

    work = work[work["_code"].str.len() == 6]
    work = work[work["_name"] != ""]
    if work["_cap"].notna().any():
        work = work[work["_cap"] >= MIN_CAP_KRW]
    else:
        work["_cap"] = 0.0

    rows = []
    for _, r in work.iterrows():
        rows.append((r["_code"], r["_name"], r["_mkt"], float(r["_cap"]) if pd.notna(r["_cap"]) else 0.0))
    return rows


@st.cache_data(ttl=86400)
def get_kospi_kosdaq_5000b_stocks() -> list[tuple[str, str, str]]:
    collected: list[tuple[str, str, str, float]] = []

    for code, name, mkt, cap_rank in FALLBACK_STOCKS:
        collected.append((code, name, mkt, float(MIN_CAP_KRW) * 10.0 + float(cap_rank) * 1e9))

    try:
        krx = fdr.StockListing("KRX")
        for code, name, mkt, cap in _parse_market_df(krx, "KRX"):
            u_mkt = mkt.upper()
            if "KOSPI" in u_mkt or "KOSDAQ" in u_mkt or u_mkt in ("STK", "KSQ", "KRX"):
                mkt_norm = "KOSDAQ" if ("KOSDAQ" in u_mkt or "KSQ" in u_mkt) else "KOSPI"
                collected.append((code, name, mkt_norm, cap))
    except Exception:
        pass

    for mkt_name in ["KOSPI", "KOSDAQ"]:
        try:
            mdf = fdr.StockListing(mkt_name)
            for code, name, mkt, cap in _parse_market_df(mdf, mkt_name):
                collected.append((code, name, mkt_name, cap))
        except Exception:
            pass

    collected.sort(key=lambda x: x[3], reverse=True)
    deduped: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for code, name, mkt, _ in collected:
        if code not in seen:
            seen.add(code)
            mkt_short = "KOSPI" if "KOSPI" in mkt.upper() else ("KOSDAQ" if "KOSDAQ" in mkt.upper() else mkt)
            deduped.append((code, name, mkt_short))
    return deduped


@st.cache_data(ttl=3600)
def load_ohlcv(ticker: str, start_str: str, end_str: str) -> pd.DataFrame:
    if not ticker:
        return pd.DataFrame()
    df = fdr.DataReader(ticker, start_str, end_str)
    if df is None or df.empty:
        return pd.DataFrame()
    d = df.copy().rename(
        columns={
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
            "시가": "open",
            "고가": "high",
            "저가": "low",
            "종가": "close",
            "거래량": "volume",
        }
    )
    d.index = pd.to_datetime(d.index)
    return d[["open", "high", "low", "close", "volume"]].dropna().sort_index()


@st.cache_data(ttl=1800)
def build_index_analysis_df(start_str: str, end_str: str) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    req_start_dt = pd.to_datetime(start_str) - timedelta(days=365)
    ks_full = load_ohlcv("KS11", req_start_dt.strftime("%Y-%m-%d"), end_str)
    if ks_full.empty:
        return pd.DataFrame(), pd.DataFrame(), {}

    full = pd.DataFrame(index=ks_full.index)
    full["일자"] = full.index.strftime("%Y-%m-%d")
    full["코스피종가"] = ks_full["close"].round(2)
    full["등락률(%)"] = (ks_full["close"].pct_change() * 100.0).round(2).fillna(0.0)
    full["MA20"] = ks_full["close"].rolling(20).mean().round(2)
    full["MA60"] = ks_full["close"].rolling(60).mean().round(2)
    full["MA150"] = ks_full["close"].rolling(150).mean().round(2)
    full["MA200"] = ks_full["close"].rolling(200).mean().round(2)
    full["거래량"] = ks_full["volume"].fillna(0).astype(np.int64)

    filtered = full[full.index >= pd.to_datetime(start_str)].copy()
    if filtered.empty:
        filtered = full.tail(60).copy()

    peak_close_idx = filtered["코스피종가"].idxmax()
    peak_close_val = float(filtered.loc[peak_close_idx, "코스피종가"])
    peak_close_date = str(filtered.loc[peak_close_idx, "일자"])

    peak_high_series = ks_full.loc[filtered.index, "high"]
    peak_high_idx = peak_high_series.idxmax()
    peak_high_val = float(peak_high_series.loc[peak_high_idx])
    peak_high_date = pd.to_datetime(peak_high_idx).strftime("%Y-%m-%d")

    latest_row_raw = filtered.iloc[-1]
    latest_close = float(latest_row_raw["코스피종가"])
    latest_date = str(latest_row_raw["일자"])
    latest_chg = float(latest_row_raw["등락률(%)"])
    latest_vol = int(latest_row_raw["거래량"])

    dd_from_peak_pt = latest_close - peak_close_val
    dd_from_peak_pct = ((latest_close / peak_close_val) - 1.0) * 100.0 if peak_close_val > 0 else 0.0

    running_max = filtered["코스피종가"].cummax()
    filtered["전고점대비하락률(%)"] = (((filtered["코스피종가"] / running_max) - 1.0) * 100.0).round(2)

    ma_summary_rows = []
    ma_detail_list = []
    for label, col_name in [("MA20", "MA20"), ("MA60", "MA60"), ("MA150", "MA150"), ("MA200", "MA200")]:
        ma_val = latest_row_raw[col_name]
        if pd.notna(ma_val) and float(ma_val) > 0:
            ma_f = float(ma_val)
            diff_pt = latest_close - ma_f
            diff_pct = (latest_close / ma_f - 1.0) * 100.0
            is_above = latest_close >= ma_f
            status_txt = "▲ 상승" if is_above else "▼ 하락"
            ma_summary_rows.append(
                {
                    "이동평균": label,
                    "이평선값": f"{ma_f:,.2f}",
                    "상승/하락": status_txt,
                    "괴리율(%)": f"{diff_pct:+.2f}%",
                    "괴리폭(pt)": f"{diff_pt:+.2f}",
                }
            )
            ma_detail_list.append(
                {
                    "label": label,
                    "val": ma_f,
                    "is_above": is_above,
                    "status": status_txt,
                    "diff_pct": diff_pct,
                    "diff_pt": diff_pt,
                }
            )
        else:
            ma_summary_rows.append(
                {
                    "이동평균": label,
                    "이평선값": "-",
                    "상승/하락": "-",
                    "괴리율(%)": "-",
                    "괴리폭(pt)": "-",
                }
            )
            ma_detail_list.append(
                {
                    "label": label,
                    "val": np.nan,
                    "is_above": None,
                    "status": "-",
                    "diff_pct": np.nan,
                    "diff_pt": np.nan,
                }
            )

    ma_summary_df = pd.DataFrame(ma_summary_rows)

    meta = {
        "latest_date": latest_date,
        "latest_close": latest_close,
        "latest_chg": latest_chg,
        "latest_vol": latest_vol,
        "peak_close_val": peak_close_val,
        "peak_close_date": peak_close_date,
        "peak_high_val": peak_high_val,
        "peak_high_date": peak_high_date,
        "dd_from_peak_pt": dd_from_peak_pt,
        "dd_from_peak_pct": dd_from_peak_pct,
        "ma_details": ma_detail_list,
    }

    return filtered.iloc[::-1].reset_index(drop=True), ma_summary_df, meta


def style_index_table(df_idx: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        chg = float(row.get("등락률(%)", 0.0))
        dd_pct = float(row.get("전고점대비하락률(%)", 0.0))
        styles = [""] * len(row)
        col_list = list(row.index)
        for idx, col_name in enumerate(col_list):
            if col_name == "등락률(%)":
                if chg > 0:
                    styles[idx] = "background-color: rgba(22, 163, 74, 0.22); color: #4ade80; font-weight: 700;"
                elif chg < 0:
                    styles[idx] = "background-color: rgba(220, 38, 38, 0.22); color: #f87171; font-weight: 700;"
            elif col_name == "전고점대비하락률(%)":
                if dd_pct < -10.0:
                    styles[idx] = "background-color: rgba(220, 38, 38, 0.24); color: #f87171; font-weight: 700;"
                elif dd_pct < 0.0:
                    styles[idx] = "color: #fca5a5; font-weight: 600;"
                else:
                    styles[idx] = "color: #4ade80; font-weight: 700;"
        return styles

    fmt_map = {
        "코스피종가": "{:,.2f}",
        "등락률(%)": "{:+.2f}%",
        "MA20": "{:,.2f}",
        "MA60": "{:,.2f}",
        "MA150": "{:,.2f}",
        "MA200": "{:,.2f}",
        "전고점대비하락률(%)": "{:.2f}%",
        "거래량": "{:,.0f}",
    }
    valid_fmt = {k: v for k, v in fmt_map.items() if k in df_idx.columns}
    return df_idx.style.apply(_row_style, axis=1).format(valid_fmt)


@st.cache_data(ttl=1800)
def build_leading_sectors_daily(
    stock_items: list[tuple[str, str, str]],
    start_str: str,
    end_str: str,
    limit_count: int = 60,
    min_turnover_krw: float = LEADER_MIN_TURNOVER_KRW,
    min_chg_pct: float = LEADER_MIN_CHG_PCT,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    hit_rows = []
    for code, name, mkt in stock_items[:limit_count]:
        try:
            sub = load_ohlcv(code, start_str, end_str)
            if sub.empty or len(sub) < 2:
                continue
            prev_c = sub["close"].shift(1)
            chg_pct = (sub["close"] / prev_c - 1.0) * 100.0
            turnover = sub["close"] * sub["volume"]
            cond = (turnover >= float(min_turnover_krw)) & (chg_pct >= float(min_chg_pct))

            matched_idx = sub.index[cond.fillna(False)]
            sec_name = classify_sector(name)
            for dt_idx in matched_idx:
                hit_rows.append(
                    {
                        "DATE": pd.to_datetime(dt_idx).strftime("%Y-%m-%d"),
                        "종목코드": code,
                        "종목명": name,
                        "시장": mkt,
                        "섹터명": sec_name,
                        "등락률(%)": round(float(chg_pct.loc[dt_idx]), 2),
                        "거래대금(억)": int(round(float(turnover.loc[dt_idx]) / 100_000_000.0, 0)),
                        "종가": int(round(float(sub["close"].loc[dt_idx]), 0)),
                    }
                )
        except Exception:
            continue

    if not hit_rows:
        return pd.DataFrame(), pd.DataFrame()

    detail_df = pd.DataFrame(hit_rows).sort_values(["DATE", "거래대금(억)"], ascending=[False, False]).reset_index(drop=True)

    daily_summary_rows = []
    for dt_val, grp in detail_df.groupby("DATE", sort=False):
        sec_counts = grp["섹터명"].value_counts()
        top_sectors = list(sec_counts.items())
        top_sec_name = top_sectors[0][0] if top_sectors else "기타"
        top_sec_stocks = grp[grp["섹터명"] == top_sec_name]["종목명"].value_counts().head(3).to_dict()
        stock_pairs = [f"{k}({v})" for k, v in top_sec_stocks.items()]

        row_dict = {
            "DATE": dt_val,
            "Qty": int(len(grp)),
        }
        for s_idx in range(1, 6):
            if s_idx <= len(top_sectors):
                row_dict[f"주도섹터{s_idx}"] = top_sectors[s_idx - 1][0]
                row_dict[f"빈도{s_idx}"] = int(top_sectors[s_idx - 1][1])
            else:
                row_dict[f"주도섹터{s_idx}"] = ""
                row_dict[f"빈도{s_idx}"] = 0

        row_dict["대표섹터"] = top_sec_name
        row_dict["상위주도주"] = ", ".join(stock_pairs)
        daily_summary_rows.append(row_dict)

    summary_df = pd.DataFrame(daily_summary_rows).sort_values("DATE", ascending=False).reset_index(drop=True)
    return summary_df, detail_df


def compute_kc(df: pd.DataFrame, ema_len: int, atr_len: int, mult: float) -> dict[str, pd.Series]:
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(int(atr_len)).mean()
    mid = df["close"].ewm(span=int(ema_len), adjust=False).mean()
    lower = mid - float(mult) * atr
    upper = mid + float(mult) * atr
    return {"하단선": lower, "중심선": mid, "상단선": upper}


def compute_env(df: pd.DataFrame, period: int, pct: float) -> dict[str, pd.Series]:
    mid = df["close"].rolling(int(period)).mean()
    lower = mid * (1.0 - float(pct) / 100.0)
    upper = mid * (1.0 + float(pct) / 100.0)
    return {"하단선": lower, "중심선": mid, "상단선": upper}


def compute_cci(df: pd.DataFrame, period: int) -> pd.Series:
    tp = (df["high"] + df["low"] + df["close"]) / 3.0
    sma = tp.rolling(int(period)).mean()
    mad = tp.rolling(int(period)).apply(lambda x: np.mean(np.abs(x - np.mean(x))), raw=True)
    return (tp - sma) / (0.015 * mad.replace(0, np.nan))


def eval_single_rule(df: pd.DataFrame, rule: dict) -> tuple[pd.Series, pd.Series, str]:
    indicator = rule.get("indicator", "켈트너채널")
    line_choice = rule.get("line_choice", "하단선")
    action_type = rule.get("action_type", "터치")
    timing = rule.get("timing", "터치 당일 종가")
    price_filter_mode = rule.get("price_filter_mode", "조건 무관")
    limit_price = float(rule.get("limit_price", 0.0))

    if indicator == "켈트너채널":
        kc_ema = int(rule.get("kc_ema", 20))
        kc_atr = int(rule.get("kc_atr", 20))
        kc_mult = float(rule.get("kc_mult", 2.5))
        bands = compute_kc(df, kc_ema, kc_atr, kc_mult)
        line = bands[line_choice]
        param_txt = f"EMA{kc_ema}/ATR{kc_atr}/x{kc_mult:g}"

        if action_type == "터치":
            raw_sig = (df["low"] <= line) & (df["high"] >= line)
        else:
            if line_choice == "상단선":
                raw_sig = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
            elif line_choice == "하단선":
                raw_sig = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
            else:
                cross_up = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
                cross_dn = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
                raw_sig = cross_up | cross_dn
        tag = f"KC({param_txt}, {line_choice})"

    elif indicator == "엔벨로프":
        env_period = int(rule.get("env_period", 20))
        env_pct = float(rule.get("env_pct", 30.0))
        bands = compute_env(df, env_period, env_pct)
        line = bands[line_choice]
        param_txt = f"{env_period}일/{env_pct:g}%"

        if action_type == "터치":
            raw_sig = (df["low"] <= line) & (df["high"] >= line)
        else:
            if line_choice == "상단선":
                raw_sig = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
            elif line_choice == "하단선":
                raw_sig = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
            else:
                cross_up = (df["close"].shift(1) <= line.shift(1)) & (df["close"] > line)
                cross_dn = (df["close"].shift(1) >= line.shift(1)) & (df["close"] < line)
                raw_sig = cross_up | cross_dn
        tag = f"ENV({param_txt}, {line_choice})"

    else:
        cci_period = int(rule.get("cci_period", 20))
        cci_zone = rule.get("cci_zone", "-200 이하")
        cci_series = compute_cci(df, cci_period)

        if cci_zone == "-200 이하":
            zone_mask = cci_series <= -200.0
            cross_mask = (cci_series.shift(1) > -200.0) & (cci_series <= -200.0)
        else:
            zone_mask = cci_series >= 200.0
            cross_mask = (cci_series.shift(1) < 200.0) & (cci_series >= 200.0)

        raw_sig = zone_mask if action_type == "터치" else cross_mask
        tag = f"CCI({cci_period}, {cci_zone}, {line_choice})"

    if timing == "터치 다음날 시가":
        sig = raw_sig.shift(1).fillna(False)
        exec_price = df["open"]
    elif timing == "터치 다음날 종가":
        sig = raw_sig.shift(1).fillna(False)
        exec_price = df["close"]
    else:
        sig = raw_sig.fillna(False)
        exec_price = df["close"]

    pf_txt = ""
    if price_filter_mode == "지정가 이하에서만 체결" and limit_price > 0:
        sig = sig & (exec_price <= limit_price)
        pf_txt = f" [≤{limit_price:,.0f}원]"
    elif price_filter_mode == "지정가 이상에서만 체결" and limit_price > 0:
        sig = sig & (exec_price >= limit_price)
        pf_txt = f" [≥{limit_price:,.0f}원]"

    label = f"{tag} {action_type} → {timing}{pf_txt}"
    return sig.fillna(False), exec_price.fillna(df["close"]), label


def combine_rules(df: pd.DataFrame, rules: list[dict]) -> tuple[pd.Series, pd.Series, str]:
    if not rules:
        return pd.Series(False, index=df.index), df["close"].copy(), ""

    combined = None
    chosen_price = df["close"].copy()
    expr_parts: list[str] = []

    for i, r in enumerate(rules):
        sig, r_price, lbl = eval_single_rule(df, r)
        op = r.get("op", "AND") if i > 0 else ""
        if combined is None:
            combined = sig.copy()
            chosen_price = np.where(sig, r_price, chosen_price)
            expr_parts.append(f"({lbl})")
        else:
            active_here = sig & (~combined if op == "OR" else True)
            chosen_price = np.where(active_here, r_price, chosen_price)
            if op == "OR":
                combined = combined | sig
            else:
                combined = combined & sig
            expr_parts.append(f"{op} ({lbl})")

    return combined.fillna(False), pd.Series(chosen_price, index=df.index), " ".join(expr_parts)


def run_backtest(
    d: pd.DataFrame,
    buy_stages: list[dict],
    sell1_mode: str,
    sell1_signal: pd.Series,
    sell1_exec_price: pd.Series,
    sell1_tp_pct: float,
    sell1_ratio_pct: float,
    sell2_active: bool,
    sell2_mode: str,
    sell2_signal: pd.Series,
    sell2_exec_price: pd.Series,
    sell2_tp_pct: float,
    sell2_sl_pct: float,
    sell2_ratio_pct: float,
    tp_pct: float,
    use_tp: bool,
    sl_pct: float,
    use_sl: bool,
    max_hold_days: int,
    use_max_hold: bool,
    fee_pct: float,
) -> pd.DataFrame:
    if d.empty or not buy_stages:
        return pd.DataFrame()

    rows = d.reset_index()
    date_col = rows.columns[0]
    n = len(rows)
    trades = []

    in_pos = False
    entry_idx = None
    entry_dt = None
    first_entry_price = 0.0
    total_invested = 0.0
    total_shares = 0.0
    next_stage_idx = 0
    buy_tranche_count = 0

    rem_share_ratio = 1.0
    weighted_gross_ret = 0.0
    partial_notes: list[str] = []
    sell1_ref_price: float | None = None

    for i in range(n):
        row = rows.iloc[i]
        dt = pd.to_datetime(row[date_col]).date()
        c = float(row["close"])
        h = float(row["high"])
        l = float(row["low"])

        s1_sig = bool(sell1_signal.iloc[i])
        s1_px = float(sell1_exec_price.iloc[i]) if pd.notna(sell1_exec_price.iloc[i]) and float(sell1_exec_price.iloc[i]) > 0 else c
        s2_sig = bool(sell2_signal.iloc[i]) if sell2_active else False
        s2_px = float(sell2_exec_price.iloc[i]) if (sell2_active and pd.notna(sell2_exec_price.iloc[i]) and float(sell2_exec_price.iloc[i]) > 0) else c

        if not in_pos:
            st0 = buy_stages[0]
            b0_sig = bool(st0["signal"].iloc[i])
            amt0 = float(st0["amount_krw"])
            if b0_sig and amt0 > 0 and i < n - 1:
                px0 = float(st0["exec_price"].iloc[i])
                px0 = px0 if (pd.notna(px0) and px0 > 0) else c
                in_pos = True
                entry_idx = i
                entry_dt = dt
                first_entry_price = px0
                total_invested = amt0
                total_shares = amt0 / px0
                next_stage_idx = 1
                buy_tranche_count = 1
                rem_share_ratio = 1.0
                weighted_gross_ret = 0.0
                partial_notes = []
                sell1_ref_price = None
        else:
            while next_stage_idx < len(buy_stages):
                st_k = buy_stages[next_stage_idx]
                amt_k = float(st_k["amount_krw"])
                if amt_k <= 0:
                    break

                mode_k = st_k.get("mode", "지표 조건으로 매수")
                triggered_k = False
                px_k = c

                if mode_k == "1차 평단가 대비 하락률(%)":
                    drop_pct = abs(float(st_k.get("drop_pct", 5.0)))
                    target_drop_px = first_entry_price * (1.0 - drop_pct / 100.0)
                    if l <= target_drop_px and first_entry_price > 0:
                        triggered_k = True
                        px_k = target_drop_px
                else:
                    if bool(st_k["signal"].iloc[i]):
                        triggered_k = True
                        px_raw = float(st_k["exec_price"].iloc[i])
                        px_k = px_raw if (pd.notna(px_raw) and px_raw > 0) else c

                if triggered_k:
                    added_shares = amt_k / px_k
                    total_invested += amt_k
                    total_shares += added_shares
                    buy_tranche_count += 1
                    next_stage_idx += 1
                else:
                    break

            avg_entry_price = total_invested / total_shares if total_shares > 0 else c
            hold_days = i - entry_idx
            ret_high_pct = (h / avg_entry_price - 1.0) * 100.0
            ret_low_pct = (l / avg_entry_price - 1.0) * 100.0

            s1_tp_hit = (sell1_mode == "무조건 익절 목표로만 매도") and (ret_high_pct >= abs(sell1_tp_pct))
            s1_cond_hit = (sell1_mode == "지표 조건으로 매도") and s1_sig
            s1_triggered = s1_tp_hit or s1_cond_hit

            if use_sl and ret_low_pct <= -abs(sl_pct):
                sl_px = avg_entry_price * (1.0 - abs(sl_pct) / 100.0)
                sl_ret = (sl_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += rem_share_ratio * sl_ret
                reason_str = f"손절(-{abs(sl_pct):.1f}%)" if not partial_notes else f"{'/'.join(partial_notes)}+손절"
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(sl_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False
                continue

            if s1_triggered and rem_share_ratio > 0:
                part1_frac = min(rem_share_ratio, float(sell1_ratio_pct) / 100.0)
                p1_px = (avg_entry_price * (1.0 + abs(sell1_tp_pct) / 100.0)) if s1_tp_hit else s1_px
                p1_ret = (p1_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += part1_frac * p1_ret
                rem_share_ratio = round(rem_share_ratio - part1_frac, 6)
                partial_notes.append(f"1차({part1_frac*100:.0f}%)")
                if sell1_ref_price is None:
                    sell1_ref_price = p1_px

            s2_triggered = False
            p2_px = c
            s2_tag = ""

            if sell2_active and rem_share_ratio > 1e-5 and sell1_ref_price is not None and sell1_ref_price > 0:
                if sell2_mode == "1차 매도가 대비 익절/손절(%)":
                    s2_tp_target_px = sell1_ref_price * (1.0 + abs(sell2_tp_pct) / 100.0)
                    s2_sl_target_px = sell1_ref_price * (1.0 - abs(sell2_sl_pct) / 100.0)
                    if h >= s2_tp_target_px:
                        s2_triggered = True
                        p2_px = s2_tp_target_px
                        s2_tag = f"2차익절(+{abs(sell2_tp_pct):.1f}%)"
                    elif l <= s2_sl_target_px:
                        s2_triggered = True
                        p2_px = s2_sl_target_px
                        s2_tag = f"2차손절(-{abs(sell2_sl_pct):.1f}%)"
                elif sell2_mode == "무조건 익절 목표로만 매도":
                    s2_tp_target_px = sell1_ref_price * (1.0 + abs(sell2_tp_pct) / 100.0)
                    if h >= s2_tp_target_px:
                        s2_triggered = True
                        p2_px = s2_tp_target_px
                        s2_tag = f"2차익절(+{abs(sell2_tp_pct):.1f}%)"
                elif sell2_mode == "지표 조건으로 매도":
                    if s2_sig:
                        s2_triggered = True
                        p2_px = s2_px
                        s2_tag = "2차조건"

            if s2_triggered and rem_share_ratio > 1e-5:
                part2_frac = min(rem_share_ratio, float(sell2_ratio_pct) / 100.0)
                p2_ret = (p2_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += part2_frac * p2_ret
                rem_share_ratio = round(rem_share_ratio - part2_frac, 6)
                partial_notes.append(f"{s2_tag}({part2_frac*100:.0f}%)")

            if rem_share_ratio <= 1e-5:
                final_px = p2_px if s2_triggered else s1_px
                reason_str = " + ".join(partial_notes)
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False
                continue

            final_exit_reason = None
            final_exit_px = c

            if use_tp and ret_high_pct >= abs(tp_pct):
                final_exit_reason = f"익절(+{abs(tp_pct):.1f}%)"
                final_exit_px = avg_entry_price * (1.0 + abs(tp_pct) / 100.0)
            elif use_max_hold and hold_days >= int(max_hold_days):
                final_exit_reason = f"{int(max_hold_days)}일청산"
                final_exit_px = c
            elif i == n - 1:
                final_exit_reason = "기간만료청산"
                final_exit_px = c

            if final_exit_reason is not None:
                rem_ret = (final_exit_px / avg_entry_price - 1.0) * 100.0
                weighted_gross_ret += rem_share_ratio * rem_ret
                reason_str = final_exit_reason if not partial_notes else f"{'/'.join(partial_notes)}+{final_exit_reason}"
                net_pct = round(weighted_gross_ret - float(fee_pct), 2)
                verdict_str = "익절" if net_pct > 0 else ("손절" if net_pct < 0 else "본전")
                trades.append(
                    {
                        "판정": verdict_str,
                        "진입일": entry_dt,
                        "매수차수": f"{buy_tranche_count}차",
                        "투자금액(원)": int(round(total_invested, 0)),
                        "평균진입가": round(avg_entry_price, 0),
                        "청산일": dt,
                        "청산가": round(final_exit_px, 0),
                        "보유기간(일)": int(max(hold_days, 1)),
                        "청산사유": reason_str,
                        "손익률(%)": net_pct,
                    }
                )
                in_pos = False

    return pd.DataFrame(trades)


def style_trades_table(df_trades: pd.DataFrame):
    def _row_style(row: pd.Series) -> list[str]:
        verdict = str(row.get("판정", ""))
        pnl = float(row.get("손익률(%)", 0.0))
        is_profit = (verdict == "익절") or (verdict != "손절" and pnl > 0)
        is_loss = (verdict == "손절") or (verdict != "익절" and pnl < 0)

        styles = [""] * len(row)
        col_list = list(row.index)
        for idx, col_name in enumerate(col_list):
            if col_name in ("판정", "손익률(%)"):
                if is_profit:
                    styles[idx] = (
                        "background-color: rgba(22, 163, 74, 0.24); "
                        "color: #4ade80; font-weight: 700;"
                    )
                elif is_loss:
                    styles[idx] = (
                        "background-color: rgba(220, 38, 38, 0.24); "
                        "color: #f87171; font-weight: 700;"
                    )
        return styles

    return (
        df_trades.style.apply(_row_style, axis=1)
        .format(
            {
                "투자금액(원)": "{:,.0f}",
                "평균진입가": "{:,.0f}",
                "청산가": "{:,.0f}",
                "보유기간(일)": "{:.0f}",
                "손익률(%)": "{:+.2f}%",
            }
        )
    )


def calc_metrics(trades_df: pd.DataFrame) -> dict[str, float | int]:
    if trades_df.empty:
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

    total_trades = len(trades_df)
    tp_count = int((trades_df["판정"] == "익절").sum()) if "판정" in trades_df.columns else int((trades_df["손익률(%)"] > 0).sum())
    sl_count = int((trades_df["판정"] == "손절").sum()) if "판정" in trades_df.columns else int((trades_df["손익률(%)"] < 0).sum())
    win_rate = float((trades_df["손익률(%)"] > 0).mean() * 100.0)

    eq = (1.0 + trades_df["손익률(%)"] / 100.0).cumprod()
    cum_ret = float((eq.iloc[-1] - 1.0) * 100.0)
    peak = eq.cummax()
    dd = (eq / peak - 1.0) * 100.0
    mdd = float(dd.min()) if not dd.empty else 0.0

    wins = trades_df.loc[trades_df["손익률(%)"] > 0, "손익률(%)"]
    losses = trades_df.loc[trades_df["손익률(%)"] < 0, "손익률(%)"].abs()
    avg_win = float(wins.mean()) if not wins.empty else 0.0
    avg_loss = float(losses.mean()) if not losses.empty else 0.0
    payoff_ratio = (avg_win / avg_loss) if avg_loss > 0 else (avg_win if avg_win > 0 else 0.0)
    avg_hold = float(trades_df["보유기간(일)"].mean())

    return {
        "total_trades": total_trades,
        "tp_count": tp_count,
        "sl_count": sl_count,
        "win_rate": win_rate,
        "cum_ret": cum_ret,
        "avg_hold": avg_hold,
        "mdd": mdd,
        "payoff_ratio": payoff_ratio,
    }


def render_rule_builder(df: pd.DataFrame, prefix: str, target_key: str, default_price_hint: float) -> tuple[pd.Series, pd.Series, str]:
    c_ind, c_line, c_act = st.columns([1.5, 1.5, 1.5])
    with c_ind:
        ind = st.selectbox(
            "조건 정보 지표 선택",
            ["켈트너채널", "엔벨로프", "CCI"],
            key=f"{prefix}_ind",
        )
    with c_line:
        line_choice = st.selectbox(
            "기준선 선택",
            ["하단선", "중심선", "상단선"],
            key=f"{prefix}_line",
        )
    with c_act:
        action_type = st.selectbox(
            "터치 / 돌파",
            ["터치", "돌파"],
            key=f"{prefix}_act",
        )

    detail_payload: dict = {"indicator": ind, "line_choice": line_choice, "action_type": action_type}

    if ind == "켈트너채널":
        st.markdown("**켈트너채널 세부 정보**")
        p_c1, p_c2, p_c3 = st.columns(3)
        with p_c1:
            kc_ema = st.number_input("EMA 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_ema")
        with p_c2:
            kc_atr = st.number_input("ATR 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_kc_atr")
        with p_c3:
            kc_mult = st.number_input("배수", min_value=0.1, max_value=10.0, value=2.5, step=0.1, key=f"{prefix}_kc_mult")
        detail_payload.update({"kc_ema": int(kc_ema), "kc_atr": int(kc_atr), "kc_mult": float(kc_mult)})

    elif ind == "엔벨로프":
        st.markdown("**엔벨로프 세부 정보**")
        p_e1, p_e2 = st.columns(2)
        with p_e1:
            env_period = st.number_input("엔벨로프 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_env_period")
        with p_e2:
            env_pct = st.number_input("엔벨로프 배수(%)", min_value=0.1, max_value=80.0, value=30.0, step=0.5, key=f"{prefix}_env_pct")
        detail_payload.update({"env_period": int(env_period), "env_pct": float(env_pct)})

    else:
        st.markdown("**CCI 세부 정보**")
        p_i1, p_i2 = st.columns(2)
        with p_i1:
            cci_period = st.number_input("CCI 기간", min_value=2, max_value=240, value=20, step=1, key=f"{prefix}_cci_period")
        with p_i2:
            cci_zone = st.selectbox("신호 방식(-200 이하 / 200 이상)", ["-200 이하", "200 이상"], key=f"{prefix}_cci_zone")
        detail_payload.update({"cci_period": int(cci_period), "cci_zone": cci_zone})

    c_t, c_pf, c_lp, c_op = st.columns([1.6, 1.7, 1.3, 1.1])
    with c_t:
        timing = st.selectbox(
            "실행 시점 선택",
            ["터치 당일 종가", "터치 다음날 시가", "터치 다음날 종가"],
            key=f"{prefix}_timing",
        )
    with c_pf:
        pf_mode = st.selectbox(
            "지정 가격 제한",
            ["조건 무관", "지정가 이하에서만 체결", "지정가 이상에서만 체결"],
            key=f"{prefix}_pf_mode",
        )
    with c_lp:
        lim_price = st.number_input(
            "지정 가격(원)",
            min_value=0.0,
            max_value=10000000.0,
            value=float(round(default_price_hint, 0)),
            step=100.0,
            disabled=(pf_mode == "조건 무관"),
            key=f"{prefix}_lim_price",
        )
    with c_op:
        op = st.selectbox("AND / OR", ["AND", "OR"], key=f"{prefix}_op")

    b1, b2, _ = st.columns([1.2, 1.3, 4.5])
    with b1:
        if st.button("+ 조건 추가", key=f"{prefix}_add_btn", use_container_width=True):
            detail_payload.update(
                {
                    "timing": timing,
                    "price_filter_mode": pf_mode,
                    "limit_price": float(lim_price),
                    "op": op,
                }
            )
            st.session_state[target_key].append(detail_payload)
            st.rerun()
    with b2:
        if st.button("조건 초기화", key=f"{prefix}_clr_btn", use_container_width=True):
            st.session_state[target_key] = []
            st.rerun()

    current_rules = st.session_state[target_key]
    if not current_rules:
        st.caption("추가된 조건이 없습니다.")
        return pd.Series(False, index=df.index), df["close"].copy(), "미설정"

    remove_idx = None
    for idx_r, item in enumerate(current_rules):
        op_prefix = "" if idx_r == 0 else f"**{item.get('op', 'AND')}** · "
        ind_n = item.get("indicator", "")
        if ind_n == "켈트너채널":
            sub_txt = f"EMA {item.get('kc_ema', 20)}, ATR {item.get('kc_atr', 20)}, 배수 {item.get('kc_mult', 2.5):g}"
        elif ind_n == "엔벨로프":
            sub_txt = f"기간 {item.get('env_period', 20)}, 배수 {item.get('env_pct', 30.0):g}%"
        else:
            sub_txt = f"기간 {item.get('cci_period', 20)}, {item.get('cci_zone', '-200 이하')}"

        pf_txt = ""
        if item.get("price_filter_mode") != "조건 무관" and float(item.get("limit_price", 0.0)) > 0:
            pf_txt = f" | {item['price_filter_mode']}({float(item['limit_price']):,.0f}원)"

        line_txt = f" [{item.get('line_choice', '하단선')}]"
        desc = f"{op_prefix}**{ind_n}**{line_txt} ({sub_txt}) {item.get('action_type', '터치')} → *{item.get('timing', '터치 당일 종가')}*{pf_txt}"

        rc1, rc2 = st.columns([7.5, 1.0])
        with rc1:
            st.markdown(f"{idx_r + 1}. {desc}")
        with rc2:
            if st.button("삭제", key=f"{prefix}_del_{idx_r}"):
                remove_idx = idx_r

    if remove_idx is not None:
        st.session_state[target_key].pop(remove_idx)
        st.rerun()

    sig, exec_px_s, expr_str = combine_rules(df, current_rules)
    st.code(expr_str, language=None)
    return sig, exec_px_s, expr_str


def render_buy_tranche(
    df: pd.DataFrame,
    stage_label: str,
    prefix: str,
    target_key: str,
    default_amount_krw: float,
    default_drop_pct: float,
    default_price_hint: float,
    allow_drop_mode: bool = False,
    allow_toggle: bool = False,
    force_disabled: bool = False,
) -> dict:
    if allow_toggle:
        h_title, h_radio = st.columns([1.4, 2.6])
        with h_title:
            st.markdown(f'<p class="lk-inline-title">{stage_label}</p>', unsafe_allow_html=True)
        with h_radio:
            if force_disabled:
                st.radio(
                    f"{stage_label}_toggle",
                    ["사용함", "사용 안함"],
                    index=1,
                    horizontal=True,
                    disabled=True,
                    label_visibility="collapsed",
                    key=f"{prefix}_use_radio_locked",
                )
                return {
                    "enabled": False,
                    "has_rules": False,
                    "mode": "지표 조건으로 매수",
                    "drop_pct": float(default_drop_pct),
                    "amount_krw": 0.0,
                    "signal": pd.Series(False, index=df.index),
                    "exec_price": df["close"].copy(),
                    "summary": "사용 안함",
                }

            use_choice = st.radio(
                f"{stage_label}_toggle",
                ["사용함", "사용 안함"],
                index=0,
                horizontal=True,
                label_visibility="collapsed",
                key=f"{prefix}_use_radio",
            )
            if use_choice == "사용 안함":
                return {
                    "enabled": False,
                    "has_rules": False,
                    "mode": "지표 조건으로 매수",
                    "drop_pct": float(default_drop_pct),
                    "amount_krw": 0.0,
                    "signal": pd.Series(False, index=df.index),
                    "exec_price": df["close"].copy(),
                    "summary": "사용 안함",
                }
    else:
        st.subheader(stage_label)

    if allow_drop_mode:
        m_col, a_col = st.columns([2.2, 1.4])
        with m_col:
            buy_mode = st.radio(
                f"{stage_label} 진입 기준",
                ["지표 조건으로 매수", "1차 평단가 대비 하락률(%)"],
                horizontal=True,
                key=f"{prefix}_mode",
            )
        with a_col:
            amt_krw = st.number_input(
                f"{stage_label} 매수 금액(원)",
                min_value=100_000.0,
                max_value=1_000_000_000.0,
                value=float(default_amount_krw),
                step=500_000.0,
                key=f"{prefix}_amt_krw",
            )
        if buy_mode == "1차 평단가 대비 하락률(%)":
            drop_pct = float(
                st.number_input(
                    f"{stage_label} 하락 기준(%)",
                    min_value=0.1,
                    max_value=90.0,
                    value=float(default_drop_pct),
                    step=0.5,
                    key=f"{prefix}_drop_pct",
                )
            )
            st.caption(f"1차 매수 평단가 대비 **{drop_pct:.1f}%** 하락 시 **{int(amt_krw):,}원** 추가 매수합니다.")
            return {
                "enabled": True,
                "has_rules": True,
                "mode": buy_mode,
                "drop_pct": drop_pct,
                "amount_krw": float(amt_krw),
                "signal": pd.Series(False, index=df.index),
                "exec_price": df["close"].copy(),
                "summary": f"{int(amt_krw):,}원 · 1차 평단가 -{drop_pct:.1f}%",
            }
    else:
        amt_krw = st.number_input(
            f"{stage_label} 매수 금액(원)",
            min_value=100_000.0,
            max_value=1_000_000_000.0,
            value=float(default_amount_krw),
            step=500_000.0,
            key=f"{prefix}_amt_krw",
        )

    sig, exec_px_s, expr_str = render_rule_builder(df, prefix, target_key, default_price_hint)
    has_rules = len(st.session_state[target_key]) > 0
    summary = f"{int(amt_krw):,}원 · {expr_str}" if has_rules else "조건 미추가(대기)"
    return {
        "enabled": True,
        "has_rules": has_rules,
        "mode": "지표 조건으로 매수",
        "drop_pct": float(default_drop_pct),
        "amount_krw": float(amt_krw),
        "signal": sig,
        "exec_price": exec_px_s,
        "summary": summary,
    }


for key_name in ["buy1_rules", "buy2_rules", "buy3_rules", "sell1_rules", "sell2_rules"]:
    if key_name not in st.session_state:
        st.session_state[key_name] = []

if "saved_strategies" not in st.session_state:
    st.session_state["saved_strategies"] = load_strategies_from_disk()

stocks = get_kospi_kosdaq_5000b_stocks()
code_to_name = {c: n for c, n, _ in stocks}
stock_labels = [f"{n} ({c}) · {m}" for c, n, m in stocks]
label_to_code = {f"{n} ({c}) · {m}": c for c, n, m in stocks}
code_to_label = {c: f"{n} ({c}) · {m}" for c, n, m in stocks}
default_label = code_to_label.get("000270", code_to_label.get("005930", stock_labels[0] if stock_labels else ""))
if "stock_search_select" not in st.session_state or st.session_state["stock_search_select"] not in label_to_code:
    st.session_state["stock_search_select"] = default_label

supports_accept_new = "accept_new_options" in inspect.signature(st.selectbox).parameters

tab_index, tab_leaders, tab_backtest = st.tabs(["지수분석", "주도주분석", "백테스트"])

# ---------------------------------------------------------
# 1. 지수분석
# ---------------------------------------------------------
with tab_index:
    idx_side, idx_main = st.columns([1.2, 3.3], gap="large")

    with idx_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">지수분석 사이드 설정</div>', unsafe_allow_html=True)
        idx_start = st.date_input("지수 조회 시작일", value=date(2020, 1, 1), key="idx_start_date")
        idx_end = st.date_input("지수 조회 마감일", value=date.today(), key="idx_end_date")
        idx_rows_n = st.slider("테이블 표시 일수", min_value=10, max_value=120, value=30, step=5, key="idx_rows_slider")
        idx_chart_cols = st.multiselect(
            "차트 표시 항목",
            options=["코스피종가", "MA20", "MA60", "MA150", "MA200"],
            default=["코스피종가", "MA20", "MA60", "MA150", "MA200"],
            key="idx_chart_cols",
        )
        st.markdown("</div>", unsafe_allow_html=True)
        idx_summary_placeholder = st.empty()

    with idx_main:
        st.subheader("지수분석 (KOSPI)")
        idx_df, ma_summary_df, idx_meta = build_index_analysis_df(
            idx_start.strftime("%Y-%m-%d"),
            (idx_end + timedelta(days=1)).strftime("%Y-%m-%d"),
        )
        if not idx_df.empty and idx_meta:
            latest_close_v = float(idx_meta["latest_close"])
            latest_chg_v = float(idx_meta["latest_chg"])
            peak_close_v = float(idx_meta["peak_close_val"])
            peak_close_d = str(idx_meta["peak_close_date"])
            dd_pct_v = float(idx_meta["dd_from_peak_pct"])
            dd_pt_v = float(idx_meta["dd_from_peak_pt"])
            ma_details = idx_meta["ma_details"]

            with idx_summary_placeholder.container():
                dd_cls = "lk-neg" if dd_pct_v < 0 else "lk-pos"
                chg_cls = "lk-pos" if latest_chg_v > 0 else ("lk-neg" if latest_chg_v < 0 else "")

                ma_rows_html = "".join(
                    (
                        f'<div class="lk-ma-mini-row">'
                        f'<span><strong>{md["label"]}</strong> <span class="{"lk-pos" if md["is_above"] else "lk-neg"}">{md["status"]}</span></span>'
                        f'<span class="{"lk-pos" if md["is_above"] else "lk-neg"}"><strong>{md["diff_pct"]:+.2f}%</strong> ({md["diff_pt"]:+.2f}pt)</span>'
                        f'</div>'
                    )
                    if pd.notna(md["diff_pct"])
                    else (
                        f'<div class="lk-ma-mini-row">'
                        f'<span><strong>{md["label"]}</strong></span>'
                        f'<span>-</span>'
                        f'</div>'
                    )
                    for md in ma_details
                )

                card_html = (
                    f'<div class="lk-summary-card">'
                    f'<div class="lk-card-header">지수 요약창 (KOSPI)</div>'
                    f'<div class="lk-meta-row"><strong>기준일:</strong> {idx_meta["latest_date"]}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-buy">최고점</span> {peak_close_v:,.2f}pt ({peak_close_d})</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell1">거래량</span> {int(idx_meta["latest_vol"]):,}주</div>'
                    f'<div class="lk-kpi-grid">'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">코스피 종가</div>'
                    f'<div class="lk-kpi-val">{latest_close_v:,.2f}</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">전일 대비</div>'
                    f'<div class="lk-kpi-val {chg_cls}">{latest_chg_v:+.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box" style="grid-column: span 2;">'
                    f'<div class="lk-kpi-label">전고점 대비 하락률</div>'
                    f'<div class="lk-kpi-val {dd_cls}">{dd_pct_v:.2f}% ({dd_pt_v:+.2f}pt)</div>'
                    f'</div>'
                    f'</div>'
                    f'<div class="lk-ma-mini-list">'
                    f'<div class="lk-kpi-label" style="margin-bottom:5px;">이동평균선 상승/하락 및 괴리율</div>'
                    f'{ma_rows_html}'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(card_html, unsafe_allow_html=True)

            im1, im2, im3, im4 = st.columns(4)
            im1.metric("기준일", str(idx_meta["latest_date"]))
            im2.metric("코스피 종가", f"{latest_close_v:,.2f}", f"{latest_chg_v:+.2f}%")
            im3.metric(
                "전고점 대비 하락률",
                f"{dd_pct_v:.2f}% ({dd_pt_v:+.2f}pt)",
                f"최고점 {peak_close_v:,.2f} ({peak_close_d})",
            )
            im4.metric("거래량", f"{int(idx_meta['latest_vol']):,}")

            st.divider()
            st.subheader("이동평균선 상승/하락 및 괴리율 현황")
            ma_cards_cols = st.columns(4)
            for idx_m, md in enumerate(ma_details):
                with ma_cards_cols[idx_m]:
                    if pd.notna(md["val"]) and pd.notna(md["diff_pct"]):
                        c_cls = "lk-pos" if md["is_above"] else "lk-neg"
                        ma_card_html = (
                            f'<div class="lk-ma-card">'
                            f'<div class="lk-ma-card-title">{md["label"]} · <span class="{c_cls}">{md["status"]}</span></div>'
                            f'<div class="lk-ma-card-val">{md["val"]:,.2f}</div>'
                            f'<div class="lk-ma-card-sub {c_cls}">괴리율 {md["diff_pct"]:+.2f}% ({md["diff_pt"]:+.2f}pt)</div>'
                            f'</div>'
                        )
                        st.markdown(ma_card_html, unsafe_allow_html=True)
                    else:
                        ma_card_empty_html = (
                            f'<div class="lk-ma-card">'
                            f'<div class="lk-ma-card-title">{md["label"]}</div>'
                            f'<div class="lk-ma-card-val">-</div>'
                            f'<div class="lk-ma-card-sub" style="color:#9ba7b4;">데이터 부족</div>'
                            f'</div>'
                        )
                        st.markdown(ma_card_empty_html, unsafe_allow_html=True)

            st.markdown("")
            st.dataframe(ma_summary_df, use_container_width=True, hide_index=True)

            st.divider()
            st.subheader("지수 추이 및 낙폭 시각화")
            v_tab1, v_tab2, v_tab3 = st.tabs(["종가 및 이동평균선", "전고점 대비 낙폭(%)", "이평선 괴리율(%)"])

            with v_tab1:
                if idx_chart_cols:
                    avail_cols = [c for c in idx_chart_cols if c in idx_df.columns]
                    if avail_cols:
                        chart_d = idx_df.iloc[::-1].set_index("일자")[avail_cols]
                        st.line_chart(chart_d)
                else:
                    st.info("표시할 차트 항목을 선택해 주세요.")

            with v_tab2:
                dd_chart_df = idx_df.iloc[::-1].set_index("일자")[["전고점대비하락률(%)"]]
                st.area_chart(dd_chart_df)

            with v_tab3:
                disp_rows = [
                    {"이동평균": md["label"], "괴리율(%)": round(float(md["diff_pct"]), 2)}
                    for md in ma_details
                    if pd.notna(md["diff_pct"])
                ]
                if disp_rows:
                    disp_df = pd.DataFrame(disp_rows).set_index("이동평균")
                    st.bar_chart(disp_df)
                else:
                    st.info("괴리율을 계산할 이동평균 데이터가 부족합니다.")

            st.divider()
            st.subheader("일별 코스피 및 이동평균·낙폭 내역")
            st.dataframe(style_index_table(idx_df.head(int(idx_rows_n))), use_container_width=True, hide_index=True)
        else:
            st.info("선택한 기간의 지수 데이터를 불러오지 못했습니다.")

# ---------------------------------------------------------
# 2. 주도주분석
# ---------------------------------------------------------
with tab_leaders:
    ld_side, ld_main = st.columns([1.15, 3.35], gap="large")

    with ld_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">주도주분석 사이드 설정</div>', unsafe_allow_html=True)
        leader_mkt = st.selectbox("시장 구분", ["전체", "KOSPI", "KOSDAQ"], key="lsa_mkt")
        leader_scan_n = st.slider("스캔 종목 수(시총 상위)", min_value=20, max_value=120, value=60, step=10, key="lsa_scan_n")
        leader_days_back = st.slider("최근 조회 기간(일)", min_value=15, max_value=180, value=60, step=15, key="lsa_days_back")
        leader_turnover_억 = st.number_input("최소 거래대금(억 원)", min_value=100, max_value=10000, value=1000, step=100, key="lsa_turnover_억")
        leader_min_chg = st.number_input("최소 상승률(%)", min_value=1.0, max_value=30.0, value=5.0, step=0.5, key="lsa_min_chg")
        leader_sec_filter = st.selectbox("섹터 필터", ["전체"] + list(SECTOR_KEYWORDS.keys()) + ["기타"], key="lsa_sec_filter")
        st.markdown("</div>", unsafe_allow_html=True)

    with ld_main:
        st.subheader("주도주분석 (LEADING SECTORS ANALYSIS)")
        st.caption(
            f"적용 기준: **거래대금 {int(leader_turnover_억):,}억 원 이상** · **상승률 +{float(leader_min_chg):.1f}% 이상**"
        )
        pool_for_lsa = stocks
        if leader_mkt == "KOSPI":
            pool_for_lsa = [s for s in stocks if s[2] == "KOSPI"]
        elif leader_mkt == "KOSDAQ":
            pool_for_lsa = [s for s in stocks if s[2] == "KOSDAQ"]

        lsa_end = date.today()
        lsa_start = lsa_end - timedelta(days=int(leader_days_back))
        lsa_summary_df, lsa_detail_df = build_leading_sectors_daily(
            pool_for_lsa,
            lsa_start.strftime("%Y-%m-%d"),
            (lsa_end + timedelta(days=1)).strftime("%Y-%m-%d"),
            limit_count=int(leader_scan_n),
            min_turnover_krw=float(leader_turnover_억) * 100_000_000.0,
            min_chg_pct=float(leader_min_chg),
        )

        if not lsa_summary_df.empty:
            st.markdown("**일별 주도섹터 및 주도주 요약**")
            st.dataframe(lsa_summary_df, use_container_width=True, hide_index=True)

            st.markdown("**기간 내 주도 섹터 출현 빈도**")
            st.bar_chart(lsa_detail_df["섹터명"].value_counts().head(10))

            st.markdown("**조건 충족 종목 상세 내역**")
            view_detail = lsa_detail_df.copy()
            if leader_sec_filter != "전체":
                view_detail = view_detail[view_detail["섹터명"] == leader_sec_filter]
            st.dataframe(view_detail, use_container_width=True, hide_index=True)
        else:
            st.info("선택한 조건을 충족하는 주도주 데이터가 없습니다.")

# ---------------------------------------------------------
# 3. 백테스트
# ---------------------------------------------------------
with tab_backtest:
    bt_side, bt_main = st.columns([1.2, 3.3], gap="large")

    with bt_side:
        st.markdown('<div class="lk-side-panel"><div class="lk-side-title">백테스트 사이드 설정</div>', unsafe_allow_html=True)
        st.caption(f"시총 5,000억+ 조회 종목: **{len(stocks)}개**")

        if supports_accept_new:
            raw_choice = st.selectbox(
                "종목명 검색",
                options=stock_labels,
                key="stock_search_select",
                accept_new_options=True,
                help="클릭 후 지우지 않고 바로 글자를 입력해 검색하거나, 목록을 내려서 선택할 수 있습니다.",
            )
            chosen_str = str(raw_choice or "").strip()
            if chosen_str in label_to_code:
                ticker = label_to_code[chosen_str]
                stock_name = code_to_name.get(ticker, ticker)
            else:
                q_low = chosen_str.lower()
                matched_labels = [lbl for lbl in stock_labels if q_low and q_low in lbl.lower()]
                if matched_labels:
                    picked = matched_labels[0]
                    ticker = label_to_code[picked]
                    stock_name = code_to_name.get(ticker, ticker)
                elif chosen_str.isdigit() and len(chosen_str) == 6:
                    ticker = chosen_str
                    stock_name = code_to_name.get(ticker, ticker)
                else:
                    ticker = label_to_code.get(default_label, "000270")
                    stock_name = code_to_name.get(ticker, ticker)
        else:
            filter_txt = st.text_input(
                "종목명 / 코드 빠른 필터",
                value="",
                placeholder="예: 에코프로, 포스코홀딩스, 086520",
                key="stock_quick_filter",
            ).strip()
            q_low = filter_txt.lower()
            view_labels = [lbl for lbl in stock_labels if q_low in lbl.lower()] if q_low else stock_labels
            if not view_labels:
                view_labels = stock_labels
            picked_lbl = st.selectbox("종목명 검색", options=view_labels, key="stock_search_select")
            ticker = label_to_code.get(picked_lbl, "000270")
            stock_name = code_to_name.get(ticker, ticker)

        col_d1, col_d2 = st.columns(2)
        with col_d1:
            start_date = st.date_input("시작일", value=date(2020, 1, 1), key="bt_start_date")
        with col_d2:
            end_date = st.date_input("마감일", value=date.today(), key="bt_end_date")

        fee_pct = st.number_input("왕복 거래비용(%)", min_value=0.0, max_value=5.0, value=0.20, step=0.05, key="bt_fee_pct")
        st.markdown("</div>", unsafe_allow_html=True)
        bt_summary_placeholder = st.empty()

    with bt_main:
        with st.expander("매수 · 매도 전략 저장 / 불러오기", expanded=True):
            saved_map = st.session_state["saved_strategies"]
            saved_names = sorted(list(saved_map.keys()))

            sc1, sc2, sc3 = st.columns([2.2, 1.0, 1.0])
            with sc1:
                new_strat_name = st.text_input(
                    "저장할 전략 이름",
                    value="",
                    placeholder="예: KC20하단_분할매수_10익절",
                    key="new_strategy_name_input",
                ).strip()
            with sc2:
                st.write("")
                st.write("")
                if st.button("현재 전략 저장", key="save_strategy_btn", use_container_width=True):
                    target_n = new_strat_name or f"전략_{len(saved_names) + 1}"
                    saved_map[target_n] = {
                        "buy1_rules": list(st.session_state["buy1_rules"]),
                        "buy2_rules": list(st.session_state["buy2_rules"]),
                        "buy3_rules": list(st.session_state["buy3_rules"]),
                        "sell1_rules": list(st.session_state["sell1_rules"]),
                        "sell2_rules": list(st.session_state["sell2_rules"]),
                        "buy1_amt_krw": float(st.session_state.get("buy1_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy2_use_radio": st.session_state.get("buy2_use_radio", "사용함"),
                        "buy2_mode": st.session_state.get("buy2_mode", "지표 조건으로 매수"),
                        "buy2_amt_krw": float(st.session_state.get("buy2_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy2_drop_pct": float(st.session_state.get("buy2_drop_pct", 5.0)),
                        "buy3_use_radio": st.session_state.get("buy3_use_radio", "사용함"),
                        "buy3_mode": st.session_state.get("buy3_mode", "지표 조건으로 매수"),
                        "buy3_amt_krw": float(st.session_state.get("buy3_amt_krw", DEFAULT_BUY_AMT_KRW)),
                        "buy3_drop_pct": float(st.session_state.get("buy3_drop_pct", 10.0)),
                        "sell1_mode": st.session_state.get("sell1_mode", "무조건 익절 목표로만 매도"),
                        "sell1_ratio_25": int(st.session_state.get("sell1_ratio_25", 100)),
                        "sell1_tp_only": float(st.session_state.get("sell1_tp_only", 5.2)),
                        "sell2_use_radio": st.session_state.get("sell2_use_radio", "사용 안함"),
                        "sell2_mode": st.session_state.get("sell2_mode", "무조건 익절 목표로만 매도"),
                        "sell2_ratio_25": int(st.session_state.get("sell2_ratio_25", 50)),
                        "sell2_tp_only": float(st.session_state.get("sell2_tp_only", 10.0)),
                        "sell2_sl_only": float(st.session_state.get("sell2_sl_only", 5.0)),
                        "bt_use_tp": bool(st.session_state.get("bt_use_tp", True)),
                        "bt_tp_pct": float(st.session_state.get("bt_tp_pct", 5.2)),
                        "bt_use_sl": bool(st.session_state.get("bt_use_sl", True)),
                        "bt_sl_pct": float(st.session_state.get("bt_sl_pct", 10.0)),
                        "bt_use_max_hold": bool(st.session_state.get("bt_use_max_hold", True)),
                        "bt_max_hold": int(st.session_state.get("bt_max_hold", 10)),
                    }
                    st.session_state["saved_strategies"] = saved_map
                    save_strategies_to_disk(saved_map)
                    st.success(f"'{target_n}' 전략을 저장했습니다.")
                    st.rerun()
            with sc3:
                st.write("")
                st.write("")
                if saved_names:
                    st.download_button(
                        label="전략 JSON 내보내기",
                        data=json.dumps(saved_map, ensure_ascii=False, indent=2).encode("utf-8"),
                        file_name="lk_saved_strategies.json",
                        mime="application/json",
                        use_container_width=True,
                    )

            if saved_names:
                lc1, lc2, lc3 = st.columns([2.2, 1.0, 1.0])
                with lc1:
                    picked_strat = st.selectbox("저장된 전략 선택", options=saved_names, key="load_strategy_select")
                with lc2:
                    st.write("")
                    st.write("")
                    if st.button("전략 불러오기", key="load_strategy_btn", use_container_width=True):
                        payload = saved_map.get(picked_strat, {})
                        for r_key in ["buy1_rules", "buy2_rules", "buy3_rules", "sell1_rules", "sell2_rules"]:
                            st.session_state[r_key] = list(payload.get(r_key, []))
                        for w_key in [
                            "buy1_amt_krw",
                            "buy2_use_radio",
                            "buy2_mode",
                            "buy2_amt_krw",
                            "buy2_drop_pct",
                            "buy3_use_radio",
                            "buy3_mode",
                            "buy3_amt_krw",
                            "buy3_drop_pct",
                            "sell1_mode",
                            "sell1_ratio_25",
                            "sell1_tp_only",
                            "sell2_use_radio",
                            "sell2_mode",
                            "sell2_ratio_25",
                            "sell2_tp_only",
                            "sell2_sl_only",
                            "bt_use_tp",
                            "bt_tp_pct",
                            "bt_use_sl",
                            "bt_sl_pct",
                            "bt_use_max_hold",
                            "bt_max_hold",
                        ]:
                            if w_key in payload:
                                st.session_state[w_key] = payload[w_key]
                        st.success(f"'{picked_strat}' 전략을 불러왔습니다.")
                        st.rerun()
                with lc3:
                    st.write("")
                    st.write("")
                    if st.button("선택 전략 삭제", key="del_strategy_btn", use_container_width=True):
                        saved_map.pop(picked_strat, None)
                        st.session_state["saved_strategies"] = saved_map
                        save_strategies_to_disk(saved_map)
                        st.rerun()

        df_raw = load_ohlcv(ticker, start_date.strftime("%Y-%m-%d"), (end_date + timedelta(days=1)).strftime("%Y-%m-%d"))
        if df_raw.empty:
            st.warning("종목 데이터를 불러오지 못했습니다. 종목과 시작일·마감일을 확인해 주세요.")
        else:
            df = df_raw.copy()
            display_name = stock_name if stock_name else ticker
            latest_close = float(df["close"].iloc[-1])
            st.caption(f"대상 종목: **{display_name} ({ticker})** | 기간: **{start_date} ~ {end_date}** | 데이터: **{len(df)}거래일**")

            sub_tab_buy, sub_tab_sell = st.tabs(["매수 기준", "매도 기준"])

            with sub_tab_buy:
                b1_info = render_buy_tranche(
                    df,
                    "1차 매수",
                    "buy1",
                    "buy1_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=5.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=False,
                    allow_toggle=False,
                    force_disabled=False,
                )
                st.divider()
                b2_info = render_buy_tranche(
                    df,
                    "2차 매수",
                    "buy2",
                    "buy2_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=5.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=True,
                    allow_toggle=True,
                    force_disabled=False,
                )
                st.divider()
                b3_info = render_buy_tranche(
                    df,
                    "3차 매수",
                    "buy3",
                    "buy3_rules",
                    default_amount_krw=DEFAULT_BUY_AMT_KRW,
                    default_drop_pct=10.0,
                    default_price_hint=latest_close,
                    allow_drop_mode=True,
                    allow_toggle=True,
                    force_disabled=(not b2_info["enabled"]),
                )

            active_buy_stages: list[dict] = []
            if b1_info["has_rules"]:
                active_buy_stages.append(b1_info)
                if b2_info["enabled"] and b2_info["has_rules"]:
                    active_buy_stages.append(b2_info)
                    if b3_info["enabled"] and b3_info["has_rules"]:
                        active_buy_stages.append(b3_info)

            with sub_tab_sell:
                st.subheader("1차 매도")
                s1_mode_col, s1_ratio_col = st.columns([3.0, 1.5])
                with s1_mode_col:
                    sell1_mode = st.radio(
                        "1차 매도 실행 방식",
                        ["무조건 익절 목표로만 매도", "지표 조건으로 매도"],
                        index=0,
                        horizontal=True,
                        key="sell1_mode",
                    )
                with s1_ratio_col:
                    sell2_pre_choice = st.session_state.get("sell2_use_radio", "사용 안함")
                    if sell2_pre_choice != "사용함":
                        sell1_ratio_pct = 100
                        st.selectbox(
                            "1차 매도 비중",
                            options=[100],
                            index=0,
                            format_func=lambda v: f"{v}% (자동)",
                            disabled=True,
                            key="sell1_ratio_locked_100",
                        )
                    else:
                        sell1_ratio_pct = int(
                            st.selectbox(
                                "1차 매도 비중",
                                options=[25, 50, 75],
                                index=1,
                                format_func=lambda v: f"{v}%",
                                key="sell1_ratio_25",
                            )
                        )

                if sell1_mode == "무조건 익절 목표로만 매도":
                    sell1_tp_pct = float(
                        st.number_input(
                            "1차 매도 익절 목표(%)",
                            min_value=0.1,
                            max_value=200.0,
                            value=5.2,
                            step=0.1,
                            key="sell1_tp_only",
                        )
                    )
                    sell1_sig = pd.Series(False, index=df.index)
                    sell1_exec_px = df["close"].copy()
                    sell1_expr = f"무조건 익절 +{sell1_tp_pct:.1f}% ({sell1_ratio_pct}%)"
                else:
                    sell1_tp_pct = 5.2
                    sell1_sig, sell1_exec_px, s1_rule_str = render_rule_builder(df, "sell1", "sell1_rules", latest_close)
                    sell1_expr = f"[{sell1_ratio_pct}%] {s1_rule_str}" if s1_rule_str != "미설정" else "미설정"

                st.divider()
                s2_h_title, s2_h_radio = st.columns([1.4, 2.6])
                with s2_h_title:
                    st.markdown('<p class="lk-inline-title">2차 매도</p>', unsafe_allow_html=True)
                with s2_h_radio:
                    sell2_use = st.radio(
                        "2차 매도 사용 여부",
                        ["사용 안함", "사용함"],
                        index=0,
                        horizontal=True,
                        label_visibility="collapsed",
                        key="sell2_use_radio",
                    )
                sell2_is_active = sell2_use == "사용함"

                if not sell2_is_active:
                    sell2_mode = "무조건 익절 목표로만 매도"
                    sell2_sig = pd.Series(False, index=df.index)
                    sell2_exec_px = df["close"].copy()
                    sell2_tp_pct = 10.0
                    sell2_sl_pct = 5.0
                    sell2_ratio_pct = 0
                    sell2_expr = "사용 안함 (1차 100% 청산)"
                else:
                    sell2_ratio_pct = 100 - int(sell1_ratio_pct)
                    st.caption(f"1차 매도가 기준 남은 **{sell2_ratio_pct}%** 물량 익절/손절 목표")

                    s2_m_col, s2_tp_col, s2_sl_col = st.columns([2.0, 1.3, 1.3])
                    with s2_m_col:
                        sell2_mode = st.radio(
                            "2차 매도 실행 방식",
                            ["1차 매도가 대비 익절/손절(%)", "무조건 익절 목표로만 매도", "지표 조건으로 매도"],
                            index=0,
                            horizontal=False,
                            key="sell2_mode",
                        )
                    with s2_tp_col:
                        sell2_tp_pct = float(
                            st.number_input(
                                "2차 익절 목표(1차 매도가 대비 +%)",
                                min_value=0.1,
                                max_value=200.0,
                                value=5.0,
                                step=0.1,
                                disabled=(sell2_mode == "지표 조건으로 매도"),
                                key="sell2_tp_only",
                            )
                        )
                    with s2_sl_col:
                        sell2_sl_pct = float(
                            st.number_input(
                                "2차 손절 목표(1차 매도가 대비 -%)",
                                min_value=0.1,
                                max_value=90.0,
                                value=3.0,
                                step=0.1,
                                disabled=(sell2_mode != "1차 매도가 대비 익절/손절(%)"),
                                key="sell2_sl_only",
                            )
                        )

                    if sell2_mode == "1차 매도가 대비 익절/손절(%)":
                        sell2_sig = pd.Series(False, index=df.index)
                        sell2_exec_px = df["close"].copy()
                        sell2_expr = f"1차매도가 기준 익절 +{sell2_tp_pct:.1f}% / 손절 -{sell2_sl_pct:.1f}% ({sell2_ratio_pct}%)"
                    elif sell2_mode == "무조건 익절 목표로만 매도":
                        sell2_sig = pd.Series(False, index=df.index)
                        sell2_exec_px = df["close"].copy()
                        sell2_expr = f"1차매도가 기준 익절 +{sell2_tp_pct:.1f}% ({sell2_ratio_pct}%)"
                    else:
                        sell2_sig, sell2_exec_px, s2_rule_str = render_rule_builder(df, "sell2", "sell2_rules", latest_close)
                        sell2_expr = f"[{sell2_ratio_pct}%] {s2_rule_str}" if s2_rule_str != "미설정" else "미설정"

                st.divider()
                p1, p2, p3 = st.columns(3)
                with p1:
                    use_tp = st.checkbox("익절 목표 사용", value=True, key="bt_use_tp")
                    tp_pct = st.number_input("익절 기준(%)", min_value=0.1, max_value=200.0, value=5.2, step=0.1, disabled=not use_tp, key="bt_tp_pct")
                with p2:
                    use_sl = st.checkbox("손절 기준 사용", value=True, key="bt_use_sl")
                    sl_pct = st.number_input("손절 기준(%)", min_value=0.1, max_value=90.0, value=10.0, step=0.5, disabled=not use_sl, key="bt_sl_pct")
                with p3:
                    use_max_hold = st.checkbox("최대 보유기간 사용", value=True, key="bt_use_max_hold")
                    max_hold_days = st.number_input("최대 보유일(거래일)", min_value=1, max_value=240, value=10, step=1, disabled=not use_max_hold, key="bt_max_hold")

            trades_df = run_backtest(
                df,
                buy_stages=active_buy_stages,
                sell1_mode=sell1_mode,
                sell1_signal=sell1_sig,
                sell1_exec_price=sell1_exec_px,
                sell1_tp_pct=float(sell1_tp_pct),
                sell1_ratio_pct=float(sell1_ratio_pct),
                sell2_active=sell2_is_active,
                sell2_mode=sell2_mode,
                sell2_signal=sell2_sig,
                sell2_exec_price=sell2_exec_px,
                sell2_tp_pct=float(sell2_tp_pct),
                sell2_sl_pct=float(sell2_sl_pct),
                sell2_ratio_pct=float(sell2_ratio_pct),
                tp_pct=float(tp_pct),
                use_tp=bool(use_tp),
                sl_pct=float(sl_pct),
                use_sl=bool(use_sl),
                max_hold_days=int(max_hold_days),
                use_max_hold=bool(use_max_hold),
                fee_pct=float(fee_pct),
            )

            metrics = calc_metrics(trades_df)
            total_trades = int(metrics["total_trades"])
            tp_count = int(metrics["tp_count"])
            sl_count = int(metrics["sl_count"])
            win_rate = float(metrics["win_rate"])
            cum_ret = float(metrics["cum_ret"])
            avg_hold = float(metrics["avg_hold"])
            mdd_val = float(metrics["mdd"])
            payoff_val = float(metrics["payoff_ratio"])

            buy_summary_parts = [f"1차: {b1_info['summary']}"]
            if b1_info["has_rules"]:
                if b2_info["enabled"] and b2_info["has_rules"]:
                    buy_summary_parts.append(f"2차: {b2_info['summary']}")
                    if b3_info["enabled"] and b3_info["has_rules"]:
                        buy_summary_parts.append(f"3차: {b3_info['summary']}")
            buy_summary_html = " / ".join(buy_summary_parts)

            exit_extras = []
            if use_tp:
                exit_extras.append(f"익절 +{tp_pct:.1f}%")
            if use_sl:
                exit_extras.append(f"손절 -{sl_pct:.1f}%")
            if use_max_hold:
                exit_extras.append(f"최대 {int(max_hold_days)}일")
            extra_txt = " / ".join(exit_extras) if exit_extras else "제한 없음"

            ret_cls = "lk-pos" if cum_ret > 0 else ("lk-neg" if cum_ret < 0 else "")
            win_cls = "lk-gold" if win_rate >= 50 else ""
            mdd_cls = "lk-neg" if mdd_val < 0 else ""

            with bt_summary_placeholder.container():
                bt_card_html = (
                    f'<div class="lk-summary-card">'
                    f'<div class="lk-card-header">결과 요약창</div>'
                    f'<div class="lk-meta-row"><strong>종목명:</strong> {display_name} ({ticker})</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-buy">매수</span> {buy_summary_html}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell1">1차매도</span> {sell1_expr}</div>'
                    f'<div class="lk-meta-row"><span class="lk-badge-sell2">2차매도</span> {sell2_expr}</div>'
                    f'<div class="lk-meta-row" style="color:#9ba7b4; font-size:0.79rem;">공통 청산: {extra_txt}</div>'
                    f'<div class="lk-kpi-grid">'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">총거래횟수</div>'
                    f'<div class="lk-kpi-val">{total_trades}회</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">승률</div>'
                    f'<div class="lk-kpi-val {win_cls}">{win_rate:.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">누적수익률</div>'
                    f'<div class="lk-kpi-val {ret_cls}">{cum_ret:+.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">MDD</div>'
                    f'<div class="lk-kpi-val {mdd_cls}">{mdd_val:.2f}%</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">평균 보유기간</div>'
                    f'<div class="lk-kpi-val">{avg_hold:.1f}일</div>'
                    f'</div>'
                    f'<div class="lk-kpi-box">'
                    f'<div class="lk-kpi-label">손익비</div>'
                    f'<div class="lk-kpi-val">{payoff_val:.2f}</div>'
                    f'</div>'
                    f'</div>'
                    f'</div>'
                )
                st.markdown(bt_card_html, unsafe_allow_html=True)

            st.divider()
            st.subheader("백테스트 결과 요약")
            m1, m2, m3, m4, m5, m6, m7, m8 = st.columns(8)
            m1.metric("총 거래 횟수", f"{total_trades}회")
            m2.metric("익절 횟수", f"{tp_count}회")
            m3.metric("손절 횟수", f"{sl_count}회")
            m4.metric("승률", f"{win_rate:.2f}%")
            m5.metric("누적 손익률", f"{cum_ret:+.2f}%")
            m6.metric("MDD", f"{mdd_val:.2f}%")
            m7.metric("평균 보유기간", f"{avg_hold:.1f}일")
            m8.metric("손익비", f"{payoff_val:.2f}")

            st.divider()
            st.subheader("차트")
            chart_tab1, chart_tab2 = st.tabs(["누적 손익률 추이", "종가 및 매수/매도 타점"])

            with chart_tab1:
                if not trades_df.empty:
                    eq_df = pd.DataFrame(
                        {
                            "거래순번": range(1, len(trades_df) + 1),
                            "누적손익률(%)": ((1.0 + trades_df["손익률(%)"] / 100.0).cumprod() - 1.0) * 100.0,
                        }
                    ).set_index("거래순번")
                    st.line_chart(eq_df)
                else:
                    st.info("표시할 거래 손익 데이터가 없습니다.")

            with chart_tab2:
                sub_df = df.tail(240).copy()
                plot_frame = pd.DataFrame({"종가": sub_df["close"]}, index=sub_df.index)

                all_active_rules = (
                    st.session_state["buy1_rules"]
                    + st.session_state["buy2_rules"]
                    + st.session_state["buy3_rules"]
                    + st.session_state["sell1_rules"]
                    + st.session_state["sell2_rules"]
                )
                for r in reversed(all_active_rules):
                    if r.get("indicator") == "켈트너채널":
                        kc_b = compute_kc(sub_df, int(r.get("kc_ema", 20)), int(r.get("kc_atr", 20)), float(r.get("kc_mult", 2.5)))
                        plot_frame["KC 상단"] = kc_b["상단선"]
                        plot_frame["KC 중심"] = kc_b["중심선"]
                        plot_frame["KC 하단"] = kc_b["하단선"]
                        break
                for r in reversed(all_active_rules):
                    if r.get("indicator") == "엔벨로프":
                        env_b = compute_env(sub_df, int(r.get("env_period", 20)), float(r.get("env_pct", 30.0)))
                        plot_frame["ENV 상단"] = env_b["상단선"]
                        plot_frame["ENV 하단"] = env_b["하단선"]
                        break

                if not trades_df.empty:
                    buy_markers = pd.Series(np.nan, index=sub_df.index)
                    sell_markers = pd.Series(np.nan, index=sub_df.index)
                    for _, tr in trades_df.iterrows():
                        edt = pd.to_datetime(tr["진입일"])
                        xdt = pd.to_datetime(tr["청산일"])
                        if edt in buy_markers.index:
                            buy_markers.loc[edt] = float(tr["평균진입가"])
                        if xdt in sell_markers.index:
                            sell_markers.loc[xdt] = float(tr["청산가"])
                    if buy_markers.notna().any():
                        plot_frame["매수 타점(▲)"] = buy_markers
                    if sell_markers.notna().any():
                        plot_frame["청산 타점(▼)"] = sell_markers

                st.line_chart(plot_frame)

            st.divider()
            st.subheader("상세 거래 내역")
            if not trades_df.empty:
                f_col1, f_col2 = st.columns([1.4, 2.6])
                with f_col1:
                    verdict_opts = ["전체", "익절", "손절"]
                    picked_verdict = st.selectbox("판정 필터", options=verdict_opts, key="trade_verdict_filter")
                with f_col2:
                    reasons = sorted(trades_df["청산사유"].astype(str).unique().tolist())
                    selected_reasons = st.multiselect("청산사유 필터", options=reasons, default=reasons, key="trade_reason_filter")

                filtered_trades = trades_df.copy()
                if picked_verdict != "전체":
                    filtered_trades = filtered_trades[filtered_trades["판정"] == picked_verdict]
                if selected_reasons:
                    filtered_trades = filtered_trades[filtered_trades["청산사유"].astype(str).isin(selected_reasons)]

                st.dataframe(style_trades_table(filtered_trades), use_container_width=True, hide_index=True)

                csv_bytes = filtered_trades.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    label="상세 거래 내역 CSV 다운로드",
                    data=csv_bytes,
                    file_name=f"lk_backtest_{ticker}_{start_date}_{end_date}.csv",
                    mime="text/csv",
                )
            else:
                st.info("현재 조건으로 발생한 거래 내역이 없습니다.")
