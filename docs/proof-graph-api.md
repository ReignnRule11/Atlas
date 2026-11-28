# Proof Graph API

The owner-scoped API is rooted at `/profiles/me/claims` and requires the configured OIDC-authenticated owner identity.

| Method | Route | Purpose |
|---|---|---|
| GET | `/profiles/me/claims` | List the authenticated owner's claims |
| POST | `/profiles/me/claims` | Create a private, self-reported claim |
| PATCH | `/profiles/me/claims/{claim_id}` | Update claim statement or description |
| DELETE | `/profiles/me/claims/{claim_id}` | Delete a claim and its graph edges |
| GET | `/profiles/me/claims/{claim_id}/links` | List explicit graph relationships |
| POST | `/profiles/me/claims/{claim_id}/links` | Link an owned evidence item, skill, or project |
| DELETE | `/profiles/me/claims/{claim_id}/links/{target_type}/{target_id}` | Remove a relationship |

## Link payload

```json
{
  "target_type": "evidence",
  "target_id": "00000000-0000-0000-0000-000000000000",
  "relationship_type": "supports"
}
```

Allowed relationship types:
- Evidence: `supports`, `demonstrates`
- Skill: `supports`, `demonstrates`
- Project: `associated_with`, `contributes_to`

Every claim is resolved through the authenticated owner's profile. Every link target is independently checked against that same profile; evidence ownership is resolved through its parent project. Missing or foreign-owned objects return 404 to avoid disclosing their existence.

Claim creation always assigns `self_reported` and `private` server-side. The API does not accept claimant-controlled verification status, verifier identity, source, or visibility. These endpoints do not independently verify claims or evidence.
