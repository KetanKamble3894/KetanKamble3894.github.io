---
title: "Intune delete, BitLocker and Autopilot: what Entra kept"
title_suffix: false
description: "I deleted the same BitLocker VM from Intune twice, plain and then with Autopilot. BitLocker suspended both times. Only the plain one was soft-deleted in Entra."
date:
  created: 2026-12-15
  updated: 2026-12-23
slug: intune-delete-bitlocker-entra-soft-delete
tested: lab
draft: false
comments: true
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7539336788356587520/"
categories:
  - Behind the portal
  - Intune
tags:
  - BitLocker
  - Microsoft Entra
  - Intune
  - Windows Autopilot
---

# In my lab, an Intune delete suspended BitLocker both times. Entra only soft-deleted the device when it wasn't Autopilot.

![Lab test: deleting a BitLocker protected, Entra joined device from Intune suspended BitLocker both times, only the non-Autopilot run was soft-deleted in Entra, and the Autopilot run was still suspended after a restart](../../assets/img/banners/intune-delete-bitlocker-entra-soft-delete.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Every helpdesk has the story. Someone deletes the wrong laptop from Intune, the user turns up at a BitLocker recovery screen, and the device is gone from Entra too, so nobody can find the key. I wanted to know what happens now that Entra has device soft delete in preview, so I did it on purpose in my lab and watched both sides, the portal and the disk.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/intune-delete-bitlocker-entra-soft-delete.html" title="Animation: the same VM deleted from Intune twice. Run 1, not Autopilot: BitLocker suspended 6 seconds after the delete and the Entra device was soft-deleted, with 0 keys in the Graph keys list. Run 2, Autopilot: BitLocker suspended 2 minutes 37 seconds after the delete, and the Entra device stayed active with all 3 keys listed." loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

I did it twice on the same VM. Both times the delete suspended BitLocker and the VM dropped its Entra join. The first time, as a plain Entra joined device, Entra soft-deleted it in the same second and its keys disappeared from the Graph keys list until I restored it. The second time I'd deployed the VM with Autopilot, and Entra left the object alone, with every key still listed.

Microsoft's [Suspend-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/suspend-bitlocker) page says suspension makes the key that decrypts the data available to everyone in the clear. Rudy Ooms tested what that means back in 2022, in [Bitlocker Suspended | Intune Object Deleted | Data accessible](https://call4cloud.nl/2022/04/bitlocker-suspended-deleted-intune-object/). Moved to another device, his disk still asked for the recovery key, but when he booted the same machine from Windows install media, he could open the drive from the recovery command prompt. On my Autopilot run, a restart didn't resume protection, and the sign-in screen only offered the local account, so the user couldn't sign in with their work account.

## How I tested

- **Device:** a Hyper-V VM with a virtual TPM, running Windows 11 Enterprise, in my personal lab tenant.
- **Run 1:** Microsoft Entra joined during OOBE and enrolled automatically. It wasn't in Windows Autopilot.
- **Run 2:** the same VM, registered in Windows Autopilot and redeployed.
- **BitLocker:** a settings catalog policy that requires encryption and an Entra backup of the recovery key before BitLocker turns on.

I timed each delete from the Intune audit log. The audit log and my Graph script show UTC, and the VM and the Entra portal show local time, two hours ahead.

Going in, this is what I'd read:

- Soft delete keeps BitLocker keys for 30 days and you can restore them. That's the [device soft delete doc](https://learn.microsoft.com/en-us/entra/identity/devices/concept-soft-delete-devices).
- Deleting a device removes its BitLocker keys and can't be undone. Microsoft's [Manage device identities](https://learn.microsoft.com/en-us/entra/identity/devices/manage-device-identities) page says that.
- Deleting the Intune object removes the key protectors and suspends BitLocker. That's the [Intune Delete action doc](https://learn.microsoft.com/en-us/intune/device-management/actions/delete?pivots=windows).
- An Entra joined device stays in Entra when you delete it from Intune. That's the usual forum answer.

## Side trip: the policy showed Succeeded but protection was off

This isn't the test, but it cost me an hour, so you get it for free.

![manage-bde -status before the fix: 100% encrypted, Protection Off, no key protectors](../../assets/img/media/bitlocker-delete-00-protection-off.webp){ width="593" height="317" loading=lazy }

The policy showed Succeeded, but the drive was encrypted with Protection Off and no key protectors. Adding a TPM protector by hand failed with `0x80310030`, bootable media detected. The Windows install ISO was still in the VM's DVD drive, so I ejected it on the host:

```powershell
Get-VMDvdDrive -VMName "LAB-W11-01" | Set-VMDvdDrive -Path $null
```

After one restart, protection came on without me running anything. If your lab VMs show encrypted but unprotected, check the DVD drive before you blame the policy.

I also made a mistake of my own. `Add-BitLockerKeyProtector -RecoveryPasswordProtector` prints the new recovery password as a warning, and `| Out-Null` doesn't hide warnings, so mine ended up on screen. I removed that protector and made a new one with `-WarningAction SilentlyContinue`. That old protector comes back later in the story.

## Run 1: a plain Entra joined device

### Before the delete

With protection on, Intune showed two recovery keys for the device: the one I'd exposed and the new one.

![Intune BitLocker recovery keys for the VM before the delete: two keys for the operating system drive](../../assets/img/media/bitlocker-delete-01-keys-before.webp){ width="1872" height="585" loading=lazy }

### The delete

In Intune I opened the device, went to the **...** menu and picked **Delete**. Retire and Wipe sit separately, under **Remove data**. Microsoft's Intune doc says that on Windows, Delete always triggers a Retire command anyway.

![Intune device page with the Delete option in the more menu, separate from Remove data](../../assets/img/media/bitlocker-delete-02-intune-delete.webp){ width="1755" height="621" loading=lazy }

The VM's event log has this:

![BitLocker Management event log: event 773 BitLocker was suspended at 8:48:55 PM, after the enable events at 8:38 and 8:39 PM](../../assets/img/media/bitlocker-delete-03-event-log.webp){ width="1100" height="552" loading=lazy }

Event 773, "BitLocker was suspended for volume C:", came six seconds after the delete in the Intune audit log.

On the disk:

![manage-bde after the delete: Protection Off, with the TPM and Numerical Password protectors still listed](../../assets/img/media/bitlocker-delete-04-manage-bde-after.webp){ width="621" height="483" loading=lazy }

Protection is off, and both protectors are still listed. The Intune doc says the sync removes key protectors, to prevent unrecoverable encryption "when the Entra object is deleted". So Microsoft's wording and what was on my disk don't match: the protectors weren't removed, protection was only suspended.

And the device had left Entra:

![dsregcmd /status after the delete: AzureAdJoined NO, WorkplaceJoined NO, AzureAdPrt NO](../../assets/img/media/bitlocker-delete-05-dsregcmd.webp){ width="625" height="445" loading=lazy }

`AzureAdJoined : NO`, and no PRT.

### Where the device went in Entra

The Entra joined object was gone from **All devices**. One old Entra registered record with the same name was left, and that's how people end up deleting the wrong one.

It was in **Deleted devices (Preview)**, with a permanent deletion date 30 days later. A second record with the same name, left over from an earlier enrollment attempt, is in the same list and isn't part of this test.

![Entra Deleted devices (Preview): two Microsoft Entra joined records named DESKTOP-TJGVHBT, deleted at 8:48 PM and 6:26 PM, each with a permanent deletion date 30 days later](../../assets/img/media/bitlocker-delete-06-entra-soft-deleted.webp){ width="1902" height="566" loading=lazy }

My Graph script's `deletedDateTime` matched the BitLocker suspend event to the second. And while the device sat in soft delete, the BitLocker recovery keys endpoint returned zero keys:

![Graph snapshot while the device was soft-deleted: 0 recovery keys, three active Entra registered devices, and two soft-deleted Entra joined records with the same name, deleted at 18:48:55 and 16:26:23 UTC](../../assets/img/media/bitlocker-delete-07-graph-soft-deleted.webp){ width="749" height="293" loading=lazy }

The Entra doc says recovery keys "remain accessible to administrators" while the device is soft-deleted. The Graph keys list didn't show them, and I didn't try the portal's BitLocker keys search in that window. If you don't know about the Deleted devices blade, you'd think the keys were gone.

### The restore

I ticked the newer entry and clicked **Restore devices**. The Entra doc still says there's no portal experience during the preview and that you restore with Graph or PowerShell. My tenant had the blade and the button anyway. If your tenant doesn't show the blade yet, Daniel Bradley's [walkthrough of restoring deleted devices](https://ourcloudnetwork.com/how-to-restore-devices-deleted-in-microsoft-entra/) also covers the Graph PowerShell way.

By my next Graph snapshot, both keys were back with their original backup times, so Entra had kept them.

![Entra BitLocker keys for the restored device: the same two key IDs with their original backup times](../../assets/img/media/bitlocker-delete-08-keys-restored.webp){ width="1901" height="407" loading=lazy }

It kept its Object ID, Device ID and original registration time, and it was back in the device group my BitLocker policy was assigned to. MDM showed None and Compliant showed N/A.

![Restored device properties: Microsoft Entra joined, MDM None, Compliant N/A, original registration time](../../assets/img/media/bitlocker-delete-09-restored-device.webp){ width="942" height="717" loading=lazy }

### The VM didn't come back

Then I looked at the VM again:

![manage-bde and dsregcmd after the restore: still Protection Off, still AzureAdJoined NO](../../assets/img/media/bitlocker-delete-10-vm-after-restore.webp){ width="561" height="340" loading=lazy }

BitLocker was still suspended and the VM still wasn't joined, so the restore had fixed Entra and nothing else. I didn't restart this VM after the delete, so the restart check is only in run 2.

<div class="mermaid-live" markdown="0">
--8<-- "assets/diagrams/intune-delete-bitlocker-entra-soft-delete.svg"
</div>

## Run 2: the same VM, deployed with Autopilot

For the second run I registered the VM in Windows Autopilot, reset it to OOBE and deployed it with a user-driven profile as the same test user. The same policy turned BitLocker back on.

Autopilot reused the Entra object from run 1, the one I'd soft-deleted and restored, so it kept that object ID and device ID. That's why Intune showed three keys before the delete, the two from run 1 and a new one from this deployment. The keys page also had a banner I hadn't seen on run 1, saying "Devices deployed with Windows Autopilot cannot be deleted in the Microsoft Entra admin center."

![Intune BitLocker recovery keys for the Autopilot deployed VM before the delete: three keys, with the banner saying devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center](../../assets/img/media/bitlocker-delete-ap-03-keys-before.webp){ width="1901" height="616" loading=lazy }

### The delete

Same click path, **...** then **Delete**. The audit log entry shows the managed device's AzureADDeviceId property going to null:

![Intune audit log: Delete ManagedDevice at 21:49:40 GMT, with the modified property AzureADDeviceId changed to null](../../assets/img/media/bitlocker-delete-ap-07-audit-log.webp){ width="1857" height="907" loading=lazy }

This time I had a script polling the VM and Graph roughly every 20 seconds. For more than two minutes nothing changed. Protection stayed on, the VM stayed joined, and Entra showed the object active with three keys. Ignore the script's "DELETE clicked" line in the screenshot. That was a queued Enter key.

![Watch log from the polling script: Protection On and AzureAdJoined YES through 23:51:59, AzureAdJoined NO at 23:52:17, Protection Off from 23:52:35, while Entra stays active with 3 keys listed](../../assets/img/media/bitlocker-delete-ap-08-watch-log.webp){ width="1372" height="544" loading=lazy }

2 minutes 37 seconds after the delete, Windows logged event 773, BitLocker suspended, and on the same poll the VM was no longer joined. A second later it logged event 898, a failed attempt to back up the recovery information to a Microsoft account, and event 4103, both with "The specified account does not exist." I don't know why it tried a Microsoft account here.

![BitLocker Management event log on the Autopilot run: 773 suspended at 11:52:17 PM, then 898 and 4103 at 11:52:18 PM with the error The specified account does not exist](../../assets/img/media/bitlocker-delete-ap-06-event-log.webp){ width="837" height="437" loading=lazy }

From the next poll on, protection was off with the TPM and recovery password protectors on the disk, as in run 1. `dsregcmd` agreed about the join:

![dsregcmd after the watch on the Autopilot run: AzureAdJoined NO](../../assets/img/media/bitlocker-delete-ap-09-dsregcmd.webp){ width="502" height="97" loading=lazy }

### After a restart

Then I restarted the VM. There was no recovery prompt, and it booted straight to the sign-in screen, which only offered the local admin account. There was no tile for the test user and no Other user option. I'd guess that's because the device was no longer Entra joined.

![Sign-in screen after restarting the Autopilot VM, showing the local labadmin account](../../assets/img/media/bitlocker-delete-ap-13-restart-sign-in.webp){ width="1152" height="616" loading=lazy }

Signed in locally, manage-bde still showed Protection Off with both protectors, and dsregcmd still showed AzureAdJoined NO.

![After the restart: manage-bde shows Protection Off with the TPM and Numerical Password protectors, and dsregcmd shows AzureAdJoined NO](../../assets/img/media/bitlocker-delete-ap-14-restart-still-suspended.webp){ width="1101" height="715" loading=lazy }

### What Entra showed after run 2

The Entra object stayed active for the whole watch and was still Entra joined shortly after midnight, in both of its device groups. MDM showed None and Compliant N/A here too, with no soft delete involved. The Entra doc says soft delete keeps the MDM application ID, so I'd guess the Intune Delete is what clears it.

I don't know why this object stayed when run 1's didn't, and I haven't tested a cause. The banner on the keys page says Autopilot devices can't be deleted in the Entra admin center, and Microsoft's [stale device guidance](https://learn.microsoft.com/en-us/entra/identity/devices/manage-stale-devices) says Autopilot devices should be cleaned up in their own admin portal. Neither says what an Intune delete does to the Entra object.

![Entra device properties shortly after midnight: still Microsoft Entra joined, MDM None, Compliant N/A, original registration time, in two device groups](../../assets/img/media/bitlocker-delete-ap-10-entra-device.webp){ width="1107" height="746" loading=lazy }

All three keys were listed:

![Entra BitLocker keys after the Autopilot run delete: all three keys still listed, backed up at 8:34:34 PM, 8:39:51 PM and 11:33:33 PM](../../assets/img/media/bitlocker-delete-ap-11-entra-keys.webp){ width="1901" height="392" loading=lazy }

And **Deleted devices (Preview)** had nothing new, only the leftover record from the earlier enrollment attempt:

![Entra Deleted devices (Preview) after the Autopilot run: one device found, the older record deleted at 6:26 PM, and no new entry](../../assets/img/media/bitlocker-delete-ap-12-deleted-devices.webp){ width="1902" height="451" loading=lazy }

## The two runs side by side

| | Run 1, not Autopilot | Run 2, Autopilot |
|---|---|---|
| BitLocker suspended after the Intune delete | Yes, after 6 seconds | Yes, after 2 minutes 37 seconds |
| Protectors still listed by manage-bde | Yes, TPM and recovery password | Yes, TPM and recovery password |
| Join on the VM (dsregcmd) | AzureAdJoined NO | AzureAdJoined NO |
| Entra device object | Soft-deleted in the same second as the suspend | Stayed active |
| Keys in the normal list after the delete | 0, until I restored the device | All 3 still listed |
| Extra events after the delete | None | 898 and 4103, a failed backup to a Microsoft account (cause unknown) |
| After a restart | Not tested | Still suspended, no recovery prompt, only the local account offered at sign-in |

That's one run each, so I wouldn't read anything into the difference in timing.

## What held up

| What I'd read | What I saw in my lab |
|---|---|
| Soft delete keeps the keys, and a restore brings them back | Yes on run 1. Same key IDs, original backup times, and I restored from the portal instead of Graph. |
| Deleting a device removes its keys for good | Not when the delete came from Intune: the keys came back with the restore inside the 30 days. I didn't test deleting from Entra or permanent delete. |
| Deleting from Intune removes the protectors and suspends BitLocker | Suspended on both runs. manage-bde listed both protectors each time. |
| An Entra joined device stays in Entra after an Intune delete | Not on run 1, which was soft-deleted. Yes on run 2, the Autopilot device. |

The key I'd removed from the drive during the side trip was in Entra before the delete, after the restore and through run 2. In my lab, removing a protector on the device didn't remove its key from Entra, and a redeployment onto the same object kept the old keys too. That's usually what you want, but don't read the key count as "keys on the disk right now".

## When this matters

- **A device deleted by mistake.** Until someone resumes BitLocker on the device, the drive's key sits in the clear. The command that turns protection back on is [Resume-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/resume-bitlocker), though I haven't run it after an Intune delete. Rudy's post includes a scheduled task that resumes BitLocker when it finds the drive fully encrypted with protection off, if you want a safety net. I haven't run that in my lab either.
- **The helpdesk deletes the wrong record.** For a device that isn't in Autopilot, check **Deleted devices (Preview)** before you tell anyone the key is lost. The soft delete doc says only Cloud Device Administrators, Intune Administrators and Global Administrators can restore the device.
- **Stale device cleanup scripts.** Going by the Delete doc, a cleanup script's Intune delete still sends a Retire, so a device that's still alive could end up suspended like my VM when it next checks in. I only tested devices that were online. Microsoft's [stale device guidance](https://learn.microsoft.com/en-us/entra/identity/devices/manage-stale-devices) says to retire a device in Intune before you disable or delete it in Entra, and to make sure its BitLocker recovery keys are backed up or no longer needed first. My [device hygiene report](device-hygiene.md) is read-only for this reason.
- **Offboarding and repurposing.** If you mean to wipe a device, use Wipe. If you gate Delete behind [Multi Admin Approval](maa-wipe-retire-governance.md), it's in the same group as Wipe and Retire.
- **A deleted device that ends up at a recovery screen anyway.** For a plain Entra joined device, you have up to 30 days to restore the Entra object and read the key. After that, the Entra doc says the keys are permanently lost with the device.

## What I haven't tested

I haven't tested re-enrolling either device and resuming BitLocker afterwards, or whether the Autopilot device can be re-enrolled without touching Entra. I also haven't tested removing the Autopilot registration before the Intune delete, hybrid joined devices, deleting from Entra instead of Intune, Retire on its own or permanent delete. If you've tested any of those, tell me on LinkedIn.

## The read-only script I used

This is the snapshot script I ran before and after each step of run 1. It only reads key metadata, active devices and soft-deleted devices, and it saves a JSON copy so you can compare steps. I ran it in my lab with my tenant hardcoded. The version below takes the tenant as a parameter instead, and I've only run that change against mocked Graph responses.

It needs the [Microsoft Graph PowerShell SDK](https://learn.microsoft.com/en-us/powershell/microsoftgraph/installation) and asks for `BitlockerKey.ReadBasic.All` and `Device.Read.All`. `BitlockerKey.ReadBasic.All` can't read key values. The signed-in account also needs to own the devices or hold a role that Graph accepts for this call, such as Cloud Device Administrator or Helpdesk Administrator. The soft-deleted devices query uses the beta `directory/deletedItems` endpoint, which is what the Entra doc points to. Save it as `Get-BitLockerDeleteState.ps1`.

```powershell
# Read-only. Lists BitLocker recovery key metadata (never the key itself),
# active Entra devices and soft-deleted devices, and saves a JSON copy.
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $TenantId,
    [Parameter(Mandatory)] [string] $Step,
    [string] $EvidenceDir = ".\evidence"
)
$ErrorActionPreference = "Stop"
Connect-MgGraph -TenantId $TenantId -NoWelcome -Scopes "BitlockerKey.ReadBasic.All","Device.Read.All"

function Get-All([string]$Uri) {
    $out = @(); $next = $Uri
    while ($next) { $r = Invoke-MgGraphRequest GET $next; $out += $r.value; $next = $r.'@odata.nextLink' }
    $out
}

$keys    = @(Get-All "https://graph.microsoft.com/v1.0/informationProtection/bitlocker/recoveryKeys?`$select=id,deviceId,createdDateTime,volumeType")
$devices = @(Get-All "https://graph.microsoft.com/v1.0/devices?`$select=id,deviceId,displayName,trustType,operatingSystem,isCompliant,approximateLastSignInDateTime")
$deleted = @()
try { $deleted = @(Get-All "https://graph.microsoft.com/beta/directory/deletedItems/microsoft.graph.device?`$select=id,deviceId,displayName,deletedDateTime,trustType") }
catch { Write-Warning "Soft-deleted devices query failed: $($_.ErrorDetails.Message)" }

Write-Host "`n== Recovery keys (metadata only) : $($keys.Count)" -ForegroundColor Cyan
$keys | ForEach-Object {
    $d = $devices | Where-Object deviceId -eq $_.deviceId
    $s = $deleted | Where-Object deviceId -eq $_.deviceId
    [pscustomobject]@{
        KeyIdStart  = $_.id.Substring(0,8)
        DeviceName  = if ($d) { $d.displayName } elseif ($s) { "$($s.displayName) (SOFT-DELETED)" } else { "(no device object found)" }
        DeviceState = if ($d) { "active" } elseif ($s) { "soft-deleted" } else { "none" }
        VolumeType  = $_.volumeType
        Created     = $_.createdDateTime
    }
} | Format-Table -AutoSize

Write-Host "== Active devices : $($devices.Count)" -ForegroundColor Cyan
$devices | Select-Object displayName, trustType, operatingSystem, isCompliant, approximateLastSignInDateTime | Format-Table -AutoSize

Write-Host "== Soft-deleted devices : $($deleted.Count)" -ForegroundColor Cyan
$deleted | Select-Object displayName, trustType, deletedDateTime, id | Format-Table -AutoSize

New-Item -ItemType Directory -Force $EvidenceDir | Out-Null
$file = Join-Path $EvidenceDir ("{0}_{1}.json" -f (Get-Date -Format "yyyyMMdd-HHmmss"), $Step)
[pscustomobject]@{ step = $Step; takenUtc = (Get-Date).ToUniversalTime().ToString("o")
                   keys = $keys; devices = $devices; softDeleted = $deleted } |
    ConvertTo-Json -Depth 6 | Set-Content $file -Encoding utf8
Write-Host "Saved $file" -ForegroundColor Green
```

Run it as `.\Get-BitLockerDeleteState.ps1 -TenantId "<your tenant ID>" -Step 1-baseline`, then again after each change. The JSON files hold real object IDs from your tenant, so keep them out of tickets and screenshots.

## Questions people ask

**Does deleting an Autopilot device from Intune delete it from Microsoft Entra?**
It didn't in my test. After the Intune delete, the Autopilot deployed device stayed active in Entra with all three of its BitLocker keys listed, and nothing new appeared in Deleted devices (Preview). I don't know why, and I haven't tested a cause. Its keys page in Intune says devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center. That banner is about the Entra admin center and doesn't say what an Intune delete does.

**Does an Intune delete suspend BitLocker on a Windows device?**
It did on both of my runs, once on a plain Entra joined device and once on an Autopilot device. Event 773 logged the suspend, and the TPM and recovery password protectors stayed on the disk. Microsoft's Intune Delete doc says the action suspends BitLocker on the OS volume of an Entra joined device.

**Does a restart resume BitLocker after an Intune delete?**
Not in my test. I restarted the Autopilot VM after the delete: there was no recovery prompt, BitLocker was still suspended with both protectors on the disk, and the sign-in screen only offered the local account. I didn't restart the non-Autopilot VM.

**Can I see the BitLocker key of a soft-deleted device in Microsoft Entra?**
In my test, the Graph BitLocker recovery keys list returned zero keys while the device was soft-deleted. Microsoft's soft delete doc says the keys remain accessible to administrators, so the empty list may just be how Graph treats soft-deleted devices. It doesn't prove the keys were out of reach. I didn't try the portal's key search while it was soft-deleted. Restoring the device brought its two keys back with their original backup times.

**How long does Microsoft Entra keep a soft-deleted device?**
Up to 30 days. Microsoft's soft delete doc says that after that the device is permanently deleted, and its BitLocker recovery keys and LAPS passwords are lost and can't be recovered. In my lab, Deleted devices (Preview) showed a permanent deletion date exactly 30 days after the delete.

**Does restoring a soft-deleted Entra device fix the laptop?**
Not in my test. The VM stayed unjoined and BitLocker stayed suspended. The restore brought back the Entra object and its BitLocker keys, but nothing on the device itself.

## More in this series

- [The devices no one owns anymore](device-hygiene.md)
- [Governing Intune device wipes with Multi Admin Approval](maa-wipe-retire-governance.md)
- [Graph 412 Precondition Failed: Intune MAA](multi-admin-approval-graph-api.md)
- [Can an unlicensed user enroll in Intune? Enrollment atlas, part 1](intune-enrollment-atlas-part-1-unlicensed-user.md), tested on the same VM

## Sources

- [Device soft delete in Microsoft Entra ID (preview)](https://learn.microsoft.com/en-us/entra/identity/devices/concept-soft-delete-devices), Microsoft Entra ID
- [Device action: Delete](https://learn.microsoft.com/en-us/intune/device-management/actions/delete?pivots=windows), Microsoft Intune
- [Manage device identities using the Microsoft Entra admin center](https://learn.microsoft.com/en-us/entra/identity/devices/manage-device-identities), Microsoft Entra ID
- [How to manage stale devices in Microsoft Entra ID](https://learn.microsoft.com/en-us/entra/identity/devices/manage-stale-devices), Microsoft Entra ID
- [Suspend-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/suspend-bitlocker), BitLocker PowerShell module
- [Resume-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/resume-bitlocker), BitLocker PowerShell module
- [List recoveryKeys](https://learn.microsoft.com/en-us/graph/api/bitlocker-list-recoverykeys?view=graph-rest-1.0), Microsoft Graph
- [Bitlocker Suspended | Intune Object Deleted | Data accessible](https://call4cloud.nl/2022/04/bitlocker-suspended-deleted-intune-object/), Rudy Ooms, call4cloud.nl, April 2022
- [How to restore devices deleted in Microsoft Entra](https://ourcloudnetwork.com/how-to-restore-devices-deleted-in-microsoft-entra/), Daniel Bradley, ourcloudnetwork.com

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Does deleting an Autopilot device from Intune delete it from Microsoft Entra?", "acceptedAnswer": {"@type": "Answer", "text": "It didn't in my test. After the Intune delete, the Autopilot deployed device stayed active in Entra with all three of its BitLocker keys listed, and nothing new appeared in Deleted devices (Preview). I don't know why, and I haven't tested a cause. Its keys page in Intune says devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center. That banner is about the Entra admin center and doesn't say what an Intune delete does."}},
    {"@type": "Question", "name": "Does an Intune delete suspend BitLocker on a Windows device?", "acceptedAnswer": {"@type": "Answer", "text": "It did on both of my runs, once on a plain Entra joined device and once on an Autopilot device. Event 773 logged the suspend, and the TPM and recovery password protectors stayed on the disk. Microsoft's Intune Delete doc says the action suspends BitLocker on the OS volume of an Entra joined device."}},
    {"@type": "Question", "name": "Does a restart resume BitLocker after an Intune delete?", "acceptedAnswer": {"@type": "Answer", "text": "Not in my test. I restarted the Autopilot VM after the delete: there was no recovery prompt, BitLocker was still suspended with both protectors on the disk, and the sign-in screen only offered the local account. I didn't restart the non-Autopilot VM."}},
    {"@type": "Question", "name": "Can I see the BitLocker key of a soft-deleted device in Microsoft Entra?", "acceptedAnswer": {"@type": "Answer", "text": "In my test, the Graph BitLocker recovery keys list returned zero keys while the device was soft-deleted. Microsoft's soft delete doc says the keys remain accessible to administrators, so the empty list may just be how Graph treats soft-deleted devices. It doesn't prove the keys were out of reach. I didn't try the portal's key search while it was soft-deleted. Restoring the device brought its two keys back with their original backup times."}},
    {"@type": "Question", "name": "How long does Microsoft Entra keep a soft-deleted device?", "acceptedAnswer": {"@type": "Answer", "text": "Up to 30 days. Microsoft's soft delete doc says that after that the device is permanently deleted, and its BitLocker recovery keys and LAPS passwords are lost and can't be recovered. In my lab, Deleted devices (Preview) showed a permanent deletion date exactly 30 days after the delete."}},
    {"@type": "Question", "name": "Does restoring a soft-deleted Entra device fix the laptop?", "acceptedAnswer": {"@type": "Answer", "text": "Not in my test. The VM stayed unjoined and BitLocker stayed suspended. The restore brought back the Entra object and its BitLocker keys, but nothing on the device itself."}}
  ]
}
</script>

---

*Tested in a personal lab tenant on 14 and 15 December 2026, two runs on the same VM. Screenshots are from those sessions, with key IDs, object IDs and the serial number half blurred and the tenant domain hidden. No recovery key value is shown. The script has run in my lab with my tenant hardcoded; the parameterized version above has only run against mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or any other company named here. Microsoft, Microsoft Entra, Microsoft Entra ID, Microsoft Intune, Microsoft Graph, Microsoft 365, BitLocker, Windows, Windows 11, Windows Autopilot, Hyper-V and PowerShell are trademarks of the Microsoft group of companies. LinkedIn is a trademark of LinkedIn Corporation. Other names belong to their owners.*
