"""
Tests for embed sessions
"""

import json

import pytest
from pytest_httpx import HTTPXMock

from sendly import AsyncSendly, EmbedComponent, EmbedSession, Sendly
from sendly.errors import SendlyError, ValidationError

BASE = "https://sendly.live/api/v1"


def _body(httpx_mock: HTTPXMock):
    return json.loads(httpx_mock.get_request().read().decode())


@pytest.fixture
def mock_session():
    return {
        "object": "embed_session",
        "id": "embs_0123456789abcdef0123456789abcdef",
        "token": "emb_payload.signature",
        "workspaceId": "ws_1",
        "components": ["conversation"],
        "allowedOrigins": ["https://crm.example.com"],
        "contactPhone": "+15555550123",
        "readOnly": False,
        "theme": {"accentColor": "#2563eb", "appearance": "system", "radius": "md"},
        "urls": {
            "conversation": "https://sendly.live/embed/conversation?token=emb_payload.signature"
        },
        "testMode": False,
        "expiresAt": "2026-12-01T18:15:00.000Z",
        "createdAt": "2026-12-01T18:00:00.000Z",
    }


class TestEmbedSessions:
    def test_create_session(self, live_api_key, mock_session, httpx_mock: HTTPXMock):
        client = Sendly(live_api_key)
        httpx_mock.add_response(
            url=f"{BASE}/embed/sessions", method="POST", status_code=201, json=mock_session
        )

        session = client.embed.create_session(
            components=[EmbedComponent.CONVERSATION],
            contact_phone="+15555550123",
            allowed_origins=["https://crm.example.com"],
            expires_in_minutes=30,
            theme={"accent_color": "#2563eb"},
        )

        assert isinstance(session, EmbedSession)
        assert session.id == "embs_0123456789abcdef0123456789abcdef"
        assert session.workspace_id == "ws_1"
        assert session.contact_phone == "+15555550123"
        assert session.theme.accent_color == "#2563eb"
        assert session.urls["conversation"].endswith("token=emb_payload.signature")
        assert session.test_mode is False
        assert _body(httpx_mock) == {
            "components": ["conversation"],
            "allowedOrigins": ["https://crm.example.com"],
            "contactPhone": "+15555550123",
            "expiresInMinutes": 30,
            "theme": {"accentColor": "#2563eb"},
        }
        client.close()

    def test_create_session_sends_only_given_fields(
        self, live_api_key, mock_session, httpx_mock: HTTPXMock
    ):
        client = Sendly(live_api_key)
        httpx_mock.add_response(
            url=f"{BASE}/embed/sessions", method="POST", status_code=201, json=mock_session
        )

        client.embed.create_session(
            components=["inbox"],
            allowed_origins=["https://crm.example.com"],
            workspace_id="ws_child",
            read_only=True,
        )

        assert _body(httpx_mock) == {
            "components": ["inbox"],
            "allowedOrigins": ["https://crm.example.com"],
            "workspaceId": "ws_child",
            "readOnly": True,
        }
        client.close()

    def test_conversation_needs_a_contact(self, live_api_key):
        client = Sendly(live_api_key)
        with pytest.raises(ValidationError):
            client.embed.create_session(
                components=["conversation"], allowed_origins=["https://crm.example.com"]
            )
        with pytest.raises(ValidationError):
            client.embed.create_session(components=[], allowed_origins=["https://crm.example.com"])
        with pytest.raises(ValidationError):
            client.embed.create_session(components=["inbox"], allowed_origins=[])
        client.close()

    def test_not_enabled(self, live_api_key, httpx_mock: HTTPXMock):
        client = Sendly(live_api_key, max_retries=0)
        httpx_mock.add_response(
            url=f"{BASE}/embed/sessions",
            method="POST",
            status_code=404,
            json={
                "error": "embed_not_enabled",
                "message": "Embedded components are not enabled for your account.",
            },
        )
        with pytest.raises(SendlyError) as raised:
            client.embed.create_session(
                components=["inbox"], allowed_origins=["https://crm.example.com"]
            )
        assert raised.value.status_code == 404
        client.close()

    @pytest.mark.asyncio
    async def test_async_create_session(self, live_api_key, mock_session, httpx_mock: HTTPXMock):
        httpx_mock.add_response(
            url=f"{BASE}/embed/sessions", method="POST", status_code=201, json=mock_session
        )
        async with AsyncSendly(live_api_key) as client:
            session = await client.embed.create_session(
                components=["conversation"],
                contact_phone="+15555550123",
                allowed_origins=["https://crm.example.com"],
            )
        assert session.token == "emb_payload.signature"
