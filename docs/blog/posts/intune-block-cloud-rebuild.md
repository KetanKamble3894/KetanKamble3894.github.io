---
title: "How to block Windows 11 Cloud rebuild with Intune (0x80070422)"
title_suffix: false
description: "Block Windows 11 Cloud rebuild with an Intune custom profile: the two OMA-URIs, the 0x80070422 error users get, and what came back after a real rebuild."
date:
  created: 2027-01-02
slug: intune-block-cloud-rebuild
tested: lab-tenant
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - Intune
  - Windows 11
  - Windows Autopilot
  - BitLocker
---

# How to block Windows 11 Cloud rebuild with Intune (0x80070422)

![Banner: How to block Windows 11 Cloud rebuild with Intune. In my lab two custom OMA-URI settings blocked it from Settings and from the recovery menu. The button stayed, and users got 0x80070422 after a restart. Unassign and sync: offered again. After a real rebuild: same Entra device, new name, second BitLocker key](../../assets/img/banners/intune-block-cloud-rebuild.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Windows 11 now has a **Rebuild PC** button under **Settings > System > Recovery**. It wipes the PC and installs Windows again from Windows Update, no USB stick needed. That's handy for a broken laptop, but you may not want it on every managed PC. So can you turn it off with Intune, and what happens to the device if somebody uses it?

Microsoft documents the settings. I wanted to see it for myself, so in my lab I blocked it first, then removed the block and rebuilt the PC.

<!-- more -->

**Short version, from my lab:**

- An Intune custom profile with EnableLocalRebuild and EnableCustomRebuild set to False blocked Cloud rebuild, from Settings and from the recovery menu.
- The **Rebuild PC** button stayed active. Windows asked for an admin and a restart first, and only then showed error 0x80070422.
- I removed the assignment, synced once, and Cloud rebuild worked again.
- After a real rebuild, the Autopilot PC came back as the same Entra device, with its app. It had a new name, a new Intune device ID and a second BitLocker key.
- On Windows 11 Enterprise Evaluation, Cloud rebuild failed with 0x8000FFFF. If your lab uses that ISO, [read this part first](#cloud-rebuild-error-0x8000ffff-on-the-evaluation-edition).

## How I tested

One Hyper-V VM with Windows 11 26H2. I started with Enterprise Evaluation, then installed Pro, both on build 26300.10251 and not enrolled. Those first two runs are [further down](#cloud-rebuild-error-0x8000ffff-on-the-evaluation-edition). The Pro rebuild left the VM on build 26300.10253. I then joined that PC to Entra and enrolled it in Intune through Windows Autopilot (user-driven), and it became Enterprise through the user's licence. The block and the last rebuild were tested on that managed PC, with BitLocker on and a standard user. Each rebuild result is from one run. I ran this on 31 December 2026 and 1 January 2027. Times are Finland time (UTC+2).

## How to block Cloud rebuild in Intune

I looked in the settings catalog first. On 31 December a search for "rebuild" found nothing in my lab tenant:

![Intune settings picker, search for rebuild: No Settings Match the Selected Criteria](../../assets/img/media/cloud-rebuild-01-catalog-no-match.webp)

The settings do exist in Windows, in the Recovery CSP, and Microsoft's [Cloud rebuild page](https://learn.microsoft.com/en-us/windows/configuration/cloud-rebuild/) lists them. So I used a custom profile: **Devices > Configuration > Create > New policy**, platform **Windows 10 and later**, profile type **Templates > Custom**. I added two rows:

| Name | OMA-URI | Data type | Value |
|---|---|---|---|
| EnableLocalRebuild | `./Device/Vendor/MSFT/Recovery/CloudRebuild/EnableLocalRebuild` | Boolean | False |
| EnableCustomRebuild | `./Device/Vendor/MSFT/Recovery/CloudRebuild/EnableCustomRebuild` | Boolean | False |

![Intune custom profile with EnableLocalRebuild and EnableCustomRebuild, both Boolean](../../assets/img/media/cloud-rebuild-02-custom-profile.webp)

EnableLocalRebuild covers reinstalling the build that's on the PC, which is what the button does. EnableCustomRebuild covers a rebuild to another build that an admin picks. I set both, so I can't tell you what each one does alone.

One limit to know about: blocking this way worked for me, but Microsoft says *starting* a rebuild from a custom OMA-URI profile isn't supported yet.

I assigned the profile to a group with only this VM and synced. The PC's own page in Intune (**Device configuration**) showed both settings as Succeeded:

![Device configuration in Intune: EnableLocalRebuild and EnableCustomRebuild, both Succeeded](../../assets/img/media/cloud-rebuild-03-settings-succeeded.webp)

## Cloud rebuild error 0x80070422: what the user sees

No change, at first. I closed Settings and opened it again, and the button was still there:

![Settings, System, Recovery: Rebuild this PC with an active Rebuild PC button while the block is applied](../../assets/img/media/cloud-rebuild-04-button-still-active.webp)

I clicked it. Windows asked for an admin, and then to restart:

![We'll restart your device so save your work, with Restart now and Close](../../assets/img/media/cloud-rebuild-05-restart-question.webp)

The admin prompt isn't the block. I got the same prompt later with no policy at all. The block showed up after the restart:

![Cloud rebuild is not available. Cloud rebuild has been turned off for this device. Contact your IT administrator. Error code 0x80070422](../../assets/img/media/cloud-rebuild-06-turned-off-0x80070422.webp)

Nothing was erased. Then I started the PC in the recovery menu and picked **Troubleshoot > Cloud rebuild** by hand, and got the same page with the same code.

Microsoft's page does say the entry stays visible in the recovery menu and leads to an error page. It doesn't mention that the Settings button stays too, and 0x80070422 wasn't in its error list when I checked. So tell your help desk about that code before you block anything.

## Does the block stay after you unassign it?

I wanted to know if the block stays on the PC after the policy is gone. In my test it didn't. I took the group off the profile, synced once, and went back to the recovery menu:

![Cloud rebuild offers Remove files and Remove & sanitize again](../../assets/img/media/cloud-rebuild-07-offered-again.webp)

Cloud rebuild was offered again. The report was behind, though. Five minutes after the PC had checked in, its page in Intune still listed the block as Succeeded.

## What came back after a real Cloud rebuild

**Try this only on a test PC.** A rebuild erases the Windows disk: files, accounts, apps and settings. You can't undo it, and I saw no option to keep files. Back up first, and keep the PC on power.

With no policy on the PC, I went through the button and chose **Remove files**. The last page before the wipe:

![Reinstall Windows on this PC? This can't be undone. Buttons Back and Erase and install](../../assets/img/media/cloud-rebuild-08-last-screen.webp)

Windows asked for an admin when I clicked the button in Settings. It never asked for the BitLocker recovery key, even though the drive was encrypted. I clicked **Erase and install** at 13:17, and 37 minutes later the PC was waiting here:

![Let's set things up for your work or school, sign-in page](../../assets/img/media/cloud-rebuild-09-work-sign-in.webp)

That's the work sign-in, and nobody had touched the PC. It was already registered in Autopilot, and I didn't have to register it again. I didn't test a PC that isn't registered. The user signed in, and the desktop was there about 6 minutes later.

| | Before | After |
|---|---|---|
| Entra device ID | e0f6862d... | The same |
| Assigned group | Member | Still a member |
| Ownership, compliance | Corporate, compliant | The same |
| Computer name | DESKTOP-PED7TGS | DESKTOP-TP9OVH3 |
| Intune device ID | 46f9319a... | 13d54e5c..., and only one record |
| Edition | Enterprise | Enterprise |
| Required app (Company Portal) | Installed | Installed again |
| BitLocker keys in Entra | 1 | 2 |
| My test file on C: | There | Gone |

Some of this can catch you later.

**The name changed.** My Autopilot profile has no name template, so Windows made up a new one. If your scripts or reports go by computer name, they lose the PC.

**There are two BitLocker keys now.** Entra kept the old one and added the new one. After the rebuild the PC itself listed only the new key ID, so match the key ID on the recovery screen before you read a key to anybody. I looked at what Entra keeps of BitLocker keys after an Intune delete in [an earlier post](intune-delete-bitlocker-entra-soft-delete.md).

![BitLocker recovery keys in Intune: two key IDs for the same device, both operating system drive](../../assets/img/media/cloud-rebuild-10-two-bitlocker-keys.webp)

Encryption also took a few minutes on this small VM. Five minutes after the desktop appeared, BitLocker was still encrypting and protection was off. I checked again less than three minutes later and it was on.

The app came back without any help:

![Managed apps in Intune: the test app, required install, Installed](../../assets/img/media/cloud-rebuild-11-app-back.webp)

## Cloud rebuild error 0x8000FFFF on the Evaluation edition

My first run failed. The VM had Windows 11 Enterprise Evaluation, the ISO many people use for labs. Cloud rebuild offered it, I clicked **Erase and install**, and 46 seconds later:

![Cloud rebuild failed. Error occurred during Rebuild. Error code 0x8000FFFF](../../assets/img/media/cloud-rebuild-12-evaluation-0x8000ffff.webp)

Nothing was erased in my run, but don't count on that. I wasn't the first to see it: [Windows Report](https://windowsreport.com/cloud-rebuild-windows-11/) got the same code on an evaluation VM in December. They didn't say why, so I compared the setup logs from my runs:

| Edition on the PC | Edition in the log | Line in setupact.log | Result |
|---|---|---|---|
| Enterprise Evaluation | EnterpriseEval | No matching CompDb feature for deferred update EnterpriseEval_en-us; skipping | 0x8000FFFF |
| Pro | Professional | Found matching CompDB feature Microsoft.professional_en-us for deferred update 'Professional_en-us' | Worked, 38 minutes to the region screen |
| Pro, licensed up to Enterprise | Enterprise | Found matching CompDB feature Microsoft.professional_en-us for deferred update 'Enterprise_en-us' | Worked, 37 minutes to the work sign-in |

My reading is that Windows Update had no image for the Evaluation edition, while Pro and Enterprise both use the Pro image. Microsoft doesn't say that anywhere I could find, so take it as my conclusion from the logs. I put Windows 11 Pro on the same VM, updated it to the same build, and it worked.

That may also explain why the rebuild screen said **Pro** on my Enterprise PC. The PC was Enterprise when I checked it after the rebuild.

## What I'd do

- **Decide if you want it on your PCs.** With no policy, my managed lab PC offered Cloud rebuild.
- **If you block it, warn the help desk.** The button looks normal. From Settings, error 0x80070422 only comes after an admin has approved it and the PC has restarted.
- **If you allow it, plan for the new name.** My profile had no name template, and I haven't tested one. Also make sure people know that files saved only on the PC are gone for good.
- **Check the PC's own page in Intune** after you assign the block. The profile's per-setting report was still empty when the PC's page already showed the result.

## What I haven't tested

A name template in the Autopilot profile, setting the values to True, each setting alone, starting a rebuild remotely, **Remove & sanitize**, a physical PC with real drivers, Wi-Fi in the recovery menu, and other Autopilot modes. I also opened the recovery menu with an admin command (`reagentc /boottore`), so I can't say how easily a standard user gets there. If you've tried any of these, tell me on LinkedIn.

## Questions people ask

**What is Cloud rebuild error 0x80070422?**
In my lab it meant Cloud rebuild was turned off by policy. The page says "Cloud rebuild has been turned off for this device."

**Can Intune block Cloud rebuild?**
Yes, in my lab, with a custom profile that set EnableLocalRebuild and EnableCustomRebuild to False.

**Does the Rebuild PC button disappear?**
No. It stayed active, and the block only showed after the restart.

**How do I turn Cloud rebuild back on after blocking it?**
In my lab I took the group off the custom profile and synced once. The recovery menu offered Cloud rebuild again.

**Does a PC stay in Intune after a Cloud rebuild?**
My Autopilot PC kept its Entra device and enrolled again when the user signed in. It got a new Intune device ID and a new name.

**Why does Cloud rebuild fail with 0x8000FFFF?**
On my lab VM the Evaluation edition looks like the cause. Windows 11 Pro on the same VM worked. The code can have other causes.

## Sources

- [Cloud rebuild](https://learn.microsoft.com/en-us/windows/configuration/cloud-rebuild/), Microsoft Learn
- [Cloud Rebuild on Windows 11: Reinstall Windows Without a USB](https://windowsreport.com/cloud-rebuild-windows-11/), Windows Report

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is Cloud rebuild error 0x80070422?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab it meant Cloud rebuild was turned off by policy. The page says \"Cloud rebuild has been turned off for this device.\""
      }
    },
    {
      "@type": "Question",
      "name": "Can Intune block Cloud rebuild?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, in my lab, with a custom profile that set EnableLocalRebuild and EnableCustomRebuild to False."
      }
    },
    {
      "@type": "Question",
      "name": "Does the Rebuild PC button disappear?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. It stayed active, and the block only showed after the restart."
      }
    },
    {
      "@type": "Question",
      "name": "How do I turn Cloud rebuild back on after blocking it?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab I took the group off the custom profile and synced once. The recovery menu offered Cloud rebuild again."
      }
    },
    {
      "@type": "Question",
      "name": "Does a PC stay in Intune after a Cloud rebuild?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "My Autopilot PC kept its Entra device and enrolled again when the user signed in. It got a new Intune device ID and a new name."
      }
    },
    {
      "@type": "Question",
      "name": "Why does Cloud rebuild fail with 0x8000FFFF?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "On my lab VM the Evaluation edition looks like the cause. Windows 11 Pro on the same VM worked. The code can have other causes."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on 31 December 2026 and 1 January 2027, with a Microsoft 365 E5 trial, a test account and one Hyper-V VM. Screenshots are from those sessions, with BitLocker key IDs half blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Autopilot, Windows Update, BitLocker and Hyper-V are trademarks of the Microsoft group of companies.*
