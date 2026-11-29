# IT fixed-asset tagging standard

## Problem
The IT fixed-asset register (1,600+ rows, Excel table also used by Power Automate) had hundreds of devices without a tag, inconsistent item types and owners whose email did not match the BU.

## Tag format
`VN.ITD.<BU>.<class>.<mmyy>.<seq>` — unique across the register and its hand-over history.

| Part | Rule |
|---|---|
| BU | From the center prefix (one code per brand) |
| class | `PEQ` personal equipment (named owner, and every laptop) · `CEQ` center equipment (shared mailbox owner, desktops, printers, TVs, projectors) · `INF` network/infrastructure (switches, APs, firewalls, UPS, hypervisor hosts) · `ACC` accessories |
| mmyy | Opening month/year of the center; head-office/shared sites use a fixed default |
| seq | Running number per class, max of register + history + 1 |

## Work done
- Generated tags for ~780 untagged rows and ~200 rows without an opening date; classified network gear, printers and accessories.
- Filled missing item types (509 rows) and serial numbers from per-BU serial sheets.
- **Data-quality checks in Excel:** conditional formatting flags rows where the owner's email domain doesn't match the BU; `SUMPRODUCT` over structured references counts mismatches; formulas to normalise item types.
- Fixed the related flow: `id null` errors came from a Graph `proxyAddresses` lookup that was case-sensitive (`SMTP:` vs `smtp:`) — replaced with a direct UPN lookup and `empty()` guards.
- Checklist for issuing new tags (check serial in all sheets → derive parts → max sequence → never edit old rows).

Not included: the register itself (company data).
