---
title: "Device in Entra but not in Intune? Check the MDM user scope"
title_suffix: false
description: "Device in Entra but not in Intune? In my lab, a licensed user outside the MDM user scope joined Entra at OOBE and never enrolled, with no error. Atlas, part 2."
date:
  created: 2026-12-24
  updated: 2026-12-25
slug: intune-enrollment-mdm-user-scope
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
series_part: 2
series_short: "Outside the MDM user scope"
series_result: "Joined Entra, never enrolled, no error"
---

# Device in Entra but not in Intune? Check the MDM user scope

![Banner: Windows enrollment atlas, part 2. Device in Entra but not in Intune? Check the MDM user scope. In my lab, a licensed user outside the scope joined Entra at OOBE, never enrolled and saw no error. Entra joined, no enrollment attempt, Entra MDM column stale](../../assets/img/banners/intune-enrollment-atlas-part-2-mdm-user-scope.webp){ .post-cover width="1200" height="630" fetchpriority=high }

"The laptop is in Entra but I can't find it in Intune." I see that question on Microsoft Q&A and r/Intune all the time, and the usual answer is: the user isn't in the MDM user scope. I wanted to see what that actually looks like from every side, so I broke it on purpose.

<!-- more -->

This is part 2 of my Windows enrollment atlas, where I break Windows enrollment in my lab tenant one cause at a time. The [series page](intune-enrollment-atlas.md) has every part, and [part 1](intune-enrollment-atlas-part-1-unlicensed-user.md) explains the lab.

In my lab, a licensed user who isn't in the MDM user scope signed in at OOBE, the device joined Entra, and that was it. The device never enrolled, and nothing showed up on screen or in Intune. The part that surprised me: Entra's MDM column for that device still said **Microsoft Intune**.

## How I tested

Same lab as part 1: one Hyper-V VM restored to a clean OOBE checkpoint, Windows 11 Enterprise 10.0.26300.9457, Entra join at OOBE, automatic enrollment, a Microsoft 365 E5 trial tenant.

What changed for this run, on the night of 23 to 24 December 2026:

- **MDM user scope:** still **Some**, one group.
- **The user:** `jv-test-enroll-x`, E5 licence assigned again, then **removed from that scope group**. So the user was licensed but outside the scope.
- **The device:** same VM as part 1. That matters later.

I signed in at OOBE at about 00:28 Finland time, went to the desktop and collected the evidence: `dsregcmd` and the enrollment event logs from the VM, plus Intune and Entra in the portal.

## What should happen when a user isn't in the MDM user scope?

The [Windows enrollment guide](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/guide) describes MDM user scope like this: with **Some** or **All**, devices are joined to Microsoft Entra ID and managed by Intune. With **None**, devices aren't joined and aren't managed.

It doesn't spell out the case in between: scope set to Some, and the user just isn't in the group. That's the case most tenants actually have, so that's what I tested.

## What the user sees

Nothing unusual. Account, password, Authenticator, privacy screens, desktop. No error and no warning about device management. If you only watch OOBE, this looks exactly like a good enrollment.

## What the device says

On the desktop I ran the collector as admin:

![dsregcmd on the VM: AzureAdJoined YES, MdmUrl empty, and nothing from the MDM side in the collector's error section](../../assets/img/media/atlas-2-01-vm-joined-no-mdmurl.webp){ width="741" height="368" loading=lazy }

- `AzureAdJoined : YES`. The Entra join worked.
- `MdmUrl :` is **empty**. Windows never got an enrollment URL.
- The collector's error section has nothing from the MDM side.

I expected the MDM log (`DeviceManagement-Enterprise-Diagnostics-Provider/Admin`) to be empty. It isn't. Event Viewer says **202 events**:

![Event Viewer in the VM: DeviceManagement-Enterprise-Diagnostics-Provider Admin log with 202 events, mostly ID 813](../../assets/img/media/atlas-2-07-mdm-log-202-events.webp){ width="774" height="526" loading=lazy }

Almost all of them are event **813**, "MDM PolicyManager: Set policy int", for a Windows Update setting called `QuickMachineRecoveryEnrolled`. Most are from before my OOBE checkpoint. The only ones after tonight's join are five 813 entries at 02:33. When I hide 813, only two events are left, and both are older than the checkpoint:

![The same log filtered to hide event 813: one 1709 from 14 December and one 844 error from 15 December](../../assets/img/media/atlas-2-08-mdm-log-without-813.webp){ width="774" height="526" loading=lazy }

So there is no enrollment in that log, just Windows setting its own policy. If you open this log on an unmanaged device and see entries, don't take that as a sign of an MDM enrollment.

The device never tried to enroll. That's the important bit: there's no failed enrollment to find, because there was no enrollment attempt.

Two more things in the logs. Windows Hello for Business didn't provision (event 360, "provisioning will not be launched"), and the AAD log has a few token broker errors (`0xCAA5001C`, `0xCAA90056`). I haven't dug into either, so I'm only noting them.

One more thing I only found because my script failed. I tried to copy the logs off the VM disk from the host, and Windows refused: access denied. The disk was encrypted:

![Settings in the VM: Privacy and security, Device encryption shows Encrypted](../../assets/img/media/atlas-2-09-device-encryption.webp){ width="606" height="478" loading=lazy }

This device has no MDM enrollment, so no Intune BitLocker policy did that. I didn't check whether the disk was already encrypted in my checkpoint or got encrypted after the sign-in, or where its recovery key went, so that's all I'll say about it.

## What Intune says

Nothing new. The Windows devices list still had only the two records from part 1, and none from tonight:

![Intune Windows devices: no new device for jv-test-enroll-x, only the older records](../../assets/img/media/atlas-2-02-intune-no-new-device.webp){ width="1106" height="222" loading=lazy }

The enrollment failures report has nothing either. I checked it for all users, and again with the **User not found or licensed** filter the page itself suggests for unlicensed users. No results both times:

![Intune enrollment failures, all users, with the Failure filter applied: no results](../../assets/img/media/atlas-2-05-enrollment-failures-none.webp){ width="1106" height="237" loading=lazy }

(That filter also came back empty for the never-licensed user from part 1, who was blocked on 22 December.)

## What Entra says, and why it fooled me

Entra had the device, joined, owner `jv-test-enroll-x`:

![Entra all devices: DESKTOP-TJGVHBT joined, owner jv-test-enroll-x, MDM Microsoft Intune](../../assets/img/media/atlas-2-03-entra-devices.webp){ width="1070" height="317" loading=lazy }

Look at the MDM column: **Microsoft Intune**. If I'd stopped here, I'd have said the device is managed. It isn't.

The device properties explain it:

![Entra device properties: same device ID as the 20 December run, registered 24 December, MDM Microsoft Intune, compliant N/A](../../assets/img/media/atlas-2-04-entra-object-reused.webp){ width="1070" height="507" loading=lazy }

- The **device ID is the same one** this VM got on 20 December, when the same user enrolled it in part 1.
- **Registered** moved to 24 December 00:28, tonight's join.
- **Activity** still says 20 December.

So tonight's join reused the old Entra object for this VM, and the MDM value from the old enrollment came along with it. Compliant shows N/A. In my lab the Entra MDM column was describing the device's past.

This is the same VM restored to the same checkpoint, which is not how real laptops live. Still, it's enough for me to stop trusting that column on its own.

## How I'd find these devices in a real tenant

The pattern is "Entra joined Windows device that Intune isn't managing". The match key is the Entra **device ID**, which Intune stores as `azureADDeviceId` on the managed device.

My lab showed that a simple "no Intune record" check isn't enough. This device still had an old Intune record with the same device ID, so it would slip through. The script below flags two things:

- **NoIntuneRecord**: an Entra joined Windows device with no Intune managed device at all.
- **RejoinedSinceSync**: there is an Intune record, but Entra registered the device again after Intune last heard from it.

That's the other way round from my [device hygiene report](device-hygiene.md), which starts from Intune's records.

The script is read-only, only GET requests. I ran it in my lab on 24 December, the morning after this test.

It flagged two devices and left the third alone:

- This VM, as **RejoinedSinceSync**: Entra registered it at 22:28 UTC on 23 December, and Intune last heard from it at 15:38 UTC on 22 December. Note that `isManaged` on the Entra object was still **True**. That's the stale MDM value again, this time in Graph.
- The licensed user's device from 15 December, as **NoIntuneRecord**. I deleted its Intune record on 22 December to clean up, and the Entra object stayed behind.
- Not flagged: the device from part 1 that's still enrolled and checking in.

![Script output in my lab: 3 Entra joined Windows devices, 2 Intune managed devices, 2 flagged, one RejoinedSinceSync with isManaged True and one NoIntuneRecord](../../assets/img/media/atlas-2-06-script-output.webp){ width="741" height="160" loading=lazy }

The yellow warning is PowerShell 7 telling me `-NoTypeInformation` isn't needed any more. It's harmless, and I left it in so the script is exactly what I ran.

```powershell
<#
.SYNOPSIS
  Read-only. Lists Microsoft Entra joined Windows devices that Intune isn't managing right now.

.DESCRIPTION
  Two checks, matched on the Entra device ID (Intune stores it as azureADDeviceId):
    NoIntuneRecord   - Entra joined Windows device with no Intune managed device at all.
    RejoinedSinceSync - an Intune record exists, but the Entra device was registered again AFTER
                        Intune last heard from it (a re-join on an old object, as seen in the lab).
  Only GET requests. Needs Device.Read.All and DeviceManagementManagedDevices.Read.All.

.EXAMPLE
  .\Find-EntraJoinedNotInIntune.ps1 -OutFolder D:\Intune_Lab\enrollment-atlas\evidence\case-2
#>
param([string]$OutFolder = ".")

$ErrorActionPreference = "Stop"
Connect-MgGraph -Scopes "Device.Read.All","DeviceManagementManagedDevices.Read.All" -NoWelcome

function Get-All($uri) {
  $items = @()
  while ($uri) {
    $r = Invoke-MgGraphRequest GET $uri
    $items += $r.value
    $uri = $r.'@odata.nextLink'
  }
  $items
}

$entra = Get-All "https://graph.microsoft.com/v1.0/devices?`$select=id,deviceId,displayName,operatingSystem,trustType,registrationDateTime,approximateLastSignInDateTime,isManaged" |
  Where-Object { $_.trustType -eq "AzureAd" -and $_.operatingSystem -like "Windows*" }

$intune = Get-All "https://graph.microsoft.com/v1.0/deviceManagement/managedDevices?`$select=id,deviceName,azureADDeviceId,lastSyncDateTime,userPrincipalName"
$byId = @{}
foreach ($m in $intune) { if ($m.azureADDeviceId) { $byId[$m.azureADDeviceId] = $m } }

$result = foreach ($d in $entra) {
  $m = $byId[$d.deviceId]
  $reason = $null
  if (-not $m) { $reason = "NoIntuneRecord" }
  elseif ($d.registrationDateTime -and $m.lastSyncDateTime -and ([datetime]$d.registrationDateTime -gt [datetime]$m.lastSyncDateTime)) { $reason = "RejoinedSinceSync" }
  if ($reason) {
    [pscustomobject]@{
      Reason              = $reason
      DisplayName         = $d.displayName
      EntraDeviceId       = $d.deviceId
      EntraRegistered     = $d.registrationDateTime
      EntraLastSignIn     = $d.approximateLastSignInDateTime
      EntraIsManaged      = $d.isManaged
      IntuneLastSync      = if ($m) { $m.lastSyncDateTime } else { $null }
      IntunePrimaryUser   = if ($m) { $m.userPrincipalName } else { $null }
    }
  }
}

$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$csv = Join-Path $OutFolder "entra-joined-not-in-intune-$stamp.csv"
$result | Export-Csv $csv -NoTypeInformation -Encoding UTF8
"Entra joined Windows devices: $(@($entra).Count). Intune managed devices: $(@($intune).Count). Flagged: $(@($result).Count)."
$result | Format-Table Reason, DisplayName, EntraRegistered, IntuneLastSync, EntraIsManaged -AutoSize
"Saved $csv"
```

For each hit, check the primary user against your MDM user scope group first. In my lab, that was the cause of the RejoinedSinceSync hit.

## What I'd check in your tenant

- **Onboarding.** If MDM user scope is Some, being in that group is part of "the user is ready". In my test nothing told the user, or me, that they weren't.
- **Don't trust one column.** Entra's MDM column said Intune for a device Intune hadn't seen tonight. Compare against Intune's own list.
- **The device side.** `dsregcmd /status` with `AzureAdJoined : YES` and an empty `MdmUrl` is the quickest confirmation on a single machine.
- **Side effects.** Windows Hello for Business didn't provision on this device in my test.

## Caveats

- The user's licence was only about 35 minutes old at sign-in, and I didn't check Intune's licensed status first. The device never asked Intune for anything, so I don't think it matters here, but you should know.
- The VM already had an old Intune record from part 1 with the same device ID. Intune didn't bring it back while I was watching, but a clean device would be a cleaner test.
- One trial tenant, one Windows build.

## What I haven't tested

Scope set to **None**, scope **All**, adding the user back to the scope group afterwards to see if the device enrolls on its own, hybrid join, Autopilot, and whether a Conditional Access policy that requires a compliant device stops these devices at sign-in. If you've watched any of those, tell me on LinkedIn.

## Questions people ask

**Why is my device in Entra but not in Intune?**
In my lab: the user who joined it wasn't in the MDM user scope. The join worked and enrollment never started.

**Does the user see an error?**
Not in my test. OOBE finished normally.

**Does it show up in the enrollment failures report?**
No. There was no enrollment attempt to fail.

**Can I trust the MDM column in Entra?**
Not on its own. In my test it said Microsoft Intune for a device that wasn't enrolled.

## Next part

[Part 3](intune-enrollment-atlas-part-3-platform-restriction.md): Intune error 80180014 at OOBE.

## Sources

- [Windows enrollment guide: MDM user scope](https://learn.microsoft.com/en-us/intune/device-enrollment/windows/guide), Microsoft Learn

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Why is my device in Entra but not in Intune?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "In my lab: the user who joined it wasn't in the MDM user scope. The join worked and enrollment never started."
      }
    },
    {
      "@type": "Question",
      "name": "Does the user see an error?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not in my test. OOBE finished normally."
      }
    },
    {
      "@type": "Question",
      "name": "Does it show up in the enrollment failures report?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. There was no enrollment attempt to fail."
      }
    },
    {
      "@type": "Question",
      "name": "Can I trust the MDM column in Entra?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not on its own. In my test it said Microsoft Intune for a device that wasn't enrolled."
      }
    }
  ]
}
</script>

---

*Tested in a personal lab tenant on the night of 23 to 24 December 2026, with a Microsoft 365 E5 trial, test accounts made for this series and one Hyper-V VM. The script ran in that lab on 24 December, exactly as shown. Screenshots are from those sessions, with device and object IDs half blurred, the tenant domain hidden and other devices in the Entra list blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or any other company named here. Microsoft, Microsoft Intune, Microsoft Entra, Microsoft Graph, Microsoft 365, Microsoft Authenticator, Microsoft Learn, Microsoft Q&A, BitLocker, Windows, Windows 11, Windows Autopilot, Windows Hello for Business, Hyper-V and PowerShell are trademarks of the Microsoft group of companies. Reddit is a trademark of Reddit, Inc.*
