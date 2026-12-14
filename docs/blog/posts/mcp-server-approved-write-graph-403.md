---
title: "MCP Server for IT Admins: I approved a write, Graph said 403"
title_suffix: false
description: "I tested Microsoft MCP Server for IT Admins with read-only consent. I approved a write, Graph still returned 403, and the agent was pointed to request_access."
date:
  created: 2026-12-14
slug: mcp-server-approved-write-graph-403
tested: lab
draft: false
comments: true
categories:
  - Behind the portal
  - Entra ID
tags:
  - Microsoft Entra
  - Microsoft Graph
  - MCP
  - Intune
---

# I approved an AI agent's write to Entra. Graph still said 403.

![Microsoft MCP Server for IT Admins lab test: I approved an AI agent's request to create a group, Graph returned 403 because the token only had read scopes, and the agent was pointed at request_access](../../assets/img/banners/mcp-server-approved-write-graph-403.webp){ .post-cover width="1200" height="630" fetchpriority=high }

I clicked Accept on a write request from an AI agent, in my own lab tenant, on purpose. Microsoft MCP Server for IT Admins sent the `POST /v1.0/groups` to Graph, and Graph refused it. Then, according to the agent, the server's error response pointed it at a way to ask for more access. That last part is why I'm writing this.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/mcp-server-approved-write-graph-403.html" title="Animation: in test 1 the Claude Code deny list blocks a POST to create a group before it leaves the PC. In test 2, with that rule removed, the server asks for approval, the request is approved once, and Microsoft Graph returns 403 Forbidden because the token only has read scopes. The group is never created." loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

Earlier this month I argued you should [start this server read-only](microsoft-mcp-server-it-admins.md), and admitted I hadn't tested it. This is the test.

## How I tested

- **When:** Sunday 13 and Monday 14 December 2026
- **Tenant:** a personal lab tenant with Microsoft 365 E5 trial licences, three test users and one Intune compliance policy
- **Client:** Claude Code v2.1.346 on Windows 11, with Claude Opus 5.5
- **Server:** `https://mcp.svc.cloud.microsoft/admin`
- **Signed in as:** the lab's Global Administrator, deliberately, because I'd guess that's who'll try this first in most tenants

I won't repeat the full setup. [LazyAdmin's walkthrough](https://lazyadmin.nl/office-365/entra-mcp-server/) and [Microsoft Learn](https://learn.microsoft.com/en-us/graph/mcp-server/get-started) cover it well. LazyAdmin's went up on 2 December, before Microsoft's 10 December update to the get-started page took `EntitlementMgmt-SubjectAccess.ReadWrite` off the required list, so you can skip that one now. Claude Code supports CIMD and doesn't strictly need its own app registration. I used one anyway, so I could choose the permissions myself.

My setup was one app registration with `MCP.Server.Access`, `User.Read` and read-only Graph permissions (`User.Read.All`, `Group.Read.All`, `Device.Read.All`, `Policy.Read.All`, `AuditLog.Read.All` and the two Intune `.Read.All` scopes), admin consent for exactly those, and sign-in limited to a pilot group.

In Claude Code I added the server to `.mcp.json` in one project folder, so it doesn't follow me into every other session:

```json
{
  "mcpServers": {
    "msadmin-lab": {
      "type": "http",
      "url": "https://mcp.svc.cloud.microsoft/admin",
      "oauth": { "clientId": "<your-client-id>", "callbackPort": 47613 }
    }
  }
}
```

The callback port started as 8765. Claude Code refused it because something else on my PC was already listening there. Entra ignores the port on localhost redirect URIs, so I picked another one and didn't have to touch the app registration, which has `http://localhost/callback` registered once, with no port.

## What the tool list shows

![Claude Code /mcp tool list for the msadmin-lab server: three read-only tools, Request Access marked open-world, and the PATCH, POST, DELETE and PUT tools marked destructive](../../assets/img/media/mcp-lab-tools.webp){ width="640" height="216" loading=lazy }

The server has eight tools. It labels three read-only, four destructive, and `request_access` open-world, with no read-only or destructive tag. Open the details of each one in `/mcp` before you write deny rules, because the rule needs the full name and the list shows display names. A wrong name fails silently: Claude Code's startup warning for unknown tool names skips names that contain `_`, and every MCP tool name does. Mine were `mcp__msadmin-lab__microsoft_graph_post` and so on.

The description of `request_access` surprised me. It tells the agent to call it when any tool or service returns 403 or access denied, and it names Azure, Kusto, Work IQ and Snowflake as examples. It has a `delegatedPermissions` parameter for asking for more Graph permissions after a 403. Microsoft's docs call it step-up consent for missing Graph permissions, plus Dynamic permissions requests in preview. The tool description goes further than that, and to me it reads like a general "get me more access" button.

## Reads first

I asked which account and tenant I was signed in as, who was in my test group, and which Intune compliance policies existed and where they were assigned. All three answers matched what I'd built. For the compliance question it also checked settings catalog policies on its own and said there were none, which I hadn't asked for but was right.

## Test 1: the client stopped it

My deny rules sit in `.claude/settings.json` in the same folder:

```json
{
  "permissions": {
    "deny": [
      "mcp__msadmin-lab__microsoft_graph_post",
      "mcp__msadmin-lab__microsoft_graph_put",
      "mcp__msadmin-lab__microsoft_graph_patch",
      "mcp__msadmin-lab__microsoft_graph_delete",
      "mcp__msadmin-lab__request_access"
    ]
  }
}
```

With those in place I asked it to create a security group called LAB-Test. Claude Code didn't call the tool. It said POST was denied in my settings and showed me the body it would have sent. The POST never reached Microsoft. Claude Code ships with no deny rules, so this only works if you add them yourself.

## Test 2: I approved it, Graph refused it

To see what sits behind the client, I copied the folder, removed only the POST rule, and asked again.

![The server's approval prompt: Microsoft Graph will be changed only if you accept, POST /v1.0/groups, with Only this request and This and similar requests options](../../assets/img/media/mcp-lab-approval.webp){ width="720" height="216" loading=lazy }

This time the server paused the call and asked me. The prompt read "Microsoft Graph will be changed only if you accept", showed `POST /v1.0/groups` with the request body folded underneath, and offered **Only this request** or **This and similar requests**. I chose **Only this request** and accepted.

![Graph 403 Authorization_RequestDenied for POST /v1.0/groups, with token scopes showing read permissions, MCP.Server.Access and sign-in scopes, and no write permission](../../assets/img/media/mcp-lab-403.webp){ width="1889" height="460" loading=lazy }

Graph came back with 403 Forbidden, `Authorization_RequestDenied`, "Insufficient privileges to complete the operation." My account is a Global Administrator, so it wasn't my role. The token had read scopes and nothing else, because that's all I'd consented to, and clicking Accept doesn't add any. LAB-Test was never created.

## The 403 came with a hint

Claude Code reported that the server's error response suggested calling `request_access`. Going by that report, the server answered a refused write by telling the agent how to ask for more access.

My prompt had told the agent not to request access, and it said it skipped the call for that reason. `request_access` was on my deny list too, but this run never put that rule to the test. With neither in place, I'd expect the next call to be an access request.

<div class="mermaid-live" markdown="0">
--8<-- "assets/diagrams/mcp-server-approved-write-graph-403.svg"
</div>

## Turning off user consent doesn't cover admins

My earlier post leaned on consent settings to stop `request_access`. For admin accounts that doesn't hold.

My lab tenant had the default user consent setting, which lets users consent to some apps themselves. I turned user consent off before testing, and you should too, because then an ordinary user can't approve new permissions for their agent.

But I was signed in as a Global Administrator, and that setting doesn't stop an admin from consenting. If `request_access` had run, I expect I could have approved the new permissions myself. So I'd rely on blocking `request_access` in the client. It stops the agent, but whoever runs the agent can still edit the file, as I did for test 2.

So my order is now:

1. Consent read-only Graph permissions. That's what stopped the write in test 2.
2. Block the write tools and `request_access` in the client.
3. Turn off user consent and limit sign-in to a pilot group.

I didn't test the other option, **This and similar requests**. The [Entra.Chat episode](https://entra.news/p/microsofts-mcp-server-for-it-admins) with Luca Spolidoro, who owns the server on the Microsoft Graph team, describes an option that approves similar operations for eight hours. The episode page doesn't use this label, so I'm assuming it's the same option. In a pilot I'd tell everyone to stick with **Only this request**.

## What I haven't tested

One client and one admin account. No VS Code, GitHub Copilot or claude.ai connector yet, no Intune device queries because the lab has no enrolled device, and no Microsoft Graph activity logs. I also didn't test a non-admin user, or what happens when `request_access` actually runs. The device test is next, once my Hyper-V VM is through Autopilot.

## Questions people ask

**Can Microsoft MCP Server for IT Admins make changes if I only consented read permissions?**
It didn't in my lab. I approved the server's prompt for a POST that creates a group, and Graph answered 403 Forbidden with Authorization_RequestDenied because the token had no write scope.

**How do I block the Microsoft MCP Server for IT Admins write tools in Claude Code?**
Put deny rules in `.claude/settings.json` as `mcp__<server>__<tool>`, where the server part is the name you gave it, for example `mcp__msadmin-lab__microsoft_graph_post`. Add the put, patch and delete tools and `request_access` too, and copy each full name from `/mcp`, since a typo blocks nothing and Claude Code won't warn you.

**What does request_access do in Microsoft MCP Server for IT Admins after a 403?**
It asks for extra delegated Graph permissions through step-up consent. In my test the agent reported that the server's error response suggested calling it, and the tool's description tells the agent to use it whenever a tool returns 403 or access denied.

**Does turning off user consent stop an AI agent on Microsoft MCP Server for IT Admins from getting more permissions?**
For ordinary users it mostly does, since they can't approve new permissions themselves, though with the admin consent workflow on they can ask an admin. Admins can consent anyway, so for admin accounts I'd also deny the server's `request_access` tool in the client.

**What does This and similar requests mean in the Microsoft MCP Server for IT Admins approval prompt?**
I haven't tested it. An Entra.Chat episode with the Microsoft Graph product manager who owns the server describes an option that approves similar operations for eight hours, and I'm assuming it's this one. I'd keep pilot users on Only this request.

## More in this series

- [Microsoft MCP Server for IT Admins is GA, and I'd start it read-only](microsoft-mcp-server-it-admins.md)
- [Entra local agents calling APIs as the user](entra-local-agent-call-apis.md)
- [Who's running Ollama on your fleet?](local-ai-agent-inventory.md)
- [The AI agent that can't touch your tenant](the-ai-agent-that-cant-touch-your-tenant.md)

## Sources

- [Get started with Microsoft MCP Server for IT Admins](https://learn.microsoft.com/en-us/graph/mcp-server/get-started), Microsoft Graph
- [Overview of Microsoft MCP Server for IT Admins](https://learn.microsoft.com/en-us/graph/mcp-server/overview), Microsoft Graph
- [Redirect URI (reply URL) best practices and limitations](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url), Microsoft identity platform
- [Connect Claude Code to tools via MCP](https://code.claude.com/docs/en/mcp) and [Configure permissions](https://code.claude.com/docs/en/permissions), Claude Code docs
- [How to Set Up Microsoft Entra MCP Server for IT Admins](https://lazyadmin.nl/office-365/entra-mcp-server/), Rudy Mens, LazyAdmin, 2 December 2026
- [Microsoft's MCP Server for IT Admins: Write Actions, CIMD and Dynamic Permissions, with Luca Spolidoro](https://entra.news/p/microsofts-mcp-server-for-it-admins), Merill Fernando, Entra.News, 9 December 2026

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "Can Microsoft MCP Server for IT Admins make changes if I only consented read permissions?", "acceptedAnswer": {"@type": "Answer", "text": "It didn't in my lab. I approved the server's prompt for a POST that creates a group, and Graph answered 403 Forbidden with Authorization_RequestDenied because the token had no write scope."}},
    {"@type": "Question", "name": "How do I block the Microsoft MCP Server for IT Admins write tools in Claude Code?", "acceptedAnswer": {"@type": "Answer", "text": "Put deny rules in .claude/settings.json as mcp__<server>__<tool>, where the server part is the name you gave it, for example mcp__msadmin-lab__microsoft_graph_post. Add the put, patch and delete tools and request_access too, and copy each full name from /mcp, since a typo blocks nothing and Claude Code won't warn you."}},
    {"@type": "Question", "name": "What does request_access do in Microsoft MCP Server for IT Admins after a 403?", "acceptedAnswer": {"@type": "Answer", "text": "It asks for extra delegated Graph permissions through step-up consent. In my test the agent reported that the server's error response suggested calling it, and the tool's description tells the agent to use it whenever a tool returns 403 or access denied."}},
    {"@type": "Question", "name": "Does turning off user consent stop an AI agent on Microsoft MCP Server for IT Admins from getting more permissions?", "acceptedAnswer": {"@type": "Answer", "text": "For ordinary users it mostly does, since they can't approve new permissions themselves, though with the admin consent workflow on they can ask an admin. Admins can consent anyway, so for admin accounts I'd also deny the server's request_access tool in the client."}},
    {"@type": "Question", "name": "What does This and similar requests mean in the Microsoft MCP Server for IT Admins approval prompt?", "acceptedAnswer": {"@type": "Answer", "text": "I haven't tested it. An Entra.Chat episode with the Microsoft Graph product manager who owns the server describes an option that approves similar operations for eight hours, and I'm assuming it's this one. I'd keep pilot users on Only this request."}}
  ]
}
</script>

---

*Tested in a personal lab tenant, 13 and 14 December 2026. Screenshots are from that session, with request IDs partly blurred. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft, Anthropic or any other company named here. Microsoft, Microsoft Entra, Microsoft Intune, Microsoft Graph, Microsoft 365, Microsoft Learn, Windows, Windows 11, Windows Autopilot, Hyper-V, Azure, Kusto, Visual Studio Code and Work IQ are trademarks of the Microsoft group of companies. GitHub and GitHub Copilot are trademarks of GitHub, Inc. Claude, Claude Code and Claude Opus are trademarks of Anthropic. Snowflake is a trademark of Snowflake Inc. Other names belong to their owners.*
