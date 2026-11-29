# Microsoft Bookings — auto-assign consultants per center

## Request
"Appointments should be assigned automatically to the designated education consultants (ECs) of each center."

## Analysis
- Bookings assigns *one available staff member* from the service's staff pool when the customer can't choose — no round-robin, ordering or per-person cap, and no routing based on custom-question answers.
- "Assign all selected staff" requires every staff member to be free → not suitable.

## Proposed design
**Level 1 — native (no code):** one booking page (or one service) per center, staff pool = that center's ECs, "Assign any of your selected staff", customers cannot pick staff, working hours checked per EC. Fully automatic as long as customers use the center's link.

**Level 2 — Power Automate + Microsoft Graph** (only if a single shared link or fair distribution is required):
1. SharePoint list *EC Assignment*: Center, EC email, StaffMemberId, Order, Active, LastAssignedAt.
2. Entra app registration with `BookingsAppointment.ReadWrite.All`.
3. Flow on *appointment created*: read appointment + custom answers → find the center → active ECs sorted by `LastAssignedAt` → `getStaffAvailability` → `PATCH` the appointment's `staffMemberIds` → update `LastAssignedAt`. Concurrency = 1 to avoid double assignment.

Risks called out before building: the originally assigned EC receives then loses the invite; availability shown to customers is computed on the whole pool; confirmation emails on staff change must be tested.
