---
title: "Error 801c03ed at OOBE: when Entra join is limited to selected users"
title_suffix: false
description: "Entra join limited to selected users stopped a Windows device at OOBE with 801c03ed. No device object, no Intune entry, and a sign-in log that says Success. Enrollment atlas, part 4."
date:
  created: 2026-12-25
  updated: 2026-12-27
slug: intune-enrollment-801c03ed-entra-join-restricted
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
series_part: 4
series_short: "Entra join limited to selected users"
series_result: "801c03ed, no device object"
---

# Error 801c03ed at OOBE: when Entra join is limited to selected users

![Banner: Windows enrollment atlas, part 4. Error 801c03ed at OOBE: when Entra join is limited to selected users. In my lab the join was refused after a successful sign-in. No device object in Entra and nothing in Intune. Error 801c03ed at OOBE, no Entra device object, sign-in log Success](../../assets/img/banners/intune-enrollment-atlas-part-4-entra-join-restricted.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Part 3 was an Intune restriction. This one stops a step earlier, in Entra, before Intune hears anything. It has the most honest error message of the whole series, and it leaves the fewest traces.

<!-- more -->

This is part 4 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

In my lab, with "Users may join devices to Microsoft Entra" set to **Selected**, a user who isn't on that list was stopped at OOBE with **801c03ed**. The server message named the reason. No device object was created in Entra, the Intune enrollment log on the device stayed empty, nothing reached Intune's enrollment failures report, and Entra's sign-in log showed the user's sign-ins as **Success**.

## How I tested

Same lab as before: one Hyper-V VM restored to a clean OOBE checkpoint, Windows 11 Enterprise, Entra join at OOBE with automatic enrollment, Microsoft 365 E5 trial tenant.

For this run, on 25 December 2026:

- **The user:** `jv-test-enroll-x`, licensed and in the MDM user scope group. The Windows block from part 3 was removed first.
- **The change:** in **Entra > Devices > Device settings**, "Users may join devices to Microsoft Entra" set to **Selected**, with only one other test user on the list.

![Entra device settings: Users may join devices to Microsoft Entra set to Selected, 1 member selected](../../assets/img/media/atlas-4-01-join-selected.webp)

![Members allowed to join devices: only the other test user](../../assets/img/media/atlas-4-02-join-members-ok-only.webp)

This setting is tenant-wide. While it was on, nobody else in the lab tenant could join a device either, me included. I set it back to **All** straight after the test.

Times below are Finland time (UTC+2) unless I write UTC.

## What Microsoft says

I didn't find 801c03ed on Microsoft's troubleshooting pages. On [Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/538122/azure-ad-join-error-801c03ed), a Microsoft moderator explains it as an administrator policy that doesn't allow the user to join devices, and points to the same Device settings page. So the cause I set up matches what's said there.

## What the user sees

At 21:39 I signed in at OOBE as the test user:

![OOBE: Something went wrong, error code 801c03ed, server message Administrator policy does not allow user to device join](../../assets/img/media/atlas-4-03-oobe-801c03ed.webp)

> Confirm you are using the correct sign-in information and that your organization uses this feature. You can try to do this again or contact your system administrator with the error code 801c03ed.

The friendly text is vague. The **Server message** underneath isn't: "Administrator policy does not allow user ... to device join", with the tenant ID and the user's object ID in it. I've hidden the tenant ID here and half blurred the object ID. There's also a correlation ID. Compared with the earlier parts, this is the screen I'd most like a user to send me.

## What the device logs

Event Viewer from the OOBE screen (Shift+F10, then `eventvwr`), **User Device Registration / Admin**. Only six events, all within two seconds:

![User Device Registration log: event 204, get join response failed, error 0x801c03ed, HTTP status 400](../../assets/img/media/atlas-4-04-udr-204-801c03ed.webp)

Event **204**: "The get join response operation callback failed ... Error code: 0x801c03ed ... The server returned HTTP status: 400". Its **Activity Id** is the same as the correlation ID on the OOBE screen, so you can match a user's screenshot to the device log.

There's no join-success event and no unjoin. In part 3 the device joined, then Windows removed the join five seconds later. Here it never got joined at all.

The MDM side confirms that. `DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment`, where part 3's failure was logged, has **zero events**:

![MDM Enrollment log: number of events 0](../../assets/img/media/atlas-4-05-mdm-enrollment-log-empty.webp)

## What Entra and Intune show

### Entra device audit log

The only entries from that evening are my own two changes to the device registration policy at 21:32. Nothing for the user's attempt at 21:39. No add, no register, no delete:

![Entra device audit log: only two Set device registration policy entries on 25 December, no device entries for the test user that day](../../assets/img/media/atlas-4-06-entra-audit-no-device.webp)

That's the opposite of part 3, where the audit log showed the device being registered and then deleted.

### Entra sign-in log

The user's sign-ins at 21:39 show **Success**. One failure just before them was me mistyping the password.

![Entra sign-in log: test user sign-ins at 21:39 with status Success](../../assets/img/media/atlas-4-07-signins-success.webp)

So if you start from the sign-in log, everything looks fine. The sign-in worked. The join was refused after it.

### Intune enrollment failures report

Fifteen minutes after the attempt, the only row was part 3's entry from the night before. Nothing for this one:

![Intune enrollment failures: only the 24 December Device platform blocked row, nothing new](../../assets/img/media/atlas-4-08-failures-no-new-entry.webp)

That fits with everything else here. The device never reached Intune, so Intune has nothing to report.

## What I'd check in your tenant

- **801c03ed at OOBE:** look at **Entra > Devices > Device settings > Users may join devices to Microsoft Entra**. If it's Selected, check whether the user, or a group they're in, is on the list.
- **Read the Server message.** In my test it named the reason exactly. Ask users for a photo of the whole screen, not just the code.
- **Match the correlation ID** to event 204 in `User Device Registration/Admin` on the device. In my test they were the same value.
- **Don't expect traces in Entra or Intune.** No device object, nothing in the device audit log for the attempt, nothing in Intune's failures report, and sign-ins that show Success.
- **Remember it's tenant-wide.** Changing this setting affects every Entra join in the tenant, including joins by admins.

## What I haven't tested

A group on the Selected list instead of a single user, Autopilot, Entra registration (the setting below it), and the "Require Multifactor Authentication to register or join devices" setting on the same page. If you've watched any of those, tell me on LinkedIn.

## Questions people ask

**What does 801c03ed mean at OOBE?**
In my lab it came from "Users may join devices to Microsoft Entra" being set to Selected without that user on the list. The server message on the error screen said so.

**Does the device show up anywhere?**
Not in my test. No Entra device object, nothing in the device audit log for the attempt, and nothing in Intune.

**Does the sign-in log show a failure?**
No. The user's sign-ins showed Success. The join was refused after the sign-in.

**Which event log shows it?**
`Microsoft-Windows-User Device Registration/Admin`, event 204, with 0x801c03ed and HTTP 400. The MDM Enrollment log had nothing.

## Next part

[Part 5](intune-enrollment-atlas-part-5-block-personal-windows.md): blocking personal Windows devices also blocked Entra join at OOBE until the device was in Autopilot.

## Sources

- [Azure AD Join error 801c03ed](https://learn.microsoft.com/en-us/answers/questions/538122/azure-ad-join-error-801c03ed), Microsoft Q&A
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What does 801c03ed mean at OOBE?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it came from \"Users may join devices to Microsoft Entra\" being set to Selected without that user on the list. The server message on the error screen said so."
      }
    },
    {
      "@type": "Question",
      "name": "Does the device show up anywhere?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not in my test. No Entra device object, nothing in the device audit log for the attempt, and nothing in Intune."
      }
    },
    {
      "@type": "Question",
      "name": "Does the sign-in log show a failure?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. The user's sign-ins showed Success. The join was refused after the sign-in."
      }
    },
    {
      "@type": "Question",
      "name": "Which event log shows it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft-Windows-User Device Registration/Admin, event 204, with 0x801c03ed and HTTP 400. The MDM Enrollment log had nothing."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 25 December 2026, with a Microsoft 365 E5 trial, test accounts made for this series and one Hyper-V VM. Screenshots are from that session, with object and correlation IDs half blurred, the tenant ID and tenant domain hidden, and sign-in IP addresses and locations hidden. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Q&A, Windows, Windows 11, Windows Autopilot and Hyper-V are trademarks of the Microsoft group of companies.*
