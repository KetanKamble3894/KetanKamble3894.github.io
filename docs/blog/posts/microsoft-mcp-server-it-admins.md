---
title: "Microsoft MCP Server for IT Admins is GA: start read-only"
title_suffix: false
description: "Microsoft MCP Server for IT Admins is GA. AI agents can read and change Entra and read Intune. What to check before a pilot, plus a read-only consent check."
date:
  created: 2026-12-05
  updated: 2026-12-14
slug: microsoft-mcp-server-it-admins-ga-read-only-first
tested: docs-mock
draft: false
comments: true
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - Intune
  - Microsoft Graph
  - MCP
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7535584771243171840/"
---

# Microsoft MCP Server for IT Admins is GA, and I'd start it read-only

![Microsoft MCP Server for IT Admins is generally available: Entra read and write, Intune read-only, delegated permissions only](../../assets/img/banners/microsoft-mcp-server-it-admins.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Microsoft MCP Server for IT Admins is generally available at `https://mcp.svc.cloud.microsoft/admin`, and it made the [November 2026 Microsoft Entra what's new](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new). An AI agent connected to it can read and change Microsoft Entra data and read Microsoft Intune data, always as the signed-in user. Before anyone signs in, I'd give the client app read-only Graph permissions and limit sign-in to a pilot group. I'd also turn on Microsoft Graph activity logs.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/microsoft-mcp-server-it-admins.html" title="Animation: an AI agent's read request goes through the MCP server to Microsoft Graph, while a write request stops until the user confirms it" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What is Microsoft MCP Server for IT Admins?

It's a Microsoft-hosted [Model Context Protocol](https://modelcontextprotocol.io/) (MCP) server. An AI agent connects to it, and you ask about your tenant, or make some changes, from a chat window. The agent picks from a set of tools, and most of them call Microsoft Graph on your behalf.

- Entra gets read and write access for identity and directory operations, such as users, groups, applications, devices and administrative actions.
- Intune is read-only, and the Intune reporting APIs aren't included.
- It supports delegated permissions only, and Microsoft's [get started guide](https://learn.microsoft.com/en-us/graph/mcp-server/get-started) has the full consent steps. A request only works if the client's consented Graph permissions and the signed-in user's own permissions and roles both allow it.
- There's no extra cost or separate licence. You still need licences for the data you read, so PIM data, for example, needs Microsoft Entra ID P2 or Microsoft Entra ID Governance.
- Each user can make up to 100 requests per minute, and the usual Microsoft Graph throttling limits apply on top.

Mail, files and Microsoft Teams aren't supported, and Microsoft points to Work IQ MCP for those. It only runs in the global service at launch. US Government L4, US Government L5 (DOD) and China operated by 21Vianet aren't supported, and Microsoft says sovereign cloud support is planned for a future release.

## Writes wait for the user to confirm

The read tools are `microsoft_graph_get`, `microsoft_graph_suggest_queries` and `microsoft_graph_list_properties`. The write tools are `microsoft_graph_post`, `microsoft_graph_put`, `microsoft_graph_patch` and `microsoft_graph_delete`, and each one asks the user to confirm through MCP elicitation before it calls Graph. If the client doesn't support elicitation on MCP protocol version 2026-07-28, the server denies the write. A client that supports it but falls back to an earlier protocol version gets denied as well.

Microsoft's client list shows where writes work, and which clients skip the app registration, as of December 2026:

| Client | Write actions | Client ID Metadata Documents (CIMD) |
|---|---|---|
| Visual Studio Code | Supported | Not supported |
| GitHub Copilot app and GitHub Copilot CLI | Supported | Not supported |
| Claude Code | Supported | Supported |
| ChatGPT | Supported | Not yet supported |
| Claude (claude.ai, desktop and mobile app) | Denied, no elicitation support | Not yet supported |
| Copilot Studio and Microsoft Foundry | Not listed for writes; Microsoft says to use them for read queries | Not listed |

## Who ends up doing the setup

Cloud Application Administrators and Application Administrators get the setup work, because they register each client and grant admin consent. I'd expect Entra admins and helpdesk staff who already use one of those clients to ask for it first. Most clients need their own app registration: Dynamic Client Registration isn't supported, and the Visual Studio Code default app can't be used. A client that supports CIMD skips the registration, and in the table above that's only Claude Code. It identifies itself with a metadata URL instead. An admin signs in from it first and consents for the whole organization. If you're on the old `/enterprise` endpoint, you also have a move to plan.

If you want to see which AI tools people already run on their devices, my [read-only local AI agent inventory](local-ai-agent-inventory.md) lists them by device and user. My earlier post on [local agents calling APIs as the signed-in user](entra-local-agent-call-apis.md) covers the consent questions from the Agent ID side.

## Before the first sign-in

1. Keep the client read-only at first. Its app registration needs `MCP.Server.Access` and `User.Read`, plus the Graph permissions for what you want it to do. I'd add only read ones there, such as `User.Read.All` or `DeviceManagementManagedDevices.Read.All`, and leave the write tools off in the client. The write-tools toggle only lives in the client, though. The server checks the Graph permissions you consented to, along with the user's own rights, so read-only consented permissions are what actually stop writes. That only holds if your consent settings stop `request_access` from adding write permissions (step 2). Microsoft's [overview](https://learn.microsoft.com/en-us/graph/mcp-server/overview) gives the same advice for a read-only setup, and you can add permissions later.
2. Look at what `request_access` can ask for. If a call needs a delegated Graph permission nobody has consented to yet, the tool starts a step-up consent prompt. Your user consent settings decide whether the user can approve it. If not, they can ask an admin, but only if the admin consent workflow is on. Otherwise they're stuck. The tool can also file a request through Microsoft Entra Dynamic permissions, which is in preview, for task-scoped access to supported resources such as Azure role assignments. That request still goes through your policies, and filing it doesn't grant anything by itself. Check your user consent settings and admin consent workflow before the pilot starts. In my [lab test](mcp-server-approved-write-graph-403.md), the agent reported that the server's 403 error suggested calling `request_access`. Consent settings don't stop an admin from consenting, so I'd also deny that tool in the client.
3. If you use Claude Code, look at its agent identity. Entra registers CIMD clients as agent identities, so some high-risk Graph permissions can't be granted to them at all. You can set their Graph permissions on the client's **Agent identity** page in the Microsoft Entra admin center, and users can add more through step-up consent with `request_access`.
4. Limit who can sign in. On the client's enterprise application, set **Assignment required?** to Yes and assign a pilot group. Microsoft lists this step as optional, but I'd still do it. For Claude Code over CIMD, I don't know yet where this setting lives. If you give it its own app registration instead, as I did in my [lab test](mcp-server-approved-write-graph-403.md), it's on that app's enterprise application.
5. Turn on Microsoft Graph activity logs. Every request from the server uses the app ID `e8c77dc2-69b3-43f4-bc51-3213c9d915b4` and a dedicated user agent, so you can filter on it. The `Scopes` column lists every permission in the access token, so it won't tell you which one allowed a given call.
6. The server doesn't log request payloads, but Microsoft notes your client might store prompts and the data that comes back, so read your AI client's data policy too.

Because every call is checked against the user's own rights as well, a pilot user can't do more through the server than their own permissions and roles already allow, unless `request_access` gets them more, through a step-up consent your consent settings allow or a Dynamic permissions request your policies approve.

## Moving from Microsoft MCP Server for Enterprise to /admin

Microsoft MCP Server for Enterprise, at `https://mcp.svc.cloud.microsoft/enterprise`, is deprecated. Microsoft says the endpoint keeps working for a few months so you can move one client at a time, and it hasn't given an end date.

| | `/enterprise` (deprecated) | `/admin` (generally available) |
|---|---|---|
| Permissions | `MCP.*` scopes such as `MCP.User.Read.All` | Graph delegated permissions such as `User.Read.All`, plus the required ones above |
| In your tenant | MCP server provisioned in the tenant, permissions managed with Microsoft Entra PowerShell | No server to provision and no Entra PowerShell module needed |

For each client, Microsoft's steps are:

1. Prepare an app registration for the client. A CIMD client like Claude Code doesn't need one.
2. Map each `MCP.<permission>` scope to the Graph delegated permission `<permission>`, so `MCP.User.Read.All` becomes `User.Read.All`.
3. Add the required permissions and grant admin consent from the app's **API permissions** page.
4. Change the server URL to `/admin`, set the client ID unless the client supports CIMD, and sign in again.
5. Ask a read question to check it works.
6. Remove the `/enterprise` entry from the client.

Once all your clients have moved, you can delete the old `MCP.*` grants. Microsoft's get started page has a short Graph PowerShell script for this. It runs per client app ID and only removes grants on Microsoft MCP Server for Enterprise, so the Microsoft Graph `MCP.Server.Access` permission stays.

Microsoft's troubleshooting table ties an invalid scope error to a client that still has the old configuration, either the `api://e8c77dc2-69b3-43f4-bc51-3213c9d915b4/.default` scope or `MCP.*` scopes.

## Which clients hold consent, and what they can do

The script lists every client with a Microsoft Graph grant that includes `MCP.Server.Access`. For each grant it shows whether assignment is required and any permission beyond the required ones that isn't read-only. A second part lists grants still pointing at Microsoft MCP Server for Enterprise. It finds that server by its app ID, the same way that cleanup script does.

It uses the [Microsoft Graph PowerShell SDK](https://learn.microsoft.com/en-us/powershell/microsoftgraph/installation) and needs `Application.Read.All` and `Directory.Read.All`. The signed-in user needs a role that can read grants, such as Global Reader. Its Graph calls only read, though the first `Connect-MgGraph` may ask you to consent for the Microsoft Graph Command Line Tools app. I've only run it against mocked Graph responses, so try it in a test tenant before you trust the output.

```powershell
# Read-only. Lists the client apps consented to Microsoft MCP Server for IT Admins
# and any grants still pointing at the deprecated Microsoft MCP Server for Enterprise.
Connect-MgGraph -Scopes 'Application.Read.All','Directory.Read.All' -NoWelcome

$readOnly = '\.Read(Basic)?(\.|$)'
$baseline = 'openid','profile','email','offline_access','MCP.Server.Access','User.Read'
$clients  = @{}
function Get-Client($id) {
    if (-not $clients.ContainsKey($id)) {
        $clients[$id] = Get-MgServicePrincipal -ServicePrincipalId $id -Property 'id,displayName,appId,appRoleAssignmentRequired'
    }
    $clients[$id]
}

# Microsoft Graph grants that include MCP.Server.Access
$graph = Get-MgServicePrincipal -Filter "appId eq '00000003-0000-0000-c000-000000000000'"
Get-MgOauth2PermissionGrant -All -Filter "resourceId eq '$($graph.Id)'" |
    Where-Object { ($_.Scope -split ' ') -contains 'MCP.Server.Access' } |
    ForEach-Object {
        $client = Get-Client $_.ClientId
        $scopes = @($_.Scope -split ' ' | Where-Object { $_ })
        [pscustomobject]@{
            Client             = $client.DisplayName
            AppId              = $client.AppId
            ConsentType        = $_.ConsentType
            AssignmentRequired = $client.AppRoleAssignmentRequired
            NotReadOnly        = ($scopes | Where-Object { $_ -notin $baseline -and ($_ -notmatch $readOnly -or $_ -match 'ReadWrite') }) -join ' '
        }
    } | Format-Table -AutoSize -Wrap

# Grants left on the old /enterprise server, found by app ID as Microsoft's cleanup script does
$old = @(Get-MgServicePrincipal -Filter "appId eq 'e8c77dc2-69b3-43f4-bc51-3213c9d915b4'" | Where-Object Id)
if ($old.Count -eq 0) {
    'Microsoft MCP Server for Enterprise is not in this tenant.'
} else {
    foreach ($sp in $old) {
        $left = @(Get-MgOauth2PermissionGrant -All -Filter "resourceId eq '$($sp.Id)'")
        if ($left.Count -eq 0) { 'No grants left on Microsoft MCP Server for Enterprise.'; continue }
        $left | ForEach-Object {
            [pscustomobject]@{
                Client      = (Get-Client $_.ClientId).DisplayName
                ConsentType = $_.ConsentType
                OldScopes   = $_.Scope
            }
        } | Format-Table -AutoSize -Wrap
    }
}
```

`NotReadOnly` is a name check, so a permission like `Group.ReadWrite.All` or `User.RevokeSessions.All` shows up there and `User.Read.All` doesn't. A grant made for a single user shows `Principal` as its consent type and gets its own row. The get started guide used to list `EntitlementMgmt-SubjectAccess.ReadWrite` as a third required permission. It's gone now. If your app still has it from the old guidance, `NotReadOnly` will flag it, and I'd remove it unless something else needs it. I haven't confirmed how a CIMD client's consent appears in these grants, so for Claude Code check its **Agent identity** page too.

If you'd rather not give an agent live access at all, my [Zero-Access agent](the-ai-agent-that-cant-touch-your-tenant.md) goes the other way and never touches the tenant.

## Questions people ask

**Is Microsoft MCP Server for IT Admins generally available?**
Yes. Microsoft lists it as generally available in the November 2026 Microsoft Entra what's new. The endpoint is `https://mcp.svc.cloud.microsoft/admin`.

**Can Microsoft MCP Server for IT Admins change Intune settings?**
No. Intune access is read-only and excludes the Intune reporting APIs. Entra is the part with read and write access.

**What permissions does Microsoft MCP Server for IT Admins need?**
The client's app registration needs the Microsoft Graph delegated permissions `MCP.Server.Access` and `User.Read`, plus the Graph permissions for what you want it to do, such as `User.Read.All`. Claude Code, which supports CIMD, doesn't need an app registration. An admin consents for the organization the first time they sign in. The signed-in user's own permissions and roles also have to allow each request.

**What does request_access do in Microsoft MCP Server for IT Admins?**
It starts a step-up consent prompt when a call needs a delegated Microsoft Graph permission nobody has consented to yet, and your user consent settings decide whether the user can approve it. It can also file a request for task-scoped access through Microsoft Entra Dynamic permissions, which is in preview, and filing one doesn't grant anything by itself. An admin can still consent for themselves, so for admin accounts I'd also deny request_access in the client.

**Which AI clients can make changes through Microsoft MCP Server for IT Admins?**
Microsoft lists Visual Studio Code, the GitHub Copilot app and CLI, Claude Code and ChatGPT as supported for writes. As of December 2026, Claude on claude.ai, desktop and mobile is listed as denied because it doesn't support elicitation. Writes need elicitation on MCP protocol version 2026-07-28.

**When does the /enterprise MCP endpoint stop working?**
No date as of December 2026. Microsoft MCP Server for Enterprise, at `https://mcp.svc.cloud.microsoft/enterprise`, is deprecated, and Microsoft says it keeps working for a few months while you move clients to `/admin`.

## Sources

- [Microsoft Entra releases and announcements](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new), November 2026, Microsoft Learn
- [Overview of Microsoft MCP Server for IT Admins](https://learn.microsoft.com/en-us/graph/mcp-server/overview), Microsoft Graph
- [Get started with Microsoft MCP Server for IT Admins](https://learn.microsoft.com/en-us/graph/mcp-server/get-started), Microsoft Graph
- [AI is changing access. See how Microsoft Entra helps you stay ahead.](https://techcommunity.microsoft.com/blog/microsoft-entra-blog/ai-is-changing-access-see-how-microsoft-entra-helps-you-stay-ahead-/4556456), Microsoft Entra Blog, Microsoft Tech Community
- [Microsoft Graph permissions reference](https://learn.microsoft.com/en-us/graph/permissions-reference), the `MCP.Server.Access` entry
- [Manage Microsoft MCP Server for Enterprise permissions](https://learn.microsoft.com/en-us/powershell/entra-powershell/how-to-manage-mcp-server-permissions), Microsoft Entra PowerShell
- [List oAuth2PermissionGrants](https://learn.microsoft.com/en-us/graph/api/oauth2permissiongrant-list?view=graph-rest-1.0), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Is Microsoft MCP Server for IT Admins generally available?", "acceptedAnswer": {"@type": "Answer", "text": "Yes. Microsoft lists it as generally available in the November 2026 Microsoft Entra what's new. The endpoint is https://mcp.svc.cloud.microsoft/admin."}},
    {"@type": "Question", "name": "Can Microsoft MCP Server for IT Admins change Intune settings?", "acceptedAnswer": {"@type": "Answer", "text": "No. Intune access is read-only and excludes the Intune reporting APIs. Entra is the part with read and write access."}},
    {"@type": "Question", "name": "What permissions does Microsoft MCP Server for IT Admins need?", "acceptedAnswer": {"@type": "Answer", "text": "The client's app registration needs the Microsoft Graph delegated permissions MCP.Server.Access and User.Read, plus the Graph permissions for what you want it to do, such as User.Read.All. Claude Code, which supports CIMD, doesn't need an app registration. An admin consents for the organization the first time they sign in. The signed-in user's own permissions and roles also have to allow each request."}},
    {"@type": "Question", "name": "What does request_access do in Microsoft MCP Server for IT Admins?", "acceptedAnswer": {"@type": "Answer", "text": "It starts a step-up consent prompt when a call needs a delegated Microsoft Graph permission nobody has consented to yet, and your user consent settings decide whether the user can approve it. It can also file a request for task-scoped access through Microsoft Entra Dynamic permissions, which is in preview, and filing one doesn't grant anything by itself. An admin can still consent for themselves, so for admin accounts I'd also deny request_access in the client."}},
    {"@type": "Question", "name": "Which AI clients can make changes through Microsoft MCP Server for IT Admins?", "acceptedAnswer": {"@type": "Answer", "text": "Microsoft lists Visual Studio Code, the GitHub Copilot app and CLI, Claude Code and ChatGPT as supported for writes. As of December 2026, Claude on claude.ai, desktop and mobile is listed as denied because it doesn't support elicitation. Writes need elicitation on MCP protocol version 2026-07-28."}},
    {"@type": "Question", "name": "When does the /enterprise MCP endpoint stop working?", "acceptedAnswer": {"@type": "Answer", "text": "No date as of December 2026. Microsoft MCP Server for Enterprise, at https://mcp.svc.cloud.microsoft/enterprise, is deprecated, and Microsoft says it keeps working for a few months while you move clients to /admin."}}
  ]
}
</script>

---

*Written from Microsoft's documentation on 5 December 2026 and updated on 11 December 2026, after Microsoft changed its setup guidance (required permissions, `request_access` and how clients register). I hadn't tested the server when I wrote this. On 14 December 2026 I added links to my [lab test](mcp-server-approved-write-graph-403.md), which I ran after both versions of this post. The script here has only run against mocked responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or any other company named here. Microsoft, Microsoft Entra, Microsoft Entra ID, Microsoft Intune, Microsoft Graph, Microsoft Learn, PowerShell, Visual Studio Code, Copilot Studio, Microsoft Foundry, Microsoft Teams, Microsoft Tech Community and Work IQ are trademarks of the Microsoft group of companies. GitHub and GitHub Copilot are trademarks of GitHub, Inc. Claude and Claude Code are trademarks of Anthropic. ChatGPT is a trademark of OpenAI. Other names belong to their owners.*
