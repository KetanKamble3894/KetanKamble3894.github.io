---
title: "Intune delete, BitLocker and Autopilot: what Entra kept"
title_suffix: false
description: "I deleted the same BitLocker VM from Intune twice, plain and then with Autopilot. BitLocker suspended both times. Only the plain one was soft-deleted in Entra."
date:
  created: 2026-12-15
slug: intune-delete-bitlocker-entra-soft-delete
tested: lab
draft: false
comments: true
categories:
  - Behind the portal
  - Intune
tags:
  - BitLocker
  - Microsoft Entra
  - Intune
  - Windows Autopilot
---

# An Intune delete suspended BitLocker both times. Entra only hid the key when the device wasn't Autopilot.

![Lab test: deleting a BitLocker protected, Entra joined device from Intune suspended BitLocker both times, only the non-Autopilot run was soft-deleted in Entra, and the Autopilot run was still suspended after a restart](../../assets/img/banners/intune-delete-bitlocker-entra-soft-delete.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Every helpdesk has the story. Someone deletes the wrong laptop from Intune, the user turns up at a BitLocker recovery screen, and the device is gone from Entra too, so nobody can find the key. I wanted to know what really happens now that Entra has device soft delete in preview, so I did it on purpose in my lab and watched both sides, the portal and the disk.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/intune-delete-bitlocker-entra-soft-delete.html" title="Animation: the same VM deleted from Intune twice. Run 1, not Autopilot: BitLocker suspended 6 seconds after the delete and the Entra device was soft-deleted with its keys hidden. Run 2, Autopilot: BitLocker suspended 2 minutes 37 seconds after the delete, and the Entra device stayed active with all 3 keys listed." loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

I did it twice on the same VM. Both times the delete suspended BitLocker and the VM dropped its Entra join. The first time, as a plain Entra joined device, Entra soft-deleted it in the same second and its keys disappeared from the list until I restored it. The second time I'd deployed the VM with Autopilot, and Entra left the object alone, with every key still listed.

Microsoft's [Suspend-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/suspend-bitlocker) page says suspension makes the key that decrypts the data available to everyone in the clear, so someone who pulls the disk wouldn't need the recovery key while it stays suspended. On the Autopilot run, a restart didn't resume protection, and the sign-in screen only offered the local account, so the user couldn't sign in with their work account.

## How I tested

- **When:** Monday 14 December 2026, evening, Finland time (UTC+2). Times below are local unless I say UTC or GMT.
- **Tenant:** a personal lab tenant with Microsoft 365 E5 trial licences.
- **Device:** a Hyper-V Gen 2 VM with a virtual TPM, Windows 11 Enterprise 10.0.26300.9457.
- **Run 1:** Microsoft Entra joined during OOBE with a test user and enrolled through automatic enrollment. The Windows Autopilot devices list was empty, so this one wasn't an Autopilot device.
- **Run 2:** the same VM, registered in Windows Autopilot and redeployed through OOBE and the Enrollment Status Page.
- **BitLocker:** a settings catalog policy that requires device encryption and requires the recovery key to be backed up to Entra before BitLocker turns on.
- **Evidence:** the Intune audit log for the delete times, manage-bde, dsregcmd, the BitLocker Management event log in the VM, a read-only Graph script that lists key metadata and soft-deleted devices, and portal screenshots. No key value appears anywhere below. Key IDs, object IDs and the serial number are half blurred.

Before I started, I wrote down what I'd read, so I had something concrete to check:

- Soft delete keeps BitLocker keys for 30 days and you can restore them. That's the [device soft delete doc](https://learn.microsoft.com/en-us/entra/identity/devices/concept-soft-delete-devices).
- Deleting a device removes its BitLocker keys and can't be undone. Microsoft's [Manage device identities](https://learn.microsoft.com/en-us/entra/identity/devices/manage-device-identities) page says that.
- Deleting the Intune object removes the key protectors and suspends BitLocker. That's the [Intune Delete action doc](https://learn.microsoft.com/en-us/intune/device-management/actions/delete?pivots=windows).
- An Entra joined device stays in Entra when you delete it from Intune. That's the usual forum answer.

## Side trip: the policy showed Succeeded but protection was off

This isn't the test, but it cost me an hour, so you get it for free.

![manage-bde -status before the fix: 100% encrypted, Protection Off, no key protectors](../../assets/img/media/bitlocker-delete-00-protection-off.webp){ width="593" height="317" loading=lazy }

The BitLocker policy showed Succeeded for the device. `manage-bde -status` showed the drive 100% encrypted, Protection Off, no key protectors. When I added a TPM protector by hand, Windows refused with `0x80310030`: it had detected bootable media. The Windows install ISO was still attached to the VM's DVD drive.

I ejected it on the host:

```powershell
Get-VMDvdDrive -VMName "LAB-W11-01" | Set-VMDvdDrive -Path $null
```

After one restart, the event log shows Windows finishing the job between 20:38:39 and 20:38:41, without me running anything: key backed up to Entra (event 845), TPM protector created (775), key sealed to the TPM with PCR 7 and 11 (892), protection resumed (774). The same log has event 4103, automatic device encryption failing, so my best guess is that the policy did it rather than automatic encryption. If your lab VMs show encrypted but unprotected, check the DVD drive before you blame the policy, because Succeeded only told me the settings had arrived.

I also made a mistake of my own. `Add-BitLockerKeyProtector -RecoveryPasswordProtector` prints the new recovery password as a warning, and `| Out-Null` doesn't hide warnings. Mine ended up on screen. I removed that protector and created a new one with `-WarningAction SilentlyContinue`. That old protector comes back later in the story.

## Run 1: a plain Entra joined device

### Before the delete

With protection on, Intune showed two recovery keys for the device: the one I'd exposed and the new one. I took a Hyper-V checkpoint here so I could get back to this state.

![Intune BitLocker recovery keys for the VM before the delete: two keys for the operating system drive](../../assets/img/media/bitlocker-delete-01-keys-before.webp){ width="1872" height="585" loading=lazy }

### The delete

In Intune I opened the device, went to the **...** menu and picked **Delete**. Retire and Wipe sit separately, under **Remove data**. Microsoft's Intune doc says that on Windows, Delete always triggers a Retire command anyway.

![Intune device page with the Delete option in the more menu, separate from Remove data](../../assets/img/media/bitlocker-delete-02-intune-delete.webp){ width="1755" height="621" loading=lazy }

The Intune audit log has the delete at 18:48:49 GMT, which is 20:48:49 here. The VM's event log has this:

![BitLocker Management event log: event 773 BitLocker was suspended at 8:48:55 PM, after the enable events at 8:38 and 8:39 PM](../../assets/img/media/bitlocker-delete-03-event-log.webp){ width="1100" height="552" loading=lazy }

Event 773, "BitLocker was suspended for volume C:", at 20:48:55, six seconds after the delete.

On the disk:

![manage-bde after the delete: Protection Off, with the TPM and Numerical Password protectors still listed](../../assets/img/media/bitlocker-delete-04-manage-bde-after.webp){ width="621" height="483" loading=lazy }

Protection is off, and both protectors are listed. The Intune doc says the sync removes key protectors, and gives its reason as preventing unrecoverable encryption "when the Entra object is deleted". In my VM it suspended BitLocker and left the protectors in place.

And the device had left Entra:

![dsregcmd /status after the delete: AzureAdJoined NO, WorkplaceJoined NO, AzureAdPrt NO](../../assets/img/media/bitlocker-delete-05-dsregcmd.webp){ width="625" height="445" loading=lazy }

`AzureAdJoined : NO`, and no PRT. `whoami` still showed the Entra user, which I put down to the cached sign-in.

### Where the device went in Entra

The Entra joined object was gone from **All devices**. One old Entra registered record with the same name was left, and that's how people end up deleting the wrong one.

It was in **Deleted devices (Preview)**, deleted at 20:48, with a permanent deletion date 30 days later. A second Entra joined record with the same name sat in the same list, soft-deleted at 18:26. That one was left over from an earlier enrollment attempt that afternoon and isn't part of this test.

![Entra Deleted devices (Preview): two Microsoft Entra joined records named DESKTOP-TJGVHBT, deleted at 8:48 PM and 6:26 PM, each with a permanent deletion date 30 days later](../../assets/img/media/bitlocker-delete-06-entra-soft-deleted.webp){ width="1902" height="566" loading=lazy }

My Graph script gives the exact time: `deletedDateTime` 18:48:55 UTC. That's 20:48:55 here, the same second as the BitLocker suspend event. And while the device sat in soft delete, the BitLocker recovery keys endpoint returned zero keys:

![Graph snapshot while the device was soft-deleted: 0 recovery keys, three active Entra registered devices, and two soft-deleted Entra joined records with the same name, deleted at 18:48:55 and 16:26:23 UTC](../../assets/img/media/bitlocker-delete-07-graph-soft-deleted.webp){ width="749" height="293" loading=lazy }

The Entra doc says recovery keys "remain accessible to administrators" while the device is soft-deleted. The Graph keys list didn't show them, and I didn't try the portal's BitLocker keys search in that window. If you don't know about the Deleted devices blade, you'd think the keys were gone.

### The restore

I ticked the 20:48 entry and clicked **Restore devices**. The Entra doc still says there's no portal experience during the preview and that you restore with Graph or PowerShell. My tenant had the blade and the button anyway. If your tenant doesn't show the blade yet, Daniel Bradley's [walkthrough of restoring deleted devices](https://ourcloudnetwork.com/how-to-restore-devices-deleted-in-microsoft-entra/) also covers the Graph PowerShell way.

By my next Graph snapshot at 21:08, both keys were back with their original backup times (20:34:34 and 20:39:51), so Entra had kept them.

![Entra BitLocker keys for the restored device: the same two key IDs with their original backup times](../../assets/img/media/bitlocker-delete-08-keys-restored.webp){ width="1901" height="407" loading=lazy }

It kept its Object ID, Device ID and original registration time, and it was back in the device group my BitLocker policy was assigned to. MDM showed None and Compliant showed N/A, and Graph showed isCompliant blank where it had been true before the delete. The Entra doc says the MDM application ID survives soft delete, so I'd guess the Intune Delete had already cleared it.

![Restored device properties: Microsoft Entra joined, MDM None, Compliant N/A, original registration time](../../assets/img/media/bitlocker-delete-09-restored-device.webp){ width="942" height="717" loading=lazy }

### The VM didn't come back

Then I looked at the VM again:

![manage-bde and dsregcmd after the restore: still Protection Off, still AzureAdJoined NO](../../assets/img/media/bitlocker-delete-10-vm-after-restore.webp){ width="561" height="340" loading=lazy }

BitLocker was still suspended and the VM still wasn't joined, so the restore had fixed Entra and nothing else. I didn't restart this VM after the delete, so the restart check is only in run 2.

<div class="mermaid-live" markdown="0">
--8<-- "assets/diagrams/intune-delete-bitlocker-entra-soft-delete.svg"
</div>

## Run 2: the same VM, deployed with Autopilot

For the second run I took the VM's hardware hash, imported it into Windows Autopilot with the group tag LAB, and assigned a user-driven Autopilot profile to it through a dynamic device group. Then I reset the VM to a clean OOBE and deployed it with Autopilot and the Enrollment Status Page as the same test user. The same policy turned BitLocker back on.

Autopilot reused the Entra object from run 1, the one I'd soft-deleted and restored, so it kept that object ID and device ID. That's why Intune showed three keys before the delete, the two from run 1 and a new one from this deployment. The keys page also had a banner I hadn't seen on run 1, saying "Devices deployed with Windows Autopilot cannot be deleted in the Microsoft Entra admin center."

![Intune BitLocker recovery keys for the Autopilot deployed VM before the delete: three keys, with the banner saying devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center](../../assets/img/media/bitlocker-delete-ap-03-keys-before.webp){ width="1901" height="616" loading=lazy }

### The delete

Same click path, **...** then **Delete**. The audit log has it at 21:49:40 GMT, 23:49:40 here, and the entry shows the managed device's AzureADDeviceId property going to null:

![Intune audit log: Delete ManagedDevice at 21:49:40 GMT, with the modified property AzureADDeviceId changed to null](../../assets/img/media/bitlocker-delete-ap-07-audit-log.webp){ width="1857" height="907" loading=lazy }

This time I had a script polling the VM and Graph roughly every 20 seconds. For more than two minutes nothing changed. Protection stayed on, the VM stayed joined, and Entra showed the object active with three keys. The script's own "DELETE clicked" line says 23:48:40, but that was a queued Enter key, so I've used the audit log time.

![Watch log from the polling script: Protection On and AzureAdJoined YES through 23:51:59, AzureAdJoined NO at 23:52:17, Protection Off from 23:52:35, while Entra stays active with 3 keys listed](../../assets/img/media/bitlocker-delete-ap-08-watch-log.webp){ width="1372" height="544" loading=lazy }

At 23:52:17, 2 minutes 37 seconds after the delete, Windows logged event 773, BitLocker suspended, and on the same poll the VM was no longer joined. At 23:52:18 it logged event 898, a failed attempt to back up the recovery information to a Microsoft account, and event 4103, both with "The specified account does not exist." I don't know why it tried a Microsoft account here.

![BitLocker Management event log on the Autopilot run: 773 suspended at 11:52:17 PM, then 898 and 4103 at 11:52:18 PM with the error The specified account does not exist](../../assets/img/media/bitlocker-delete-ap-06-event-log.webp){ width="837" height="437" loading=lazy }

From the next poll on, protection was off with the TPM and recovery password protectors on the disk, as in run 1. `dsregcmd` agreed about the join:

![dsregcmd after the watch on the Autopilot run: AzureAdJoined NO](../../assets/img/media/bitlocker-delete-ap-09-dsregcmd.webp){ width="502" height="97" loading=lazy }

### After a restart

Shortly after midnight I restarted the VM. There was no recovery prompt, and it booted straight to the sign-in screen, which only offered the local admin account. There was no tile for the test user and no Other user option. I'd guess that's because the device was no longer Entra joined.

![Sign-in screen after restarting the Autopilot VM, showing the local labadmin account](../../assets/img/media/bitlocker-delete-ap-13-restart-sign-in.webp){ width="1152" height="616" loading=lazy }

Signed in locally, manage-bde still showed Protection Off with both protectors, and dsregcmd still showed AzureAdJoined NO.

![After the restart: manage-bde shows Protection Off with the TPM and Numerical Password protectors, and dsregcmd shows AzureAdJoined NO](../../assets/img/media/bitlocker-delete-ap-14-restart-still-suspended.webp){ width="1101" height="715" loading=lazy }

### What Entra showed after run 2

The Entra object stayed active for the whole watch, and it was active the next morning: Microsoft Entra joined, the run 1 object, original registration time, MDM None, Compliant N/A, and in both of its device groups. MDM showed None here too, with no soft delete involved, which fits my guess from run 1 that the Intune Delete is what clears it.

![Entra device properties the next morning: still Microsoft Entra joined, MDM None, Compliant N/A, original registration time, in two device groups](../../assets/img/media/bitlocker-delete-ap-10-entra-device.webp){ width="1107" height="746" loading=lazy }

All three keys were listed:

![Entra BitLocker keys after the Autopilot run delete: all three keys still listed, backed up at 8:34:34 PM, 8:39:51 PM and 11:33:33 PM](../../assets/img/media/bitlocker-delete-ap-11-entra-keys.webp){ width="1901" height="392" loading=lazy }

And **Deleted devices (Preview)** had nothing new, only the leftover record from the afternoon:

![Entra Deleted devices (Preview) after the Autopilot run: one device found, the older record deleted at 6:26 PM, and no new entry](../../assets/img/media/bitlocker-delete-ap-12-deleted-devices.webp){ width="1902" height="451" loading=lazy }

## The two runs side by side

| | Run 1, not Autopilot | Run 2, Autopilot |
|---|---|---|
| BitLocker suspended after the Intune delete | Yes, after 6 seconds | Yes, after 2 minutes 37 seconds |
| Key protectors removed from the disk | No | No |
| Join on the VM (dsregcmd) | AzureAdJoined NO | AzureAdJoined NO |
| Entra device object | Soft-deleted in the same second as the suspend | Stayed active |
| Keys in the normal list after the delete | 0, until I restored the device | All 3 still listed |
| Extra events after the delete | None | 898 and 4103, a failed backup to a Microsoft account |
| After a restart | Not tested | Still suspended, no recovery prompt, only the local account offered at sign-in |

That's one run each, so I wouldn't read anything into the difference in timing.

## What held up

| What I'd read | What I saw in my lab |
|---|---|
| Soft delete keeps the keys, and a restore brings them back | Yes on run 1. Same key IDs, original backup times, and I restored from the portal instead of Graph. |
| Deleting a device removes its keys for good | Not when the delete came from Intune: the keys came back with the restore inside the 30 days. I didn't test deleting from Entra or permanent delete. |
| Deleting from Intune removes the protectors and suspends BitLocker | Suspended on both runs. manage-bde listed both protectors each time. |
| An Entra joined device stays in Entra after an Intune delete | Not on run 1, which was soft-deleted. Yes on run 2, the Autopilot device. |

The key I'd removed from the drive at 20:39 was in Entra before the delete, after the restore and through run 2. In my lab, removing a protector on the device didn't remove its key from Entra, and a redeployment onto the same object kept the old keys too. That's usually what you want, but don't read the key count as "keys on the disk right now".

## When this matters

- **A device deleted by mistake.** Until someone resumes BitLocker on the device, the drive's key sits in the clear.
- **The helpdesk deletes the wrong record.** For a device that isn't in Autopilot, check **Deleted devices (Preview)** before you tell anyone the key is lost.
- **Stale device cleanup scripts.** If a script deletes Intune devices that haven't checked in, any that are still alive should get the Retire when they next check in, going by the Delete doc. On a plain Entra joined device I'd expect the suspend and soft delete I saw in run 1, which starts the 30-day clock on its keys, but I only tested devices that were online. My [device hygiene report](device-hygiene.md) is read-only for this reason.
- **Offboarding and repurposing.** If you mean to wipe a device, use Wipe. If you gate Delete behind [Multi Admin Approval](maa-wipe-retire-governance.md), it's in the same group as Wipe and Retire.
- **A deleted device that ends up at a recovery screen anyway.** For a plain Entra joined device, you have up to 30 days to restore the Entra object and read the key. After that, the Entra doc says the keys are permanently lost with the device.

## What I haven't tested

I haven't tested re-enrolling either device and resuming BitLocker afterwards, or whether the Autopilot device can be re-enrolled without touching Entra. I don't know why the suspend took 6 seconds on one run and 2 minutes 37 seconds on the other. I also haven't tested removing the Autopilot registration before the Intune delete, hybrid joined devices, deleting from Entra instead of Intune, Retire on its own or permanent delete. If you've tested any of those, tell me on LinkedIn.

## The read-only script I used

This is the snapshot script I ran before and after each step of run 1. It only reads key metadata, active devices and soft-deleted devices, and it saves a JSON copy so you can compare steps. I ran it in my lab with my tenant hardcoded. The version below takes the tenant as a parameter instead, and I've only run that change against mocked Graph responses.

It needs the [Microsoft Graph PowerShell SDK](https://learn.microsoft.com/en-us/powershell/microsoftgraph/installation) and asks for `BitlockerKey.ReadBasic.All` and `Device.Read.All`. `BitlockerKey.ReadBasic.All` can't read key values. The signed-in account also needs to own the devices or hold a role that Graph accepts for this call, such as Cloud Device Administrator or Helpdesk Administrator. The soft-deleted devices query uses the beta `directory/deletedItems` endpoint, which is what the Entra doc points to. Save it as `Get-BitLockerDeleteState.ps1`. In my screenshots it still has its lab name, `Get-LabBitLockerState.ps1`.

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
It didn't in my test. After the Intune delete, the Autopilot deployed device stayed active in Entra with all three of its BitLocker keys listed, and nothing new appeared in Deleted devices (Preview). Its keys page in Intune says devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center.

**Does an Intune delete suspend BitLocker on a Windows device?**
It did on both of my runs, once on a plain Entra joined device and once on an Autopilot device. Event 773 logged the suspend, and the TPM and recovery password protectors stayed on the disk. Microsoft's Intune Delete doc says the action suspends BitLocker on the OS volume of an Entra joined device.

**How quickly does BitLocker suspend after an Intune delete?**
In my lab it took 6 seconds on the plain Entra joined device and 2 minutes 37 seconds on the Autopilot device, measured from the Intune audit log to event 773. That's one run each, so I wouldn't treat either number as typical.

**Does a restart resume BitLocker after an Intune delete?**
Not in my test. I restarted the Autopilot VM after the delete: there was no recovery prompt, BitLocker was still suspended with both protectors on the disk, and the sign-in screen only offered the local account. I didn't restart the non-Autopilot VM.

**Do I have to turn on Microsoft Entra device soft delete?**
I didn't turn anything on in my lab tenant. A device I deleted from Intune showed up in Deleted devices (Preview) in the Microsoft Entra admin center on its own, and Microsoft's soft delete doc doesn't mention a setting. It's still in preview, so the behaviour can change.

**Can I see the BitLocker key of a soft-deleted device in Microsoft Entra?**
In my test, the Graph BitLocker recovery keys list returned zero keys while the device was soft-deleted. Microsoft's soft delete doc says the keys remain accessible to administrators. Restoring the device brought its two keys back with their original backup times.

**How long does Microsoft Entra keep a soft-deleted device?**
Up to 30 days. Microsoft's soft delete doc says that after that the device is permanently deleted, and its BitLocker recovery keys and LAPS passwords are lost and can't be recovered. In my lab, Deleted devices (Preview) showed a permanent deletion date exactly 30 days after the delete.

**Who can restore a soft-deleted device in Microsoft Entra ID?**
Microsoft's soft delete doc says Cloud Device Administrators, Intune Administrators and Global Administrators can. Device owners can soft delete their own device but can't restore it, and custom roles for restore aren't available.

**Does restoring a soft-deleted Entra device fix the laptop?**
Not in my test. The VM stayed unjoined and BitLocker stayed suspended. The restore brought back the Entra object and its BitLocker keys, but nothing on the device itself.

**Is Delete in Intune the same as Retire on Windows?**
Microsoft's Intune doc says Delete always triggers a Retire command on Windows devices. Delete also hides the device in the Intune admin center right away.

## More in this series

- [The devices no one owns anymore](device-hygiene.md)
- [Governing Intune device wipes with Multi Admin Approval](maa-wipe-retire-governance.md)
- [Graph 412 Precondition Failed: Intune MAA](multi-admin-approval-graph-api.md)

## Sources

- [Device soft delete in Microsoft Entra ID (preview)](https://learn.microsoft.com/en-us/entra/identity/devices/concept-soft-delete-devices), Microsoft Entra ID
- [Device action: Delete](https://learn.microsoft.com/en-us/intune/device-management/actions/delete?pivots=windows), Microsoft Intune
- [Manage device identities using the Microsoft Entra admin center](https://learn.microsoft.com/en-us/entra/identity/devices/manage-device-identities), Microsoft Entra ID
- [Suspend-BitLocker](https://learn.microsoft.com/en-us/powershell/module/bitlocker/suspend-bitlocker), BitLocker PowerShell module
- [List recoveryKeys](https://learn.microsoft.com/en-us/graph/api/bitlocker-list-recoverykeys?view=graph-rest-1.0), Microsoft Graph
- [How to restore devices deleted in Microsoft Entra](https://ourcloudnetwork.com/how-to-restore-devices-deleted-in-microsoft-entra/), Daniel Bradley, ourcloudnetwork.com

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Does deleting an Autopilot device from Intune delete it from Microsoft Entra?", "acceptedAnswer": {"@type": "Answer", "text": "It didn't in my test. After the Intune delete, the Autopilot deployed device stayed active in Entra with all three of its BitLocker keys listed, and nothing new appeared in Deleted devices (Preview). Its keys page in Intune says devices deployed with Windows Autopilot can't be deleted in the Microsoft Entra admin center."}},
    {"@type": "Question", "name": "Does an Intune delete suspend BitLocker on a Windows device?", "acceptedAnswer": {"@type": "Answer", "text": "It did on both of my runs, once on a plain Entra joined device and once on an Autopilot device. Event 773 logged the suspend, and the TPM and recovery password protectors stayed on the disk. Microsoft's Intune Delete doc says the action suspends BitLocker on the OS volume of an Entra joined device."}},
    {"@type": "Question", "name": "How quickly does BitLocker suspend after an Intune delete?", "acceptedAnswer": {"@type": "Answer", "text": "In my lab it took 6 seconds on the plain Entra joined device and 2 minutes 37 seconds on the Autopilot device, measured from the Intune audit log to event 773. That's one run each, so I wouldn't treat either number as typical."}},
    {"@type": "Question", "name": "Does a restart resume BitLocker after an Intune delete?", "acceptedAnswer": {"@type": "Answer", "text": "Not in my test. I restarted the Autopilot VM after the delete: there was no recovery prompt, BitLocker was still suspended with both protectors on the disk, and the sign-in screen only offered the local account. I didn't restart the non-Autopilot VM."}},
    {"@type": "Question", "name": "Do I have to turn on Microsoft Entra device soft delete?", "acceptedAnswer": {"@type": "Answer", "text": "I didn't turn anything on in my lab tenant. A device I deleted from Intune showed up in Deleted devices (Preview) in the Microsoft Entra admin center on its own, and Microsoft's soft delete doc doesn't mention a setting. It's still in preview, so the behaviour can change."}},
    {"@type": "Question", "name": "Can I see the BitLocker key of a soft-deleted device in Microsoft Entra?", "acceptedAnswer": {"@type": "Answer", "text": "In my test, the Graph BitLocker recovery keys list returned zero keys while the device was soft-deleted. Microsoft's soft delete doc says the keys remain accessible to administrators. Restoring the device brought its two keys back with their original backup times."}},
    {"@type": "Question", "name": "How long does Microsoft Entra keep a soft-deleted device?", "acceptedAnswer": {"@type": "Answer", "text": "Up to 30 days. Microsoft's soft delete doc says that after that the device is permanently deleted, and its BitLocker recovery keys and LAPS passwords are lost and can't be recovered. In my lab, Deleted devices (Preview) showed a permanent deletion date exactly 30 days after the delete."}},
    {"@type": "Question", "name": "Who can restore a soft-deleted device in Microsoft Entra ID?", "acceptedAnswer": {"@type": "Answer", "text": "Microsoft's soft delete doc says Cloud Device Administrators, Intune Administrators and Global Administrators can. Device owners can soft delete their own device but can't restore it, and custom roles for restore aren't available."}},
    {"@type": "Question", "name": "Does restoring a soft-deleted Entra device fix the laptop?", "acceptedAnswer": {"@type": "Answer", "text": "Not in my test. The VM stayed unjoined and BitLocker stayed suspended. The restore brought back the Entra object and its BitLocker keys, but nothing on the device itself."}},
    {"@type": "Question", "name": "Is Delete in Intune the same as Retire on Windows?", "acceptedAnswer": {"@type": "Answer", "text": "Microsoft's Intune doc says Delete always triggers a Retire command on Windows devices. Delete also hides the device in the Intune admin center right away."}}
  ]
}
</script>

---

*Tested in a personal lab tenant on 14 December 2026, two runs on the same VM, with a restart just after midnight and a portal check the next morning. Screenshots are from those sessions, with key IDs, object IDs and the serial number half blurred and the tenant domain hidden. No recovery key value is shown. The script has run in my lab with my tenant hardcoded; the parameterized version above has only run against mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or any other company named here. Microsoft, Microsoft Entra, Microsoft Entra ID, Microsoft Intune, Microsoft Graph, Microsoft 365, BitLocker, Windows, Windows 11, Windows Autopilot, Hyper-V and PowerShell are trademarks of the Microsoft group of companies. LinkedIn is a trademark of LinkedIn Corporation. Other names belong to their owners.*
