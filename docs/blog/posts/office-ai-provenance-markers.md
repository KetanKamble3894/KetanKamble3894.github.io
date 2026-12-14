---
title: "MC1575972: Office AI text provenance markers for admins"
title_suffix: false
description: "MC1575972 adds a hidden AI text provenance marker to Word, Excel and PowerPoint files made or edited with AI. What it proves, what it doesn't, what to check."
date: 2026-12-03
slug: office-ai-text-provenance-markers-mc1575972
draft: false
comments: true
categories:
  - Microsoft changes
  - AI
tags:
  - Microsoft 365 Copilot
  - Office
  - Compliance
  - PowerShell
linkedin: "https://www.linkedin.com/feed/update/urn:li:activity:7534258689935945728/"
---

# Office files are getting a hidden AI provenance marker

![A hidden AI provenance marker is built to stay in an Office file through co-authoring in Microsoft 365 apps but doesn't prove who wrote what](../../assets/img/banners/office-ai-provenance-markers.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Word, Excel and PowerPoint files created or edited with AI help can now carry a hidden AI provenance marker, a GUID in a new XML part. The worldwide rollout began in mid-November 2026 and Microsoft expects it to finish in December, with Current Channel first and other channels on their usual release schedules (MC1575972).

Someone in legal or HR is going to ask whether a document "was written by Copilot". No admin action is needed, but I'd still get legal and HR to agree on what a marker means and what it doesn't. Once a marker has been waved around in a meeting, it's too late.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/office-ai-provenance-markers.html" title="Animation: an AI-assisted Word file goes through editing and co-authoring in Microsoft 365 apps with its provenance marker intact, then gets converted to another format and can lose it" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## Where the provenance lives

Microsoft adds provenance in layers, and none of these layers puts a visible label on text or Office files. They're meant to be read by software.

| Layer | Applies to | Limits |
| --- | --- | --- |
| C2PA content credentials (signed metadata) | Word, Excel or PowerPoint files created in the Copilot app and not altered by a user | May not survive editing or co-authoring |
| Office provenance marker (a GUID in a new XML part) | Word, Excel and PowerPoint files created or edited with AI help | Doesn't say which parts AI wrote |
| AI-generated text watermark (not visible) | Text a model generates, including Copilot chat answers and text it writes into documents | You can't spot it by eye. The model provider's detection tooling can confirm it |

The Office marker is built to stay with the file through edits and co-authoring in Microsoft 365 apps, even after the C2PA credentials are gone. It can still be lost or altered if someone rewrites the text, converts the file, or saves it in an app that drops the metadata.

## What a marker means

A marker means some content in the file, or the file itself, was created or edited with AI help. It doesn't mean AI wrote all of it, and it isn't a record of who wrote each part. It also says nothing about whether the content is accurate. Checking AI output is still on you. It's easier when the AI tells you what it read. My [AI agent for Intune](the-ai-agent-that-cant-touch-your-tenant.md) answers only from dated, read-only snapshots, and every answer names the report and the snapshot date, so you can check it against the same data.

I wouldn't treat a missing marker as proof that a person wrote the file either. A conversion or a rewrite can strip it.

I couldn't find a setting to turn text markers off on Microsoft's provenance or watermark pages, and neither page covers older files that haven't had a new AI-assisted edit.

## Where the questions will come from

These questions will probably land on you first. Legal, HR, audit and records teams are the ones likely to want a marker as evidence, so they need to hear its limits from you early. Microsoft says it supports transparency requirements for AI-generated and altered text, including those under Article 50 of the EU AI Act. I'd leave what that means for your organisation to your legal team.

## What to sort out now

1. Check which update channels your users are on, so you know who gets the marker first.
2. Look at your AI use policy. If it says anything about labelling AI-written content, make sure it doesn't promise more than the marker shows. If the policy also covers which AI tools people can run, my [local AI tool inventory](local-ai-agent-inventory.md) shows what's installed on devices. For agents in network traffic there's [AI agent discovery in Global Secure Access](entra-gsa-ai-agent-discovery.md), which is still in preview.
3. List the workflows that convert documents or strip metadata, and decide whether losing the marker there matters.
4. Don't mix this up with the Cloud Policy setting "Include a watermark when content from Microsoft 365 is generated or altered by AI". That one puts visible or audio watermarks on video and audio files. It doesn't apply to images, and Microsoft's page doesn't mention text.

## Comparing two files yourself

With no part name to search for, the most you can do is compare a file made without AI against one Copilot helped with. Office files are zip archives underneath. The script below opens two of them and lists the parts only one has, without writing to either. Use copies of test files with no password or encryption. A password-encrypted file won't open as a plain zip.

```powershell
# Opens two Office files read-only and lists the parts only one of them has.
param(
    [string]$Baseline  = 'C:\Lab\no-ai.docx',
    [string]$Candidate = 'C:\Lab\with-copilot.docx'
)
Add-Type -AssemblyName System.IO.Compression.FileSystem   # needed on Windows PowerShell 5.1

function Get-OfficePart([string]$Path) {
    $zip = [System.IO.Compression.ZipFile]::OpenRead($Path)
    try   { $zip.Entries | ForEach-Object { $_.FullName } }
    finally { $zip.Dispose() }
}

$base = @(Get-OfficePart $Baseline)
$cand = @(Get-OfficePart $Candidate)

Compare-Object -ReferenceObject $base -DifferenceObject $cand | ForEach-Object {
    [pscustomobject]@{
        Part    = $_.InputObject
        FoundIn = if ($_.SideIndicator -eq '=>') { 'Copilot file only' } else { 'Baseline only' }
    }
} | Sort-Object FoundIn, Part | Format-Table -AutoSize
```

An XML part that only the Copilot file has is the one to open. Other edits can add or remove parts too, so one extra part on its own doesn't tell you much.

## Questions people ask

**What is the Office AI provenance marker?**
A GUID stored in a new XML part inside Word, Excel and PowerPoint files that were created or edited with AI help. It indicates AI was involved somewhere in the file but doesn't say where.

**Does Copilot add a visible watermark or label to AI-written text?**
Not to text or Office files. The provenance information there is meant for software to read.

**Can admins turn off AI provenance markers in Office?**
Not that I can find. Microsoft's provenance and watermark pages don't describe one. The Cloud Policy watermark setting is a different control, for video and audio.

**Does a missing marker prove a person wrote the file?**
It doesn't. A rewrite or a format conversion can strip the marker, and so can saving in an app that drops the metadata.

**When does the MC1575972 rollout finish?**
It began in mid-November 2026 and Microsoft expects to finish in December 2026 (MC1575972). Current Channel gets it first, and other channels follow their usual release schedules.

## Sources

- [MC1575972: Content Provenance Enhancements for AI Generated Text](https://mc.merill.net/message/MC1575972), Microsoft 365 message center, 2 December 2026
- [Provenance for AI-Generated Text in Microsoft 365 Copilot and Office](https://learn.microsoft.com/en-us/copilot/manage/content-provenance-ai-generated), Microsoft Learn
- [Add watermarks to content generated or altered by using AI in Microsoft 365](https://learn.microsoft.com/en-us/copilot/manage/watermarks), Microsoft Learn

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {"@type": "Question", "name": "What is the Office AI provenance marker?", "acceptedAnswer": {"@type": "Answer", "text": "A GUID stored in a new XML part inside Word, Excel and PowerPoint files that were created or edited with AI help. It indicates AI was involved somewhere in the file but doesn't say where."}},
    {"@type": "Question", "name": "Does Copilot add a visible watermark or label to AI-written text?", "acceptedAnswer": {"@type": "Answer", "text": "Not to text or Office files. The provenance information there is meant for software to read."}},
    {"@type": "Question", "name": "Can admins turn off AI provenance markers in Office?", "acceptedAnswer": {"@type": "Answer", "text": "Not that I can find. Microsoft's provenance and watermark pages don't describe one. The Cloud Policy watermark setting is a different control, for video and audio."}},
    {"@type": "Question", "name": "Does a missing marker prove a person wrote the file?", "acceptedAnswer": {"@type": "Answer", "text": "It doesn't. A rewrite or a format conversion can strip the marker, and so can saving in an app that drops the metadata."}},
    {"@type": "Question", "name": "When does the MC1575972 rollout finish?", "acceptedAnswer": {"@type": "Answer", "text": "It began in mid-November 2026 and Microsoft expects to finish in December 2026 (MC1575972). Current Channel gets it first, and other channels follow their usual release schedules."}}
  ]
}
</script>

---

*Personal write-up. I haven't opened a marked file myself yet. Nothing here is legal advice. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft 365, Copilot, Office, Word, Excel and PowerPoint are trademarks of the Microsoft group of companies.*
