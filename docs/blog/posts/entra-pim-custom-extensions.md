---
title: "PIM custom extensions are GA: what to check first"
title_suffix: false
description: "PIM custom extensions are GA in Microsoft Entra. Your own API can approve, auto-approve or deny role activations. What to check first, plus a read-only script."
date:
  created: 2026-12-07
slug: entra-pim-custom-extensions-ga-check-first
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - Privileged Identity Management
  - Microsoft Graph
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7535956180184129538/"
---

# PIM can now ask your own API before it activates a role

![PIM custom extensions are generally available in Microsoft Entra. An API you host can approve, auto-approve or deny a role activation, before or after the human approver](../../assets/img/banners/entra-pim-custom-extensions.webp){ .post-cover width="1200" height="630" fetchpriority=high }

PIM custom extensions are generally available in Microsoft Entra, listed in the November 2026 what's new after an August preview. When someone activates a role, PIM calls a REST API you host. A pre-approval extension can approve, auto-approve or deny the request before the approver sees it, and a post-approval extension can decide after approval. You need Microsoft Entra ID Governance or Microsoft Entra Suite, because Entra ID P2 alone doesn't include it.

Before I'd link one to a role, I'd want to know who can create or edit extensions and what happens when the API is down. I'd also make sure emergency access accounts stay out of its path.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/entra-pim-custom-extensions.html" title="Animation: a pre-approval custom extension checks a PIM role activation. With a ticket it returns AutoApproved and the role activates, without one it returns Denied and PIM blocks the activation" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What are PIM custom extensions?

A custom extension is a call PIM makes to your own API while someone activates a role. The API checks whatever you point it at, such as an open ticket or an HR rule, and sends back a decision. Extensions work with PIM for Microsoft Entra roles, PIM for Groups and PIM for Azure resources.

| Stage | When it runs | What your API can return |
| --- | --- | --- |
| Pre-approval | Before an approver sees the request | `Approved` (normal PIM approval continues), `AutoApproved` (no manual approval needed) or `Denied` (PIM blocks the activation) |
| Post-approval | After approval, before the role is assigned | `approved`, `denied` or `deferred` (PIM waits until your service calls `updateRequest` with `approved` or `denied`) |

You can also add custom attributes when you create an extension. Users fill in the values during activation, for example a ticket or project number, and PIM sends them to your API.

There's also an Audit mode, which Learn says calls the extension and records the result "without enforcing a denial or call failure".

This is close to Intune's [Multi Admin Approval](maa-wipe-retire-governance.md), which puts a second admin in front of a risky action and now covers [app-authenticated Graph writes](multi-admin-approval-graph-api.md) too. Here your own code sits in front of a role activation, either before the human approver or after.

## What's GA and what still runs on beta

| Piece | Status |
| --- | --- |
| The feature, for Entra roles, groups and Azure resources | Generally available (November 2026) |
| Creating and listing extensions in Microsoft Graph | `beta` endpoint, `/identityGovernance/privilegedAccess/customExtensions` |
| `updateRequest` callback for Entra roles | Graph `v1.0` |
| `updateRequest` callback for PIM for Groups | Graph `beta` |
| `updateRequest` callback for Azure resources | Azure Resource Manager, `api-version=2020-10-01` |
| Timeout and retries | Set per extension. Learn gives no defaults, and its example uses 10,000 ms and 3 retries |

## Who has to act

Setting up an extension needs at least Privileged Role Administrator, and registering the app behind it needs at least Application Developer. To link an extension to a group's role settings, you need the Owner role for that group. Whoever runs the ticketing system the API reads from should know about it too, because their data starts deciding activations.

## What I'd check before switching one on

1. **Licensing.** Confirm you have Microsoft Entra ID Governance or Microsoft Entra Suite. Microsoft says P2 alone doesn't include custom extensions. [Guest lifecycle policies](entra-guest-lifecycle-policies.md), GA the same month, also need Entra ID Governance, plus a linked Azure subscription for guest billing.
2. **Today's approval map.** List which roles need approval to activate and who approves them. The script below does that for Entra roles. An extension sits in front of those approvers or after them, so you need the starting point.
3. **What happens when the API is down.** Audit mode is described as not enforcing "a denial or call failure", which suggests a failed call does count against the request once Audit mode is off. Learn doesn't spell out what the user sees then, so switch the endpoint off in a test tenant and try an activation before you depend on it.
4. **Emergency access accounts.** Microsoft's guidance is that emergency access accounts hold Global Administrator as an active permanent assignment. They then don't activate that role through PIM, so an extension linked to it never sits in their way. Check that's still true in your tenant before you link an extension to Global Administrator.
5. **Start in Audit mode.** Leave it on long enough to compare what the extension would have decided with what your approvers actually did.
6. **Who controls the gate.** `AutoApproved` lets an activation skip the human approver. So treat the right to create or edit extensions (`PrivilegedAccess-CustomExt.ReadWrite.All`), the app registration behind the endpoint and the API's own code as privileged. If someone can edit any of those, they can decide which activations skip a human approver.
7. **Token checks in your API.** PIM calls your API with a bearer token. Learn says to validate the caller (`appid` for v1 tokens, `azp` for v2), the audience (`aud`, your app's Application ID URI) and the issuer (`iss`, your tenant's issuer URL). The caller value Learn lists has the same pattern as the sample GUIDs Microsoft uses in its docs, so confirm it against a token from a real call before you enforce it.

## Check your approval map and extensions

This lists any custom extensions in the tenant and the Entra roles that need approval to activate, with how many approvers each one names. It only reads. My [MCP Server consent check](microsoft-mcp-server-it-admins.md) works the same way. The custom extensions endpoint is Graph beta, so expect it to change.

```powershell
# Reads PIM custom extensions and the Entra roles that need approval to activate. Changes nothing.
# Needs only Microsoft.Graph.Authentication. customExtensions is a beta endpoint.
Set-StrictMode -Off   # some policies come back without every property
Connect-MgGraph -Scopes 'PrivilegedAccess-CustomExt.Read.All','RoleManagementPolicy.Read.Directory','RoleManagement.Read.Directory' -NoWelcome

function Get-AllPages([string]$Uri) {
    $out = @()
    while ($Uri) {
        $resp = Invoke-MgGraphRequest -Method GET -Uri $Uri -ErrorAction Stop
        if ($resp.value) { $out += $resp.value }
        $Uri = $resp.'@odata.nextLink'
    }
    $out
}

# 1. Custom extensions: which stage each one runs at, what it covers, where it calls
$ext = @(Get-AllPages 'https://graph.microsoft.com/beta/identityGovernance/privilegedAccess/customExtensions')
if ($ext.Count -eq 0) { 'No PIM custom extensions in this tenant yet.' }
$ext | ForEach-Object {
    [pscustomobject]@{
        Extension = $_.displayName
        Stage     = $_.type             # preApproval, postApproval or another type
        Covers    = $_.resourceType     # for example entraRoles, entraGroups or azureResources
        Enabled   = $_.isEnabled
        Endpoint  = $_.endpointConfiguration.targetUrl
    }
} | Format-Table -AutoSize

# 2. Entra roles that need approval to activate today, and how many approvers each has
$names = @{}
Get-AllPages 'https://graph.microsoft.com/v1.0/roleManagement/directory/roleDefinitions?$select=id,displayName' |
    ForEach-Object { $names[$_.id] = $_.displayName }

$policyUri = 'https://graph.microsoft.com/v1.0/policies/roleManagementPolicyAssignments' +
    "?`$filter=scopeId eq '/' and scopeType eq 'DirectoryRole'&`$expand=policy(`$expand=rules)"
$needApproval = foreach ($p in Get-AllPages $policyUri) {
    $rule = $p.policy.rules | Where-Object { $_.id -eq 'Approval_EndUser_Assignment' }
    if ($rule -and $rule.setting.isApprovalRequired) {
        $approvers = @($rule.setting.approvalStages | Where-Object { $_ } |
            ForEach-Object { $_.primaryApprovers } | Where-Object { $_ }).Count
        [pscustomobject]@{
            Role      = if ($names[$p.roleDefinitionId]) { $names[$p.roleDefinitionId] } else { $p.roleDefinitionId }
            Approvers = $approvers   # 0: none named, so active Privileged Role Administrators and Global Administrators approve
        }
    }
}
if ($needApproval) { $needApproval | Sort-Object Role | Format-Table -AutoSize }
else { 'No Entra role needs approval to activate.' }
```

It asks for the least privileged read permissions Graph lists for each call. An approver count of 0 means the policy names nobody, and Learn says active Privileged Role Administrators and Global Administrators approve in that case. The script doesn't show which role each extension is linked to, so check that under each role's settings in PIM. It covers Entra roles only. PIM for Groups and Azure resources have their own policies.

Any Graph error ends the run. Save it as a `.ps1` file and run it from there, since `Set-StrictMode -Off` sticks to a console you paste it into.

I tested it against mocked Graph responses, including paging, no extensions, a role without an approval rule, an approval rule with no stages and a failed call. It hasn't run against a live tenant yet, so try it in a test tenant first.

## Questions people ask

**Are PIM custom extensions generally available?**
Yes. The November 2026 What's new in Microsoft Entra lists PIM custom extensions as generally available, following a public preview in August 2026. Creating extensions through Microsoft Graph still uses the beta endpoint.

**What license do PIM custom extensions need?**
Microsoft Entra ID Governance or Microsoft Entra Suite. Microsoft says Microsoft Entra ID P2 alone doesn't include PIM custom extensions.

**Can a PIM custom extension approve a role activation without a human approver?**
Yes. A pre-approval extension can return AutoApproved, and the activation then continues without manual PIM approval. That's why I'd treat the right to create or edit extensions, and control of the API behind them, as privileged.

**What's the difference between pre-approval and post-approval extensions?**
A pre-approval extension runs before an approver sees the request and can return Approved, AutoApproved or Denied. A post-approval extension runs after approval and before the role is assigned, and can return approved, denied or deferred.

**Can I test a PIM custom extension without blocking activations?**
Yes. Audit mode calls the extension and records the result without enforcing a denial or a call failure. Turn it on when you link the extension to a role, and compare its answers with what your approvers did.

## Sources

- [What's new in Microsoft Entra, November 2026: General Availability - PIM custom extensions](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new#general-availability---pim-custom-extensions), Microsoft Learn
- [Configure custom extensions for PIM role activation](https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/privileged-identity-management-custom-extensions), Microsoft Learn
- [Configure Microsoft Entra role settings in PIM](https://learn.microsoft.com/en-us/entra/id-governance/privileged-identity-management/pim-how-to-change-default-settings), Microsoft Learn
- [Manage emergency access accounts in Microsoft Entra ID](https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/security-emergency-access), Microsoft Learn
- [List customExtensions (beta)](https://learn.microsoft.com/en-us/graph/api/privilegedaccessroot-list-customextensions?view=graph-rest-beta), Microsoft Graph
- [List roleManagementPolicyAssignments](https://learn.microsoft.com/en-us/graph/api/policyroot-list-rolemanagementpolicyassignments?view=graph-rest-1.0) and [List roleDefinitions](https://learn.microsoft.com/en-us/graph/api/rbacapplication-list-roledefinitions?view=graph-rest-1.0), Microsoft Graph
- [PIM rules mapping](https://learn.microsoft.com/en-us/graph/identity-governance-pim-rules-overview), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Are PIM custom extensions generally available?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. The November 2026 What's new in Microsoft Entra lists PIM custom extensions as generally available, following a public preview in August 2026. Creating extensions through Microsoft Graph still uses the beta endpoint."
      }
    },
    {
      "@type": "Question",
      "name": "What license do PIM custom extensions need?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft Entra ID Governance or Microsoft Entra Suite. Microsoft says Microsoft Entra ID P2 alone doesn't include PIM custom extensions."
      }
    },
    {
      "@type": "Question",
      "name": "Can a PIM custom extension approve a role activation without a human approver?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. A pre-approval extension can return AutoApproved, and the activation then continues without manual PIM approval. That's why I'd treat the right to create or edit extensions, and control of the API behind them, as privileged."
      }
    },
    {
      "@type": "Question",
      "name": "What's the difference between pre-approval and post-approval extensions?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "A pre-approval extension runs before an approver sees the request and can return Approved, AutoApproved or Denied. A post-approval extension runs after approval and before the role is assigned, and can return approved, denied or deferred."
      }
    },
    {
      "@type": "Question",
      "name": "Can I test a PIM custom extension without blocking activations?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. Audit mode calls the extension and records the result without enforcing a denial or a call failure. Turn it on when you link the extension to a role, and compare its answers with what your approvers did."
      }
    }
  ]
}
</script>

---

*Everything here comes from Microsoft Learn as of 7 December 2026. I haven't linked a custom extension to a role in a live tenant. The script has only run against mocked Graph responses, and the custom extensions endpoint is Graph beta, which can change. Synthetic values only. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Entra, Microsoft Graph, Azure, Intune and PowerShell are trademarks of the Microsoft group of companies.*
