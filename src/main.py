"""
Global Remote USD Jobs & Open-Source Bounty Aggregator (Apify Actor).

Aggregates, parses USD salaries, deduplicates, and filters real-time remote jobs
and verified open-source bounties across:
- Remotive (global remote roles)
- RemoteOK (tech, AI, design, ops remote roles with salary data)
- Arbeitnow (European & remote tech roles)
- Opire (open-source GitHub cash bounties verified via GitHub issue state)
"""

from __future__ import annotations

import asyncio
import datetime as dt
import json
import logging
import re
import sys
from typing import Any

try:
    import httpx
except ImportError:  # pragma: no cover
    httpx = None  # type: ignore

try:
    from apify import Actor
except ImportError:  # pragma: no cover
    Actor = None  # type: ignore

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("global-remote-radar")
HEADERS = {"User-Agent": "Mozilla/5.0 GlobalRemoteRadar/1.0"}


async def http_get_json(client: Any, url: str, timeout: float = 12.0) -> Any:
    if client is not None:
        resp = await client.get(url, timeout=timeout, headers=HEADERS)
        resp.raise_for_status()
        return resp.json()
    import urllib.request

    def _sync():
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))

    return await asyncio.to_thread(_sync)


def parse_usd_salary(text: str) -> tuple[float | None, float | None]:
    if not text:
        return None, None
    # Match patterns like "$80k - $120k" or "$90,000 - $130,000"
    matches = re.findall(r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)\s*([kK])?", text)
    nums: list[float] = []
    for num_s, k_flag in matches:
        val = float(num_s.replace(",", ""))
        if k_flag:
            val *= 1000.0
        if val >= 1000:
            nums.append(val)
    if not nums:
        return None, None
    return min(nums), max(nums)


async def fetch_remotive(client: Any, ts_utc: str) -> list[dict[str, Any]]:
    data = await http_get_json(client, "https://remotive.com/api/remote-jobs?limit=60")
    rows: list[dict[str, Any]] = []
    for j in data.get("jobs", []):
        sal = (j.get("salary") or "").strip()
        smin, smax = parse_usd_salary(sal)
        rows.append({
            "source": "Remotive",
            "kind": "remote_job",
            "title": (j.get("title") or "").strip(),
            "company": (j.get("company_name") or "").strip(),
            "category": (j.get("category") or "Remote").strip(),
            "location": (j.get("candidate_required_location") or "Worldwide").strip(),
            "salaryText": sal or "Not disclosed",
            "salaryMinUsd": smin,
            "salaryMaxUsd": smax,
            "tags": (j.get("tags") or [])[:6],
            "publishedAt": (j.get("publication_date") or "")[:10],
            "url": j.get("url") or "",
            "scrapedAtUtc": ts_utc,
        })
    return rows


async def fetch_remoteok(client: Any, ts_utc: str) -> list[dict[str, Any]]:
    data = await http_get_json(client, "https://remoteok.com/api")
    rows: list[dict[str, Any]] = []
    for j in data[1:65]:
        if not isinstance(j, dict) or not j.get("position"):
            continue
        smin = float(j.get("salary_min") or 0) or None
        smax = float(j.get("salary_max") or 0) or None
        if smin and smax:
            sal_txt = f"${int(smin):,} - ${int(smax):,}/yr"
        elif smin:
            sal_txt = f"${int(smin):,}+/yr"
        else:
            sal_txt = "Not disclosed"
        tags = [str(t) for t in (j.get("tags") or [])[:6]]
        rows.append({
            "source": "RemoteOK",
            "kind": "remote_job",
            "title": str(j.get("position", "")).strip(),
            "company": str(j.get("company", "")).strip(),
            "category": tags[0] if tags else "Tech",
            "location": str(j.get("location") or "Worldwide").strip() or "Worldwide",
            "salaryText": sal_txt,
            "salaryMinUsd": smin,
            "salaryMaxUsd": smax,
            "tags": tags,
            "publishedAt": str(j.get("date") or "")[:10],
            "url": j.get("url") or "",
            "scrapedAtUtc": ts_utc,
        })
    return rows


async def fetch_arbeitnow(client: Any, ts_utc: str) -> list[dict[str, Any]]:
    data = await http_get_json(client, "https://www.arbeitnow.com/api/job-board-api")
    rows: list[dict[str, Any]] = []
    for j in (data.get("data") or [])[:50]:
        if not j.get("remote"):
            continue
        created_ts = j.get("created_at")
        pub = dt.datetime.fromtimestamp(created_ts, tz=dt.timezone.utc).strftime("%Y-%m-%d") if isinstance(created_ts, (int, float)) else ""
        tags = [str(t) for t in (j.get("tags") or [])[:6]]
        rows.append({
            "source": "Arbeitnow",
            "kind": "remote_job",
            "title": str(j.get("title") or "").strip(),
            "company": str(j.get("company_name") or "").strip(),
            "category": tags[0] if tags else "Tech",
            "location": str(j.get("location") or "Remote Europe / Global").strip(),
            "salaryText": "Not disclosed",
            "salaryMinUsd": None,
            "salaryMaxUsd": None,
            "tags": tags,
            "publishedAt": pub,
            "url": j.get("url") or "",
            "scrapedAtUtc": ts_utc,
        })
    return rows


async def fetch_opire(client: Any, ts_utc: str) -> list[dict[str, Any]]:
    rewards = await http_get_json(client, "https://api.opire.dev/rewards")
    rows: list[dict[str, Any]] = []
    for r in rewards[:25]:
        u = str(r.get("url") or "")
        # Verify open state on GitHub to avoid listing already-closed bounties
        m = re.search(r"github\.com/([^/]+/[^/]+)/issues/(\d+)", u)
        if m:
            try:
                issue = await http_get_json(client, f"https://api.github.com/repos/{m.group(1)}/issues/{m.group(2)}", timeout=6.0)
                if issue.get("state") != "open":
                    continue
            except Exception:
                pass
        price_obj = r.get("pendingPrice") or {}
        cents = float(price_obj.get("value") or 0)
        usd = round(cents / 100.0, 2) if price_obj.get("unit") == "USD_CENT" else cents
        langs = [str(x) for x in (r.get("programmingLanguages") or [])[:5]]
        proj = (r.get("project") or {}).get("name") or (m.group(1) if m else "Open Source")
        rows.append({
            "source": "Opire",
            "kind": "paid_bounty",
            "title": str(r.get("title") or "").strip(),
            "company": str(proj),
            "category": "Open Source Bounty",
            "location": "Worldwide (Async)",
            "salaryText": f"${usd:,.2f} Bounty" if usd > 0 else "Bounty",
            "salaryMinUsd": usd if usd > 0 else None,
            "salaryMaxUsd": usd if usd > 0 else None,
            "tags": langs + ["bounty"],
            "publishedAt": str(r.get("createdAt") or "")[:10],
            "url": u,
            "scrapedAtUtc": ts_utc,
        })
    return rows


async def run_scan(actor_input: dict[str, Any]) -> list[dict[str, Any]]:
    keywords = [str(k).strip().lower() for k in (actor_input.get("keywords") or []) if str(k).strip()]
    sources = {str(s).strip().lower() for s in (actor_input.get("sources") or ["remotive", "remoteok", "arbeitnow", "opire"])}
    only_salary = bool(actor_input.get("onlyWithSalary", False))
    min_salary = float(actor_input.get("minSalaryUsd", 0) or 0)
    max_results = int(actor_input.get("maxResults", 50) or 50)
    ts_utc = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    client_ctx = httpx.AsyncClient(follow_redirects=True) if httpx is not None else None
    all_rows: list[dict[str, Any]] = []
    try:
        client = await client_ctx.__aenter__() if client_ctx is not None else None
        tasks = []
        if "remotive" in sources:
            tasks.append(fetch_remotive(client, ts_utc))
        if "remoteok" in sources:
            tasks.append(fetch_remoteok(client, ts_utc))
        if "arbeitnow" in sources:
            tasks.append(fetch_arbeitnow(client, ts_utc))
        if "opire" in sources:
            tasks.append(fetch_opire(client, ts_utc))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        for res in results:
            if isinstance(res, Exception):
                logger.warning("Source failed: %s", res)
            else:
                all_rows.extend(res)
    finally:
        if client_ctx is not None:
            await client_ctx.__aexit__(None, None, None)

    # Deduplicate and filter
    seen_urls: set[str] = set()
    filtered: list[dict[str, Any]] = []
    for row in all_rows:
        u = row.get("url") or ""
        if not u or u in seen_urls:
            continue
        seen_urls.add(u)
        if only_salary and row["salaryMaxUsd"] is None:
            continue
        if min_salary > 0 and row["kind"] == "remote_job":
            if (row["salaryMaxUsd"] or 0) < min_salary:
                continue
        if keywords:
            hay = f"{row['title']} {row['company']} {row['category']} {' '.join(row['tags'])}".lower()
            if not any(kw in hay for kw in keywords):
                continue
        filtered.append(row)

    # Prioritize freshest listings with disclosed compensation
    filtered.sort(key=lambda x: (x["publishedAt"], 1 if x["salaryMaxUsd"] else 0), reverse=True)
    return filtered[:max_results]


async def main() -> None:
    if Actor is not None:
        async with Actor:
            actor_input = await Actor.get_input() or {}
            rows = await run_scan(actor_input)
            if rows:
                await Actor.push_data(rows)
            Actor.log.info(f"Aggregated {len(rows)} remote jobs & bounties.")
    else:
        rows = await run_scan({"onlyWithSalary": True, "maxResults": 12})
        print(json.dumps(rows[:4], indent=2))
        print(f"Total verified salary-disclosed listings: {len(rows)}", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
