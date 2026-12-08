---
title: "Entra External ID credential management API preview"
title_suffix: false
description: "Entra External ID credential management API preview: customers manage passkeys and passwords in your app. Scopes to allow, what's missing, a read-only check."
date:
  created: 2026-12-08
slug: entra-external-id-credential-management-api
ga_watch: "Self-service credential management APIs (External ID), public preview in the November 2026 Entra what's new"
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - External ID
  - Passkey
  - Microsoft Graph
  - PowerShell
---

# External ID apps can now let customers manage their own passkeys

![Microsoft Entra External ID credential management API in public preview: a delegated-only API that lets signed-in customers manage passkeys and change their password from inside your app](../../assets/img/banners/entra-external-id-credential-management-api.webp){ .post-cover width="1200" height="630" fetchpriority=high }

The Microsoft Entra External ID credential management API went into public preview in November 2026. Signed-in users in an external tenant can list, register and delete their passkeys and change a password they already know, from inside your app, through `https://{tenant-subdomain}.ciamlogin.com/{tenant-id}/api/v1.0/me/...` or your custom URL domain. The API only takes delegated tokens, and the least privileged scopes are `Me.UserAuthenticationMethod.Passkey.Read`, `Passkey.ReadWrite`, `Password.Read` and `Password.ReadWrite`.

Before an app team asks for consent, I'd decide who creates the API's service principal and steer them toward the narrow scopes.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/entra-external-id-credential-management-api.html" title="Animation: an app asking only for the passkey scope gets consent to the credential management API, while a request for the broad ReadWrite scope stops at admin consent so someone can ask why" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## What is the External ID credential management API?

Your customer-facing app calls it on the signed-in user's behalf, and Learn says your app owns the client experience. The reference pairs it with native authentication, where your app hosts the sign-in experience, and says to use it after a user signs in.

What a signed-in user can do through it today:

- List their passkeys and their password method.
- Register a passkey: call begin registration, create the passkey in the browser, then call activate.
- Delete a passkey. Learn says deletion is immediate and can't be undone, and if the user deletes the passkey they signed in with, that session ends.
- Change their password by sending the current password and a new one, then polling until the change finishes. It isn't a forgotten-password recovery flow.

Tokens have to be delegated. Learn says the API "rejects app-only tokens, including tokens acquired through the client credentials flow."

## Which scopes to allow

These are the delegated permissions from the reference, least privileged first.

| Operation | Least privileged | Higher privileged |
| --- | --- | --- |
| Read passkey methods | `Me.UserAuthenticationMethod.Passkey.Read` | `Me.UserAuthenticationMethod.Read`, `Me.UserAuthenticationMethod.Passkey.ReadWrite`, `Me.UserAuthenticationMethod.ReadWrite` |
| Register or delete a passkey | `Me.UserAuthenticationMethod.Passkey.ReadWrite` | `Me.UserAuthenticationMethod.ReadWrite` |
| Read password method | `Me.UserAuthenticationMethod.Password.Read` | `Me.UserAuthenticationMethod.Read`, `Me.UserAuthenticationMethod.Password.ReadWrite`, `Me.UserAuthenticationMethod.ReadWrite` |
| Update a password or poll for its status | `Me.UserAuthenticationMethod.Password.ReadWrite` | `Me.UserAuthenticationMethod.ReadWrite` |

I can't see why an app that only handles passkeys would need `Me.UserAuthenticationMethod.ReadWrite`. I raised the same consent question for [local agents calling APIs as the user](entra-local-agent-call-apis.md). If an admin consents for the whole tenant, that one grant covers every user of the app.

## What's in the preview and what isn't

| Area | Status in the preview |
| --- | --- |
| Passkeys (list, register, delete) | Supported |
| Password (change a known password) | Supported |
| Email and phone management | Not yet. The what's new entry says these APIs are on the way, with no date |
| Software OATH codes and recovery methods | Not supported by this API yet |
| Passkey registration inside a native mobile app | Not supported. Mobile apps register passkeys in the system browser |
| Tokens from native authentication | Supported for web apps only, for now |
| App-only tokens (client credentials) | Rejected |
| GA date, licensing | Not stated yet |

## Who it affects

Admins of Entra external tenants, and the developers building customer-facing apps on them. The reference applies to external tenants and doesn't describe workforce tenants. If you're moving staff to passkeys instead, my [SMS and voice MFA retirement runbook](auth-method-readiness-groups.md) sorts workforce users by passkey readiness.

## Before you consent to an app

1. **The service principal.** The API is a Microsoft-published resource, and until automatic provisioning arrives an admin has to create its service principal by hand. Learn shows it as a Graph Explorer call to `POST /v1.0/servicePrincipals` with appId `6bf38b3c-a70f-49aa-a1d9-10e4cc74dde9`, signed in as an administrator of the tenant. Decide who does that and write it down, so it isn't a mystery object in a year.
2. **Scope requests.** Find app registrations that ask for `Me.UserAuthenticationMethod` scopes and push for the Passkey or Password ones. The script below lists them.
3. **Custom URL domain.** If your tenant uses one, the begin-registration response still returns your default `ciamlogin.com` host as the passkey's relying party ID (`publicKey.rp.id`). Learn says the app has to replace it with the custom hostname before it calls `navigator.credentials.create`, and the app has to be served over HTTPS on that domain or a subdomain.
4. **Deleting a passkey.** It's immediate and permanent, and deleting the passkey behind the current session signs the user out. Ask the app team to warn users and check they still have another way to sign in.
5. **Password recovery.** Keep your self-service password reset path. This API only changes a password the user already knows.

## See which apps ask for it

In an external tenant, the script lists app registrations that request the API, checks whether its service principal exists, and pulls any delegated consent already granted against it. Nothing in it writes. For the Microsoft MCP Server's permissions, my [MCP Server consent check](microsoft-mcp-server-it-admins.md) does the same kind of read.

```powershell
# Read-only look at the credential management API in an External ID (external) tenant:
# which apps ask for it, whether its service principal exists and what consent was granted.
Set-StrictMode -Off   # Graph leaves out empty properties; don't let that end the run
Connect-MgGraph -TenantId '<external-tenant-id>' -Scopes 'Application.Read.All','Directory.Read.All' -NoWelcome
$apiAppId = '6bf38b3c-a70f-49aa-a1d9-10e4cc74dde9'   # the API's appId, as published on Learn
$g = 'https://graph.microsoft.com/v1.0'

function Read-Pages([string]$Uri) {
    $all = @()
    do {
        $r = Invoke-MgGraphRequest -Method GET -Uri $Uri -ErrorAction Stop
        if ($r.value) { $all += $r.value }
        $Uri = $r.'@odata.nextLink'
    } while ($Uri)
    $all
}
# Me.UserAuthenticationMethod.Read and .ReadWrite reach every method, not just passkeys or password
function Test-Broad([string]$Scopes) { $Scopes -match '(^|\s)Me\.UserAuthenticationMethod\.(Read|ReadWrite)(\s|$)' }

# The API's service principal, so scope IDs can be shown as names
$sp = @(Read-Pages "$g/servicePrincipals?`$filter=appId eq '$apiAppId'&`$select=id,oauth2PermissionScopes")[0]
$scopeName = @{}
if ($sp) { $sp.oauth2PermissionScopes | ForEach-Object { $scopeName[$_.id] = $_.value } }
else { 'Service principal for the credential management API is not provisioned here yet.' }

# 1. App registrations that request the API
$asking = foreach ($a in Read-Pages "$g/applications?`$select=displayName,appId,requiredResourceAccess") {
    $req = $a.requiredResourceAccess | Where-Object { $_.resourceAppId -eq $apiAppId }
    if ($req) {
        $names = @($req.resourceAccess | Where-Object { $_.type -eq 'Scope' } |
            ForEach-Object { if ($scopeName[$_.id]) { $scopeName[$_.id] } else { $_.id } }) -join ' '
        # Without the service principal the scopes show as IDs, so breadth can't be judged yet
        $broad = if ($sp) { Test-Broad $names } else { 'unknown' }
        [pscustomobject]@{ App = $a.displayName; AppId = $a.appId; Requests = $names; Broad = $broad }
    }
}
if ($asking) { $asking | Format-Table -AutoSize -Wrap }
else { 'No app registration requests the credential management API.' }

# 2. Delegated consent already granted against it
if ($sp) {
    $grants = @(Read-Pages "$g/oauth2PermissionGrants?`$filter=resourceId eq '$($sp.id)'")
    $clientName = @{}
    $rows = foreach ($gr in $grants) {
        if (-not $clientName.ContainsKey($gr.clientId)) {
            $clientName[$gr.clientId] = (Invoke-MgGraphRequest -Method GET -ErrorAction Stop `
                -Uri "$g/servicePrincipals/$($gr.clientId)?`$select=displayName").displayName
        }
        [pscustomobject]@{
            ClientApp = $clientName[$gr.clientId]
            Consent   = $gr.consentType        # AllPrincipals is admin consent for every user
            Scopes    = "$($gr.scope)".Trim()
            Broad     = Test-Broad $gr.scope
        }
    }
    if ($rows) { $rows | Format-Table -AutoSize -Wrap }
    else { 'No delegated grants against the credential management API yet.' }
}
```

It asks for `Application.Read.All` and `Directory.Read.All`, the least privileged permissions Graph lists for reading applications, service principals and delegated grants. Graph also says the signed-in user needs a role such as Global Reader to list grants. Without the service principal, requested scopes show up as IDs and the Broad column says `unknown`.

Broad marks requests or grants that include `Me.UserAuthenticationMethod.Read` or `Me.UserAuthenticationMethod.ReadWrite`. Those are the ones I'd ask the app owner about. The first failed Graph call ends it. Run it as a saved `.ps1`, because `Set-StrictMode -Off` would otherwise stay on in your console.

I ran it against fake Graph responses with several pages of results, no service principal, no grants and a failing call. I haven't pointed it at a real external tenant, so start in a lab.

## Questions people ask

**What is the Microsoft Entra External ID credential management API?**
It's a public preview API that lets signed-in users in an external tenant list, register and delete their passkeys and change their existing password from inside your own app. The app calls it on the user's behalf with a delegated token.

**Can the credential management API reset a forgotten password?**
No. Learn says it isn't a forgotten-password recovery flow. The user has to know the current password and send it with the new one. Keep your existing self-service password reset path.

**Which permission should an app ask for?**
The narrowest one for the job: Me.UserAuthenticationMethod.Passkey.Read or Passkey.ReadWrite for passkeys, and Me.UserAuthenticationMethod.Password.Read or Password.ReadWrite for the password. Me.UserAuthenticationMethod.Read and ReadWrite cover more than a passkey-only or password-only app needs.

**Does the credential management API work with app-only tokens?**
No. It only accepts delegated tokens. Learn says the API rejects app-only tokens, including tokens from the client credentials flow.

**Does it work in workforce tenants?**
The API reference applies to external tenants. It doesn't describe workforce tenant support.

## Sources

- [What's new in Microsoft Entra, November 2026: Public Preview - Self-service credential management APIs](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new#public-preview---self-service-credential-management-apis), Microsoft Learn
- [Microsoft Entra External ID credential management API reference](https://learn.microsoft.com/en-us/entra/identity-platform/reference-credential-management-api), Microsoft Learn
- [List applications](https://learn.microsoft.com/en-us/graph/api/application-list?view=graph-rest-1.0), [List servicePrincipals](https://learn.microsoft.com/en-us/graph/api/serviceprincipal-list?view=graph-rest-1.0) and [List oAuth2PermissionGrants](https://learn.microsoft.com/en-us/graph/api/oauth2permissiongrant-list?view=graph-rest-1.0), Microsoft Graph
- [requiredResourceAccess resource type](https://learn.microsoft.com/en-us/graph/api/resources/requiredresourceaccess?view=graph-rest-1.0) and [oAuth2PermissionGrant resource type](https://learn.microsoft.com/en-us/graph/api/resources/oauth2permissiongrant?view=graph-rest-1.0), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "What is the Microsoft Entra External ID credential management API?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "It's a public preview API that lets signed-in users in an external tenant list, register and delete their passkeys and change their existing password from inside your own app. The app calls it on the user's behalf with a delegated token."
      }
    },
    {
      "@type": "Question",
      "name": "Can the credential management API reset a forgotten password?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. Learn says it isn't a forgotten-password recovery flow. The user has to know the current password and send it with the new one. Keep your existing self-service password reset path."
      }
    },
    {
      "@type": "Question",
      "name": "Which permission should an app ask for?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "The narrowest one for the job: Me.UserAuthenticationMethod.Passkey.Read or Passkey.ReadWrite for passkeys, and Me.UserAuthenticationMethod.Password.Read or Password.ReadWrite for the password. Me.UserAuthenticationMethod.Read and ReadWrite cover more than a passkey-only or password-only app needs."
      }
    },
    {
      "@type": "Question",
      "name": "Does the credential management API work with app-only tokens?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "No. It only accepts delegated tokens. Learn says the API rejects app-only tokens, including tokens from the client credentials flow."
      }
    },
    {
      "@type": "Question",
      "name": "Does it work in workforce tenants?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "The API reference applies to external tenants. It doesn't describe workforce tenant support."
      }
    }
  ]
}
</script>

---

*Written from Microsoft Learn on 8 December 2026. The API is a public preview and I haven't wired it into an app or run the script in a live tenant, only against mocked Graph responses. The tenant ID in the script is a placeholder, and the appId is the one Microsoft publishes for the API. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft. Microsoft, Microsoft Entra, Microsoft Graph and PowerShell are trademarks of the Microsoft group of companies.*
