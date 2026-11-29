# IT Governance approval app

## Problem
Technology governance decisions (new systems, data/privacy exceptions, vendor choices) were approved with the generic Teams *Approvals* template: no fixed approver order, no link to the governance decision log, and no status view for requesters.

## Solution
A Power App + two flows writing to the governance SharePoint site.

```
Power App (form) ── JSON payload + attachments ──► Flow 00 "Submit"  (runs as service account)
    create Decision Log item → add attachments → create one Approval Step per approver → respond {id, decisionId}

Power App ── Run(id) ──► Flow 03 "Sequential approval"
    get steps ordered by StepOrder → for each (concurrency 1):
        Start and wait for an approval (Teams + Outlook)
        record Approved / Rejected + comment + date
        on Reject → remaining steps = Skipped
    → update Decision Log: decision, status Closed, decided by, days to expiry
```

- Requester picks **1–4 approvers** from the directory (Office 365 Users search); order is enforced.
- **Decision IDs** `GOV-DEC-<domain code>-<nnn>` numbered per governance domain.
- Users only have **read** access to the lists; every write goes through a service account via run-only flow connections → no one can edit the log directly.
- Timezone-safe dates (SharePoint returns UTC; converted to SE Asia time before computing days to expiry).
- Status badge and gallery in the app: requesters see their own requests, governance admins see all.

## What I learned
- Passing files from Power Apps to a flow as a JSON array of data URIs, then `dataUriToBinary()` per attachment.
- If any action fails before *Respond to a PowerApp*, the app only sees `502 NoResponse` — design the flow so errors still respond.
- Sequential approvals need *concurrency = 1* on the loop.

Implementation notes live in the private repo; formulas are not published because they contain tenant identifiers.
