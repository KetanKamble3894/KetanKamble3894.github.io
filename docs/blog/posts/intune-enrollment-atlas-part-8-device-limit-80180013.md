---
title: "Intune 0x80180013: testing the device limit error"
title_suffix: false
description: "I set an Intune device limit of 1, enrolled a second Windows device and got 0x80180013. Here's what Windows, Entra and Intune logged, and how long the fix took."
date:
  created: 2026-12-30
slug: intune-enrollment-80180013-device-limit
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
  - Enrollment restrictions
series: enrollment-atlas
series_part: 8
series_short: "Over the Intune device limit"
series_result: "0x80180013 on Connect, worked about 5 minutes after raising the limit"
---


# Intune 0x80180013: testing the device limit error

![Banner: Windows enrollment atlas, part 8. Intune 0x80180013: testing the device limit error. In my lab a user with a device limit of 1 got "too many devices" on the second Windows device. Raising the limit to 2 worked about five minutes later. Entra registered, deleted 3 seconds later. Intune: Device cap reached. Retry after 1 minute failed, after 5 worked](../../assets/img/banners/intune-enrollment-atlas-part-8-device-limit-80180013.webp){ .post-cover width="1200" height="630" fetchpriority=high }

What actually happens when a user enrolls one device too many? The error tells you "too many devices", but it doesn't tell you that Entra already registered the device, or that raising the limit doesn't work the second you save it. I set a limit of 1, enrolled a second Windows device, and watched every log I could reach.

<!-- more -->

This is part 8 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

Short version, from my lab: the second device got "Device management could not be enabled" with error -2145910765, which is 0x80180013, and the message "The account has too many devices enrolled to Mobile Device Management (MDM)". Entra registered the device and deleted it again 3 seconds later. Intune reported it as "Device cap reached". After I raised the limit to 2, a retry one minute later still failed. A retry about five minutes later worked.

## How I tested

Two Hyper-V VMs with Windows 11 Enterprise, in a Microsoft 365 E5 trial tenant, on 30 December 2026. Times are Finland time (UTC+2).

The user was `jv-test-enroll-x`, licensed and in the MDM user scope. I gave that user's group a device limit restriction of 1. The tenant's default restriction was still 5, so the test one had the higher priority:

![Device limit restrictions: JV-TEST-DeviceLimit-1 with limit 1 above the default restriction with limit 5](../../assets/img/media/atlas-8-01-limit-restriction.webp)

Both VMs used the same path: a local account first, then **Settings > Accounts > Access work or school > Connect**. That registers the device in Entra and enrolls it in Intune. Neither VM was registered in Windows Autopilot.

That matters, because Microsoft's [enrollment restrictions page](https://learn.microsoft.com/en-us/intune/intune-service/enrollment/enrollment-restrictions-set) says the device limit can't be applied to co-managed, Group Policy, Microsoft Entra joined (including bulk), Windows Autopilot, and device enrollment manager enrollments. For those, it points you to a hard limit in Microsoft Entra ID instead. An Entra join at OOBE wouldn't have tested this restriction at all.

## Device 1

At 21:10 the first VM connected without any problem. Entra showed it as registered, managed by Intune and compliant:

![Entra devices: DESKTOP-TJGVHBT registered, owner jv-test-enroll-x, MDM Microsoft Intune, compliant](../../assets/img/media/atlas-8-02-device-1.webp)

The Intune device list took a few minutes to show it. Entra had it first.

## Device 2: the error

At 21:15 I did the same on the second VM:

![Device management could not be enabled. Error code -2145910765. The account has too many devices enrolled to Mobile Device Management (MDM)](../../assets/img/media/atlas-8-03-error.webp)

Error code -2145910765 is the signed decimal form of **0x80180013**. The message is clear about the cause this time, which isn't true of every enrollment error in this series.

## What Windows logged

In Event Viewer, under **Applications and Services Logs > Microsoft > Windows > DeviceManagement-Enterprise-Diagnostics-Provider**, the **Enrollment** log had the failure at 21:15:05. Event 71 says it directly:

![Event 71: MDM Enroll: Failed (The account has too many devices enrolled to Mobile Device Management (MDM). Delete or unenroll old devices to fix this error.)](../../assets/img/media/atlas-8-04-event-71.webp)

Event 11, in the same second, shows where it stopped:

![Event 11: MDM Enroll: Failed to receive or parse certificate enroll response. Result: The account has too many devices enrolled](../../assets/img/media/atlas-8-05-event-11.webp)

So the device got as far as asking for its MDM certificate, and the answer it got back was "too many devices". The same second also had errors 52 and 59. There was an error-level event 3013 two seconds earlier, but its text said the TPM operation completed successfully, so I'd ignore that one.

## What Entra did

The Entra device audit log shows the same pattern I saw in [part 5](intune-enrollment-atlas-part-5-block-personal-windows.md) and [part 6](intune-enrollment-atlas-part-6-wip-user-scope.md):

![Entra device audit: 21:15:02 Add device and Register device for DESKTOP-EQAVVIS, 21:15:05 Delete device, 21:15:06 Unregister device](../../assets/img/media/atlas-8-06-entra-audit.webp)

At 21:15:02 the device was added and registered by the user. At 21:15:05 it was deleted, and at 21:15:06 unregistered. So if you look in Entra a minute later, there's nothing there for the failed device. The audit log is the only place in Entra that shows it ever tried.

The audit entries took a few minutes to show up after the failure.

## What Intune reported

Under **Devices > Monitor > Enrollment failures**, with **All users** selected, the failure was there within about seven minutes:

![Enrollment failures: 12/30/26 9:15 PM, Device cap reached, Windows10, Access work or school](../../assets/img/media/atlas-8-07-failures-report.webp)

Opening the row gives the reason and the recommended steps:

![Enrollment failure details: The user attempted to enroll more devices than maximum allowed. Recommended steps include raw \n\t characters](../../assets/img/media/atlas-8-08-failure-details.webp)

"The user attempted to enroll more devices than maximum allowed." The recommended steps are useful, but in my tenant they showed literal `\n` and `\n\t` characters in the text, so read past those.

## The fix, and the wait

I raised the restriction from 1 to 2 at 21:24:

![JV-TEST-DeviceLimit-1 properties: device limit 2, changes saved](../../assets/img/media/atlas-8-09-limit-2.webp)

Then I tried Connect again on the second VM at 21:25, about a minute later. Same error:

![Retry at 21:25: still Device management could not be enabled, error -2145910765](../../assets/img/media/atlas-8-10-retry-blocked.webp)

At about 21:29 I tried once more, and it worked. Entra now showed both devices for the user, both managed by Intune and compliant:

![Entra devices: DESKTOP-TJGVHBT and DESKTOP-EQAVVIS, both owned by jv-test-enroll-x, MDM Microsoft Intune, compliant](../../assets/img/media/atlas-8-11-two-devices.webp)

So in my lab the new limit took effect somewhere between one and five minutes after saving. If a user retries right after you change the limit and it still fails, that doesn't mean the fix was wrong. Give it a few minutes.

## What I'd check

- **Find the restriction that applies to the user.** Don't stop at the default one. In my tenant the default said 5 and the user's group said 1. The portal itself says a device must comply with the highest priority restriction assigned to its user.
- **Count the user's enrolled devices in Intune.** In my lab the Intune list lagged a few minutes behind Entra, so refresh before you decide the user has room.
- **Check how the device is enrolling.** Microsoft lists Entra joined, Autopilot, co-managed, Group Policy and device enrollment manager enrollments as not covered by this restriction, and points to the Entra device limit for those.
- **Use the Entra audit log for the failed device.** The device object is gone seconds after the failure, but the audit log keeps the register and delete entries.
- **Wait a few minutes after changing the limit** before you ask the user to try again.

The Intune support team also has a [support tip on device cap reached](https://techcommunity.microsoft.com/t5/intune-customer-success/support-tip-troubleshoot-device-cap-reached-when-enrolling/ba-p/4452273) with the portal steps to change the limit.

## What I haven't tested

Fixing it by deleting or unenrolling an old device instead of raising the limit, the Entra device quota (tested in [part 9](intune-enrollment-atlas-part-9-entra-device-quota-801c000e.md)), Entra join at OOBE, Windows Autopilot, device enrollment manager accounts, co-managed, Group Policy and bulk enrollments, and mobile platforms. I also didn't test how stale records from failed attempts count toward the limit. If you've seen any of these behave differently, tell me on LinkedIn.

## Questions people ask

**What is error 0x80180013 in Intune?**
In my lab, it was the error Windows showed when the user had already reached their Intune device limit: -2145910765, "The account has too many devices enrolled to Mobile Device Management (MDM)".

**Where does Intune show it?**
Under Devices > Monitor > Enrollment failures, as "Device cap reached". It showed up there within about seven minutes in my lab.

**Does the failed device stay in Entra?**
No. Entra registered it and deleted it again 3 seconds later. Only the audit log shows it.

**How long does a new device limit take to apply?**
In my lab, a retry one minute after saving still failed, and a retry about five minutes after saving worked.

**Does the device limit apply to Entra joined or Autopilot devices?**
Microsoft says no, and it points to a hard limit in Microsoft Entra ID for those. I tested only Settings > Connect.

## Next part

[Part 9](intune-enrollment-atlas-part-9-entra-device-quota-801c000e.md): "We couldn't sign you in" and 0x801c000e when the user is at the Entra device quota.

## Sources

- [What are enrollment restrictions?](https://learn.microsoft.com/en-us/intune/intune-service/enrollment/enrollment-restrictions-set), Microsoft Learn
- [Support tip: Troubleshoot device cap reached when enrolling devices into Microsoft Intune](https://techcommunity.microsoft.com/t5/intune-customer-success/support-tip-troubleshoot-device-cap-reached-when-enrolling/ba-p/4452273), Intune Customer Success blog
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is error 0x80180013 in Intune?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab, it was the error Windows showed when the user had already reached their Intune device limit: -2145910765, \"The account has too many devices enrolled to Mobile Device Management (MDM)\"."
      }
    },
    {
      "@type": "Question",
      "name": "Where does Intune show it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Under Devices > Monitor > Enrollment failures, as \"Device cap reached\". It showed up there within about seven minutes in my lab."
      }
    },
    {
      "@type": "Question",
      "name": "Does the failed device stay in Entra?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. Entra registered it and deleted it again 3 seconds later. Only the audit log shows it."
      }
    },
    {
      "@type": "Question",
      "name": "How long does a new device limit take to apply?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab, a retry one minute after saving still failed, and a retry about five minutes after saving worked."
      }
    },
    {
      "@type": "Question",
      "name": "Does the device limit apply to Entra joined or Autopilot devices?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft says no, and it points to a hard limit in Microsoft Entra ID for those. I tested only Settings > Connect."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 30 December 2026, with a Microsoft 365 E5 trial, a test account made for this series and two Hyper-V VMs. Screenshots are from that session, with request, correlation, activity and user IDs partly blurred, the tenant domain hidden and other devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Autopilot and Hyper-V are trademarks of the Microsoft group of companies.*
