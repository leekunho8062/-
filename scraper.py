#!/usr/bin/env python3
"""
국내·국제 주요 줄넘기 협회 및 연맹 10곳 대회 공지 자동 수집 스크립트
대상: WSRF, KRSA, PJRM, KROPE, MUSIC, IJRU, KRF, KOREA_ROPE, KSSA, AJRU
- 기존 competitions.json을 유지하면서 새로 발견된 대회 공지만 안전하게 병합합니다.
- 한 사이트가 응답하지 않거나 구조가 달라도 나머지 협회 수집을 계속 진행합니다.
- 한국 표준시(KST, UTC+9) 기준으로 updatedAt 및 noticeDate를 기록합니다.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

KST = timezone(timedelta(hours=9))
DATA_FILE = Path(__file__).parent / "competitions.json"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en-US;q=0.8,en;q=0.7",
}
TIMEOUT = 15

MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6,
    "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}

COMP_KEYWORDS = (
    "대회", "선수권", "선발전", "왕중왕", "페스티벌", "챔피언십", "오픈",
    "컵", "한마당", "championship", "open", "cup", "trials", "invitational",
)


def today_kst() -> str:
    return datetime.now(KST).strftime("%Y-%m-%d")


def now_kst_iso() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def load_existing() -> List[Dict]:
    if not DATA_FILE.exists():
        return []
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            return raw.get("competitions", [])
        if isinstance(raw, list):
            return raw
    except Exception as exc:
        print(f"[WARN] 기존 JSON 로드 실패: {exc}")
    return []


def has_comp_keyword(text: str) -> bool:
    low = text.lower()
    return any(k in low for k in COMP_KEYWORDS)


def _valid_date_str(y: int, mo: int, d: int) -> str:
    try:
        return date(y, mo, d).isoformat()
    except ValueError:
        return ""


def extract_date(text: str) -> str:
    """텍스트에서 YYYY-MM-DD, YYYY. M. D, 영문 월/일 형식의 유효한 달력 날짜 추출"""
    m = re.search(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})", text)
    if m:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return _valid_date_str(y, mo, d)

    # 예: 30 April 2027 / 27 June 2027
    m_en1 = re.search(
        r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(20\d{2})\b",
        text,
        re.I,
    )
    if m_en1:
        d, mo_s, y = int(m_en1.group(1)), m_en1.group(2).lower(), int(m_en1.group(3))
        return _valid_date_str(y, MONTH_MAP[mo_s], d)

    # 예: April 30, 2027
    m_en2 = re.search(
        r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+(\d{1,2}),?\s+(20\d{2})\b",
        text,
        re.I,
    )
    if m_en2:
        mo_s, d, y = m_en2.group(1).lower(), int(m_en2.group(2)), int(m_en2.group(3))
        return _valid_date_str(y, MONTH_MAP[mo_s], d)

    return ""


def infer_format(text: str) -> str:
    if "혼합" in text or ("온라인" in text and "오프라인" in text):
        return "혼합"
    if "온라인" in text or "online" in text.lower() or "virtual" in text.lower():
        return "온라인"
    return "오프라인"


def get_soup(url: str) -> Optional[BeautifulSoup]:
    try:
        res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        res.raise_for_status()
        if not res.encoding or res.encoding.lower() == "iso-8859-1":
            res.encoding = res.apparent_encoding or "utf-8"
        return BeautifulSoup(res.text, "html.parser")
    except Exception as exc:
        print(f"[WARN] 요청 실패 ({url}): {exc}")
        return None


def make_item(
    assoc: str,
    title: str,
    start_date: str,
    url: str,
    end_date: str = "",
    reg_start: str = "",
    reg_end: str = "",
    location: str = "공식 요강 참조",
    fmt: str = "오프라인",
    notes: str = "",
) -> Dict:
    return {
        "title": " ".join(title.split()),
        "association": assoc,
        "startDate": start_date,
        "endDate": end_date or start_date,
        "regStart": reg_start,
        "regEnd": reg_end,
        "location": location,
        "format": fmt,
        "url": url,
        "noticeDate": today_kst(),
        "notes": notes or f"{assoc} 자동 수집 공지 (상세 접수기간·장소는 공식 페이지 확인)",
    }


def fetch_generic_board(assoc: str, url: str, selectors: str, require_rope: bool = False) -> List[Dict]:
    """일반 협회 게시판/목록에서 대회 키워드와 날짜가 있는 공지를 추출"""
    soup = get_soup(url)
    if not soup:
        return []
    items: List[Dict] = []
    seen_local = set()
    for el in soup.select(selectors):
        txt = " ".join(el.get_text(" ", strip=True).split())
        if len(txt) < 6 or not has_comp_keyword(txt):
            continue
        if require_rope and ("줄넘기" not in txt and "jump rope" not in txt.lower() and "rope skipping" not in txt.lower()):
            continue
        start_date = extract_date(txt)
        if not start_date:
            continue
        link_el = el if el.name == "a" else el.select_one("a[href]")
        title = (link_el.get_text(" ", strip=True) if link_el else txt) or txt
        title = " ".join(title.split())
        if len(title) < 5 or len(title) > 140:
            continue
        href = urljoin(url, link_el["href"]) if link_el and link_el.get("href") else url
        key = f"{title}|{start_date}"
        if key in seen_local:
            continue
        seen_local.add(key)
        items.append(make_item(assoc, title, start_date, href, fmt=infer_format(txt)))
    return items


def fetch_wsrf() -> List[Dict]:
    return fetch_generic_board("WSRF", "https://www.wsrf.co.kr/comp/", "li, .comp_item, tr", require_rope=False)


def fetch_krsa() -> List[Dict]:
    return fetch_generic_board(
        "KRSA",
        "http://www.skiprope.co.kr/bbs/board.php?bo_table=competition",
        "td.td_subject a, .bo_tit a, tr",
        require_rope=True,
    )


def fetch_pjrm() -> List[Dict]:
    url = "http://pjrm.co.kr/championship"
    soup = get_soup(url)
    if not soup:
        return []
    items: List[Dict] = []
    for tr in soup.select("table tr"):
        cols = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.select("td")]
        if len(cols) < 3:
            continue
        start_date = extract_date(cols[1])
        title = cols[2]
        if not start_date or len(title) < 5:
            continue
        reg_dates = re.findall(r"20\d{2}-\d{2}-\d{2}", cols[3] if len(cols) > 3 else "")
        items.append(
            make_item(
                "PJRM",
                title,
                start_date,
                url,
                reg_start=reg_dates[0] if len(reg_dates) >= 1 else "",
                reg_end=reg_dates[1] if len(reg_dates) >= 2 else "",
                fmt=infer_format(title),
                notes="PJRM 자동 수집 공지",
            )
        )
    return items


def fetch_krope() -> List[Dict]:
    return fetch_generic_board("KROPE", "https://k-rope.com/competition/", "article, li, tr, .comp-card, .board-list a", require_rope=False)


def fetch_musicrope() -> List[Dict]:
    return fetch_generic_board("MUSIC", "https://www.musicrope.com/", "li, tr, a", require_rope=True)


def fetch_ijru() -> List[Dict]:
    url = "https://ijru.sport/events"
    soup = get_soup(url)
    if not soup:
        return []
    items: List[Dict] = []
    seen_local = set()
    for el in soup.select("article, .eventlist-event"):
        title_el = el.select_one("h1, h2, h3, .eventlist-title-link")
        if not title_el:
            continue
        title = " ".join(title_el.get_text(" ", strip=True).split())
        full_txt = " ".join(el.get_text(" ", strip=True).split())
        start_date = extract_date(full_txt)
        if not start_date:
            continue
        link_el = el.select_one("a.eventlist-title-link, a[href*='/events/']")
        href = urljoin(url, link_el["href"]) if link_el and link_el.get("href") else url
        key = f"{title}|{start_date}"
        if key in seen_local:
            continue
        seen_local.add(key)
        items.append(
            make_item(
                "IJRU",
                title,
                start_date,
                href,
                location="해외 / 국제 (공식 페이지 확인)",
                fmt="오프라인",
                notes="IJRU 공식 이벤트 자동 수집 공지",
            )
        )
    return items


def fetch_krf() -> List[Dict]:
    return fetch_generic_board("KRF", "http://www.koreaskipping.com/", "tr, li, a", require_rope=True)


def fetch_korearope() -> List[Dict]:
    return fetch_generic_board("KOREA_ROPE", "http://korearope.org/", "tr, li, a", require_rope=False)


def fetch_kssa() -> List[Dict]:
    return fetch_generic_board("KSSA", "https://www.k-ssa.co.kr/", "tr, li, a", require_rope=True)


def fetch_ajru() -> List[Dict]:
    return fetch_generic_board("AJRU", "https://www.ajru.sport/", "article, li, a", require_rope=False)


def merge(existing: List[Dict], incoming: List[Dict]) -> tuple[List[Dict], int]:
    seen = {f"{c.get('title', '').strip()}|{c.get('startDate', '').strip()}" for c in existing}
    added = 0
    for item in incoming:
        key = f"{item.get('title', '').strip()}|{item.get('startDate', '').strip()}"
        if key in seen:
            continue
        digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:10]
        item["id"] = f"auto-{item['association'].lower()}-{item['startDate']}-{digest}"
        existing.append(item)
        seen.add(key)
        added += 1
    return existing, added


def main() -> None:
    existing = load_existing()
    sources = [
        ("WSRF", fetch_wsrf),
        ("KRSA", fetch_krsa),
        ("PJRM", fetch_pjrm),
        ("KROPE", fetch_krope),
        ("MUSIC", fetch_musicrope),
        ("IJRU", fetch_ijru),
        ("KRF", fetch_krf),
        ("KOREA_ROPE", fetch_korearope),
        ("KSSA", fetch_kssa),
        ("AJRU", fetch_ajru),
    ]
    incoming: List[Dict] = []
    for name, fn in sources:
        found = fn()
        print(f"[INFO] {name}: {len(found)}건 확인")
        incoming.extend(found)

    merged, added = merge(existing, incoming)
    payload = {
        "updatedAt": now_kst_iso(),
        "competitions": merged,
    }
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] 전체 {len(merged)}건 저장 완료 (신규 추가: {added}건, KST: {payload['updatedAt']})")


if __name__ == "__main__":
    main()