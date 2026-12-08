"""
Sendly Python SDK Types

This module contains all type definitions and data models.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

# ============================================================================
# Enums
# ============================================================================


def _keep_unknown(cls: Any, value: object) -> Any:
    if not isinstance(value, str):
        return None
    member = str.__new__(cls, value)
    member._name_ = "UNKNOWN"
    member._value_ = value
    return member


class MessageStatus(str, Enum):
    """Message delivery status"""

    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    # Read receipts exist on RCS and WhatsApp only - SMS never reports one.
    READ = "read"
    FAILED = "failed"
    BOUNCED = "bounced"
    RETRYING = "retrying"
    RECEIVED = "received"
    UNDELIVERED = "undelivered"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value: object) -> "MessageStatus":
        return cls.UNKNOWN


class SenderType(str, Enum):
    """How the message was sent

    ``EXPLICIT`` is a number of yours: the ``from`` you passed, your verified
    toll-free number or the sender your workspace is authorized to use. A
    sender type this version does not know is kept: its ``value`` is the
    string the API sent and its ``name`` is ``UNKNOWN``.
    """

    NUMBER_POOL = "number_pool"
    ALPHANUMERIC = "alphanumeric"
    SANDBOX = "sandbox"
    EXPLICIT = "explicit"

    @classmethod
    def _missing_(cls, value: object) -> Any:
        return _keep_unknown(cls, value)


class MessageType(str, Enum):
    """Message type for compliance classification"""

    MARKETING = "marketing"
    TRANSACTIONAL = "transactional"


class PricingTier(str, Enum):
    """SMS pricing tier"""

    DOMESTIC = "domestic"
    TIER1 = "tier1"
    TIER2 = "tier2"
    TIER3 = "tier3"


# ============================================================================
# Configuration
# ============================================================================


class SendlyConfig(BaseModel):
    """Configuration options for the Sendly client"""

    api_key: str = Field(..., description="Your Sendly API key")
    base_url: str = Field(
        default="https://sendly.live/api/v1",
        description="Base URL for the Sendly API",
    )
    timeout: float = Field(
        default=30.0,
        description="Request timeout in seconds",
    )
    max_retries: int = Field(
        default=3,
        description="Maximum number of retry attempts",
    )
    organization_id: Optional[str] = Field(
        default=None,
        description="Organization ID for multi-workspace support",
    )


# ============================================================================
# Messages
# ============================================================================


class SendMessageRequest(BaseModel):
    """Request payload for sending an SMS message"""

    to: str = Field(
        ...,
        description="Destination phone number in E.164 format",
        examples=["+15551234567"],
    )
    text: str = Field(
        ...,
        description="Message content",
        min_length=1,
    )
    from_: Optional[str] = Field(
        default=None,
        alias="from",
        description="Sender ID or phone number",
    )
    message_type: Optional[MessageType] = Field(
        default=None,
        alias="messageType",
        description="Message type: 'marketing' (default, subject to quiet hours) or 'transactional' (24/7)",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Custom JSON metadata to attach to the message (max 4KB)",
    )
    media_urls: Optional[List[str]] = Field(
        default=None,
        alias="mediaUrls",
        description="List of media URLs for MMS (images, videos, etc.)",
    )

    model_config = ConfigDict(populate_by_name=True)


class Message(BaseModel):
    """A sent or received SMS message"""

    id: str = Field(..., description="Unique message identifier")
    to: str = Field(..., description="Destination phone number")
    from_: Optional[str] = Field(
        default=None, alias="from", description="Sender ID or phone number"
    )
    text: str = Field(..., description="Message content")
    status: MessageStatus = Field(..., description="Delivery status")
    direction: Literal["outbound", "inbound"] = Field(
        default="outbound",
        description=(
            "Message direction, or 'outbound' when the response does not report one. "
            "Sending, GET /messages, GET /messages/{id} and the conversation thread "
            "all report it. Use reported_direction to tell a real direction from an "
            "unreported one."
        ),
    )
    reported_direction: Optional[Literal["outbound", "inbound"]] = Field(
        default=None,
        validation_alias=AliasChoices("direction"),
        exclude=True,
        description=(
            "Direction as the response actually reported it, or None when it carried no "
            "direction. None does not mean outbound."
        ),
    )
    error: Optional[str] = Field(default=None, description="Error message if failed")
    segments: int = Field(
        default=1,
        description=(
            "Number of SMS segments, or 1 when the response does not report a count. "
            "Every send, simulated or live, GET /messages, GET /messages/{id} and the "
            "conversation thread report it. Use reported_segments to tell a real count "
            "from an unreported one."
        ),
    )
    reported_segments: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices("segments"),
        exclude=True,
        description=(
            "Segment count as the response actually reported it, or None when it carried "
            "no count."
        ),
    )
    credits_used: int = Field(
        default=0,
        alias="creditsUsed",
        description=(
            "Credits charged, or 0 when the response does not report a charge. "
            "Every send reports it: a simulated send (test key or sandbox destination) "
            "reports 0, because nothing was charged. GET /messages, GET /messages/{id} "
            "and the conversation thread report it too. Use reported_credits_used to "
            "tell a real 0 from an unreported one."
        ),
    )
    reported_credits_used: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices("creditsUsed", "credits_used"),
        exclude=True,
        description=(
            "Credits charged as the response actually reported it, or None when it "
            "carried no charge."
        ),
    )
    is_sandbox: bool = Field(
        default=False,
        alias="isSandbox",
        description=(
            "Sandbox mode flag, or False when the response does not report one. No send "
            "response carries it, simulated or live, so a test-key send reads False here "
            "even though the message was a sandbox message. GET /messages, "
            "GET /messages/{id} and the conversation thread report it. Use "
            "reported_is_sandbox to tell a real False from an unreported one."
        ),
    )
    reported_is_sandbox: Optional[bool] = Field(
        default=None,
        validation_alias=AliasChoices("isSandbox", "is_sandbox"),
        exclude=True,
        description=(
            "Sandbox flag as the response actually reported it, or None when it carried "
            "no flag. None does not mean the message was live."
        ),
    )
    sender_type: Optional[SenderType] = Field(
        default=None, alias="senderType", description="How the message was sent"
    )
    telnyx_message_id: Optional[str] = Field(
        default=None, alias="telnyxMessageId", description="Carrier message ID for tracking"
    )
    warning: Optional[str] = Field(
        default=None, description="Warning message (e.g., when 'from' is ignored)"
    )
    sender_note: Optional[str] = Field(
        default=None, alias="senderNote", description="Note about sender behavior"
    )
    created_at: Optional[str] = Field(
        default=None, alias="createdAt", description="Creation timestamp"
    )
    delivered_at: Optional[str] = Field(
        default=None, alias="deliveredAt", description="Delivery timestamp"
    )
    error_code: Optional[str] = Field(
        default=None, alias="errorCode", description="Error code if delivery failed"
    )
    retry_count: int = Field(
        default=0,
        alias="retryCount",
        description=(
            "Number of delivery retry attempts, or 0 when the response does not report "
            "a count. No send response carries it, simulated or live. GET /messages, "
            "GET /messages/{id} and the conversation thread report it. Use "
            "reported_retry_count to tell a real 0 from an unreported one."
        ),
    )
    reported_retry_count: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices("retryCount", "retry_count"),
        exclude=True,
        description=(
            "Retry count as the response actually reported it, or None when it carried "
            "no count."
        ),
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, description="Custom metadata attached to the message"
    )
    ai_metadata: Optional[Dict[str, Any]] = Field(
        default=None, alias="aiMetadata", description="AI classification metadata for inbound messages"
    )
    message_format: Optional[str] = Field(
        default=None,
        description="The channel and format the message was sent in: sms, mms, whatsapp or rcs",
    )
    batch_id: Optional[str] = Field(
        default=None, description="The batch that sent the message, for a batch message"
    )
    media_urls: Optional[List[str]] = Field(
        default=None, description="The message's media URLs, when it has media"
    )
    fallback: Optional["WhatsAppSmsFallback"] = Field(
        default=None,
        description=(
            "On a WhatsApp message sent with fallback_to_sms: what happened to "
            "its SMS fallback"
        ),
    )
    fallback_of: Optional[str] = Field(
        default=None,
        alias="fallbackOf",
        description="On an SMS fallback: the id of the WhatsApp message it replaced",
    )

    model_config = ConfigDict(populate_by_name=True)


class MessageListPagination(BaseModel):
    """Where a page of messages sits in the full list"""

    total: int = Field(..., description="Number of messages that match the filters")
    limit: int = Field(..., description="Page size")
    offset: int = Field(..., description="Number of messages skipped")
    page: Optional[int] = Field(default=None, description="Page number, counted from 1")
    total_pages: Optional[int] = Field(
        default=None, alias="totalPages", description="Number of pages"
    )
    has_more: bool = Field(..., alias="hasMore", description="Whether another page follows")

    model_config = ConfigDict(populate_by_name=True)


class MessageListResponse(BaseModel):
    """Response from listing messages"""

    data: List[Message] = Field(..., description="List of messages")
    count: int = Field(
        ...,
        description=(
            "Number of messages in this page. pagination.total is the number that "
            "match the filters"
        ),
    )
    pagination: Optional[MessageListPagination] = Field(
        default=None, description="Total, page and whether another page follows"
    )


class ListMessagesOptions(BaseModel):
    """Options for listing messages"""

    limit: Optional[int] = Field(
        default=50,
        ge=1,
        le=100,
        description="Maximum number of messages to return",
    )


# ============================================================================
# Media
# ============================================================================


class MediaFile(BaseModel):
    """An uploaded media file for MMS"""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(..., description="Unique media file identifier")
    url: str = Field(..., description="Public URL of the uploaded media")
    content_type: str = Field(..., alias="contentType", description="MIME type of the file")
    size_bytes: int = Field(..., alias="sizeBytes", description="File size in bytes")


# ============================================================================
# Scheduled Messages
# ============================================================================


class ScheduledMessageStatus(str, Enum):
    """Scheduled message status

    Once a scheduled message goes out, its delivery receipts update the
    status to ``DELIVERED`` or ``BOUNCED``. A status this version does not
    know is kept: its ``value`` is the string the API sent and its ``name``
    is ``UNKNOWN``.
    """

    SCHEDULED = "scheduled"
    SENT = "sent"
    CANCELLED = "cancelled"
    FAILED = "failed"
    DELIVERED = "delivered"
    BOUNCED = "bounced"

    @classmethod
    def _missing_(cls, value: object) -> Any:
        return _keep_unknown(cls, value)


class ScheduleMessageRequest(BaseModel):
    """Request payload for scheduling an SMS message"""

    to: str = Field(
        ...,
        description="Destination phone number in E.164 format",
    )
    text: str = Field(
        ...,
        description="Message content",
        min_length=1,
    )
    scheduled_at: str = Field(
        ...,
        alias="scheduledAt",
        description="When to send (ISO 8601, must be > 1 minute in future)",
    )
    from_: Optional[str] = Field(
        default=None,
        alias="from",
        description="Sender ID (for international destinations only)",
    )
    message_type: Optional[MessageType] = Field(
        default=None,
        alias="messageType",
        description="Message type: 'marketing' (default, subject to quiet hours) or 'transactional' (24/7)",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Custom JSON metadata to attach to the message (max 4KB)",
    )
    timezone: Optional[str] = Field(
        default=None,
        description=(
            "Stored with the message and returned as sent (default UTC). "
            "It does not change how scheduled_at is read"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class ScheduledMessage(BaseModel):
    """A scheduled SMS message"""

    id: str = Field(..., description="Unique message identifier")
    to: str = Field(..., description="Destination phone number")
    from_: Optional[str] = Field(default=None, alias="from", description="Sender ID")
    text: str = Field(..., description="Message content")
    status: ScheduledMessageStatus = Field(..., description="Current status")
    scheduled_at: str = Field(..., alias="scheduledAt", description="When message is scheduled")
    timezone: Optional[str] = Field(
        default=None, description="The time zone the message was scheduled with, as sent"
    )
    credits_reserved: int = Field(
        default=0, alias="creditsReserved", description="Credits reserved"
    )
    error: Optional[str] = Field(default=None, description="Error message if failed")
    created_at: Optional[str] = Field(
        default=None, alias="createdAt", description="Creation timestamp"
    )
    cancelled_at: Optional[str] = Field(
        default=None, alias="cancelledAt", description="Cancellation timestamp"
    )
    sent_at: Optional[str] = Field(default=None, alias="sentAt", description="Sent timestamp")

    model_config = ConfigDict(populate_by_name=True)


class ScheduledMessageListResponse(BaseModel):
    """Response from listing scheduled messages"""

    data: List[ScheduledMessage] = Field(..., description="List of scheduled messages")
    count: int = Field(..., description="Total count")


class ListScheduledMessagesOptions(BaseModel):
    """Options for listing scheduled messages"""

    limit: Optional[int] = Field(
        default=50,
        ge=1,
        le=100,
        description="Maximum number of messages to return",
    )
    offset: Optional[int] = Field(
        default=0,
        ge=0,
        description="Number of messages to skip",
    )
    status: Optional[ScheduledMessageStatus] = Field(
        default=None,
        description="Filter by status",
    )


class CancelledMessageResponse(BaseModel):
    """Response from cancelling a scheduled message"""

    id: str = Field(..., description="Message ID")
    status: Literal["cancelled"] = Field(..., description="Status (always cancelled)")
    credits_refunded: int = Field(..., alias="creditsRefunded", description="Credits refunded")
    cancelled_at: Optional[str] = Field(
        default=None,
        alias="cancelledAt",
        description=(
            "Cancellation timestamp. Always None from the API - the cancel endpoint "
            "does not return this field"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Batch Messages
# ============================================================================


MAX_BATCH_MESSAGES = 10_000


class BatchStatus(str, Enum):
    """Batch status"""

    PROCESSING = "processing"
    COMPLETED = "completed"
    PARTIAL_FAILURE = "partial_failure"
    FAILED = "failed"


class BatchMessageItem(BaseModel):
    """A single message in a batch request"""

    to: str = Field(..., description="Destination phone number in E.164 format")
    text: str = Field(..., description="Message content")
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Per-message metadata (max 4KB, merged with batch metadata)",
    )


class BatchMessageRequest(BaseModel):
    """Request payload for sending batch messages"""

    messages: List[BatchMessageItem] = Field(
        ...,
        description="Array of messages to send (max 10,000)",
        min_length=1,
        max_length=MAX_BATCH_MESSAGES,
    )
    from_: Optional[str] = Field(
        default=None,
        alias="from",
        description="Sender ID (for international destinations only)",
    )
    message_type: Optional[MessageType] = Field(
        default=None,
        alias="messageType",
        description="Message type: 'marketing' (default, subject to quiet hours) or 'transactional' (24/7)",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Shared metadata for all messages in the batch (max 4KB)",
    )

    model_config = ConfigDict(populate_by_name=True)


class BatchMessageResult(BaseModel):
    """Result for a single message in a batch"""

    id: Optional[str] = Field(default=None, description="Message ID (absent for failed messages)")
    to: str = Field(..., description="Destination phone number")
    status: str = Field(..., description="Current message status")
    error: Optional[str] = Field(default=None, description="Error message (if failed)")
    created_at: Optional[str] = Field(default=None, alias="createdAt", description="When the message was created")
    delivered_at: Optional[str] = Field(default=None, alias="deliveredAt", description="When the message was delivered")


class BatchMessageResponse(BaseModel):
    """Response from sending batch messages"""

    batch_id: str = Field(
        ...,
        alias="batchId",
        validation_alias=AliasChoices("batchId", "id"),
        serialization_alias="batchId",
        description="Unique batch identifier (send returns 'batchId', status and list return 'id')",
    )
    status: BatchStatus = Field(..., description="Current batch status")
    total: int = Field(..., description="Total number of messages")
    queued: Optional[int] = Field(
        default=None,
        description=(
            "Messages queued successfully. None on the send response, which omits it; "
            "batch status and list responses always carry it"
        ),
    )
    sent: int = Field(..., description="Messages sent")
    failed: int = Field(..., description="Messages that failed")
    credits_used: int = Field(..., alias="creditsUsed", description="Total credits used")
    messages: List[BatchMessageResult] = Field(
        default_factory=list,
        description=(
            "Individual message results. Empty on the list response, which omits them, "
            "and on a send that was accepted as 'processing'"
        ),
    )
    delivered: Optional[int] = Field(
        default=None,
        description=(
            "Messages confirmed delivered. None on the send response, which omits it; "
            "batch status and list responses always carry it"
        ),
    )
    credits_reserved: Optional[int] = Field(
        default=None,
        alias="creditsReserved",
        description=(
            "Credits held for the batch. None on the send response, which omits it; "
            "batch status and list responses always carry it"
        ),
    )
    credits_refunded: Optional[int] = Field(
        default=None,
        alias="creditsRefunded",
        description=(
            "Credits returned for skipped, failed, or over-reserved messages. "
            "Every batch response carries it, send included"
        ),
    )
    created_at: Optional[str] = Field(
        default=None,
        alias="createdAt",
        description=(
            "Creation timestamp. None on the send response, which omits it; "
            "batch status and list responses always carry it"
        ),
    )
    completed_at: Optional[str] = Field(
        default=None, alias="completedAt", description="Completion timestamp"
    )

    model_config = ConfigDict(populate_by_name=True)


class BatchListResponse(BaseModel):
    """Response from listing batches"""

    data: List[BatchMessageResponse] = Field(..., description="List of batches")
    count: int = Field(..., description="Total count")


class ListBatchesOptions(BaseModel):
    """Options for listing batches"""

    limit: Optional[int] = Field(
        default=50,
        ge=1,
        le=100,
        description="Maximum number of batches to return",
    )
    offset: Optional[int] = Field(
        default=0,
        ge=0,
        description="Number of batches to skip",
    )
    status: Optional[BatchStatus] = Field(
        default=None,
        description="Filter by status",
    )


# ============================================================================
# Group MMS
# ============================================================================


class SendGroupMessageRequest(BaseModel):
    """Request payload for sending a group MMS (2-8 US/CA recipients)"""

    to: List[str] = Field(
        ...,
        description="Group recipients in E.164 format (2-8 US/CA numbers)",
        min_length=2,
        max_length=8,
    )
    text: Optional[str] = Field(default=None, description="Message content")
    from_: Optional[str] = Field(
        default=None, alias="from", description="Sender ID or phone number"
    )
    media_urls: Optional[List[str]] = Field(
        default=None, alias="mediaUrls", description="Media URLs for the group MMS"
    )
    message_type: Optional[MessageType] = Field(
        default=None,
        alias="messageType",
        description="Message type: 'marketing' or 'transactional' (default)",
    )

    model_config = ConfigDict(populate_by_name=True)


class GroupRecipient(BaseModel):
    """A recipient of a group MMS and its delivery status"""

    phone_number: str = Field(..., alias="phoneNumber", description="Recipient in E.164 format")
    status: Optional[str] = Field(default=None, description="Delivery status for this recipient")

    model_config = ConfigDict(populate_by_name=True)


class GroupMessageResponse(BaseModel):
    """Response from sending a group MMS"""

    id: str = Field(..., description="Unique message identifier")
    status: str = Field(..., description="Delivery status ('sent' or 'delivered')")
    to: List[str] = Field(..., description="Recipients the group message was sent to")
    recipients: Optional[List[GroupRecipient]] = Field(
        default=None,
        description=(
            "Each recipient with its delivery status. Reported by a live send; None "
            "on a simulated send"
        ),
    )
    group_message_id: Optional[str] = Field(
        default=None,
        description="Stable group thread identifier (grp_xxx), when available",
    )
    simulated: Optional[bool] = Field(
        default=None, description="True when sent from a sandbox/test key"
    )

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _split_recipients(cls, data: Any) -> Any:
        if not isinstance(data, dict) or not isinstance(data.get("to"), list):
            return data
        entries = [r for r in data["to"] if isinstance(r, dict)]
        if not entries:
            return data
        to = [
            r.get("phoneNumber", r.get("phone_number")) if isinstance(r, dict) else r
            for r in data["to"]
        ]
        return {**data, "to": to, "recipients": data.get("recipients") or entries}


# ============================================================================
# AI Enhance
# ============================================================================


class EnhanceMessageResponse(BaseModel):
    """Response from the AI message-enhancement endpoint"""

    enhanced: str = Field(..., description="Enhanced message text (<=160 chars)")
    explanation: str = Field(
        ...,
        description="Why the message changed; empty when AI was unavailable",
    )
    model: Optional[str] = Field(
        default=None, description="Model that produced the enhancement"
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Errors
# ============================================================================


class ApiErrorResponse(BaseModel):
    """Error response from the API"""

    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    credits_needed: Optional[int] = Field(
        default=None, alias="creditsNeeded", description="Credits needed"
    )
    current_balance: Optional[int] = Field(
        default=None, alias="currentBalance", description="Current balance"
    )
    retry_after: Optional[int] = Field(
        default=None, alias="retryAfter", description="Seconds to wait"
    )
    attempts_remaining: Optional[int] = Field(
        default=None,
        alias="attemptsRemaining",
        description=(
            "Attempts left after a wrong code "
            "(whatsapp_verification_code_invalid)"
        ),
    )

    model_config = ConfigDict(populate_by_name=True, extra="allow")


# ============================================================================
# Rate Limiting
# ============================================================================


class RateLimitInfo(BaseModel):
    """Rate limit information from response headers"""

    limit: int = Field(..., description="Max requests per window")
    remaining: int = Field(..., description="Remaining requests")
    reset: int = Field(..., description="Seconds until reset")


# ============================================================================
# Constants
# ============================================================================

# Credits per SMS by tier
CREDITS_PER_SMS: Dict[PricingTier, int] = {
    PricingTier.DOMESTIC: 2,
    PricingTier.TIER1: 8,
    PricingTier.TIER2: 12,
    PricingTier.TIER3: 16,
}

# Supported countries by tier
SUPPORTED_COUNTRIES: Dict[PricingTier, List[str]] = {
    PricingTier.DOMESTIC: ["US", "CA"],
    PricingTier.TIER1: ["GB", "PL", "PT", "RO", "CZ", "HU", "CN", "KR", "IN", "PH", "TH", "VN"],
    PricingTier.TIER2: [
        "FR",
        "ES",
        "SE",
        "NO",
        "DK",
        "FI",
        "IE",
        "JP",
        "AU",
        "NZ",
        "SG",
        "HK",
        "MY",
        "ID",
        "BR",
        "AR",
        "CL",
        "CO",
        "ZA",
        "GR",
    ],
    PricingTier.TIER3: [
        "DE",
        "IT",
        "NL",
        "BE",
        "AT",
        "CH",
        "MX",
        "IL",
        "AE",
        "SA",
        "EG",
        "NG",
        "KE",
        "TW",
        "PK",
        "TR",
    ],
}

# All supported country codes
ALL_SUPPORTED_COUNTRIES: List[str] = [
    country for countries in SUPPORTED_COUNTRIES.values() for country in countries
]


# ============================================================================
# Sandbox Test Numbers
# ============================================================================


class SandboxTestNumbers:
    """Test phone numbers for sandbox mode.
    Use these with test API keys (sk_test_*) to simulate different scenarios.
    """

    SUCCESS = "+15005550000"  # Always succeeds - any number not in error list succeeds
    INVALID = "+15005550001"  # Fails with invalid_number error
    UNROUTABLE = "+15005550002"  # Fails with unroutable destination error
    QUEUE_FULL = "+15005550003"  # Fails with queue_full error
    RATE_LIMITED = "+15005550004"  # Fails with rate_limit_exceeded error
    CARRIER_VIOLATION = "+15005550006"  # Fails with carrier_violation error


SANDBOX_TEST_NUMBERS = SandboxTestNumbers()


# ============================================================================
# Webhooks
# ============================================================================


class WebhookEventType(str, Enum):
    """Webhook event types"""

    MESSAGE_SENT = "message.sent"
    MESSAGE_DELIVERED = "message.delivered"
    MESSAGE_READ = "message.read"
    MESSAGE_FAILED = "message.failed"
    MESSAGE_BOUNCED = "message.bounced"
    MESSAGE_RETRYING = "message.retrying"
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_OPT_OUT = "message.opt_out"
    MESSAGE_OPT_IN = "message.opt_in"
    VERIFICATION_CREATED = "verification.created"
    VERIFICATION_DELIVERED = "verification.delivered"
    VERIFICATION_VERIFIED = "verification.verified"
    VERIFICATION_EXPIRED = "verification.expired"
    VERIFICATION_FAILED = "verification.failed"
    VERIFICATION_RESENT = "verification.resent"
    VERIFICATION_DELIVERY_FAILED = "verification.delivery_failed"
    CONVERSATION_CREATED = "conversation.created"
    CONVERSATION_UPDATED = "conversation.updated"
    DRAFT_CREATED = "draft.created"
    DRAFT_APPROVED = "draft.approved"
    DRAFT_REJECTED = "draft.rejected"
    CONTACT_AUTO_FLAGGED = "contact.auto_flagged"
    CONTACT_MARKED_VALID = "contact.marked_valid"
    CONTACTS_LOOKUP_COMPLETED = "contacts.lookup_completed"
    CONTACTS_BULK_MARKED_VALID = "contacts.bulk_marked_valid"
    BRAND_VERIFIED = "brand.verified"
    BRAND_FAILED = "brand.failed"
    CAMPAIGN_APPROVED = "campaign.approved"
    CAMPAIGN_REJECTED = "campaign.rejected"
    CAMPAIGN_SUSPENDED = "campaign.suspended"
    ASSIGNMENT_CONFIRMED = "assignment.confirmed"
    ASSIGNMENT_FAILED = "assignment.failed"
    RCS_BRAND_VERIFIED = "rcs_brand.verified"
    RCS_BRAND_FAILED = "rcs_brand.failed"
    RCS_AGENT_TESTING = "rcs_agent.testing"
    RCS_AGENT_LIVE = "rcs_agent.live"
    RCS_AGENT_REJECTED = "rcs_agent.rejected"
    RCS_AGENT_ACTION_REQUIRED = "rcs_agent.action_required"
    PORT_COMPLETED = "port.completed"
    PORT_OUT_REQUESTED = "port_out.requested"
    PORT_OUT_COMPLETED = "port_out.completed"
    PORT_OUT_REJECTED = "port_out.rejected"
    PORT_OUT_CANCELLED = "port_out.cancelled"
    NUMBER_ACTIVATED = "number.activated"
    NUMBER_FAILED = "number.failed"
    NUMBER_REQUIREMENTS_REQUIRED = "number.requirements_required"
    NUMBER_RELEASED = "number.released"
    NUMBER_HEALTH_CHANGED = "number.health_changed"
    WHATSAPP_ACCOUNT_CONNECTED = "whatsapp_account.connected"
    WHATSAPP_ACCOUNT_FAILED = "whatsapp_account.failed"
    WHATSAPP_TEMPLATE_APPROVED = "whatsapp_template.approved"
    WHATSAPP_TEMPLATE_REJECTED = "whatsapp_template.rejected"
    WHATSAPP_TEMPLATE_PAUSED = "whatsapp_template.paused"
    CALL_STARTED = "call.started"
    CALL_COMPLETED = "call.completed"
    CALL_RECORDING_READY = "call.recording.ready"
    CALL_SCHEDULED = "call.scheduled"
    CALL_SCHEDULE_CANCELLED = "call.schedule_cancelled"
    CALL_FORWARDED = "call.forwarded"
    CALL_MISSED = "call.missed"
    CALL_VOICEMAIL = "call.voicemail"
    CALL_SUMMARIZED = "call.summarized"
    CALL_TRANSFERRED = "call.transferred"
    CALL_INITIATED = "call.initiated"
    CALL_RINGING = "call.ringing"
    CALL_NO_ANSWER = "call.no_answer"
    CALL_MACHINE_DETECTED = "call.machine_detected"
    CALL_TRANSCRIBED = "call.transcribed"
    SHORT_CODE_ACTION_REQUIRED = "short_code.action_required"
    SHORT_CODE_REJECTED = "short_code.rejected"
    SHORT_CODE_FILED = "short_code.filed"
    SHORT_CODE_LIVE = "short_code.live"
    SHORT_CODE_SUSPENDED = "short_code.suspended"
    SHORT_CODE_REACTIVATED = "short_code.reactivated"
    SHORT_CODE_CANCELLED = "short_code.cancelled"
    SHORT_CODE_PAYMENT_SUCCEEDED = "short_code.payment_succeeded"
    SHORT_CODE_PAYMENT_FAILED = "short_code.payment_failed"


class ListHealthEventSource(str, Enum):
    """Source of a list-health event (frozen enum)."""

    SEND_FAILURE = "send_failure"
    CARRIER_LOOKUP = "carrier_lookup"
    USER_ACTION = "user_action"
    BULK_MARK_VALID = "bulk_mark_valid"


class WebhookMode(str, Enum):
    """Webhook event mode filter"""

    ALL = "all"  # Receive both test and live events
    TEST = "test"  # Only sandbox/test events
    LIVE = "live"  # Only production events (requires verification)


class CircuitState(str, Enum):
    """Circuit breaker state for webhook delivery"""

    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class DeliveryStatus(str, Enum):
    """Webhook delivery status"""

    PENDING = "pending"
    DELIVERED = "delivered"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Webhook(BaseModel):
    """A configured webhook endpoint"""

    id: str = Field(..., description="Unique webhook identifier (whk_xxx)")
    url: str = Field(..., description="HTTPS endpoint URL")
    events: List[str] = Field(..., description="Event types subscribed to")
    description: Optional[str] = Field(default=None, description="Optional description")
    mode: WebhookMode = Field(default=WebhookMode.ALL, description="Event mode filter")
    is_active: bool = Field(..., alias="isActive", description="Whether webhook is active")
    failure_count: int = Field(default=0, alias="failureCount", description="Consecutive failures")
    last_failure_at: Optional[str] = Field(
        default=None, alias="lastFailureAt", description="Last failure timestamp"
    )
    circuit_state: CircuitState = Field(
        default=CircuitState.CLOSED, alias="circuitState", description="Circuit breaker state"
    )
    circuit_opened_at: Optional[str] = Field(
        default=None, alias="circuitOpenedAt", description="When circuit was opened"
    )
    api_version: str = Field(default="2024-01", alias="apiVersion", description="API version")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Custom metadata")
    created_at: str = Field(..., alias="createdAt", description="Creation timestamp")
    updated_at: str = Field(..., alias="updatedAt", description="Last update timestamp")
    total_deliveries: int = Field(default=0, alias="totalDeliveries", description="Total attempts")
    successful_deliveries: int = Field(
        default=0, alias="successfulDeliveries", description="Successful deliveries"
    )
    success_rate: float = Field(default=0, alias="successRate", description="Success rate (0-100)")
    last_delivery_at: Optional[str] = Field(
        default=None, alias="lastDeliveryAt", description="Last successful delivery"
    )

    model_config = ConfigDict(populate_by_name=True)

    @field_validator("metadata", mode="before")
    @classmethod
    def _object_metadata(cls, value: Any) -> Any:
        return value if isinstance(value, dict) else {}


class WebhookCreatedResponse(Webhook):
    """Response when creating a webhook (includes secret once)"""

    secret: str = Field(..., description="Webhook signing secret - only shown once!")


class CreateWebhookOptions(BaseModel):
    """Options for creating a webhook"""

    url: str = Field(..., description="HTTPS endpoint URL")
    events: List[str] = Field(..., description="Event types to subscribe to")
    description: Optional[str] = Field(default=None, description="Optional description")
    mode: Optional[WebhookMode] = Field(
        default=None, description="Event mode filter (all, test, live)"
    )
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")


class UpdateWebhookOptions(BaseModel):
    """Options for updating a webhook"""

    url: Optional[str] = Field(default=None, description="New URL")
    events: Optional[List[str]] = Field(default=None, description="New event subscriptions")
    description: Optional[str] = Field(default=None, description="New description")
    is_active: Optional[bool] = Field(default=None, alias="isActive", description="Enable/disable")
    mode: Optional[WebhookMode] = Field(
        default=None, description="Event mode filter (all, test, live)"
    )
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")

    model_config = ConfigDict(populate_by_name=True)


class WebhookDelivery(BaseModel):
    """A webhook delivery attempt"""

    id: str = Field(..., description="Unique delivery identifier (del_xxx)")
    webhook_id: str = Field(..., alias="webhookId", description="Webhook ID")
    event_id: str = Field(..., alias="eventId", description="Event ID for idempotency")
    event_type: str = Field(..., alias="eventType", description="Event type")
    attempt_number: int = Field(..., alias="attemptNumber", description="Attempt number (1-6)")
    max_attempts: int = Field(..., alias="maxAttempts", description="Maximum attempts")
    status: DeliveryStatus = Field(..., description="Delivery status")
    response_status_code: Optional[int] = Field(
        default=None, alias="responseStatusCode", description="HTTP status code"
    )
    response_time_ms: Optional[int] = Field(
        default=None, alias="responseTimeMs", description="Response time in ms"
    )
    error_message: Optional[str] = Field(
        default=None, alias="errorMessage", description="Error message"
    )
    error_code: Optional[str] = Field(default=None, alias="errorCode", description="Error code")
    next_retry_at: Optional[str] = Field(
        default=None, alias="nextRetryAt", description="Next retry time"
    )
    created_at: str = Field(..., alias="createdAt", description="Creation timestamp")
    delivered_at: Optional[str] = Field(
        default=None, alias="deliveredAt", description="Delivery timestamp"
    )

    model_config = ConfigDict(populate_by_name=True)


class WebhookTestResult(BaseModel):
    """Response from testing a webhook"""

    success: bool = Field(..., description="Whether test was successful")
    status_code: Optional[int] = Field(
        default=None, alias="statusCode", description="HTTP status code"
    )
    response_time_ms: Optional[int] = Field(
        default=None, alias="responseTimeMs", description="Response time in ms"
    )
    error: Optional[str] = Field(default=None, description="Error message if failed")

    model_config = ConfigDict(populate_by_name=True)


class WebhookSecretRotation(BaseModel):
    """Response from rotating webhook secret

    Deliveries are signed with the new secret as soon as the rotation returns,
    so have your endpoint accept both the old and the new secret until the new
    one is deployed.
    """

    webhook: Optional[Webhook] = Field(
        default=None, description="Not returned by the API; always None"
    )
    new_secret: str = Field(
        ...,
        alias="newSecret",
        description="New signing secret - shown only once",
    )
    secret: Optional[str] = Field(
        default=None, description="New signing secret (the same value as new_secret)"
    )
    old_secret_expires_at: Optional[str] = Field(
        default=None,
        alias="oldSecretExpiresAt",
        description=(
            "Not returned by the API; always None. The old secret stops signing "
            "deliveries as soon as the rotation returns"
        ),
    )
    message: str = Field(..., description="Message about the rotation")
    success: bool = Field(default=True, description="Whether the secret was rotated")
    id: Optional[str] = Field(default=None, description="Webhook ID")
    new_secret_version: Optional[int] = Field(
        default=None,
        alias="newSecretVersion",
        description=(
            "The webhook's secret version as the API reports it. Rotating through "
            "the API does not change it, so it does not count rotations"
        ),
    )
    grace_period_hours: Optional[int] = Field(
        default=None,
        alias="gracePeriodHours",
        description=(
            "Grace period the API reports, in hours. Deliveries are signed with the "
            "new secret as soon as the rotation returns"
        ),
    )
    rotated_at: Optional[str] = Field(
        default=None, alias="rotatedAt", description="When the secret was rotated (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class WebhookRecoveryAuditFailures(BaseModel):
    """Failed and cancelled deliveries in the window: what redeliver would send"""

    total: int = Field(..., description="How many deliveries")
    by_status: Dict[str, int] = Field(
        default_factory=dict, alias="byStatus", description="Counts by delivery status"
    )
    by_event_type: Dict[str, int] = Field(
        default_factory=dict, alias="byEventType", description="Counts by event type"
    )

    model_config = ConfigDict(populate_by_name=True)


class WebhookRecoveryMissing(BaseModel):
    """Message events with no delivery in the window: what backfill would send"""

    total: int = Field(..., description="How many events")
    by_event_type: Dict[str, int] = Field(
        default_factory=dict, alias="byEventType", description="Counts by event type"
    )

    model_config = ConfigDict(populate_by_name=True)


class WebhookRecoveryHistogramBucket(BaseModel):
    """One bucket of the recovery preview histogram"""

    bucket: str = Field(..., description="The bucket's start (ISO 8601)")
    missing: int = Field(..., description="Missing message events in the bucket")
    failed: int = Field(..., description="Failed deliveries in the bucket")


class WebhookRecoverySample(BaseModel):
    """An affected event in a recovery preview"""

    id: str = Field(..., description="The event's object id, such as a message id")
    to_masked: str = Field(
        ..., alias="toMasked", description="The recipient, masked, or *** when there is none"
    )
    event_type: str = Field(..., alias="eventType", description="The event type")
    occurred_at: str = Field(
        ..., alias="occurredAt", description="When the delivery or message was created"
    )

    model_config = ConfigDict(populate_by_name=True)


class WebhookRecoveryWindow(BaseModel):
    """The suggested outage window"""

    since: str = Field(..., description="When the circuit opened")
    until: str = Field(..., description="Now")


class WebhookRecoveryPreview(BaseModel):
    """What a webhook recovery would do for a window, without sending anything"""

    circuit_state: Union[CircuitState, str] = Field(
        ..., alias="circuitState", description="Circuit breaker state"
    )
    circuit_opened_at: Optional[str] = Field(
        default=None, alias="circuitOpenedAt", description="When the circuit opened"
    )
    failure_count: int = Field(
        ..., alias="failureCount", description="Failed deliveries in the current streak"
    )
    audit_failures: WebhookRecoveryAuditFailures = Field(
        ..., alias="auditFailures", description="What redeliver would send"
    )
    missing_from_messages: WebhookRecoveryMissing = Field(
        ..., alias="missingFromMessages", description="What backfill would send"
    )
    histogram: List[WebhookRecoveryHistogramBucket] = Field(
        default_factory=list, description="The window in up to 24 equal buckets, oldest first"
    )
    samples: List[WebhookRecoverySample] = Field(
        default_factory=list, description="Up to 5 affected events"
    )
    window_suggestion: Optional[WebhookRecoveryWindow] = Field(
        default=None,
        alias="windowSuggestion",
        description="The outage window, when the circuit has an opening time",
    )
    since: str = Field(..., description="The window's start (ISO 8601)")
    until: str = Field(..., description="The window's end (ISO 8601)")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Account & Credits
# ============================================================================


class Account(BaseModel):
    """Account information"""

    id: str = Field(..., description="User ID")
    email: str = Field(..., description="Email address")
    name: Optional[str] = Field(
        default=None, description="Display name. Not returned by the API; always None"
    )
    created_at: str = Field(..., alias="createdAt", description="Account creation date")
    organization: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "The workspace the API key belongs to ({id, name, isPersonal}), or None "
            "when it has none"
        ),
    )
    credits: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Credit balance of the key's workspace ({balance, reservedBalance})",
    )
    verification: Optional[Dict[str, Any]] = Field(
        default=None,
        description=(
            "Business verification of the key's workspace ({status, type, region, "
            "submittedAt, updatedAt}), or None when there is none"
        ),
    )
    api_key: Optional[Dict[str, Any]] = Field(
        default=None,
        alias="apiKey",
        description=(
            "The API key that made the request ({id, name, type, scopes, createdAt, "
            "lastUsedAt})"
        ),
    )
    limits: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Sending limits for the API key ({messagesPerMinute, messagesPerDay})",
    )

    model_config = ConfigDict(populate_by_name=True)


class Credits(BaseModel):
    """Credit balance information"""

    balance: int = Field(..., description="Available credit balance")
    reserved_balance: int = Field(
        default=0, alias="reservedBalance", description="Credits reserved for scheduled messages"
    )
    available_balance: int = Field(
        default=0, alias="availableBalance", description="Total usable credits"
    )

    model_config = ConfigDict(populate_by_name=True)


class TransactionType(str, Enum):
    """Credit transaction type

    Auto-recharges are recorded as ``PURCHASE``, and ``ADJUSTMENT`` is never
    recorded. A type this version does not know is kept: its ``value`` is the
    string the API sent and its ``name`` is ``UNKNOWN``.
    """

    PURCHASE = "purchase"
    USAGE = "usage"
    REFUND = "refund"
    ADJUSTMENT = "adjustment"
    BONUS = "bonus"
    TRANSFER = "transfer"
    ADMIN_GRANT = "admin_grant"
    ADMIN_SEED = "admin_seed"

    @classmethod
    def _missing_(cls, value: object) -> Any:
        return _keep_unknown(cls, value)


class CreditTransaction(BaseModel):
    """A credit transaction record"""

    id: str = Field(..., description="Transaction ID")
    type: TransactionType = Field(..., description="Transaction type")
    amount: int = Field(..., description="Amount (positive for in, negative for out)")
    balance_after: int = Field(..., alias="balanceAfter", description="Balance after transaction")
    description: Optional[str] = Field(
        default=None, description="Transaction description, or None when it has none"
    )
    message_id: Optional[str] = Field(
        default=None,
        alias="messageId",
        description="Related message ID. Not returned by the API; always None",
    )
    created_at: str = Field(..., alias="createdAt", description="Transaction timestamp")

    model_config = ConfigDict(populate_by_name=True)


class ApiKey(BaseModel):
    """An API key"""

    id: str = Field(..., description="Key ID")
    name: str = Field(..., description="Key name/label")
    type: Literal["test", "live"] = Field(..., description="Key type")
    prefix: str = Field(..., description="Key prefix for identification")
    last_four: Optional[str] = Field(
        default=None,
        alias="lastFour",
        description=(
            "Last 4 characters. Always None from the API - no API key endpoint returns "
            "this field; use `prefix` to identify a key"
        ),
    )
    permissions: List[str] = Field(
        default_factory=list,
        validation_alias=AliasChoices("permissions", "scopes"),
        description="Permissions granted (the key's scopes)",
    )
    created_at: str = Field(..., alias="createdAt", description="Creation timestamp")
    last_used_at: Optional[str] = Field(
        default=None, alias="lastUsedAt", description="Last used timestamp"
    )
    expires_at: Optional[str] = Field(
        default=None, alias="expiresAt", description="Expiration timestamp"
    )
    is_revoked: bool = Field(
        default=False,
        alias="isRevoked",
        description="Whether revoked; read from is_active and revoked_at when not reported",
    )
    is_active: Optional[bool] = Field(
        default=None, alias="isActive", description="Whether the key can be used"
    )
    revoked_at: Optional[str] = Field(
        default=None, alias="revokedAt", description="When the key was revoked"
    )

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _fill_revocation(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        data = {
            k: v for k, v in data.items() if not (k in ("permissions", "scopes") and v is None)
        }
        if data.get("isRevoked", data.get("is_revoked")) is None:
            active = data.get("isActive", data.get("is_active"))
            revoked_at = data.get("revokedAt", data.get("revoked_at"))
            if active is not None or revoked_at is not None:
                data["isRevoked"] = active is False or bool(revoked_at)
        return data


# ============================================================================
# Verify (OTP)
# ============================================================================


class VerificationStatus(str, Enum):
    """Verification status

    The API returns pending, verified, expired or failed. ``INVALID`` is never
    returned: checking a wrong code raises ``ValidationError`` with code
    ``invalid_code`` instead.
    """

    PENDING = "pending"
    VERIFIED = "verified"
    INVALID = "invalid"
    EXPIRED = "expired"
    FAILED = "failed"


class VerificationDeliveryStatus(str, Enum):
    """Verification delivery status"""

    QUEUED = "queued"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"


class SendVerificationResponse(BaseModel):
    """Response from sending a verification"""

    id: str = Field(..., description="Verification ID")
    status: str = Field(..., description="Status")
    phone: str = Field(..., description="Phone number")
    expires_at: str = Field(..., description="Expiration timestamp")
    sandbox: bool = Field(..., description="Sandbox mode")
    sandbox_code: Optional[str] = Field(default=None, description="OTP code (sandbox only)")
    message: Optional[str] = Field(default=None, description="Message")


class CheckVerificationResponse(BaseModel):
    """Response from checking a verification"""

    id: str = Field(..., description="Verification ID")
    status: str = Field(..., description="Status after check")
    phone: str = Field(..., description="Phone number")
    verified_at: Optional[str] = Field(default=None, description="Verification timestamp")
    remaining_attempts: Optional[int] = Field(default=None, description="Remaining attempts")


class Verification(BaseModel):
    """A verification record"""

    id: str = Field(..., description="Verification ID")
    status: str = Field(..., description="Status")
    phone: str = Field(..., description="Phone number")
    delivery_status: str = Field(..., description="Delivery status")
    attempts: int = Field(..., description="Check attempts")
    max_attempts: int = Field(..., description="Max attempts")
    expires_at: str = Field(..., description="Expiration timestamp")
    verified_at: Optional[str] = Field(default=None, description="Verification timestamp")
    created_at: str = Field(..., description="Creation timestamp")
    sandbox: bool = Field(..., description="Sandbox mode")
    app_name: Optional[str] = Field(default=None, description="App name")
    template_id: Optional[str] = Field(default=None, description="Template ID")
    profile_id: Optional[str] = Field(default=None, description="Profile ID")


class VerificationListResponse(BaseModel):
    """Response from listing verifications"""

    verifications: List[Verification] = Field(..., description="Verifications")
    pagination: Dict[str, Any] = Field(..., description="Pagination info")


class VerifySessionStatus(str, Enum):
    """Verify session status"""

    PENDING = "pending"
    PHONE_SUBMITTED = "phone_submitted"
    CODE_SENT = "code_sent"
    VERIFIED = "verified"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class VerifySession(BaseModel):
    """A hosted verification session"""

    id: str = Field(..., description="Session ID")
    url: str = Field(..., description="Hosted verification URL")
    status: str = Field(..., description="Session status")
    success_url: str = Field(..., description="Success redirect URL")
    cancel_url: Optional[str] = Field(default=None, description="Cancel redirect URL")
    brand_name: Optional[str] = Field(default=None, description="Brand name shown on page")
    brand_color: Optional[str] = Field(default=None, description="Brand color for buttons")
    phone: Optional[str] = Field(default=None, description="Phone number (after submitted)")
    verification_id: Optional[str] = Field(default=None, description="Associated verification ID")
    token: Optional[str] = Field(default=None, description="One-time validation token")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")
    expires_at: str = Field(..., description="Session expiration timestamp")
    created_at: str = Field(..., description="Creation timestamp")


class ValidateSessionResponse(BaseModel):
    """Response from validating a session token"""

    valid: bool = Field(..., description="Whether the token is valid")
    session_id: Optional[str] = Field(default=None, description="Session ID")
    phone: Optional[str] = Field(default=None, description="Verified phone number")
    verified_at: Optional[str] = Field(default=None, description="Verification timestamp")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")


# ============================================================================
# Templates
# ============================================================================


class TemplateStatus(str, Enum):
    """Template status"""

    DRAFT = "draft"
    PUBLISHED = "published"


class TemplateVariable(BaseModel):
    """Template variable definition"""

    key: str = Field(..., description="Variable key")
    type: str = Field(..., description="Variable type")
    fallback: Optional[str] = Field(default=None, description="Default fallback")


class Template(BaseModel):
    """An SMS template"""

    id: str = Field(..., description="Template ID")
    name: str = Field(..., description="Template name")
    text: str = Field(..., description="Message text")
    variables: List[Dict[str, Any]] = Field(default_factory=list, description="Variables")
    is_preset: bool = Field(..., description="Is preset template")
    preset_slug: Optional[str] = Field(default=None, description="Preset slug")
    status: str = Field(..., description="Status")
    version: int = Field(..., description="Version number")
    published_at: Optional[str] = Field(default=None, description="Published timestamp")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Update timestamp")


class TemplateListResponse(BaseModel):
    """Response from listing templates"""

    templates: List[Template] = Field(..., description="Templates")


class TemplatePreview(BaseModel):
    """Template preview with interpolated text"""

    id: str = Field(..., description="Template ID")
    name: Optional[str] = Field(
        default=None, description="Template name. Not returned by the preview; always None"
    )
    original_text: str = Field(..., description="Original text")
    preview_text: str = Field(..., description="Text with the variables filled in")
    variables: List[Dict[str, Any]] = Field(
        default_factory=list, description="Variables. Not returned by the preview; always empty"
    )
    character_count: Optional[int] = Field(
        default=None, description="Characters in the preview text"
    )
    segment_count: Optional[int] = Field(
        default=None, description="SMS segments the preview text takes"
    )


# ============================================================================
# Campaigns
# ============================================================================


class CampaignStatus(str, Enum):
    """Campaign status

    A sent campaign becomes ``COMPLETED``; the API never returns ``SENT`` or
    ``PAUSED``. ``campaigns.list(status='sent')`` still lists completed
    campaigns.
    """

    DRAFT = "draft"
    SCHEDULED = "scheduled"
    SENDING = "sending"
    SENT = "sent"
    PAUSED = "paused"
    CANCELLED = "cancelled"
    FAILED = "failed"
    COMPLETED = "completed"


class Campaign(BaseModel):
    """A bulk SMS campaign"""

    id: str = Field(..., description="Unique campaign identifier")
    name: str = Field(..., description="Campaign name")
    text: str = Field(..., description="Message text with optional {{variables}}")
    template_id: Optional[str] = Field(
        default=None, description="Template ID. Not returned by the API; always None"
    )
    contact_list_ids: List[str] = Field(default_factory=list, description="Contact list IDs")
    status: str = Field(..., description="Current status")
    recipient_count: int = Field(default=0, description="Total recipients")
    sent_count: int = Field(default=0, description="Messages sent")
    delivered_count: int = Field(default=0, description="Messages delivered")
    failed_count: int = Field(default=0, description="Messages failed")
    estimated_credits: int = Field(default=0, description="Estimated credits needed")
    credits_used: int = Field(default=0, description="Credits actually used")
    scheduled_at: Optional[str] = Field(default=None, description="Scheduled send time")
    timezone: Optional[str] = Field(default=None, description="Timezone for scheduled send")
    started_at: Optional[str] = Field(default=None, description="When campaign started sending")
    completed_at: Optional[str] = Field(default=None, description="When campaign finished")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: str = Field(..., description="Last update timestamp")


class CampaignListResponse(BaseModel):
    """Response from listing campaigns"""

    campaigns: List[Campaign] = Field(..., description="List of campaigns")
    total: int = Field(..., description="Total count")
    limit: int = Field(..., description="Current limit")
    offset: int = Field(..., description="Current offset")


class CampaignSendResult(BaseModel):
    """The batch a campaign was sent in"""

    batch_id: str = Field(
        ...,
        alias="batchId",
        description="Batch the messages went out in; see messages.get_batch()",
    )
    status: str = Field(
        ...,
        description="Status of that batch: processing, completed, partial_failure or failed",
    )
    total: int = Field(..., description="Messages in the batch")
    sent: int = Field(default=0, description="Messages sent")
    failed: int = Field(default=0, description="Messages that failed")
    retrying: Optional[int] = Field(default=None, description="Messages being retried")
    credits_used: int = Field(default=0, alias="creditsUsed", description="Credits used")
    credits_refunded: int = Field(
        default=0, alias="creditsRefunded", description="Credits returned for failed messages"
    )
    opted_out_skipped: int = Field(
        default=0, alias="optedOutSkipped", description="Recipients skipped because they opted out"
    )
    invalid_skipped: int = Field(
        default=0,
        alias="invalidSkipped",
        description="Recipients skipped because their number can't receive SMS",
    )
    messages: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Each message in the batch; empty while the batch is processing",
    )

    model_config = ConfigDict(populate_by_name=True)


class CampaignPreview(BaseModel):
    """Campaign preview with recipient count and cost estimate"""

    id: str = Field(..., description="Campaign ID")
    recipient_count: int = Field(..., description="Total recipients")
    estimated_segments: Optional[int] = Field(
        default=None, description="Not returned by the API; always None"
    )
    estimated_credits: int = Field(..., description="Estimated credits needed")
    current_balance: int = Field(..., description="Current credit balance")
    has_enough_credits: bool = Field(..., description="Whether user has enough credits")
    breakdown: Optional[List[Dict[str, Any]]] = Field(
        default=None,
        description=(
            "Breakdown by country/tier. Not returned by the API; always None. "
            "by_country has the per-country breakdown"
        ),
    )
    blocked_count: Optional[int] = Field(
        default=None, description="Recipients blocked due to destination restrictions"
    )
    sendable_count: Optional[int] = Field(
        default=None, description="Recipients that can be reached"
    )
    by_country: Optional[Dict[str, Any]] = Field(
        default=None, description="Per-country breakdown with access info"
    )
    warnings: Optional[List[str]] = Field(default=None, description="Validation warnings")
    messaging_profile: Optional[Dict[str, Any]] = Field(
        default=None, description="Messaging profile access info"
    )
    opted_out_count: Optional[int] = Field(
        default=None, description="Recipients left out because they opted out"
    )
    invalid_count: Optional[int] = Field(
        default=None, description="Recipients left out because their number is invalid"
    )
    sample_recipients: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="Up to five recipients ({phone, name})"
    )


# ============================================================================
# Contacts
# ============================================================================


class Contact(BaseModel):
    """A contact in the address book"""

    id: str = Field(..., description="Unique contact identifier")
    phone_number: str = Field(..., description="Phone number in E.164 format")
    name: Optional[str] = Field(default=None, description="Contact name")
    email: Optional[str] = Field(default=None, description="Contact email")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")
    opted_out: bool = Field(default=False, description="Whether contact has opted out")
    opted_in_at: Optional[str] = Field(
        default=None, description="When the contact gave consent to be texted, as you recorded it"
    )
    opted_in_method: Optional[str] = Field(
        default=None,
        description="How the contact gave consent: hosted_form, csv_import, api, paper, verbal or web_form",
    )
    opted_in_source: Optional[str] = Field(
        default=None,
        description="Where consent was given, as you recorded it (form URL, lead vendor, call recording id)",
    )
    opted_out_at: Optional[str] = Field(default=None, description="When the contact opted out")
    line_type: Optional[str] = Field(
        default=None,
        description="Carrier-reported line type (mobile, voip, toll free, fixed line, etc.). Populated after a carrier lookup.",
    )
    carrier_name: Optional[str] = Field(
        default=None, description="Carrier name from the lookup (e.g., AT&T)"
    )
    line_type_checked_at: Optional[str] = Field(
        default=None, description="When the carrier lookup last ran"
    )
    invalid_reason: Optional[str] = Field(
        default=None,
        description="Auto-exclusion reason: landline, invalid_number, or non_sms_capable. Clear with contacts.mark_valid().",
    )
    invalidated_at: Optional[str] = Field(
        default=None, description="When the invalid flag was set"
    )
    user_marked_valid_at: Optional[str] = Field(
        default=None,
        description="When a user manually cleared an auto-flag. Carrier re-checks respect this timestamp and leave the contact clean.",
    )
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: Optional[str] = Field(default=None, description="Last update timestamp")
    lists: Optional[List[Dict[str, str]]] = Field(
        default=None, description="Lists the contact belongs to"
    )


class UpdatedContact(BaseModel):
    """A contact as ``contacts.update()`` returns it

    The update response does not report whether the contact has opted out,
    the lists it belongs to or when it was created; read those with
    ``contacts.get()``.
    """

    id: str = Field(..., description="Unique contact identifier")
    phone_number: str = Field(..., description="Phone number in E.164 format")
    name: Optional[str] = Field(default=None, description="Contact name")
    email: Optional[str] = Field(default=None, description="Contact email")
    metadata: Optional[Dict[str, Any]] = Field(default=None, description="Custom metadata")
    opted_in_at: Optional[str] = Field(
        default=None, description="When the contact gave consent to be texted, as you recorded it"
    )
    opted_in_method: Optional[str] = Field(
        default=None,
        description="How the contact gave consent: hosted_form, csv_import, api, paper, verbal or web_form",
    )
    opted_in_source: Optional[str] = Field(
        default=None,
        description="Where consent was given, as you recorded it (form URL, lead vendor, call recording id)",
    )
    line_type: Optional[str] = Field(
        default=None,
        description=(
            "Carrier-reported line type (mobile, voip, toll free, fixed line, etc.). "
            "Populated after a carrier lookup."
        ),
    )
    carrier_name: Optional[str] = Field(
        default=None, description="Carrier name from the lookup (e.g., AT&T)"
    )
    line_type_checked_at: Optional[str] = Field(
        default=None, description="When the carrier lookup last ran"
    )
    invalid_reason: Optional[str] = Field(
        default=None,
        description=(
            "Auto-exclusion reason: landline, invalid_number, or non_sms_capable. "
            "Clear with contacts.mark_valid()."
        ),
    )
    invalidated_at: Optional[str] = Field(
        default=None, description="When the invalid flag was set"
    )
    user_marked_valid_at: Optional[str] = Field(
        default=None,
        description=(
            "When a user manually cleared an auto-flag. Carrier re-checks respect this "
            "timestamp and leave the contact clean."
        ),
    )
    updated_at: Optional[str] = Field(default=None, description="Last update timestamp")


class BulkMarkValidResponse(BaseModel):
    """Response from contacts.bulk_mark_valid()."""

    cleared: int = Field(
        ..., description="Number of contacts whose invalid flag was actually cleared"
    )


class ContactListResponse(BaseModel):
    """Response from listing contacts"""

    contacts: List[Contact] = Field(..., description="List of contacts")
    total: int = Field(..., description="Total count")
    limit: int = Field(..., description="Current limit")
    offset: int = Field(..., description="Current offset")


class ContactList(BaseModel):
    """A contact list for organizing contacts"""

    id: str = Field(..., description="Unique list identifier")
    name: str = Field(..., description="List name")
    description: Optional[str] = Field(default=None, description="List description")
    contact_count: int = Field(default=0, description="Number of contacts in the list")
    created_at: str = Field(..., description="Creation timestamp")
    updated_at: Optional[str] = Field(default=None, description="Last update timestamp")
    contacts: Optional[List[Dict[str, Any]]] = Field(
        default=None, description="Contacts in the list (when fetching single list)"
    )
    contacts_total: Optional[int] = Field(
        default=None, description="Total contacts in list (for pagination)"
    )


class ContactListsResponse(BaseModel):
    """Response from listing contact lists"""

    lists: List[ContactList] = Field(..., description="List of contact lists")


class ImportContactItem(BaseModel):
    """A single contact to import"""

    phone: str = Field(..., description="Phone number in E.164 format")
    name: Optional[str] = Field(default=None, description="Contact name")
    email: Optional[str] = Field(default=None, description="Contact email")
    opted_in_at: Optional[str] = Field(default=None, description="Consent date (ISO 8601)")


class ImportContactsResponse(BaseModel):
    """Response from bulk importing contacts"""

    imported: int = Field(..., description="Number of contacts successfully imported")
    skipped_duplicates: int = Field(..., description="Number of duplicates skipped")
    errors: List[dict] = Field(default_factory=list, description="Import errors")
    total_errors: int = Field(default=0, description="Total number of errors")


# ============================================================================
# Enterprise
# ============================================================================


class EnterpriseWorkspaceSummary(BaseModel):
    id: str
    name: str
    slug: str
    verification_status: Optional[str] = Field(default=None, alias="verificationStatus")
    verification_type: Optional[str] = Field(default=None, alias="verificationType")
    toll_free_number: Optional[str] = Field(default=None, alias="tollFreeNumber")
    credit_balance: int = Field(default=0, alias="creditBalance")

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseAccount(BaseModel):
    id: str
    max_workspaces: int = Field(..., alias="maxWorkspaces")
    workspace_count: int = Field(..., alias="workspaceCount")
    workspaces: List[EnterpriseWorkspaceSummary] = Field(default_factory=list)
    credit_pool_mode: Optional[str] = Field(default=None, alias="creditPoolMode")
    pooled: Optional[bool] = Field(default=None, description="True when workspaces spend from a shared pool")
    pool_balance: Optional[int] = Field(default=None, alias="poolBalance")
    pagination: Optional[Dict[str, Any]] = Field(
        default=None, description="Present only when limit or offset was sent"
    )
    metadata: Dict[str, Any] = Field(default_factory=dict)

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspace(BaseModel):
    id: str
    name: str
    slug: Optional[str] = None
    verification_status: Optional[str] = Field(default=None, alias="verificationStatus")
    verification_type: Optional[str] = Field(default=None, alias="verificationType")
    toll_free_number: Optional[str] = Field(default=None, alias="tollFreeNumber")
    credit_balance: int = Field(default=0, alias="creditBalance")
    key_count: int = Field(default=0, alias="keyCount")
    messages_30d: int = Field(default=0, alias="messages30d")
    delivered_30d: int = Field(default=0, alias="delivered30d")
    failed_30d: int = Field(default=0, alias="failed30d")
    created_at: Optional[str] = Field(
        default=None,
        alias="createdAt",
        description="None on the compact list, which carries only id, name and credit_balance",
    )
    external_id: Optional[str] = Field(default=None, alias="externalId")
    existing: Optional[bool] = Field(
        default=None,
        description="True when the external_id already named this workspace and nothing was created",
    )

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspaceKey(BaseModel):
    id: str
    name: str
    key_prefix: str = Field(..., alias="keyPrefix")
    created_at: str = Field(..., alias="createdAt")
    last_used_at: Optional[str] = Field(default=None, alias="lastUsedAt")

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspaceDetail(BaseModel):
    """A workspace as ``enterprise.workspaces.get()`` returns it

    That endpoint does not return the workspace's keys or its 30-day message
    stats, so ``keys`` is empty and ``messages_30d``, ``delivered_30d``,
    ``failed_30d`` and ``delivery_rate`` are 0; use
    ``enterprise.workspaces.list_keys()`` for the keys.
    """

    id: str
    name: str
    slug: str
    verification_status: Optional[str] = Field(default=None, alias="verificationStatus")
    verification_type: Optional[str] = Field(default=None, alias="verificationType")
    toll_free_number: Optional[str] = Field(default=None, alias="tollFreeNumber")
    business_name: Optional[str] = Field(default=None, alias="businessName")
    credit_balance: int = Field(default=0, alias="creditBalance")
    key_count: int = Field(default=0, alias="keyCount", description="Active API keys")
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    keys: List[EnterpriseWorkspaceKey] = Field(default_factory=list)
    messages_30d: int = Field(default=0, alias="messages30d")
    delivered_30d: int = Field(default=0, alias="delivered30d")
    failed_30d: int = Field(default=0, alias="failed30d")
    delivery_rate: float = Field(default=0, alias="deliveryRate")

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspacePagination(BaseModel):
    """Where a page of workspaces sits in the full list"""

    total: int = Field(..., description="How many workspaces match, across every page")
    limit: Optional[int] = Field(default=None, description="The page size used")
    page: Optional[int] = Field(default=None, description="The page number, counted from 1")
    total_pages: Optional[int] = Field(
        default=None, alias="totalPages", description="How many pages there are"
    )
    has_more: bool = Field(
        default=False, alias="hasMore", description="Whether a later page has items"
    )

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspacePendingVerification(BaseModel):
    """A workspace whose verification is waiting"""

    id: str
    name: str

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspaceVerificationBreakdown(BaseModel):
    """Every workspace counted once by its verification status"""

    verified: int = 0
    pending: int = 0
    submitted: int = Field(
        default=0, description="Submitted, in progress, or waiting on the carrier"
    )
    rejected: int = 0
    unverified: int = Field(
        default=0, description="No verification, or one in any other state"
    )

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspacesSummary(BaseModel):
    """Totals over every workspace, before filters and paging"""

    total_credits: int = Field(
        default=0, alias="totalCredits", description="The credit balance of every workspace"
    )
    pending_verifications: List[EnterpriseWorkspacePendingVerification] = Field(
        default_factory=list,
        alias="pendingVerifications",
        description="Up to 10 workspaces whose verification is waiting",
    )
    verification_breakdown: Optional[EnterpriseWorkspaceVerificationBreakdown] = Field(
        default=None, alias="verificationBreakdown"
    )

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWorkspaceListResponse(BaseModel):
    workspaces: List[EnterpriseWorkspace] = Field(default_factory=list)
    max_workspaces: int = Field(..., alias="maxWorkspaces")
    workspaces_used: int = Field(..., alias="workspacesUsed")
    pagination: Optional[EnterpriseWorkspacePagination] = Field(
        default=None, description="None on the compact list, which is unpaged"
    )
    summary: Optional[EnterpriseWorkspacesSummary] = Field(
        default=None, description="Totals over every workspace, whatever the filters"
    )

    model_config = ConfigDict(populate_by_name=True)


class TransferCreditsResult(BaseModel):
    success: bool
    source_balance: int = Field(..., alias="sourceBalance")
    target_balance: int = Field(..., alias="targetBalance")

    model_config = ConfigDict(populate_by_name=True)


class CreatedApiKey(BaseModel):
    id: str
    name: str
    key: str
    key_prefix: str = Field(..., alias="keyPrefix")
    created_at: str = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class WorkspaceCredits(BaseModel):
    balance: int
    lifetime_credits: int = Field(..., alias="lifetimeCredits")
    pooled: Optional[bool] = Field(default=None, description="True when workspaces spend from a shared pool")
    pool_balance: Optional[int] = Field(default=None, alias="poolBalance")

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWebhook(BaseModel):
    url: str = Field(..., description="Webhook URL")
    events: Optional[List[str]] = Field(
        default=None, description="Event types delivered, or None for every event"
    )
    workspaces: Optional[List[str]] = Field(
        default=None, description="Workspace IDs delivered for, or None for every workspace"
    )
    signing_secret: Optional[str] = Field(
        default=None,
        alias="signingSecret",
        description=(
            "Signing secret, returned only by the first webhooks.set() - save it. "
            "None afterwards and from webhooks.get()"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class EnterpriseWebhookTestResult(BaseModel):
    success: bool
    status_code: Optional[int] = Field(default=None, alias="statusCode")
    status_text: Optional[str] = Field(default=None, alias="statusText")
    error: Optional[str] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class AnalyticsOverview(BaseModel):
    total_messages: int = Field(..., alias="totalMessages")
    delivered_messages: int = Field(..., alias="deliveredMessages")
    failed_messages: int = Field(..., alias="failedMessages")
    delivery_rate: float = Field(..., alias="deliveryRate")
    total_credits_used: int = Field(..., alias="totalCreditsUsed")
    active_workspaces: int = Field(..., alias="activeWorkspaces")

    model_config = ConfigDict(populate_by_name=True)


class MessageAnalyticsDataPoint(BaseModel):
    date: str
    sent: int
    delivered: int
    failed: int


class MessageAnalytics(BaseModel):
    period: str
    data: List[MessageAnalyticsDataPoint] = Field(default_factory=list)


class DeliveryAnalyticsItem(BaseModel):
    workspace_id: str = Field(..., alias="workspaceId")
    name: str
    sent: int
    delivered: int
    failed: int
    rate: float

    model_config = ConfigDict(populate_by_name=True)


class CreditAnalyticsDataPoint(BaseModel):
    date: str
    used: int
    transferred: int
    purchased: int


class CreditAnalytics(BaseModel):
    """Credit totals across your workspaces

    The endpoint returns totals, not a daily series, so ``data`` is always
    empty.
    """

    period: str
    total_balance: int = Field(
        default=0, alias="totalBalance", description="Credits left across the workspaces"
    )
    total_lifetime: int = Field(
        default=0, alias="totalLifetime", description="Credits the workspaces ever received"
    )
    total_used: int = Field(
        default=0, alias="totalUsed", description="Lifetime credits minus the balance"
    )
    workspace_count: int = Field(
        default=0, alias="workspaceCount", description="Workspaces counted"
    )
    data: List[CreditAnalyticsDataPoint] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class OptInPage(BaseModel):
    id: str
    slug: str
    url: str
    business_name: str = Field(..., alias="businessName")
    use_case: Optional[str] = Field(default=None, alias="useCase")
    is_active: bool = Field(default=True, alias="isActive")
    view_count: int = Field(default=0, alias="viewCount")
    logo_url: Optional[str] = Field(default=None, alias="logoUrl")
    header_color: Optional[str] = Field(default=None, alias="headerColor")
    button_color: Optional[str] = Field(default=None, alias="buttonColor")
    custom_headline: Optional[str] = Field(default=None, alias="customHeadline")
    created_at: str = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class CreateOptInPageResult(BaseModel):
    id: str
    slug: str
    url: str
    business_name: str = Field(..., alias="businessName")

    model_config = ConfigDict(populate_by_name=True)


class WorkspaceWebhook(BaseModel):
    id: str
    url: str
    events: List[str] = Field(default_factory=list)
    is_active: bool = Field(default=True, alias="isActive")
    created_at: str = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class SetWorkspaceWebhookResult(BaseModel):
    id: str
    url: str
    events: List[str] = Field(default_factory=list)
    secret: Optional[str] = Field(default=None)
    created: Optional[bool] = Field(default=None)
    updated: Optional[bool] = Field(default=None)


class SuspendWorkspaceResult(BaseModel):
    id: str
    status: str
    suspended_at: str = Field(..., alias="suspendedAt")

    model_config = ConfigDict(populate_by_name=True)


class ResumeWorkspaceResult(BaseModel):
    id: str
    status: str


class AutoTopUpSettings(BaseModel):
    enabled: bool
    threshold: int
    amount: int
    source_workspace_id: Optional[str] = Field(default=None, alias="sourceWorkspaceId")

    model_config = ConfigDict(populate_by_name=True)


class OptOutSharingSettings(BaseModel):
    """Whether a STOP to one workspace blocks every workspace of the enterprise."""

    share_across_workspaces: bool = Field(..., alias="shareAcrossWorkspaces")

    model_config = ConfigDict(populate_by_name=True)


class WorkspaceBillingItem(BaseModel):
    id: str
    name: str
    credits_used: int = Field(..., alias="creditsUsed")
    credits_purchased: int = Field(..., alias="creditsPurchased")
    credits_transferred_in: int = Field(..., alias="creditsTransferredIn")
    credits_transferred_out: int = Field(..., alias="creditsTransferredOut")
    messages_sent: int = Field(..., alias="messagesSent")
    messages_delivered: int = Field(..., alias="messagesDelivered")
    workspace_fee: int = Field(..., alias="workspaceFee")
    allocated_platform_fee: int = Field(..., alias="allocatedPlatformFee")
    total_cost: int = Field(..., alias="totalCost")

    model_config = ConfigDict(populate_by_name=True)


class BillingBreakdownSummary(BaseModel):
    platform_fee: int = Field(..., alias="platformFee")
    total_workspace_fees: int = Field(..., alias="totalWorkspaceFees")
    total_credits_used: int = Field(..., alias="totalCreditsUsed")
    total_cost: int = Field(..., alias="totalCost")

    model_config = ConfigDict(populate_by_name=True)


class BillingBreakdown(BaseModel):
    period: str
    summary: BillingBreakdownSummary
    workspaces: List[WorkspaceBillingItem] = Field(default_factory=list)


class BulkProvisionResultItem(BaseModel):
    name: str
    status: str
    workspace_id: Optional[str] = Field(default=None, alias="workspaceId")
    slug: Optional[str] = Field(default=None)
    warning: Optional[str] = Field(default=None)
    error: Optional[str] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class BulkProvisionSummary(BaseModel):
    total: int
    succeeded: int
    failed: int


class BulkProvisionResult(BaseModel):
    results: List[BulkProvisionResultItem] = Field(default_factory=list)
    summary: BulkProvisionSummary


class DnsRecord(BaseModel):
    type: str
    name: str
    value: str


class SetCustomDomainResult(BaseModel):
    domain: str
    verified: bool
    dns_instructions: Dict[str, DnsRecord] = Field(..., alias="dnsInstructions")

    model_config = ConfigDict(populate_by_name=True)


class Invitation(BaseModel):
    id: str
    email: str
    role: str
    status: str
    expires_at: str = Field(..., alias="expiresAt")
    accept_url: Optional[str] = Field(default=None, alias="acceptUrl")
    email_sent: Optional[bool] = Field(default=None, alias="emailSent")

    model_config = ConfigDict(populate_by_name=True)


class QuotaSettings(BaseModel):
    monthly_message_quota: Optional[int] = Field(default=None, alias="monthlyMessageQuota")
    messages_this_month: int = Field(..., alias="messagesThisMonth")
    quota_reset_at: Optional[str] = Field(default=None, alias="quotaResetAt")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Conversations
# ============================================================================


ConversationStatus = Literal["active", "closed"]


class Conversation(BaseModel):
    id: str
    phone_number: str = Field(..., alias="phoneNumber")
    status: ConversationStatus = "active"
    unread_count: int = Field(0, alias="unreadCount")
    message_count: int = Field(0, alias="messageCount")
    last_message_text: Optional[str] = Field(default=None, alias="lastMessageText")
    last_message_at: Optional[str] = Field(default=None, alias="lastMessageAt")
    last_message_direction: Optional[str] = Field(default=None, alias="lastMessageDirection")
    metadata: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)
    contact_id: Optional[str] = Field(default=None, alias="contactId")
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class ConversationPagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool = Field(..., alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


class ConversationListResponse(BaseModel):
    data: List[Conversation]
    pagination: ConversationPagination


class ConversationMessagesPagination(BaseModel):
    total: int
    limit: int
    offset: int
    has_more: bool = Field(..., alias="hasMore")

    model_config = ConfigDict(populate_by_name=True)


class ConversationMessages(BaseModel):
    data: List[Message]
    pagination: ConversationMessagesPagination


class ConversationWithMessages(Conversation):
    messages: Optional[ConversationMessages] = None


# ============================================================================
# Labels
# ============================================================================


class Label(BaseModel):
    id: str
    name: str
    color: str
    description: Optional[str] = None
    created_at: str = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class LabelListResponse(BaseModel):
    data: List[Label]


class CreateLabelRequest(BaseModel):
    name: str
    color: Optional[str] = None
    description: Optional[str] = None


class AddLabelsRequest(BaseModel):
    label_ids: List[str] = Field(..., alias="labelIds")

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Drafts
# ============================================================================


DraftStatus = Literal["pending", "approved", "rejected", "sent", "failed"]


class MessageDraft(BaseModel):
    id: str
    conversation_id: str = Field(..., alias="conversationId")
    text: str
    media_urls: Optional[List[str]] = Field(default=None, alias="mediaUrls")
    metadata: Optional[Dict[str, Any]] = None
    status: DraftStatus
    source: Optional[str] = None
    created_by: Optional[str] = Field(default=None, alias="createdBy")
    reviewed_by: Optional[str] = Field(default=None, alias="reviewedBy")
    reviewed_at: Optional[str] = Field(default=None, alias="reviewedAt")
    rejection_reason: Optional[str] = Field(default=None, alias="rejectionReason")
    message_id: Optional[str] = Field(default=None, alias="messageId")
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class DraftPagination(BaseModel):
    total: int


class DraftListResponse(BaseModel):
    data: List[MessageDraft]
    pagination: DraftPagination


class CreateDraftRequest(BaseModel):
    conversation_id: str = Field(..., alias="conversationId")
    text: str
    media_urls: Optional[List[str]] = Field(default=None, alias="mediaUrls")
    metadata: Optional[Dict[str, Any]] = None
    source: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class UpdateDraftRequest(BaseModel):
    text: Optional[str] = None
    media_urls: Optional[List[str]] = Field(default=None, alias="mediaUrls")
    metadata: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Conversation Context
# ============================================================================


class ConversationContextInfo(BaseModel):
    id: str
    phone_number: str = Field(..., alias="phoneNumber")
    status: str
    message_count: int = Field(..., alias="messageCount")
    unread_count: int = Field(..., alias="unreadCount")

    model_config = ConfigDict(populate_by_name=True)


class ConversationContextBusiness(BaseModel):
    name: str
    use_case: Optional[str] = Field(default=None, alias="useCase")

    model_config = ConfigDict(populate_by_name=True)


class ConversationContext(BaseModel):
    context: str
    conversation: ConversationContextInfo
    token_estimate: int = Field(..., alias="tokenEstimate")
    business: Optional[ConversationContextBusiness] = None

    model_config = ConfigDict(populate_by_name=True)


class SuggestedReply(BaseModel):
    """One reply suggested for a conversation"""

    text: str = Field(..., description="The suggested reply, up to 160 characters")
    tone: str = Field(..., description="professional, friendly or concise")


class SuggestRepliesResponse(BaseModel):
    """Replies suggested for a conversation's newest inbound message"""

    suggestions: List[SuggestedReply] = Field(default_factory=list)
    based_on_message_id: Optional[str] = Field(
        default=None,
        alias="basedOnMessageId",
        description="The inbound message the replies answer",
    )
    model: Optional[str] = Field(default=None, description="The model that wrote the replies")
    disabled: Optional[bool] = Field(
        default=None,
        description="True when the workspace's enterprise account turned AI suggestions off",
    )
    reason: Optional[str] = Field(
        default=None, description="Why suggestions are off: enterprise_policy"
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Rules
# ============================================================================


class Rule(BaseModel):
    id: str
    name: str
    conditions: Dict[str, Any]
    actions: Dict[str, Any]
    enabled: bool = Field(default=True, description="Whether the rule applies to new messages")
    priority: Optional[int] = None
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class RuleListResponse(BaseModel):
    data: List[Rule]


# ============================================================================
# Generated Template
# ============================================================================


class GeneratedTemplate(BaseModel):
    name: str
    text: str
    variables: List[str]
    category: str


# ============================================================================
# Numbers
# ============================================================================


class NumberCountry(BaseModel):
    """A country in which numbers can be searched and purchased"""

    code: str = Field(..., description="ISO 3166-1 alpha-2 country code (e.g. GB)")
    name: str = Field(..., description="Human-readable country name")
    number_types: List[str] = Field(
        ...,
        alias="numberTypes",
        description="Number types available in this country (e.g. mobile, local, toll_free)",
    )

    model_config = ConfigDict(populate_by_name=True)


class NumberCountriesResponse(BaseModel):
    """Response from listing the countries where numbers are available"""

    countries: List[NumberCountry] = Field(..., description="Available countries")


class AvailableNumber(BaseModel):
    """A number available for purchase, already priced for the customer"""

    phone_number: str = Field(..., alias="phoneNumber", description="Number in E.164 format")
    country: str = Field(..., description="ISO 3166-1 alpha-2 country code")
    number_type: str = Field(
        ..., alias="numberType", description="Number type (e.g. mobile, local, toll_free)"
    )
    monthly_cost: str = Field(
        ...,
        alias="monthlyCost",
        description="Monthly cost as a decimal string, already customer-priced",
    )
    currency: str = Field(..., description="ISO 4217 currency code for monthly_cost")

    model_config = ConfigDict(populate_by_name=True)


class AvailableNumbersResponse(BaseModel):
    """Response from searching for available numbers"""

    numbers: List[AvailableNumber] = Field(..., description="Available numbers")


class OwnedNumber(BaseModel):
    """A number owned by the account"""

    id: str = Field(..., description="Unique number identifier")
    phone_number: str = Field(..., alias="phoneNumber", description="Number in E.164 format")
    status: str = Field(..., description="Provisioning/lifecycle status")
    source: str = Field(..., description="How the number was acquired (e.g. purchased, ported)")
    country_code: str = Field(
        default="",
        alias="countryCode",
        description=(
            "ISO 3166-1 alpha-2 country code, or an empty string when the number has "
            "none recorded"
        ),
    )
    phone_number_type: str = Field(
        default="",
        alias="phoneNumberType",
        description=(
            "Number type (e.g. mobile, local, toll_free), or an empty string when the "
            "number has none recorded"
        ),
    )
    monthly_cost_cents: int = Field(
        default=0,
        alias="monthlyCostCents",
        description=(
            "Monthly cost in cents, already customer-priced, or 0 when the number has "
            "no recorded price (for example the toll-free number provisioned with your "
            "verification). Use reported_monthly_cost_cents to tell a recorded 0 from "
            "a missing price"
        ),
    )
    reported_monthly_cost_cents: Optional[int] = Field(
        default=None,
        validation_alias=AliasChoices("monthlyCostCents", "monthly_cost_cents"),
        exclude=True,
        description=(
            "Monthly cost in cents as the API reported it, or None when the number has "
            "no recorded price"
        ),
    )
    is_default: Optional[bool] = Field(
        default=None,
        alias="isDefault",
        description="Whether this is the workspace's default sender; omitted on the list endpoint",
    )
    requirements_submitted_at: Optional[str] = Field(
        default=None,
        alias="requirementsSubmittedAt",
        description="When regulatory documents were submitted for carrier review; null if still required",
    )
    pending_cancellation: bool = Field(
        default=False,
        alias="pendingCancellation",
        description="Whether the number is scheduled for release at period end",
    )
    scheduled_release_at: Optional[str] = Field(
        default=None,
        alias="scheduledReleaseAt",
        description="When the number is scheduled to be released; null if not scheduled",
    )
    voice_enabled: Optional[bool] = Field(
        default=None,
        alias="voiceEnabled",
        description="Whether the number can take and place phone calls",
    )
    voice_mode: Optional[str] = Field(
        default=None,
        alias="voiceMode",
        description="none | ring_dashboard | agent - how the number answers calls",
    )

    model_config = ConfigDict(populate_by_name=True)

    @model_validator(mode="before")
    @classmethod
    def _drop_unrecorded(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        unrecorded = (
            "countryCode",
            "country_code",
            "phoneNumberType",
            "phone_number_type",
            "monthlyCostCents",
            "monthly_cost_cents",
        )
        return {k: v for k, v in data.items() if v is not None or k not in unrecorded}


class OwnedNumbersResponse(BaseModel):
    """Response from listing owned numbers"""

    numbers: List[OwnedNumber] = Field(..., description="Owned numbers")


class ReleaseNumberResponse(BaseModel):
    """Response from releasing (or scheduling the release of) an owned number.

    A live, paid purchased number is kept until the end of the already-billed
    period, so ``scheduled`` is True and ``scheduled_release_at`` carries the
    effective date. Everything else is released immediately (``scheduled`` is
    False).
    """

    success: bool = Field(
        default=True, description="Whether the release request was accepted"
    )
    scheduled: bool = Field(
        default=False,
        description="True when release is deferred to the end of the billed period",
    )
    scheduled_release_at: Optional[str] = Field(
        default=None,
        alias="scheduledReleaseAt",
        description="When the scheduled release takes effect (ISO 8601), when scheduled",
    )

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class BuyNumberRef(BaseModel):
    """A lenient reference to the number on a buy response.

    The buy success response only carries ``id``, ``phone_number`` and
    ``status``; the richer fields on :class:`OwnedNumber` (``source``,
    ``country_code``, ``phone_number_type``, ``monthly_cost_cents``) are absent,
    so they are optional here to avoid a validation error on success.
    """

    id: str = Field(..., description="Unique number identifier")
    phone_number: str = Field(..., alias="phoneNumber", description="Number in E.164 format")
    status: str = Field(..., description="Provisioning/lifecycle status")
    source: Optional[str] = Field(
        default=None, description="How the number was acquired (e.g. purchased, ported)"
    )
    country_code: Optional[str] = Field(
        default=None, alias="countryCode", description="ISO 3166-1 alpha-2 country code"
    )
    phone_number_type: Optional[str] = Field(
        default=None, alias="phoneNumberType", description="Number type (e.g. mobile, local, toll_free)"
    )
    monthly_cost_cents: Optional[int] = Field(
        default=None, alias="monthlyCostCents", description="Monthly cost in cents, already customer-priced"
    )

    model_config = ConfigDict(populate_by_name=True)


class NumberAction(BaseModel):
    """A hand-off action returned when a purchase needs documents or payment.

    The caller hands the user ``url`` (a hosted Sendly page) along with
    ``code`` (a short user code shown so the user proves terminal access).
    Once the user completes the page, re-call :meth:`buy` with ``action_code``
    set to ``action_code`` (the 32-hex action identifier), NOT ``code``.
    """

    url: str = Field(..., description="Hosted Sendly page the user must complete")
    action_code: str = Field(
        ...,
        alias="actionCode",
        description="32-hex action identifier; pass back to buy() as action_code and poll with it",
    )
    code: str = Field(
        ...,
        description="Short user code shown to the human to prove terminal access; display only",
    )
    expires_at: int = Field(
        ..., alias="expiresAt", description="When this action expires (epoch milliseconds)"
    )

    model_config = ConfigDict(populate_by_name=True)


class BuyNumberResponse(BaseModel):
    """Response from buying a number.

    ``status`` is one of ``provisioning``, ``documents_required``, or
    ``payment_required``. When documents or payment are required, ``action``
    carries the hosted-page hand-off; ``requirements`` describes what is
    outstanding.
    """

    status: str = Field(
        ..., description="provisioning | documents_required | payment_required"
    )
    number: Optional[BuyNumberRef] = Field(
        default=None, description="The provisioned number (when available)"
    )
    requirements: Optional[Any] = Field(
        default=None,
        description="Outstanding requirements (when documents_required/payment_required)",
    )
    action: Optional[NumberAction] = Field(
        default=None,
        description="Hosted-page hand-off (when documents_required/payment_required)",
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# 10DLC
# ============================================================================


class TenDlcBrand(BaseModel):
    """A business identity registered for carrier review"""

    id: str = Field(..., description="Unique brand identifier")
    legal_name: str = Field(..., alias="legalName", description="Legal business name")
    dba: Optional[str] = Field(
        default=None, description='"Doing business as" name, if different from the legal name'
    )
    entity_type: str = Field(
        ...,
        alias="entityType",
        description="Business entity type (e.g. PRIVATE_PROFIT, SOLE_PROPRIETOR)",
    )
    ein: Optional[str] = Field(
        default=None, description="Business registration number (e.g. EIN)"
    )
    vertical: Optional[str] = Field(default=None, description="Industry vertical")
    website: Optional[str] = Field(default=None, description="Business website URL")
    status: str = Field(
        ..., description="Carrier-review status: pending | verified | failed"
    )
    identity_status: Optional[str] = Field(
        default=None,
        alias="identityStatus",
        description="Identity-verification detail from the carrier review, when available",
    )
    failure_reasons: Optional[List[str]] = Field(
        default=None,
        alias="failureReasons",
        description="Why the review failed, when status is failed",
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the brand was created (ISO 8601)"
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the brand was last updated (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class TenDlcBrandListResponse(BaseModel):
    """Response from listing brands"""

    data: List[TenDlcBrand] = Field(..., description="Brands registered for carrier review")


class TenDlcBrandResponse(BaseModel):
    """Response from creating or fetching a brand"""

    data: TenDlcBrand = Field(..., description="The brand")


class TenDlcThroughput(BaseModel):
    """Messaging throughput granted by the carrier network"""

    tier: str = Field(
        ..., description="Throughput tier (High volume | Standard | Low volume)"
    )
    carriers_ready: int = Field(
        ...,
        alias="carriersReady",
        description="How many carriers have accepted the campaign so far",
    )

    model_config = ConfigDict(populate_by_name=True)


class TenDlcQualifyResult(BaseModel):
    """Result of a use-case qualification pre-check"""

    use_case: str = Field(
        ...,
        alias="useCase",
        description="The use-case code that was checked (e.g. MIXED, MARKETING)",
    )
    qualified: bool = Field(..., description="Whether the use case qualifies for this brand")
    reason: Optional[str] = Field(
        default=None, description="Why the use case does not qualify, when qualified is false"
    )
    throughput: Optional[TenDlcThroughput] = Field(
        default=None, description="Expected throughput, when the carrier network reports it"
    )

    model_config = ConfigDict(populate_by_name=True)


class TenDlcQualifyResponse(BaseModel):
    """Response from a use-case qualification pre-check"""

    data: TenDlcQualifyResult = Field(..., description="The qualification result")


class TenDlcCampaign(BaseModel):
    """A messaging campaign registered for carrier review"""

    id: str = Field(..., description="Unique campaign identifier")
    brand_id: str = Field(
        ..., alias="brandId", description="The brand this campaign belongs to"
    )
    use_case: str = Field(
        ..., alias="useCase", description="Primary use-case code (e.g. MIXED, MARKETING)"
    )
    sub_use_cases: List[str] = Field(
        ..., alias="subUseCases", description="Sub-use-case codes"
    )
    description: Optional[str] = Field(
        default=None, description="What the campaign sends and why"
    )
    status: str = Field(
        ...,
        description="Carrier-review status: pending | active | failed | suspended | expired",
    )
    sample_messages: List[str] = Field(
        ..., alias="sampleMessages", description="Example messages the campaign sends"
    )
    throughput: Optional[TenDlcThroughput] = Field(
        default=None, description="Granted throughput, once carriers approve"
    )
    failure_reasons: Optional[List[str]] = Field(
        default=None,
        alias="failureReasons",
        description="Why the review failed, when status is failed",
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the campaign was created (ISO 8601)"
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the campaign was last updated (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class TenDlcCampaignListResponse(BaseModel):
    """Response from listing campaigns"""

    data: List[TenDlcCampaign] = Field(..., description="Messaging campaigns")


class TenDlcCampaignResponse(BaseModel):
    """Response from creating or fetching a campaign"""

    data: TenDlcCampaign = Field(..., description="The campaign")


class TenDlcAssignment(BaseModel):
    """A phone number assigned to a campaign"""

    id: str = Field(..., description="Unique assignment identifier")
    campaign_id: str = Field(
        ..., alias="campaignId", description="The campaign the number is assigned to"
    )
    phone_number: str = Field(
        ..., alias="phoneNumber", description="The assigned phone number in E.164 format"
    )
    status: str = Field(
        ...,
        description=(
            "Assignment status (Active | Under review | Action needed); "
            "the number can send once Active"
        ),
    )
    assigned_at: Optional[str] = Field(
        default=None,
        alias="assignedAt",
        description="When the assignment completed (ISO 8601), or None while in progress",
    )

    model_config = ConfigDict(populate_by_name=True)


class TenDlcAssignmentResponse(BaseModel):
    """Response from assigning a number to a campaign"""

    data: TenDlcAssignment = Field(..., description="The assignment")


class TenDlcAssignmentListResponse(BaseModel):
    """Response from listing number-to-campaign assignments"""

    data: List[TenDlcAssignment] = Field(..., description="Number-to-campaign assignments")


# ============================================================================
# URL Shortener (branded links)
# ============================================================================


class ShortLink(BaseModel):
    """A shortened (optionally branded) link with click analytics"""

    code: str = Field(..., description="Short code identifying the link")
    short_url: str = Field(..., alias="shortUrl", description="Full short URL to share")
    destination_url: str = Field(
        ..., alias="destinationUrl", description="Where the short link redirects"
    )
    brand_slug: Optional[str] = Field(
        default=None,
        alias="brandSlug",
        description="Brand slug for a branded /l/:brand/:code link",
    )
    click_count: int = Field(
        default=0, alias="clickCount", description="Total clicks recorded"
    )
    disabled: bool = Field(
        default=False, description="Whether the link is disabled (kill switch)"
    )
    last_country: Optional[str] = Field(
        default=None, alias="lastCountry", description="Country of the most recent click"
    )
    last_clicked_at: Optional[str] = Field(
        default=None,
        alias="lastClickedAt",
        description="When the link was last clicked (ISO 8601)",
    )
    created_at: Optional[str] = Field(
        default=None, alias="createdAt", description="When the link was created (ISO 8601)"
    )
    spark: List[int] = Field(
        default_factory=list,
        description="14-day daily click histogram, oldest first",
    )

    model_config = ConfigDict(populate_by_name=True)


class CreateShortLinkResponse(BaseModel):
    """Response from creating a short link"""

    code: str = Field(..., description="Short code identifying the link")
    short_url: str = Field(..., alias="shortUrl", description="Full short URL to share")
    destination_url: str = Field(
        ..., alias="destinationUrl", description="Where the short link redirects"
    )

    model_config = ConfigDict(populate_by_name=True)


class ShortLinkListResponse(BaseModel):
    """Response from listing short links"""

    links: List[ShortLink] = Field(..., description="Short links, newest first")
    total: int = Field(..., description="Total number of links")


class UpdateShortLinkResponse(BaseModel):
    """Response from enabling/disabling a short link"""

    code: str = Field(..., description="Short code identifying the link")
    disabled: bool = Field(..., description="Whether the link is now disabled")


# ============================================================================
# WhatsApp
# ============================================================================


class WhatsAppSignupSession(BaseModel):
    """A newly started WhatsApp signup with its connect URL"""

    id: str = Field(..., description="Unique signup identifier")
    connect_url: str = Field(
        ...,
        alias="connectUrl",
        description="Hosted connect page URL a person must open in a browser",
    )
    status: str = Field(
        ...,
        description=(
            "Signup status: initiated | registering | active | failed. "
            "registering usually lasts a few minutes. expired is kept for "
            "compatibility; the API does not send it"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppSignup(BaseModel):
    """The status of a WhatsApp signup"""

    id: str = Field(..., description="Unique signup identifier")
    status: str = Field(
        ...,
        description=(
            "Signup status: initiated | registering | verifying | active | "
            "failed. registering usually lasts a few minutes. verifying means "
            "a number added by code is waiting for its code. expired is kept "
            "for compatibility; the API does not send it"
        ),
    )
    phone_number: str = Field(
        ..., alias="phoneNumber", description="The number being connected, in E.164 format"
    )
    business_account_id: Optional[str] = Field(
        default=None,
        alias="businessAccountId",
        description=(
            "The customer's WhatsApp Business Account id, once linked (and "
            "while a number added by code is verifying); None before the "
            "human completes the connect step"
        ),
    )
    failure_reasons: Optional[List[str]] = Field(
        default=None,
        alias="failureReasons",
        description=(
            "Why the signup failed, when status is failed. One code: "
            "setup_fee_payment_failed, signup_abandoned, meta_exchange_failed, "
            "registration_failed, waba_already_connected, waba_mismatch, "
            "registration_timeout, phone_number_mismatch, or for a number "
            "added by code verification_start_failed, verification_failed "
            "or verification_expired"
        ),
    )
    verification_method: Optional[str] = Field(
        default=None,
        alias="verificationMethod",
        description="How the code is delivered, sms or voice. Only while verifying",
    )
    verification_attempts_remaining: Optional[int] = Field(
        default=None,
        alias="verificationAttemptsRemaining",
        description=(
            "Wrong codes that can still be submitted before the signup "
            "fails. Only while verifying"
        ),
    )
    verification_code: Optional[str] = Field(
        default=None,
        alias="verificationCode",
        description=(
            "The code WhatsApp texted to the number, read from its inbound "
            "messages, or None when none has arrived. Only on signup.get() "
            "while verifying. Until a code has been submitted it is the newest "
            "code that has arrived since the signup started, so after a resend "
            "it still shows the earlier code until the new one arrives. Once "
            "WhatsApp has checked a code, only a code that arrived after the "
            "last submission or resend is returned. A submission answered with "
            "503 whatsapp_verification_unavailable is not counted, so the same "
            "unchecked code can come back, and submitting it again is safe"
        ),
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the status last changed (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppSender(BaseModel):
    """A number connected (or connecting) to WhatsApp"""

    phone_number: str = Field(
        ..., alias="phoneNumber", description="The sender, in E.164 format"
    )
    display_name: Optional[str] = Field(
        default=None,
        alias="displayName",
        description=(
            "The name recipients see - chosen during the connect flow and "
            "reviewed by Meta; None until set"
        ),
    )
    status: str = Field(
        ..., description="Connection status: pending | active | suspended"
    )
    quality_rating: Optional[str] = Field(
        default=None,
        alias="qualityRating",
        description='Meta quality rating (e.g. "GREEN"), or None before first rating',
    )
    business_account_id: Optional[str] = Field(
        default=None,
        alias="businessAccountId",
        description=(
            "The WhatsApp Business Account the number belongs to; pass it to "
            "signup.create() to add another number to it. None while pending"
        ),
    )
    business_name: Optional[str] = Field(
        default=None,
        alias="businessName",
        description=(
            "The account's business name; None while pending, or when the "
            "account has no business name on file"
        ),
    )
    calling_enabled: Optional[bool] = Field(
        default=None,
        alias="callingEnabled",
        description="Whether WhatsApp calling is on for the number",
    )
    outbound_calling_allowed: Optional[bool] = Field(
        default=None,
        alias="outboundCallingAllowed",
        description=(
            "Whether WhatsApp lets the business place calls from the number; "
            "False for +1, +20, +84 and +234 numbers"
        ),
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the sender was connected (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppSenderListResponse(BaseModel):
    """Response from listing WhatsApp senders"""

    senders: List[WhatsAppSender] = Field(
        ..., description="Numbers connected (or connecting) to WhatsApp, newest first"
    )


class WhatsAppSenderProfile(BaseModel):
    """A WhatsApp sender's business profile - what recipients see when they
    open your business in WhatsApp"""

    phone_number: str = Field(
        ..., alias="phoneNumber", description="The sender, in E.164 format"
    )
    display_name: Optional[str] = Field(
        default=None,
        alias="displayName",
        description="The business name recipients see; None until set",
    )
    profile_photo_url: Optional[str] = Field(
        default=None,
        alias="profilePhotoUrl",
        description="Profile photo URL; None when none is set",
    )
    category: Optional[str] = Field(
        default=None, description='Business category (e.g. "Restaurant"); None when unset'
    )
    about: Optional[str] = Field(
        default=None, description="Short profile line (max 139 chars); None when unset"
    )
    description: Optional[str] = Field(
        default=None,
        description="Longer business description (max 512 chars); None when unset",
    )
    email: Optional[str] = Field(
        default=None, description="Contact email shown on the profile; None when unset"
    )
    website: Optional[str] = Field(
        default=None, description="Website shown on the profile; None when unset"
    )
    address: Optional[str] = Field(
        default=None, description="Business address shown on the profile; None when unset"
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppCommand(BaseModel):
    """A command shown when a customer types "/" in a chat with the business"""

    command: str = Field(
        ...,
        description=(
            "Letters, digits or underscores, 1 to 32 characters; a leading "
            '"/" is stripped'
        ),
    )
    description: str = Field(..., description="What the command does, 1 to 256 characters")


class WhatsAppConversationalComponents(BaseModel):
    """A sender's ice breakers and commands"""

    phone_number: str = Field(
        ..., alias="phoneNumber", description="The sender, in E.164 format"
    )
    ice_breakers: List[str] = Field(
        default_factory=list,
        alias="iceBreakers",
        description=(
            "Up to 4 tappable suggestions shown when someone opens a chat "
            "with the business for the first time"
        ),
    )
    commands: List[WhatsAppCommand] = Field(
        default_factory=list,
        description='Up to 30 commands shown when the customer types "/"',
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppCallingSettings(BaseModel):
    """Whether WhatsApp calling is on for a sender"""

    phone_number: str = Field(
        ..., alias="phoneNumber", description="The sender, in E.164 format"
    )
    calling_enabled: bool = Field(
        ..., alias="callingEnabled", description="Whether WhatsApp calling is now on"
    )
    outbound_calling_allowed: bool = Field(
        ...,
        alias="outboundCallingAllowed",
        description=(
            "Whether WhatsApp lets the business place calls from the number; "
            "False for +1, +20, +84 and +234 numbers"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppTemplate(BaseModel):
    """A WhatsApp message template"""

    id: str = Field(..., description="Unique template identifier")
    name: str = Field(..., description="Template name")
    language: str = Field(..., description='Template language code (e.g. "en_US")')
    category: str = Field(
        ...,
        description=(
            "Category (AUTHENTICATION | UTILITY | MARKETING); Meta may "
            "reclassify - this value drives pricing"
        ),
    )
    status: str = Field(
        ...,
        description=(
            "Review status, e.g. PENDING | APPROVED | REJECTED | PAUSED | "
            "DISABLED; Meta may report others"
        ),
    )
    quality_rating: Optional[str] = Field(
        default=None,
        alias="qualityRating",
        description='Meta quality rating (e.g. "GREEN"), or None before first rating',
    )
    rejection_reason: Optional[str] = Field(
        default=None,
        alias="rejectionReason",
        description="Why Meta rejected the template, when status is REJECTED",
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the template was created (ISO 8601)"
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the template was last updated (ISO 8601)"
    )
    warnings: Optional[List[str]] = Field(
        default=None,
        description=(
            "Non-blocking submission warnings (e.g. an unapproved display "
            "name, or a marketing template without an opt-out button); "
            "present on create responses when applicable"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppTemplateListResponse(BaseModel):
    """Response from listing WhatsApp templates"""

    templates: List[WhatsAppTemplate] = Field(..., description="Your templates")


class WhatsAppTemplateDeletedResponse(BaseModel):
    """Response from deleting a WhatsApp template"""

    id: str = Field(..., description="The deleted template's id")
    deleted: bool = Field(..., description="Always True")


class WhatsAppWindow(BaseModel):
    """Whether a 24-hour customer-service window is open"""

    open: bool = Field(
        ..., description="True when a 24-hour customer-service window is currently open"
    )
    expires_at: Optional[str] = Field(
        default=None,
        alias="expiresAt",
        description=(
            "When the window closes (ISO 8601). After it closes this is the "
            "past expiry, with open False; None when Sendly has no window on "
            "record for the pair"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppMessageTemplate(BaseModel):
    """The template that was sent (template sends only)"""

    name: str = Field(..., description="Template name")
    language: str = Field(..., description="Template language code")
    category: str = Field(
        ...,
        description=(
            "Billed category (marketing | utility | authentication); Meta "
            "may reclassify templates - this is what was billed"
        ),
    )


class WhatsAppMessageDetails(BaseModel):
    """WhatsApp-specific details on a sent message"""

    kind: str = Field(
        ..., description="What was sent: text | media | template"
    )
    template: Optional[WhatsAppMessageTemplate] = Field(
        default=None, description="The template that was sent (template sends only)"
    )
    message_id: Optional[str] = Field(
        default=None,
        alias="messageId",
        description=(
            "WhatsApp message id - None until the first delivery report "
            "lands; populated on the message record afterwards"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class WhatsAppSmsFallback(BaseModel):
    """The SMS fallback of a WhatsApp message sent with fallback_to_sms=True"""

    channel: str = Field(default="sms", description='Always "sms"')
    status: str = Field(
        ...,
        description=(
            "pending until WhatsApp's outcome is known; sent when the SMS went; "
            "failed when the SMS was refused or credits ran out; unavailable "
            "when the SMS could no longer be sent from this number; skipped "
            "when the WhatsApp failure isn't one an SMS fixes"
        ),
    )
    reason: Optional[str] = Field(
        default=None,
        description="What made it fall back: window_closed, whatsapp_refused or whatsapp_failed",
    )
    message_id: Optional[str] = Field(
        default=None, alias="messageId", description="The SMS message's id, once it exists"
    )
    credits_used: Optional[int] = Field(
        default=None, alias="creditsUsed", description="Credits charged for the SMS"
    )
    error: Optional[str] = Field(default=None, description="Why the SMS didn't go")
    content_dropped: Optional[List[str]] = Field(
        default=None,
        alias="contentDropped",
        description="Template parts with no SMS form, such as quick_replies",
    )

    model_config = ConfigDict(populate_by_name=True)


Message.model_rebuild()


class WhatsAppMessage(BaseModel):
    """A sent WhatsApp message"""

    id: str = Field(..., description="Unique message identifier")
    channel: Literal["whatsapp"] = Field(..., description='Always "whatsapp"')
    message_format: Literal["whatsapp"] = Field(..., description='Always "whatsapp"')
    to: str = Field(..., description="Destination phone number")
    from_: str = Field(..., alias="from", description="Sending number")
    text: Optional[str] = Field(
        default=None,
        description=(
            "Body text for free-form text sends, or the caption for media "
            "sends (pass it as text with media_urls); None for template sends "
            "and media sent without a caption"
        ),
    )
    status: MessageStatus = Field(..., description="Current delivery status")
    segments: int = Field(
        default=1, description="Always 1 - WhatsApp has no segment concept"
    )
    credits_used: int = Field(
        default=0,
        alias="creditsUsed",
        description=(
            "Credits charged. Free-form text or media inside the 24-hour "
            "window: 1 credit each for the first 1,000 per sending number per "
            "calendar month (UTC), then the destination's utility template "
            "price; countries without a listed price use the default utility "
            "price of 12 credits. Templates are priced by category and "
            "destination country; countries without a listed price use 33 "
            "(marketing), 12 (utility) and 12 (authentication) credits. A "
            "failed send gives its slot back"
        ),
    )
    whatsapp: Optional[WhatsAppMessageDetails] = Field(
        default=None,
        description=(
            "WhatsApp-specific details. None when WhatsApp accepted the message "
            "but recording it failed: the message is in flight and was charged, "
            "so don't send it again"
        ),
    )
    created_at: Optional[str] = Field(
        default=None,
        alias="createdAt",
        description="When the message was created (ISO 8601). None in the same case as whatsapp",
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, description="Custom JSON metadata attached to the message"
    )
    fallback: Optional[WhatsAppSmsFallback] = Field(
        default=None,
        description=(
            "Present when the send asked for fallback_to_sms. When WhatsApp "
            "couldn't take the message and it went as an SMS, status is "
            "failed and fallback.status is sent (check with fell_back)"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)

    @property
    def fell_back(self) -> bool:
        """True when the message went as an SMS instead: fallback.status is sent"""
        return self.fallback is not None and self.fallback.status == "sent"


# ============================================================================
# RCS
# ============================================================================


class RcsAgent(BaseModel):
    """An RCS agent - the verified sender identity recipients see"""

    id: str = Field(..., description="Unique agent identifier - pass as agent_id on sends")
    name: str = Field(..., description="The agent name recipients see")
    status: str = Field(
        ...,
        description=(
            "Lifecycle status: draft | submitted | testing | approved | "
            "suspended. Only testing and approved agents can send"
        ),
    )
    use_case: Optional[str] = Field(
        default=None,
        alias="useCase",
        description="Declared messaging use case, or None when not set",
    )
    sendable: bool = Field(
        ...,
        description=(
            "True when the agent can send right now (approved for sending "
            "and fully provisioned)"
        ),
    )
    stage: Optional[str] = Field(
        default=None,
        description=(
            "Where the registration is, from draft to live; compare with "
            "RcsCustomerStage. None when the response does not report one"
        ),
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the agent was registered (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentListResponse(BaseModel):
    """Response from listing RCS agents"""

    agents: List[RcsAgent] = Field(..., description="Your agents, newest first")


class RcsCapability(BaseModel):
    """Whether a recipient can receive RCS from one of your agents"""

    to: str = Field(..., description="The recipient that was checked, in E.164 format")
    agent_id: str = Field(
        ..., alias="agentId", description="The agent the check ran as"
    )
    capable: bool = Field(
        ..., description="True when the recipient can receive RCS from this agent"
    )
    features: List[str] = Field(
        ...,
        description="RCS features the recipient supports (empty when not capable)",
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsMessageDetails(BaseModel):
    """RCS-specific details on a sent message.

    The fields that are populated depend on which leg delivered. A native
    RCS send carries ``kind`` and ``agent_name``; a send that fell back to
    SMS carries ``requested_channel`` (always ``'rcs'``), ``fallback_reason``
    and, when the request had suggestion chips, ``suggestions_dropped``.
    ``agent_id`` is present either way.
    """

    agent_id: str = Field(
        ..., alias="agentId", description="The RCS agent the send was attempted as"
    )
    kind: Optional[str] = Field(
        default=None,
        description="What was sent: text | card. None on an SMS fallback",
    )
    agent_name: Optional[str] = Field(
        default=None,
        alias="agentName",
        description="The agent name recipients see. None on an SMS fallback",
    )
    requested_channel: Optional[str] = Field(
        default=None,
        alias="requestedChannel",
        description=(
            'Always "rcs" on an SMS fallback - the channel the request asked '
            "for. None on a native RCS send"
        ),
    )
    suggestions_dropped: Optional[bool] = Field(
        default=None,
        alias="suggestionsDropped",
        description=(
            "True when the request carried suggestion chips and fell back to "
            "SMS - chips have no SMS form and were dropped"
        ),
    )
    fallback_reason: Optional[str] = Field(
        default=None,
        alias="fallbackReason",
        description=(
            "Why the send fell back to SMS: not_rcs_capable, or "
            "capability_check_failed when the recipient could not be checked. "
            "None on a native RCS send"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsMessage(BaseModel):
    """A message sent on the RCS channel.

    One type, two outcomes. Check ``channel`` (or ``fell_back_to``) to tell
    which leg delivered:

    - ``channel == 'rcs'``: delivered over RCS. ``rcs.kind`` says text or
      card, ``rcs.agent_name`` is the sender recipients saw.
    - ``channel == 'sms'``: the recipient's device or network doesn't
      support RCS, so it was delivered as SMS and billed as SMS.
      ``fell_back_to`` is ``'sms'`` and ``rcs.requested_channel`` is
      ``'rcs'``.
    """

    id: str = Field(..., description="Unique message identifier")
    channel: str = Field(
        ...,
        description=(
            '"rcs" when the message went out over RCS; "sms" when it fell '
            "back to SMS"
        ),
    )
    fell_back_to: Optional[str] = Field(
        default=None,
        alias="fellBackTo",
        description=(
            'Always "sms" when the message fell back to SMS; None when it '
            "went out over RCS"
        ),
    )
    message_format: str = Field(
        ..., description='"rcs" on a native send, "sms" on a fallback'
    )
    to: str = Field(..., description="Destination phone number")
    from_: str = Field(
        ...,
        alias="from",
        description=(
            "The agent name on a native RCS send; the SMS sender (a number "
            "or sender ID) on a fallback"
        ),
    )
    text: Optional[str] = Field(
        default=None, description="Body text for text sends; None for card sends"
    )
    status: MessageStatus = Field(..., description="Current delivery status")
    segments: int = Field(
        default=1,
        description="Always 1 over RCS; the billed SMS segment count on a fallback",
    )
    credits_used: int = Field(
        default=0,
        alias="creditsUsed",
        description="Credits charged (SMS pricing when the message fell back)",
    )
    rcs: RcsMessageDetails = Field(..., description="RCS-specific details")
    created_at: str = Field(
        ..., alias="createdAt", description="When the message was created (ISO 8601)"
    )
    metadata: Optional[Dict[str, Any]] = Field(
        default=None, description="Custom JSON metadata attached to the message"
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# RCS registration
# ============================================================================


class RcsCustomerStage(str, Enum):
    """Where an RCS registration is in its lifecycle, from draft to live.

    Serialized in ``RcsBrand.customer_stage``, ``RcsAgentDetail.customer_stage``
    and the top-level ``stage`` on registration responses. Model fields keep the
    plain string so a stage added later still parses; compare against these
    members (``agent.customer_stage == RcsCustomerStage.TESTING``).
    """

    DRAFT = "draft"
    IN_REVIEW = "in_review"
    CHANGES_REQUESTED = "changes_requested"
    REJECTED = "rejected"
    BRAND_VERIFICATION = "brand_verification"
    AGENT_REVIEW = "agent_review"
    TESTING = "testing"
    LAUNCH_REVIEW = "launch_review"
    LAUNCHING = "launching"
    LAUNCH_REJECTED = "launch_rejected"
    LIVE = "live"
    SUSPENDED = "suspended"
    FAILED = "failed"


class RcsReviewStatus(str, Enum):
    """Review state of a brand or agent, serialized in ``review_status``"""

    DRAFT = "draft"
    AWAITING_REVIEW = "awaiting_review"
    CHANGES_REQUESTED = "changes_requested"
    APPROVED_FOR_CARRIER = "approved_for_carrier"
    REJECTED = "rejected"
    LAUNCH_REQUESTED = "launch_requested"
    LAUNCH_SUBMITTED = "launch_submitted"
    LAUNCH_REJECTED = "launch_rejected"
    FAILED = "failed"


class RcsBrandAddress(BaseModel):
    """A brand's business address. Registration is open to US addresses"""

    line1: Optional[str] = Field(default=None, description="Street address")
    line2: Optional[str] = Field(default=None, description="Suite, floor, or unit")
    city: Optional[str] = Field(default=None, description="City")
    state: Optional[str] = Field(default=None, description="State or region")
    postal_code: Optional[str] = Field(
        default=None, alias="postalCode", description="Postal code"
    )
    country_code: Optional[str] = Field(
        default=None,
        alias="countryCode",
        description="ISO 3166-1 alpha-2 country code; must be US",
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsBrandContact(BaseModel):
    """The person the review team can reach about a brand"""

    first_name: Optional[str] = Field(default=None, alias="firstName", description="First name")
    last_name: Optional[str] = Field(default=None, alias="lastName", description="Last name")
    title: Optional[str] = Field(default=None, description="Job title")
    email: Optional[str] = Field(default=None, description="Contact email")
    phone_number: Optional[str] = Field(
        default=None, alias="phoneNumber", description="Contact phone number in E.164 format"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsBrand(BaseModel):
    """A business identity registered to send RCS"""

    id: str = Field(..., description="Unique brand identifier - pass as brand_id on agents")
    review_status: str = Field(
        ...,
        alias="reviewStatus",
        description="Review state (see RcsReviewStatus): draft | awaiting_review | ...",
    )
    customer_stage: str = Field(
        ...,
        alias="customerStage",
        description="Lifecycle stage derived from the brand alone (see RcsCustomerStage)",
    )
    display_name: str = Field(
        ..., alias="displayName", description="The brand name recipients see"
    )
    legal_name: str = Field(..., alias="legalName", description="Legal business name")
    legal_entity_type: str = Field(
        ...,
        alias="legalEntityType",
        description=(
            "LIMITED_LIABILITY_COMPANY | SOLE_PROPRIETORSHIP | PARTNERSHIP | "
            "CORPORATION | S_CORPORATION; empty on a fresh draft"
        ),
    )
    organization_type: str = Field(
        ...,
        alias="organizationType",
        description=(
            "PRIVATE_PROFIT | PUBLIC_PROFIT | NON_PROFIT | GOVERNMENT | UNKNOWN; "
            "empty on a fresh draft"
        ),
    )
    stock_symbol: Optional[str] = Field(
        default=None,
        alias="stockSymbol",
        description="EXCHANGE:TICKER for publicly traded businesses, else None",
    )
    website_url: str = Field(..., alias="websiteUrl", description="Business website (https)")
    ein: str = Field(..., description="Employer Identification Number")
    address: RcsBrandAddress = Field(..., description="Business address")
    contact: RcsBrandContact = Field(..., description="Review contact")
    review_note: Optional[str] = Field(
        default=None,
        alias="reviewNote",
        description="Note from the Sendly review, when changes were requested",
    )
    rejection_reason: Optional[str] = Field(
        default=None,
        alias="rejectionReason",
        description="Why the carrier network rejected the brand, when it did",
    )
    submitted_for_review_at: Optional[str] = Field(
        default=None,
        alias="submittedForReviewAt",
        description="When the brand was submitted for review (ISO 8601)",
    )
    sent_to_carrier_at: Optional[str] = Field(
        default=None,
        alias="sentToCarrierAt",
        description="When the brand went to the carrier network (ISO 8601)",
    )
    verified_at: Optional[str] = Field(
        default=None,
        alias="verifiedAt",
        description="When the carrier network verified the brand (ISO 8601)",
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the brand was created (ISO 8601)"
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the brand was last updated (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsBrandPrefill(BaseModel):
    """Brand details Sendly already holds for the workspace, ready to prefill
    ``client.rcs.brands.create()``. Only the keys on file are present."""

    display_name: Optional[str] = Field(default=None, alias="displayName")
    legal_name: Optional[str] = Field(default=None, alias="legalName")
    legal_entity_type: Optional[str] = Field(default=None, alias="legalEntityType")
    organization_type: Optional[str] = Field(default=None, alias="organizationType")
    website_url: Optional[str] = Field(default=None, alias="websiteUrl")
    ein: Optional[str] = Field(default=None)
    stock_symbol: Optional[str] = Field(default=None, alias="stockSymbol")
    address: Optional[RcsBrandAddress] = Field(default=None)
    contact: Optional[RcsBrandContact] = Field(default=None)

    model_config = ConfigDict(populate_by_name=True)


class RcsDossier(BaseModel):
    """What Sendly can prefill into a new RCS brand"""

    brand: RcsBrandPrefill = Field(..., description="Brand details on file (may be empty)")
    us_eligible: bool = Field(
        ...,
        alias="usEligible",
        description="False only when something on file names a non-US country",
    )
    source: str = Field(
        ...,
        description=(
            "Where the details came from: tendlc (your newest 10DLC brand) | "
            "verification (your active toll-free verification) | none"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentPhoneNumber(BaseModel):
    """A phone number shown on the agent's info sheet"""

    number: Optional[str] = Field(default=None, description="E.164 number")
    label: Optional[str] = Field(default=None, description="Label recipients see")

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentWebsite(BaseModel):
    """A website shown on the agent's info sheet"""

    url: Optional[str] = Field(default=None, description="https URL")
    label: Optional[str] = Field(default=None, description="Label recipients see")

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentEmail(BaseModel):
    """An email address shown on the agent's info sheet"""

    address: Optional[str] = Field(default=None, description="Email address")
    label: Optional[str] = Field(default=None, description="Label recipients see")

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentBasics(BaseModel):
    """The agent's identity: name, use case, branding, and info-sheet links.

    Media (``logo_url``, ``hero_url``) must be public https URLs; uploading
    assets is a dashboard-only step.
    """

    display_name: Optional[str] = Field(
        default=None, alias="displayName", description="The agent name recipients see"
    )
    use_case: Optional[str] = Field(
        default=None,
        alias="useCase",
        description="MULTI_USE | PROMOTIONAL | TRANSACTIONAL | OTP",
    )
    hosting_region: Optional[str] = Field(
        default=None,
        alias="hostingRegion",
        description="Set by Sendly; ignored on input",
    )
    description: Optional[str] = Field(
        default=None, description="What the agent is for, shown to recipients"
    )
    logo_url: Optional[str] = Field(
        default=None, alias="logoUrl", description="Public https URL of the logo"
    )
    hero_url: Optional[str] = Field(
        default=None, alias="heroUrl", description="Public https URL of the hero image"
    )
    brand_color: Optional[str] = Field(
        default=None, alias="brandColor", description="Accent color as #RGB or #RRGGBB"
    )
    privacy_policy_url: Optional[str] = Field(
        default=None, alias="privacyPolicyUrl", description="https URL of the privacy policy"
    )
    terms_and_conditions_url: Optional[str] = Field(
        default=None,
        alias="termsAndConditionsUrl",
        description="https URL of the terms and conditions",
    )
    phone_number: Optional[RcsAgentPhoneNumber] = Field(
        default=None, alias="phoneNumber", description="Phone number on the info sheet"
    )
    website: Optional[RcsAgentWebsite] = Field(
        default=None, description="Website on the info sheet"
    )
    email: Optional[RcsAgentEmail] = Field(default=None, description="Email on the info sheet")

    model_config = ConfigDict(populate_by_name=True)


class RcsInteraction(BaseModel):
    """One kind of conversation the agent will have"""

    interaction_type: Optional[str] = Field(
        default=None,
        alias="interactionType",
        description=(
            "TRANSACTIONAL_UPDATES | CUSTOMER_SUPPORT | LOYALTY_OR_REWARD | "
            "MARKETING_OR_PROMOTIONAL | ACCOUNT_ALERTS | TWO_WAY_CONVERSATION | OTHER"
        ),
    )
    description: Optional[str] = Field(default=None, description="What that looks like")

    model_config = ConfigDict(populate_by_name=True)


class RcsOptInMethod(BaseModel):
    """One way recipients opt in to messages from the agent"""

    method_type: Optional[str] = Field(
        default=None,
        alias="methodType",
        description="SMS | WEBSITE | MOBILE_APP | QR_CODE | SALE_POINT | OTHER",
    )
    description: Optional[str] = Field(default=None, description="How the opt-in works")

    model_config = ConfigDict(populate_by_name=True)


class RcsConsentSettings(BaseModel):
    """How recipients consent to, and can leave, the agent's messages"""

    opt_in_methods: Optional[List[RcsOptInMethod]] = Field(
        default=None, alias="optInMethods", description="Opt-in methods"
    )
    call_to_action: Optional[str] = Field(
        default=None, alias="callToAction", description="The opt-in call to action"
    )
    call_to_action_url: Optional[str] = Field(
        default=None, alias="callToActionUrl", description="Where the call to action lives"
    )
    call_to_action_media_url: Optional[str] = Field(
        default=None,
        alias="callToActionMediaUrl",
        description="Public https URL of a screenshot of the call to action",
    )
    double_opt_in: Optional[bool] = Field(
        default=None, alias="doubleOptIn", description="Whether opt-in is confirmed"
    )
    double_opt_in_message: Optional[str] = Field(
        default=None, alias="doubleOptInMessage", description="The confirmation message"
    )
    opt_in_message: Optional[str] = Field(
        default=None, alias="optInMessage", description="Sent on opt-in"
    )
    help_response: Optional[str] = Field(
        default=None, alias="helpResponse", description="Reply to a help request"
    )
    opt_out_response: Optional[str] = Field(
        default=None, alias="optOutResponse", description="Reply to an opt-out"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsCampaign(BaseModel):
    """What the agent sends, to whom, and with what consent - needed for launch"""

    company_overview: Optional[str] = Field(
        default=None, alias="companyOverview", description="About the business"
    )
    agent_overview: Optional[str] = Field(
        default=None, alias="agentOverview", description="What the agent does"
    )
    additional_information: Optional[str] = Field(
        default=None, alias="additionalInformation", description="Anything else reviewers need"
    )
    interactions: Optional[List[RcsInteraction]] = Field(
        default=None, description="Kinds of conversation (at least one to launch)"
    )
    message_examples: Optional[List[str]] = Field(
        default=None,
        alias="messageExamples",
        description="Example messages (at least three to launch)",
    )
    consent_settings: Optional[RcsConsentSettings] = Field(
        default=None, alias="consentSettings", description="Consent settings"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsTesting(BaseModel):
    """Evidence from testing the agent on an invited device"""

    test_url: Optional[str] = Field(
        default=None, alias="testUrl", description="Link to the test recording or screenshots"
    )
    message_id: Optional[str] = Field(
        default=None, alias="messageId", description="Id of a test message that was delivered"
    )
    additional_information: Optional[str] = Field(
        default=None, alias="additionalInformation", description="Notes for reviewers"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsTestDevice(BaseModel):
    """A phone invited to message the agent before launch"""

    id: str = Field(..., description="Unique device identifier")
    phone_number: str = Field(..., alias="phoneNumber", description="E.164 number")
    label: Optional[str] = Field(default=None, description="Who owns the device")
    invite_status: Optional[str] = Field(
        default=None,
        alias="inviteStatus",
        description="Invite state reported by the carrier network; None until invited",
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the device was added (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsTestDeviceInput(BaseModel):
    """A device to invite - pass to ``client.rcs.agents.set_test_devices()``"""

    phone_number: str = Field(
        ...,
        alias="phoneNumber",
        description="E.164 number, or a formatted 10-digit US number",
    )
    label: Optional[str] = Field(default=None, description="Who owns the device")

    model_config = ConfigDict(populate_by_name=True)


class RcsAgentDetail(BaseModel):
    """The full record of an RCS agent under registration"""

    id: str = Field(..., description="Unique agent identifier")
    brand_id: Optional[str] = Field(
        default=None, alias="brandId", description="The brand the agent belongs to"
    )
    status: str = Field(
        ...,
        description="Send status: draft | submitted | testing | approved | suspended",
    )
    review_status: str = Field(
        ...,
        alias="reviewStatus",
        description="Review state (see RcsReviewStatus)",
    )
    customer_stage: str = Field(
        ...,
        alias="customerStage",
        description="Lifecycle stage derived with the brand (see RcsCustomerStage)",
    )
    display_name: str = Field(
        ..., alias="displayName", description="The agent name recipients see"
    )
    use_case: Optional[str] = Field(
        default=None,
        alias="useCase",
        description="MULTI_USE | PROMOTIONAL | TRANSACTIONAL | OTP, or None when not set",
    )
    hosting_region: Optional[str] = Field(
        default=None, alias="hostingRegion", description="Set by Sendly"
    )
    basics: RcsAgentBasics = Field(..., description="Identity, branding, and info-sheet links")
    campaign: Optional[RcsCampaign] = Field(
        default=None, description="Campaign details, or None until provided"
    )
    testing: Optional[RcsTesting] = Field(
        default=None, description="Testing evidence, or None until provided"
    )
    review_note: Optional[str] = Field(
        default=None,
        alias="reviewNote",
        description="Note from the Sendly review, when changes were requested",
    )
    rejection_reason: Optional[str] = Field(
        default=None,
        alias="rejectionReason",
        description="Why the carrier network rejected the agent, when it did",
    )
    test_devices: List[RcsTestDevice] = Field(
        default_factory=list, alias="testDevices", description="Invited test devices"
    )
    submitted_for_review_at: Optional[str] = Field(
        default=None, alias="submittedForReviewAt", description="ISO 8601"
    )
    basics_submitted_at: Optional[str] = Field(
        default=None,
        alias="basicsSubmittedAt",
        description="When the basics went to the carrier network (ISO 8601)",
    )
    launch_submitted_at: Optional[str] = Field(
        default=None,
        alias="launchSubmittedAt",
        description="When the launch went to the carrier network (ISO 8601)",
    )
    live_at: Optional[str] = Field(
        default=None, alias="liveAt", description="When the agent went live (ISO 8601)"
    )
    created_at: str = Field(
        ..., alias="createdAt", description="When the agent was created (ISO 8601)"
    )
    updated_at: str = Field(
        ..., alias="updatedAt", description="When the agent was last updated (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class RcsTestDeviceListResponse(BaseModel):
    """Response from replacing an agent's test devices"""

    devices: List[RcsTestDevice] = Field(..., description="The full list after the change")


class RcsRegistration(BaseModel):
    """The workspace's RCS registration at a glance"""

    brand: Optional[RcsBrand] = Field(
        default=None, description="The latest agent's brand, else the newest brand"
    )
    agent: Optional[RcsAgentDetail] = Field(default=None, description="The newest agent")
    devices: List[RcsTestDevice] = Field(
        default_factory=list, description="That agent's test devices"
    )
    stage: str = Field(
        ..., description="Overall stage (see RcsCustomerStage); draft when nothing exists"
    )
    us_eligible: bool = Field(
        ...,
        alias="usEligible",
        description="False only when something on file names a non-US country",
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Voice calls
# ============================================================================


class CallStatus(str, Enum):
    """Where a call is in its life. ``scheduled`` is waiting for its
    ``scheduled_at``; ``ringing`` and ``active`` are live; the rest are
    terminal. ``suspended`` can appear on an internal call whose media
    dropped and may recover."""

    SCHEDULED = "scheduled"
    RINGING = "ringing"
    ACTIVE = "active"
    COMPLETED = "completed"
    NO_ANSWER = "no_answer"
    BUSY = "busy"
    CANCELLED = "cancelled"
    DECLINED = "declined"
    FAILED = "failed"
    SUSPENDED = "suspended"


class CallDirection(str, Enum):
    """Who placed the call"""

    INBOUND = "inbound"
    OUTBOUND = "outbound"


class CallKind(str, Enum):
    """``pstn`` is a phone call; ``internal`` is browser-to-browser between
    teammates."""

    PSTN = "pstn"
    INTERNAL = "internal"


class CallChannel(str, Enum):
    """How the far end reached the call: the phone network, WhatsApp, or a
    browser. ``Call.channel`` is a plain string, so a value added later is
    kept as it is."""

    PHONE = "phone"
    WHATSAPP = "whatsapp"
    BROWSER = "browser"


class CallHandledBy(str, Enum):
    """Who answered: an AI agent or the team in the dashboard"""

    AGENT = "agent"
    DASHBOARD = "dashboard"


class CallBilling(str, Enum):
    """``metered`` while a phone call is charged per minute, ``settled`` once
    it has ended, ``unbilled`` for calls that were never charged (internal
    calls, rows from before metering)."""

    METERED = "metered"
    SETTLED = "settled"
    UNBILLED = "unbilled"


class CallRecordingStatus(str, Enum):
    """State of the call's recording; ``recording_status`` on a call is None
    when nothing was recorded."""

    RECORDING = "recording"
    READY = "ready"
    FAILED = "failed"


class VoiceAgentKind(str, Enum):
    """Who answers a call. ``sendly``: Sendly writes the replies from the
    agent's instructions. ``custom_llm``: Sendly listens and speaks, and your
    chat completions endpoint writes each reply. ``sip``: Sendly connects the
    caller to your agent's SIP address. ``websocket``: Sendly streams the call
    audio to your ``wss://`` server and plays back what it sends.
    ``VoiceAgent.kind`` and ``Call.agent_kind`` are plain strings, so a value
    added later is kept as it is."""

    SENDLY = "sendly"
    CUSTOM_LLM = "custom_llm"
    SIP = "sip"
    WEBSOCKET = "websocket"


class CallTransferStatus(str, Enum):
    """Where a transfer is. ``pending`` while the number rings, ``completed``
    once the caller was handed over, ``failed`` when it did not go through
    and the caller is still on the call. ``CallTransfer.status`` is a plain
    string, so a value added later is kept as it is."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class CallTransferFailureReason(str, Enum):
    """Why a transfer failed. ``unknown`` when no definite answer came back.
    ``CallTransfer.failure_reason`` is a plain string, so a value added later
    is kept as it is."""

    BUSY = "busy"
    NO_ANSWER = "no_answer"
    DECLINED = "declined"
    UNAVAILABLE = "unavailable"
    UNKNOWN = "unknown"


class VoiceForwardingVoicemail(BaseModel):
    """Voicemail for a forwarded call nobody answered"""

    enabled: bool = Field(..., description="Whether a missed caller can leave a voicemail")
    greeting: Optional[str] = Field(
        default=None, description="What the caller hears first; None uses the default greeting"
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceForwardingMissedCallText(BaseModel):
    """The text sent back to a caller nobody answered"""

    enabled: bool = Field(..., description="Whether a missed caller gets a text from the number")
    body: Optional[str] = Field(default=None, description="The text; None sends the default")

    model_config = ConfigDict(populate_by_name=True)


class VoiceForwarding(BaseModel):
    """Where a number forwards its calls, and what happens when nobody answers"""

    object: str = Field(default="voice_forwarding", description="Always 'voice_forwarding'")
    number_id: str = Field(..., alias="numberId", description="The forwarding number's id")
    phone_number: str = Field(..., alias="phoneNumber", description="The forwarding number in E.164")
    active: bool = Field(..., description="True while calls are forwarded (voice_mode is forward)")
    forward_to: str = Field(..., alias="forwardTo", description="The phone that rings, in E.164")
    ring_timeout_secs: int = Field(
        ..., alias="ringTimeoutSecs", description="Seconds it rings before the call counts as missed"
    )
    caller_id: str = Field(
        ..., alias="callerId", description="caller | number: the caller ID the forwarded call shows"
    )
    voicemail: VoiceForwardingVoicemail
    missed_call_text: VoiceForwardingMissedCallText = Field(..., alias="missedCallText")
    created_at: str = Field(..., alias="createdAt", description="ISO 8601")
    updated_at: str = Field(..., alias="updatedAt", description="ISO 8601")

    model_config = ConfigDict(populate_by_name=True)


class CallForwardingMissedCallText(BaseModel):
    """What happened to the text sent to a missed caller"""

    status: str = Field(..., description="sent | skipped | failed")
    reason: Optional[str] = Field(default=None, description="Why it was skipped or failed")
    message_id: Optional[str] = Field(default=None, alias="messageId")

    model_config = ConfigDict(populate_by_name=True)


class CallForwarding(BaseModel):
    """What happened to a call the number forwarded"""

    to: str = Field(..., description="The phone it rang, in E.164")
    outcome: str = Field(
        ...,
        description="ringing | answered | no_answer | busy | failed | caller_hung_up | skipped",
    )
    voicemail_taken: bool = Field(default=False, alias="voicemailTaken")
    missed_call_text: Optional[CallForwardingMissedCallText] = Field(
        default=None, alias="missedCallText"
    )
    sip_code: Optional[int] = Field(default=None, alias="sipCode")

    model_config = ConfigDict(populate_by_name=True)


class CallTransfer(BaseModel):
    """The latest transfer on a call"""

    to: str = Field(..., description="The number the caller is transferred to, in E.164")
    status: str = Field(
        ..., description="pending | completed | failed (see CallTransferStatus)"
    )
    failure_reason: Optional[str] = Field(
        default=None,
        alias="failureReason",
        description=(
            "busy | no_answer | declined | unavailable | unknown (see "
            "CallTransferFailureReason); None unless status is failed"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class CallTranscriptLine(BaseModel):
    """One line of an agent-handled call's transcript"""

    speaker: str = Field(..., description="caller | agent")
    text: str = Field(..., description="What was said")
    at_ms: int = Field(..., alias="atMs", description="Milliseconds since the call was answered")

    model_config = ConfigDict(populate_by_name=True)


class CallConnect(BaseModel):
    """How the person on a call placed with ``calls.click_to_call()`` joins it"""

    type: str = Field(
        ...,
        description=(
            "browser when the person joins from a browser with a join token, phone "
            "when Sendly rang their phone first and then dialled the number"
        ),
    )
    number: Optional[str] = Field(
        default=None, description="The phone Sendly rang first (E.164); None for browser"
    )
    answered_at: Optional[str] = Field(
        default=None,
        alias="answeredAt",
        description="When that phone picked up (ISO 8601); None until then, and for browser",
    )

    model_config = ConfigDict(populate_by_name=True)


class CallSummary(BaseModel):
    """AI-written notes on an answered call (preview)"""

    object: str = Field(default="call_summary", description="Always 'call_summary'")
    call_id: str = Field(..., alias="callId", description="The call the notes belong to")
    status: str = Field(
        ...,
        description=(
            "none | pending | ready | failed | skipped; the text fields are set "
            "only when ready"
        ),
    )
    summary: Optional[str] = Field(default=None, description="What happened on the call")
    caller_intent: Optional[str] = Field(
        default=None, alias="callerIntent", description="What the other party wanted"
    )
    outcome: Optional[str] = Field(default=None, description="How the call ended for them")
    next_steps: List[str] = Field(
        default_factory=list, alias="nextSteps", description="Up to 5 follow-up actions"
    )
    sentiment: Optional[str] = Field(
        default=None, description="positive | neutral | negative | mixed"
    )
    follow_up_at: Optional[str] = Field(
        default=None,
        alias="followUpAt",
        description="When they asked to be contacted again (ISO 8601)",
    )
    failure_reason: Optional[str] = Field(
        default=None,
        alias="failureReason",
        description=(
            "no_transcript | empty_transcript | model_error | model_unavailable | "
            "no_notes; None unless failed or skipped"
        ),
    )
    completed_at: Optional[str] = Field(
        default=None, alias="completedAt", description="When the notes were written (ISO 8601)"
    )

    model_config = ConfigDict(populate_by_name=True)


class CallJoin(BaseModel):
    """What a browser needs to join a call placed with connect type browser"""

    token: str = Field(..., description="A signed token that lets one browser join this call only")
    url: str = Field(..., description="The address the calling client connects to with token")
    expires_at: str = Field(
        ...,
        alias="expiresAt",
        description="When token stops working (ISO 8601), ten minutes after it was issued",
    )

    model_config = ConfigDict(populate_by_name=True)


class CallHandover(BaseModel):
    """An AI agent's warm handover to a person (preview)"""

    to: str = Field(..., description="The person's number, in E.164")
    status: str = Field(..., description="dialing | connected | failed")
    reason: str = Field(default="", description="Why the agent handed over")
    briefing: str = Field(default="", description="What the agent told the person")
    failure_reason: Optional[str] = Field(
        default=None,
        alias="failureReason",
        description="declined | no_answer | voicemail | failed | caller_left; None unless failed",
    )
    accepted_by: Optional[str] = Field(
        default=None, alias="acceptedBy", description="keypad | voice; None until accepted"
    )
    started_at: str = Field(..., alias="startedAt", description="ISO 8601")
    connected_at: Optional[str] = Field(default=None, alias="connectedAt", description="ISO 8601")

    model_config = ConfigDict(populate_by_name=True)


class Call(BaseModel):
    """A phone call or a browser-to-browser call in the workspace"""

    id: str = Field(..., description="Unique call identifier")
    object: str = Field(default="call", description="Always 'call'")
    kind: str = Field(..., description="pstn | internal (see CallKind)")
    channel: Optional[str] = Field(
        default=None,
        description=(
            "phone | whatsapp | browser (see CallChannel); other values may "
            "be added. An inbound WhatsApp call can read phone until the "
            "carrier labels it"
        ),
    )
    direction: str = Field(..., description="inbound | outbound (see CallDirection)")
    status: str = Field(..., description="Call status (see CallStatus)")
    handled_by: str = Field(
        ..., alias="handledBy", description="agent | dashboard (see CallHandledBy)"
    )
    agent_id: Optional[str] = Field(
        default=None, alias="agentId", description="The AI agent on the call, when there is one"
    )
    from_: Optional[str] = Field(
        default=None, alias="from", description="Calling number in E.164; None on internal calls"
    )
    to: Optional[str] = Field(
        default=None, description="Called number in E.164; None on internal calls"
    )
    caller_name: Optional[str] = Field(default=None, alias="callerName")
    callee_name: Optional[str] = Field(default=None, alias="calleeName")
    started_at: str = Field(..., alias="startedAt", description="When the call began (ISO 8601)")
    answered_at: Optional[str] = Field(
        default=None, alias="answeredAt", description="When it was answered (ISO 8601)"
    )
    ended_at: Optional[str] = Field(
        default=None, alias="endedAt", description="When it ended (ISO 8601)"
    )
    duration_secs: int = Field(
        default=0, alias="durationSecs", description="Answered seconds; 0 until the call ends"
    )
    credits_charged: int = Field(
        default=0, alias="creditsCharged", description="Credits charged so far (final once ended)"
    )
    billing: str = Field(..., description="metered | settled | unbilled (see CallBilling)")
    hangup_class: Optional[str] = Field(
        default=None,
        alias="hangupClass",
        description=(
            "Why the call ended, for example normal, max_duration, silence_timeout, "
            "agent_error or schedule_cancelled; None while live"
        ),
    )
    end_reason: Optional[str] = Field(
        default=None,
        alias="endReason",
        description=(
            "How the call ended on the phone network: completed, busy, declined, "
            "no_answer, unavailable, invalid_number, blocked, rejected, network_error, "
            "cancelled, not_placed or ended; None while live"
        ),
    )
    sip_code: Optional[int] = Field(
        default=None,
        alias="sipCode",
        description=(
            "Final response code from the phone network when an outgoing call was not "
            "answered, such as 486, 480 or 608; None while live, once answered, or when none was received"
        ),
    )
    agent_kind: Optional[str] = Field(
        default=None,
        alias="agentKind",
        description=(
            "sendly | custom_llm | sip | websocket (see VoiceAgentKind): which kind "
            "of agent answered; None when no agent handled the call"
        ),
    )
    agent_fallback: bool = Field(
        default=False,
        alias="agentFallback",
        description=(
            "True when your own agent could not be reached (or dropped), so Sendly "
            "said a short line and transferred the caller or took a message"
        ),
    )
    transfer: Optional[CallTransfer] = Field(
        default=None,
        description="The latest transfer on the call; None when it was never transferred",
    )
    forwarding: Optional["CallForwarding"] = Field(
        default=None,
        description="Set only on a call the number forwarded to another phone",
    )
    recording_status: Optional[str] = Field(
        default=None,
        alias="recordingStatus",
        description="recording | ready | failed, or None when nothing was recorded",
    )
    metadata: Dict[str, str] = Field(
        default_factory=dict, description="The key/value pairs attached on create"
    )
    connect: Optional[CallConnect] = Field(
        default=None,
        description=(
            "Only on a call placed with calls.click_to_call(): how the person joins it. "
            "None on every other call"
        ),
    )
    scheduled_at: Optional[str] = Field(
        default=None,
        alias="scheduledAt",
        description=(
            "When Sendly rings your phone for a call placed with calls.schedule() "
            "(ISO 8601). Present only on such a call, before and after it rings"
        ),
    )
    transcript: Optional[List[CallTranscriptLine]] = Field(
        default=None,
        description=(
            "Only on calls.get() and only for agent-handled calls; None otherwise. "
            "An empty list means nothing was said."
        ),
    )
    summary: Optional[CallSummary] = Field(
        default=None,
        description="The call's AI notes; only on calls.get() once call summaries are on",
    )
    handover: Optional[CallHandover] = Field(
        default=None,
        description="The agent's handover to a person; only on calls.get() when there was one",
    )

    model_config = ConfigDict(populate_by_name=True)


class CallPagination(BaseModel):
    """Paging details on a call listing"""

    total: int = Field(..., description="Total calls matching the filters")
    limit: int = Field(..., description="Page size used")
    offset: int = Field(..., description="Offset used")
    has_more: bool = Field(..., alias="hasMore", description="Whether another page exists")

    model_config = ConfigDict(populate_by_name=True)


class CallListResponse(BaseModel):
    """Response from listing calls"""

    data: List[Call] = Field(..., description="Calls, newest first")
    pagination: CallPagination = Field(..., description="Paging details")


class HumanCall(Call):
    """A call placed with ``calls.click_to_call()``, with what a browser needs to join it"""

    join: Optional[CallJoin] = Field(
        default=None,
        description="How to join from a browser; None when connect.type is phone",
    )


class CallRecording(BaseModel):
    """Where to fetch a call's recording"""

    call_id: str = Field(..., alias="callId", description="The call the recording belongs to")
    status: str = Field(
        ...,
        description=(
            "none (nothing was recorded) | recording | ready | failed; "
            "url is set only when ready"
        ),
    )
    url: Optional[str] = Field(
        default=None, description="Signed download URL, valid for 5 minutes; None unless ready"
    )
    expires_at: Optional[str] = Field(
        default=None, alias="expiresAt", description="When the URL stops working (ISO 8601)"
    )
    content_type: Optional[str] = Field(
        default=None, alias="contentType", description="audio/ogg when ready, else None"
    )

    model_config = ConfigDict(populate_by_name=True)


class CallConsentType(str, Enum):
    """The kind of consent the person you are calling gave"""

    PRIOR_EXPRESS_WRITTEN = "prior_express_written"
    PRIOR_EXPRESS = "prior_express"


class CallConsent(BaseModel):
    """Your attestation that the person agreed to be called. Stored with the call."""

    type: str = Field(
        ...,
        description=(
            "prior_express_written (telemarketing) | prior_express (informational); "
            "see CallConsentType"
        ),
    )
    captured_at: str = Field(
        ...,
        alias="capturedAt",
        description="When consent was captured (ISO 8601); must not be in the future",
    )
    source: Optional[str] = Field(
        default=None,
        description=(
            "Up to 500 characters on where or how consent was captured: a form URL, "
            "CRM record id or recording id"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class CreateCallRequest(BaseModel):
    """Request body for ``client.calls.create()``"""

    to: str = Field(..., description="Number to call, in E.164 (US or Canada)")
    agent_id: str = Field(..., alias="agentId", description="The AI agent that handles the call")
    consent: CallConsent = Field(..., description="Required attestation of the person's consent")
    from_: Optional[str] = Field(
        default=None,
        alias="from",
        description="A voice-enabled number in the workspace; required when there are several",
    )
    context: Optional[str] = Field(
        default=None, description="Up to 2000 characters added to the agent's instructions"
    )
    metadata: Optional[Dict[str, str]] = Field(
        default=None, description="Up to 20 string pairs echoed on reads and webhooks"
    )
    record: Optional[bool] = Field(
        default=None, description="Record this call; defaults to the workspace setting"
    )
    announce_recording: Optional[bool] = Field(
        default=None,
        alias="announceRecording",
        description="Say 'This call is recorded.' first when recorded; defaults to the workspace setting",
    )
    max_duration_secs: Optional[int] = Field(
        default=None, alias="maxDurationSecs", description="60-3600, default 3600"
    )
    silence_timeout_secs: Optional[int] = Field(
        default=None, alias="silenceTimeoutSecs", description="10-300, default 30"
    )

    model_config = ConfigDict(populate_by_name=True)


class ListCallsOptions(BaseModel):
    """Filters for ``client.calls.list()``"""

    limit: Optional[int] = Field(default=None, description="1-100, default 50")
    offset: Optional[int] = Field(default=None, description="Rows to skip, default 0")
    status: Optional[str] = Field(default=None, description="One CallStatus value")
    direction: Optional[str] = Field(default=None, description="inbound | outbound")
    kind: Optional[str] = Field(default=None, description="pstn | internal")
    agent_id: Optional[str] = Field(default=None, alias="agentId")
    agent_kind: Optional[str] = Field(
        default=None,
        alias="agentKind",
        description="sendly | custom_llm | sip | websocket (see VoiceAgentKind)",
    )
    to: Optional[str] = Field(default=None, description="Exact E.164 match")
    from_: Optional[str] = Field(default=None, alias="from", description="Exact E.164 match")

    model_config = ConfigDict(populate_by_name=True)


class TransferCallRequest(BaseModel):
    """Request body for ``client.calls.transfer()``"""

    to: Optional[str] = Field(
        default=None,
        description=(
            "Number to transfer the caller to, in E.164 (US or Canada); the "
            "agent's transfer number when left out"
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


# ============================================================================
# Voice configuration
# ============================================================================


class VoiceMode(str, Enum):
    """How a number answers inbound phone calls. Always ``none`` when voice is
    off for the number."""

    NONE = "none"
    RING_DASHBOARD = "ring_dashboard"
    AGENT = "agent"
    FORWARD = "forward"


class EmergencyAddress(BaseModel):
    """A street address registered for emergency calls from a number"""

    street: str = Field(..., description="Street address")
    unit: Optional[str] = Field(default=None, description="Suite, apartment or floor")
    city: str = Field(..., description="City")
    state: str = Field(..., description="State or province code, e.g. TX")
    zip: str = Field(..., description="Five-digit ZIP code, or a Canadian postal code")
    country: str = Field(..., description="US | CA")

    model_config = ConfigDict(populate_by_name=True)


class VoiceNumberEmergencyAddress(BaseModel):
    """The emergency address on file for a number"""

    status: str = Field(
        ..., description="provisioning | active, or the failure status the registration ended in"
    )
    address: Optional[EmergencyAddress] = Field(
        default=None, description="The registered address; None if none is stored"
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceNumberRates(BaseModel):
    """Credits charged per started minute for calls on a number"""

    inbound: int = Field(..., description="Inbound call answered by the team")
    outbound: int = Field(..., description="Outbound call")
    agent: int = Field(..., description="Inbound call answered by an AI agent")


class VoiceNumber(BaseModel):
    """A workspace phone number and how it handles phone calls"""

    id: str = Field(..., description="Number identifier")
    object: str = Field(default="voice_number", description="Always 'voice_number'")
    phone_number: str = Field(..., alias="phoneNumber", description="The number in E.164")
    phone_number_type: Optional[str] = Field(
        default=None, alias="phoneNumberType", description="local | toll_free | mobile"
    )
    country_code: Optional[str] = Field(
        default=None, alias="countryCode", description="ISO country code, e.g. US"
    )
    is_default: bool = Field(
        default=False, alias="isDefault", description="Whether this is the default sender"
    )
    voice_enabled: bool = Field(
        ..., alias="voiceEnabled", description="Whether the number takes and places calls"
    )
    voice_mode: str = Field(
        ..., alias="voiceMode", description="none | ring_dashboard | agent | forward (see VoiceMode)"
    )
    agent_id: Optional[str] = Field(
        default=None,
        alias="agentId",
        description="The agent that answers when voice_mode is agent; may be None otherwise",
    )
    emergency_address: Optional[VoiceNumberEmergencyAddress] = Field(
        default=None,
        alias="emergencyAddress",
        description="None when no emergency address was ever registered",
    )
    rate_per_minute: VoiceNumberRates = Field(
        ..., alias="ratePerMinute", description="Credits per started minute"
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceNumberListResponse(BaseModel):
    """Response from listing voice numbers"""

    data: List[VoiceNumber] = Field(..., description="Active numbers in the workspace")


class VoiceAgentTools(BaseModel):
    """What an AI agent may do on a call beyond talking"""

    send_sms: bool = Field(
        default=True,
        alias="sendSms",
        description="Whether the agent may text the other party during the call",
    )
    transfer_to: Optional[str] = Field(
        default=None,
        alias="transferTo",
        description=(
            "A number in E.164 the agent transfers a caller to when asked for a "
            "person, and where client.calls.transfer() sends the caller when no "
            "number is given. None when the agent cannot transfer."
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class SipTransport(str, Enum):
    """How a SIP call is carried. A ``sips:`` address always uses ``tls``."""

    AUTO = "auto"
    UDP = "udp"
    TCP = "tcp"
    TLS = "tls"


class SipMediaEncryption(str, Enum):
    """Whether a SIP call's audio is encrypted. ``require`` needs ``tls``."""

    DISABLE = "disable"
    ALLOW = "allow"
    REQUIRE = "require"


class WebsocketAudioFormat(str, Enum):
    """The audio format a ``websocket`` agent receives and sends"""

    PCM16_16000 = "pcm16_16000"
    PCM16_24000 = "pcm16_24000"
    PCM16_8000 = "pcm16_8000"
    MULAW_8000 = "mulaw_8000"


class VoiceAgentConnection(BaseModel):
    """How Sendly reaches your own agent, as returned on a ``VoiceAgent``.

    Which fields are set follows the agent's ``kind``: ``custom_llm`` sets
    ``base_url``, ``model``, ``header_names`` and ``has_api_key``; ``sip``
    sets ``uri``, ``transport``, ``media_encryption``, ``username``,
    ``has_password`` and ``headers``; ``websocket`` sets ``url``,
    ``audio_format``, ``has_auth_token`` and ``custom_parameters``. The rest
    are None. Secrets (the API key, header values for ``custom_llm``, the SIP
    password and the auth token) are never returned, only whether one is
    saved.
    """

    base_url: Optional[str] = Field(
        default=None,
        alias="baseUrl",
        description="custom_llm: Sendly sends POST {base_url}/chat/completions with streaming on",
    )
    model: Optional[str] = Field(
        default=None, description="custom_llm: the model name sent in each request"
    )
    header_names: Optional[List[str]] = Field(
        default=None,
        alias="headerNames",
        description="custom_llm: names of the extra headers sent; their values are never returned",
    )
    has_api_key: Optional[bool] = Field(
        default=None, alias="hasApiKey", description="custom_llm: whether an API key is saved"
    )
    uri: Optional[str] = Field(
        default=None,
        description="sip: your agent's SIP address, e.g. sip:+15125550100@sip.example.com",
    )
    transport: Optional[str] = Field(
        default=None, description="sip: auto | udp | tcp | tls (see SipTransport)"
    )
    media_encryption: Optional[str] = Field(
        default=None,
        alias="mediaEncryption",
        description="sip: disable | allow | require (see SipMediaEncryption)",
    )
    username: Optional[str] = Field(default=None, description="sip: digest auth username, or None")
    has_password: Optional[bool] = Field(
        default=None, alias="hasPassword", description="sip: whether a password is saved"
    )
    headers: Optional[Dict[str, str]] = Field(
        default=None, description="sip: extra X- headers sent on the call"
    )
    url: Optional[str] = Field(default=None, description="websocket: your wss:// server")
    audio_format: Optional[str] = Field(
        default=None,
        alias="audioFormat",
        description="websocket: the audio format both ways (see WebsocketAudioFormat)",
    )
    has_auth_token: Optional[bool] = Field(
        default=None, alias="hasAuthToken", description="websocket: whether an auth token is saved"
    )
    custom_parameters: Optional[Dict[str, str]] = Field(
        default=None,
        alias="customParameters",
        description="websocket: sent to your server in the start message",
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceAgentCustomLlmConnectionInput(BaseModel):
    """``connection`` for a ``custom_llm`` agent on create or update.

    Only the fields you set are sent. On an update that keeps the kind, the
    fields you leave out keep their saved values. For ``api_key`` and
    ``headers``, leaving the field out keeps the saved value and None removes
    it.
    """

    base_url: Optional[str] = Field(
        default=None,
        alias="baseUrl",
        description=(
            "An https:// URL, up to 2048 characters, with no credentials or #; a "
            "trailing / is dropped. Sendly sends POST {base_url}/chat/completions "
            "with streaming on. Required when the agent becomes custom_llm."
        ),
    )
    model: Optional[str] = Field(
        default=None,
        description="1-200 characters: letters, digits and _ . : / @ + -",
    )
    api_key: Optional[str] = Field(
        default=None,
        alias="apiKey",
        description="Sent as Authorization: Bearer. None removes the saved key.",
    )
    headers: Optional[Dict[str, str]] = Field(
        default=None,
        description=(
            "Up to 10 extra headers with secret values. Replaces the saved set; "
            "None removes them. Authorization, Content-Type, Content-Length, Host, "
            "Connection, Transfer-Encoding, User-Agent and X-Sendly-* can't be set."
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceAgentSipConnectionInput(BaseModel):
    """``connection`` for a ``sip`` agent on create or update.

    Only the fields you set are sent. On an update that keeps the kind, the
    fields you leave out keep their saved values. Leaving ``password`` out
    keeps the saved one and None removes it.
    """

    uri: Optional[str] = Field(
        default=None,
        description=(
            "sip: or sips: with a user part and a hostname (not an IP address), "
            "e.g. sip:+15125550100@sip.example.com. Only ;transport= may follow."
        ),
    )
    transport: Optional[str] = Field(
        default=None,
        description="auto | udp | tcp | tls (see SipTransport); defaults to tcp",
    )
    media_encryption: Optional[str] = Field(
        default=None,
        alias="mediaEncryption",
        description=(
            "disable | allow | require (see SipMediaEncryption); defaults to allow. "
            "require needs the tls transport."
        ),
    )
    username: Optional[str] = Field(default=None, description="Digest auth username")
    password: Optional[str] = Field(
        default=None, description="Digest auth password. None removes the saved one."
    )
    headers: Optional[Dict[str, str]] = Field(
        default=None,
        description=(
            "Up to 10 headers named X-... (not X-Sendly-...). Replaces the saved "
            "set; None removes them."
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceAgentWebsocketConnectionInput(BaseModel):
    """``connection`` for a ``websocket`` agent on create or update.

    Only the fields you set are sent. On an update that keeps the kind, the
    fields you leave out keep their saved values. Leaving ``auth_token`` out
    keeps the saved one and None removes it.
    """

    url: Optional[str] = Field(
        default=None,
        description="A wss:// URL, up to 2048 characters, with no credentials or #",
    )
    audio_format: Optional[str] = Field(
        default=None,
        alias="audioFormat",
        description="One WebsocketAudioFormat value; defaults to pcm16_16000",
    )
    auth_token: Optional[str] = Field(
        default=None,
        alias="authToken",
        description="Sent as Authorization: Bearer. None removes the saved token.",
    )
    custom_parameters: Optional[Dict[str, str]] = Field(
        default=None,
        alias="customParameters",
        description=(
            "Up to 20 string values (keys 1-40 characters of letters, digits and "
            "_ . : -, values up to 500 characters) sent in the start message. "
            "Replaces the saved set; None removes them."
        ),
    )

    model_config = ConfigDict(populate_by_name=True)


VoiceAgentConnectionInput = Union[
    VoiceAgentCustomLlmConnectionInput,
    VoiceAgentSipConnectionInput,
    VoiceAgentWebsocketConnectionInput,
    Dict[str, Any],
]


class VoiceAgentHandover(BaseModel):
    """An agent's warm handover to a person (preview)"""

    enabled: bool = Field(default=False, description="Whether the agent hands callers to a person")
    number: Optional[str] = Field(default=None, description="The person's number, in E.164")
    when_to_hand_over: str = Field(
        default="",
        alias="whenToHandOver",
        description="When to hand over, besides the caller asking for a person",
    )

    model_config = ConfigDict(populate_by_name=True)


class VoiceCallSummarySettings(BaseModel):
    """Whether AI notes are written after each answered call (preview)"""

    object: str = Field(default="voice_call_summary_settings")
    enabled: bool = Field(..., description="Off by default")


class VoiceAgent(BaseModel):
    """An AI agent that answers and places phone calls"""

    id: str = Field(..., description="Agent identifier")
    object: str = Field(default="voice_agent", description="Always 'voice_agent'")
    name: str = Field(..., description="Name shown in the dashboard and used by the agent")
    enabled: bool = Field(..., description="Disabled agents take no calls")
    voice: str = Field(..., description="Voice id (see client.voice.voices.list())")
    voice_label: str = Field(..., alias="voiceLabel", description="Human-readable voice name")
    language: str = Field(..., description="Language tag, e.g. en-US")
    greeting: str = Field(default="", description="What the agent says first")
    instructions: str = Field(default="", description="How the agent should behave")
    kind: str = Field(
        default="sendly",
        description="sendly | custom_llm | sip | websocket (see VoiceAgentKind)",
    )
    connection: Optional[VoiceAgentConnection] = Field(
        default=None,
        description="How Sendly reaches your own agent; None for a sendly agent",
    )
    has_signing_secret: bool = Field(
        default=False,
        alias="hasSigningSecret",
        description=(
            "Whether the agent has a signing secret. Your own agents do: Sendly "
            "signs every request to them with it"
        ),
    )
    signing_secret: Optional[str] = Field(
        default=None,
        alias="signingSecret",
        description=(
            "The agent's signing secret, set only on the create or update response "
            "that just made it (creating your own agent, switching to one, or "
            "rotate_signing_secret=True); None on every other read. Save it now; "
            "it is never shown again."
        ),
    )
    tools: VoiceAgentTools = Field(
        default_factory=VoiceAgentTools, description="What the agent may do on a call"
    )
    handover: Optional[VoiceAgentHandover] = Field(
        default=None,
        description="The agent's handover to a person; None until one is set (preview)",
    )
    can_send_sms: bool = Field(
        default=False,
        alias="canSendSms",
        description="Whether the agent holds the sending key it needs to text",
    )
    calls_handled: int = Field(default=0, alias="callsHandled", description="Calls it has handled")
    avg_duration_secs: int = Field(
        default=0, alias="avgDurationSecs", description="Average call length in seconds"
    )
    created_at: str = Field(..., alias="createdAt", description="ISO 8601")
    updated_at: str = Field(..., alias="updatedAt", description="ISO 8601")

    model_config = ConfigDict(populate_by_name=True)


class VoiceAgentListResponse(BaseModel):
    """Response from listing voice agents"""

    data: List[VoiceAgent] = Field(..., description="Agents in the workspace")


class DeletedVoiceAgent(BaseModel):
    """Response from deleting a voice agent"""

    id: str = Field(..., description="The deleted agent's identifier")
    object: str = Field(default="voice_agent", description="Always 'voice_agent'")
    deleted: bool = Field(..., description="Always True")


class VoiceAgentTestOutcome(str, Enum):
    """What a connection test found. ``ok``, or why not:
    ``blocked_destination`` (the host isn't a public address),
    ``unreachable``, ``timeout``, ``tls_failed``, ``auth_required`` (the SIP
    server wants credentials the agent doesn't have), ``auth_failed`` (the
    key, token or credentials were refused), ``not_found`` (wrong path or SIP
    user), ``rejected`` (any other refusal) or ``bad_reply`` (an answer
    outside the protocol). ``VoiceAgentTest.outcome`` is a plain string, so a
    value added later is kept as it is."""

    OK = "ok"
    BLOCKED_DESTINATION = "blocked_destination"
    UNREACHABLE = "unreachable"
    TIMEOUT = "timeout"
    TLS_FAILED = "tls_failed"
    AUTH_REQUIRED = "auth_required"
    AUTH_FAILED = "auth_failed"
    NOT_FOUND = "not_found"
    REJECTED = "rejected"
    BAD_REPLY = "bad_reply"


class VoiceAgentTestStepName(str, Enum):
    """A step of a connection test. ``address``: the host resolved to a
    public address. ``connect``: a connection opened. ``login``: the SIP
    server accepted the credentials. ``reply``: the agent answered as it
    should. ``VoiceAgentTestStep.step`` is a plain string, so a value added
    later is kept as it is."""

    ADDRESS = "address"
    CONNECT = "connect"
    LOGIN = "login"
    REPLY = "reply"


class VoiceAgentTestStep(BaseModel):
    """One step of a connection test"""

    step: str = Field(
        ..., description="address | connect | login | reply (see VoiceAgentTestStepName)"
    )
    ok: bool = Field(..., description="Whether this step worked")
    detail: str = Field(default="", description="What happened at this step, in plain words")


class VoiceAgentTest(BaseModel):
    """Response from ``client.voice.agents.test()``. A failed test is still a
    successful request: check ``ok``."""

    ok: bool = Field(..., description="Whether the agent answered the way a call needs")
    outcome: str = Field(
        ...,
        description=(
            "ok | blocked_destination | unreachable | timeout | tls_failed | "
            "auth_required | auth_failed | not_found | rejected | bad_reply "
            "(see VoiceAgentTestOutcome)"
        ),
    )
    message: str = Field(
        default="",
        description="One or two sentences to show a person: what happened and what to change",
    )
    status: Optional[int] = Field(
        default=None, description="The HTTP or SIP status the agent answered with, or None"
    )
    latency_ms: Optional[int] = Field(
        default=None,
        alias="latencyMs",
        description="How long the agent took to answer, or None",
    )
    signed: bool = Field(
        default=False,
        description=(
            "Whether the request carried X-Sendly-Signature, as calls do. Always "
            "False for sip"
        ),
    )
    steps: List[VoiceAgentTestStep] = Field(
        default_factory=list,
        description="Each step tried, in order, up to the first that failed",
    )

    model_config = ConfigDict(populate_by_name=True)


class Voice(BaseModel):
    """A voice an agent can speak with"""

    id: str = Field(..., description="Voice id to pass as an agent's voice")
    label: str = Field(..., description="Human-readable name")
    language: str = Field(..., description="Language the voice speaks, e.g. en")


class VoiceListResponse(BaseModel):
    """Response from listing voices"""

    data: List[Voice] = Field(..., description="Voices available to agents")


class VoiceDoNotCallEntry(BaseModel):
    """A number on the workspace's voice do-not-call list"""

    object: str = Field(
        default="voice_do_not_call_entry", description="Always 'voice_do_not_call_entry'"
    )
    phone_number: str = Field(..., alias="phoneNumber", description="The listed number, E.164")
    source: str = Field(
        ...,
        description=(
            "api | dashboard | agent (an AI agent added it when the person asked "
            "not to be called again); other values may be added"
        ),
    )
    reason: Optional[str] = Field(default=None, description="Why it was added")
    call_id: Optional[str] = Field(
        default=None, alias="callId", description="The call on which an agent added it"
    )
    created_at: str = Field(..., alias="createdAt", description="When it was added (ISO 8601)")

    model_config = ConfigDict(populate_by_name=True)


class VoiceDoNotCallPagination(BaseModel):
    """Paging details on the do-not-call list"""

    total: int = Field(..., description="Entries on the list")
    limit: int = Field(..., description="Page size used")
    offset: int = Field(..., description="Offset used")
    has_more: bool = Field(..., alias="hasMore", description="Whether another page exists")

    model_config = ConfigDict(populate_by_name=True)


class VoiceDoNotCallListResponse(BaseModel):
    """Response from listing the do-not-call list"""

    data: List[VoiceDoNotCallEntry] = Field(..., description="Entries, newest first")
    pagination: VoiceDoNotCallPagination = Field(..., description="Paging details")


class RemovedVoiceDoNotCallEntry(BaseModel):
    """Response from removing a number from the do-not-call list"""

    object: str = Field(default="voice_do_not_call_entry")
    phone_number: str = Field(..., alias="phoneNumber")
    deleted: bool = Field(..., description="Always True")

    model_config = ConfigDict(populate_by_name=True)


class UpdateVoiceNumberRequest(BaseModel):
    """Request body for ``client.voice.numbers.update()``"""

    voice_enabled: Optional[bool] = Field(default=None, alias="voiceEnabled")
    voice_mode: Optional[str] = Field(
        default=None, alias="voiceMode", description="none | ring_dashboard | agent"
    )
    agent_id: Optional[str] = Field(default=None, alias="agentId")

    model_config = ConfigDict(populate_by_name=True)


class CreateVoiceAgentRequest(BaseModel):
    """Request body for ``client.voice.agents.create()``"""

    name: str = Field(..., description="1-80 characters")
    enabled: Optional[bool] = Field(default=None)
    voice: Optional[str] = Field(default=None, description="A voice id; unknown ids use the default")
    language: Optional[str] = Field(default=None, description="Language tag, e.g. en-US")
    greeting: Optional[str] = Field(default=None, description="Up to 500 characters")
    instructions: Optional[str] = Field(default=None, description="Up to 4000 characters")
    tools: Optional[VoiceAgentTools] = Field(default=None)
    kind: Optional[str] = Field(
        default=None, description="sendly (the default) | custom_llm | sip | websocket"
    )
    connection: Optional[Dict[str, Any]] = Field(
        default=None, description="How Sendly reaches your own agent, matching kind"
    )

    model_config = ConfigDict(populate_by_name=True)


class UpdateVoiceAgentRequest(BaseModel):
    """Request body for ``client.voice.agents.update()``"""

    name: Optional[str] = Field(default=None, description="1-80 characters")
    enabled: Optional[bool] = Field(default=None)
    voice: Optional[str] = Field(default=None)
    language: Optional[str] = Field(default=None)
    greeting: Optional[str] = Field(default=None)
    instructions: Optional[str] = Field(default=None)
    tools: Optional[VoiceAgentTools] = Field(default=None)
    kind: Optional[str] = Field(default=None, description="sendly | custom_llm | sip | websocket")
    connection: Optional[Dict[str, Any]] = Field(
        default=None, description="Merged into the saved connection when kind is unchanged"
    )
    rotate_signing_secret: Optional[bool] = Field(
        default=None,
        alias="rotateSigningSecret",
        description="True makes a new signing secret; the old one stops working at once",
    )

    model_config = ConfigDict(populate_by_name=True)


class TestVoiceAgentRequest(BaseModel):
    """Request body for ``client.voice.agents.test()``. Leave it out to test
    the saved connection."""

    __test__ = False

    kind: Optional[str] = Field(
        default=None,
        description=(
            "custom_llm | sip | websocket: the kind of the settings in connection. "
            "Defaults to the agent's own kind"
        ),
    )
    connection: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Settings to test instead of the saved ones. Nothing is saved",
    )
    instructions: Optional[str] = Field(
        default=None,
        description="For custom_llm: the system prompt to send, up to 4000 characters",
    )

    model_config = ConfigDict(populate_by_name=True)


# ==================== Short codes ====================


class ShortCodeIssue(BaseModel):
    """A compliance problem with a short code application, by field"""

    path: str = Field(
        ..., description="The field the issue is about, such as helpResponse or documents.loa"
    )
    message: str = Field(..., description="What to change, for people")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeDocument(BaseModel):
    """A carrier form the application needs, and where it stands"""

    kind: str = Field(
        ...,
        description=(
            "order_brief | brand_registration | content_provider_registration | "
            "migration_letter | loa. More values may be added"
        ),
    )
    template_ready: bool = Field(
        default=False,
        alias="templateReady",
        description="Whether Sendly has prepared the form for signing",
    )
    signed_at: Optional[str] = Field(
        default=None, alias="signedAt", description="When the form was signed"
    )
    signed_by_name: Optional[str] = Field(
        default=None, alias="signedByName", description="Who signed it"
    )
    awaiting_signature: bool = Field(
        default=False,
        alias="awaitingSignature",
        description="Whether a signing link is out and has not expired",
    )

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeApplication(BaseModel):
    """The short code application a workspace is filling in, or has filed.

    With no application yet this is the empty shape: ``id`` is None, the
    choices show their defaults, and every answer is None.
    """

    id: Optional[str] = Field(default=None, description="None before the first save")
    short_code: Optional[str] = Field(
        default=None,
        alias="shortCode",
        description="The assigned code's digits. None until Sendly assigns one",
    )
    country_code: str = Field(default="US", alias="countryCode", description="Always US today")
    status: str = Field(
        ...,
        description=(
            "requested | provisioning | parked | active | suspended | cancelled. "
            "Only active can send. More values may be added"
        ),
    )
    review_status: str = Field(
        ...,
        alias="reviewStatus",
        description=(
            "draft | awaiting_review | changes_requested | approved_for_filing | "
            "filed | rejected. More values may be added"
        ),
    )
    review_note: Optional[str] = Field(
        default=None, alias="reviewNote", description="Sendly's note from the review"
    )
    order_type: str = Field(default="new", alias="orderType", description="new | migration")
    code_type: str = Field(default="random", alias="codeType", description="random | vanity")
    content_provider_same_as_brand: bool = Field(
        default=True,
        alias="contentProviderSameAsBrand",
        description="Whether the content provider is the brand itself",
    )
    sample_messages: List[str] = Field(
        default_factory=list, alias="sampleMessages", description="Example messages"
    )
    use_case: Optional[str] = Field(default=None, alias="useCase")
    opt_in_flow: Optional[str] = Field(default=None, alias="optInFlow")
    opt_in_confirmation: Optional[str] = Field(default=None, alias="optInConfirmation")
    help_response: Optional[str] = Field(default=None, alias="helpResponse")
    stop_confirmation: Optional[str] = Field(default=None, alias="stopConfirmation")
    message_frequency: Optional[str] = Field(default=None, alias="messageFrequency")
    campaign_keyword: Optional[str] = Field(default=None, alias="campaignKeyword")
    expected_monthly_volume: Optional[str] = Field(default=None, alias="expectedMonthlyVolume")
    expected_daily_volume: Optional[str] = Field(default=None, alias="expectedDailyVolume")
    privacy_policy_url: Optional[str] = Field(default=None, alias="privacyPolicyUrl")
    terms_url: Optional[str] = Field(default=None, alias="termsUrl")
    requested_digits: Optional[str] = Field(default=None, alias="requestedDigits")
    losing_provider: Optional[str] = Field(default=None, alias="losingProvider")
    brand_contact_name: Optional[str] = Field(default=None, alias="brandContactName")
    brand_contact_email: Optional[str] = Field(default=None, alias="brandContactEmail")
    brand_contact_phone: Optional[str] = Field(default=None, alias="brandContactPhone")
    content_provider_legal_name: Optional[str] = Field(
        default=None, alias="contentProviderLegalName"
    )
    content_provider_ein: Optional[str] = Field(default=None, alias="contentProviderEin")
    content_provider_contact_name: Optional[str] = Field(
        default=None, alias="contentProviderContactName"
    )
    content_provider_contact_email: Optional[str] = Field(
        default=None, alias="contentProviderContactEmail"
    )
    content_provider_contact_phone: Optional[str] = Field(
        default=None, alias="contentProviderContactPhone"
    )
    brand_registration_status: Optional[str] = Field(
        default=None,
        alias="brandRegistrationStatus",
        description=(
            "not_started | submitted | awaiting_email_verification | vetting | "
            "registered | rejected"
        ),
    )
    content_provider_registration_status: Optional[str] = Field(
        default=None, alias="contentProviderRegistrationStatus"
    )
    submitted_at: Optional[str] = Field(default=None, alias="submittedAt")
    reviewed_at: Optional[str] = Field(
        default=None, alias="reviewedAt", description="When Sendly finished reviewing it"
    )
    filed_at: Optional[str] = Field(default=None, alias="filedAt")
    activated_at: Optional[str] = Field(default=None, alias="activatedAt")
    registry_revetting_due_at: Optional[str] = Field(
        default=None,
        alias="registryRevettingDueAt",
        description="When the registry registration is next due to be re-vetted",
    )
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    updated_at: Optional[str] = Field(default=None, alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodePrefillAddress(BaseModel):
    """The business address from the workspace's details. Only known parts"""

    line1: Optional[str] = None
    line2: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = Field(default=None, alias="postalCode")
    country_code: Optional[str] = Field(default=None, alias="countryCode")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodePrefillContact(BaseModel):
    """The business contact from the workspace's details. Only known parts"""

    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

    model_config = ConfigDict(populate_by_name=True)


class ShortCodePrefill(BaseModel):
    """Suggestions from what the workspace has already told Sendly: its 10DLC
    brand or its toll-free verification. Never saved on the application
    unless sent back with a save. Fields with no value are None."""

    source: str = Field(default="none", description="tendlc | verification | none")
    legal_name: Optional[str] = Field(default=None, alias="legalName")
    dba: Optional[str] = None
    ein: Optional[str] = None
    website_url: Optional[str] = Field(default=None, alias="websiteUrl")
    address: Optional[ShortCodePrefillAddress] = None
    contact: Optional[ShortCodePrefillContact] = None
    privacy_policy_url: Optional[str] = Field(
        default=None,
        alias="privacyPolicyUrl",
        description="From the toll-free verification",
    )
    terms_url: Optional[str] = Field(
        default=None, alias="termsUrl", description="From the toll-free verification"
    )
    uses_hosted_legal_pages: Optional[bool] = Field(
        default=None,
        alias="usesHostedLegalPages",
        description="Whether the toll-free verification uses Sendly's hosted legal pages",
    )

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeGeneratedDefaults(BaseModel):
    """Wording Sendly suggested. Submit refuses it with
    ``short_code_ai_draft_unedited`` until a person has edited it."""

    use_case: Optional[str] = Field(default=None, alias="useCase")
    opt_in_flow: Optional[str] = Field(default=None, alias="optInFlow")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeQuote(BaseModel):
    """The price: the published one for this code type, or once submitted
    the one fixed at submit"""

    code_type: str = Field(default="random", alias="codeType", description="random | vanity")
    monthly_usd: int = Field(default=0, alias="monthlyUsd", description="Monthly lease, in USD")
    setup_usd: int = Field(default=0, alias="setupUsd", description="One-time setup fee, in USD")
    currency: str = Field(default="USD")
    auto_billed: bool = Field(
        default=False,
        alias="autoBilled",
        description="Always False, kept for older clients; billing says what is charged",
    )
    setup_cents: int = Field(
        default=0, alias="setupCents", description="One-time setup fee in cents, charged at submit"
    )
    monthly_cents: int = Field(
        default=0,
        alias="monthlyCents",
        description="Monthly lease in cents, fixed when the application is submitted",
    )
    minimum_term_months: int = Field(
        default=0,
        alias="minimumTermMonths",
        description="The lease runs at least this many months from go-live",
    )
    setup_charged_at: str = Field(default="submit", alias="setupChargedAt")
    lease_starts_at: str = Field(default="go_live", alias="leaseStartsAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeLeasePastDue(BaseModel):
    """A lease month that has not been paid"""

    charge_id: str = Field(..., alias="chargeId")
    amount_cents: int = Field(default=0, alias="amountCents")
    status: str = Field(default="")
    period_start: Optional[str] = Field(default=None, alias="periodStart")
    period_end: Optional[str] = Field(default=None, alias="periodEnd")
    first_failed_at: Optional[str] = Field(default=None, alias="firstFailedAt")
    pause_at: Optional[str] = Field(
        default=None,
        alias="pauseAt",
        description="When sending from the code pauses if the month is still unpaid",
    )
    notice_stage: Optional[str] = Field(default=None, alias="noticeStage")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeLease(BaseModel):
    """The monthly lease of a short code"""

    monthly_cents: int = Field(default=0, alias="monthlyCents")
    minimum_term_months: int = Field(default=0, alias="minimumTermMonths")
    starts_at: Optional[str] = Field(
        default=None, alias="startsAt", description="Present on the application; always go_live"
    )
    state: str = Field(
        default="not_started",
        description="not_started | running | past_due | paused | ending | ended",
    )
    billing_enabled: bool = Field(
        default=False,
        alias="billingEnabled",
        description="False while Sendly is not billing leases yet",
    )
    started_at: Optional[str] = Field(default=None, alias="startedAt")
    next_charge_at: Optional[str] = Field(default=None, alias="nextChargeAt")
    paid_through: Optional[str] = Field(default=None, alias="paidThrough")
    term_ends_at: Optional[str] = Field(default=None, alias="termEndsAt")
    ends_at: Optional[str] = Field(
        default=None, alias="endsAt", description="Set once the lease is cancelled"
    )
    cancel_requested_at: Optional[str] = Field(default=None, alias="cancelRequestedAt")
    past_due: Optional[ShortCodeLeasePastDue] = Field(default=None, alias="pastDue")
    due_months: int = Field(
        default=0,
        alias="dueMonths",
        description="Months that fell due and are charged in the next daily run",
    )
    due_cents: int = Field(default=0, alias="dueCents")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeCharge(BaseModel):
    """One short code charge: the setup fee or a lease month"""

    id: str
    kind: str = Field(..., description="setup | lease")
    amount_cents: int = Field(default=0, alias="amountCents")
    status: str = Field(
        default="",
        description="paid, refunded, waived, not_charged, or a payment still being taken",
    )
    paid_at: Optional[str] = Field(default=None, alias="paidAt")
    refunded_cents: int = Field(default=0, alias="refundedCents")
    refunded_at: Optional[str] = Field(default=None, alias="refundedAt")
    period_start: Optional[str] = Field(default=None, alias="periodStart")
    period_end: Optional[str] = Field(default=None, alias="periodEnd")
    created_at: Optional[str] = Field(default=None, alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeSetupFee(BaseModel):
    """Where a short code's one-time setup fee stands"""

    amount_cents: int = Field(default=0, alias="amountCents")
    status: str = Field(
        default="unpaid",
        description=(
            "unpaid | processing | requires_action | failed | no_payment_method | "
            "paid | waived | refund_pending | refunded"
        ),
    )
    charged_at: Optional[str] = Field(
        default=None, alias="chargedAt", description="Always submit on the application"
    )
    paid_at: Optional[str] = Field(default=None, alias="paidAt")
    refunded_cents: int = Field(default=0, alias="refundedCents")
    refunded_at: Optional[str] = Field(default=None, alias="refundedAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeTerms(BaseModel):
    """The short code terms, and which version was accepted at submit"""

    version: str = Field(default="")
    accepted_version: Optional[str] = Field(default=None, alias="acceptedVersion")
    accepted_at: Optional[str] = Field(default=None, alias="acceptedAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeBilling(BaseModel):
    """Where the money stands on a short code application"""

    setup_fee: ShortCodeSetupFee = Field(..., alias="setupFee")
    lease: ShortCodeLease
    terms: Optional[ShortCodeTerms] = None
    refund_policy: Optional[str] = Field(default=None, alias="refundPolicy")
    exempt: Optional[str] = Field(
        default=None,
        description="mock | enterprise when the workspace isn't charged by card, else None",
    )
    charges: List[ShortCodeCharge] = Field(default_factory=list)

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeListBilling(BaseModel):
    """Where a listed short code's setup fee and lease stand"""

    setup_fee: ShortCodeSetupFee = Field(..., alias="setupFee")
    lease: ShortCodeLease

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeVerification(BaseModel):
    """Whether the workspace's business is verified, which submitting needs"""

    verified: bool = False
    state: str = Field(
        default="not_started",
        description="verified | in_review | needs_attention | not_started",
    )
    href: str = Field(default="", description="The dashboard page for the verification")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeCarrierApproval(BaseModel):
    """One carrier's certification of the code"""

    carrier: str = Field(..., description="ATT | TMOBILE | VERIZON | US_CELLULAR")
    label: str = Field(default="", description="The carrier's name, such as T-Mobile")
    status: str = Field(
        default="not_submitted",
        description="not_submitted | submitted | in_review | approved | rejected",
    )
    updated_at: Optional[str] = Field(default=None, alias="updatedAt")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeCarriers(BaseModel):
    """Where each carrier's certification stands"""

    approved: int = 0
    total: int = 0
    overall: str = Field(
        default="not_submitted",
        description="not_submitted | in_progress | approved | rejected",
    )
    by_carrier: List[ShortCodeCarrierApproval] = Field(default_factory=list, alias="byCarrier")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodePayment(BaseModel):
    """On submit: the setup fee's status and whether this call charged it"""

    status: str
    charged: bool = False

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeApplicationView(BaseModel):
    """The short code application plus everything needed to act on it"""

    enabled: bool = True
    application: ShortCodeApplication
    prefill: Optional[ShortCodePrefill] = None
    editable: bool = Field(default=False, description="Whether a save can change the application")
    lock_message: Optional[str] = Field(
        default=None, alias="lockMessage", description="Why it cannot be edited; None while it can"
    )
    can_start_new_application: bool = Field(
        default=False,
        alias="canStartNewApplication",
        description="Whether it is finished, so the next save starts a new one",
    )
    generated_defaults: Optional[ShortCodeGeneratedDefaults] = Field(
        default=None, alias="generatedDefaults"
    )
    required_documents: List[str] = Field(default_factory=list, alias="requiredDocuments")
    missing_documents: List[str] = Field(default_factory=list, alias="missingDocuments")
    documents: List[ShortCodeDocument] = Field(default_factory=list)
    quote: Optional[ShortCodeQuote] = None
    billing: Optional[ShortCodeBilling] = None
    verification: Optional[ShortCodeVerification] = None
    carriers: Optional[ShortCodeCarriers] = None
    submitted: Optional[bool] = Field(default=None, description="On submit: always True")
    already_submitted: Optional[bool] = Field(
        default=None,
        alias="alreadySubmitted",
        description="On submit: True when it was already with Sendly, and nothing was charged",
    )
    notified: Optional[bool] = Field(
        default=None, description="On submit: whether Sendly's review team was told"
    )
    payment: Optional[ShortCodePayment] = Field(
        default=None,
        description="On submit: the setup fee's status and whether this call charged it",
    )
    ignored_fields: Optional[List[str]] = Field(
        default=None,
        alias="ignoredFields",
        description="On a save: fields Sendly or the carriers own, which were not saved",
    )

    model_config = ConfigDict(populate_by_name=True)


class ShortCodePreflight(BaseModel):
    """What a dry run of the application says, without changing anything"""

    ok: bool = Field(..., description="Whether the application can be submitted as it is")
    issues: List[ShortCodeIssue] = Field(default_factory=list)
    required_documents: List[str] = Field(default_factory=list, alias="requiredDocuments")
    missing_documents: List[str] = Field(default_factory=list, alias="missingDocuments")
    documents: List[ShortCodeDocument] = Field(default_factory=list)
    ignored_fields: Optional[List[str]] = Field(default=None, alias="ignoredFields")

    model_config = ConfigDict(populate_by_name=True)


class ShortCode(BaseModel):
    """One of the workspace's short code applications, with its code once
    Sendly assigns one. ``short_code`` is None until then; drafts, rejected
    and cancelled applications are listed too."""

    id: str
    short_code: Optional[str] = Field(default=None, alias="shortCode")
    country_code: str = Field(default="US", alias="countryCode")
    status: str = Field(
        ...,
        description=(
            "requested | provisioning | parked | active | suspended | cancelled. "
            "Only active can send"
        ),
    )
    review_status: str = Field(..., alias="reviewStatus")
    use_case: str = Field(default="", alias="useCase")
    created_at: Optional[str] = Field(default=None, alias="createdAt")
    billing: Optional[ShortCodeListBilling] = None

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeListResponse(BaseModel):
    """Every short code application and code of the workspace, newest first"""

    short_codes: List[ShortCode] = Field(default_factory=list, alias="shortCodes")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeApplicationInput(BaseModel):
    """Answers to save on the short code application. Every field is
    optional: a field left out keeps its saved value, and None (when set
    explicitly) or a blank string clears it."""

    use_case: Optional[str] = Field(default=None, alias="useCase")
    opt_in_flow: Optional[str] = Field(default=None, alias="optInFlow")
    opt_in_confirmation: Optional[str] = Field(default=None, alias="optInConfirmation")
    help_response: Optional[str] = Field(
        default=None,
        alias="helpResponse",
        description=(
            "The reply to HELP: the program name, a help contact, "
            "'Msg&data rates may apply', the message frequency and how to stop"
        ),
    )
    stop_confirmation: Optional[str] = Field(default=None, alias="stopConfirmation")
    message_frequency: Optional[str] = Field(
        default=None,
        alias="messageFrequency",
        description="Specific, such as '4 messages per month', or 'Message frequency varies'",
    )
    campaign_keyword: Optional[str] = Field(default=None, alias="campaignKeyword")
    expected_monthly_volume: Optional[str] = Field(default=None, alias="expectedMonthlyVolume")
    expected_daily_volume: Optional[str] = Field(default=None, alias="expectedDailyVolume")
    privacy_policy_url: Optional[str] = Field(default=None, alias="privacyPolicyUrl")
    terms_url: Optional[str] = Field(default=None, alias="termsUrl")
    country_code: Optional[str] = Field(default=None, alias="countryCode", description="Only US")
    order_type: Optional[str] = Field(
        default=None, alias="orderType", description="new | migration"
    )
    code_type: Optional[str] = Field(default=None, alias="codeType", description="random | vanity")
    requested_digits: Optional[str] = Field(
        default=None,
        alias="requestedDigits",
        description="5 or 6 digits: the vanity code, or the code being migrated",
    )
    losing_provider: Optional[str] = Field(default=None, alias="losingProvider")
    brand_contact_name: Optional[str] = Field(default=None, alias="brandContactName")
    brand_contact_email: Optional[str] = Field(default=None, alias="brandContactEmail")
    brand_contact_phone: Optional[str] = Field(default=None, alias="brandContactPhone")
    content_provider_same_as_brand: Optional[bool] = Field(
        default=None, alias="contentProviderSameAsBrand"
    )
    content_provider_legal_name: Optional[str] = Field(
        default=None, alias="contentProviderLegalName"
    )
    content_provider_ein: Optional[str] = Field(default=None, alias="contentProviderEin")
    content_provider_contact_name: Optional[str] = Field(
        default=None, alias="contentProviderContactName"
    )
    content_provider_contact_email: Optional[str] = Field(
        default=None, alias="contentProviderContactEmail"
    )
    content_provider_contact_phone: Optional[str] = Field(
        default=None, alias="contentProviderContactPhone"
    )
    sample_messages: Optional[List[str]] = Field(default=None, alias="sampleMessages")

    model_config = ConfigDict(populate_by_name=True)


class ShortCodeSubmitInput(ShortCodeApplicationInput):
    """The body of a submit: final answers, plus acceptance of the price"""

    accept_terms: Optional[bool] = Field(
        default=None,
        alias="acceptTerms",
        description=(
            "Accepts the $999 setup fee, charged to the workspace's card at "
            "submit, the monthly lease from go-live and the 3-month minimum. "
            "Submit is refused with short_code_invalid_application until True"
        ),
    )


class AgentOnboardingStepError(BaseModel):
    """Why an onboarding step failed"""

    code: str = Field(..., description="A stable error code, such as workspace_limit_reached")
    message: str = Field(..., description="What went wrong and what to change, in plain words")


class AgentOnboardingStep(BaseModel):
    """One step of an agent onboarding"""

    name: str = Field(
        ...,
        description="workspace | opt_in_page | phone_number | verification | invitation | api_key",
    )
    status: str = Field(..., description="pending | running | completed | skipped | failed")
    started_at: Optional[str] = Field(default=None, alias="startedAt")
    completed_at: Optional[str] = Field(default=None, alias="completedAt")
    error: Optional[AgentOnboardingStepError] = None

    model_config = ConfigDict(populate_by_name=True)


class EmbedComponent(str, Enum):
    """A component an embed session may show. ``call-button`` is a phone
    that calls the contact from the browser."""

    CONVERSATION = "conversation"
    INBOX = "inbox"
    VERIFICATION_STATUS = "verification-status"
    CALL_BUTTON = "call-button"


class EmbedTheme(BaseModel):
    """How the embedded components look"""

    accent_color: Optional[str] = Field(
        default=None, alias="accentColor", description="Hex accent color, or None for the default"
    )
    appearance: str = Field(default="system", description="light | dark | system")
    radius: str = Field(default="md", description="none | sm | md | lg | full")

    model_config = ConfigDict(populate_by_name=True)


class AgentOnboardingApiKey(BaseModel):
    """The API key an onboarding created"""

    key_id: str = Field(..., alias="keyId")
    name: Optional[str] = None
    key_prefix: Optional[str] = Field(default=None, alias="keyPrefix")
    type: Optional[str] = None
    key: Optional[str] = Field(
        default=None,
        description="The secret. Only on the first read after the api_key step completes",
    )

    model_config = ConfigDict(populate_by_name=True)


class AgentOnboardingError(BaseModel):
    """The step that stopped a failed onboarding, and why"""

    step: str
    code: str
    message: str


class AgentOnboarding(BaseModel):
    """Response from ``client.enterprise.agents.onboard()`` and ``.get()``"""

    id: str = Field(..., description="The onboarding's id, onb_ and 32 hex characters")
    external_id: str = Field(..., alias="externalId")
    status: str = Field(..., description="queued | running | completed | failed")
    workspace_id: Optional[str] = Field(default=None, alias="workspaceId")
    opt_in_page_url: Optional[str] = Field(default=None, alias="optInPageUrl")
    toll_free_number: Optional[str] = Field(default=None, alias="tollFreeNumber")
    verification_id: Optional[str] = Field(default=None, alias="verificationId")
    verification_status: Optional[str] = Field(default=None, alias="verificationStatus")
    invitation_id: Optional[str] = Field(default=None, alias="invitationId")
    invite_accept_url: Optional[str] = Field(default=None, alias="inviteAcceptUrl")
    api_key: Optional[AgentOnboardingApiKey] = Field(default=None, alias="apiKey")
    steps: List[AgentOnboardingStep] = Field(default_factory=list)
    error: Optional[AgentOnboardingError] = None
    created_at: str = Field(..., alias="createdAt")
    updated_at: str = Field(..., alias="updatedAt")
    completed_at: Optional[str] = Field(default=None, alias="completedAt")

    model_config = ConfigDict(populate_by_name=True)


class EmbedSession(BaseModel):
    """Response from ``client.embed.create_session()``. Hand ``token`` or a
    URL from ``urls`` to the browser, never your API key."""

    object: str = Field(default="embed_session")
    id: str = Field(..., description="The session's id, embs_...")
    token: str = Field(..., description="The signed token the components use")
    workspace_id: str = Field(..., alias="workspaceId")
    components: List[str] = Field(default_factory=list)
    allowed_origins: List[str] = Field(default_factory=list, alias="allowedOrigins")
    contact_phone: Optional[str] = Field(default=None, alias="contactPhone")
    read_only: bool = Field(default=False, alias="readOnly")
    theme: EmbedTheme = Field(default_factory=EmbedTheme)
    urls: Dict[str, str] = Field(
        default_factory=dict, description="A ready-to-frame page per component"
    )
    test_mode: bool = Field(default=False, alias="testMode")
    expires_at: str = Field(..., alias="expiresAt")
    created_at: str = Field(..., alias="createdAt")

    model_config = ConfigDict(populate_by_name=True)
