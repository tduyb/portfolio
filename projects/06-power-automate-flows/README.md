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
