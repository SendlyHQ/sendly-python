"""
Contacts Resource - Contact & List Management
"""

from typing import Any, Dict, List, Optional

from ..types import (
    BulkMarkValidResponse,
    Contact,
    ContactList,
    ContactListResponse,
    ContactListsResponse,
    ImportContactItem,
    ImportContactsResponse,
    UpdatedContact,
)
from ..utils.http import AsyncHttpClient, HttpClient
from urllib.parse import quote


def _pick(data: Dict[str, Any], snake: str, camel: str) -> Any:
    if data.get(snake) is not None:
        return data[snake]
    return data.get(camel)


def _updated_contact(data: Dict[str, Any]) -> UpdatedContact:
    return UpdatedContact(
        id=data["id"],
        phone_number=_pick(data, "phone_number", "phoneNumber"),
        name=data.get("name"),
        email=data.get("email"),
        metadata=data.get("metadata"),
        line_type=_pick(data, "line_type", "lineType"),
        carrier_name=_pick(data, "carrier_name", "carrierName"),
        line_type_checked_at=_pick(data, "line_type_checked_at", "lineTypeCheckedAt"),
        invalid_reason=_pick(data, "invalid_reason", "invalidReason"),
        invalidated_at=_pick(data, "invalidated_at", "invalidatedAt"),
        user_marked_valid_at=_pick(data, "user_marked_valid_at", "userMarkedValidAt"),
        updated_at=_pick(data, "updated_at", "updatedAt"),
        **_consent(data),
    )


def _consent(data: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "opted_in_at": _pick(data, "opted_in_at", "optedInAt"),
        "opted_in_method": _pick(data, "opted_in_method", "optedInMethod"),
        "opted_in_source": _pick(data, "opted_in_source", "optedInSource"),
    }


def _consent_body(
    opted_in_at: Optional[str],
    opted_in_method: Optional[str],
    opted_in_source: Optional[str],
) -> Dict[str, Any]:
    body: Dict[str, Any] = {}
    if opted_in_at is not None:
        body["opted_in_at"] = opted_in_at
    if opted_in_method is not None:
        body["opted_in_method"] = opted_in_method
    if opted_in_source is not None:
        body["opted_in_source"] = opted_in_source
    return body


class ContactListsResource:
    """Contact Lists sub-resource (sync)"""

    def __init__(self, http: HttpClient):
        self._http = http

    def list(self) -> ContactListsResponse:
        """List all contact lists"""
        data = self._http.request("GET", "/contact-lists")
        return ContactListsResponse(lists=[self._transform_list(lst) for lst in data["lists"]])

    def get(
        self,
        list_id: str,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> ContactList:
        """Get a contact list by ID with optional member pagination"""
        params: Dict[str, Any] = {}
        if limit:
            params["limit"] = limit
        if offset:
            params["offset"] = offset

        data = self._http.request(
            "GET", f"/contact-lists/{quote(list_id, safe='')}", params=params if params else None
        )
        return self._transform_list(data)

    def create(self, name: str, description: Optional[str] = None) -> ContactList:
        """Create a new contact list"""
        body: Dict[str, Any] = {"name": name}
        if description:
            body["description"] = description

        data = self._http.request("POST", "/contact-lists", body=body)
        return self._transform_list(data)

    def update(
        self,
        list_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> ContactList:
        """Update a contact list"""
        body: Dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if description is not None:
            body["description"] = description

        data = self._http.request("PATCH", f"/contact-lists/{quote(list_id, safe='')}", body=body)
        return self._transform_list(data)

    def delete(self, list_id: str) -> None:
        """Delete a contact list (does not delete the contacts)"""
        self._http.request("DELETE", f"/contact-lists/{quote(list_id, safe='')}")

    def add_contacts(self, list_id: str, contact_ids: List[str]) -> Dict[str, int]:
        """Add contacts to a list

        Returns:
            Dict with 'added_count' key
        """
        data = self._http.request(
            "POST",
            f"/contact-lists/{quote(list_id, safe='')}/contacts",
            body={"contact_ids": contact_ids},
        )
        return {"added_count": data["added_count"]}

    def remove_contact(self, list_id: str, contact_id: str) -> None:
        """Remove a contact from a list"""
        self._http.request("DELETE", f"/contact-lists/{quote(list_id, safe='')}/contacts/{quote(contact_id, safe='')}")

    def _transform_list(self, data: Dict[str, Any]) -> ContactList:
        contacts = None
        if "contacts" in data and data["contacts"]:
            contacts = [
                {
                    "id": c["id"],
                    "phone_number": c["phone_number"],
                    "name": c.get("name"),
                    "email": c.get("email"),
                }
                for c in data["contacts"]
            ]

        return ContactList(
            id=data["id"],
            name=data["name"],
            description=data.get("description"),
            contact_count=data.get("contact_count", 0),
            created_at=data["created_at"],
            updated_at=data.get("updated_at"),
            contacts=contacts,
            contacts_total=data.get("contacts_total"),
        )


class ContactsResource:
    """Contacts API resource (sync)

    Example:
        >>> contact = client.contacts.create(
        ...     phone_number='+15551234567',
        ...     name='John Doe'
        ... )
        >>> lst = client.contacts.lists.create(name='Newsletter')
        >>> client.contacts.lists.add_contacts(lst.id, [contact.id])
    """

    def __init__(self, http: HttpClient):
        self._http = http
        self.lists = ContactListsResource(http)

    def list(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        search: Optional[str] = None,
        list_id: Optional[str] = None,
    ) -> ContactListResponse:
        """List contacts with optional filtering

        Args:
            limit: Max contacts to return (default 50, max 100)
            offset: Pagination offset
            search: Search query (name, phone, email)
            list_id: Filter by contact list ID
        """
        params: Dict[str, Any] = {}
        if limit:
            params["limit"] = limit
        if offset:
            params["offset"] = offset
        if search:
            params["search"] = search
        if list_id:
            params["list_id"] = list_id

        data = self._http.request("GET", "/contacts", params=params if params else None)
        return ContactListResponse(
            contacts=[self._transform_contact(c) for c in data["contacts"]],
            total=data["total"],
            limit=data["limit"],
            offset=data["offset"],
        )

    def get(self, contact_id: str) -> Contact:
        """Get a contact by ID"""
        data = self._http.request("GET", f"/contacts/{quote(contact_id, safe='')}")
        return self._transform_contact(data)

    def create(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        opted_in_at: Optional[str] = None,
        opted_in_method: Optional[str] = None,
        opted_in_source: Optional[str] = None,
    ) -> Contact:
        """Create a new contact

        Args:
            phone_number: E.164 format (e.g., +15551234567)
            name: Contact name
            email: Contact email
            metadata: Custom key-value data
            opted_in_at: When the contact gave consent, ISO 8601, not in the future
            opted_in_method: hosted_form, csv_import, api, paper, verbal or web_form
            opted_in_source: Where consent was given (form URL, lead vendor), up to 255 characters
        """
        body: Dict[str, Any] = {"phone_number": phone_number}
        if name:
            body["name"] = name
        if email:
            body["email"] = email
        if metadata:
            body["metadata"] = metadata
        body.update(_consent_body(opted_in_at, opted_in_method, opted_in_source))

        data = self._http.request("POST", "/contacts", body=body)
        return self._transform_contact(data)

    def update(
        self,
        contact_id: str,
        *,
        name: Optional[str] = None,
        email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        opted_in_at: Optional[str] = None,
        opted_in_method: Optional[str] = None,
        opted_in_source: Optional[str] = None,
    ) -> UpdatedContact:
        """Update a contact

        Returns:
            The contact as saved. The response does not report whether the
            contact has opted out, its lists or when it was created; read
            those with :meth:`get`
        """
        body: Dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if email is not None:
            body["email"] = email
        if metadata is not None:
            body["metadata"] = metadata
        body.update(_consent_body(opted_in_at, opted_in_method, opted_in_source))

        data = self._http.request("PATCH", f"/contacts/{quote(contact_id, safe='')}", body=body)
        return _updated_contact(data)

    def delete(self, contact_id: str) -> None:
        """Delete a contact"""
        self._http.request("DELETE", f"/contacts/{quote(contact_id, safe='')}")

    def mark_valid(self, contact_id: str) -> Contact:
        """Clear the invalid flag on a contact so future campaigns include it again.

        Contacts get auto-flagged as invalid when a send fails with a terminal
        bad-number error (landline, invalid number) or when a carrier lookup
        reports they can't receive SMS. Use this when you disagree with the
        auto-flag — e.g. the recipient ported from a landline to mobile.
        """
        data = self._http.request("POST", f"/contacts/{quote(contact_id, safe='')}/mark-valid")
        return self._transform_contact(data)

    def bulk_mark_valid(
        self,
        *,
        ids: Optional[List[str]] = None,
        list_id: Optional[str] = None,
    ) -> BulkMarkValidResponse:
        """Clear the invalid flag on many contacts at once.

        Pass either an explicit id list (up to 10,000 per call) OR a list_id,
        not both. Foreign ids silently no-op via the per-organization filter.

        Args:
            ids: Explicit contact ids to clear.
            list_id: Clear every flagged member of this list.
        """
        if not ids and not list_id:
            raise ValueError("bulk_mark_valid requires either 'ids' or 'list_id'")
        if ids and list_id:
            raise ValueError("bulk_mark_valid accepts 'ids' OR 'list_id', not both")
        body: Dict[str, Any] = {"ids": ids} if ids else {"listId": list_id}
        data = self._http.request("POST", "/contacts/bulk-mark-valid", body=body)
        return BulkMarkValidResponse(cleared=data.get("cleared", 0))

    def check_numbers(
        self,
        *,
        list_id: Optional[str] = None,
        force: bool = False,
    ) -> Dict[str, Any]:
        """Trigger a background carrier lookup across your contacts.

        Landlines and other non-SMS-capable numbers are auto-excluded from
        future campaigns. The lookup runs asynchronously (1–5 minutes).
        Results populate the line_type, carrier_name, and invalid_reason
        fields on affected contacts.

        Idempotent: re-triggering while a lookup is already running for the
        same scope is a no-op. Response carries ``already_running`` / ``alreadyRunning``
        when the call was collapsed against an in-flight lookup.

        Args:
            list_id: Scope to a single list (optional).
            force: Re-check contacts even if previously looked up.
        """
        return self._http.request(
            "POST",
            "/contacts/lookup",
            body={"listId": list_id, "force": force},
        )

    def import_contacts(
        self,
        contacts: List[ImportContactItem],
        *,
        list_id: Optional[str] = None,
        opted_in_at: Optional[str] = None,
    ) -> ImportContactsResponse:
        """Bulk import contacts

        Args:
            contacts: List of ImportContactItem objects
            list_id: Optional list ID to add imported contacts to
            opted_in_at: Batch consent date (ISO 8601)
        """
        body: Dict[str, Any] = {
            "contacts": [c.model_dump(exclude_none=True) for c in contacts],
        }
        if list_id:
            body["listId"] = list_id
        if opted_in_at:
            body["optedInAt"] = opted_in_at

        data = self._http.request("POST", "/contacts/import", body=body)
        return ImportContactsResponse(
            imported=data["imported"],
            skipped_duplicates=data["skippedDuplicates"],
            errors=data.get("errors", []),
            total_errors=data.get("totalErrors", 0),
        )

    def _transform_contact(self, data: Dict[str, Any]) -> Contact:
        lists = None
        if "lists" in data and data["lists"]:
            lists = [{"id": lst["id"], "name": lst["name"]} for lst in data["lists"]]

        # Defensive: accept either snake_case or camelCase from the server.
        def pick(snake: str, camel: str, default: Any = None) -> Any:
            if snake in data and data[snake] is not None:
                return data[snake]
            if camel in data and data[camel] is not None:
                return data[camel]
            return default

        return Contact(
            id=data["id"],
            phone_number=pick("phone_number", "phoneNumber"),
            name=data.get("name"),
            email=data.get("email"),
            metadata=data.get("metadata"),
            opted_out=pick("opted_out", "optedOut", False),
            opted_out_at=pick("opted_out_at", "optedOutAt"),
            **_consent(data),
            line_type=pick("line_type", "lineType"),
            carrier_name=pick("carrier_name", "carrierName"),
            line_type_checked_at=pick("line_type_checked_at", "lineTypeCheckedAt"),
            invalid_reason=pick("invalid_reason", "invalidReason"),
            invalidated_at=pick("invalidated_at", "invalidatedAt"),
            user_marked_valid_at=pick("user_marked_valid_at", "userMarkedValidAt"),
            created_at=pick("created_at", "createdAt"),
            updated_at=pick("updated_at", "updatedAt"),
            lists=lists,
        )


class AsyncContactListsResource:
    """Contact Lists sub-resource (async)"""

    def __init__(self, http: AsyncHttpClient):
        self._http = http

    async def list(self) -> ContactListsResponse:
        """List all contact lists"""
        data = await self._http.request("GET", "/contact-lists")
        return ContactListsResponse(lists=[self._transform_list(lst) for lst in data["lists"]])

    async def get(
        self,
        list_id: str,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
    ) -> ContactList:
        """Get a contact list by ID with optional member pagination"""
        params: Dict[str, Any] = {}
        if limit:
            params["limit"] = limit
        if offset:
            params["offset"] = offset

        data = await self._http.request(
            "GET", f"/contact-lists/{quote(list_id, safe='')}", params=params if params else None
        )
        return self._transform_list(data)

    async def create(self, name: str, description: Optional[str] = None) -> ContactList:
        """Create a new contact list"""
        body: Dict[str, Any] = {"name": name}
        if description:
            body["description"] = description

        data = await self._http.request("POST", "/contact-lists", body=body)
        return self._transform_list(data)

    async def update(
        self,
        list_id: str,
        *,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> ContactList:
        """Update a contact list"""
        body: Dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if description is not None:
            body["description"] = description

        data = await self._http.request("PATCH", f"/contact-lists/{quote(list_id, safe='')}", body=body)
        return self._transform_list(data)

    async def delete(self, list_id: str) -> None:
        """Delete a contact list (does not delete the contacts)"""
        await self._http.request("DELETE", f"/contact-lists/{quote(list_id, safe='')}")

    async def add_contacts(self, list_id: str, contact_ids: List[str]) -> Dict[str, int]:
        """Add contacts to a list"""
        data = await self._http.request(
            "POST",
            f"/contact-lists/{quote(list_id, safe='')}/contacts",
            body={"contact_ids": contact_ids},
        )
        return {"added_count": data["added_count"]}

    async def remove_contact(self, list_id: str, contact_id: str) -> None:
        """Remove a contact from a list"""
        await self._http.request("DELETE", f"/contact-lists/{quote(list_id, safe='')}/contacts/{quote(contact_id, safe='')}")

    def _transform_list(self, data: Dict[str, Any]) -> ContactList:
        contacts = None
        if "contacts" in data and data["contacts"]:
            contacts = [
                {
                    "id": c["id"],
                    "phone_number": c["phone_number"],
                    "name": c.get("name"),
                    "email": c.get("email"),
                }
                for c in data["contacts"]
            ]

        return ContactList(
            id=data["id"],
            name=data["name"],
            description=data.get("description"),
            contact_count=data.get("contact_count", 0),
            created_at=data["created_at"],
            updated_at=data.get("updated_at"),
            contacts=contacts,
            contacts_total=data.get("contacts_total"),
        )


class AsyncContactsResource:
    """Contacts API resource (async)"""

    def __init__(self, http: AsyncHttpClient):
        self._http = http
        self.lists = AsyncContactListsResource(http)

    async def list(
        self,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        search: Optional[str] = None,
        list_id: Optional[str] = None,
    ) -> ContactListResponse:
        """List contacts with optional filtering"""
        params: Dict[str, Any] = {}
        if limit:
            params["limit"] = limit
        if offset:
            params["offset"] = offset
        if search:
            params["search"] = search
        if list_id:
            params["list_id"] = list_id

        data = await self._http.request("GET", "/contacts", params=params if params else None)
        return ContactListResponse(
            contacts=[self._transform_contact(c) for c in data["contacts"]],
            total=data["total"],
            limit=data["limit"],
            offset=data["offset"],
        )

    async def get(self, contact_id: str) -> Contact:
        """Get a contact by ID"""
        data = await self._http.request("GET", f"/contacts/{quote(contact_id, safe='')}")
        return self._transform_contact(data)

    async def create(
        self,
        phone_number: str,
        name: Optional[str] = None,
        email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        opted_in_at: Optional[str] = None,
        opted_in_method: Optional[str] = None,
        opted_in_source: Optional[str] = None,
    ) -> Contact:
        """Create a new contact"""
        body: Dict[str, Any] = {"phone_number": phone_number}
        if name:
            body["name"] = name
        if email:
            body["email"] = email
        if metadata:
            body["metadata"] = metadata
        body.update(_consent_body(opted_in_at, opted_in_method, opted_in_source))

        data = await self._http.request("POST", "/contacts", body=body)
        return self._transform_contact(data)

    async def update(
        self,
        contact_id: str,
        *,
        name: Optional[str] = None,
        email: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        opted_in_at: Optional[str] = None,
        opted_in_method: Optional[str] = None,
        opted_in_source: Optional[str] = None,
    ) -> UpdatedContact:
        """Update a contact

        Returns:
            The contact as saved, without its opt-out status, lists or
            creation time; see :meth:`ContactsResource.update`
        """
        body: Dict[str, Any] = {}
        if name is not None:
            body["name"] = name
        if email is not None:
            body["email"] = email
        if metadata is not None:
            body["metadata"] = metadata
        body.update(_consent_body(opted_in_at, opted_in_method, opted_in_source))

        data = await self._http.request("PATCH", f"/contacts/{quote(contact_id, safe='')}", body=body)
        return _updated_contact(data)

    async def delete(self, contact_id: str) -> None:
        """Delete a contact"""
        await self._http.request("DELETE", f"/contacts/{quote(contact_id, safe='')}")

    async def mark_valid(self, contact_id: str) -> Contact:
        """Clear the invalid flag on a contact (async)."""
        data = await self._http.request("POST", f"/contacts/{quote(contact_id, safe='')}/mark-valid")
        return self._transform_contact(data)

    async def bulk_mark_valid(
        self,
        *,
        ids: Optional[List[str]] = None,
        list_id: Optional[str] = None,
    ) -> BulkMarkValidResponse:
        """Clear the invalid flag on many contacts at once (async).

        Pass either an explicit id list (up to 10,000 per call) OR a list_id,
        not both. Foreign ids silently no-op via the per-organization filter.
        """
        if not ids and not list_id:
            raise ValueError("bulk_mark_valid requires either 'ids' or 'list_id'")
        if ids and list_id:
            raise ValueError("bulk_mark_valid accepts 'ids' OR 'list_id', not both")
        body: Dict[str, Any] = {"ids": ids} if ids else {"listId": list_id}
        data = await self._http.request(
            "POST", "/contacts/bulk-mark-valid", body=body
        )
        return BulkMarkValidResponse(cleared=data.get("cleared", 0))

    async def check_numbers(
        self,
        *,
        list_id: Optional[str] = None,
        force: bool = False,
    ) -> Dict[str, Any]:
        """Trigger a background carrier lookup (async).

        Idempotent: re-triggers during an in-flight lookup collapse to a
        ``{"alreadyRunning": true}`` response.
        """
        return await self._http.request(
            "POST",
            "/contacts/lookup",
            body={"listId": list_id, "force": force},
        )

    async def import_contacts(
        self,
        contacts: List[ImportContactItem],
        *,
        list_id: Optional[str] = None,
        opted_in_at: Optional[str] = None,
    ) -> ImportContactsResponse:
        """Bulk import contacts

        Args:
            contacts: List of ImportContactItem objects
            list_id: Optional list ID to add imported contacts to
            opted_in_at: Batch consent date (ISO 8601)
        """
        body: Dict[str, Any] = {
            "contacts": [c.model_dump(exclude_none=True) for c in contacts],
        }
        if list_id:
            body["listId"] = list_id
        if opted_in_at:
            body["optedInAt"] = opted_in_at

        data = await self._http.request("POST", "/contacts/import", body=body)
        return ImportContactsResponse(
            imported=data["imported"],
            skipped_duplicates=data["skippedDuplicates"],
            errors=data.get("errors", []),
            total_errors=data.get("totalErrors", 0),
        )

    def _transform_contact(self, data: Dict[str, Any]) -> Contact:
        lists = None
        if "lists" in data and data["lists"]:
            lists = [{"id": lst["id"], "name": lst["name"]} for lst in data["lists"]]

        # Defensive: accept either snake_case or camelCase from the server.
        def pick(snake: str, camel: str, default: Any = None) -> Any:
            if snake in data and data[snake] is not None:
                return data[snake]
            if camel in data and data[camel] is not None:
                return data[camel]
            return default

        return Contact(
            id=data["id"],
            phone_number=pick("phone_number", "phoneNumber"),
            name=data.get("name"),
            email=data.get("email"),
            metadata=data.get("metadata"),
            opted_out=pick("opted_out", "optedOut", False),
            opted_out_at=pick("opted_out_at", "optedOutAt"),
            **_consent(data),
            line_type=pick("line_type", "lineType"),
            carrier_name=pick("carrier_name", "carrierName"),
            line_type_checked_at=pick("line_type_checked_at", "lineTypeCheckedAt"),
            invalid_reason=pick("invalid_reason", "invalidReason"),
            invalidated_at=pick("invalidated_at", "invalidatedAt"),
            user_marked_valid_at=pick("user_marked_valid_at", "userMarkedValidAt"),
            created_at=pick("created_at", "createdAt"),
            updated_at=pick("updated_at", "updatedAt"),
            lists=lists,
        )
