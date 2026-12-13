---
title: "Windows 365 Cloud PC Settings: All users and All devices GA"
title_suffix: false
description: "Windows 365 Cloud PC Settings can now target All users or All devices. Which object takes which, how rank settles conflicts, and a read-only check."
date:
  created: 2026-12-13
slug: windows-365-cloud-pc-settings-all-users-all-devices
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Intune
tags:
  - Intune
  - Windows 365
  - Microsoft Graph
  - PowerShell
---

# Cloud PC Settings can now target All users and All devices

![Windows 365 Cloud PC Settings in Intune can now be assigned to All users or All devices: Cloud PC configurations and Windows App settings take All users, Remote Connection Experience takes All devices, and rank decides conflicts](../../assets/img/banners/windows-365-cloud-pc-settings-all-users.webp){ .post-cover width="1200" height="630" fetchpriority=high }

You can now assign Windows 365 Cloud PC Settings to All users or All devices, depending on the settings object, as well as to groups. Microsoft lists it as generally available in the Windows 365 what's new for the week of 7 December 2026, after a public preview that started the week of 5 October. You'll find it in the Intune admin center under **Devices** > **Cloud PC Settings**, in the Manage Windows 365 Cloud PCs section.

The same week, Microsoft started switching off editing for the old User settings (legacy) policies. Those still apply, so I'd list what's left of them and check the ranks before anything goes tenant-wide.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/windows-365-cloud-pc-settings-all-users.html" title="Animation: a Cloud PC configurations policy assigned to All users at rank 3 disables local admin, an IT group policy at rank 1 enables it, and the rank 1 policy wins for that setting while Not configured settings stay out of the comparison" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## Which settings take All users or All devices

Which target you get depends on the settings object:

| Settings object | Targets | What it sets |
|---|---|---|
| Cloud PC configurations | User groups or All users | Enable local admin, business continuity and disaster recovery (point-in-time restore, Cross-Region Disaster Recovery, Disaster Recovery Plus), AI-enabled features (Frontier preview) |
| Windows App settings | User groups or All users | What users can start themselves: reset, Restore, Disaster Recovery Plus and provisioning a Reserve Cloud PC |
| Remote Connection Experience | Device groups or All devices | Context-based redirection, plugin configuration (preview), input protection (preview), display protection, default display settings |

The assignment steps on Learn only offer **Add groups** and **Add all users** or **Add all devices**. They don't mention exclusion groups.

Context-based redirection went GA at Ignite, according to the Book of News. I covered it in my [Ignite 2026 GA and preview list](ignite-2026-ga-vs-preview.md#windows-365-context-based-redirections).

## Who it affects

Anyone who manages Windows 365 Cloud PCs through Cloud PC Settings in Intune. Windows App settings only apply to users assigned to Windows 365 Enterprise, Windows 365 Flex Dedicated and Windows 365 Reserve provisioning policies. If you use scope tags to split admin duties, keep in mind that one All users or All devices policy now reaches past the groups each admin manages.

## Check this first

1. **What each policy turns on.** With Enable local admin on, every assigned user becomes a local administrator on each of their own Cloud PCs. Enable users to reset their Cloud PC lets them reprovision it from the Windows 365 app or web app. Assign either one to All users and there's no group left to limit who gets it.
2. **Rank.** Every settings policy has a unique global rank, and 1 is the highest. A new policy gets the lowest rank by default, so a new All users policy loses any conflict with your existing policies until you move it up with **Rerank policies**. When two policies set the same setting differently, the higher rank wins for that setting only, and settings left as Not configured don't take part. AI-enabled features are the exception: the most secure policy wins whatever its rank.
3. **User settings (legacy).** You can't create new ones, and Microsoft is now switching off editing too. Existing ones keep applying. Cloud PC configurations and Windows App settings override them when they conflict, so list them before you add an All users policy.
4. **What All devices covers.** Remote Connection Experience settings apply just in time, as a user connects to a targeted Cloud PC. Learn doesn't spell out which Cloud PCs All devices includes, so I'd test a connection on each Cloud PC type you run before relying on it.
5. **Display protection.** Learn lists it under Remote Connection Experience but says you configure it separately, under IO Protection in Intune.
6. **Scope tags.** Check which admins can see and edit a policy assigned to All users or All devices.

## A read-only check with Microsoft Graph

I couldn't find a Graph resource for Cloud PC configurations, Windows App settings or Remote Connection Experience in the v1.0 or beta docs, so the script reads what Graph does show. It lists the legacy User settings policies that still apply, with their local admin and reset values, and your provisioning policies with their types and groups. It only reads, and it needs `CloudPC.Read.All`.

```powershell
# Read-only. Lists the Windows 365 settings Graph can show you before you add an
# All users or All devices policy. Needs Microsoft.Graph.Authentication.
Connect-MgGraph -Scopes 'CloudPC.Read.All' -NoWelcome
$base = 'https://graph.microsoft.com/v1.0/deviceManagement/virtualEndpoint'

function Get-AllPages([string]$Uri) {
    while ($Uri) {
        $page = Invoke-MgGraphRequest -Method GET -Uri $Uri
        $page.value
        $Uri = $page.'@odata.nextLink'
    }
}

# User settings (legacy): you can't create or edit them any more, but they still apply.
$legacy = foreach ($p in Get-AllPages "$base/userSettings?`$expand=assignments") {
    [pscustomobject]@{
        Policy     = $p.displayName
        LocalAdmin = $p.localAdminEnabled
        UserReset  = $p.resetEnabled
        GroupIds   = (@($p.assignments | ForEach-Object { $_.target.groupId }) | Where-Object { $_ }) -join ', '
    }
}

# Provisioning policies: Windows App settings only reach users on Enterprise,
# Flex Dedicated and Reserve provisioning policies.
$prov = foreach ($p in Get-AllPages "$base/provisioningPolicies?`$expand=assignments") {
    [pscustomobject]@{
        Policy   = $p.displayName
        Type     = $p.provisioningType
        GroupIds = (@($p.assignments | ForEach-Object { $_.target.groupId }) | Where-Object { $_ }) -join ', '
    }
}

if ($legacy) { $legacy | Format-Table -AutoSize } else { 'No User settings (legacy) policies left.' }
if ($prov)   { $prov   | Format-Table -AutoSize } else { 'No provisioning policies found.' }
```

A legacy policy with `LocalAdmin` set to True is the one to compare first against any Cloud PC configurations policy you plan for All users.

## Questions people ask

**Is All users and All devices targeting for Cloud PC Settings generally available?**
Yes. The Windows 365 what's new lists it as generally available in the week of 7 December 2026, after a public preview that started the week of 5 October 2026.

**Which Cloud PC Settings can target All devices?**
Only Remote Connection Experience. Cloud PC configurations and Windows App settings take user groups or All users.

**What happens when two Cloud PC Settings policies conflict?**
The policy with the higher rank wins, where 1 is the highest, and it's decided setting by setting. Settings left as Not configured don't count. For AI-enabled features, the most secure policy wins whatever its rank.

**Do User settings (legacy) policies still apply?**
Yes. You can't create new ones and editing is being switched off, but existing policies keep applying until you delete them. Cloud PC configurations and Windows App settings override them when they conflict.

**Can I exclude groups from an All users Cloud PC Settings policy?**
Learn doesn't document a way to. Its assignment steps only show adding groups or all users, with no mention of exclusions.

**Can I read Cloud PC configurations with Microsoft Graph?**
I couldn't find a resource for Cloud PC configurations, Windows App settings or Remote Connection Experience in the v1.0 or beta Graph docs. Graph does list the legacy User settings and provisioning policies, both with CloudPC.Read.All.

## Sources

- [What's new in Windows 365 Enterprise and Windows 365 Flex](https://learn.microsoft.com/en-us/windows-365/enterprise/whats-new), weeks of 7 December and 5 October 2026, Microsoft Learn
- [Settings overview](https://learn.microsoft.com/en-us/windows-365/enterprise/settings-overview), Microsoft Learn
- [Cloud PC configurations](https://learn.microsoft.com/en-us/windows-365/enterprise/cloud-pc-configurations), Microsoft Learn
- [Windows App settings](https://learn.microsoft.com/en-us/windows-365/enterprise/windows-app-settings), Microsoft Learn
- [Remote Connection Experience](https://learn.microsoft.com/en-us/windows-365/enterprise/remote-connection-experience), Microsoft Learn
- [List userSettings](https://learn.microsoft.com/en-us/graph/api/virtualendpoint-list-usersettings?view=graph-rest-1.0) and [List provisioningPolicies](https://learn.microsoft.com/en-us/graph/api/virtualendpoint-list-provisioningpolicies?view=graph-rest-1.0), Microsoft Graph v1.0

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Is All users and All devices targeting for Cloud PC Settings generally available?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. The Windows 365 what's new lists it as generally available in the week of 7 December 2026, after a public preview that started the week of 5 October 2026."
      }
    },
    {
      "@type": "Question",
      "name": "Which Cloud PC Settings can target All devices?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Only Remote Connection Experience. Cloud PC configurations and Windows App settings take user groups or All users."
      }
    },
    {
      "@type": "Question",
      "name": "What happens when two Cloud PC Settings policies conflict?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "The policy with the higher rank wins, where 1 is the highest, and it's decided setting by setting. Settings left as Not configured don't count. For AI-enabled features, the most secure policy wins whatever its rank."
      }
    },
    {
      "@type": "Question",
      "name": "Do User settings (legacy) policies still apply?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. You can't create new ones and editing is being switched off, but existing policies keep applying until you delete them. Cloud PC configurations and Windows App settings override them when they conflict."
      }
    },
    {
      "@type": "Question",
      "name": "Can I exclude groups from an All users Cloud PC Settings policy?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Learn doesn't document a way to. Its assignment steps only show adding groups or all users, with no mention of exclusions."
      }
    },
    {
      "@type": "Question",
      "name": "Can I read Cloud PC configurations with Microsoft Graph?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "I couldn't find a resource for Cloud PC configurations, Windows App settings or Remote Connection Experience in the v1.0 or beta Graph docs. Graph does list the legacy User settings and provisioning policies, both with CloudPC.Read.All."
      }
    }
  ]
}
</script>

---

*Written from Microsoft Learn on 13 December 2026. I haven't assigned an All users or All devices policy in a tenant, and the script has only run against mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Windows 365, Microsoft Intune, Microsoft Graph and Windows App are trademarks of the Microsoft group of companies.*
