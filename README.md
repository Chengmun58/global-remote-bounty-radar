# Global Remote USD Jobs & Open-Source Bounty Aggregator

Aggregate, deduplicate, and normalize **fresh global remote jobs** and **verified open-source cash bounties** across 4 public platforms in ~4 seconds — with **parsed USD salary bands**, keyword filtering, and zero proxy cost.

## Supported Sources
- **Remotive:** Worldwide remote software, finance, product, marketing & operations roles
- **RemoteOK:** Remote tech, AI, design & ops jobs with structured annual USD compensation
- **Arbeitnow:** Remote European & global English-friendly tech roles
- **Opire:** Paid open-source GitHub bounties (verified live against GitHub issue state to drop already-closed bounties!)

## Input Parameters

| Parameter | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `keywords` | array | `[]` | Case-insensitive filter across title, company, category & tags |
| `sources` | array | `["remotive","remoteok","arbeitnow","opire"]` | Which job/bounty feeds to query |
| `onlyWithSalary` | boolean | `false` | Return only listings with disclosed USD salary or bounty reward |
| `minSalaryUsd` | integer | `0` | Filter out job listings below a minimum annual USD salary |
| `maxResults` | integer | `50` | Maximum deduplicated results returned |

## Example Output

```json
{
  "source": "RemoteOK",
  "kind": "remote_job",
  "title": "Program Manager, Shop Builder",
  "company": "Xsolla",
  "category": "product",
  "location": "UK Only",
  "salaryText": "$40,000 - $70,000/yr",
  "salaryMinUsd": 40000.0,
  "salaryMaxUsd": 70000.0,
  "tags": ["product"],
  "publishedAt": "2026-12-24",
  "url": "https://remoteOK.com/remote-jobs/remote-program-manager-shop-builder-xsolla-1139509"
}
```

## Quick Integration (Python & n8n / MCP)

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")
run = client.actor("pulselabbbb/global-remote-bounty-radar").call(run_input={
    "keywords": ["python", "ai", "automation"],
    "onlyWithSalary": True,
    "minSalaryUsd": 60000,
    "maxResults": 30,
})
for job in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(job["source"], job["salaryText"], job["title"], job["url"])
```

## Pricing & FAQ
- **Pay-Per-Event:** `$0.005` per run start + `$0.002` per deduplicated listing (`$2` per 1,000 jobs/bounties). Zero proxy fees.
- **Popular Use Cases:** Niche remote job boards, recruiter lead pipelines, Telegram/Discord daily job alerts via n8n/Make, and AI career agents via Apify MCP.
