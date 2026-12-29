---
title: "0x80192EE7 on Connect: a leftover WIP scope in Intune"
title_suffix: false
description: "In my lab, a user in the old WIP user scope couldn't add a work account from Settings: 0x80192EE7. With the scope set to None, the same Connect enrolled."
date:
  created: 2026-12-27
slug: intune-enrollment-80192ee7-wip-user-scope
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
series_part: 6
series_short: "Leftover WIP user scope"
series_result: "0x80192EE7 on Connect from Settings"
---

# 0x80192EE7 on Connect: a leftover WIP scope in Intune

![Banner: Windows enrollment atlas, part 6. 0x80192EE7 on Connect: a leftover WIP scope in Intune. In my lab a user still in the old WIP user scope couldn't add a work account from Settings. With the scope set to None, the same Connect enrolled. 0x80192EE7 from Settings, registered and deleted 1 second later, WIP scope None: enrolled](../../assets/img/banners/intune-enrollment-atlas-part-6-wip-user-scope.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Open **Devices > Windows > Enrollment > Automatic Enrollment** in Intune. Under the MDM user scope there's a second scope. It used to be called the MAM user scope. Now it's labelled **Windows Information Protection (WIP) user scope**. If yours is still set to Some or All, this part is for you.

<!-- more -->

This is part 6 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

In my lab, with the user in both the MDM user scope and the WIP user scope, adding a work account from Settings failed with "Device management could not be enabled" and 0x80192EE7. Entra registered the device and deleted it 1 second later. The WIP discovery host in the portal didn't resolve in DNS. With the WIP scope set to None, the same Connect registered the device and enrolled it in Intune.

## How I tested

Same lab as before: one Hyper-V VM restored to a clean OOBE checkpoint, Windows 11 Enterprise, Microsoft 365 E5 trial tenant. Both runs were on 27 December 2026. Times are Finland time (UTC+2).

The user was `jv-test-enroll-x`, licensed. For run A my lab script put the user's group in the MDM user scope **and** the WIP user scope:

![Automatic Enrollment: MDM user scope Some, WIP user scope Some, WIP discovery URL wip.mam.manage.microsoft.com/Enroll](../../assets/img/media/atlas-6-01-mdm-and-wip-scope.webp)

The WIP discovery URL is `https://wip.mam.manage.microsoft.com/Enroll`. The MDM URLs are the defaults.

The path was the one people use on their own PC: a local account at OOBE (Sign-in options > Domain join instead), then **Settings > Accounts > Access work or school > Connect** and a sign-in with the work account. Not "Join this device to Microsoft Entra ID".

## What Microsoft says

Microsoft's [Windows enrollment guide](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/guide) still describes the second scope under its old meaning: the organization account is managed, and the device is registered in Entra but not managed by Intune.

WIP itself is on its way out. In 2022 the Intune team wrote that Intune [will be discontinuing future investments in managing and deploying WIP](https://techcommunity.microsoft.com/blog/intunecustomersuccess/support-tip-end-of-support-guidance-for-windows-information-protection/3580091). When someone asked about the renamed setting on Tech Community, a Microsoft employee [answered](https://techcommunity.microsoft.com/event/microsoftintuneevents/microsoft-application-management-mam-for-windows/3971629/comments/3998265) that the "WIP user scope" only applies to the WIP feature, not to the newer MAM for Windows.

I didn't find a Microsoft page that describes what Connect does today when a user is in this scope. So I tested it.

## Run A: user in the WIP scope

At 22:21 I clicked Connect and signed in. This came back:

![Device management could not be enabled, Error Code -2145833241, Message: Unknown error code 0x80192ee7](../../assets/img/media/atlas-6-02-connect-80192ee7.webp)

"Device management could not be enabled." The error code is -2145833241, which is 0x80192EE7 in hex. The message only says "Unknown error code".

The low part of that code, 0x2EE7, is 12007. That's the standard Windows networking error for a host name that can't be resolved.

The device log has two errors in `DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment`, both at 22:21:12. Event 71 repeats the code:

![Enrollment log: event 71, MDM Enroll: Failed (Unknown Win32 Error code: 0x80192ee7)](../../assets/img/media/atlas-6-03-enrollment-event-71.webp)

Event 9 says which step failed:

![Enrollment log: event 9, MDM Enroll: Certificate enrollment request sending failed, 0x80192ee7](../../assets/img/media/atlas-6-04-enrollment-event-9.webp)

"Certificate enrollment request sending failed." Neither event names the address it tried to reach. The Admin log next to it had nothing new.

In Entra, the device audit log shows the registration happening and being undone in the same second:

![Entra device audit log: add and register device at 22:21:12, delete and unregister at 22:21:13](../../assets/img/media/atlas-6-05-entra-audit-register-delete.webp)

Registered at 22:21:12, deleted at 22:21:13. So the network was fine, Entra registration worked, and the management step after it failed and took the registration down with it.

## The DNS check

From the Hyper-V host on the same network, I looked up both hosts from the Automatic Enrollment page:

```powershell
Resolve-DnsName wip.mam.manage.microsoft.com
# Resolve-DnsName: wip.mam.manage.microsoft.com : DNS name does not exist.

Resolve-DnsName enrollment.manage.microsoft.com
# resolves (CNAME chain to an Azure Front Door address)
```

The WIP discovery host doesn't exist in DNS. The MDM discovery host does. That fits a "name not resolved" error on the management step. I'm careful with the wording here because the device log doesn't name the host. The contrast run below is what points at the scope.

## Run B: WIP scope set to None

I set the WIP user scope to None. The MDM user scope was now All instead of Some, so the user was still in it, as in run A. When you change it, the portal also shows this note: "Creating new WIP without enrollment policies (WIP-ME) is no longer supported."

![Automatic Enrollment after the change: MDM user scope All, WIP user scope None, note that WIP-ME is no longer supported](../../assets/img/media/atlas-6-06-wip-scope-none.webp)

Same VM, same local account, same Connect, at 22:45. This time Windows went on to set up Windows Hello for the work account:

![Use Windows Hello to access your account, after Connect](../../assets/img/media/atlas-6-07-connect-windows-hello.webp)

Settings then listed it as a work or school account:

![Settings, Your accounts: the test user listed as Work or school account](../../assets/img/media/atlas-6-08-work-account-connected.webp)

In Entra the new device stayed. It's Microsoft Entra registered, with MDM Microsoft Intune and compliant Yes (the other row is the joined object from an earlier test on this VM):

![Entra devices: DESKTOP-TJGVHBT, Microsoft Entra registered, MDM Microsoft Intune, compliant, registered 22:45](../../assets/img/media/atlas-6-09-entra-registered-intune.webp)

| | WIP user scope Some | WIP user scope None |
|---|---|---|
| Connect from Settings | "Device management could not be enabled", 0x80192EE7 | Connected, Windows Hello set up |
| Entra | Registered, deleted 1 second later | Registered, stays |
| Intune | Nothing | Enrolled, compliant |

The only thing that changed for this user between the runs was the WIP user scope.

## What I'd check in your tenant

- **Open Automatic Enrollment** and look at the WIP user scope. If it's Some or All and you don't run WIP, that's the first thing I'd look at.
- **0x80192EE7 or -2145833241** when users add a work account from Settings: check whether they're in that scope.
- **Look at the Enrollment log as well as Admin.** In my lab the two errors were in `DeviceManagement-Enterprise-Diagnostics-Provider/Enrollment`, event 71 and event 9.
- **The Entra device audit log** shows a register and a delete in the same second. The device list won't show anything.
- **Run Resolve-DnsName** against the discovery URLs on that page. It takes a minute and tells you if a host is gone.

## What I haven't tested

Office or Teams sign-in on a personal PC, the newer MAM for Windows with Edge, a user in the WIP scope but not the MDM scope and Entra join at OOBE with the WIP scope set. If you've seen any of these, tell me on LinkedIn.

## Questions people ask

**What does 0x80192EE7 mean when adding a work account?**
In my lab it came with "Device management could not be enabled" and event 9 "Certificate enrollment request sending failed". The low part, 0x2EE7, is the Windows "name not resolved" error.

**Is the WIP user scope the same as MAM for Windows?**
No. A Microsoft employee on Tech Community said the WIP user scope only applies to WIP, not to MAM for Windows.

**Does the device show up anywhere after the failure?**
Only in the Entra device audit log, as a register and a delete in the same second. Not in the device list, and not in Intune.

**What fixed it?**
Setting the WIP user scope to None. The same Connect then registered the device and enrolled it in Intune.

## Next part

[Part 7](intune-enrollment-atlas-part-7-ca-require-compliant.md): a Conditional Access policy that requires a compliant device, with no exclusion for Intune enrollment.

## Sources

- [Windows device enrollment guide](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/guide), Microsoft Learn
- [Support tip: End of support guidance for Windows Information Protection](https://techcommunity.microsoft.com/blog/intunecustomersuccess/support-tip-end-of-support-guidance-for-windows-information-protection/3580091), Intune Customer Success blog
- [Reply on the WIP user scope](https://techcommunity.microsoft.com/event/microsoftintuneevents/microsoft-application-management-mam-for-windows/3971629/comments/3998265), Microsoft Tech Community
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What does 0x80192EE7 mean when adding a work account?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it came with \"Device management could not be enabled\" and event 9 \"Certificate enrollment request sending failed\". The low part, 0x2EE7, is the Windows \"name not resolved\" error."
      }
    },
    {
      "@type": "Question",
      "name": "Is the WIP user scope the same as MAM for Windows?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. A Microsoft employee on Tech Community said the WIP user scope only applies to WIP, not to MAM for Windows."
      }
    },
    {
      "@type": "Question",
      "name": "Does the device show up anywhere after the failure?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Only in the Entra device audit log, as a register and a delete in the same second. Not in the device list, and not in Intune."
      }
    },
    {
      "@type": "Question",
      "name": "What fixed it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Setting the WIP user scope to None. The same Connect then registered the device and enrolled it in Intune."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 27 December 2026, with a Microsoft 365 E5 trial, a test account made for this series and one Hyper-V VM. Screenshots are from that session, with request, correlation and object IDs partly blurred, the tenant domain hidden and other devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Hello, Windows Information Protection, Azure Front Door, PowerShell and Hyper-V are trademarks of the Microsoft group of companies.*
