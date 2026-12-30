---
title: "Does 'require compliant device' block Intune enrollment?"
title_suffix: false
description: "I required a compliant device for all resources, with no exclusions. Windows still enrolled in Intune. The same policy blocked office.com with 53000."
date:
  created: 2026-12-29
slug: intune-enrollment-conditional-access-require-compliant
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
  - Conditional Access
series: enrollment-atlas
series_part: 7
series_short: "Require compliant device CA policy"
series_result: "Enrolled anyway; log shows the policy as Failure"
---


# Does "require compliant device" block Intune enrollment?

![Banner: Windows enrollment atlas, part 7. Does require compliant device block Intune enrollment? In my lab, Connect from Settings still enrolled with the policy on and no exclusions. The sign-in log showed the policy as Failure. No exclusion: enrolled, policy row Failure. Excluded: enrolled, Not Applied. Browser in Edge InPrivate: 53000](../../assets/img/banners/intune-enrollment-atlas-part-7-ca-require-compliant.webp){ .post-cover width="1200" height="630" fetchpriority=high }

A device can't be compliant until it's enrolled. So if you turn on a Conditional Access policy that says "require a compliant device" for all resources, does Windows lock itself out of enrolling? A common tip is to exclude **Microsoft Intune Enrollment** from that policy, just in case. I wanted to see what actually happens, and what the sign-in log says about it.

<!-- more -->

This is part 7 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

Short version, from my lab: with the policy on and no exclusions, Settings > Connect still enrolled the device. The sign-in log showed the policy as "Failure" on the Intune Enrollment sign-in, but the sign-in itself succeeded. The same policy blocked office.com in Edge InPrivate with error 53000, where Entra saw the device as Unregistered. With Intune Enrollment excluded, the device enrolled too, and the log showed "Not Applied" instead.

## How I tested

Same lab as before: one Hyper-V VM with Windows 11 Enterprise, in a Microsoft 365 E5 trial tenant. All three runs were on 29 December 2026. Times are Finland time (UTC+2).

The user was `jv-test-enroll-x`, licensed and in the MDM user scope. I made two Conditional Access policies, both for that one user only:

| Policy | Users | Target resources | Grant |
|---|---|---|---|
| JV-TEST-CA-RequireCompliant | test user | All resources | Require device to be marked as compliant |
| JV-TEST-CA-RequireCompliant-ExclEnroll | test user | All resources, **excluding Microsoft Intune Enrollment** | Require device to be marked as compliant |

Only one of them was on at a time.

![Conditional Access policies: RequireCompliant On, RequireCompliant-ExclEnroll Off](../../assets/img/media/atlas-7-01-policies-run-a.webp)

Two things I had to do in a new tenant before any of this worked:

- **Security defaults had to be off.** The portal won't let you turn on a Conditional Access policy while security defaults is on. I turned it back on after testing.
- **Microsoft Intune Enrollment wasn't in the app picker.** My tenant had no service principal for it. I created it with one Graph call:

```powershell
Connect-MgGraph -Scopes "Application.ReadWrite.All"
Invoke-MgGraphRequest -Method POST -Uri "https://graph.microsoft.com/v1.0/servicePrincipals" `
  -Body '{"appId":"d4ebce55-015a-49b5-a083-c84d1797ae8c"}' -ContentType "application/json"
```

After that, "Microsoft Intune Enrollment" showed up in the picker and I could exclude it.

The enrollment path was **Settings > Accounts > Access work or school > Connect**, signed in on a local account. Before each run the device had no Intune record and no Entra object.

## What Microsoft says

Microsoft's [common policy page for device compliance](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-all-users-device-compliance) is direct about it: you can enroll new devices even with "Require device to be marked as compliant" for all users and all resources, and that control doesn't block Intune enrollment.

So the docs already answer the question. What they don't show is what that looks like in the sign-in log, or how it compares with a real block. That's what the three runs are for.

## Run A: policy on, no exclusion

At 22:04 I clicked Connect and signed in as the test user:

![Set up a work or school account, opened from Access work or school > Connect](../../assets/img/media/atlas-7-02-connect-dialog.webp)

It went through. A few minutes later Settings showed the device as managed, with a successful sync at 22:09:

![Settings: Managed by XYZ, last sync successful 22:09](../../assets/img/media/atlas-7-03-run-a-managed.webp)

Intune listed it as Personal and compliant, last check-in 22:09.

The interesting part is the Entra sign-in log. The sign-in at 22:04:50 was from **Microsoft Authentication Broker**, and the resource was **Microsoft Intune Enrollment** (`d4ebce55-...`). Status: Success.

![Sign-in details, run A: application Microsoft Authentication Broker, resource Microsoft Intune Enrollment, status Success](../../assets/img/media/atlas-7-04-run-a-signin-basic.webp)

Now the Conditional Access tab for that same sign-in:

![Run A, Conditional Access tab: JV-TEST-CA-RequireCompliant, Require compliant device, Result Failure](../../assets/img/media/atlas-7-05-run-a-signin-ca-tab.webp)

The policy row says **Failure**. The sign-in still succeeded, and the device still enrolled. If you only look at that row, you'd think enrollment was blocked, but it went through.

## Run C: same policy, a browser with no device identity

To make sure the policy really blocks something, I kept the same policy on and went to my host PC. Edge InPrivate, office.com, same test user. For that sign-in, Entra had no device identifier and showed the device state as Unregistered.

Edge stopped at "Sign in with your work account" and asked me to switch Edge profiles. Under More details:

![Troubleshooting details: Error Code 53000, app OfficeHome, Device identifier Not available, Device state Unregistered](../../assets/img/media/atlas-7-06-run-c-53000.webp)

Error 53000, app OfficeHome, device state Unregistered. In the sign-in log it's a real failure this time, with the reason "Device is not in required device state":

![Run C sign-in: OfficeHome, Failure, error 53000, policy requires a compliant device](../../assets/img/media/atlas-7-07-run-c-signin-basic.webp)

And the Conditional Access tab shows the same row text as run A:

![Run C, Conditional Access tab: JV-TEST-CA-RequireCompliant, Require compliant device, Result Failure](../../assets/img/media/atlas-7-08-run-c-signin-ca-tab.webp)

Run A and run C had the same policy and user, and both showed "Failure" in the policy row. One sign-in was allowed and one was blocked. The difference was the overall result of the sign-in.

## Run B: Intune Enrollment excluded

To reset the VM, I used **Disconnect** on the work account in Access work or school. That removed the Intune record and the Entra device object by itself. I didn't have to delete anything in either portal.

Then I swapped the policies: RequireCompliant off, ExclEnroll on. Same Connect at 22:23. It enrolled again, with a successful sync at 22:24:

![Settings after run B: Managed by XYZ, sync successful 22:24](../../assets/img/media/atlas-7-09-run-b-managed.webp)

The sign-in at 22:23:39 was the same app and the same resource, Microsoft Intune Enrollment. This time the policy row says **Not Applied**:

![Run B, Conditional Access tab: RequireCompliant Disabled, RequireCompliant-ExclEnroll Not Applied](../../assets/img/media/atlas-7-10-run-b-signin-ca-tab.webp)

| | Run A | Run B | Run C |
|---|---|---|---|
| Policy | Require compliant, no exclusion | Require compliant, Intune Enrollment excluded | Require compliant, no exclusion |
| What I did | Connect from Settings | Connect from Settings | office.com, Edge InPrivate on my host PC |
| Sign-in result | Success | Success | Failure, 53000 |
| Policy row in the log | Failure | Not Applied | Failure |
| Outcome | Enrolled, compliant | Enrolled | Blocked |

## What I'd check in your tenant

- **Don't read the policy row on its own.** In my lab, an allowed enrollment showed "Failure" for the compliance policy. Look at the sign-in status and the error code first.
- **Filter the sign-in log by resource.** Enrollment from Settings showed up as Microsoft Authentication Broker with resource Microsoft Intune Enrollment, not as an app called "Intune".
- **Check that Microsoft Intune Enrollment exists in your tenant** before you plan an exclusion. In my new tenant it didn't show up in the picker until I created the service principal.
- **The exclusion only changed the log.** For a "require compliant device" policy, both runs enrolled. With the exclusion the row said Not Applied, which is easier to read when you troubleshoot.
- **The sign-in log lagged.** Run C's log entry showed up about 5 minutes after the sign-in, run B's after about 10. Wait before deciding there's no entry.

## What I haven't tested

A policy that requires MFA or terms of use for enrollment, Entra join at OOBE, Windows Autopilot, mobile platforms, and a tenant where users have no compliance policy assigned. I also didn't test what happens after enrollment if the device becomes non-compliant. If you've seen any of these behave differently, tell me on LinkedIn.

## Questions people ask

**Does "require device to be marked as compliant" block Intune enrollment?**
Microsoft says it doesn't, and in my lab it didn't: Connect from Settings enrolled with the policy on for all resources and no exclusions.

**Why does the sign-in log show the policy as Failure if enrollment worked?**
That's what my lab showed for the Intune Enrollment sign-in. I didn't find a Microsoft page that explains the "Failure" label on an allowed sign-in, so I'm only describing it.

**Do I still need to exclude Microsoft Intune Enrollment?**
Not for this grant control with Connect from Settings, based on Microsoft's docs and my runs. The exclusion made the log show Not Applied instead of Failure. I haven't tested other grant controls.

**What did the policy block?**
Office.com in Edge InPrivate: error 53000, device state Unregistered.

## Next part

[Part 8](intune-enrollment-atlas-part-8-device-limit-80180013.md): 0x80180013 when the user is over their Intune device limit.

## Sources

- [Require device compliance with Conditional Access](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-all-users-device-compliance), Microsoft Learn
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Does \"require device to be marked as compliant\" block Intune enrollment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft says it doesn't, and in my lab it didn't: Connect from Settings enrolled with the policy on for all resources and no exclusions."
      }
    },
    {
      "@type": "Question",
      "name": "Why does the sign-in log show the policy as Failure if enrollment worked?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "That's what my lab showed for the Intune Enrollment sign-in. I didn't find a Microsoft page that explains the \"Failure\" label on an allowed sign-in, so I'm only describing it."
      }
    },
    {
      "@type": "Question",
      "name": "Do I still need to exclude Microsoft Intune Enrollment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not for this grant control with Connect from Settings, based on Microsoft's docs and my runs. The exclusion made the log show Not Applied instead of Failure. I haven't tested other grant controls."
      }
    },
    {
      "@type": "Question",
      "name": "What did the policy block?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Office.com in Edge InPrivate: error 53000, device state Unregistered."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 29 December 2026, with a Microsoft 365 E5 trial, a test account made for this series, one Hyper-V VM and, for run C, my host PC. Screenshots are from that session, with request, correlation, user, session and Exchange IDs partly blurred, my tenant ID and tenant domain hidden and the IP address blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Microsoft Graph, Microsoft Edge, Office, Windows, Windows 11, PowerShell and Hyper-V are trademarks of the Microsoft group of companies.*
