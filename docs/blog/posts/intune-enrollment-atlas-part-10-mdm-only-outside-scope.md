---
title: "Outside the MDM user scope, MDM-only still enrolled"
title_suffix: false
description: "A user outside the MDM user scope used Enroll only in device management. Windows couldn't auto-discover the server, but with the URL typed in, it enrolled."
date:
  created: 2027-01-01
slug: intune-enrollment-mdm-only-outside-mdm-user-scope
tested: lab-tenant
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - Intune
  - Windows enrollment
  - MDM user scope
  - Microsoft Entra
series: enrollment-atlas
series_part: 10
series_short: "MDM-only, outside the MDM user scope"
series_result: "Enrolled once the enrollment URL was typed in"
---


# Outside the MDM user scope, MDM-only still enrolled

![Banner: Windows enrollment atlas, part 10. Outside the MDM user scope, MDM-only still enrolled. In my lab a user outside the scope used Enroll only in device management. Auto-discovery failed, but with the enrollment URL typed in, the device enrolled. Intune: personal, compliant. Entra: no join type. Control run in scope: same discovery error](../../assets/img/banners/intune-enrollment-atlas-part-10-mdm-only-outside-scope.webp){ .post-cover width="1200" height="630" fetchpriority=high }

In [part 2](intune-enrollment-atlas-part-2-mdm-user-scope.md), a user outside the MDM user scope joined Entra at OOBE and never enrolled in Intune. A reader replied on LinkedIn: have you tried "Enroll only in device management"? In his experience it enrolls without the user being in the scope. So I tested it the same day. Is he right?

<!-- more -->

This is part 10 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part.

Short version, from my lab: yes, with one extra step. With the user outside the MDM user scope, **Settings > Accounts > Access work or school > Enroll only in device management** first said "We couldn't auto-discover a management endpoint". When I typed the Intune enrollment URL into the box, the device enrolled. Intune listed it as personal and compliant. Entra showed a device with no join type at all. Putting the user back in the scope didn't fix auto-discovery, so the scope wasn't what broke it.

## How I tested

A Hyper-V VM with Windows 11 Enterprise Evaluation 26H2, build 26300.9457, signed in with a local account called Admin. Microsoft 365 E5 trial tenant, 1 January 2027, times in Finland time (UTC+2). The user was `jv-test-enroll-x`, licensed, with an `onmicrosoft.com` sign-in name.

The MDM user scope was set to **Some**, with one group, and I removed the user from that group at 16:04. WIP user scope was None, and "Disable MDM enrollment when adding work or school account on Windows" was No:

![Intune automatic enrollment: MDM user scope Some with 1 group selected, WIP user scope None](../../assets/img/media/atlas-10-01-mdm-scope-some.webp)

The reader also said to check that personal enrollment isn't blocked, since MDM-only enrollment comes in as personal. The only Windows restriction in the tenant was the default one, with Windows (MDM) and personally owned both set to Allow:

![Default device platform restriction: Windows (MDM) Allow, personally owned Allow](../../assets/img/media/atlas-10-02-personal-allowed.webp)

## Outside the scope: no auto-discovery

At 16:14 I opened **Access work or school**, clicked the **Enroll only in device management** link instead of the Connect button and typed the user's email:

![Set up a work or school account: We couldn't auto-discover a management endpoint matching the username entered, with an empty MDM Server URL box](../../assets/img/media/atlas-10-03-no-autodiscover-outside.webp)

"We couldn't auto-discover a management endpoint matching the username entered. Please check your username and try again. If you know the URL to your management endpoint, please enter it."

At this point it looks like the scope is doing its job. The control run further down shows it isn't.

## With the URL typed in, it enrolled

I copied the MDM discovery URL from the tenant's own Automatic Enrollment page and pasted it into the box:

```
https://enrollment.manage.microsoft.com/enrollmentserver/discovery.svc
```

At 16:16, after the sign-in, Windows said "Setting up your device":

![Setting up your device: It will take a few minutes to connect to your school or workplace](../../assets/img/media/atlas-10-04-setting-up.webp)

Access work or school then showed the account as connected to the tenant's MDM, while Windows was still signed in with the local Admin account:

![Access work or school: Connected by jv-test-enroll-x, Connected to XYZ MDM, Managed by XYZ, local account Admin](../../assets/img/media/atlas-10-05-connected-mdm.webp)

By 16:19 Intune listed the device, personal and compliant, with the out-of-scope user as primary user:

![Intune All devices: DESKTOP-EQAVVIS, Intune, Personal, Compliant, 10.0.26300.9457, primary user jv-test-enroll-x](../../assets/img/media/atlas-10-06-intune-list.webp)

![Intune device page: DESKTOP-EQAVVIS, Compliant, Personal, Intune, primary user jv-test-enroll-x](../../assets/img/media/atlas-10-07-intune-device.webp)

So in my lab, the MDM user scope didn't stop this enrollment. Microsoft's page on [automatic enrollment](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/enable-automatic-mdm) describes the scope as the switch for automatic MDM enrollment, and says that with the scope set to None, users must start MDM enrollment themselves. This path is one that the user starts.

## What Entra showed

The Entra device list had a DESKTOP-EQAVVIS row unlike any other in this series. The join type was empty, the owner was None, MDM was Microsoft Intune, and Registered was N/A:

![Entra devices: DESKTOP-EQAVVIS with empty join type, owner None, MDM Microsoft Intune, Registered N/A](../../assets/img/media/atlas-10-08-entra-no-join-type.webp)

That fits Microsoft's [training module on Windows enrollment](https://learn.microsoft.com/en-us/training/modules/enroll-devices-use-microsoft-intune/6-enroll-windows-devices-intune), which says this method only enrolls the device in Intune and doesn't Microsoft Entra join it. I didn't test a join-type filter, but with that column empty I'd expect it to miss devices like this.

## The control run: back in the scope

To check whether the scope caused the discovery error, I put the user back in the scope group, restored the VM to the same local desktop checkpoint, and tried the same link again without typing a URL:

![Same screen with the user back in the MDM user scope: We couldn't auto-discover a management endpoint](../../assets/img/media/atlas-10-09-no-autodiscover-inside.webp)

Same message. Auto-discovery failed both inside and outside the scope, so the scope wasn't the reason.

My reading, not a test result: the user signs in with an `onmicrosoft.com` name, and that domain has no enrollment DNS record that Windows can find. Microsoft's automatic enrollment page recommends a CNAME record that sends enrollment requests to Intune when you aren't using automatic enrollment. I didn't test a custom domain with that record.

## What I'd check

- **Don't treat the MDM user scope as a lock.** It decides automatic enrollment. In my lab, a user outside it still enrolled through Enroll only in device management.
- **If you need to stop personal MDM-only enrollment,** look at the personal device setting in enrollment restrictions. [Part 5](intune-enrollment-atlas-part-5-block-personal-windows.md) tests that block.
- **Look for Intune devices with no Entra join type.** I'd expect them to be missed if you only look at joined or registered devices.
- **"Couldn't auto-discover a management endpoint"** points to discovery. In my lab the scope didn't change it. Check the user's domain and the enrollment DNS record first (my reading).

## What I haven't tested

A custom domain with the enterpriseenrollment CNAME, the Company Portal app, the "Disable MDM enrollment when adding work or school account on Windows" toggle set to Yes, which policies reach a device like this beyond the compliance state, the personal block on this exact path, and enrollment at OOBE. If you've seen any of these behave differently, tell me on LinkedIn.

## Questions people ask

**Can a user outside the MDM user scope enroll a Windows device in Intune?**
In my lab, yes, through Settings > Accounts > Access work or school > Enroll only in device management, after typing the enrollment URL by hand.

**What does "We couldn't auto-discover a management endpoint" mean?**
Windows couldn't find the MDM server from the user's email. In my lab it happened both inside and outside the MDM user scope, with an onmicrosoft.com sign-in name.

**Which URL did I type?**
The MDM discovery URL from the tenant's Automatic Enrollment page: https://enrollment.manage.microsoft.com/enrollmentserver/discovery.svc

**How does the device look in Entra?**
In my lab it had no join type, owner None, MDM Microsoft Intune and Registered N/A.

**How do I stop this kind of enrollment?**
The MDM user scope didn't stop it in my lab. Enrollment restrictions have a setting to block personal devices, which part 5 of this series tests.

## Next part

That's the tenth part of this series. The [series page](intune-enrollment-atlas.md) lists all of them.

## Sources

- [Set up automatic enrollment for Windows devices](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/enable-automatic-mdm), Microsoft Learn
- [Enroll Windows devices in Intune](https://learn.microsoft.com/en-us/training/modules/enroll-devices-use-microsoft-intune/6-enroll-windows-devices-intune), Microsoft Learn training
- [Windows enrollment atlas](intune-enrollment-atlas.md), the series page

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Can a user outside the MDM user scope enroll a Windows device in Intune?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab, yes, through Settings > Accounts > Access work or school > Enroll only in device management, after typing the enrollment URL by hand."
      }
    },
    {
      "@type": "Question",
      "name": "What does \"We couldn't auto-discover a management endpoint\" mean?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Windows couldn't find the MDM server from the user's email. In my lab it happened both inside and outside the MDM user scope, with an onmicrosoft.com sign-in name."
      }
    },
    {
      "@type": "Question",
      "name": "Which URL did I type?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "The MDM discovery URL from the tenant's Automatic Enrollment page: https://enrollment.manage.microsoft.com/enrollmentserver/discovery.svc"
      }
    },
    {
      "@type": "Question",
      "name": "How does the device look in Entra?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it had no join type, owner None, MDM Microsoft Intune and Registered N/A."
      }
    },
    {
      "@type": "Question",
      "name": "How do I stop this kind of enrollment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "The MDM user scope didn't stop it in my lab. Enrollment restrictions have a setting to block personal devices, which part 5 of this series tests."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 1 January 2027, with a Microsoft 365 E5 trial, a test account made for this series and one Hyper-V VM. Screenshots are from that session, with the tenant domain hidden, the VM serial number half blurred and my personal devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11 and Hyper-V are trademarks of the Microsoft group of companies.*
