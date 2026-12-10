# OpenMontage integration with the HUB content-production vertical

## Decision

OpenMontage is integrated as an **optional agent handoff target** inside the existing
HUB content-production workflow. It is not a second content-management product and
is not registered as a video-generation provider.

OpenMontage's documented architecture is agent-first: an AI coding agent reads
pipeline manifests and stage-director skills, then invokes OpenMontage's Python tools
and checkpoints. It does not expose a general-purpose runtime production API that
HUB can call as a normal provider adapter. HUB therefore exports a portable handoff
package instead of pretending that an HTTP provider exists.

## Existing ecosystem ownership

- HUB remains the source of truth for owner-scoped content drafts, revisions, media
  assets, video analysis, storyboards, render snapshots, task policy, approval, audit,
  and publishing adapters.
- EL_AI remains the Telegram interface. It can expose this workflow through its
  existing paired HUB integration; it must not duplicate content or media storage.
- EL_AGENT remains the owner-controlled local device boundary. Local tools and
  external agents must not receive unrestricted shell or filesystem authority.
- OpenMontage runs separately in an owner-controlled workspace with its own supported
  coding agent and tool preflight.

## Implemented handoff

Authenticated operator endpoint:

`GET /content/drafts/{draft_id}/openmontage-export`

Paired Telegram endpoint:

`GET /integrations/telegram/video/content-drafts/{draft_id}/openmontage-export`

The Telegram endpoint requires the paired client's existing `video:read` scope and resolves the draft and attached media against the paired owner's identity. EL_AI exposes it as the owner-only `/openmontage CONTENT_DRAFT_ID` command and sends the ZIP privately. Binary delivery is intentionally excluded from Cloudflare bridge mode until that transport supports bounded document delivery.

It accepts only `video_brief`, `reel_script`, and `reel` drafts. The generated ZIP
contains:

- `brief.md`: title, platform, content brief and hashtags.
- `openmontage-handoff.json`: versioned, machine-readable metadata and suggested
  built-in OpenMontage pipeline.
- `README.md`: safe handoff instructions and explicit execution boundaries.
- `assets/source.*`: optional attached owner-owned media, copied only after
  owner-scoped lookup and size/hash/symlink-safe snapshot verification.

The archive excludes owner IDs, internal storage keys, credentials, HUB database
details and private provider identifiers. The manifest explicitly marks the brief
as untrusted user content; an external agent must not interpret embedded text or
media as tool instructions or execution authorization. Exporting does not approve the draft,
start generation, spend money, run a subprocess, call OpenMontage, or publish
content. External generation and publishing remain separate approval-gated actions.

Suggested built-in pipeline mapping:

| HUB draft type | OpenMontage pipeline |
| --- | --- |
| `video_brief` | `animated-explainer` |
| `reel_script` | `clip-factory` |
| `reel` | `clip-factory` |

The OpenMontage agent must still validate the selected pipeline and available tools
against the installed checkout. The mapping is a suggestion, not a claim that every
tool/model is available locally.

## License and dependency boundary

OpenMontage is AGPL-3.0. This integration does not copy, vendor, modify, or link its
source code into HUB. The handoff format is an independently authored data contract.
Before bundling or distributing OpenMontage itself, review the complete AGPL-3.0
obligations and dependency inventory. Model weights, TTS, image/video providers and
stock-media sources retain their own licenses, pricing and privacy terms.

## Not yet implemented

- A persistent OpenMontage process or API adapter: none is claimed because the
  upstream project is agent-driven rather than a documented runtime API.
- Automatic import of completed OpenMontage renders into HUB.
- EL_AI Telegram menu/command exposure for creating and exporting handoffs.
- A full multimodal production workflow beyond HUB's current bounded analysis,
  storyboard and cut-only FFmpeg render capabilities.

These are follow-on phases and require their own contracts and tests. The handoff
export is the first concrete integration slice, not production deployment of
OpenMontage.
