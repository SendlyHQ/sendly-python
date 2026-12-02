"""Embed resource: Sendly components inside your own app"""

from typing import Any, Dict, List, Optional

from pydantic import ValidationError as PydanticValidationError

from ..errors import SendlyError, ValidationError
from ..types import EmbedSession
from ..utils.http import AsyncHttpClient, HttpClient


def _session_body(
    components: List[str],
    allowed_origins: List[str],
    contact_phone: Optional[str],
    workspace_id: Optional[str],
    expires_in_minutes: Optional[int],
    read_only: Optional[bool],
    theme: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    names = [c.value if hasattr(c, "value") else str(c) for c in components or []]
    if not names:
        raise ValidationError("At least one component is required")
    if not allowed_origins:
        raise ValidationError("At least one allowed origin is required")
    if "conversation" in names and not contact_phone:
        raise ValidationError("contact_phone is required for the conversation component")
    body: Dict[str, Any] = {"components": names, "allowedOrigins": list(allowed_origins)}
    if contact_phone is not None:
        body["contactPhone"] = contact_phone
    if workspace_id is not None:
        body["workspaceId"] = workspace_id
    if expires_in_minutes is not None:
        body["expiresInMinutes"] = expires_in_minutes
    if read_only is not None:
        body["readOnly"] = read_only
    if theme:
        wire: Dict[str, Any] = {}
        accent = theme.get("accent_color", theme.get("accentColor"))
        if accent is not None:
            wire["accentColor"] = accent
        if theme.get("appearance") is not None:
            wire["appearance"] = theme["appearance"]
        if theme.get("radius") is not None:
            wire["radius"] = theme["radius"]
        if wire:
            body["theme"] = wire
    return body


def _session(data: Any) -> EmbedSession:
    try:
        return EmbedSession(**data)
    except PydanticValidationError as e:
        raise SendlyError(
            message=f"Invalid API response format: {e}",
            code="invalid_response",
            status_code=201,
        ) from e


class EmbedResource:
    """Create short-lived sessions that show Sendly components (a
    conversation, an inbox, the verification status) inside your own app.
    Needs the sms:read and sms:send scopes."""

    def __init__(self, http: HttpClient):
        self._http = http

    def create_session(
        self,
        components: List[str],
        allowed_origins: List[str],
        contact_phone: Optional[str] = None,
        workspace_id: Optional[str] = None,
        expires_in_minutes: Optional[int] = None,
        read_only: Optional[bool] = None,
        theme: Optional[Dict[str, Any]] = None,
    ) -> EmbedSession:
        """Create an embed session.

        Example::

            session = client.embed.create_session(
                components=["conversation"],
                contact_phone="+15555550123",
                allowed_origins=["https://crm.example.com"],
                theme={"accent_color": "#2563eb"},
            )
            iframe_src = session.urls["conversation"]
        """
        body = _session_body(
            components,
            allowed_origins,
            contact_phone,
            workspace_id,
            expires_in_minutes,
            read_only,
            theme,
        )
        return _session(self._http.request(method="POST", path="/embed/sessions", body=body))


class AsyncEmbedResource:
    """Async version of :class:`EmbedResource`"""

    def __init__(self, http: AsyncHttpClient):
        self._http = http

    async def create_session(
        self,
        components: List[str],
        allowed_origins: List[str],
        contact_phone: Optional[str] = None,
        workspace_id: Optional[str] = None,
        expires_in_minutes: Optional[int] = None,
        read_only: Optional[bool] = None,
        theme: Optional[Dict[str, Any]] = None,
    ) -> EmbedSession:
        """Create an embed session. See :meth:`EmbedResource.create_session`."""
        body = _session_body(
            components,
            allowed_origins,
            contact_phone,
            workspace_id,
            expires_in_minutes,
            read_only,
            theme,
        )
        data = await self._http.request(method="POST", path="/embed/sessions", body=body)
        return _session(data)
