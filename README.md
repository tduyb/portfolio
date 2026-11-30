# Duy Bui — IT Systems & Automation Portfolio

Senior IT Support Technician at a **multi-brand education group operating in Vietnam and Myanmar**.
I support 4 business units and their learning centers, administer Microsoft 365 and Power Platform for the group, and automate the repetitive parts of IT operations.

Career direction: **System Administration → DevOps / Cloud**.

> All examples are taken from real production work. The employer, brands, people, domains, IDs and credentials have been removed or replaced with placeholders (`contoso.com`, `BRAND-A`, `00000000-…`).

## Highlights

| | Project | Outcome | Stack |
|---|---|---|---|
| 🎫 | [Ticket auto-classification & PIC assignment](projects/01-ticket-classification) | **93% of tickets** classified automatically (955 / 1,025 VN tickets), routed to the right engineer in seconds | Python, FastAPI, systemd, Power Automate, SharePoint |
| 🧾 | [IT Ticket System (Power Apps)](projects/02-it-ticket-system) | Group-wide service desk app, ~12,000 tickets across 4 BUs and 2 countries | Power Apps (Power Fx), SharePoint, Power Automate |
| 🖨️ | [GLPI toner alert → auto ticket](projects/03-glpi-toner-alert) | Low-toner printers detected via SNMP, emailed and ticketed before users run out | GLPI 11, GLPI Agent, MariaDB, Python, cron/systemd, M365 SMTP |
| ✅ | [IT Governance approval app](projects/04-it-governance-approval) | Replaced Teams template with 1–4 step sequential approvals and an auditable decision log | Power Apps, Power Automate, Teams Approvals, SharePoint |
| 📧 | [M365 / Exchange admin scripts](projects/05-m365-admin-scripts) | Org-chart → DL sync; root-cause of an outbound-spam block affecting ~1,900 recipients | PowerShell, Exchange Online, Defender KQL |
| 🔁 | [Power Automate & n8n flows](projects/06-power-automate-flows) | Took over an undocumented ClickUp → n8n → Teams approval system after its owner left; self-managing Teams-tag policy reminder (149 actions), idempotent Finance e-document register, on/offboarding, license swaps | Power Automate, n8n, Microsoft Graph, Entra ID |
| 📅 | [Bookings auto-assign](projects/07-bookings-auto-assign) | Design for per-center consultant routing (native + Graph round-robin) | Microsoft Bookings, Graph API, Power Automate |
| 🏷️ | [IT asset tagging standard](projects/08-asset-tagging) | Unique tag scheme for ~1,600 fixed assets + data-quality checks | Excel, Power Automate |
| 🌐 | [SharePoint intranet](projects/09-sharepoint-intranet) | IT governance site + group IT homepage mockups, brand theme, PnP tooling | SharePoint Online, PnP PowerShell, HTML/JS, Figma |
| ☎️ | [3CX call flows & IVR](projects/10-3cx-call-flows) | Documented inbound call flows for 5 hotlines; AI-voice IVR prompts | 3CX v20, draw.io, Python (edge-tts, ffmpeg) |
| 🏗️ | [New center IT fit-out](projects/11-center-fit-out) | Network/CCTV/AV design and budget for new learning centers | Network design, Visio, BOQ |

## Skills

- **Microsoft 365:** Exchange Online, Entra ID (groups, licensing, app registrations), Teams, SharePoint Online, Bookings, Defender (advanced hunting / KQL)
- **Power Platform:** Power Apps canvas (Power Fx, delegation, SharePoint data), Power Automate (HTTP/Graph, approvals, child flows, error handling), admin
- **Scripting & dev:** PowerShell, Python, FastAPI, REST APIs, Git
- **Linux & infra:** Ubuntu Server, systemd, cron, SNMP, GLPI, MariaDB, ngrok / Cloudflare Tunnel, networking & CCTV for sites
- **Automation:** n8n, Microsoft Graph, ClickUp API
- **Telephony:** 3CX (IVR, queues, ring groups, SIP/DID routing)

## Certifications

- [Mastering Microsoft Power Apps 2026: From Zero to Hero](https://ude.my/UC-4fe7609f-007a-41ba-9d6d-2ab682bd2ad3) — Udemy, Nov 2026 (21.5 h)
- Mastering Microsoft Power Automate — Udemy, 2026
- Technical Support Fundamentals — Google, 2025
- CCNA Routing & Switching (training course) — VnPro, 2019

## Contact

Open an issue on this repo or reach me via the contact details on my CV.
