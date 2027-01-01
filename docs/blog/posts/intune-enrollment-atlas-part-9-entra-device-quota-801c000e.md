---
title: "Entra device quota: 0x801C000E behind 'couldn't sign you in'"
title_suffix: false
description: "I set the Entra maximum devices per user to 1 and connected a second Windows device. The screen said sign-in failed, but the sign-in worked."
date:
  created: 2026-12-30
slug: intune-enrollment-801c000e-entra-device-quota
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
  - Device registration
series: enrollment-atlas
series_part: 9
series_short: "At the Entra device quota"
series_result: "\"We couldn't sign you in\", event 204 0x801c000e, nothing in Intune"
---


# Entra device quota: 0x801C000E behind "couldn't sign you in"

![Banner: Windows enrollment atlas, part 9. Entra device quota: 0x801C000E behind couldn't sign you in. In my lab the user was at the Entra maximum of 1 device. The screen said sign-in failed, but the sign-in log said Success. Event 204: 0x801c000e. Entra audit: nothing. Raised to 2: worked on the first retry](../../assets/img/banners/intune-enrollment-atlas-part-9-entra-device-quota-801c000e.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Part 8 hit the Intune device limit. Entra has its own limit, the maximum number of devices per user, and it fails in a very different way. The screen tells the user the sign-in failed. The sign-in log says it worked. Intune shows nothing at all. So where does the evidence end up?

<!-- more -->

This is part 9 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

Short version, from my lab: with the Entra maximum set to 1 and the user already owning one device, Settings > Connect on a second device showed "We couldn't sign you in" with error -894697458 and the reason "DeviceCapReached". The real error was in the User Device Registration log: 0x801c000e, HTTP 400. MDM enrollment never started, Entra created no device object, the sign-in log showed Success, and the Intune enrollment failures report had no row for it. Raising the maximum to 2 fixed it on the first retry.

## How I tested

Same two Hyper-V VMs as [part 8](intune-enrollment-atlas-part-8-device-limit-80180013.md), Windows 11 Enterprise, in a Microsoft 365 E5 trial tenant, on 30 December 2026. Times are Finland time (UTC+2).

The user `jv-test-enroll-x` already owned one device: the first VM, registered in Entra and enrolled in Intune. One enrolled device was below the Intune device limit, so the Intune side wasn't in the way.

Then I set the Entra limit. It's under **Entra ID > Devices > Device settings > Maximum number of devices per user**:

![Entra device settings: Maximum number of devices per user set to Custom, value 1](../../assets/img/media/atlas-9-01-quota-1.webp)

Microsoft's page on [Intune and Entra device limits](https://learn.microsoft.com/en-us/intune/device-enrollment/limits-intune-entra) says this limit applies to devices that are Microsoft Entra joined or Microsoft Entra registered, with some exceptions, and not to Microsoft Entra hybrid joined devices. **Settings > Accounts > Access work or school > Connect** registers the device, so the same path as part 8 tests this limit too.

## The error

At 21:54 I connected the second VM as the same user:

![We couldn't sign you in. Error code -894697458. User is not eligible to enroll a device of type Windows. Reason DeviceCapReached](../../assets/img/media/atlas-9-02-error.webp)

"We couldn't sign you in", error code -894697458 (0xCAAC000E in hex), and the message: User '...' is not eligible to enroll a device of type 'Windows'. Reason 'DeviceCapReached'. The quotes in the message showed up as raw `&amp;#39;` codes, which doesn't help.

Compare that with part 8: "Device management could not be enabled", 0x80180013, "too many devices enrolled to MDM". Both are about device counts. They look nothing alike.

## Where Windows logged it

The DeviceManagement log I used in part 8 had nothing this time. **DeviceManagement-Enterprise-Diagnostics-Provider > Enrollment** showed zero events:

![Event Viewer, DeviceManagement-Enterprise-Diagnostics-Provider Enrollment: Number of events 0](../../assets/img/media/atlas-9-03-mdm-log-empty.webp)

So MDM enrollment never started. The error was one log over, in **Applications and Services Logs > Microsoft > Windows > User Device Registration > Admin**, event 204 at 21:54:34:

![Event 204, User Device Registration: The get join response operation callback failed with exit code: Unknown HResult Error code: 0x801c000e. The server returned HTTP status: 400](../../assets/img/media/atlas-9-04-event-204.webp)

Windows calls 0x801c000e "Unknown", but Microsoft's [Windows Hello error table](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/hello-errors-during-pin-creation) lists 0x801C000E as "Registration quota reached", with the fix to unjoin another device or raise the maximum number of devices per user. The Activity Id in event 204 matched the Correlation Id on the error screen, so you can tie the two together.

## What Entra and Intune showed

The confusing part is the sign-in log. The user's sign-ins at 21:54:29 and 21:54:30 were both **Success**, from Microsoft Authentication Broker to the Microsoft Intune Enrollment resource:

![Sign-in details: Microsoft Authentication Broker, resource Microsoft Intune Enrollment](../../assets/img/media/atlas-9-05-signin-success.webp)

So the user did sign in. What failed was the device registration right after it, as event 204 shows, but the screen still called it a sign-in problem.

The Entra device audit log had nothing for the blocked attempt. It goes straight from my quota change at 21:49 to my next change at 22:01. No "Add device", no "Register device", no "Delete device":

![Entra device audit: entries at 21:49 for the quota change and 22:01 for the next change, nothing at 21:54, then Register device at 22:03](../../assets/img/media/atlas-9-06-entra-audit.webp)

That's different from part 8, where Entra registered the device and deleted it three seconds later. Here no device object was created.

The Intune enrollment failures report had no row for 21:54 either, even 13 minutes later. The two rows at the top are the part 8 failures:

![Intune Enrollment failures: Device cap reached rows at 9:15 PM and 9:25 PM from part 8, nothing at 9:54 PM](../../assets/img/media/atlas-9-07-intune-report.webp)

So for this one, the admin portals tell you very little. The answer was in the error screen and event 204 on the device.

## The fix

I raised the Entra maximum from 1 to 2 at 22:01:

![Entra device settings: Maximum number of devices per user, Custom, value 2](../../assets/img/media/atlas-9-08-quota-2.webp)

The user tried Connect again a couple of minutes later, and it worked on the first try. The audit log shows Add device and Register device at 22:03:19, under two minutes after the change. Entra then listed both devices, both managed by Intune and compliant:

![Entra devices: DESKTOP-TJGVHBT and DESKTOP-EQAVVIS, both owned by jv-test-enroll-x, MDM Microsoft Intune, compliant](../../assets/img/media/atlas-9-09-two-devices.webp)

In part 8, the Intune limit change needed a few minutes before a retry worked. Here my first retry, under two minutes after the change, worked.

## Part 8 and part 9 side by side

| | Intune device limit (part 8) | Entra device quota (part 9) |
|---|---|---|
| Screen | Device management could not be enabled | We couldn't sign you in |
| Code on screen | -2145910765 (0x80180013) | -894697458 (0xCAAC000E) |
| Message | too many devices enrolled to MDM | not eligible to enroll a device of type 'Windows', DeviceCapReached |
| Windows log | DeviceManagement > Enrollment, events 71 and 11 | User Device Registration > Admin, event 204, 0x801c000e |
| Entra audit | Registered, then deleted 3 seconds later | Nothing |
| Sign-in log | Not checked | Success |
| Intune failures report | Device cap reached | No row |
| Fix in my lab | Raise the limit, worked after about 5 minutes | Raise the maximum, worked within 2 minutes |

## What I'd check

- **Read the message under the title.** "We couldn't sign you in" with "DeviceCapReached" in the details is a device count problem. It isn't about the password or MFA.
- **Look at User Device Registration > Admin** on the device. Event 204 with 0x801c000e was the clearest evidence in my lab.
- **Don't trust an empty Intune report** for this. The block happened before MDM enrollment started, so the report had nothing.
- **Count the user's devices in Entra**, registered and joined. In my lab the user owned exactly one, and the maximum was one.
- **Check both limits.** The Intune device limit and the Entra maximum are separate settings, and either one can stop a user.

## What I haven't tested

Entra join at OOBE, Windows Autopilot, hybrid joined devices, mobile platforms, fixing it by deleting an old device instead of raising the maximum, and what happens when both limits are hit at once. If you've seen any of these behave differently, tell me on LinkedIn.

## Questions people ask

**What is 0x801C000E?**
Microsoft's Windows Hello error table lists it as "Registration quota reached". In my lab it showed up in the User Device Registration log when the user had reached the Entra maximum number of devices per user.

**Why does the screen say "We couldn't sign you in"?**
In my lab, the sign-in itself succeeded, and the sign-in log shows Success. The device registration after it failed, and Windows showed that as a sign-in error.

**Why is there nothing in the Intune enrollment failures report?**
MDM enrollment never started, so Intune had nothing to report. The block happened at Entra device registration.

**How is this different from the Intune device limit?**
Different screen, different code, different log, and different traces in Entra and Intune. See the table above, and [part 8](intune-enrollment-atlas-part-8-device-limit-80180013.md) for the Intune side.

**How do I fix it?**
In my lab, raising Entra ID > Devices > Device settings > Maximum number of devices per user fixed it within two minutes. Microsoft also lists unjoining another device as a fix, which I didn't test.

## Next part

[Part 10](intune-enrollment-atlas-part-10-mdm-only-outside-scope.md): outside the MDM user scope, Enroll only in device management still enrolled once the URL was typed in.

## Sources

- [Understand Intune and Microsoft Entra device limit restrictions](https://learn.microsoft.com/en-us/intune/device-enrollment/limits-intune-entra), Microsoft Learn
- [Windows Hello errors during PIN creation](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/hello-errors-during-pin-creation), Microsoft Learn
- [Support tip: Troubleshoot device cap reached when enrolling devices into Microsoft Intune](https://techcommunity.microsoft.com/t5/intune-customer-success/support-tip-troubleshoot-device-cap-reached-when-enrolling/ba-p/4452273), Intune Customer Success blog
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is 0x801C000E?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft's Windows Hello error table lists it as \"Registration quota reached\". In my lab it showed up in the User Device Registration log when the user had reached the Entra maximum number of devices per user."
      }
    },
    {
      "@type": "Question",
      "name": "Why does the screen say \"We couldn't sign you in\"?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab, the sign-in itself succeeded, and the sign-in log shows Success. The device registration after it failed, and Windows showed that as a sign-in error."
      }
    },
    {
      "@type": "Question",
      "name": "Why is there nothing in the Intune enrollment failures report?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "MDM enrollment never started, so Intune had nothing to report. The block happened at Entra device registration."
      }
    },
    {
      "@type": "Question",
      "name": "How is this different from the Intune device limit?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Different screen, different code, different log, and different traces in Entra and Intune. See the table above, and part 8 for the Intune side."
      }
    },
    {
      "@type": "Question",
      "name": "How do I fix it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab, raising Entra ID > Devices > Device settings > Maximum number of devices per user fixed it within two minutes. Microsoft also lists unjoining another device as a fix, which I didn't test."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 30 December 2026, with a Microsoft 365 E5 trial, a test account made for this series and two Hyper-V VMs. Screenshots are from that session, with request, correlation, activity, session, user, object and token IDs partly blurred, the tenant ID, tenant domain and admin account hidden, and other devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Hello, Windows Autopilot and Hyper-V are trademarks of the Microsoft group of companies.*
