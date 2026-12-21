---
title: "Intune eSIM profile status with Microsoft Graph beta"
title_suffix: false
description: "Intune eSIM profile status with Microsoft Graph beta: what deviceESimStatuses returns for Windows, which fields are personal data, and a read-only export."
date:
  created: 2026-12-21
  updated: 2026-12-21
slug: intune-esim-profile-status-graph-beta
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Intune
tags:
  - Intune
  - Microsoft Graph
  - eSIM
  - PowerShell
---

# Intune now lists eSIM profile status tenant-wide in Graph beta

![Banner: Intune eSIM profile status across the tenant from one Microsoft Graph beta endpoint, deviceESimStatuses. It's read-only and covers Windows, and Microsoft hasn't published its permission yet](../../assets/img/banners/intune-esim-profile-status.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Intune now reports eSIM profile status for your whole tenant through one Microsoft Graph beta endpoint, `deviceESimStatuses`. It's read-only, it covers Windows, and it lists each profile's state, its download and install errors, and identifiers such as the ICCID, IMEI and phone number.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/intune-esim-profile-status.html" title="Animation: the read-only export keeps each eSIM profile's state and errors in the CSV, and leaves the ICCID, IMEI and phone number out" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

The call is `GET https://graph.microsoft.com/beta/deviceManagement/deviceESimStatuses`, and it returns one paged list. Microsoft announced it in the Intune what's new for the week of 14 December 2026 as "Report tenant-wide eSIM profile status with Microsoft Graph (beta)". Each status object holds an `eSimProfiles` collection for that device. The export further down keeps the state and errors and leaves the identifiers out of the CSV.

There's no Graph reference page for it yet, so I couldn't find the permission it needs or what the fields mean on Learn. I looked in the Graph docs repo on GitHub too and found nothing. The beta `$metadata` does define it, and this is the entity as it stood on 21 December 2026:

```xml
<EntityType Name="deviceESimStatus" BaseType="graph.entity">
  <Property Name="eSimProfiles" Type="Collection(graph.eSimProfile)" Nullable="false" />
  <Property Name="lastSyncDateTime" Type="Edm.DateTimeOffset" />
</EntityType>
```

## What does deviceESimStatuses return?

Each object has an `id`, a `lastSyncDateTime` and the `eSimProfiles` collection. It doesn't carry a device name. The announcement calls these device status objects, but I haven't found anything that says whether the `id` matches the Intune managed device ID. Check that against one device you know before you join this to your [device inventory](inventory-all-devices.md).

The `eSimProfile` type in the metadata has 25 properties. These are the ones I'd look at first:

| Property | Value or type in the metadata |
| --- | --- |
| `state` | `unknown`, `installing`, `installed`, `deleting` or `error` |
| `errorDetail` and `downloadErrorDetail` | One of 35 values in the metadata, from `none` to codes like `remoteServerUnreachable`, `notEnoughSpaceOnCard`, `profileNotReleasedByOperator` and `errorUserDenied` |
| `discoveryState` | `unknown`, `requested`, `executing`, `completed` or `failed` |
| `isActive`, `isEnabled`, `autoEnable` | True or false |
| `label`, `subscriberCarrierNetwork`, `slot` | Text |
| `iccid`, `imei`, `meid`, `eid`, `phoneNumber` | Text. Treat these as personal data. |

The metadata only gives names and types. Microsoft hasn't described any of them yet, so read the values from your own tenant before you build anything on them.

## How it differs from the older eSIM API

Graph beta already had eSIM resources, and they're easy to mix up.

| | `deviceESimStatuses` (new) | `embeddedSIMDeviceState` (older) |
| --- | --- | --- |
| Path | `/deviceManagement/deviceESimStatuses` | `/deviceManagement/embeddedSIMActivationCodePools/{id}/deviceStates` |
| What it covers | eSIM profile status across the tenant | Activation code deployment state for one pool |
| Writes | None | Create methods |
| Permission | Not published yet | `DeviceManagementConfiguration.Read.All` to list |

## Who should look at this

If you run Windows devices with eSIM, for example cellular laptops for staff who travel or work in the field, this gives you one tenant-wide view of whether their profiles installed. If every device you manage uses a physical SIM or has no cellular hardware, you can leave it for now.

It's also useful if you already build reports from Graph. One paged list is easier to export than checking devices one at a time.

## What I'd check before using it

1. **The permission.** Microsoft hasn't listed one. The older eSIM API lists `DeviceManagementConfiguration.Read.All`, so I'd try that first in a test tenant. My lab call returned 200 with it, but my sign-in also held other Intune scopes, including write ones, so that doesn't prove it's enough on its own. If it comes back 403, try another read scope before anything that can write. A 403 doesn't always mean a missing scope, though. In [the 403 that started Zero-Access](zero-access-origin-story.md) the permission was there and the per-site grant was missing.
2. **Personal data.** The response includes ICCID, IMEI, EID and phone numbers. Treat a raw export the way you'd treat any file of phone numbers, and keep only the columns you need.
3. **Paging.** Follow `@odata.nextLink` until it runs out, or a large tenant's report will miss devices.
4. **Beta drift.** Graph beta APIs can change. Keep it out of scheduled production automation unless it moves to v1.0, and re-check the property names when you rerun it. I'd approach it the same way I [audit any new Intune feature](intune-suite-read-only-audit.md), with something that can only read.
5. **Errors first.** Sort by `state` and the two error fields. A device with a failed profile may have no cellular data away from Wi-Fi.

## A read-only export

This pages through every status object and writes one CSV row per profile, plus one row for any status object with no profiles. It leaves out the ICCID, IMEI, MEID, EID and phone number, and it lists the profiles that report an error. If Graph returns no status objects, it says so and doesn't write a CSV.

```powershell
# Reads eSIM profile status from Graph beta and writes a CSV. Changes nothing in the tenant.
# Microsoft hasn't published the permission yet. DeviceManagementConfiguration.Read.All is
# what the older eSIM API uses, so it's a guess here. Change it with -Scope if it 403s.
param(
    [string]$Scope = 'DeviceManagementConfiguration.Read.All',
    [string]$OutFile = '.\esim-profile-status.csv'
)

Connect-MgGraph -Scopes $Scope -NoWelcome

$uri = 'https://graph.microsoft.com/beta/deviceManagement/deviceESimStatuses'
$statuses = @()
while ($uri) {
    $resp = Invoke-MgGraphRequest -Method GET -Uri $uri -ErrorAction Stop
    if ($resp.value) { $statuses += $resp.value }
    $uri = $resp.'@odata.nextLink'
}

# One row per profile. ICCID, IMEI, MEID, EID and phone number stay out of the file.
$rows = foreach ($s in $statuses) {
    $profiles = @($s.eSimProfiles | Where-Object { $_ })
    if ($profiles.Count -eq 0) {
        [pscustomobject]@{
            StatusId = $s.id; LastSync = $s.lastSyncDateTime; Label = $null; Carrier = $null
            State = 'no profiles'; Active = $null; ErrorDetail = $null; DownloadError = $null
        }
        continue
    }
    foreach ($p in $profiles) {
        [pscustomobject]@{
            StatusId      = $s.id
            LastSync      = $s.lastSyncDateTime
            Label         = $p.label
            Carrier       = $p.subscriberCarrierNetwork
            State         = $p.state
            Active        = $p.isActive
            ErrorDetail   = $p.errorDetail
            DownloadError = $p.downloadErrorDetail
        }
    }
}

"Status objects: $($statuses.Count). CSV rows: $(@($rows).Count)."

if ($statuses.Count -eq 0) {
    'Graph returned no eSIM status objects, so there was nothing to check. No CSV written.'
    return
}

$failed = $rows | Where-Object {
    $_.State -eq 'error' -or
    ($_.ErrorDetail -and $_.ErrorDetail -ne 'none') -or
    ($_.DownloadError -and $_.DownloadError -ne 'none')
}
if ($failed) {
    $failed | Sort-Object State, ErrorDetail, DownloadError |
        Format-Table StatusId, LastSync, Label, State, ErrorDetail, DownloadError -AutoSize
} else {
    'No profile reports an error.'
}

$rows | Export-Csv -Path $OutFile -NoTypeInformation
```

It needs only the `Microsoft.Graph.Authentication` module. Graph normally returns enum values as their names, such as `installed` or `none`, and the filter assumes that.

I ran the first version of this script in my lab tenant on 21 December 2026, with PowerShell 7.7.1 and Microsoft.Graph.Authentication 2.42.0. The endpoint answered 200 with an empty list, because my lab has no eSIM data to report. I also ran it against mocked responses. Paging, the row per profile, the error list and leaving out the identifiers all worked there, and a mocked 403 stopped it before it wrote a CSV. I still haven't seen it return a real eSIM profile, so compare the CSV with a device you know before you trust the error list.

The lab run doesn't settle the permission question. My sign-in had other Intune scopes from earlier tests, write ones included, so I can't say `DeviceManagementConfiguration.Read.All` is enough on its own.

The first version printed "No profile reports an error." when there was nothing to check, and wrote an empty CSV. So I added the empty-result check after the lab run, and I've only run that check against mocked responses. Save the script as a `.ps1` file and run that. If you paste it into a console, `return` may not stop the lines after it, and you'd still get an empty CSV. PowerShell 7.7.1 also warns that `-NoTypeInformation` is obsolete. You can ignore it. The switch is still there for Windows PowerShell 5.1.

![PowerShell output from the lab tenant: GET deviceESimStatuses returned HTTP 200 with 0 status objects, PowerShell warned that NoTypeInformation is obsolete, the script printed No profile reports an error, and the CSV was 0 bytes](../../assets/img/media/esim-status-01-live-result.webp){ width="1732" height="210" loading=lazy }

First version of the script in my lab tenant: the endpoint answers 200 with an empty list.

![PowerShell output against mocked responses: 4 status objects and 5 CSV rows, three profiles listed with errors, and every check passed, including no ICCID, IMEI or phone number in the CSV](../../assets/img/media/esim-status-02-mock-result.webp){ width="832" height="321" loading=lazy }

The same script against mocked responses. These are not real devices.

## Questions people ask

**What is deviceESimStatuses in Microsoft Graph?**
A Graph beta endpoint, GET /deviceManagement/deviceESimStatuses, that lists eSIM profile status across an Intune tenant. Each object holds an eSimProfiles collection with each profile's state, its download and install errors, and its identifiers. Microsoft lists it for Windows.

**Which permission does deviceESimStatuses need?**
Microsoft hasn't published one as of 21 December 2026. The older eSIM activation code pool API lists DeviceManagementConfiguration.Read.All, so I'd try that first in a test tenant. My lab call returned 200 with it, but my sign-in also held other Intune scopes, so that doesn't confirm it's enough on its own.

**Can I create or delete eSIM profiles with deviceESimStatuses?**
No. Microsoft says the API doesn't create, update or delete eSIM profiles. It only reads status.

**Is deviceESimStatuses the same as embeddedSIMDeviceState?**
They're separate APIs. embeddedSIMDeviceState shows the deployment state of an eSIM activation code pool for each device. deviceESimStatuses lists eSIM profile status across the whole tenant.

**Does the eSIM status export include personal data?**
Yes. Each profile can include the ICCID, IMEI, MEID, EID and phone number. My script leaves those out of its CSV, and I'd handle any raw export like any other file of phone numbers.

## Sources

- [What's new in Microsoft Intune, week of December 14, 2026: Report tenant-wide eSIM profile status with Microsoft Graph (beta)](https://learn.microsoft.com/en-us/intune/whats-new/#report-tenant-wide-esim-profile-status-with-microsoft-graph-beta-), Microsoft Learn
- [Microsoft Graph beta metadata](https://graph.microsoft.com/beta/$metadata) (the `deviceESimStatus` and `eSimProfile` types), Microsoft Graph
- [embeddedSIMDeviceState resource type (beta)](https://learn.microsoft.com/en-us/graph/api/resources/intune-esim-embeddedsimdevicestate?view=graph-rest-beta) and [List embeddedSIMDeviceStates (beta)](https://learn.microsoft.com/en-us/graph/api/intune-esim-embeddedsimdevicestate-list?view=graph-rest-beta), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is deviceESimStatuses in Microsoft Graph?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "A Graph beta endpoint, GET /deviceManagement/deviceESimStatuses, that lists eSIM profile status across an Intune tenant. Each object holds an eSimProfiles collection with each profile's state, its download and install errors, and its identifiers. Microsoft lists it for Windows."
      }
    },
    {
      "@type": "Question",
      "name": "Which permission does deviceESimStatuses need?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft hasn't published one as of 21 December 2026. The older eSIM activation code pool API lists DeviceManagementConfiguration.Read.All, so I'd try that first in a test tenant. My lab call returned 200 with it, but my sign-in also held other Intune scopes, so that doesn't confirm it's enough on its own."
      }
    },
    {
      "@type": "Question",
      "name": "Can I create or delete eSIM profiles with deviceESimStatuses?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. Microsoft says the API doesn't create, update or delete eSIM profiles. It only reads status."
      }
    },
    {
      "@type": "Question",
      "name": "Is deviceESimStatuses the same as embeddedSIMDeviceState?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "They're separate APIs. embeddedSIMDeviceState shows the deployment state of an eSIM activation code pool for each device. deviceESimStatuses lists eSIM profile status across the whole tenant."
      }
    },
    {
      "@type": "Question",
      "name": "Does the eSIM status export include personal data?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. Each profile can include the ICCID, IMEI, MEID, EID and phone number. My script leaves those out of its CSV, and I'd handle any raw export like any other file of phone numbers."
      }
    }
  ]
}
</script>

---

*The API details come from Microsoft Learn and the Microsoft Graph beta metadata as of 21 December 2026. I ran the first version of the script in my lab tenant, which had no eSIM data, and against mocked responses. I've only run the empty-result check in this version against mocked responses. `deviceESimStatuses` is a Graph beta endpoint, which can change. Synthetic values only. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Intune, Microsoft Graph, Microsoft Learn, GitHub, Windows and PowerShell are trademarks of the Microsoft group of companies.*
