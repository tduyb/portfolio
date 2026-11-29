# Microsoft 365 / Exchange admin scripts

Small, safe-by-default PowerShell tools. Convention: always run with `-WhatIf` first, write a CSV log next to the script.

## 1. Sync-ManagerReportsToDL.ps1
Adds everyone who reports (directly or indirectly) to a manager into a distribution list.

- Walks the reporting tree via the `Manager` attribute, all levels, with loop protection.
- Skips disabled accounts and non-mailbox recipients; idempotent (add-only) unless `-RemoveExtra` is used for two-way sync.
- Supports unattended runs with an Entra app registration + certificate (`Exchange.ManageAsApp`).
- First real run: 21 members added, 1 already present, 2 stale accounts skipped — no errors.

```powershell
.\scripts\Sync-ManagerReportsToDL.ps1 -Manager manager@contoso.edu -Group team-dl@contoso.edu -WhatIf
```

## 2. Get-OutboundLimitInvestigation.ps1 (read-only)
Investigates a mailbox that hit "sending limit exceeded".

Checks restricted senders, mailbox type, forwarding, SMTP AUTH, delegated permissions (Full Access / Send As), inbox rules, outbound message trace (per day, peak hour, top subjects, recipient domains, source IPs, % external) and the outbound spam policy. Exports everything to CSV.

**Case study — marketing blast from a shared mailbox**
- Defender alert on a center's shared mailbox. A first check (restricted entities empty) suggested "alert only".
- Re-investigation from the bounce messages showed the real sequence: 6 marketing emails to ~1,900 external recipients within seconds; the first 3 (775 recipients) went out, then the **1,000 external recipients/hour** outbound policy blocked the sender for the rest of the day, so 1,162 recipients got `550 5.1.8 bad outbound sender`. The block had lifted itself by the time of the first check.
- Recovery: rebuilt the 3 failed messages as drafts with recipients in Bcc and scheduled them in batches below the hourly limit; recommended moving bulk mail to the CRM's marketing tool.
- KQL used (Defender advanced hunting):

```kql
EmailEvents
| where Timestamp > ago(30d)
| where SenderFromAddress =~ "service@contoso.edu"
| summarize Sent=min(Timestamp), Recipients=dcount(RecipientEmailAddress),
            External=dcountif(RecipientEmailAddress, EmailDirection == "Outbound"),
            Subject=any(Subject), Delivery=make_set(DeliveryAction) by NetworkMessageId
| order by Sent asc
```

## 3. Copy mail to other mailboxes
Compared options for "keep mail in mailbox A and deliver an identical copy to B and C": transport rule with `-BlindCopyTo` (recommended — keeps original sender, users can't disable it, not blocked by the auto-forward policy) vs inbox-rule redirect vs forward vs mailbox-level forwarding.
