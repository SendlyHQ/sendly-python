"""Sendly SDK Resources"""

from .calls import AsyncCallsResource, CallsResource
from .campaigns import AsyncCampaignsResource, CampaignsResource
from .contacts import AsyncContactsResource, ContactsResource
from .conversations import AsyncConversationsResource, ConversationsResource
from .drafts import AsyncDraftsResource, DraftsResource
from .embed import AsyncEmbedResource, EmbedResource
from .enterprise import AsyncEnterpriseResource, EnterpriseResource
from .labels import AsyncLabelsResource, LabelsResource
from .links import AsyncLinksResource, LinksResource
from .media import AsyncMediaResource, MediaResource
from .messages import AsyncMessagesResource, MessagesResource
from .numbers import AsyncNumbersResource, NumbersResource
from .rules import AsyncRulesResource, RulesResource
from .short_codes import AsyncShortCodesResource, ShortCodesResource
from .templates import AsyncTemplatesResource, TemplatesResource
from .tendlc import AsyncTenDlcResource, TenDlcResource
from .verify import AsyncVerifyResource, VerifyResource
from .voice import AsyncVoiceResource, VoiceResource
from .whatsapp import AsyncWhatsAppResource, WhatsAppResource

__all__ = [
    "CallsResource",
    "AsyncCallsResource",
    "VoiceResource",
    "AsyncVoiceResource",
    "CampaignsResource",
    "AsyncCampaignsResource",
    "ContactsResource",
    "AsyncContactsResource",
    "ConversationsResource",
    "AsyncConversationsResource",
    "DraftsResource",
    "AsyncDraftsResource",
    "EmbedResource",
    "AsyncEmbedResource",
    "EnterpriseResource",
    "AsyncEnterpriseResource",
    "LabelsResource",
    "AsyncLabelsResource",
    "LinksResource",
    "AsyncLinksResource",
    "MediaResource",
    "AsyncMediaResource",
    "MessagesResource",
    "AsyncMessagesResource",
    "NumbersResource",
    "AsyncNumbersResource",
    "VerifyResource",
    "AsyncVerifyResource",
    "TemplatesResource",
    "AsyncTemplatesResource",
    "RulesResource",
    "AsyncRulesResource",
    "ShortCodesResource",
    "AsyncShortCodesResource",
    "TenDlcResource",
    "AsyncTenDlcResource",
    "WhatsAppResource",
    "AsyncWhatsAppResource",
]
