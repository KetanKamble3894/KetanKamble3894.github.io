---
title: 'Intune "block personal" blocked my Entra join until Autopilot'
title_suffix: false
description: "Blocking personally owned Windows devices in Intune also stopped a normal Entra join at OOBE in my lab. The screen said 'not supported'. Autopilot registration let it through."
date:
  created: 2026-12-27
  updated: 2026-12-27
slug: intune-enrollment-block-personal-windows-autopilot
tested: lab-tenant
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - Intune
  - Windows enrollment
  - Windows Autopilot
series: enrollment-atlas
series_part: 5
series_short: "Personal Windows devices blocked"
series_result: "80180014, enrolled once registered in Autopilot"
---

# Intune "block personal" blocked my Entra join until Autopilot

![Banner: Windows enrollment atlas, part 5. Intune "block personal" blocked my Entra join until Autopilot. In my lab a normal Entra join at OOBE was blocked too, and registering the device in Autopilot let it through. 80180014 with no mention of ownership, failures report says personal, Autopilot device enrolled as Corporate](../../assets/img/banners/intune-enrollment-atlas-part-5-block-personal-windows.webp){ .post-cover width="1200" height="630" fetchpriority=high }

If you set "Personally owned devices: Block" for Windows in Intune, which devices does it stop? I expected it to stop people enrolling their own laptops. In my lab it also stopped a plain Entra join at OOBE, the way most work PCs get set up. And the error on screen didn't mention ownership at all.

<!-- more -->

This is part 5 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

In my lab, with personal Windows devices blocked:

| Run | How the device enrolled | Result |
|---|---|---|
| A | Local account, then Settings > Access work or school > Enroll only in device management | Blocked |
| B | Entra join at OOBE | Blocked: joined, then removed 3 seconds later |
| C | Same Entra join, device registered in Windows Autopilot | Enrolled as Corporate |

## How I tested

Same lab as before: one Hyper-V VM restored to a clean OOBE checkpoint, Windows 11 Enterprise, automatic enrollment on, Microsoft 365 E5 trial tenant.

The user was `jv-test-enroll-x`, licensed and in the MDM user scope. I gave that user a Windows restriction with MDM allowed and personally owned devices blocked, at priority 1:

![Windows enrollment restrictions: JV-TEST-Windows-Personal-Block at priority 1, assigned](../../assets/img/media/atlas-5-01-personal-block-restriction.webp)

Runs A and B were on 25 December 2026, run C on 27 December. Times are Finland time (UTC+2).

The "Set device registration policy" entries in the audit logs are my lab script writing the same saved device settings back before each run.

## What Microsoft says

The [enrollment restrictions page](https://learn.microsoft.com/en-us/intune/device-enrollment/restrictions) says that when you block personal Windows devices, Intune only allows enrollments it sees as authorized for corporate use. Autopilot, GPO or co-management, provisioning packages and device enrollment manager accounts are on that list.

The part I didn't expect: an Entra join during Windows setup is marked corporate, but it's still blocked unless the device is registered with Windows Autopilot. The page says this is because this method doesn't give the admin control over each device. "MDM enrollment only" from Settings is blocked as personal.

So I tested all three.

## Run A: Enroll only in device management

I made a local account at OOBE, then went to Settings > Accounts > Access work or school and picked **Enroll only in device management**. At 22:49 I got this:

![Device management could not be enabled, error code -2145910764, message: the MDM server doesn't support this platform or version, consider upgrading your device](../../assets/img/media/atlas-5-02-runA-device-management-not-enabled.webp)

"Device management could not be enabled." The error code is -2145910764, which is 0x80180014 in hex. The message under it says the MDM server "doesn't support this platform or version, consider upgrading your device".

That is the same message as in [part 3](intune-enrollment-atlas-part-3-platform-restriction.md), where I blocked Windows completely. Nothing on this screen says "personal".

The device log says the same. `DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment` has event 71 with the same "consider upgrading your device" text:

![Enrollment event log: event 71 MDM Enroll Failed, the MDM server doesn't support this platform or version](../../assets/img/media/atlas-5-03-runA-event-71.webp)

One surprise in Entra: even this "device management only" path made a registered device for 3 seconds. The device audit log shows it registered at 22:49:11 and deleted at 22:49:14.

## Run B: Entra join at OOBE

This is the normal corporate path. I reset the VM and signed in at OOBE with the work account. At 23:04 I got this:

![OOBE: Something went wrong, This feature is not supported, error code 80180014, correlation ID not available](../../assets/img/media/atlas-5-05-runB-oobe-80180014.webp)

"This feature is not supported", 80180014. The correlation ID and server message both say "Not available". It's the same screen as part 3. The Enrollment log had event 71 again, with the same text as run A.

Entra shows the join happening and then being undone. The device registered at 23:04:19 and was deleted at 23:04:22. Here are both runs in the device audit log:

![Entra device audit log: register and delete for run A at 22:49 and run B at 23:04](../../assets/img/media/atlas-5-04-entra-audit-runs-a-b.webp)

## The only place that says "personal"

The Intune enrollment failures report. Run A's row was there about 17 minutes later, run B's about 8 minutes later:

![Intune enrollment failures: Device cannot be enrolled as personal, once for Access work or school and once for Microsoft Entra Join](../../assets/img/media/atlas-5-06-failures-personal-runs-a-b.webp)

Both say **Device cannot be enrolled as personal**. The enrollment method column tells them apart: "Access work or school" for run A and "Microsoft Entra Join" for run B. The bottom row is part 3's full Windows block, which shows as "Device platform blocked".

So a user and the device log can't tell an ownership block from a platform block. The report can.

## Run C: the same join, with Autopilot

I imported the VM's hardware hash into Windows Autopilot. The import took a couple of minutes:

![Windows Autopilot devices: the lab VM registered, group tag LAB, profile status Not assigned](../../assets/img/media/atlas-5-07-autopilot-registered.webp)

Then I reset the VM, put the same block back, and signed in at OOBE as the same user at 00:17. This time setup carried on and the VM ended up at the Windows sign-in screen with the work account.

The device audit log shows the join at 00:17:11 and then updates from Intune's compliance and grouping services. There's no delete this time:

![Entra device audit log for run C: register device success, Intune updates, no delete](../../assets/img/media/atlas-5-08-entra-audit-run-c-no-delete.webp)

In Intune the device is there as **Corporate** and Compliant, and no new row appeared in the failures report:

![Intune Windows devices: DESKTOP-TJGVHBT, Intune, Corporate, Compliant](../../assets/img/media/atlas-5-09-intune-corporate-enrolled.webp)

The profile status said "Not assigned" right after the import and "Assigned" when I checked again after the run. I didn't catch it at the moment of sign-in, so I can't say whether the profile played any part. What I can say is that the device was registered in Autopilot. The only other difference from run B was that I'd deleted old records of earlier test devices on this VM first (more on that below).

### My first try at run C failed

The first time, the join failed with 801c03f2 and a "Resource ... does not exist" message. The Autopilot import had attached itself to an old Entra device object, left over from an earlier test on the same VM, and Intune still had an old record for it too. I deleted the old Intune record, the Autopilot record and the old Entra objects, imported the hash again, and the clean run above worked. If you test this on a reused machine, clean up first.

## What I'd check in your tenant

- **Before you block personal Windows devices,** make sure your corporate devices come in through a path Microsoft lists as corporate, like Autopilot. In my lab a plain Entra join at OOBE was blocked.
- **80180014 with "consider upgrading your device"** doesn't always mean a platform block. Open Devices > Monitor > Enrollment failures and read the Failure column. In my lab it took 8 to 17 minutes to show up.
- **Check the enrollment method column** in the same report. It tells you which path the user tried.
- **In Entra, look at the device audit log.** In runs A and B the device was gone from the device list again within 3 seconds.
- **When you register an old machine in Autopilot,** clean up its old Intune record and Entra objects first.

## What I haven't tested

Corporate device identifiers (Microsoft lists them as another way to mark a device corporate), a device enrollment manager account, provisioning packages, co-management and Windows Autopilot device preparation. I also didn't check whether the Autopilot profile has to be assigned or whether registration alone is enough. If you've seen any of these, tell me on LinkedIn.

## Questions people ask

**Does blocking personal Windows devices block Entra join at OOBE?**
It did in my lab, unless the device was registered in Windows Autopilot. Microsoft's enrollment restrictions page describes the same behavior.

**What error does the user see?**
80180014, "This feature is not supported" at OOBE. From Settings it was "Device management could not be enabled" with -2145910764, which is the same code. Neither screen mentions ownership.

**Where can I see that it was the personal block?**
In the Intune enrollment failures report. The Failure column said "Device cannot be enrolled as personal".

**Did Autopilot fix it?**
Yes, in my lab. With the device registered in Autopilot and the block still on, the same Entra join enrolled and showed as Corporate.

## Next part

[Part 6](intune-enrollment-atlas-part-6-wip-user-scope.md): 0x80192EE7 when adding a work account from Settings, with a leftover WIP user scope.

## Sources

- [Overview of enrollment restrictions](https://learn.microsoft.com/en-us/intune/device-enrollment/restrictions), Microsoft Learn
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Does blocking personal Windows devices block Entra join at OOBE?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "It did in my lab, unless the device was registered in Windows Autopilot. Microsoft's enrollment restrictions page describes the same behavior."
      }
    },
    {
      "@type": "Question",
      "name": "What error does the user see?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "80180014, \"This feature is not supported\" at OOBE. From Settings it was \"Device management could not be enabled\" with -2145910764, which is the same code. Neither screen mentions ownership."
      }
    },
    {
      "@type": "Question",
      "name": "Where can I see that it was the personal block?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In the Intune enrollment failures report. The Failure column said \"Device cannot be enrolled as personal\"."
      }
    },
    {
      "@type": "Question",
      "name": "Did Autopilot fix it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, in my lab. With the device registered in Autopilot and the block still on, the same Entra join enrolled and showed as Corporate."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 25 and 27 December 2026, with a Microsoft 365 E5 trial, a test account made for this series and one Hyper-V VM. Screenshots are from those sessions, with request, correlation and object IDs and the serial number partly blurred, and the tenant domain hidden. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Autopilot and Hyper-V are trademarks of the Microsoft group of companies.*
