---
title: "Entra account recovery: register a passkey without a TAP"
title_suffix: false
description: "Entra account recovery can now register a passkey without a TAP on supported devices, in preview. Settings, the iOS attestation catch and what to check first."
date:
  created: 2026-12-08
slug: entra-account-recovery-passkey-without-tap
ga_watch: "Register a passkey during account recovery, public preview in the November 2026 Entra what's new"
draft: false
comments: true
tested: docs-mock
categories:
  - Microsoft changes
  - Entra ID
tags:
  - Microsoft Entra
  - Passkey
  - Conditional Access
  - Microsoft Graph
  - PowerShell
---

# Recovered Entra users can register a passkey in the same session

![Microsoft Entra account recovery, in public preview, lets a verified user register a passkey in the same recovery session without a Temporary Access Pass on supported devices. iOS still gets a TAP when attestation is required](../../assets/img/banners/entra-account-recovery-passkey.webp){ .post-cover width="1200" height="630" fetchpriority=high }

Entra account recovery can now register a passkey without a Temporary Access Pass (TAP). It's a public preview from the November 2026 Entra what's new: once a user's identity is verified, they register a passkey in the same recovery session on supported devices, so they finish recovery with a phishing-resistant sign-in method. With the Account recovery policy enabled, you opt in by turning off **Issue Temporary Access Pass** under Entra ID > Account recovery > Settings (preview) > Actions after recovery.

If you require passkey attestation, only Android users can skip the TAP. iOS users still get one.

<!-- more -->

<div class="hook-embed" markdown="0">
<iframe scrolling="no" src="/assets/hooks/entra-account-recovery-passkey.html" title="Animation: with TAP issuance off and passkey attestation required, a recovered Android user registers a passkey in the same session without a TAP, while a recovered iOS user still gets a TAP" loading="lazy" style="display:block;width:100%;aspect-ratio:1200/470;border:0;border-radius:16px;box-shadow:0 10px 30px rgba(0,0,0,.35)"></iframe>
</div>

## How does passkey registration during account recovery work?

Account recovery verifies who the user is through Microsoft Entra Verified ID, with Face Check, and then lets them set up a replacement sign-in method. Until now that meant a TAP. With the new setting off, the user goes straight to registering a passkey in the same session.

Recovery for workforce users is separate from External ID, where the [credential management API](entra-external-id-credential-management-api.md) lets signed-in customers manage their own passkeys.

The choice sits under **Actions after recovery**:

| Setting | What happens |
| --- | --- |
| Issue Temporary Access Pass on | The default for new and existing tenants. A successful account validation issues a TAP for the usual registration flow. Stale credential cleanup isn't available. |
| Issue Temporary Access Pass off | You opt in to the preview. Users register in the same recovery session without a TAP on supported devices. Stale credential cleanup becomes available. |
| Stale credential cleanup | Off by default, and only with TAP issuance off. After recovery and a replacement passkey registration, it deletes every method the user had before and keeps the new passkey. If the deletion fails, recovery still counts as successful. |

Turning TAP issuance back on turns cleanup off before you save.

Learn says that when passkey attestation is required, the TAP-free path is supported only on Android, and iOS users get a TAP "because the TAP-free registration path doesn't support attestation on iOS."

## What you need before you start

This applies if you use, or plan to use, Verified ID based account recovery. The prerequisites on Learn are:

- Microsoft Entra ID P1 and the identity verification licenses that apply.
- Verified ID turned on, with Face Check configured.
- The Authentication Policy Administrator role to manage the settings.
- An ID verification profile with **Recovery** as its purpose, plus a test group.
- Microsoft Authenticator 6.2610.7075 or later on Android, or 6.8.58 or later on iOS. If Intune deploys Authenticator for you, as Microsoft recommends for [iOS web enrollment](ios-web-based-enrollment-default.md), check which version your devices actually have.

The new Account recovery policy is off by default for new and existing tenants, and if you used recovery in the earlier preview, you have to enable the new policy to keep it working. Your existing identity verification profiles don't turn it on.

Microsoft hasn't given a GA date.

## Where a TAP-free recovery can trip up

1. **Passkey attestation.** Look at your passkey profiles in the Passkey (FIDO2) method settings. If the profile your users get enforces attestation, your iPhone and iPad users will keep getting a TAP. The script below lists each profile's attestation setting.
2. **Conditional Access.** Learn says Terms of use, Require authentication strength and most other Entra-specific controls aren't supported for the **Account onboarding and recovery** user action, and a policy that requires them can block recovery. There's also a tenant-wide global exclusion, **Account onboarding and recovery (Preview)** under Conditional Access > Settings (Preview), that takes the user action out of All resources policies. Policies that target the user action still apply. Review both with whoever owns your policies.
3. **Method enablement.** Users in scope need passkeys enabled, and TAP too if any of them stay on the TAP path.
4. **Profile mode and scope.** Evaluation mode tests verification without recovering the account. Learn says to use Production only for a deliberate end-to-end test, and to check who's in scope before you do.
5. **Cleanup last.** Leave stale credential cleanup off until a test user has finished registering a replacement passkey. Learn says a successful identity verification alone doesn't mean recovery is complete. If you're moving everyone to passkeys anyway, my [SMS and voice MFA retirement runbook](auth-method-readiness-groups.md) finds users whose only method is a phone number and groups them by passkey readiness.

## Reading the passkey and Conditional Access settings

This reads the TAP and passkey method settings, the attestation setting in each passkey profile, and the Conditional Access policies that target All resources or a user action. It only sends GET requests.

```powershell
# Reads what decides a TAP-free passkey after account recovery: method states, passkey
# attestation, and Conditional Access policies that could get in the way. GET only.
Set-StrictMode -Off   # some policies omit properties; treat missing as empty
Connect-MgGraph -Scopes 'Policy.Read.AuthenticationMethod','Policy.Read.All' -NoWelcome
$cfg = 'https://graph.microsoft.com/v1.0/policies/authenticationMethodsPolicy/authenticationMethodConfigurations'

$tap = Invoke-MgGraphRequest -Method GET -Uri "$cfg/temporaryAccessPass" -ErrorAction Stop
$pk  = Invoke-MgGraphRequest -Method GET -Uri "$cfg/fido2" -ErrorAction Stop
"Temporary Access Pass method: $($tap.state)    Passkey (FIDO2) method: $($pk.state)"

# Attestation sits in passkey profiles now; the old isAttestationEnforced flag is deprecated
$profiles = @($pk.passkeyProfiles | Where-Object { $_ })
if ($profiles) {
    $profiles | ForEach-Object {
        [pscustomobject]@{ PasskeyProfile = $_.name; Types = $_.passkeyTypes; Attestation = $_.attestationEnforcement }
    } | Format-Table -AutoSize
} else {
    "No passkey profiles in the response. Legacy isAttestationEnforced: $($pk.isAttestationEnforced)"
}

# Conditional Access: policies on All resources or on a user action, and the two
# grant controls Learn names as unsupported for the onboarding and recovery action
$ca = @()
$uri = 'https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies'
while ($uri) {
    $page = Invoke-MgGraphRequest -Method GET -Uri $uri -ErrorAction Stop
    if ($page.value) { $ca += $page.value }
    $uri = $page.'@odata.nextLink'
}
$rows = foreach ($p in $ca) {
    $apps    = $p.conditions.applications
    $actions = @($apps.includeUserActions | Where-Object { $_ })
    if (-not ($actions -or ($apps.includeApplications -contains 'All'))) { continue }
    $flags = @()
    if ($p.grantControls.authenticationStrength) { $flags += 'authentication strength' }
    if (@($p.grantControls.termsOfUse | Where-Object { $_ })) { $flags += 'terms of use' }
    [pscustomobject]@{
        Policy  = $p.displayName
        State   = $p.state
        Targets = if ($actions) { 'user action: ' + ($actions -join ', ') } else { 'All resources' }
        Flag    = $flags -join ', '
    }
}
if ($rows) { $rows | Sort-Object Flag -Descending | Format-Table -AutoSize -Wrap }
else { 'No Conditional Access policy targets All resources or a user action.' }
```

`Policy.Read.AuthenticationMethod` covers the method settings and `Policy.Read.All` covers Conditional Access. Both are the least privileged options Graph lists, and Graph names Global Reader or Authentication Policy Administrator as the roles for reading the method settings. Attestation comes from `passkeyProfiles`, because Graph marks the older `isAttestationEnforced` property as deprecated, due to be removed in October 2027. The script only falls back to it when no profiles come back.

The Flag column only catches the two controls Learn names, authentication strength and terms of use, so read the rest of each flagged policy yourself. Learn doesn't give the Graph value for the onboarding and recovery user action, so the script shows whatever user action a policy targets. It can't read the Account recovery policy, the TAP issuance setting or the global exclusion, because I couldn't find them in Graph. Check those in the admin center.

The only test so far was mocked Graph output covering two passkey profiles, the older attestation flag on its own, an empty Conditional Access list, paged results and a failed call. Point it at a test tenant before production, and run it as a saved `.ps1` so `Set-StrictMode -Off` doesn't follow you into the console.

## Questions people ask

**Can Entra account recovery register a passkey without a Temporary Access Pass?**
Yes, in public preview. With Issue Temporary Access Pass turned off under Actions after recovery, a user whose identity is verified can register a passkey in the same recovery session on supported devices. When passkey attestation is required, that path only works on Android, and iOS users still get a TAP.

**Why do iOS users still get a TAP after account recovery?**
Learn says the TAP-free registration path doesn't support attestation on iOS. So if passkey attestation is required, iOS users receive a TAP even when TAP issuance is turned off.

**What does stale credential cleanup do in account recovery?**
After a successful recovery and replacement passkey registration, it deletes all the authentication methods the user had before and keeps the new passkey. It's off by default, only available with TAP issuance off, and recovery still counts as successful if the deletion fails.

**What do I need for Entra account recovery?**
Microsoft Entra ID P1 and the identity verification licenses, Verified ID with Face Check, the Authentication Policy Administrator role, an ID verification profile with the Recovery purpose, and Microsoft Authenticator 6.2610.7075 or later on Android or 6.8.58 or later on iOS.

**Do I need to do anything if I used the earlier account recovery preview?**
Yes. The new Account recovery policy is off by default for new and existing tenants, and Learn says tenants that used the earlier preview have to enable the new policy to keep using recovery. Existing identity verification profiles don't enable it.

## Sources

- [What's new in Microsoft Entra, November 2026: Public Preview - Register a passkey during account recovery](https://learn.microsoft.com/en-us/entra/fundamentals/whats-new#public-preview---register-a-passkey-during-account-recovery), Microsoft Learn
- [Configure account recovery settings in Microsoft Entra ID](https://learn.microsoft.com/en-us/entra/identity/authentication/how-to-account-recovery-enable), Microsoft Learn
- [Conditional Access identity verification](https://learn.microsoft.com/en-us/entra/identity/conditional-access/policy-require-identity-verification), Microsoft Learn
- [Get fido2AuthenticationMethodConfiguration](https://learn.microsoft.com/en-us/graph/api/fido2authenticationmethodconfiguration-get?view=graph-rest-1.0) and [passkeyProfile resource type](https://learn.microsoft.com/en-us/graph/api/resources/passkeyprofile?view=graph-rest-1.0), Microsoft Graph
- [List conditionalAccessPolicies](https://learn.microsoft.com/en-us/graph/api/conditionalaccessroot-list-policies?view=graph-rest-1.0), Microsoft Graph

<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "FAQPage",
  "mainEntity": [
    {
      "@type": "Question",
      "name": "Can Entra account recovery register a passkey without a Temporary Access Pass?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes, in public preview. With Issue Temporary Access Pass turned off under Actions after recovery, a user whose identity is verified can register a passkey in the same recovery session on supported devices. When passkey attestation is required, that path only works on Android, and iOS users still get a TAP."
      }
    },
    {
      "@type": "Question",
      "name": "Why do iOS users still get a TAP after account recovery?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Learn says the TAP-free registration path doesn't support attestation on iOS. So if passkey attestation is required, iOS users receive a TAP even when TAP issuance is turned off."
      }
    },
    {
      "@type": "Question",
      "name": "What does stale credential cleanup do in account recovery?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "After a successful recovery and replacement passkey registration, it deletes all the authentication methods the user had before and keeps the new passkey. It's off by default, only available with TAP issuance off, and recovery still counts as successful if the deletion fails."
      }
    },
    {
      "@type": "Question",
      "name": "What do I need for Entra account recovery?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Microsoft Entra ID P1 and the identity verification licenses, Verified ID with Face Check, the Authentication Policy Administrator role, an ID verification profile with the Recovery purpose, and Microsoft Authenticator 6.2610.7075 or later on Android or 6.8.58 or later on iOS."
      }
    },
    {
      "@type": "Question",
      "name": "Do I need to do anything if I used the earlier account recovery preview?",
      "acceptedAnswer": {
        "@type": "Answer",
        "text": "Yes. The new Account recovery policy is off by default for new and existing tenants, and Learn says tenants that used the earlier preview have to enable the new policy to keep using recovery. Existing identity verification profiles don't enable it."
      }
    }
  ]
}
</script>

---

*Based on Microsoft Learn as it read on 8 December 2026. This is a preview, I haven't run account recovery in a tenant, and the script has only seen mocked Graph responses. Independent content, not affiliated with, sponsored by, or endorsed by Microsoft, Apple or Google. Microsoft, Microsoft Entra, Microsoft Graph, Microsoft Authenticator, Intune and PowerShell are trademarks of the Microsoft group of companies. Android is a trademark of Google LLC. Apple, iPhone, iPad and iOS are trademarks of Apple Inc.*
