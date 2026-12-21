#!/usr/bin/env python3
"""
국내·국제 주요 줄넘기 협회 및 연맹 대회 공지 자동 수집 스크립트
- 기존 competitions.json을 유지하면서 새로 발견된 대회 공지만 안전하게 병합합니다.
- 한국 표준시(KST, UTC+9) 기준으로 updatedAt 및 noticeDate를 기록합니다.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Dict, List

import requests
from bs4 import BeautifulSoup

KST = timezone(timedelta(hours=9))
DATA_FILE = Path(__file__).parent / "competitions.json"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}
TIMEOUT = 15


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


def extract_date(text: str) -> str:
    """텍스트에서 YYYY-MM-DD 또는 YYYY. M. D 형식 날짜 추출"""
    m = re.search(r"(20\d{2})\s*[.\-/년]\s*(\d{1,2})\s*[.\-/월]\s*(\d{1,2})", text)
    if not m:
        return ""
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{y:04d}-{mo:02d}-{d:02d}"


def fetch_wsrf() -> List[Dict]:
    """사단법인 세계줄넘기총연맹 (wsrf.co.kr/comp/)"""
    url = "https://www.wsrf.co.kr/comp/"
    items: List[Dict] = []
    try:
        res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        for el in soup.select("li, .comp_item, tr"):
            txt = " ".join(el.get_text(" ", strip=True).split())
            if "줄넘기" not in txt and "선발전" not in txt:
                continue
            start_date = extract_date(txt)
            if not start_date:
                continue
            title_el = el.select_one("a, strong, h3, h4, .title")
            title = title_el.get_text(" ", strip=True) if title_el else ""
            if len(title) < 6 or len(title) > 120:
                continue
            fmt = "온라인" if "온라인" in txt else ("혼합" if "혼합" in txt else "오프라인")
            items.append({
                "title": title,
                "association": "WSRF",
                "startDate": start_date,
                "endDate": start_date,
                "regStart": "",
                "regEnd": "",
                "location": "공식 요강 참조",
                "format": fmt,
                "url": url,
                "noticeDate": today_kst(),
                "notes": "WSRF 자동 수집 공지 (상세 접수기간·장소는 공식 페이지 확인)",
            })
    except Exception as exc:
        print(f"[WARN] WSRF 수집 실패: {exc}")
    return items


def fetch_krsa() -> List[Dict]:
    """대한민국줄넘기협회 (skiprope.co.kr)"""
    url = "http://www.skiprope.co.kr/bbs/board.php?bo_table=competition"
    items: List[Dict] = []
    try:
        res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.select("td.td_subject a, .bo_tit a"):
            title = " ".join(a.get_text(" ", strip=True).split())
            if len(title) < 5 or "줄넘기" not in title:
                continue
            href = a.get("href", "")
            if href and not href.startswith("http"):
                href = "http://www.skiprope.co.kr" + href
            start_date = extract_date(title)
            if not start_date:
                # 대회일이 제목에 없는 경우 건너뛰거나 오늘 날짜 대신 공식 공지일 확인용으로만 처리
                continue
            items.append({
                "title": title,
                "association": "KRSA",
                "startDate": start_date,
                "endDate": start_date,
                "regStart": "",
                "regEnd": "",
                "location": "공식 요강 참조",
                "format": "온라인" if "온라인" in title else "오프라인",
                "url": href or url,
                "noticeDate": today_kst(),
                "notes": "KRSA 자동 수집 공지",
            })
    except Exception as exc:
        print(f"[WARN] KRSA 수집 실패: {exc}")
    return items


def fetch_pjrm() -> List[Dict]:
    """(사)한국줄넘기지도자협회 / PJRM"""
    url = "http://pjrm.co.kr/championship"
    items: List[Dict] = []
    try:
        res = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")
        for tr in soup.select("table tr"):
            cols = [" ".join(td.get_text(" ", strip=True).split()) for td in tr.select("td")]
            if len(cols) < 3:
                continue
            start_date = extract_date(cols[1])
            title = cols[2]
            if not start_date or len(title) < 5:
                continue
            reg_dates = re.findall(r"20\d{2}-\d{2}-\d{2}", cols[3] if len(cols) > 3 else "")
            items.append({
                "title": title,
                "association": "PJRM",
                "startDate": start_date,
                "endDate": start_date,
                "regStart": reg_dates[0] if len(reg_dates) >= 1 else "",
                "regEnd": reg_dates[1] if len(reg_dates) >= 2 else "",
                "location": "공식 요강 참조",
                "format": "오프라인",
                "url": url,
                "noticeDate": today_kst(),
                "notes": "PJRM 자동 수집 공지",
            })
    except Exception as exc:
        print(f"[WARN] PJRM 수집 실패: {exc}")
    return items


def merge(existing: List[Dict], incoming: List[Dict]) -> tuple[List[Dict], int]:
    seen = {f"{c.get('title', '').strip()}|{c.get('startDate', '').strip()}" for c in existing}
    added = 0
    for item in incoming:
        key = f"{item.get('title', '').strip()}|{item.get('startDate', '').strip()}"
        if key in seen:
            continue
        item["id"] = f"auto-{item['association'].lower()}-{item['startDate']}-{len(existing) + added}"
        existing.append(item)
        seen.add(key)
        added += 1
    return existing, added


def main() -> None:
    existing = load_existing()
    incoming: List[Dict] = []
    incoming.extend(fetch_wsrf())
    incoming.extend(fetch_krsa())
    incoming.extend(fetch_pjrm())

    merged, added = merge(existing, incoming)
    payload = {
        "updatedAt": now_kst_iso(),
        "competitions": merged,
    }
    DATA_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] 전체 {len(merged)}건 저장 완료 (신규 추가: {added}건, KST: {payload['updatedAt']})")


if __name__ == "__main__":
    main()
