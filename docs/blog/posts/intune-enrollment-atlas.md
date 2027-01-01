---
title: "Intune Windows enrollment failures: causes I reproduced"
title_suffix: false
description: "Intune Windows enrollment failures I reproduced in my lab, one cause per part, with what the screen, the event logs and the portal showed for each."
date:
  created: 2026-12-23
  updated: 2027-01-01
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

![Banner: Windows enrollment atlas. I break Intune enrollment on purpose in my lab, one cause per part, and record what the screen, the event logs and the portal show. Part 1: unlicensed user, Part 2: MDM user scope, Part 3: platform block, Part 4: Entra join limited, Part 5: personal block, Part 6: WIP user scope, Part 7: require compliant CA, Part 8: device limit, Part 9: Entra device quota, Part 10: MDM-only outside scope](../../assets/img/banners/intune-enrollment-atlas.webp){ .post-cover width="1200" height="630" fetchpriority=high }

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
| 7 | [Require compliant device CA policy, no exclusion](intune-enrollment-atlas-part-7-ca-require-compliant.md) | Live |
| 8 | [0x80180013 on Connect - user over the Intune device limit](intune-enrollment-atlas-part-8-device-limit-80180013.md) | Live |
| 9 | [0x801C000E behind "We couldn't sign you in" - user at the Entra device quota](intune-enrollment-atlas-part-9-entra-device-quota-801c000e.md) | Live |
| 10 | [Outside the MDM user scope, MDM-only still enrolled](intune-enrollment-atlas-part-10-mdm-only-outside-scope.md) | Live |

## Errors I've reproduced

The same code can come from different causes, so the third column is what told them apart in my lab. For Microsoft's full list of codes, see [Troubleshoot Windows device enrollment errors](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-enrollment/troubleshoot-windows-enrollment-errors).

| What the user saw | Where | What told it apart | Part |
|---|---|---|---|
| `invalid_client`, "we can't connect to the URL for your organization's MDM terms of use" | OOBE | The user had never had an Intune licence | [1](intune-enrollment-atlas-part-1-unlicensed-user.md) |
| No error | OOBE finishes, the device is in Entra but not in Intune | The user is outside the MDM user scope | [2](intune-enrollment-atlas-part-2-mdm-user-scope.md) |
| 80180014, "This feature is not supported" | OOBE | Enrollment failures report says "Device platform blocked" | [3](intune-enrollment-atlas-part-3-platform-restriction.md) |
| 801c03ed, server message "Administrator policy does not allow user ... to device join" | OOBE | Entra join limited to selected users, no device object | [4](intune-enrollment-atlas-part-4-entra-join-restricted.md) |
| 80180014 at OOBE, or -2145910764 from Settings | OOBE or Settings | Enrollment failures report says "Device cannot be enrolled as personal" | [5](intune-enrollment-atlas-part-5-block-personal-windows.md) |
| 0x80192EE7 (-2145833241), "Device management could not be enabled" | Settings > Accounts > Access work or school > Connect | The user is in the WIP user scope | [6](intune-enrollment-atlas-part-6-wip-user-scope.md) |
| No error, enrolled anyway | Settings > Accounts > Access work or school > Connect | Sign-in log showed the policy as Failure. Same policy blocked office.com in Edge InPrivate with 53000 (device state Unregistered). | [7](intune-enrollment-atlas-part-7-ca-require-compliant.md) |
| -2145910765 (0x80180013), "The account has too many devices enrolled to Mobile Device Management (MDM)" | Settings > Accounts > Access work or school > Connect | The user is over their Intune device limit (Intune report: Device cap reached) | [8](intune-enrollment-atlas-part-8-device-limit-80180013.md) |
| -894697458 (0xCAAC000E), "We couldn't sign you in", DeviceCapReached; event 204 0x801c000e | Settings > Accounts > Access work or school > Connect | The user is at the Entra maximum number of devices per user | [9](intune-enrollment-atlas-part-9-entra-device-quota-801c000e.md) |
| "We couldn't auto-discover a management endpoint matching the username entered" | Settings > Accounts > Access work or school > Enroll only in device management | Not the MDM user scope: a user outside it still enrolled once the enrollment URL was typed in | [10](intune-enrollment-atlas-part-10-mdm-only-outside-scope.md) |

Tested a failure I haven't covered, or seen a different result? Tell me on LinkedIn and I'll try it in the lab.

---

*A lab series in my personal tenant. Each part says when and how it was tested. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft Graph, Windows and Windows 11 are trademarks of the Microsoft group of companies.*
