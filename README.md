# Global Remote USD Jobs & Open-Source Bounty Aggregator

Aggregate, normalize, and filter **fresh global remote jobs** and **verified open-source cash bounties** in a single fast run — with **zero proxy cost** and structured USD salary parsing.

## Supported Sources
- **Remotive:** Curated worldwide remote engineering, finance, operations, and product roles
- **RemoteOK:** Global remote tech/AI/design roles with structured annual USD salary ranges
- **Arbeitnow:** Remote European & global English-friendly software roles
- **Opire:** Open-source GitHub cash bounties (automatically verified against GitHub issue state so closed/expired bounties are filtered out!)

## Key Features
- **Normalized USD Salary Parsing:** Converts mixed salary strings (`$80k - $120k`, `$95,000`) into structured `salaryMinUsd` / `salaryMaxUsd` numbers for sorting and alerts.
- **Filter by Keywords, Disclosed Salary, and Minimum Pay:** Ideal for niche job boards, recruiting agencies, Telegram/Slack job alert bots (n8n/Make), and AI career agents via Apify MCP.
- **Fast & Zero Proxy Cost:** Direct public JSON endpoints — finishes in ~3–5 seconds per run.
