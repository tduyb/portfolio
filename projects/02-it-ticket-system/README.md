# IT Ticket System (Power Apps)

## Context
The group's IT service desk app, used by staff in Vietnam and Myanmar to raise and track IT requests, and by technicians to pick up, transfer, hold and resolve them. I build and administer it.

- Canvas app on **SharePoint lists**: Tickets (~12,000 items), status logs (~20,000), transfer logs, lookups for classification, category, BU and system.
- Roles: admin / technician / user, resolved at start-up from SharePoint lists.
- Integrates with the [auto-classification API](../01-ticket-classification), the [GLPI toner alert](../03-glpi-toner-alert) flow, and a report flow that exports CSV reports by email.

## Things I solved
- **Ticket ID generator** — the old `Last(Tickets)+1` logic jumped across years (e.g. 23 → 3075). Rewrote it as *max ID of the current year + 1*, and prepared the new `<country><BU><yy><xxxx>` format that resets yearly from 2027 while still parsing the old format.
- **Delegation at >5,000 items** — delegable filters inside, non-delegable parts outside; indexed SharePoint columns (`Created`, `yearID`, `ID-gen`).
- **Lookup columns from Power Automate** need numeric IDs → look up the source list by title first.
- Requestor vs creator: IT often creates tickets on behalf of users, so the requestor is a separate person field.
- **Brand theme** applied app-wide through variables (navy / red palette from the corporate website).
- Report export moved from `Flow.Run()` to a *request list + triggered flow* pattern so large exports don't time out the app.
- Mandatory "System Related" on pickup to make reporting reliable.

## Files
| File | Purpose |
|---|---|
| [`powerfx/App.OnStart.fx`](powerfx/App.OnStart.fx) | Roles, theme variables, menu, center list |
| [`powerfx/Theme.fx`](powerfx/Theme.fx) | Theme palette |
| [`powerfx/Submit.OnSelect.fx`](powerfx/Submit.OnSelect.fx) | New/edit ticket submit: validation, ID generation, patch, logs |

Screenshots are omitted because they contain staff data. Comments are in Vietnamese.
