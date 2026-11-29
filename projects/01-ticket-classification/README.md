# Ticket auto-classification & PIC assignment

## Problem
Every new IT ticket had to be read, classified (service domain, request type, SLA) and assigned to an engineer by hand. With several hundred tickets a month across four business units, this slowed first response and produced inconsistent categories in reporting.

## Solution
A rule engine exposed as a small HTTP API, called by Power Automate whenever a ticket is created.

```
User creates ticket (Power Apps)
  → SharePoint list "Tickets"
  → Power Automate (When an item is created)
      → HTTP POST /classify  (X-API-Key header)
          → FastAPI on Ubuntu (uvicorn, systemd service, exposed via tunnel)
              → classify_ticket(title, description)
      → Parse JSON → look up Category / Classification / System Related IDs → Update item
      → Assign PIC by route (Security / BI / CRM / Network, or the on-shift technician
        via Teams Shifts + Adaptive Card "who takes it?")
```

- **Pure-Python rule engine** (standard library only). An LLM approach (Ollama, small Qwen models on a NUC) was tested first and dropped: too slow, timeouts, and wrong answers.
- Rules map to rows of the company **IT Service Catalogue** (177 rows) — the API returns the catalogue fields verbatim: service, application, request type, ticket type, SLA, responsible team.
- Text normalisation for mixed Vietnamese/English tickets: lower-case, strip diacritics, unify negations (`can't / unable / không thể → cannot`).
- **Title first, description second**: generic title matches fall back to the description; anything ambiguous goes to **Manual Review** instead of guessing.
- **Confidence score** (0.95 specific rule · 0.75 app-only · 0.70 from description · 0 manual) so the flow can decide when a human should double-check.
- Monitoring alerts (Zabbix, OpenVAS, Defender, backup jobs) and phishing reports are recognised and routed to the security owner.
- Maps each ticket to 8 service domains and a Tier-1 **System Related** value used for reporting.

## Results
- **955 / 1,025 Vietnam tickets (93.2%) classified automatically**; the remaining 70 go to Manual Review.
- Versioned releases (v4.0 → v4.8) with a regression suite of 10 tests / ~100 real ticket titles run before every deploy.

## Files
| File | Purpose |
|---|---|
| [`src/classifier_v4_catalogue_vn.py`](src/classifier_v4_catalogue_vn.py) | Rule engine (`classify_ticket`) |
| [`src/test_classifier.py`](src/test_classifier.py) | Regression tests — `python test_classifier.py` → `OK` |
| [`src/catalogue_vn.json`](src/catalogue_vn.json) | Service catalogue rows the rules point to |
| [`src/build_catalogue.py`](src/build_catalogue.py) | Rebuilds the JSON from the Excel catalogue |

```bash
cd src
python -c "from classifier_v4_catalogue_vn import classify_ticket as c; import json; print(json.dumps(c('Cannot login HubSpot', ''), indent=2, ensure_ascii=False))"
python test_classifier.py
```

The FastAPI wrapper (`/health`, `/classify`) and the systemd/tunnel units ran on the server and are not included. Code comments are in Vietnamese.
