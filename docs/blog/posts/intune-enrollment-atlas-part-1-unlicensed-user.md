---
title: "Can an unlicensed user enroll a device into Intune?"
title_suffix: false
description: "Can an unlicensed user enroll in Intune? In my lab, two users whose licence was removed enrolled at OOBE and got BitLocker. A never-licensed user was blocked."
date:
  created: 2026-12-23
  updated: 2026-12-25
slug: intune-enrollment-unlicensed-user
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
series_part: 1
series_short: "Unlicensed user"
series_result: "Licence removed: enrolled, no error. Never licensed: invalid_client"
---

# Can an unlicensed user enroll in Intune? My lab says it depends

![Banner: can an unlicensed user enroll in Intune? In my lab, users whose licence had been removed enrolled at OOBE with no error and got device policy, and a user who had never been licensed was blocked](../../assets/img/banners/intune-enrollment-atlas-part-1-unlicensed-user.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Everyone knows the rule. No Intune licence, no enrollment. The docs say it, and I've said it in plenty of meetings. So I took the licence away from a test user, reset a Windows 11 VM to OOBE and waited for the error.

It never came. The device joined, enrolled, and got BitLocker. Then I made a second user who never had a licence, and that one was blocked on the first try. Same tenant, same VM.

<!-- more -->

This is part 1 of my Windows enrollment atlas. I break enrollment on purpose in my lab tenant, one cause per post, and write down what the user sees, what the event logs and the portal show, and what I'd check in a real tenant. The [series page](intune-enrollment-atlas.md) has every part.

In my tests, a user whose licence had been **removed** enrolled at OOBE with no error, stayed managed and received device policy, while Intune's own troubleshooting pane said "Not Intune licensed". A user who had **never** been licensed was refused. When I gave that second user a licence for a few hours, took it away again and retried the next day, it enrolled too.

## How I tested

- **When:** 15 to 23 December 2026, Finland time (UTC+2). Local times unless I write UTC.
- **Tenant:** my personal lab. The only subscription is a Microsoft 365 E5 **trial**. No standalone Intune licence, no device licences.
- **Device:** one Hyper-V Gen 2 VM with a virtual TPM, Windows 11 Enterprise 10.0.26300.9457, restored to the same clean OOBE checkpoint before every run. It's the VM from my [Intune delete and BitLocker test](intune-delete-bitlocker-entra-soft-delete.md).
- **Enrollment:** Microsoft Entra join at OOBE with a work account, then automatic MDM enrollment. No Autopilot record.
- **MDM user scope:** Some, one group. Every test user is in that group, so scope isn't the variable. (Scope is part 2.)
- **Users:** three test accounts made for this. `jv-test-enroll-ok` is licensed. `jv-test-enroll-x` had E5 and lost it. `jv-test-enroll-x2` is the late arrival. More on it below.
- **Evidence:** `dsregcmd` and enrollment event logs from inside the VM, a read-only Graph script for Entra, Intune and audit data, and portal screenshots. Key IDs are half blurred.

## What should happen when an unlicensed user enrolls?

The [Windows enrollment troubleshooting page](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-enrollment/troubleshoot-windows-enrollment-errors) names a missing licence as a cause for two errors. One is the "Something went wrong. Looks like we can't connect to the URL for your organization's MDM terms of use" screen, when the user has no valid Intune or Office 365 licence. The other is "This account is not allowed on this phone". The fix for both: assign a licence, then enroll.

So my expectation was simple. An error screen at OOBE and a line in the enrollment failures report.

## Normal first

On 15 December the licensed user went through OOBE on the clean checkpoint. Entra registered the device at 19:46:14 UTC and Intune enrolled it at 19:46:18 UTC. Four seconds. Ownership was Corporate, every Entra audit step succeeded, and the enrollment failures report was empty. That run is the baseline for the whole series.

## Test 1: the licence was removed

I removed E5 from `jv-test-enroll-x` on 15 December and left it alone for five days. On 20 December I restored the VM and signed in as that user at OOBE.

No error. It asked me to register Authenticator, I did, the privacy screens came, then the desktop. Entra registered the device at 21:02:17 UTC and Intune enrolled it at 21:02:21 UTC.

First I made sure the licence really was gone. Graph `licenseDetails` for the user returns nothing:

![Graph licenseDetails for jv-test-enroll-x returns no licence](../../assets/img/media/atlas-1-02-x-licencedetails-empty.webp){ width="1622" height="140" loading=lazy }

Then I asked Intune. **Troubleshooting + support > Troubleshoot** for the user says **Not Intune licensed**, and right under it: Devices enrolled **1**, Enrollment failures **0**.

![Intune Troubleshoot pane: user Not Intune licensed, devices enrolled 1, enrollment failures 0](../../assets/img/media/atlas-1-01-x-not-licensed-enrolled.webp){ width="1213" height="806" loading=lazy }

So Intune knows the user has no licence, says so in red, and still has an enrolled device for that user with no failure on record.

One thing almost fooled me. The same pane shows a compliance **Error**, code `65001 (Not applicable)`. That has nothing to do with the licence. My only compliance policy targets another group, so this device has no compliance policy. If you see this on an unlicensed user, check the assignment before you blame the licence.

## Two days later: still managed, still getting policy

Maybe Intune lets the enrollment through and cuts it off later? I left the VM running and came back on 22 December.

The device was still checking in. It had landed in my dynamic device group, and both device-targeted policies, a BitLocker settings catalog policy and a Windows update ring, showed **Succeeded**:

![Device configuration: LAB-BitLocker and LAB-Win-UpdateRing succeeded for the unlicensed user's device](../../assets/img/media/atlas-1-03-x-policies-succeeded.webp){ width="1256" height="761" loading=lazy }

And they did real work. The update ring installed KB5143579 (build 26300.10251) on 22 December:

![Windows Update history in the VM: 2026-12 security update KB5143579 installed 22/12/2026](../../assets/img/media/atlas-1-05-x-update-history.webp){ width="1728" height="798" loading=lazy }

BitLocker turned on and the recovery key was escrowed against the device:

![BitLocker recovery key for the OS drive listed on the device in Intune](../../assets/img/media/atlas-1-04-x-bitlocker-key.webp){ width="989" height="330" loading=lazy }

The Troubleshoot pane had said **Policy 0** for this user. That number counts policy aimed at the user. Policy aimed at the device arrived anyway.

Last escape hatch: maybe the tenant has a device licence I forgot about. It doesn't. The only product is the E5 trial, six of 25 seats used, and `jv-test-enroll-x` isn't one of the six.

## Test 2: a user who never had a licence

One run proves nothing, so on 22 December I created `jv-test-enroll-x2`, no licence, same scope group, and repeated the test on a fresh restore of the VM.

This time OOBE stopped right after MFA registration:

![OOBE: Looks like we can't connect to the URL for your organization's MDM terms of use. Error invalid_client, failed to authenticate user](../../assets/img/media/atlas-1-06-x2-invalid-client.webp){ width="955" height="652" loading=lazy }

> Looks like we can't connect to the URL for your organization's MDM terms of use.
> Error: invalid_client. Description: failed to authenticate user.

I waited about 50 minutes after adding x2 to the scope group, so replication couldn't be the excuse, and clicked **Try again**. Same screen.

This is exactly the screen the troubleshooting page describes for a user without a licence. So x2 behaved by the book, and x didn't. The only difference I could see: x had a licence once, x2 never did.

## Test 3: same user, licence on and off

So I tested that on x2 itself.

| When | What I did | Intune said |
|---|---|---|
| 22 Dec 18:49 | Assigned E5 to x2 | |
| 22 Dec 22:24 | Removed E5. x2 never signed in anywhere while licensed | |
| 23 Dec 22:50 | Checked before touching the VM | Not Intune licensed |
| 23 Dec 23:20 | Signed in as x2 at OOBE on a fresh restore | |
| 23 Dec 23:28 | Desktop reached, checked the portal | Not Intune licensed, Devices enrolled 1, Enrollment failures 0 |

No terms of use error this time. Privacy screens, desktop, enrolled:

![Intune Troubleshoot pane for jv-test-enroll-x2 after the rerun: Not Intune licensed, enrolled 1, failures 0](../../assets/img/media/atlas-1-08-x2-not-licensed-enrolled.webp){ width="1020" height="665" loading=lazy }

And within about 15 minutes the device had the same policies as x's device, with a BitLocker key escrowed:

![Device configuration for the x2 device: LAB-BitLocker and LAB-Win-UpdateRing succeeded](../../assets/img/media/atlas-1-09-x2-policies-succeeded.webp){ width="1106" height="282" loading=lazy }

![BitLocker recovery key listed for the x2 device](../../assets/img/media/atlas-1-10-x2-bitlocker-key.webp){ width="1106" height="232" loading=lazy }

Same user on the same VM. Never licensed: blocked. Licensed for three and a half hours, a day before: enrolled, with Intune showing the user as unlicensed the whole time.

## A lab detour you might hit too

My first rerun attempt failed at the very first OOBE step with "There was an issue looking up your account". That wasn't Intune. The VM had no IP address. My OOBE checkpoint was taken with the VM running, so every restore brought back the old DHCP lease, and after the host rebooted the Hyper-V Default Switch was on a different subnet. `Restart-VM` fixed it. If you reuse a running checkpoint for enrollment tests, restart the VM after the restore.

## What I think is going on

In my lab, removing a licence didn't stop a user from enrolling a new Windows device. A user who had never been licensed was stopped. It didn't matter whether the user had ever used Intune: x2 never signed in to anything while it had the licence.

My guess is that the enrollment check looks at whether Intune has ever known the user as licensed, and that state doesn't go away straight after the licence does. I can't see inside the service, so treat that as a guess. I haven't found it documented, and I don't know how long it lasts.

It's one trial tenant on one Windows build. Test it in yours before you build anything on it.

## What I'd check in your tenant

- **Offboarding.** If your leaver or contractor process removes the licence and expects that to stop new enrollments, try it with a test account. Taking the user out of the MDM user scope stopped enrollment in my [part 2](intune-enrollment-atlas-part-2-mdm-user-scope.md) test.
- **Enrolled devices of unlicensed users.** The Troubleshoot pane shows "Not Intune licensed" right next to the device count. A report of managed devices whose primary user has no Intune service plan is worth having.
- **Device-targeted policy.** In my test it reached the unlicensed user's device, BitLocker included. Don't assume an unlicensed user's device is unmanaged.
- **The error your users actually see.** My blocked user got the MDM terms of use screen with `invalid_client` and "failed to authenticate user". Microsoft lists a missing licence and a wrong MDM terms of use URL as causes. I'd also check MDM scope.

## What I haven't tested

Autopilot, Company Portal enrollment, other platforms, hybrid join, a standalone Intune Plan 1 licence instead of E5, how long after removal this keeps working, and whether it still works after the trial ends. If you've seen the same, or the opposite, tell me on LinkedIn. I'd like to know.

## Questions people ask

**Does Intune check the licence at enrollment?**
In my lab it refused a user who had never had a licence and let through users whose licence had been removed, one five days earlier and one a day earlier.

**Does an unlicensed user's device get policy?**
Device-targeted policy did: BitLocker and an update ring, both applied. User-targeted policy showed zero.

**What error does an unlicensed user see?**
My blocked user saw "can't connect to the URL for your organization's MDM terms of use" with `invalid_client` and "failed to authenticate user". That's the screen Microsoft's troubleshooting page lists for a missing licence.

**Is the licence check broken?**
I don't know. It might be a grace period by design. What I can say is that removing a licence didn't block enrollment in my tenant, so don't count on it.

## Next part

[Part 2](intune-enrollment-atlas-part-2-mdm-user-scope.md): a licensed user who isn't in the MDM user scope.

## Sources

- [Troubleshoot Windows device enrollment errors in Intune](https://learn.microsoft.com/en-us/troubleshoot/mem/intune/device-enrollment/troubleshoot-windows-enrollment-errors), Microsoft Learn

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Does Intune check the licence at enrollment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it refused a user who had never had a licence and let through users whose licence had been removed, one five days earlier and one a day earlier."
      }
    },
    {
      "@type": "Question",
      "name": "Does an unlicensed user's device get policy?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Device-targeted policy did: BitLocker and an update ring, both applied. User-targeted policy showed zero."
      }
    },
    {
      "@type": "Question",
      "name": "What error does an unlicensed user see?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "My blocked user saw \"can't connect to the URL for your organization's MDM terms of use\" with invalid_client and \"failed to authenticate user\". That's the screen Microsoft's troubleshooting page lists for a missing licence."
      }
    },
    {
      "@type": "Question",
      "name": "Is the licence check broken?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "I don't know. It might be a grace period by design. What I can say is that removing a licence didn't block enrollment in my tenant, so don't count on it."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant between 15 and 23 December 2026, with a Microsoft 365 E5 trial, three test accounts made for this series and one Hyper-V VM. Screenshots are from those sessions, with BitLocker key IDs half blurred and the tenant domain hidden. No recovery key value is shown. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft Graph, Microsoft 365, Office 365, Microsoft Authenticator, BitLocker, Windows, Windows 11, Windows Autopilot, Hyper-V, PowerShell and Microsoft Learn are trademarks of the Microsoft group of companies.*
