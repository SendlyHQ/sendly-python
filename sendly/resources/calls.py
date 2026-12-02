"""
Calls Resource - Phone calls handled by your AI agents

A workspace phone number can take and place phone calls. Over the API you
place an outbound call that one of your AI agents handles, list and inspect
calls, transfer a caller to another number, end a call, and fetch
recordings. Switching voice on for a number, choosing how it answers,
registering an emergency address and creating agents live in
``client.voice``; ``client.voice.numbers.list()`` reports each
number's ``voice_enabled`` and ``voice_mode`` so you can pick a ``from_``.

Reads need an API key with the ``calls:read`` scope, writes ``calls:write``.
Placing, transferring and ending calls needs a live key
(``live_key_required`` otherwise).
Voice is enabled workspace by workspace; until it is enabled for yours every
method raises ``SendlyError`` with code ``voice_not_enabled`` (HTTP 404).

Calls are prepaid from the workspace balance per started minute: 2 credits a
minute outbound, plus 8 a minute while an AI agent is on the line, so an
agent-handled outbound call costs 10 credits a minute. Unanswered calls cost
nothing. Destinations are US and Canada.
"""

from enum import Enum
from typing import Any, Dict, Optional, Type, TypeVar, Union
from urllib.parse import quote

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from ..errors import SendlyError, ValidationError
from ..types import Call, CallConsent, CallListResponse, CallRecording, CallSummary, HumanCall
from ..utils.http import AsyncHttpClient, HttpClient

_M = TypeVar("_M", bound=BaseModel)

EnumLike = Union[str, Enum]
CallConsentLike = Union[CallConsent, Dict[str, Any]]


class CallsResource:
    """Voice calls API resource (sync)

    Example:
        >>> call = client.calls.create(
        ...     to='+15555550123',
        ...     agent_id='3c4d5e6f-7081-4293-a4b5-c6d7e8f90a1b',
        ...     consent={'type': 'prior_express', 'captured_at': '2026-11-02T15:04:05Z'},
        ...     context='You are calling Jordan to confirm the 3pm appointment.',
        ... )
        >>> print(call.status)  # 'ringing'
        >>> call = client.calls.get(call.id)
        >>> for line in call.transcript or []:
        ...     print(line.speaker, line.text)
    """

    def __init__(self, http: HttpClient):
        self._http = http

    def create(
        self,
        to: str,
        agent_id: str,
        *,
        consent: CallConsentLike,
        from_: Optional[str] = None,
        context: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        record: Optional[bool] = None,
        announce_recording: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        silence_timeout_secs: Optional[int] = None,
        idempotency_key: Optional[str] = None,
    ) -> Call:
        """Place a phone call handled by one of your AI agents. Requires the
        ``calls:write`` scope and a live API key.

        The call is returned while it is still ``ringing``; poll :meth:`get`
        or subscribe to the ``call.started`` and ``call.completed`` webhooks
        to follow it. Nothing is charged until the callee answers.

        Args:
            to: Number to call, in E.164 format. US and Canada only
                (``destination_not_supported`` otherwise).
            agent_id: The AI agent that talks on the call. Calls placed over
                the API always have an agent on the line.
            consent: Required, because an AI agent (Sendly's or your own)
                handles every call placed through the API. Your attestation
                that the person agreed to be called: a ``CallConsent`` or a
                dict with ``type``
                (``prior_express_written`` or ``prior_express``),
                ``captured_at`` (or ``capturedAt``, ISO 8601, not in the
                future) and optional ``source`` (up to 500 characters).
                Stored with the call.
            from_: A voice-enabled number in your workspace. Optional when
                the workspace has one local number that can place calls, or
                none and one toll-free voice number; required otherwise
                (``from_number_required``). Calls can only be placed from US
                and Canadian numbers (``from_number_not_supported``
                otherwise).
            context: Up to 2000 characters added to the agent's instructions
                for this call only, for example who is being called and why.
                Not echoed back.
            metadata: Up to 20 string pairs (keys 1-40 characters of
                ``A-Za-z0-9_.:-``, values up to 500 characters). Stored and
                echoed on every read and in every ``call.*`` webhook.
            record: Record this call (True) or not (False). Defaults to the
                workspace's "Record calls" setting.
            announce_recording: When the call is recorded, the agent says
                "This call is recorded." before its opening line. Defaults to
                the workspace's "Announce recording" setting.
            max_duration_secs: 60-3600, default 3600. The agent says goodbye
                and the call ends with hangup class ``max_duration``.
            silence_timeout_secs: 10-300, default 30. After this much silence
                the agent asks if the person is still there, and hangs up with
                ``silence_timeout`` if the silence lasts as long again.
            idempotency_key: Optional key (1-255 printable ASCII characters)
                sent as the Idempotency-Key header - retrying with the same
                key returns the original call instead of dialling again. When
                omitted, a unique key is generated automatically and reused
                across retry attempts.

        Raises:
            ValidationError: ``to``, ``agent_id`` or ``consent`` is missing.
            InsufficientCreditsError: The balance cannot cover one minute at
                the agent rate (``credits_needed``, ``current_balance``).
            SendlyError: With ``code`` ``consent_required`` (HTTP 400),
                ``do_not_call`` (HTTP 409: the number is on the workspace's
                do-not-call list), ``outside_calling_hours`` (HTTP 422: before
                8am or after 9pm at the recipient's local time; the body's
                ``retryAt`` says when calls open), ``agent_not_found``,
                ``agent_disabled``,
                ``no_voice_number``, ``number_not_found``,
                ``from_number_required``, ``from_number_not_supported``,
                ``e911_required``
                (register an emergency address for the number first with
                ``client.voice.numbers.register_emergency_address``),
                ``lines_busy`` (retry shortly; the body's ``limit`` is
                ``workspace``, ``enterprise`` or ``platform``),
                ``daily_call_limit`` (the body's ``limit`` is ``workspace``,
                ``platform`` or ``from_number``; for ``from_number``,
                ``retryAt`` is the next midnight UTC),
                ``rate_limit_exceeded`` (HTTP 429 from the workspace's calling
                guardrails, with ``limit`` ``calls_per_second`` or
                ``concurrent_dials`` and ``retryAfter`` in seconds),
                ``agent_kind_unsupported`` (HTTP 409: the agent's ``kind`` is
                ``sip`` or ``websocket``, which answer incoming calls only;
                ``custom_llm`` agents can place calls),
                ``outbound_calls_not_enabled`` or ``voice_not_enabled``.

        Example:
            >>> call = client.calls.create(
            ...     to='+15555550123',
            ...     agent_id='3c4d5e6f-7081-4293-a4b5-c6d7e8f90a1b',
            ...     from_='+15555550188',
            ...     consent={
            ...         'type': 'prior_express_written',
            ...         'captured_at': '2026-11-02T15:04:05Z',
            ...         'source': 'https://example.com/quote-form',
            ...     },
            ...     metadata={'crmId': 'lead_8812'},
            ... )
            >>> print(call.id, call.status)
        """
        body = _create_body(
            to,
            agent_id,
            consent,
            from_,
            context,
            metadata,
            record,
            announce_recording,
            max_duration_secs,
            silence_timeout_secs,
        )
        data = self._http.request(
            method="POST", path="/calls", body=body, idempotency_key=idempotency_key
        )
        return _parse(Call, data)

    def list(
        self,
        *,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        status: Optional[EnumLike] = None,
        direction: Optional[EnumLike] = None,
        kind: Optional[EnumLike] = None,
        agent_id: Optional[str] = None,
        agent_kind: Optional[EnumLike] = None,
        to: Optional[str] = None,
        from_: Optional[str] = None,
    ) -> CallListResponse:
        """List calls in the workspace, newest first. Requires the
        ``calls:read`` scope.

        Live calls are reconciled before they are returned, so a ring that
        ran past its deadline shows as ``no_answer``.

        Args:
            limit: Page size, 1-100 (default 50).
            offset: Rows to skip (default 0).
            status: One :class:`~sendly.types.CallStatus` value.
            direction: ``inbound`` or ``outbound``.
            kind: ``pstn`` or ``internal``.
            agent_id: Only calls handled by this agent.
            agent_kind: Only calls answered by this kind of agent:
                ``sendly``, ``custom_llm``, ``sip`` or ``websocket`` (see
                :class:`~sendly.types.VoiceAgentKind`). Calls from before
                agent kinds existed count as ``sendly``.
            to: Exact E.164 match on the called number.
            from_: Exact E.164 match on the calling number.

        Example:
            >>> page = client.calls.list(status='completed', limit=20)
            >>> for call in page.data:
            ...     print(call.id, call.duration_secs, call.credits_charged)
            >>> if page.pagination.has_more:
            ...     page = client.calls.list(status='completed', limit=20, offset=20)
        """
        params = _list_params(
            limit, offset, status, direction, kind, agent_id, agent_kind, to, from_
        )
        data = self._http.request(
            method="GET", path="/calls", params=params if params else None
        )
        return _parse(CallListResponse, data)

    def click_to_call(
        self,
        to: str,
        connect: Dict[str, Any],
        *,
        from_: Optional[str] = None,
        record: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        consent: Optional[CallConsentLike] = None,
        metadata: Optional[Dict[str, str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> HumanCall:
        """Place a call that a person takes instead of an AI agent. Requires the
        ``calls:write`` scope, a live API key, and click-to-call switched on
        for the workspace (``human_calls_not_enabled`` otherwise).

        The same calling hours (8am to 9pm at the recipient's local time),
        do-not-call list, lines and daily minutes apply as for any call, and it
        is charged at the phone call rate.
        Ringing your phone first uses two lines, so that call costs twice
        the rate from the moment the lead answers, and counts as two lines
        and twice its minutes toward the daily limit.
        ``consent`` is optional.

        Args:
            to: Number to call, in E.164 format (US or Canada).
            connect: ``{'type': 'browser'}`` to join from your own web app with
                the token in ``join``, or ``{'type': 'phone', 'number': '+1...'}``
                to have Sendly ring that phone first and dial ``to`` once it
                picks up. An optional ``name`` (up to 100 characters) is shown
                as the caller's name.
            from_: Local voice-enabled workspace number to call from.
            record: Record this call, or not. Defaults to the workspace setting.
                Nothing announces the recording, so tell the other person.
            max_duration_secs: Longest the call may run once answered, 60-3600.
            consent: Optional consent attestation, stored with the call.
            metadata: Up to 20 string values echoed on every read and webhook.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.

        Raises:
            ValidationError: ``to`` is empty or ``connect`` is malformed, or the
                API answered ``invalid_request``.
            SendlyError: With ``code`` ``human_calls_not_enabled`` (HTTP 404),
                ``do_not_call`` (HTTP 409), ``outside_calling_hours``
                (HTTP 422, including the recipient state's stricter hours
                when calling guardrails are on), ``lines_busy`` (HTTP 409),
                ``daily_call_limit`` (HTTP 429) or ``rate_limit_exceeded``
                (HTTP 429, ``limit`` ``calls_per_second`` or
                ``concurrent_dials``).

        Example:
            >>> call = client.calls.click_to_call(
            ...     '+15555550123', {'type': 'browser', 'name': 'Dana'}
            ... )
            >>> print(call.join.url, call.join.expires_at)
        """
        data = self._http.request(
            method="POST",
            path="/calls",
            body=_click_to_call_body(to, connect, from_, record, max_duration_secs, consent, metadata),
            idempotency_key=idempotency_key,
        )
        return _parse(HumanCall, data)

    def join_token(self, id: str) -> HumanCall:
        """Get a new join token for a call placed with connect type browser,
        for a browser that didn't join before its token expired. Once a browser has joined, leaving ends the call. Each token lets
        one browser join this call only and stops working after ten minutes.
        Requires the ``calls:write`` scope and a live API key.

        Raises:
            SendlyError: With ``code`` ``call_not_found`` (HTTP 404),
                ``call_not_joinable`` (HTTP 409) or ``call_ended`` (HTTP 409).
        """
        _require(id, "id")
        data = self._http.request(
            method="POST", path=f"/calls/{quote(id, safe='')}/token", body={}
        )
        return _parse(HumanCall, data)

    def schedule(
        self,
        to: str,
        connect: Dict[str, Any],
        scheduled_at: str,
        *,
        remind_by_sms: Optional[bool] = None,
        from_: Optional[str] = None,
        record: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        consent: Optional[CallConsentLike] = None,
        metadata: Optional[Dict[str, str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> HumanCall:
        """Schedule a call that rings your phone first, then dials ``to`` once
        you pick up, at ``scheduled_at``. Requires the ``calls:write`` scope, a
        live API key, and click-to-call switched on for the workspace.

        The call is returned with ``status`` ``scheduled`` and nothing is
        dialled until then. At that time every check runs again (calling
        hours, do-not-call list, credits, lines and daily minutes); one that
        fails ends the call ``failed`` or ``cancelled`` with a ``hangup_class``
        naming it, and it is not retried. Like any call that rings your phone
        first, it uses two lines and costs twice the phone call rate from the
        moment ``to`` answers.

        Args:
            to: Number to call, in E.164 format (US or Canada).
            connect: ``{'type': 'phone', 'number': '+1...'}``: your own phone,
                rung first. An optional ``name`` (up to 100 characters) is
                shown as the caller's name.
            scheduled_at: When to ring your phone (ISO 8601 with a time zone),
                2 minutes to 30 days ahead. Both numbers must be inside calling
                hours then.
            remind_by_sms: Text your phone a reminder from the ``from`` number
                when it doesn't pick up at the scheduled time. Sent only when
                that number can text yours, and charged like any SMS.
            from_: Local voice-enabled workspace number to call from.
            record: Record this call, or not. Defaults to the workspace setting.
            max_duration_secs: Longest the call may run once answered, 60-3600.
            consent: Optional consent attestation, stored with the call.
            metadata: Up to 20 string values echoed on every read and webhook.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.

        Raises:
            ValidationError: ``to`` or ``scheduled_at`` is empty, ``connect`` is
                not a phone, or the API answered ``invalid_request`` (for
                example ``scheduled_at`` is not 2 minutes to 30 days ahead).
            SendlyError: With ``code`` ``human_calls_not_enabled`` (HTTP 404),
                ``outside_calling_hours`` (HTTP 422) or ``voice_unavailable``
                (HTTP 503).

        Example:
            >>> call = client.calls.schedule(
            ...     '+15555550123',
            ...     {'type': 'phone', 'number': '+15555550142'},
            ...     '2026-12-02T15:00:00Z',
            ...     remind_by_sms=True,
            ... )
            >>> print(call.status, call.scheduled_at)
        """
        data = self._http.request(
            method="POST",
            path="/calls",
            body=_schedule_body(
                to,
                connect,
                scheduled_at,
                remind_by_sms,
                from_,
                record,
                max_duration_secs,
                consent,
                metadata,
            ),
            idempotency_key=idempotency_key,
        )
        return _parse(HumanCall, data)

    def cancel(self, id: str, *, idempotency_key: Optional[str] = None) -> Call:
        """Cancel a scheduled call before it rings. It becomes ``cancelled``
        with ``hangup_class`` ``schedule_cancelled``; cancelling it again
        returns it as it is. Requires the ``calls:write`` scope and a live
        API key.

        Args:
            id: Call identifier.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.

        Raises:
            SendlyError: With ``code`` ``call_not_found`` (HTTP 404) or
                ``call_not_scheduled`` (HTTP 409, the call has already rung or
                ended).
        """
        _require(id, "id")
        data = self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/cancel",
            body={},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    def reschedule(
        self, id: str, scheduled_at: str, *, idempotency_key: Optional[str] = None
    ) -> Call:
        """Move a scheduled call to a new time, while it is still
        ``scheduled``. Requires the ``calls:write`` scope and a live API key.

        Args:
            id: Call identifier.
            scheduled_at: The new time (ISO 8601 with a time zone), 2 minutes
                to 30 days ahead.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.

        Raises:
            ValidationError: ``id`` or ``scheduled_at`` is empty, or the API
                answered ``invalid_request``.
            SendlyError: With ``code`` ``call_not_found`` (HTTP 404),
                ``call_not_scheduled`` (HTTP 409), ``outside_calling_hours``
                (HTTP 422) or ``voice_unavailable`` (HTTP 503).

        Example:
            >>> call = client.calls.reschedule(call.id, '2026-12-03T16:30:00Z')
            >>> print(call.scheduled_at)
        """
        _require(id, "id")
        _require(scheduled_at, "scheduled_at")
        data = self._http.request(
            method="PATCH",
            path=f"/calls/{quote(id, safe='')}",
            body={"scheduledAt": scheduled_at},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    def get(self, id: str) -> Call:
        """Fetch one call. Requires the ``calls:read`` scope.

        Agent-handled calls carry ``transcript`` (a list, empty if nothing
        was said); on every other call it is None. A call from another
        workspace raises ``call_not_found``.

        Args:
            id: Call identifier.
        """
        _require(id, "id")
        data = self._http.request(method="GET", path=f"/calls/{quote(id, safe='')}")
        return _parse(Call, data)

    def hangup(self, id: str, *, idempotency_key: Optional[str] = None) -> Call:
        """End a call. Requires the ``calls:write`` scope and a live API key.

        A ``ringing`` call becomes ``cancelled`` (``hangup_class``
        ``caller_cancelled``), an ``active`` one ``completed``
        (``hangup_class`` ``normal``). A call that has already ended is
        returned unchanged, so this is safe to retry.

        Args:
            id: Call identifier.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.
        """
        _require(id, "id")
        data = self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/hangup",
            body={},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    def transfer(
        self,
        id: str,
        to: Optional[str] = None,
        *,
        idempotency_key: Optional[str] = None,
    ) -> Call:
        """Transfer the caller on an incoming phone call to another number.
        Requires the ``calls:write`` scope and a live API key.

        Works whatever kind of agent is on the call. Returns at once with
        ``transfer.status`` ``pending``; the outcome shows on :meth:`get`
        (``transfer.status``) and, once the caller is handed over, the call
        ends ``completed`` with ``hangup_class`` ``transferred`` (also in the
        ``call.completed`` webhook). A failed transfer leaves the caller on
        the call, with ``transfer.failure_reason`` saying why.

        Args:
            id: Call identifier.
            to: Number to transfer the caller to, in E.164 format: US or
                Canadian, not premium-rate, not the number the caller dialled
                and not a number the agent answers. Left out (not sent), the
                agent's transfer number (``tools.transfer_to``) is used. Any
                other number needs calling out switched on for the workspace.
            idempotency_key: Optional key sent as the Idempotency-Key header;
                generated automatically when omitted.

        Raises:
            ValidationError: ``id`` is empty, or the API answered
                ``invalid_request`` (``to`` is malformed, outside the US and
                Canada, premium-rate, the dialled number or a number the agent
                answers).
            InsufficientCreditsError: The workspace has no credits left.
            SendlyError: With ``code`` ``transfer_to_required`` (HTTP 400, no
                ``to`` and the agent has no transfer number),
                ``outbound_not_enabled`` (HTTP 403, ``to`` is not the agent's
                transfer number and calling out is not switched on),
                ``call_not_found`` (HTTP 404), ``call_not_active`` (HTTP 409,
                the call is not in progress), ``call_not_transferable``
                (HTTP 409, not an incoming phone call), ``transfer_in_progress``
                (HTTP 409, a transfer is already under way, or the call has had
                3 transfer attempts) or ``voice_internal_error`` (HTTP 500).

        Example:
            >>> call = client.calls.transfer(call.id, to='+15555550142')
            >>> print(call.transfer.status)  # 'pending'
        """
        _require(id, "id")
        data = self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/transfer",
            body=_transfer_body(to),
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    def recording(self, id: str) -> CallRecording:
        """Fetch where to download a call's recording. Requires the
        ``calls:read`` scope.

        ``url`` and ``expires_at`` are set only while ``status`` is ``ready``;
        the link is signed and valid for 5 minutes, so fetch it right before
        downloading. Recordings are Ogg/Opus; agent calls are recorded
        dual-channel, the agent on the left channel and the other party on
        the right. ``status`` is ``none`` when nothing was recorded
        (recording off, or the call was never answered).

        Args:
            id: Call identifier.

        Example:
            >>> rec = client.calls.recording(call.id)
            >>> if rec.status == 'ready':
            ...     audio = httpx.get(rec.url).content
        """
        _require(id, "id")
        data = self._http.request(method="GET", path=f"/calls/{quote(id, safe='')}/recording")
        return _parse(CallRecording, data)

    def summary(self, id: str) -> CallSummary:
        """Fetch a call's AI notes (preview). Requires the ``calls:read``
        scope.

        Notes are written shortly after an answered agent call ends, once
        call summaries are switched on (``client.voice.call_summaries``).
        ``status`` is ``none``, ``pending``, ``ready``, ``failed`` or
        ``skipped``; the text fields are set only when ``ready``. The
        ``call.summarized`` webhook fires when they are ready.

        Args:
            id: Call identifier.

        Raises:
            SendlyError: ``call_not_found`` or ``call_summaries_not_enabled``
                (HTTP 404).

        Example:
            >>> notes = client.calls.summary(call.id)
            >>> if notes.status == 'ready':
            ...     print(notes.summary, notes.next_steps)
        """
        _require(id, "id")
        data = self._http.request(method="GET", path=f"/calls/{quote(id, safe='')}/summary")
        return _parse(CallSummary, data)


class AsyncCallsResource:
    """Voice calls API resource (async)"""

    def __init__(self, http: AsyncHttpClient):
        self._http = http

    async def create(
        self,
        to: str,
        agent_id: str,
        *,
        consent: CallConsentLike,
        from_: Optional[str] = None,
        context: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None,
        record: Optional[bool] = None,
        announce_recording: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        silence_timeout_secs: Optional[int] = None,
        idempotency_key: Optional[str] = None,
    ) -> Call:
        """Place a phone call handled by one of your AI agents.
        See :meth:`CallsResource.create`."""
        body = _create_body(
            to,
            agent_id,
            consent,
            from_,
            context,
            metadata,
            record,
            announce_recording,
            max_duration_secs,
            silence_timeout_secs,
        )
        data = await self._http.request(
            method="POST", path="/calls", body=body, idempotency_key=idempotency_key
        )
        return _parse(Call, data)

    async def list(
        self,
        *,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        status: Optional[EnumLike] = None,
        direction: Optional[EnumLike] = None,
        kind: Optional[EnumLike] = None,
        agent_id: Optional[str] = None,
        agent_kind: Optional[EnumLike] = None,
        to: Optional[str] = None,
        from_: Optional[str] = None,
    ) -> CallListResponse:
        """List calls, newest first. See :meth:`CallsResource.list`."""
        params = _list_params(
            limit, offset, status, direction, kind, agent_id, agent_kind, to, from_
        )
        data = await self._http.request(
            method="GET", path="/calls", params=params if params else None
        )
        return _parse(CallListResponse, data)

    async def click_to_call(
        self,
        to: str,
        connect: Dict[str, Any],
        *,
        from_: Optional[str] = None,
        record: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        consent: Optional[CallConsentLike] = None,
        metadata: Optional[Dict[str, str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> HumanCall:
        """Place a call that a person takes. See :meth:`CallsResource.click_to_call`."""
        data = await self._http.request(
            method="POST",
            path="/calls",
            body=_click_to_call_body(to, connect, from_, record, max_duration_secs, consent, metadata),
            idempotency_key=idempotency_key,
        )
        return _parse(HumanCall, data)

    async def join_token(self, id: str) -> HumanCall:
        """Get a new join token. See :meth:`CallsResource.join_token`."""
        _require(id, "id")
        data = await self._http.request(
            method="POST", path=f"/calls/{quote(id, safe='')}/token", body={}
        )
        return _parse(HumanCall, data)

    async def schedule(
        self,
        to: str,
        connect: Dict[str, Any],
        scheduled_at: str,
        *,
        remind_by_sms: Optional[bool] = None,
        from_: Optional[str] = None,
        record: Optional[bool] = None,
        max_duration_secs: Optional[int] = None,
        consent: Optional[CallConsentLike] = None,
        metadata: Optional[Dict[str, str]] = None,
        idempotency_key: Optional[str] = None,
    ) -> HumanCall:
        """Schedule a call that rings your phone first. See :meth:`CallsResource.schedule`."""
        data = await self._http.request(
            method="POST",
            path="/calls",
            body=_schedule_body(
                to,
                connect,
                scheduled_at,
                remind_by_sms,
                from_,
                record,
                max_duration_secs,
                consent,
                metadata,
            ),
            idempotency_key=idempotency_key,
        )
        return _parse(HumanCall, data)

    async def cancel(self, id: str, *, idempotency_key: Optional[str] = None) -> Call:
        """Cancel a scheduled call. See :meth:`CallsResource.cancel`."""
        _require(id, "id")
        data = await self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/cancel",
            body={},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    async def reschedule(
        self, id: str, scheduled_at: str, *, idempotency_key: Optional[str] = None
    ) -> Call:
        """Move a scheduled call to a new time. See :meth:`CallsResource.reschedule`."""
        _require(id, "id")
        _require(scheduled_at, "scheduled_at")
        data = await self._http.request(
            method="PATCH",
            path=f"/calls/{quote(id, safe='')}",
            body={"scheduledAt": scheduled_at},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    async def get(self, id: str) -> Call:
        """Fetch one call. See :meth:`CallsResource.get`."""
        _require(id, "id")
        data = await self._http.request(method="GET", path=f"/calls/{quote(id, safe='')}")
        return _parse(Call, data)

    async def hangup(self, id: str, *, idempotency_key: Optional[str] = None) -> Call:
        """End a call. See :meth:`CallsResource.hangup`."""
        _require(id, "id")
        data = await self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/hangup",
            body={},
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    async def transfer(
        self,
        id: str,
        to: Optional[str] = None,
        *,
        idempotency_key: Optional[str] = None,
    ) -> Call:
        """Transfer the caller on an incoming phone call to another number.
        See :meth:`CallsResource.transfer`."""
        _require(id, "id")
        data = await self._http.request(
            method="POST",
            path=f"/calls/{quote(id, safe='')}/transfer",
            body=_transfer_body(to),
            idempotency_key=idempotency_key,
        )
        return _parse(Call, data)

    async def recording(self, id: str) -> CallRecording:
        """Fetch where to download a call's recording.
        See :meth:`CallsResource.recording`."""
        _require(id, "id")
        data = await self._http.request(
            method="GET", path=f"/calls/{quote(id, safe='')}/recording"
        )
        return _parse(CallRecording, data)

    async def summary(self, id: str) -> CallSummary:
        """Fetch a call's AI notes. See :meth:`CallsResource.summary`."""
        _require(id, "id")
        data = await self._http.request(
            method="GET", path=f"/calls/{quote(id, safe='')}/summary"
        )
        return _parse(CallSummary, data)


def _require(value: Any, name: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"{name} is required")


def _value(value: Optional[EnumLike]) -> Optional[str]:
    if isinstance(value, Enum):
        return str(value.value)
    return value


def _consent_body(consent: Any) -> Dict[str, Any]:
    if isinstance(consent, CallConsent):
        return consent.model_dump(by_alias=True, exclude_none=True)
    if not isinstance(consent, dict) or not consent:
        raise ValidationError("consent is required")
    out: Dict[str, Any] = {}
    kind = consent.get("type")
    if isinstance(kind, Enum):
        kind = kind.value
    if kind is not None:
        out["type"] = kind
    captured = consent.get("captured_at", consent.get("capturedAt"))
    if captured is not None:
        out["capturedAt"] = captured
    if consent.get("source") is not None:
        out["source"] = consent["source"]
    return out


def _create_body(
    to: str,
    agent_id: str,
    consent: Any,
    from_: Optional[str],
    context: Optional[str],
    metadata: Optional[Dict[str, str]],
    record: Optional[bool] = None,
    announce_recording: Optional[bool] = None,
    max_duration_secs: Optional[int] = None,
    silence_timeout_secs: Optional[int] = None,
) -> Dict[str, Any]:
    _require(to, "to")
    _require(agent_id, "agent_id")
    body: Dict[str, Any] = {"to": to, "agentId": agent_id, "consent": _consent_body(consent)}
    if from_ is not None:
        body["from"] = from_
    if context is not None:
        body["context"] = context
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise ValidationError("'metadata' must be a dict of string keys to string values")
        body["metadata"] = metadata
    if record is not None:
        body["record"] = record
    if announce_recording is not None:
        body["announceRecording"] = announce_recording
    if max_duration_secs is not None:
        body["maxDurationSecs"] = max_duration_secs
    if silence_timeout_secs is not None:
        body["silenceTimeoutSecs"] = silence_timeout_secs
    return body


def _connect_body(connect: Any) -> Dict[str, Any]:
    if not isinstance(connect, dict) or connect.get("type") not in ("browser", "phone"):
        raise ValidationError("connect must be {'type': 'browser'} or {'type': 'phone', 'number': ...}")
    out: Dict[str, Any] = {"type": connect["type"]}
    if connect["type"] == "phone":
        number = connect.get("number")
        if not isinstance(number, str) or not number.strip():
            raise ValidationError("connect.number is required for a phone connect")
        out["number"] = number
    if connect.get("name") is not None:
        out["name"] = connect["name"]
    return out


def _click_to_call_body(
    to: str,
    connect: Any,
    from_: Optional[str],
    record: Optional[bool],
    max_duration_secs: Optional[int],
    consent: Any,
    metadata: Optional[Dict[str, str]],
) -> Dict[str, Any]:
    _require(to, "to")
    body: Dict[str, Any] = {"to": to, "connect": _connect_body(connect)}
    if from_ is not None:
        body["from"] = from_
    if record is not None:
        body["record"] = record
    if max_duration_secs is not None:
        body["maxDurationSecs"] = max_duration_secs
    if consent is not None:
        body["consent"] = _consent_body(consent)
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise ValidationError("'metadata' must be a dict of string keys to string values")
        body["metadata"] = metadata
    return body


def _schedule_body(
    to: str,
    connect: Any,
    scheduled_at: str,
    remind_by_sms: Optional[bool],
    from_: Optional[str],
    record: Optional[bool],
    max_duration_secs: Optional[int],
    consent: Any,
    metadata: Optional[Dict[str, str]],
) -> Dict[str, Any]:
    if not isinstance(connect, dict) or connect.get("type") != "phone":
        raise ValidationError("connect must be {'type': 'phone', 'number': ...} for a scheduled call")
    _require(scheduled_at, "scheduled_at")
    body = _click_to_call_body(to, connect, from_, record, max_duration_secs, consent, metadata)
    body["scheduledAt"] = scheduled_at
    if remind_by_sms is not None:
        body["remindBySms"] = remind_by_sms
    return body


def _transfer_body(to: Optional[str]) -> Dict[str, Any]:
    body: Dict[str, Any] = {}
    if to is not None:
        body["to"] = to
    return body


def _list_params(
    limit: Optional[int],
    offset: Optional[int],
    status: Optional[EnumLike],
    direction: Optional[EnumLike],
    kind: Optional[EnumLike],
    agent_id: Optional[str],
    agent_kind: Optional[EnumLike],
    to: Optional[str],
    from_: Optional[str],
) -> Dict[str, Any]:
    params: Dict[str, Any] = {}
    optional: Dict[str, Any] = {
        "limit": limit,
        "offset": offset,
        "status": _value(status),
        "direction": _value(direction),
        "kind": _value(kind),
        "agentId": agent_id,
        "agentKind": _value(agent_kind),
        "to": to,
        "from": from_,
    }
    for key, value in optional.items():
        if value is not None:
            params[key] = value
    return params


def _parse(model: Type[_M], data: Any) -> _M:
    try:
        return model.model_validate(data)
    except PydanticValidationError as e:
        raise _invalid_response(e) from e


def _invalid_response(e: PydanticValidationError) -> SendlyError:
    """Wrap a pydantic schema error as a SendlyError, matching the SDK's idiom."""
    return SendlyError(
        message=f"Invalid API response format: {e}",
        code="invalid_response",
        status_code=200,
    )
