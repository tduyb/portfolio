# GLPI toner alert → email → auto ticket

## Problem
Printers in the learning centers ran out of toner without warning; replacement needed a quotation first, so centers were often without printing for days.

## Solution
I set up GLPI for the company from scratch and built an alerting pipeline on top of its SNMP inventory.

```
Printer (SNMP v2c, Printer-MIB 1.3.6.1.2.1.43.11)
   │  GLPI Agent — NetDiscovery + NetInventory (systemd timer 14:00 daily)
   ▼  HTTPS
GLPI 11 ──► MariaDB
               │  latest toner level per printer + cartridge
               ▼
   Python alert script (cron 15:00) — rules + alert history
               │
               ▼  msmtp → Microsoft 365 SMTP
   "[GLPI] Low Toner Alert – <printer> – <colour> <level>%"
               │
               ▼  Power Automate (Outlook trigger)
   Ticket created in the IT Ticket System
```

- The script **does not poll printers itself**; it reads the last valid value GLPI stored, so a printer that is briefly offline still gets evaluated.
- Each cartridge (K/C/M/Y) has its own state: first alert at ≤ threshold, no repeat for 14 days, reminder after 14 days, reset when the level goes back up.
- Scope limited by printer naming convention to the brands without a managed-print contract.
- Agent schedule tuned so inventory (14:00) always finishes before evaluation (15:00).

## Lessons
- GLPI task *schedule start/end* is a validity window, not a run time — the timer only wakes the agent.
- "running task NetInventory" in the log does not prove the printer was scanned; check job executions and the printer's last update.
- `nc -zu` is unreliable for UDP — test SNMP with `snmpwalk`.

## Files
- [`systemd/glpi-agent-daily.service`](systemd/glpi-agent-daily.service), [`systemd/glpi-agent-daily.timer`](systemd/glpi-agent-daily.timer) — wake the GLPI agent at a fixed time.
