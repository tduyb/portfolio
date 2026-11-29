# Power Automate & n8n flows

I administer Power Platform for the group and maintain dozens of production flows across Vietnam and Myanmar. Highlights:

## Taking over an undocumented marketing approval system
The group's marketing approvals (Quarterly Marketing Plan, Campaign Brief) ran on **ClickUp → n8n → Power Automate → Teams Approvals → callback to n8n → ClickUp**. The person who built it left without a handover.

What I did:
- Read all **16 n8n workflows** (read-only first) and documented them: triggers, approval-chain logic, data tables, webhooks, error paths.
- Found the approver chain is built from **ClickUp user groups attached to the task's RACI fields**, taking the first member of each group; missing roles are silently skipped.
- Found the production issues: callback workflows switched **off** (results never written back), unpublished workflows, missing data tables, a broken error-notification workflow, a flow suspended under the leaver's account (403 when re-enabling), a shared PDF library ID for all BUs, and the callback reading `responses[0]` (first approver instead of final).
- Moved ownership of 11 flows to a **service account**, and wrote a **cutover checklist** (order to disable/enable, publish order for 13 workflows, tests, rollback).
- Implemented a business change of the approval order on the company n8n instance and verified the published versions.

## Two flows in detail

### Quarterly policy reminder with self-managing Teams tags
HR has to remind every employee of all four business units about the group whistleblowing policy each quarter. A plain channel post only notifies people who follow the channel. Mentioning a tag notifies every member of the tag, but maintaining tags by hand goes out of date as staff join and leave.

![Policy reminder flow](diagrams/policy-reminder-teams-tags.svg)

- Runs every 3 months. Four identical branches, one per business-unit team, run in parallel. The flow has **149 actions and 24 loops**.
- Works out how many tags the team needs (`ceil(members / 200)`) and creates the missing `All{n}` tags through **Microsoft Graph** in a do-until loop. A 10-second delay between calls keeps it under the throttling limit.
- Compares team members against current tag members with a *Filter array* and adds every untagged user to the first tag that still has space. New starters are picked up automatically each quarter.
- Builds the `<at>` mention markup and the `mentions[]` array, then posts a **high-importance channel message** that mentions every tag. When all four branches succeed, it emails the same reminder to the all-staff distribution lists.
- *Review finding:* the Graph calls authenticate with an app-registration **client secret stored inline** in the HTTP actions, so anyone who can view or export the flow can read it. The fix: rotate the secret and move authentication to Azure Key Vault or a certificate, with secure inputs/outputs turned on.

### Daily e-document register for Finance
Finance needs one checklist per month of every e-document that lands in SharePoint: student contracts, amendments, registration, termination and suspension forms, delivery notes and receipts. With the checklist, they can verify each document without browsing dozens of center folders.

![E-document register flow](diagrams/e-document-register.svg)

- Runs 3 times a day. Works out the **fiscal year (Oct–Sep)** and the `yyMM` folder. The first run of a new month creates `Monthly_Edocument_yyMM.xlsx` from a template.
- Seven scanners run in parallel. Each lists files through the **SharePoint REST API**: per-center subfolders for contracts and amendments, flat folders for the other types.
- Each file name is checked against the rows already in the target Excel table, so the flow is **idempotent** and repeated runs never create duplicates. New rows are built with nested `setProperty()`. Center, deal ID and effective date are parsed from the document naming standard.
- **74 actions, 15 conditions, 9 loops.**

## Other flows
| Area | Flow | Notes |
|---|---|---|
| IT Ops | Auto-classify ticket + assign PIC | Calls the [classifier API](../01-ticket-classification); Teams Shifts + Adaptive Card for on-shift assignment |
| IT Ops | Toner email → ticket | See [GLPI toner alert](../03-glpi-toner-alert) |
| IT Ops | License swap A1 ↔ A3 | Button flow that moves a user between Entra license groups, with **rollback** if the add fails |
| IT Ops | Asset owner sync | Excel table rows → Graph user profile → update row |
| HR | Myanmar onboarding / offboarding | New-hire account creation per BU; "account disabled" notification with *Send email with options* (Done button) |
| HR | Change BU, whistleblower policy | Staff BU update; policy acknowledgement |
| Finance | AR e-documents, VAT invoices | Mail attachments → SharePoint folders by fiscal year (Oct–Sep) per BU |

## Tooling
- [`scripts/Export-EnabledFlows.ps1`](scripts/Export-EnabledFlows.ps1) — lists every enabled flow of the automation account and exports each as a package for backup/review.

## Lessons
- Actionable-message buttons fail with *"Target URL is not allowed"* unless the originator's target URLs include the flow host domains.
- Power Automate limits nesting to 8 levels — use child flows for deep logic.
- Flows created with direct connections (not connection references) can't be opened in the new designer; Save As into a solution if needed.
