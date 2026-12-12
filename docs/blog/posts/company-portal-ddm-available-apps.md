---
title: "Intune DDM: Available apps in Company Portal"
description: "Intune DDM apps can now be assigned as Available, and the iOS/iPadOS Company Portal lists those VPP and LOB apps. What to check first, plus a read-only script."
date:
  created: 2026-12-01
  updated: 2026-12-12
slug: intune-company-portal-ddm-available-apps-ios
draft: false
comments: true
categories:
  - Microsoft changes
  - Intune
tags:
  - Intune
  - iOS
  - Microsoft Graph
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7533881563957301250/"
---

# Intune can now offer DDM apps as Available in the iOS Company Portal

![Available DDM apps now show in the iOS Company Portal for VPP and LOB apps, as long as Company Portal is on DDM as well](../../assets/img/banners/company-portal-ddm-available-apps.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Intune now lets you assign iPhone and iPad apps managed through declarative device management (DDM) as Available, so users can install them from Company Portal themselves. It covers volume-purchased (VPP) and line-of-business (LOB) apps, but Company Portal won't show Available DDM assignments unless it's DDM-managed too.

Until Intune's what's new for the week of 30 November 2026, a VPP app set to DDM could only be Required or Uninstall, and users had nothing to pick from. I'd check how Company Portal is deployed first. The script further down finds it for you, along with every VPP and LOB app and how it's assigned.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/company-portal-ddm-available-apps.html" title="Animation: an Available DDM app reaches the Apps tab when Company Portal is on DDM, and stops as not listed when Company Portal is still an MDM app" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What changed for Available DDM apps

Set a VPP or LOB app to DDM, assign it as Available to a user group, and it now shows in the Apps tab of Company Portal on enrolled iPhones and iPads, where users can choose and install it.

Microsoft's [Intune Customer Success post](https://techcommunity.microsoft.com/blog/intunecustomersuccess/introducing-the-new-ddm-available-app-experience-in-microsoft-intune/4580816) from 10 December says Company Portal now uses Apple's Managed App Distribution framework for a new app catalog, and users can follow the progress after they tap Install. DDM devices also report app status changes to Intune in near real time. They show up in the same reports as before: Device install status, User install status and the device's Managed apps page.

Intune also supports VPP apps with unlimited licenses now, from Apple Business and Apple School Manager, on iOS/iPadOS and macOS. For eligible free apps, you don't have to keep raising a fixed license count as more people get the app.

### New per-app settings for DDM apps

DDM apps get a few settings that MDM apps don't have. You'll find them on the app's assignments, in each group's app settings.

| Setting | What it controls | Needs |
|---|---|---|
| Automatic app updates | How the app updates, so devices don't have to check in with Intune to get updates | iOS/iPadOS 26 and later |
| Allow downloads over cellular | How app updates happen when the device is on cellular data | iOS/iPadOS 26 and later, supervised |
| Tap to pay screen lock enabled | Automatic screen lock after a supported Tap to Pay transaction that needed the device PIN | iOS/iPadOS 18 and later |
| Associated Domains | Which domains the app is associated with, for features that rely on them | iOS/iPadOS 18 and later |
| Associated Domains Direct Download Allowed | Whether the device can get associated-domain data straight from the domain, instead of only through Apple's service | iOS/iPadOS 18 and later |

## Who it affects

You'll care about this if you manage enrolled iPhones and iPads with Intune and already use DDM for apps, or were waiting for Available support before trying it. If you're also planning for [web-based enrollment becoming the iOS default](ios-web-based-enrollment-default.md) in early 2027, that one moves the start of enrollment away from the Company Portal app. I'd plan both together.

You pick MDM or DDM on the VPP token and on each LOB app's information page, and both default to MDM. Available VPP assignments only go to user groups, which means you'll be rolling this out by user.

## Before you move any apps

1. Find out how Company Portal is deployed. Is it a VPP app, and if so, on which token and with user or device licensing? Device-licensed VPP apps only install and update through MDM, and I haven't seen Microsoft say how that plays with Available DDM installs. Sort out licensing for Company Portal and the apps you're moving before anything else.
2. Count the iPhones and iPads below iOS/iPadOS 18. DDM app management needs 18 or later, so those devices keep their MDM apps. If you want automatic app updates or the cellular setting, count the devices below 26 as well, and for the cellular setting, the ones that aren't supervised. The jump from 18 to 26 also breaks n-1 compliance rules that subtract one from the current version, which is why I built an [Apple OS release watch](apple-os-release-watch.md).
3. Make a list of what has to stay on MDM regardless: any app with an app configuration policy, and LOB apps integrated with the Intune App SDK.
4. Decide on the token. Microsoft recommends a separate token in Apple Business just for DDM apps. Upload an existing token to move it to DDM and you lose its Available assignments.

Once a LOB app is on DDM you can't switch it back to MDM (it's in the Graph beta docs). Try it on a throwaway test app and a pilot user group before anything people rely on.

## A script to list your iOS apps and how they're assigned

You get every iOS/iPadOS VPP and LOB app with its bundle ID and how many Available and Required assignments it has. LOB apps also show their delivery type, and anything named Company Portal is flagged. It's read-only and asks for `DeviceManagementApps.Read.All`.

```powershell
# Uses the Graph beta mobileApps endpoint. Needs Microsoft.Graph.Authentication.
Connect-MgGraph -Scopes 'DeviceManagementApps.Read.All' -NoWelcome

$base = 'https://graph.microsoft.com/beta/deviceAppManagement/mobileApps'
$uri  = $base
$apps = @()
do {
    $page  = Invoke-MgGraphRequest -Method GET -Uri $uri
    $apps += $page.value
    $uri   = $page.'@odata.nextLink'
} while ($uri)

$ios = $apps | Where-Object { $_.'@odata.type' -in '#microsoft.graph.iosVppApp', '#microsoft.graph.iosLobApp' }

$report = foreach ($app in $ios) {
    $assigned = @((Invoke-MgGraphRequest -Method GET -Uri "$base/$($app.id)/assignments").value)
    $type     = $app.'@odata.type' -replace '#microsoft.graph.', ''
    [pscustomobject]@{
        Name          = $app.displayName
        BundleId      = $app.bundleId
        Type          = $type
        # LOB apps (beta): default, mobileDeviceManagement or declarativeDeviceManagement.
        Delivery      = if ($type -eq 'iosLobApp') { $app.appleDeviceAppDeliveryProtocolType } else { 'see VPP token' }
        Available     = @($assigned | Where-Object { $_.intent -eq 'available' }).Count
        Required      = @($assigned | Where-Object { $_.intent -eq 'required' }).Count
        CompanyPortal = $app.displayName -like '*Company Portal*'
    }
}

$report | Sort-Object Name | Format-Table -AutoSize
```

I couldn't find a Graph property that shows MDM or DDM for VPP apps or tokens, so for VPP apps you'll have to look at the token in the admin center, which is where the management type is set. If your Company Portal app has a different display name, look for it by bundle ID in the output.

## Questions people ask

**Can DDM-managed apps be assigned as Available in Intune?**
Yes, for iOS/iPadOS VPP and LOB apps, according to Intune's what's new for the week of 30 November 2026. You assign them to user groups and users install them from the Apps tab.

**Why don't Available DDM apps show in Company Portal?**
Company Portal itself has to be configured as a DDM-managed app. Until it is, it doesn't list Available DDM assignments.

**Which iOS versions support DDM app management in Intune?**
iOS/iPadOS 18 and later. Older devices stay on MDM.

**Should I use a new VPP token for DDM apps?**
Microsoft's advice is a separate token in Apple Business just for DDM apps. Uploading an existing token to move it to DDM loses the Available assignments it already has.

**Which new app settings do DDM apps get in Intune?**
Automatic app updates and Allow downloads over cellular need iOS/iPadOS 26 and later, and the cellular setting also needs supervised devices. Tap to pay screen lock enabled, Associated Domains and Associated Domains Direct Download Allowed need iOS/iPadOS 18 and later.

**Can I change an iOS LOB app from DDM back to MDM?**
No. The Graph beta docs say that once a LOB app is set to DDM, it can't be changed back to MDM.

## Sources

- [Introducing the new DDM available app experience in Microsoft Intune](https://techcommunity.microsoft.com/blog/intunecustomersuccess/introducing-the-new-ddm-available-app-experience-in-microsoft-intune/4580816), Intune Customer Success blog, 10 December 2026
- [What's new in Microsoft Intune](https://learn.microsoft.com/en-us/intune/whats-new/), week of 30 November 2026, "Install available declarative VPP and LOB apps in Company Portal", Microsoft Learn
- [Manage Apple volume-purchased apps](https://learn.microsoft.com/en-us/intune/app-management/deployment/manage-vpp-apple), Microsoft Learn
- [Add an iOS/iPadOS line-of-business app](https://learn.microsoft.com/en-us/intune/app-management/deployment/add-lob-ios), Microsoft Learn
- [iosLobApp resource type (beta)](https://learn.microsoft.com/en-us/graph/api/resources/intune-apps-ioslobapp?view=graph-rest-beta), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Can DDM-managed apps be assigned as Available in Intune?", "acceptedAnswer": {"@type": "Answer", "text": "Yes, for iOS/iPadOS VPP and LOB apps, according to Intune's what's new for the week of 30 November 2026. You assign them to user groups and users install them from the Apps tab."}},
    {"@type": "Question", "name": "Why don't Available DDM apps show in Company Portal?", "acceptedAnswer": {"@type": "Answer", "text": "Company Portal itself has to be configured as a DDM-managed app. Until it is, it doesn't list Available DDM assignments."}},
    {"@type": "Question", "name": "Which iOS versions support DDM app management in Intune?", "acceptedAnswer": {"@type": "Answer", "text": "iOS/iPadOS 18 and later. Older devices stay on MDM."}},
    {"@type": "Question", "name": "Should I use a new VPP token for DDM apps?", "acceptedAnswer": {"@type": "Answer", "text": "Microsoft's advice is a separate token in Apple Business just for DDM apps. Uploading an existing token to move it to DDM loses the Available assignments it already has."}},
    {"@type": "Question", "name": "Which new app settings do DDM apps get in Intune?", "acceptedAnswer": {"@type": "Answer", "text": "Automatic app updates and Allow downloads over cellular need iOS/iPadOS 26 and later, and the cellular setting also needs supervised devices. Tap to pay screen lock enabled, Associated Domains and Associated Domains Direct Download Allowed need iOS/iPadOS 18 and later."}},
    {"@type": "Question", "name": "Can I change an iOS LOB app from DDM back to MDM?", "acceptedAnswer": {"@type": "Answer", "text": "No. The Graph beta docs say that once a LOB app is set to DDM, it can't be changed back to MDM."}}
  ]
}
</script>

---

*Personal write-up. The script calls Graph beta, so run it in a lab tenant first. First written from what Microsoft had published by 1 December 2026, and updated from what it had published by 12 December 2026. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or Apple. Microsoft, Intune and Microsoft Graph are trademarks of the Microsoft group of companies, and Apple, Apple Business, Apple School Manager, Tap to Pay, iPhone, iPad, iOS and iPadOS are trademarks of Apple Inc.*
