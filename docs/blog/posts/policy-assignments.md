---
title: "Intune policy assignments at scale: map every target"
slug: every-policy-every-target-the-assignment-map-intune-wont-draw-for-you
description: "Map Intune policies and profiles to every group they target, with dynamic rules and assignments to deleted groups, in one read-only Power BI report."
date: 2026-05-25
draft: false
comments: true
categories:
  - Behind the portal
  - Power BI
tags:
  - PowerShell
  - Intune
  - Microsoft Graph
  - Azure Automation
  - Power BI
---

# Every policy, every target: the assignment map Intune won't draw for you

![Cover: mapping every Intune policy to every target group, dynamic and broken alike](../../assets/img/banners/policy-assignments.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Someone asks which policies hit a particular dynamic group, or whether anything still targets a group that was deleted, and Intune can't tell you, it only shows assignments one policy at a time. This read-only collector walks every compliance policy, configuration profile, Settings Catalog policy, endpoint security intent and ADMX template, resolves each target group, flags the dynamic and deleted ones, and writes it all into one table for Power BI.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/policy-assignments.html" title="Animation: a read-only collector resolves every policy target, a policy aimed at a dynamic group lands in the Power BI table with its rule, and one aimed at a group that no longer exists is still listed, flagged as deleted or missing" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

!!! success "The payoff"
    Tracing which groups a policy actually targets means opening each policy one at a time. The assignment map draws every policy-to-group link at once, and surfaces targets still pointing at deleted groups you'd otherwise never notice until something breaks.

!!! tip "The short version"
    Intune shows assignments one policy at a time. This scheduled, read-only collector walks every **compliance policy, configuration profile, Settings Catalog policy, endpoint-security intent and ADMX template**, resolves every target group (static or dynamic), flags broken and dynamic targets, and writes one flat assignment table, **no write access, no live tenant in the report.**

## Why the portal doesn't hand you this

- **It's per-policy, never fleet-wide.** You can see what a single profile targets, but not "every policy hitting the *Sales-Dynamic* group", or "every assignment pointing at a deleted group".
- **Dynamic groups hide their logic.** A policy assigned to a dynamic group tells you nothing about the *rule* that decides membership. That lives in Entra, on the group.
- **Broken targets are invisible.** Assign a policy, delete the target group later, and the assignment quietly points at nothing. The console won't surface it; your table will.

## What's different about this report

One row per **policy and target pair**, with the policy type, whether it's an **Include or Exclude** assignment (the assignment *mode*, not to be confused with app "intent"), the target type (group / All Devices / All Users), whether the group is **dynamic**, and the group's **status** (`Active` or `DeletedOrMissing`). That's the coverage-and-gaps view the console can't assemble.

For example, a single row might read **Win-Compliance-Baseline | Exclude | Sales-Dynamic (dynamic) | Active**, which tells you at a glance that your compliance baseline is *excluding* a live dynamic group. Another might read **BitLocker-Config | Include | (the group's ID) | DeletedOrMissing**, an assignment that points at nothing. Neither is visible from any single policy blade.

## How it works: a read-only collector

<div class="mermaid-live" markdown="0">
--8<-- "assets/diagrams/policy-assignments.svg"
</div>

The read-only Graph roles are all `.Read.All`: `DeviceManagementConfiguration.Read.All` for the policies and assignments, and `Group.Read.All` / `Directory.Read.All` for the group metadata and dynamic rules. Nothing writes.

!!! warning "Verify before you trust it"
    Assignment shapes differ by policy type, and some newer policy types live on Graph's **beta** endpoint, so confirm each type resolves in your **own lab tenant** and pin to `/v1.0` where you can. Every figure in the screenshots is **synthetic lab data** (`@contoso.com`).

## The Power BI report

Because the runbook already resolved every group, the Power BI side is a coverage map: assignments by policy type, by assignment mode (Include / Exclude), by target type, and a table you can filter down to any single broken or dynamic target.

![Power BI report: assignments by policy type, by Include/Exclude mode and by target type, with broken and dynamic targets flagged (synthetic lab data)](../../assets/img/policy-assignments-report.webp){ .kk-zoom loading=lazy width="1512" height="880" }

*Template + build kit on the **[Policy Assignments report page](../../powerbi/policy-assignments-report.md)**.*


## Set it up, step by step

You don't build this one from scratch. Every collector shares the same read-only plumbing, so you set that up **once**, and after that adding this report is about a five-minute job.

1. **Stand up the collection layer (once).** Follow **[Setting up the collection layer](../../projects/zero-access-agent/azure-automation-setup.md)**: an Azure Automation account, a system-assigned **Managed Identity** (no secrets, no app registration), and a storage account for the CSV snapshots. You only do this once, however many collectors you end up running.
2. **Grant this collector's read-only scopes.** In that guide's role-assignment step, add the scopes this one needs, `DeviceManagementConfiguration.Read.All`, `Directory.Read.All` and `Group.Read.All`. Every one ends in `.Read.All`: it reads, and never writes to your tenant. (Running more than one collector? Scopes are **additive**: add the new ones, don't replace what's already granted.)
3. **Import the script as a runbook.** Take **[the script](../../scripts/policy-assignments.md)**, import it into the Automation Account as a PowerShell 7 runbook, and publish it.
4. **Schedule it.** Attach a daily (or weekly) schedule the same way the setup guide shows. It then runs unattended, dropping a dated CSV into your `root/` container each time.
5. **Point Power BI at the CSV.** Open the **[report template](../../powerbi/policy-assignments-report.md)** in Power BI Desktop and start with the bundled **synthetic sample**, so you can build the whole thing before touching real data. To switch to live data, use **Get Data > Azure Blob Storage** and point it at the dated CSV in your `root/` container (the setup guide has the storage account and connection details). Refresh, and that's your dashboard.

There are no secrets or app registrations, and nothing here can change your tenant. It's a scheduled read and a CSV for Power BI.

## Gotchas from the lab

- **Exclude assignments matter as much as includes.** An Exclude on a big group can silently gut a policy's reach, so slice on the Include / Exclude mode to catch it.
- **"All Devices" is not a group.** It targets everything with no membership rule; treat it as its own target type, not a group lookup.
- **A missing target is a finding.** `DeletedOrMissing` in the status column is an assignment doing nothing. Clean it up.

## Reproduce it yourself

The [synthetic fleet generator](../../scripts/synthetic-fleet.md) can emit a realistic, entirely
fictional `PolicyAssignments.csv` so you can build and demo the whole report before pointing it at real data.

## FAQ

**Does it change any assignments?** No, it only reads policies, assignments and group metadata (`.Read.All`) and writes a CSV.

**How do I find Intune assignments pointing at deleted groups?** Look for `DeletedOrMissing` in the status column. Usually the target group was deleted later, but a group the collector couldn't read lands there too, so check the run's warnings. If the group really is gone, the assignment targets nobody and the portal doesn't show it.

**Does it resolve dynamic group rules?** Yes, it pulls each group's dynamic membership rule and status, so you can see what actually decides membership.

## More in this series

- [Which setting actually failed?](noncompliant-devices.md)
- [One row per device](inventory-all-devices.md)
- [Who's missing an Intune license?](license-compliance.md)
- [The devices no one owns anymore](device-hygiene.md)

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Does it change any assignments?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No, it only reads policies, assignments and group metadata (.Read.All) and writes a CSV."
      }
    },
    {
      "@type": "Question",
      "name": "How do I find Intune assignments pointing at deleted groups?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Look for DeletedOrMissing in the status column. Usually the target group was deleted later, but a group the collector couldn't read lands there too, so check the run's warnings. If the group really is gone, the assignment targets nobody and the portal doesn't show it."
      }
    },
    {
      "@type": "Question",
      "name": "Does it resolve dynamic group rules?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, it pulls each group's dynamic membership rule and status, so you can see what actually decides membership."
      }
    }
  ]
}
</script>

## Related

- :material-script-text: **The script**: [Policy Assignments](../../scripts/policy-assignments.md)
- :material-chart-box: **The report + template**: [Policy Assignments report](../../powerbi/policy-assignments-report.md)
- :material-shield-lock: **The bigger picture**: [Zero-Access Agent](../../projects/zero-access-agent/index.md)
- :material-robot-outline: **The capstone**: [The read-only AI agent that can't touch your tenant](the-ai-agent-that-cant-touch-your-tenant.md)


## References, Microsoft documentation

The Microsoft Learn documentation behind this one, if you want to go to the source:

- **Assign device profiles**: [Assign device profiles in Microsoft Intune](https://learn.microsoft.com/en-us/intune/device-configuration/assign-device-profile), how Intune assigns profiles to groups
- **Include/exclude assignments**: [Include and exclude assignments in Microsoft Intune](https://learn.microsoft.com/en-us/intune/app-management/deployment/configure-assignment-scope), the include/exclude group model
- **Assignment filters**: [Create assignment filters in Microsoft Intune](https://learn.microsoft.com/en-us/intune/fundamentals/filters/overview), narrowing targets with filters
- **List assignments (Graph)**: [List deviceConfigurationAssignments](https://learn.microsoft.com/en-us/graph/api/intune-deviceconfig-deviceconfigurationassignment-list?view=graph-rest-1.0), reading assignments from Graph
- **Assignment resource (Graph)**: [Get deviceConfigurationAssignment](https://learn.microsoft.com/en-us/graph/api/intune-deviceconfig-deviceconfigurationassignment-get?view=graph-rest-1.0), the assignment object and its target

---

*Screenshots use synthetic data from a personal lab, no real tenant, users, or devices. Independent
content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Intune, Entra,
Microsoft Graph, Azure, Defender and Power BI are trademarks of the Microsoft group of companies.*
