---
title: "Windows Autopatch Client Broker retirement"
description: "Windows Autopatch Client Broker retirement: what the Intune Remove option does, the 1 February 2027 date, and a read-only check of the app's assignments."
date: 2026-12-04
slug: windows-autopatch-client-broker-retirement-mc1577060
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
---

# Autopatch Client Broker is retiring, and Remove won't take it off devices straight away

![Windows Autopatch Client Broker is retiring. The Intune Remove option deletes the app from Intune, and devices lose it either through an Uninstall assignment or through an app update Microsoft plans for shortly after 1 February 2027](../../assets/img/banners/autopatch-client-broker-retirement.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Microsoft is retiring the Windows Autopatch Client Broker (MC1577060, KB5138362), and nothing needs to change to keep Autopatch working. It should disappear from devices with an app update Microsoft plans for shortly after 1 February 2027. Until then, Intune has a removal option for it under Manage client broker, and its Remove button does less than the name suggests: it deletes the app from Intune without immediately uninstalling it from devices.

If you'd rather have it off your connected devices sooner, uninstall it before you delete it.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/autopatch-client-broker-retirement.html" title="Animation: the Intune Remove option deletes Client Broker from Intune and the app stays on a Windows device until a later app update. An Uninstall assignment removes it from connected devices." loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## The retirement timeline

Client Broker was originally there to run a device readiness check plugin that reported to the Autopatch service, and to collect diagnostic logs automatically for support requests.

| When | What happens |
| --- | --- |
| 1 December 2026 to 1 February 2027 | A temporary removal option in Intune, under Tenant administration > Tenant management > Actions > Manage client broker. It reaches tenants at different times. |
| Shortly after 1 February 2027 | An app update is planned to remove Client Broker from devices as they connect and become eligible. |

There's no per-device date. If the new option hasn't reached your tenant yet, Manage client broker still links to the existing Client Broker page. Once it has, it opens a removal pop-up, and Cancel leaves the app where it is.

## Remove only touches Intune

Removing Client Broker from devices is the job of that planned app update, unless an Uninstall assignment has already taken it off. A device that stays offline can't get the update and might keep the app.

If all you want is a tidy app list in Intune, Remove is enough.

## Uninstall first, then delete

These steps work during the temporary removal window and at any time after it:

1. Go to Apps > Windows > Windows apps and open Windows Autopatch Client Broker.
2. Under Properties > Assignments, move every group from Required to Uninstall and save. Leaving a Required assignment in place could reinstall it while Intune uninstalls it.
3. Under Overview, watch Device install status and User install status until neither shows Installed.
4. Delete the app.

KB5138362 uses the same order, and I'd stick to it. Deleting the app takes its assignments with it, so there'd be nothing left to send the uninstall.

For devices that are often offline, you can keep the Uninstall assignment in place longer, or use the PowerShell script in KB5138362. That script removes Client Broker from the device it runs on and leaves the Intune app and its assignments alone. Read it and try it on a test device before you run it anywhere else.

## Who has it assigned as Required

Step 2 means finding every group that has Client Broker as Required. The script below pulls the app and its assignments from Graph v1.0 with `DeviceManagementApps.Read.All`. Like the policy check in my [.NET Framework updates report post](autopatch-net-framework-report.md), it only sends GET requests.

```powershell
# Uses Invoke-MgGraphRequest from Microsoft.Graph.Authentication.
Connect-MgGraph -Scopes 'DeviceManagementApps.Read.All' -NoWelcome

$base = 'https://graph.microsoft.com/v1.0/deviceAppManagement/mobileApps'
$uri  = $base
$apps = while ($uri) {
    $page = Invoke-MgGraphRequest -Method GET -Uri $uri -OutputType PSObject
    $page.value
    $uri  = $page.'@odata.nextLink'
}

$found = @($apps | Where-Object displayName -like '*Client Broker*')
if (-not $found) { 'No Client Broker app found in Intune.' }

foreach ($app in $found) {
    $result = Invoke-MgGraphRequest -Method GET -Uri "$base/$($app.id)/assignments" -OutputType PSObject
    if (-not $result.value) { "$($app.displayName): no assignments" }
    foreach ($a in $result.value) {
        [pscustomobject]@{
            App     = $app.displayName
            Intent  = $a.intent                     # required, uninstall, available ...
            Target  = $a.target.'@odata.type' -replace '#microsoft.graph.', ''
            GroupId = $a.target.groupId             # empty for all users or all devices
        }
    }
}
```

If it finds nothing, the app may already have been deleted from Intune, and devices can still have it installed until the app update reaches them.

## Questions people ask

**Do I need to remove Windows Autopatch Client Broker?**
Only if you want it gone early. Microsoft says no action is required to keep Autopatch working, and plans an app update that removes Client Broker from devices shortly after 1 February 2027.

**Does the Remove option uninstall Client Broker from devices?**
It deletes the app from Intune but doesn't uninstall it from devices straight away. Devices lose it through the later app update, or through an Uninstall assignment if you set one up before deleting the app.

**When will Client Broker be removed from devices?**
Shortly after 1 February 2027, through a planned app update that devices get as they connect and become eligible. There's no per-device date.

**Where is the Client Broker removal option in Intune?**
Under Tenant administration > Tenant management > Actions > Manage client broker, from 1 December 2026 until 1 February 2027. It reaches tenants at different times.

**What happens to Client Broker on offline devices?**
They can't get the app update while they're offline and might keep Client Broker. Autopatch keeps working on them.

## Sources

- [KB5138362: Windows Autopatch Client Broker retirement](https://support.microsoft.com/en-us/servicing/os/windows/docs/2026/12/kb5138362-retirement-of-windows-autopatch-client-broker), Microsoft Support, 1 December 2026
- [Windows Autopatch Client Broker (retiring)](https://learn.microsoft.com/en-us/windows/deployment/windows-autopatch/deploy/windows-autopatch-client-broker), Microsoft Learn
- [MC1577060](https://mc.merill.net/message/MC1577060), Microsoft 365 message center
- [List mobileApps](https://learn.microsoft.com/en-us/graph/api/intune-apps-mobileapp-list?view=graph-rest-1.0) and [List mobileAppAssignments](https://learn.microsoft.com/en-us/graph/api/intune-apps-mobileappassignment-list?view=graph-rest-1.0), Microsoft Graph v1.0

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Do I need to remove Windows Autopatch Client Broker?", "acceptedAnswer": {"@type": "Answer", "text": "Only if you want it gone early. Microsoft says no action is required to keep Autopatch working, and plans an app update that removes Client Broker from devices shortly after 1 February 2027."}},
    {"@type": "Question", "name": "Does the Remove option uninstall Client Broker from devices?", "acceptedAnswer": {"@type": "Answer", "text": "It deletes the app from Intune but doesn't uninstall it from devices straight away. Devices lose it through the later app update, or through an Uninstall assignment if you set one up before deleting the app."}},
    {"@type": "Question", "name": "When will Client Broker be removed from devices?", "acceptedAnswer": {"@type": "Answer", "text": "Shortly after 1 February 2027, through a planned app update that devices get as they connect and become eligible. There's no per-device date."}},
    {"@type": "Question", "name": "Where is the Client Broker removal option in Intune?", "acceptedAnswer": {"@type": "Answer", "text": "Under Tenant administration > Tenant management > Actions > Manage client broker, from 1 December 2026 until 1 February 2027. It reaches tenants at different times."}},
    {"@type": "Question", "name": "What happens to Client Broker on offline devices?", "acceptedAnswer": {"@type": "Answer", "text": "They can't get the app update while they're offline and might keep Client Broker. Autopatch keeps working on them."}}
  ]
}
</script>

---

*These are my own notes. Run even a read-only script in a test tenant before production. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Windows, Windows Autopatch, Intune and Microsoft Graph are trademarks of the Microsoft group of companies.*
