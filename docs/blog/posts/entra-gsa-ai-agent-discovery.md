---
title: "Entra Global Secure Access AI agent discovery preview"
title_suffix: false
description: "AI agent discovery in Entra Global Secure Access is in preview. What it finds, what local agents need (TLS inspection, Defender) and a read-only client check."
date:
  created: 2026-12-10
  updated: 2026-12-21
slug: entra-gsa-ai-agent-discovery
ga_watch: "Agent and agent risk discovery (Global Secure Access), public preview in the October 2026 Entra what's new"
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - Global Secure Access
  - AI agents
  - Defender for Endpoint
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7536693805782204416/"
---

# Global Secure Access can now list the AI agents on your network

![AI agent discovery in Microsoft Entra Global Secure Access, in public preview: an inventory of local agents, Copilot Studio agents and unclassified agentic traffic, built from traffic Global Secure Access already handles](../../assets/img/banners/entra-gsa-ai-agent-discovery.webp){ .post-cover width="1200" height="630" fetchpriority=high }

AI agent discovery went into public preview in Microsoft Entra Global Secure Access, and it's in the October 2026 Entra what's new. It builds a list of the AI agents your users run from the traffic Global Secure Access already handles, and shows who ran each one, on which device and where the traffic went. You'll find it in the Microsoft Entra admin center under **Global Secure Access** > **Agents** > **Discovered agents**.

The list is easy to open. Getting real local agent names into it is harder. That depends on TLS inspection and on Microsoft Defender, and I'd check both before anyone expects a full inventory.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/entra-gsa-ai-agent-discovery.html" title="Animation: with TLS inspection on, a known coding agent reaches the discovered agents list as a named local agent, while a custom script that matches no known agent type is listed as agentic traffic" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What it actually lists

It's an inventory built at the network level. If Global Secure Access already sits in your network path, Microsoft says discovery itself needs no new agents, sensors or endpoint changes. It only sees traffic that goes through Global Secure Access, though, and local agents only show up from devices running the Global Secure Access client.

Here's what you'll see in it:

- Shadow local agents: known agents from the agent catalog that aren't registered in your directory. Microsoft's examples of local agents include GitHub Copilot CLI, Cursor, Ollama Desktop and Claude Code.
- Cloud agents: agents that run in Microsoft Copilot Studio. They only appear once the Copilot Studio integration with Global Secure Access is on, and each one has its own agent ID.
- Agentic traffic, which Microsoft now also calls unclassified agents: traffic that behaves like an agent, such as calls to an MCP server or a large language model, but doesn't match a known agent type. That's how agents outside the Microsoft Agent 365 catalog can show up, including custom-built ones. It's the bucket I'd look at first.

Each row is an agent type. You get the platform (`clientPlatform` for a local agent, `aiAgentPlatform` for a cloud agent), whether Microsoft Agent 365 manages it, and the usual counts: transactions, users, devices, destinations, bytes sent and received, and first and last access. You can drill into users, devices or destinations. From a row you can also jump to the traffic logs filtered to that agent type, or download the whole list.

## Limits in the preview

- Local agent type discovery only works on Windows.
- There's an **Enable GSA Security Policies** option on the page, but network controls for agents come with Microsoft Agent 365.
- The what's new entry promises agents "and their risk", but the Global Secure Access docs don't show a risk column in the list. Risk does show up in Defender's local agent inventory: risk level, indicators and recommendations. That needs Microsoft 365 E7, or Microsoft Agent 365 with Defender for Endpoint Plan 2.
- I haven't seen a general availability date.

## Who it affects

Tenants that already send internet traffic through Microsoft Entra Internet Access, or plan to. It also lands on whoever gets asked which AI tools and MCP servers people use, usually the security team. If you already pull this from devices, my [read-only inventory of local AI tools](local-ai-agent-inventory.md) works from Intune data, and this adds the network side: where the traffic goes and how much of it there is.

Defender for Endpoint has its own local AI agent discovery on the device, and Agent 365 is where the two lists come together. Intune has a separate preview that can mark devices with unapproved agents noncompliant, which I covered in my [Ignite 2026 GA and preview list](ignite-2026-ga-vs-preview.md). What a local agent can do once it's running is another question, and I looked at it in [local agents calling APIs as the signed-in user](entra-local-agent-call-apis.md).

## Check this first

1. **TLS inspection.** Local agent discovery needs the Internet Access traffic forwarding profile and TLS inspection turned on. If you haven't rolled out TLS inspection, that's the real project, and it's the step I'd expect to take longest. Plan the certificate rollout and talk to your privacy team and works council first.
2. **Client version.** For local agent type discovery, Windows devices need Global Secure Access client 2.34.222.0 or later. The script below shows what you have.
3. **Defender.** For local agent type discovery, devices need Microsoft Defender Antivirus platform 4.18.26090.9 (2609) or later and have to meet Defender's prerequisites for local AI agent discovery. Those include the commercial cloud, a Defender for Endpoint Plan 2 licence, onboarded devices, and Defender Antivirus in active mode with real-time protection on. The one exception is the VS Code extension inventory on Windows and macOS, which works without active mode, but MCP server discovery still needs it. Linux and WSL devices can be discovered too, in preview. Microsoft doesn't spell out what happens on a device that misses them. My reading is that it won't get named local agent types, though its traffic can still appear as agentic traffic. Test that on a couple of devices first.
4. **Licence.** You need a Global Secure Access licence. You can get Microsoft Entra Internet Access on its own or as part of the Microsoft Entra Suite. Entra ID P1 or P2 includes Microsoft Entra Internet Access for Microsoft services, and because the prerequisite names the Internet Access profile, I wouldn't assume P1 or P2 alone covers local agent discovery. Check the licensing overview against what your tenant holds.
5. **Who can see it.** The Global Secure Access Log Reader role is enough to view the list, and the details show user principal names and device IDs. Sort out who holds that role before people start browsing the list.
6. **Copilot Studio.** Cloud agents only appear with the Copilot Studio integration on. Decide whether you want them in the same view as local tools.

On the device side, Defender can list an agent just because it saw the process running. An entry doesn't prove anyone actually used the agent or reached the AI service.

## Which client versions you're running

The script lists every Global Secure Access client version Intune has detected on Windows, with the number of devices on each, and flags versions below 2.34.222.0. It only reads. It needs `DeviceManagementManagedDevices.Read.All` and an active Intune licence in the tenant.

```powershell
# Read-only. Global Secure Access client versions that Intune has detected on Windows,
# flagged against 2.34.222.0, the minimum for local agent type discovery.
Connect-MgGraph -Scopes 'DeviceManagementManagedDevices.Read.All' -NoWelcome
$min = [version]'2.34.222.0'

$rows = foreach ($app in Get-MgDeviceManagementDetectedApp -All) {
    if ($app.Platform -ne 'windows' -or $app.DisplayName -notlike '*Global Secure Access*') { continue }
    $v = $null
    $parsed = [version]::TryParse("$($app.Version)", [ref]$v)
    [pscustomobject]@{
        App          = $app.DisplayName
        Version      = $app.Version
        Devices      = $app.DeviceCount
        MeetsMinimum = if ($parsed) { $v -ge $min } else { 'unknown' }
        SortKey      = if ($parsed) { $v } else { [version]'0.0' }   # sort 2.4 before 2.34
    }
}

if (-not $rows) {
    'Intune has not detected a Global Secure Access client on any Windows device.'
} else {
    $rows | Sort-Object App, SortKey |
        Format-Table App, Version, Devices, MeetsMinimum -AutoSize
    $below = ($rows | Where-Object { $_.MeetsMinimum -eq $false } | Measure-Object Devices -Sum).Sum
    "Devices on a version below $($min): $([int]$below)"
}
```

I guessed at the app name. Check the exact name under **Apps** > **Monitor** > **Discovered apps** first and change the `-notlike` pattern if yours differs. A device that reports two versions counts once for each. If you see `unknown`, the version string didn't parse, and that row needs a look by hand.

I ran it against mocked Graph responses, including no client at all, an unparseable version and versions on both sides of the minimum. I haven't run it in a live tenant. Start in a lab.

## Questions people ask

**What is AI agent discovery in Global Secure Access?**
A list of the AI agents on your network, built from traffic Global Secure Access already sees. It's in public preview and covers local tools like Cursor or Claude Code, Copilot Studio agents, and agent-like traffic it can't name.

**Does AI agent discovery need TLS inspection?**
Yes, for local agents. Discovering them needs the Global Secure Access client, the Internet Access traffic forwarding profile and TLS inspection.

**What licence does AI agent discovery need?**
You need a Global Secure Access licence. Local agents also need the Internet Access traffic forwarding profile, part of Microsoft Entra Internet Access, which comes standalone or in the Microsoft Entra Suite. I wouldn't assume Entra ID P1 or P2 alone covers it. For named agent types, devices have to meet Defender's prerequisites too, Plan 2 included.

**Does it need Microsoft Defender for Endpoint?**
For named local agent types, yes. Windows devices need Defender Antivirus platform 4.18.26090.9 or later, running in active mode with real-time protection on, and they have to be onboarded to Defender for Endpoint with a Plan 2 licence in the commercial cloud.

**Does it work on macOS?**
Not for local agent types. That part is Windows only in the preview.

**Can it block an AI agent?**
Not in the preview on its own. Network controls for agents come with Microsoft Agent 365.

## Sources

- [What's new in Microsoft Entra, October 2026: Public Preview - Agent and agent risk discovery](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new), Microsoft Learn
- [AI agent discovery in Global Secure Access (preview)](https://learn.microsoft.com/en-us/entra/global-secure-access/concept-ai-agent-discovery), Microsoft Learn
- [Discover local AI agents with Microsoft Defender for Endpoint](https://learn.microsoft.com/en-us/defender-endpoint/discover-local-ai-agents), Microsoft Learn
- [What is Global Secure Access?](https://learn.microsoft.com/en-us/entra/global-secure-access/overview-what-is-global-secure-access), licensing overview, Microsoft Learn
- [List detectedApps](https://learn.microsoft.com/en-us/graph/api/intune-devices-detectedapp-list?view=graph-rest-1.0), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is AI agent discovery in Global Secure Access?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "A list of the AI agents on your network, built from traffic Global Secure Access already sees. It's in public preview and covers local tools like Cursor or Claude Code, Copilot Studio agents, and agent-like traffic it can't name."
      }
    },
    {
      "@type": "Question",
      "name": "Does AI agent discovery need TLS inspection?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, for local agents. Discovering them needs the Global Secure Access client, the Internet Access traffic forwarding profile and TLS inspection."
      }
    },
    {
      "@type": "Question",
      "name": "What licence does AI agent discovery need?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "You need a Global Secure Access licence. Local agents also need the Internet Access traffic forwarding profile, part of Microsoft Entra Internet Access, which comes standalone or in the Microsoft Entra Suite. I wouldn't assume Entra ID P1 or P2 alone covers it. For named agent types, devices have to meet Defender's prerequisites too, Plan 2 included."
      }
    },
    {
      "@type": "Question",
      "name": "Does it need Microsoft Defender for Endpoint?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "For named local agent types, yes. Windows devices need Defender Antivirus platform 4.18.26090.9 or later, running in active mode with real-time protection on, and they have to be onboarded to Defender for Endpoint with a Plan 2 licence in the commercial cloud."
      }
    },
    {
      "@type": "Question",
      "name": "Does it work on macOS?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not for local agent types. That part is Windows only in the preview."
      }
    },
    {
      "@type": "Question",
      "name": "Can it block an AI agent?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Not in the preview on its own. Network controls for agents come with Microsoft Agent 365."
      }
    }
  ]
}
</script>

---

*Written from Microsoft Learn on 10 December 2026. AI agent discovery is a public preview, and I haven't switched it on in a tenant. The script ran only against mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft or any agent vendor named here. Microsoft, Microsoft Entra, Microsoft Defender, Microsoft Copilot Studio, Intune and PowerShell are trademarks of the Microsoft group of companies. Other product names are trademarks of their owners.*
