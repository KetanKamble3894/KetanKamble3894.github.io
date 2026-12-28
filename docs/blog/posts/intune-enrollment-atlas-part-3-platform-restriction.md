---
title: "Intune error 80180014 at OOBE: what a Windows platform block does"
title_suffix: false
description: "Intune error 80180014 at OOBE: in my lab a Windows platform restriction blocked enrollment. The device joined Entra, then unjoined 5 seconds later. Part 3."
date:
  created: 2026-12-24
  updated: 2026-12-25
slug: intune-enrollment-80180014-platform-restriction
tested: lab-tenant
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - Intune
  - Windows enrollment
  - Microsoft Entra
series: enrollment-atlas
series_part: 3
series_short: "Windows platform restriction"
series_result: "80180014, Entra join undone 5 seconds later"
---

# Intune error 80180014 at OOBE: what a Windows platform block does

![Banner: Windows enrollment atlas, part 3. Intune error 80180014 at OOBE: what a Windows platform block does. In my lab the device joined Entra, then unjoined itself 5 seconds later. The failures report caught up after a delay. Error 80180014 at OOBE, Entra join undone, Device platform blocked](../../assets/img/banners/intune-enrollment-atlas-part-3-platform-restriction.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Parts 1 and 2 of this series were mostly about failures nobody sees. In this one the user gets a proper error screen. The trouble is around it. The message points the wrong way and the log most people open is empty. The device you'd go looking for in Entra is gone too.

<!-- more -->

This is part 3 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

In my lab, a Windows device platform restriction set to **Block** stopped the user at OOBE with error **80180014**. Behind the screen, the device had already joined Entra, and Windows unjoined it again 5 seconds later. Entra's device list ends up empty. The audit log, the Enrollment event log and, after a delay, the enrollment failures report show what happened.

## How I tested

Same lab as before: one Hyper-V VM restored to a clean OOBE checkpoint, Windows 11 Enterprise, Entra join at OOBE with automatic enrollment, Microsoft 365 E5 trial tenant.

For this run, on 24 December 2026:

- **The user:** `jv-test-enroll-x`, licensed (Intune's Troubleshoot pane said **Intune licensed**) and **in** the MDM user scope group. So licence and scope from parts 1 and 2 are both fine.
- **The restriction:** a new Windows device platform restriction, `JV-TEST-Windows-Block`, with **MDM: Block**, priority 1, assigned only to a group that contains this user.
- **Clean start:** I deleted the user's old device from Intune and from Entra first, because [part 2](intune-enrollment-atlas-part-2-mdm-user-scope.md) showed that the VM rejoins its old Entra object otherwise.

![Restriction properties: platform Windows, MDM Block, assigned to the test group](../../assets/img/media/atlas-3-01-restriction-mdm-block.webp){ width="1106" height="442" loading=lazy }

One detail on that page: the restrictions blade has the subtitle "Device enrollment with Company Portal". I was curious whether a block would reach an Entra join at OOBE at all. It did.

Times below are Finland time (UTC+2) unless I write UTC.

## What does Microsoft say 80180014 means?

The [Windows enrollment troubleshooting page](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-enrollment/troubleshoot-windows-enrollment-errors) lists `0x80180014` with the text "Your organization does not support this version of Windows". The cause it gives is Windows MDM enrollment being disabled in the tenant, and the fix is to set **Windows (MDM)** to **Allow** in the device type restriction.

The cause matched my setup, but the wording on my screen was different.

## What the user sees

At 23:32 I signed in at OOBE. After the account step:

![OOBE: Something went wrong. This feature is not supported. Contact your system administrator with the error code 80180014](../../assets/img/media/atlas-3-02-oobe-80180014.webp){ width="776" height="582" loading=lazy }

> This feature is not supported. Contact your system administrator with the error code 80180014.

Server error code 80180014, no correlation ID, no server message, and a **Try again** button. That isn't the "does not support this version of Windows" text from the docs. It's clear enough that the user stops, though, and the code is searchable.

## Where the device logs it, and where it doesn't

I opened Event Viewer from the OOBE screen (Shift+F10, then `eventvwr`).

The log people usually check first, `DeviceManagement-Enterprise-Diagnostics-Provider/Admin`, had nothing from tonight. Its newest event was from 14 December, before my checkpoint:

![MDM Admin log: 197 events, newest from 14 December, nothing from the failed enrollment](../../assets/img/media/atlas-3-03-mdm-admin-log-nothing-new.webp){ width="776" height="528" loading=lazy }

The failure is one folder down, in the **Enrollment** log of the same provider. Ten events, all within three seconds of the error screen:

![MDM Enrollment log: event 71 MDM Enroll Failed, the MDM server doesn't support this platform or version, consider upgrading your device](../../assets/img/media/atlas-3-04-mdm-enrollment-log-event71.webp){ width="776" height="528" loading=lazy }

Event **71**: "MDM Enroll: Failed (The Mobile Device Management (MDM) server doesn't support this platform or version, consider upgrading your device.)" Around it, errors **11, 52, 59** and **3013**.

"Consider upgrading your device." The real reason was a restriction an admin assigned to that user's group. If you troubleshoot from that sentence alone, you'll be looking at Windows versions for nothing.

A note on the times in these screenshots: OOBE showed them as 1:32 PM. The error screen's own timestamp was 21:32:47 UTC, so the OOBE clock in my VM was eight hours behind UTC.

## The join that undid itself

Then **User Device Registration / Admin**:

![User Device Registration log: join events, then event 110, registration status cleared, join type 8 DEVICE_UNJOIN](../../assets/img/media/atlas-3-05-udr-event110-unjoin.webp){ width="776" height="528" loading=lazy }

Join events at :42 and :43. Then at :48, event **110**: "The registration status has been successfully cleared from the device. Join type: 8 (DEVICE_UNJOIN)."

So the device joined Entra, Intune refused the enrollment, and Windows removed the join again. Entra's audit log shows the same thing from the other side:

![Entra device audit: register device at 23:32:44, then delete device and unregister device at 23:32:48](../../assets/img/media/atlas-3-06-entra-audit-join-and-undo.webp){ width="884" height="210" loading=lazy }

- 23:32:43: a first **Add device** attempt fails, then at 23:32:44 the add, owner and user steps go through and **Register device** succeeds for the user.
- 23:32:48: **Delete device** and **Unregister device**, both by the Device Registration Service.

In Entra the device existed for four seconds, from :44 to :48. And the device list afterwards has no device for that user at all:

![Entra all devices: no device for the test user after the blocked enrollment](../../assets/img/media/atlas-3-07-entra-no-device-left.webp){ width="1070" height="292" loading=lazy }

If a user calls about this and you search Entra for their device, you won't find it. Only the audit log shows it.

## The enrollment failures report, eventually

Three minutes after the block, Intune's enrollment failures report had nothing. About 18 minutes after, it did:

![Intune enrollment failures: 24 December 11:32 PM, Device platform blocked, Windows10, Microsoft Entra Join](../../assets/img/media/atlas-3-08-enrollment-failures-platform-blocked.webp){ width="1106" height="182" loading=lazy }

**Device platform blocked**, Windows10, enrollment method **Microsoft Entra Join**, the right user and time. That's the first time in this series the report showed anything. Parts 1 and 2 never got an entry, not even for the never-licensed user who was blocked at OOBE in part 1.

## What I'd check in your tenant

- **80180014 at OOBE:** look at device platform restrictions that apply to the user, by group and priority, not just the default one. In my test the block came from a priority 1 restriction on a small group.
- **Event logs:** on the device, check `DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment` as well as `/Admin`. Event 71 was there. Admin had nothing.
- **Don't trust the device's wording:** "consider upgrading your device" was wrong for my case.
- **Entra:** a blocked device may not be in the device list at all. Check the device audit log for a register followed by delete and unregister.
- **The failures report:** give it time. In my lab it took somewhere between 3 and 18 minutes to show the entry.

## What I haven't tested

Company Portal enrollment with the same restriction, the personal-device block (a separate setting), a version range instead of a full block, Autopilot, and what happens if the user clicks **Try again** after the restriction is removed. If you've seen any of those, tell me on LinkedIn.

## Questions people ask

**What does 80180014 mean at OOBE?**
In my lab it came from a Windows device platform restriction set to Block for that user's group. Microsoft's troubleshooting page lists the same code for Windows MDM enrollment being disabled.

**Does the device stay joined to Entra?**
No. It joined, then Windows unjoined it 5 seconds later. Entra's audit log shows both.

**Which event log shows the failure?**
`Microsoft-Windows-DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment`, event 71. The Admin log next to it had nothing.

**Does it show in Intune's enrollment failures report?**
Yes, as "Device platform blocked", but not straight away. It was empty after 3 minutes and showed the entry after about 18.

## Next part

[Part 4](intune-enrollment-atlas-part-4-entra-join-restricted.md): error 801c03ed at OOBE when Entra join is limited to selected users.

## Sources

- [Troubleshoot Windows device enrollment errors in Intune](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-enrollment/troubleshoot-windows-enrollment-errors), Microsoft Learn

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What does 80180014 mean at OOBE?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it came from a Windows device platform restriction set to Block for that user's group. Microsoft's troubleshooting page lists the same code for Windows MDM enrollment being disabled."
      }
    },
    {
      "@type": "Question",
      "name": "Does the device stay joined to Entra?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. It joined, then Windows unjoined it 5 seconds later. Entra's audit log shows both."
      }
    },
    {
      "@type": "Question",
      "name": "Which event log shows the failure?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft-Windows-DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment, event 71. The Admin log next to it had nothing."
      }
    },
    {
      "@type": "Question",
      "name": "Does it show in Intune's enrollment failures report?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, as \"Device platform blocked\", but not straight away. It was empty after 3 minutes and showed the entry after about 18."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 24 December 2026, with a Microsoft 365 E5 trial, a test account made for this series and one Hyper-V VM. Screenshots are from that session, with object IDs half blurred, the tenant ID and tenant domain hidden and other devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Autopilot, Company Portal and Hyper-V are trademarks of the Microsoft group of companies.*
