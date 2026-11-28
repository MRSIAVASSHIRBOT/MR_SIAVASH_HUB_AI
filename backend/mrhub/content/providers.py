"""Explicitly configured social publishing adapters."""
from __future__ import annotations

import ipaddress
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from mrhub.config import Settings, get_settings
from mrhub.content.dispatcher import (
    MAX_PUBLISH_RETRY_AFTER_SECONDS,
    PermanentPublishError,
    PublishReceipt,
    TransientPublishError,
    UnknownPublishOutcome,
)


def _telegram_retry_after(payload: object) -> int | None:
    """Read only a bounded integer retry delay from a Telegram error envelope."""
    if not isinstance(payload, dict):
        return None
    parameters = payload.get("parameters")
    if not isinstance(parameters, dict):
        return None
    value = parameters.get("retry_after")
    if (
        type(value) is int
        and 1 <= value <= MAX_PUBLISH_RETRY_AFTER_SECONDS
    ):
        return value
    return None


class TelegramBotApiAdapter:
    """Publish text or approved local photo/video assets through the Telegram Bot API.

    Telegram does not offer an idempotency key for these operations. The key is
    accepted by the adapter contract but cannot guarantee exactly-once delivery.
    """

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        *,
        client: httpx.Client | None = None,
    ) -> None:
        if not bot_token.strip() or not chat_id.strip():
            raise ValueError("Telegram bot token and chat ID are required")
        self._bot_token = bot_token
        self._chat_id = chat_id
        self._client = client or httpx.Client(timeout=15.0)
        self._owns_client = client is None

    def publish(
        self, draft: dict[str, object], *, idempotency_key: str
    ) -> PublishReceipt:
        del idempotency_key  # Telegram sendMessage has no provider-side idempotency support.
        if draft.get("platform") != "telegram":
            raise PermanentPublishError("Telegram adapter received a non-Telegram draft")
        body = str(draft.get("body", "")).strip()
        hashtags = draft.get("hashtags", [])
        if isinstance(hashtags, list):
            suffix = " ".join(str(tag).strip() for tag in hashtags if str(tag).strip())
        else:
            suffix = ""
        text = "\n\n".join(part for part in (body, suffix) if part)
        if not text:
            raise PermanentPublishError("Telegram message is empty")

        media = draft.get("media_asset")
        if media is None:
            if len(text) > 4096:
                raise PermanentPublishError("Telegram message exceeds the text limit")
            endpoint = f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
            try:
                response = self._client.post(
                    endpoint,
                    json={"chat_id": self._chat_id, "text": text},
                )
            except httpx.HTTPError as exc:
                # A transport failure can occur after Telegram has accepted the message.
                raise UnknownPublishOutcome("Telegram request outcome is unknown") from exc
        else:
            if not isinstance(media, dict):
                raise PermanentPublishError("Telegram media metadata is invalid")
            media_type = str(media.get("media_type", ""))
            upload_field = {
                "image/jpeg": "photo",
                "image/png": "photo",
                "video/mp4": "video",
            }.get(media_type)
            media_path = Path(str(media.get("path", "")))
            filename = Path(str(media.get("filename", ""))).name
            try:
                file_size = media_path.stat().st_size
            except OSError as exc:
                raise PermanentPublishError("Telegram media file is unavailable") from exc
            if (
                upload_field is None
                or not filename
                or not media_path.is_file()
                or not 1 <= file_size <= 25_000_000
                or file_size != int(media.get("file_size", -1))
            ):
                raise PermanentPublishError("Telegram media file is invalid or exceeds the upload limit")
            if len(text) > 1024:
                raise PermanentPublishError("Telegram media caption exceeds the 1024 character limit")
            endpoint = f"https://api.telegram.org/bot{self._bot_token}/sendPhoto" if upload_field == "photo" else f"https://api.telegram.org/bot{self._bot_token}/sendVideo"
            try:
                with media_path.open("rb") as media_file:
                    response = self._client.post(
                        endpoint,
                        data={"chat_id": self._chat_id, "caption": text},
                        files={upload_field: (filename, media_file, media_type)},
                    )
            except OSError as exc:
                raise PermanentPublishError("Telegram media file is unavailable") from exc
            except httpx.HTTPError as exc:
                # The provider may have accepted the upload before the response was lost.
                raise UnknownPublishOutcome("Telegram media request outcome is unknown") from exc

        if response.status_code == 429:
            try:
                error_payload: Any = response.json()
            except ValueError:
                error_payload = None
            raise TransientPublishError(
                "Telegram rate limited the request",
                retry_after_seconds=_telegram_retry_after(error_payload),
            ) from None
        if 400 <= response.status_code < 500:
            raise PermanentPublishError("Telegram rejected the request")
        if response.status_code >= 500:
            raise UnknownPublishOutcome("Telegram server response is ambiguous")

        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise UnknownPublishOutcome("Telegram returned an unreadable response") from exc
        if not isinstance(payload, dict):
            raise UnknownPublishOutcome("Telegram returned an unexpected response")
        if payload.get("ok") is not True:
            error_code = payload.get("error_code")
            if type(error_code) is int and error_code == 429:
                raise TransientPublishError(
                    "Telegram rate limited the request",
                    retry_after_seconds=_telegram_retry_after(payload),
                ) from None
            raise PermanentPublishError("Telegram rejected the request")
        result = payload.get("result")
        if not isinstance(result, dict) or result.get("message_id") is None:
            raise UnknownPublishOutcome("Telegram confirmation omitted the message ID")
        return PublishReceipt(provider_post_id=str(result["message_id"]))

    def close(self) -> None:
        if self._owns_client:
            self._client.close()


class InstagramGraphImageAdapter:
    """Publish one approved image via Instagram Graph API; public media hosting is required."""

    def __init__(
        self,
        access_token: str,
        instagram_user_id: str,
        api_version: str,
        *,
        client: httpx.Client | None = None,
    ) -> None:
        if not access_token.strip() or not instagram_user_id.strip():
            raise ValueError("Instagram credentials are required")
        if not re.fullmatch(r"v[0-9]+[.][0-9]+", api_version):
            raise ValueError("A valid explicit Graph API version is required")
        self._access_token = access_token
        self._user_id = instagram_user_id
        self._api_version = api_version
        self._base_url = f"https://graph.facebook.com/{api_version}"
        self._client = client or httpx.Client(timeout=20.0, follow_redirects=False, trust_env=False)
        self._owns_client = client is None

    @staticmethod
    def _validate_public_media_url(value: object) -> str:
        if not isinstance(value, str) or len(value) > 2_000:
            raise PermanentPublishError("Instagram image URL is missing or invalid")
        try:
            parsed = urlsplit(value)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError as exc:
            raise PermanentPublishError("Instagram image URL is invalid") from exc
        if (
            parsed.scheme != "https"
            or not hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.fragment
            or port not in (None, 443)
        ):
            raise PermanentPublishError("Instagram requires a public HTTPS media URL")
        hostname = hostname.rstrip(".").lower()
        if (
            hostname in {"localhost", "localhost.localdomain"}
            or hostname.endswith((".local", ".internal", ".test", ".invalid", ".example"))
        ):
            raise PermanentPublishError("Instagram media URL must use a public hostname")
        try:
            address = ipaddress.ip_address(hostname)
        except ValueError:
            address = None
        if address is not None and not address.is_global:
            raise PermanentPublishError("Instagram media URL must use a public address")
        return value

    def _post(self, endpoint: str, data: dict[str, str]) -> dict[str, Any]:
        try:
            response = self._client.post(
                f"{self._base_url}/{endpoint}",
                data={**data, "access_token": self._access_token},
            )
        except httpx.HTTPError as exc:
            raise UnknownPublishOutcome("Instagram Graph API request outcome is unknown") from exc
        if response.status_code == 429:
            raise TransientPublishError("Instagram Graph API rate limited the request")
        if response.status_code >= 500:
            raise UnknownPublishOutcome("Instagram Graph API returned an ambiguous server response")
        if response.status_code >= 400:
            raise PermanentPublishError("Instagram Graph API rejected the request")
        try:
            payload: Any = response.json()
        except ValueError as exc:
            raise UnknownPublishOutcome("Instagram Graph API returned an unreadable response") from exc
        if not isinstance(payload, dict):
            raise UnknownPublishOutcome("Instagram Graph API returned an unexpected response")
        if payload.get("error"):
            error = payload["error"]
            code = error.get("code") if isinstance(error, dict) else None
            if code == 4:
                raise TransientPublishError("Instagram Graph API rate limited the request")
            raise PermanentPublishError("Instagram Graph API rejected the request")
        return payload

    def publish(
        self, draft: dict[str, object], *, idempotency_key: str
    ) -> PublishReceipt:
        # Graph API publishing has no general idempotency key for this two-step flow.
        del idempotency_key
        if draft.get("platform") != "instagram":
            raise PermanentPublishError("Instagram adapter received a non-Instagram draft")
        media_url = self._validate_public_media_url(draft.get("media_url"))
        body = str(draft.get("body", "")).strip()
        hashtags = draft.get("hashtags", [])
        suffix = " ".join(str(tag).strip() for tag in hashtags if str(tag).strip()) if isinstance(hashtags, list) else ""
        caption = "\n\n".join(part for part in (body, suffix) if part)
        if not caption or len(caption) > 2_200:
            raise PermanentPublishError("Instagram caption must contain 1 to 2200 characters")

        container = self._post(
            f"{self._user_id}/media",
            {"image_url": media_url, "caption": caption},
        )
        container_id = container.get("id")
        if not isinstance(container_id, (str, int)) or not str(container_id):
            raise UnknownPublishOutcome("Instagram did not confirm media container creation")
        published = self._post(
            f"{self._user_id}/media_publish",
            {"creation_id": str(container_id)},
        )
        post_id = published.get("id")
        if not isinstance(post_id, (str, int)) or not str(post_id):
            raise UnknownPublishOutcome("Instagram did not confirm post publication")
        return PublishReceipt(provider_post_id=str(post_id))

    def close(self) -> None:
        if self._owns_client:
            self._client.close()


def configured_publish_adapters(settings: Settings | None = None) -> dict[str, Any]:
    """Return only adapters whose complete credentials are explicitly configured."""
    config = settings or get_settings()
    adapters: dict[str, Any] = {}
    if config.telegram_bot_token is not None and config.telegram_chat_id:
        adapters["telegram"] = TelegramBotApiAdapter(
            config.telegram_bot_token.get_secret_value(),
            config.telegram_chat_id,
        )
    if (
        config.instagram_access_token is not None
        and config.instagram_user_id
        and config.instagram_graph_api_version
    ):
        # Import lazily to avoid a module cycle: the publishing adapter extends
        # the image adapter defined in this module.
        from mrhub.content.instagram_reels import InstagramGraphPublishingAdapter

        adapters["instagram"] = InstagramGraphPublishingAdapter(
            config.instagram_access_token.get_secret_value(),
            config.instagram_user_id,
            config.instagram_graph_api_version,
        )
    return adapters
