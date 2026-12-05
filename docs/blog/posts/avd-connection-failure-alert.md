---
title: "AVD connection failure alert in Log Analytics"
description: "A read-only Log Analytics alert on WVDErrors that emails the AVD admins when sessions fail with no healthy session host or a file sharing violation."
date:
  created: 2026-08-03
  updated: 2026-12-05
slug: when-avd-wont-connect-alerting-before-the-tickets
draft: false
comments: true
categories:
  - Monitoring and alerting
tags:
  - Azure Virtual Desktop
  - Log Analytics
  - Azure Monitor
---

# When AVD won't connect: alerting on the failure before the tickets

![Cover: catching Azure Virtual Desktop connection failures from Log Analytics and emailing the admins](../../assets/img/banners/avd-connection-failure-alert.webp){ .post-cover width="1200" height="630" fetchpriority=high }

When Azure Virtual Desktop stops letting people in, you usually find out from a wave of "I can't connect" tickets, about twenty minutes after it started. The failure was already in the `WVDErrors` table in Log Analytics when it happened, so I set up an alert rule on it that checks for `ConnectionFailedNoHealthyRdshAvailable` and `ERROR_SHARING_VIOLATION` every few minutes and emails the AVD admins with the host pool, machine and user. It only reads the logs, and it's a first version, kept simple on purpose.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/avd-connection-failure-alert.html" title="Animated: AVD failures found from the ticket wave, versus an alert that fires from the logs first" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

!!! success "The payoff"
    Without it, you learn about an AVD outage from a wave of tickets about **20 minutes** in; with it, the
    alert fires at the **first failure**. On a busy host pool that's the difference between a ~20-minute
    blind window, with dozens of tickets and users stuck, and a **near-zero time-to-know**, where you fix it
    before the queue forms. *(Illustrative.)*

!!! tip "The short version"
    A scheduled **Log Analytics alert rule** runs a short KQL query against `WVDErrors` every few
    minutes. If it sees `ERROR_SHARING_VIOLATION` or `ConnectionFailedNoHealthyRdshAvailable`, it fires
    a **Critical** alert to an action group that emails the AVD admins, with the host pool, machine and
    user already extracted. It only **reads** the logs; it changes nothing.

## Why alert on ConnectionFailedNoHealthyRdshAvailable and ERROR_SHARING_VIOLATION

Not every AVD error means users are blocked. These two do, and they're the ones worth waking someone for:

- **`ConnectionFailedNoHealthyRdshAvailable`**: the connection broker couldn't find a healthy session host to place the user on. When this shows up, people are being turned away at the door, because there's no capacity, the hosts are drained or they're failing their health check.
- **`ERROR_SHARING_VIOLATION`**: a file/profile sharing violation, classically FSLogix profile-container contention. This one hits specific users mid-login while everyone else looks fine.

Alerting only on these keeps the signal high. You don't get an email for every transient blip, only for the two conditions that generate tickets.

## The query

The whole detector is a few lines of KQL. It filters to the two error symbols, pulls the **machine name** out of the message text and the **host pool** out of the resource ID, and projects a tidy row per failure:

```kusto
WVDErrors
| where CodeSymbolic contains "ERROR_SHARING_VIOLATION"
    or Message contains "ERROR_SHARING_VIOLATION"          // Win32 code 32 can land in Message, not CodeSymbolic
    or CodeSymbolic contains "ConnectionFailedNoHealthyRdshAvailable"
| extend MachineName  = extract("'(.*?)'", 1, Message)      // machine name out of the message text
| extend HostPoolName = extract(@"(?i)hostpools/([^/]+)", 1, _ResourceId)  // host pool out of the resource id
| project TimeGenerated, HostPoolName, MachineName, UserName, CodeSymbolic
```

The two `extract()` calls are the useful part. The fired alert already says which host pool, machine and user it's about, so whoever gets the email can act without digging through logs first. The `(?i)` keeps the host pool match working if a resource ID comes through in upper case.

`UserName` is personal data, so think about where the email lands. If alerts go to a shared mailbox or a ticketing system, I'd drop `UserName` from the `project` line and look the user up in the logs when you need it.

## How it works: a read-only alert

<div class="mermaid-live" markdown="0">
--8<-- "assets/diagrams/avd-connection-failure-alert.svg"
</div>

Wire the query into a **Log Analytics scheduled query alert** (Azure Monitor): scope it to your AVD Log Analytics workspace, set the condition to **table rows > 0** to catch every failure (raise it, say `> 1`, or a count over a window, if a busy tenant makes it chatty), evaluate every few minutes, severity **Critical**, and point it at an **action group** that emails your AVD admin distribution list. That's the only moving part. The session hosts already log the errors and Azure Monitor runs the query, the alert itself only tells you.

!!! warning "Verify before you trust it"
    The `WVDErrors` table only exists if your AVD **diagnostic settings** send the *Errors* category to the workspace, so confirm that first or the
    alert will never fire. (The *Connections* category fills a different table, `WVDConnections`.) Confirm the two symbols match your
    data, too: `ConnectionFailedNoHealthyRdshAvailable` is a `CodeSymbolic` value, but
    `ERROR_SHARING_VIOLATION` is a Win32 error (code 32) that can surface in the **`Message`** rather
    than `CodeSymbolic`, which is why the query matches it on **both** fields. The `extract()` patterns
    depend on the **shape of the message text and resource ID**, which can change; validate them against
    a few real rows in *Logs* first. And tune the **threshold and frequency**: `rows > 0` catches every
    occurrence, raise it (`> 1`, or a count over a window) if a busy tenant makes it chatty.

## Set it up, step by step

Four steps, all in the Azure portal. Nothing here changes your AVD environment, and the alert itself only ever reads the logs.

1. **Send AVD errors to a workspace.** On your **AVD host pool > Diagnostic settings > Add diagnostic setting**, tick the **Errors** category (that's the one that fills the `WVDErrors` table) and send it to your **Log Analytics workspace**. Repeat for any other host pools you want covered. Give it a few minutes, then open **Logs** and run the query above to confirm rows are landing.
2. **Create the action group (who gets emailed).** In **Azure Monitor > Alerts > Action groups > Create**, add an **Email** action pointing at your AVD-admin distribution list, and name it something like `ag-avd-admins`. This is the "email the admins" half of the alert.
3. **Create the scheduled query alert rule.** In **Azure Monitor > Alerts > Create > Alert rule**:
    - **Scope**: your AVD Log Analytics workspace.
    - **Condition**: **Custom log search**, and paste the KQL from above.
    - **Measurement**: *Table rows*.
    - **Alert logic**: *Number of results* **greater than 0** (raise it later if a busy tenant makes it chatty).
    - **Evaluation**: check every **5 minutes** over a 5 to 10 minute window.
    - **Severity**: **Critical** (Sev 0 or 1), because this means users are blocked.
    - **Actions**: select the `ag-avd-admins` group from step 2.
    - **Details**: name it e.g. `WVD-ConnectionFailure`, pick a resource group, and **Create**.
4. **Test before you trust it.** Point the query at a window you know had failures (or temporarily loosen the filter), confirm the email arrives with the host pool, machine and user already filled in, then set the threshold back to `> 0`.

## Gotchas from the lab

- **`contains` is broad on purpose, but check it.** `CodeSymbolic contains` matches substrings, fine
  here, but confirm you're not swallowing an unrelated symbol that happens to share the text.
- **No data is not the same as no errors.** If diagnostics break or the workspace stops ingesting, the
  query returns nothing and the alert stays quiet. A silent alert can mean "all healthy" *or* "I've
  gone blind." Pair it with a heartbeat check on ingestion.
- **It tells you, it doesn't fix.** Deliberately. The alert's job is to shorten the gap between "sessions
  are failing" and "a human knows"; the remediation (scale, drain, restart, FSLogix cleanup) stays a
  human decision.
- **Room to grow.** Deduping repeated alerts, correlating by host pool and enriching with host health
  are all next versions. I'd rather ship the simple one that works than a clever one that never gets
  finished.

## Reproduce it yourself

The four steps above are the whole recipe. There are no portal screenshots because the KQL and the
rule settings are what matter, and they're yours to point at your own workspace. Validate the query in
**Logs** first so you can see the shape of the results, then build the rule around it and test with a
low threshold before you set it live.

## FAQ

**Does this change anything in my AVD environment?** No. It's a read-only Log Analytics alert, all it does is query logs and send an email. Fixing whatever broke is still up to you.

**Why alert on only two errors?** They're the two that actually mean users are being blocked (no healthy host, or a profile sharing violation). Alerting narrowly keeps the signal high and the noise low.

**What if the alert never fires?** Check that AVD diagnostic settings are sending errors to the workspace, because without `WVDErrors` data there's nothing to match. Pair it with an ingestion heartbeat so you know silence really means healthy.

## More in this series

- [Where Autopilot actually breaks](autopilot-operations.md)

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Does this change anything in my AVD environment?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. It's a read-only Log Analytics alert, all it does is query logs and send an email. Fixing whatever broke is still up to you."
      }
    },
    {
      "@type": "Question",
      "name": "Why alert on only two errors?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "They're the two that actually mean users are being blocked (no healthy host, or a profile sharing violation). Alerting narrowly keeps the signal high and the noise low."
      }
    },
    {
      "@type": "Question",
      "name": "What if the alert never fires?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Check that AVD diagnostic settings are sending errors to the workspace, because without WVDErrors data there's nothing to match. Pair it with an ingestion heartbeat so you know silence really means healthy."
      }
    }
  ]
}
</script>

## Related

- :material-script-text: **The query**: [AVD Connection-Failure Alert](../../scripts/avd-connection-failure-alert.md)
- :material-robot-outline: **The capstone**: [The read-only AI agent that can't touch your tenant](the-ai-agent-that-cant-touch-your-tenant.md)


## References, Microsoft documentation

The Microsoft Learn documentation behind this one, if you want to go to the source:

- **AVD diagnostics**: [Azure Virtual Desktop diagnostics with Log Analytics](https://learn.microsoft.com/en-us/azure/virtual-desktop/diagnostics-log-analytics), send AVD diagnostics to a workspace
- **WVDErrors table**: [Azure Monitor Logs reference, WVDErrors](https://learn.microsoft.com/en-us/azure/azure-monitor/reference/tables/wvderrors), the schema for connection-error records
- **AVD Insights**: [Enable Insights to monitor Azure Virtual Desktop](https://learn.microsoft.com/en-us/azure/virtual-desktop/insights), monitoring AVD connections and errors
- **Log search alert rules**: [Create Azure Monitor log search alert rules](https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/alerts-create-log-alert-rule), creating the scheduled query alert
- **Action groups**: [Create and manage action groups](https://learn.microsoft.com/en-us/azure/azure-monitor/alerts/action-groups), emailing admins when it fires
- **KQL**: [Kusto Query Language (KQL) overview](https://learn.microsoft.com/en-us/kusto/query/), the query language behind the alert

---

*Examples use synthetic data from a personal lab, no real tenant, users, or devices. Independent
content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Azure, Azure Virtual
Desktop and Azure Monitor are trademarks of the Microsoft group of companies.*
