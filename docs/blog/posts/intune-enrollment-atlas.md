---
title: "Windows enrollment atlas: I break Intune enrollment on purpose"
title_suffix: false
description: "Windows enrollment atlas: a lab series where I break Intune enrollment one cause at a time and record what the screen, the event logs and the portal show."
date:
  created: 2026-12-23
  updated: 2026-12-27
slug: intune-enrollment-atlas
tested: lab-tenant
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - Intune
  - Windows enrollment
---

# Windows enrollment atlas: I break Intune enrollment on purpose

![Banner: Windows enrollment atlas. I break Intune enrollment on purpose in my lab, one cause per part, and record what the screen, the event logs and the portal show. Part 1: unlicensed user, Part 2: MDM user scope, Part 3: platform block, Part 4: Entra join limited, Part 5: personal block, Part 6: WIP user scope](../../assets/img/banners/intune-enrollment-atlas.webp){ .post-cover width="1200" height="630" fetchpriority=high }

When Windows enrollment fails, the error on the user's screen rarely names the real cause, and the docs list error codes without showing you what each failure looks like end to end. So I'm breaking enrollment on purpose in my lab tenant, one cause per post, and writing down what I actually see.

<!-- more -->

## How every part works

Every part starts from the same clean Windows 11 VM checkpoint. I change one thing in the tenant, sign in at OOBE and collect:

- what the user sees on screen
- `dsregcmd` and the enrollment event logs inside the VM
- what Entra and Intune record, through the portal and a read-only Graph script
- whether the enrollment failures report shows anything

Every part compares against the same baseline: a licensed user in scope, who joins Entra and enrolls in Intune in about four seconds with nothing in the failures report.

Each part says what Microsoft's docs say should happen, what happened in my lab, and what to check in your own tenant. It's one trial tenant, so treat every result as something I saw in my lab and test it in yours.

## The parts

| Part | What I break | Status |
|---|---|---|
| 1 | [The user has no Intune licence](intune-enrollment-atlas-part-1-unlicensed-user.md) | Live |
| 2 | [The user isn't in the MDM user scope](intune-enrollment-atlas-part-2-mdm-user-scope.md) | Live |
| 3 | [Windows blocked by a device platform restriction (80180014)](intune-enrollment-atlas-part-3-platform-restriction.md) | Live |
| 4 | [801c03ed at OOBE - Entra join limited to selected users](intune-enrollment-atlas-part-4-entra-join-restricted.md) | Live |
| 5 | [Block personal Windows devices - Entra join blocked until Autopilot](intune-enrollment-atlas-part-5-block-personal-windows.md) | Live |
| 6 | [0x80192EE7 on Connect - leftover WIP user scope](intune-enrollment-atlas-part-6-wip-user-scope.md) | Live |

Tested a failure I haven't covered, or seen a different result? Tell me on LinkedIn and I'll try it in the lab.

---

*A lab series in my personal tenant. Each part says when and how it was tested. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft Graph, Windows and Windows 11 are trademarks of the Microsoft group of companies.*
