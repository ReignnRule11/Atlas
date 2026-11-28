# Proof Graph foundation

This change introduces the persistence model for explicit professional claims and their relationships to existing Atlas proof objects.

## Graph nodes

- **Claim:** a bounded, user-authored statement attached to one professional profile.
- **Evidence:** an existing artifact or source attached to a project.
- **Skill:** an existing profile skill.
- **Project:** an existing profile project.

## Directed meaning

The current relationship vocabulary is deliberately small and explicit:

| Edge | Meaning |
|---|---|
| Claim → Evidence: `supports` | The evidence is offered in support of the claim. |
| Claim → Evidence: `demonstrates` | The evidence is presented as a demonstration of the claim. |
| Claim → Skill: `demonstrates` / `supports` | The claim is connected to a skill and its supporting context. |
| Claim → Project: `associated_with` / `contributes_to` | The claim is associated with or describes a contribution to a project. |

These edges record user-declared relationships. They do not independently prove authorship, quality, impact, or skill level.

## Trust and privacy defaults

- Claims default to `self_reported` and `private`.
- No claimant-controlled field can mark a claim verified through the create schema.
- Verification states are workflow vocabulary, not an assertion that a verification workflow exists.
- No reputation score, automated inference, public graph endpoint, or external URL crawler is introduced.
- Relationship ownership must be validated against the claim owner's profile before API endpoints expose graph mutation.

## Migration

Apply `services/api/migrations/0002_proof_graph.sql` after `0001_identity_proof.sql`. The migration creates the claim node, three typed association tables, and constrained relationship vocabularies. Foreign keys cascade when a referenced claim or proof object is deleted.

This PR establishes persistence and schema primitives only. Owner-scoped graph APIs, relationship mutation, audit events, and verification workflows remain separate implementation work.
