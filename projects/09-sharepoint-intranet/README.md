# SharePoint intranet — IT governance site & group IT homepage

## IT governance site (Employee Essentials)
Communication site for the group's technology governance framework, following *design → approval → build → publish*.

- Information architecture with per-area permissions: public pages for all employees (governance overview, AI guidance, how to request IT support, contacts & escalation), restricted pages/lists for governance participants (decision log, technology risk register, governance records) and for IT/business owners (system inventory, vendors & contracts, licences).
- Approved-documents library deployed with **PnP PowerShell**: metadata, cluster/domain views, "due for review" view, validation that approved documents have effective and next-review dates.
- Corporate **brand theme** applied site-wide using SharePoint-safe fonts.
- Four pages published after layout approval by the head of IT.

## Group IT homepage (in progress)
Landing page to be set as the browser homepage on every company device.

- Mockups (HTML + Figma, desktop and mobile), iterated with stakeholders: hero with service-desk hours/contacts, quick access, how-to-raise-a-ticket guide (incident vs service request, priority, status flow, the 8 classification domains), IT team & "who covers what", platforms grouped by tier (72 systems from the system inventory), about/milestones.
- Site discovery with SharePoint Search (`contentclass:STS_Site`) and the `SP.Directory` API to classify ~85 sites by audience; PnP script for a full export with admin rights.
- Figma frames generated programmatically through the Figma Plugin API.
- Planned rollout: home site in SharePoint admin, homepage pushed via Intune/GPO.

## Files
- [`scripts/Export-GroupSites.ps1`](scripts/Export-GroupSites.ps1) — export all tenant sites with template, owner and "everyone" access.

Mockups and screenshots are not published because they contain staff names and photos.
