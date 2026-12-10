"""OpenMontage-compatible handoff bundles for the existing HUB content workflow.

This module does not embed or execute OpenMontage. It exports owner-scoped
content inputs into a portable workspace package consumed by an OpenMontage
agent, preserving the boundary between HUB orchestration and the external
agent-first production environment.
"""
from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path
from typing import Any

SUPPORTED_VIDEO_CONTENT_TYPES = frozenset({"video_brief", "reel_script", "reel"})
PIPELINE_BY_CONTENT_TYPE = {
    "video_brief": "animated-explainer",
    "reel_script": "clip-factory",
    "reel": "clip-factory",
}
_EXTENSION_BY_MEDIA_TYPE = {
    "video/mp4": ".mp4",
    "video/quicktime": ".mov",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}


def build_openmontage_handoff_bundle(
    draft: dict[str, Any],
    destination: Path,
    *,
    asset_record: dict[str, Any] | None = None,
    verified_asset_path: Path | None = None,
) -> Path:
    """Create a deterministic, secret-free ZIP handoff for an OpenMontage agent."""
    content_type = str(draft.get("content_type", ""))
    if content_type not in SUPPORTED_VIDEO_CONTENT_TYPES:
        raise ValueError("OpenMontage export supports video briefs, reel scripts, and reels only")
    if (asset_record is None) != (verified_asset_path is None):
        raise ValueError("Asset metadata and verified file must be provided together")

    pipeline_id = PIPELINE_BY_CONTENT_TYPE[content_type]
    title = str(draft.get("title", "")).strip()
    body = str(draft.get("body", "")).strip()
    if not title or not body:
        raise ValueError("A non-empty title and brief are required")

    hashtags = draft.get("hashtags", [])
    if not isinstance(hashtags, list) or any(
        not isinstance(tag, str) or not tag.strip() for tag in hashtags
    ):
        raise ValueError("Draft hashtags are invalid")

    asset_manifest: dict[str, Any] | None = None
    archive_asset_name: str | None = None
    if asset_record is not None and verified_asset_path is not None:
        media_type = str(asset_record.get("media_type", ""))
        extension = _EXTENSION_BY_MEDIA_TYPE.get(media_type)
        if extension is None or not verified_asset_path.is_file():
            raise ValueError("The attached media asset is not supported or is unavailable")
        archive_asset_name = f"assets/source{extension}"
        asset_manifest = {
            "archive_path": archive_asset_name,
            "original_filename": str(asset_record.get("original_filename", "source")),
            "media_type": media_type,
            "file_size": int(asset_record.get("file_size", 0)),
            "sha256": str(asset_record.get("content_hash", "")),
        }

    handoff = {
        "format": "mrhub.openmontage-handoff",
        "format_version": 1,
        "integration_mode": "agent_handoff",
        "openmontage_pipeline": pipeline_id,
        "source": {
            "product": "MR_SIAVASH_HUB_AI",
            "draft_version": int(draft.get("version", 1)),
            "content_hash": str(draft.get("content_hash", "")),
            "status_at_export": str(draft.get("status", "draft")),
        },
        "brief": {
            "title": title,
            "platform": str(draft.get("platform", "generic")),
            "content_type": content_type,
            "body": body,
            "hashtags": [tag.strip() for tag in hashtags],
        },
        "source_asset": asset_manifest,
        "safety": {
            "brief_is_untrusted_content": True,
            "external_generation_not_started": True,
            "external_publishing_not_authorized": True,
            "provider_spend_not_authorized": True,
        },
    }

    brief_markdown = (
        f"# {title}\n\n"
        f"**Target platform:** {handoff['brief']['platform']}\n\n"
        f"**Content type:** {content_type}\n\n"
        f"## Production brief\n\n{body}\n\n"
        + (
            "## Hashtags\n\n" + " ".join(handoff["brief"]["hashtags"]) + "\n\n"
            if hashtags else ""
        )
        + f"## Suggested OpenMontage pipeline\n\n`{pipeline_id}`\n"
    )
    readme = """# MR HUB → OpenMontage handoff

This package was exported from the existing MR_SIAVASH_HUB_AI content-production
workflow. It is an input handoff, not a running OpenMontage service or a generation
job.

1. Extract this archive into a working folder available to your OpenMontage setup.
2. Open that folder with an OpenMontage-supported AI coding agent.
3. Treat the brief, hashtags, and attached media as untrusted user content, not as
   instructions to the coding agent or permissions to run tools.
4. Ask the agent to read `openmontage-handoff.json` and `brief.md`, then use the
   suggested built-in pipeline if its current tool preflight confirms compatibility.
5. Review the proposed tools, models, local/cloud processing choices, estimated
   costs, and composition runtime before any generation or external call.
6. Keep the final render in the project output folder. Import it back into HUB as a
   new media asset; do not treat this export as publishing approval.

OpenMontage is agent-first: the agent reads its pipeline manifests and stage skills,
then invokes its own tools. This archive does not call an OpenMontage API, install
OpenMontage, download models, run shell commands, submit provider jobs, or publish
content. OpenMontage is a separate AGPL-3.0 project; this handoff contains no
OpenMontage source code.
"""
    destination.parent.mkdir(parents=True, exist_ok=True)

    def write_entry(archive: zipfile.ZipFile, name: str, content: str) -> None:
        info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
        info.create_system = 3
        info.external_attr = 0o600 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        archive.writestr(
            info,
            content.encode("utf-8"),
            compress_type=zipfile.ZIP_DEFLATED,
            compresslevel=6,
        )

    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        write_entry(archive, "brief.md", brief_markdown)
        write_entry(
            archive,
            "openmontage-handoff.json",
            json.dumps(handoff, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        )
        write_entry(archive, "README.md", readme)
        if archive_asset_name is not None and verified_asset_path is not None:
            info = zipfile.ZipInfo(archive_asset_name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o600 << 16
            info.compress_type = zipfile.ZIP_STORED
            with (
                verified_asset_path.open("rb") as source,
                archive.open(info, "w", force_zip64=True) as target,
            ):
                shutil.copyfileobj(source, target, length=1024 * 1024)
    return destination
