---
title: "Windows Autopatch .NET Framework updates report"
title_suffix: false
description: "Windows Autopatch .NET Framework updates report: what it shows, how to read it and which devices need action first. Written for admins who run Autopatch."
date:
  created: 2026-12-03
  updated: 2026-12-21
slug: windows-autopatch-net-framework-updates-report
draft: false
comments: true
categories:
  - Microsoft changes
  - Intune
tags:
  - Windows Autopatch
  - Intune
  - Microsoft Graph
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7534127327266365441/"
---

# Windows Autopatch now reports .NET Framework updates per device

![Banner for the Windows Autopatch .NET Framework updates report, which shows each device's status for one release. Windows 10 ESU devices show as Not applicable and .NET Framework 3.5 isn't managed by Autopatch](../../assets/img/banners/autopatch-net-framework-report.webp){ .post-cover width="1200" height="630" fetchpriority=high }

The Windows Autopatch .NET Framework updates report, in the Intune admin center since 1 December 2026 (MC1575634), shows every device's status for one .NET Framework release you pick, including devices still waiting for someone to approve it. Autopatch only manages .NET Framework updates on Windows 11 devices in a quality update policy, so filter the list down to the devices the release applies to, then look at Needs review and Failed first.

The device list starts with every device in your tenant, which is why the numbers look wrong until that filter is on.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/autopatch-net-framework-report.html" title="Animation: a .NET Framework release installs on Windows 11 devices whose policy approves automatically, while devices under a manual-approval policy wait at Needs review" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What the report shows

The release list has every .NET Framework update Microsoft published in the past six months, whether you deployed it or not. Each device gets a status. Installed, Failed and Not applicable mean what they say. Paused means an admin stopped the release before the device installed it, and In progress means it's approved and offered but not installed yet. Needs review shows up only with manual approval, and it means the release is waiting for an admin to approve it.

The data refreshes every four hours, so a device that just installed may not show Installed until the next refresh. You can export the device list to CSV.

## Windows 11 only, and no .NET 3.5

Windows 10 devices on Extended Security Updates keep getting .NET Framework updates from Windows Update through their own settings, and the report lists them as Not applicable. If you're still working out which devices can move, my [Windows 11 hardware blocker report](windows11-readiness.md) lists them per device.

Autopatch can't manage .NET Framework 3.5 updates through quality update policies, and those updates aren't in the quality updates workflow.

Scope tags and role-based access control apply to the report too. If your role can't see everything, it shows "Some data is not available because of restricted permissions."

## How do I check .NET Framework updates in Windows Autopatch?

1. In the Intune admin center, go to Reports > Windows Autopatch > Windows quality updates, open the Reports tab and select .NET Framework updates report. Pick a release from the .NET Framework release list and select Generate report.
2. Set the Release applicability filter to Yes. That leaves devices that are in a quality update policy and on an OS build the update applies to.

With that filter on, I'd start with Needs review. Some of those releases will be held on purpose and some just never got approved, and you want to know which is which. Then look at Failed and check the Alerts and Last scan time columns, because a device that hasn't scanned in weeks has a different problem from one with an install error. If it hasn't checked in to Intune lately either, it may be one of the [devices no one owns anymore](device-hygiene.md).

Last, clear the filter and look for Windows 11 devices where Quality update policy shows None. They aren't in any quality update policy, so Autopatch doesn't manage their .NET Framework updates and their own Windows Update settings decide what they get. A device you've just removed from its last policy stays enrolled in Autopatch for 24 hours before its own settings take over.

Another Autopatch change is coming. Microsoft is retiring the Client Broker app, and the Remove button in Intune doesn't take it off devices straight away. An app update planned for shortly after 1 February 2027 should. I covered what to check in [Autopatch Client Broker retirement](autopatch-client-broker-retirement.md).

## When a device is in more than one policy

The Applies policy column names the quality update policy that sent the release to that device. If several policies offer it, the first one to offer it stays the applied policy.

Which policy wins is a different question. If a device is in an update ring and a quality update policy, the quality update policy controls approval and deferral, though deadlines and grace periods from the update ring still apply. If it's in several quality update policies, the policy approving the latest release takes priority.

You also can't change the approval method on an existing policy. To move from manual to automatic, you create a new policy.

## Finding the policies that hold releases

The report doesn't show approval methods, so you have to check each policy to see which ones are manual and for which update types. This script lists the approval settings in each quality update policy. It's read-only and needs `DeviceManagementConfiguration.Read.All`. The endpoint is Graph beta.

```powershell
# Only Microsoft.Graph.Authentication is required.
Connect-MgGraph -Scopes 'DeviceManagementConfiguration.Read.All' -NoWelcome

$uri = 'https://graph.microsoft.com/beta/deviceManagement/windowsQualityUpdatePolicies'
$policies = while ($uri) {
    $page = Invoke-MgGraphRequest -Method GET -Uri $uri
    $page.value
    $uri = $page.'@odata.nextLink'
}

$rows = foreach ($policy in $policies) {
    foreach ($setting in $policy.approvalSettings) {
        [pscustomobject]@{
            Policy       = $policy.displayName
            Cadence      = $setting.windowsQualityUpdateCadence
            Category     = $setting.windowsQualityUpdateCategory
            Approval     = $setting.approvalMethodType          # manual or automatic
            DeferralDays = $setting.deferredDeploymentInDay     # automatic approval only
        }
    }
}

# Descending puts 'manual' above 'automatic'.
$rows | Sort-Object @{ Expression = 'Approval'; Descending = $true }, Policy | Format-Table -AutoSize
```

Microsoft recommends automatic approval for security updates. It suggests manual approval for optional or non-security updates, and then only in special cases. If a security row comes back manual and nobody can tell you why, that's the one I'd chase.

## Questions people ask

**Where is the .NET Framework updates report in Intune?**
Reports > Windows Autopatch > Windows quality updates, then the Reports tab and .NET Framework updates report. You pick a release and select Generate report.

**Why does a device show Needs review?**
Its quality update policy uses manual approval for that update type, and no one has approved the release yet.

**Does Windows Autopatch manage .NET Framework updates on Windows 10?**
Only on Windows 11. Windows 10 ESU devices keep getting them from Windows Update through their own settings, and the report lists them as Not applicable.

**Can Windows Autopatch manage .NET Framework 3.5 updates?**
Not through quality update policies, and those updates don't show up in the quality updates workflow.

**How often does the .NET Framework updates report refresh?**
Every four hours. A fresh install may not show up until the next refresh.

## Sources

- [MC1575634: New Windows Autopatch report: .NET Framework updates](https://mc.merill.net/message/MC1575634), Microsoft 365 message center, 1 December 2026
- [.NET Framework updates report](https://learn.microsoft.com/en-us/windows/deployment/windows-autopatch/monitor/net-framework-updates-report), Microsoft Learn
- [Windows quality updates and .NET Framework updates](https://learn.microsoft.com/en-us/windows/deployment/windows-autopatch/manage/windows-autopatch-windows-quality-update-overview), Microsoft Learn
- [List windowsQualityUpdatePolicies (beta)](https://learn.microsoft.com/en-us/graph/api/intune-softwareupdate-windowsqualityupdatepolicy-list?view=graph-rest-beta), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Where is the .NET Framework updates report in Intune?", "acceptedAnswer": {"@type": "Answer", "text": "Reports > Windows Autopatch > Windows quality updates, then the Reports tab and .NET Framework updates report. You pick a release and select Generate report."}},
    {"@type": "Question", "name": "Why does a device show Needs review?", "acceptedAnswer": {"@type": "Answer", "text": "Its quality update policy uses manual approval for that update type, and no one has approved the release yet."}},
    {"@type": "Question", "name": "Does Windows Autopatch manage .NET Framework updates on Windows 10?", "acceptedAnswer": {"@type": "Answer", "text": "Only on Windows 11. Windows 10 ESU devices keep getting them from Windows Update through their own settings, and the report lists them as Not applicable."}},
    {"@type": "Question", "name": "Can Windows Autopatch manage .NET Framework 3.5 updates?", "acceptedAnswer": {"@type": "Answer", "text": "Not through quality update policies, and those updates don't show up in the quality updates workflow."}},
    {"@type": "Question", "name": "How often does the .NET Framework updates report refresh?", "acceptedAnswer": {"@type": "Answer", "text": "Every four hours. A fresh install may not show up until the next refresh."}}
  ]
}
</script>

---

*Personal write-up. If a column comes back blank, Graph beta has probably moved under the script. Check the beta docs before you blame it. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Windows, Windows Autopatch, Intune, .NET and Microsoft Graph are trademarks of the Microsoft group of companies.*
