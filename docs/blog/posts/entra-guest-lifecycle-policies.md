---
title: "Entra guest lifecycle policies are GA: what to check"
title_suffix: false
description: "Entra guest lifecycle policies are GA. What each rule checks, what gets disabled, deleted and billed, and a read-only guest check to run before you enable one."
date:
  created: 2026-12-11
slug: entra-guest-lifecycle-policies
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - ID Governance
  - Lifecycle Workflows
  - Guest users
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7537130292965400576/"
---

# Entra guest lifecycle policies are GA, and they delete guests

![Microsoft Entra guest lifecycle policies are generally available: tenant-wide rules for sponsor attestation, activity, access packages, sponsor count and redemption that disable or delete guests once a day](../../assets/img/banners/entra-guest-lifecycle-policies.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Guest lifecycle policies in Microsoft Entra Lifecycle Workflows went generally available in November 2026, a month after the October preview. A policy checks every guest it covers once a day against rules like sponsor attestation and recent activity, and when a guest fails a rule it disables or deletes the account and tells the sponsor. You set them up under **ID Governance** > **Lifecycle Workflows** > **Lifecycle Policies** > **Guest Lifecycle Policies**.

That's a lot of automatic deleting for a feature you can switch on in an afternoon. Look at your guest population first. I'd expect the guests with no sponsor and the invites nobody accepted to take the biggest hit.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/entra-guest-lifecycle-policies.html" title="Animation: a daily guest lifecycle policy check lets a guest whose sponsor attested keep access, while a guest with no activity for 90 days is disabled first and deleted after the grace period" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What a guest lifecycle policy checks

A policy covers users whose `userType` is `Guest`, however they were invited, including guests created by first-party apps. You can scope it to all guests, to guests matching attributes, to direct members of groups, or to everyone except direct members of exclusion groups. Each policy can combine these rules:

| Rule | Default | Range | What fails it |
|---|---|---|---|
| Sponsor attestation | 90 days | 30 to 365 days | The sponsor hasn't confirmed the guest still needs access |
| Activity requirement | 90 days | 30 to 730 days | No sign-in or other activity the service recognises in that period |
| Access package assignment expiration | On or off | | The guest lost their last access package assignment |
| Minimum sponsor count | 1 | 1 to 5 | Fewer sponsors than required. A group sponsor counts as one |
| Guest redemption | 30 days | 1 to 30 days | The invite is still `PendingAcceptance`. This rule starts deletion |

The access package rule applies to every guest the policy covers, including guests who aren't marked as governed in entitlement management. Sponsors attest by extending sponsorship under **Sponsored guests** in My Account, which went GA at the same time. The main guest lifecycle article still says My Access, so if a sponsor can't find it, check there.

When a guest fails, the policy deletes the account, disables it, or disables it and deletes it 7 to 90 days later (30 by default). Each rule can also have its own grace period before anything happens, and one rule's grace period doesn't hold up another rule whose grace period has already run out.

During a grace period, the guest and sponsor get a warning. The sponsor gets another notice when the account is disabled or deleted. If Lifecycle Workflows can't work out who to send a notice to, it goes to a fallback recipient you set.

A guest only ever falls under one policy, the highest-priority one that matches. Lower-priority policies aren't evaluated for that guest, and a guest excluded from one policy can still be caught by another policy.

## What it won't touch, and what it costs

- Group scope and exclusions only look at direct membership. If a guest is only in a nested group, that group won't scope them in or exclude them.
- Any Microsoft Entra role assignment on a guest, or membership in a restricted administrative unit, blocks automatic action. Each policy has a report that lists those guests.
- A deleted policy is soft-deleted and can be restored, but it comes back disabled and at the lowest priority.
- Microsoft's docs don't agree on limits. The admin article allows 20 guest lifecycle policies per tenant, but the Graph reference says 10 per subject type. I'd plan for 10.

You need a Microsoft Entra ID Governance licence and an Azure subscription linked for the guest add-on meter. Guests are billed on the ID Governance monthly active users model. Billable actions for guests include a policy disabling or deleting a guest, or a sponsor attesting to one. As I read it, every guest a policy disables or deletes becomes a billable guest that month. A first run that catches a few thousand stale guests could make for an expensive month, and the licensing page doesn't give a price. Get a cost estimate before you point a policy at everyone.

## Who it affects

Whoever owns B2B collaboration, Teams and SharePoint external sharing, or entitlement management. Sponsors get new work too, since attestation now lands on them. To create or change policies you need Lifecycle Workflows Administrator or Global Administrator. Global Reader can only view them.

I wrote about the same problem for devices in [The devices no one owns anymore](device-hygiene.md). Stale guests are the identity version, and this time Microsoft builds the enforcement in for you. PIM custom extensions also went GA in November 2026, and my notes on those are in [PIM custom extensions are GA](entra-pim-custom-extensions.md).

## Check this first

1. **Guests with no sponsor.** If the minimum sponsor count rule is on, they fail it, and notices meant for a sponsor can only reach the guest's own mailbox or your fallback recipient. Set the fallback before you enable anything.
2. **Unaccepted invites.** If you turn it on, the redemption rule deletes guests still in `PendingAcceptance` after at most 30 days. Old invites someone still plans to chase will go.
3. **Guests with no recent sign-in.** They're the likeliest to fail the default 90-day activity rule.
4. **Exclusion groups.** Make your break-glass partners and long-term vendors direct members. Nested membership doesn't count.
5. **Guests with Entra roles.** The policy won't act on them. You'll have to review them yourself.
6. **Overlapping policies.** Put narrow policies above broad ones, and check who moves when you change the order.

Then pilot on a small scope with **Disable, then delete**, so anyone caught by mistake can be re-enabled during the grace period.

## A read-only guest check

The script counts guests by invite state, flags guests with no sponsor and guests created more than 90 days ago with no successful sign-in in the last 90 days, and lists any guest lifecycle policies that already exist. It only reads from the tenant and writes a CSV on your own machine.

```powershell
# Read-only. Guest posture before you enable a guest lifecycle policy.
# Needs a Microsoft Entra ID P1 or P2 licence for sign-in data, and a role such as
# Global Reader for the policy list. Writes guest-posture.csv locally.
Connect-MgGraph -Scopes 'User.Read.All','AuditLog.Read.All','LifecyclePolicies-Guests.Read.All' -NoWelcome
$days   = 90
$cutoff = (Get-Date).ToUniversalTime().AddDays(-$days)

$guests = Get-MgUser -All -Filter "userType eq 'Guest'" `
    -Property 'id,userPrincipalName,createdDateTime,externalUserState,signInActivity'

$rows = foreach ($g in $guests) {
    $last = $g.SignInActivity.LastSuccessfulSignInDateTime   # interactive or not; empty before Dec 2023
    [pscustomobject]@{
        Guest      = $g.UserPrincipalName
        State      = if ($g.ExternalUserState) { $g.ExternalUserState } else { 'Not set' }
        Created    = $g.CreatedDateTime
        LastSignIn = $last
        Stale      = ($g.CreatedDateTime -lt $cutoff) -and ((-not $last) -or ($last -lt $cutoff))
        Sponsors   = try { @(Get-MgUserSponsor -UserId $g.Id -All -ErrorAction Stop).Count } catch { 'Error' }   # one call per guest
    }
}

"Guests: $(@($rows).Count)"
$rows | Group-Object State | Sort-Object Count -Descending | Format-Table Name, Count -AutoSize
'{0,-32}{1}' -f 'No sponsor:', @($rows | Where-Object Sponsors -eq 0).Count
'{0,-32}{1}' -f "No sign-in in $days days:", @($rows | Where-Object Stale).Count
'{0,-32}{1}' -f 'PendingAcceptance, no sponsor:', @($rows | Where-Object { $_.State -eq 'PendingAcceptance' -and $_.Sponsors -eq 0 }).Count
$rows | Export-Csv -Path .\guest-posture.csv -NoTypeInformation

# Guest lifecycle policies that already exist (the list endpoint has no $select)
try {
    $uri = 'https://graph.microsoft.com/v1.0/identityGovernance/lifecycleWorkflows/lifecyclePolicies'
    $policies = do {
        $r = Invoke-MgGraphRequest -Method GET -Uri $uri -ErrorAction Stop
        $r.value
        $uri = $r.'@odata.nextLink'
    } while ($uri)
    $guestPolicies = @($policies | Where-Object { $_.'@odata.type' -like '*guestLifecyclePolicy' })
    if ($guestPolicies.Count -eq 0) { 'No guest lifecycle policies yet.' }
    else {
        $guestPolicies | ForEach-Object {
            [pscustomobject]@{ Policy = $_.displayName; Enabled = $_.isEnabled; Source = $_.policySource; Version = $_.versionNumber }
        } | Format-Table -AutoSize
    }
} catch {
    "Couldn't read lifecycle policies. The call needs the scope and a role such as Global Reader: $($_.Exception.Message)"
}
```

Stale is an estimate. The policy counts any activity the service recognises, but the script only sees successful sign-ins, and I'd expect it to overcount, if anything. A sponsor lookup that fails shows as `Error` in the CSV and isn't counted as no sponsor. That lookup is one call per guest, and a tenant with tens of thousands of guests will take a while. The Lifecycle Workflows overview page shows guests without sponsors and unredeemed invitations too, and that's a quick cross-check.

I ran it against mocked Graph responses, including a guest with no sign-in data, a new guest, an empty tenant and a failed policy call. I haven't run it against a live tenant, so start in a lab.

## Questions people ask

**Are Entra guest lifecycle policies generally available?**
Yes. Microsoft announced GA in November 2026, a month after the October preview.

**What licence do guest lifecycle policies need?**
An Entra ID Governance licence and an Azure subscription linked for the guest add-on meter. Watch the bill too, because a policy disabling or deleting a guest counts as a billable action under the monthly active users model.

**How often do guest lifecycle policies run?**
Once a day, for every enabled policy.

**Do guest lifecycle policies delete guests who never accepted their invite?**
They do if the guest redemption rule is on. It starts deletion for invited guests still in PendingAcceptance after the period you set, anywhere from 1 to 30 days.

**Do group exclusions work with nested groups?**
No, only direct members count. To exclude a guest, add them straight to the exclusion group.

**Can a guest lifecycle policy disable a guest with an admin role?**
No. A guest with any Entra role assignment, or in a restricted administrative unit, is skipped and shows up in the policy report instead.

**How many guest lifecycle policies can a tenant have?**
Microsoft's docs say 20 per tenant in one place and 10 per subject type in another. I'd plan for 10.

**Can I manage guest lifecycle policies with Microsoft Graph?**
Yes. They're the guestLifecyclePolicy type under /identityGovernance/lifecycleWorkflows/lifecyclePolicies in Graph v1.0. With delegated access, as in my script, reading them needs LifecyclePolicies-Guests.Read.All and a role such as Global Reader. Microsoft's Graph docs say app-only access works with the application permission alone, with no directory role.

## Sources

- [What's new in Microsoft Entra, November 2026: General Availability - Guest lifecycle policies in Lifecycle Workflows](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new), Microsoft Learn
- [Guest lifecycle policies in Lifecycle Workflows](https://learn.microsoft.com/en-us/entra/id-governance/guest-lifecycle-policies), Microsoft Learn
- [Manage sponsored guests in My Account](https://learn.microsoft.com/en-us/entra/id-governance/manage-sponsored-guests-my-access), Microsoft Learn
- [Microsoft Entra ID Governance licensing for guest users](https://learn.microsoft.com/en-us/entra/id-governance/microsoft-entra-id-governance-licensing-for-guest-users), Microsoft Learn
- [guestLifecyclePolicy resource type](https://learn.microsoft.com/en-us/graph/api/resources/identitygovernance-guestlifecyclepolicy?view=graph-rest-1.0) and [List lifecyclePolicies](https://learn.microsoft.com/en-us/graph/api/identitygovernance-lifecycleworkflowscontainer-list-lifecyclepolicies?view=graph-rest-1.0), Microsoft Graph
- [List sponsors](https://learn.microsoft.com/en-us/graph/api/user-list-sponsors?view=graph-rest-1.0), [List users](https://learn.microsoft.com/en-us/graph/api/user-list?view=graph-rest-1.0) and [signInActivity resource type](https://learn.microsoft.com/en-us/graph/api/resources/signinactivity?view=graph-rest-1.0), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Are Entra guest lifecycle policies generally available?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. Microsoft announced GA in November 2026, a month after the October preview."
      }
    },
    {
      "@type": "Question",
      "name": "What licence do guest lifecycle policies need?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "An Entra ID Governance licence and an Azure subscription linked for the guest add-on meter. Watch the bill too, because a policy disabling or deleting a guest counts as a billable action under the monthly active users model."
      }
    },
    {
      "@type": "Question",
      "name": "How often do guest lifecycle policies run?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Once a day, for every enabled policy."
      }
    },
    {
      "@type": "Question",
      "name": "Do guest lifecycle policies delete guests who never accepted their invite?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "They do if the guest redemption rule is on. It starts deletion for invited guests still in PendingAcceptance after the period you set, anywhere from 1 to 30 days."
      }
    },
    {
      "@type": "Question",
      "name": "Do group exclusions work with nested groups?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No, only direct members count. To exclude a guest, add them straight to the exclusion group."
      }
    },
    {
      "@type": "Question",
      "name": "Can a guest lifecycle policy disable a guest with an admin role?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. A guest with any Entra role assignment, or in a restricted administrative unit, is skipped and shows up in the policy report instead."
      }
    },
    {
      "@type": "Question",
      "name": "How many guest lifecycle policies can a tenant have?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft's docs say 20 per tenant in one place and 10 per subject type in another. I'd plan for 10."
      }
    },
    {
      "@type": "Question",
      "name": "Can I manage guest lifecycle policies with Microsoft Graph?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. They're the guestLifecyclePolicy type under /identityGovernance/lifecycleWorkflows/lifecyclePolicies in Graph v1.0. With delegated access, as in my script, reading them needs LifecyclePolicies-Guests.Read.All and a role such as Global Reader. Microsoft's Graph docs say app-only access works with the application permission alone, with no directory role."
      }
    }
  ]
}
</script>

---

*Written from Microsoft Learn on 11 December 2026. I haven't enabled a guest lifecycle policy in a tenant, and the script ran only against mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Entra, Microsoft Teams, SharePoint and PowerShell are trademarks of the Microsoft group of companies.*
