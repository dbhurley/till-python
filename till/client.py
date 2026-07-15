"""Synchronous and asynchronous clients for the Till admin API."""

from __future__ import annotations

from typing import Any, Dict, List, Mapping, Optional, Sequence, Union

import httpx

from till.models import (
    AccountSummary,
    BulkCreateResult,
    BulkRevokeResult,
    KeyListFilters,
    KeyPage,
    KeyStats,
    KeyUsage,
    Provider,
    RotatedKey,
    ScopedKey,
    ScopedKeyCreate,
)

Timeout = Union[float, httpx.Timeout]
_UNSET: Any = object()


class TillError(Exception):
    """An error response returned by Till."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        request_id: Optional[str] = None,
        details: Any = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.request_id = request_id
        self.details = details
        super().__init__(message)


def _handle_response(response: httpx.Response) -> Dict[str, Any]:
    request_id = response.headers.get("x-till-request-id")
    try:
        payload = response.json()
    except ValueError:
        payload = None

    if response.is_error:
        error: Mapping[str, Any] = {}
        if isinstance(payload, Mapping):
            candidate = payload.get("error")
            if isinstance(candidate, Mapping):
                error = candidate
        message = error.get("message")
        if not isinstance(message, str) or not message:
            text = response.text.strip()
            message = text if text else f"HTTP {response.status_code}"
        code = error.get("code")
        raise TillError(
            status_code=response.status_code,
            code=code if isinstance(code, str) else "unknown",
            message=message,
            request_id=request_id,
            details=error.get("details", payload),
        )

    if not isinstance(payload, dict):
        raise TillError(
            status_code=response.status_code,
            code="invalid_response",
            message="Till returned a non-JSON response.",
            request_id=request_id,
            details=response.text,
        )
    return payload


def _create_params(
    provider: Provider,
    upstream_key: str,
    max_activations: int,
    *,
    name: Optional[str] = None,
    ip_whitelist: Optional[List[str]] = None,
    metadata: Optional[Dict[str, Any]] = None,
    max_tokens: Optional[int] = None,
    max_spend_cents: Optional[int] = None,
    expires_at: Optional[str] = None,
    tenant_id: Optional[str] = None,
) -> ScopedKeyCreate:
    return ScopedKeyCreate(
        provider=provider,
        upstream_key=upstream_key,
        max_activations=max_activations,
        name=name,
        ip_whitelist=ip_whitelist,
        metadata=metadata,
        max_tokens=max_tokens,
        max_spend_cents=max_spend_cents,
        expires_at=expires_at,
        tenant_id=tenant_id,
    )


def _update_body(
    *,
    name: Any = _UNSET,
    ip_whitelist: Any = _UNSET,
    metadata: Any = _UNSET,
    max_activations: Any = _UNSET,
    max_tokens: Any = _UNSET,
    max_spend_cents: Any = _UNSET,
    expires_at: Any = _UNSET,
) -> Dict[str, Any]:
    values = {
        "name": name,
        "ip_whitelist": ip_whitelist,
        "metadata": metadata,
        "max_activations": max_activations,
        "max_tokens": max_tokens,
        "max_spend_cents": max_spend_cents,
        "expires_at": expires_at,
    }
    return {key: value for key, value in values.items() if value is not _UNSET}


class TillClient:
    """Synchronous client for the Till admin API.

    Keep the admin key server-side: it can create and manage every scoped key in
    the account. Use this class as a context manager or call :meth:`close`.
    """

    DEFAULT_BASE_URL = "https://api.till.ac"

    def __init__(
        self,
        admin_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Timeout = 30.0,
        *,
        transport: Optional[httpx.BaseTransport] = None,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {admin_key}",
                "Accept": "application/json",
                "User-Agent": "till-python/0.2.0",
            },
            timeout=timeout,
            transport=transport,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "TillClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def account(self) -> AccountSummary:
        data = self._request("GET", "/admin/account")
        return AccountSummary.from_dict(data["account"], data.get("stats"))

    def create_key(
        self,
        provider: Provider,
        upstream_key: str,
        max_activations: int,
        *,
        name: Optional[str] = None,
        ip_whitelist: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        max_spend_cents: Optional[int] = None,
        expires_at: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> ScopedKey:
        params = _create_params(
            provider,
            upstream_key,
            max_activations,
            name=name,
            ip_whitelist=ip_whitelist,
            metadata=metadata,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
            tenant_id=tenant_id,
        )
        data = self._request("POST", "/admin/keys", json=params.to_dict())
        return ScopedKey.from_dict(data["key"])

    def bulk_create_keys(
        self, keys: Sequence[ScopedKeyCreate]
    ) -> BulkCreateResult:
        data = self._request(
            "POST", "/admin/keys/bulk", json={"keys": [key.to_dict() for key in keys]}
        )
        return BulkCreateResult.from_dict(data)

    def list_keys(self, filters: Optional[KeyListFilters] = None) -> List[ScopedKey]:
        """List one page of keys.

        This keeps the pre-0.2 list return type. Use :meth:`list_keys_page` when
        total, limit, and offset metadata are needed.
        """
        return self.list_keys_page(filters).keys

    def list_keys_page(self, filters: Optional[KeyListFilters] = None) -> KeyPage:
        data = self._request(
            "GET",
            "/admin/keys",
            params=filters.to_params() if filters else None,
        )
        return KeyPage.from_dict(data)

    def get_key(self, key_id: str) -> ScopedKey:
        data = self._request("GET", f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    def update_key(
        self,
        key_id: str,
        *,
        name: Any = _UNSET,
        ip_whitelist: Any = _UNSET,
        metadata: Any = _UNSET,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
    ) -> ScopedKey:
        """Update a key. Pass ``None`` to clear a nullable limit or expiry."""
        body = _update_body(
            name=name,
            ip_whitelist=ip_whitelist,
            metadata=metadata,
            max_activations=max_activations,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
        )
        data = self._request("PATCH", f"/admin/keys/{key_id}", json=body)
        return ScopedKey.from_dict(data["key"])

    def clone_key(
        self,
        key_id: str,
        upstream_key: str,
        *,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
        metadata: Any = _UNSET,
    ) -> ScopedKey:
        body = _update_body(
            max_activations=max_activations,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
            metadata=metadata,
        )
        body["upstream_key"] = upstream_key
        data = self._request("POST", f"/admin/keys/{key_id}/clone", json=body)
        return ScopedKey.from_dict(data["key"])

    def rotate_key(self, key_id: str, upstream_key: str) -> RotatedKey:
        data = self._request(
            "POST",
            f"/admin/keys/{key_id}/rotate",
            json={"upstream_key": upstream_key},
        )
        return RotatedKey(id=str(data["id"]), scoped_key=str(data["scopedKey"]))

    def reactivate_key(
        self,
        key_id: str,
        *,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
    ) -> ScopedKey:
        body = _update_body(
            max_activations=max_activations,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
        )
        data = self._request("POST", f"/admin/keys/{key_id}/reactivate", json=body)
        return ScopedKey.from_dict(data["key"])

    def get_key_usage(self, key_id: str) -> KeyUsage:
        data = self._request("GET", f"/admin/keys/{key_id}/usage")
        return KeyUsage.from_dict(data["usage"])

    def key_stats(self, tenant_id: Optional[str] = None) -> KeyStats:
        params = {"tenant_id": tenant_id} if tenant_id is not None else None
        data = self._request("GET", "/admin/keys/stats", params=params)
        return KeyStats.from_dict(data["stats"])

    def revoke_key(self, key_id: str) -> ScopedKey:
        data = self._request("DELETE", f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    def bulk_revoke_keys(self, key_ids: Sequence[str]) -> BulkRevokeResult:
        data = self._request("POST", "/admin/keys/bulk-revoke", json={"ids": list(key_ids)})
        return BulkRevokeResult.from_dict(data)

    def _request(self, method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
        return _handle_response(self._http.request(method, path, **kwargs))


class AsyncTillClient:
    """Asynchronous client with the same resource methods as :class:`TillClient`."""

    DEFAULT_BASE_URL = "https://api.till.ac"

    def __init__(
        self,
        admin_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Timeout = 30.0,
        *,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url.rstrip("/"),
            headers={
                "Authorization": f"Bearer {admin_key}",
                "Accept": "application/json",
                "User-Agent": "till-python/0.2.0",
            },
            timeout=timeout,
            transport=transport,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "AsyncTillClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def account(self) -> AccountSummary:
        data = await self._request("GET", "/admin/account")
        return AccountSummary.from_dict(data["account"], data.get("stats"))

    async def create_key(
        self,
        provider: Provider,
        upstream_key: str,
        max_activations: int,
        *,
        name: Optional[str] = None,
        ip_whitelist: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        max_spend_cents: Optional[int] = None,
        expires_at: Optional[str] = None,
        tenant_id: Optional[str] = None,
    ) -> ScopedKey:
        params = _create_params(
            provider,
            upstream_key,
            max_activations,
            name=name,
            ip_whitelist=ip_whitelist,
            metadata=metadata,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
            tenant_id=tenant_id,
        )
        data = await self._request("POST", "/admin/keys", json=params.to_dict())
        return ScopedKey.from_dict(data["key"])

    async def bulk_create_keys(
        self, keys: Sequence[ScopedKeyCreate]
    ) -> BulkCreateResult:
        data = await self._request(
            "POST", "/admin/keys/bulk", json={"keys": [key.to_dict() for key in keys]}
        )
        return BulkCreateResult.from_dict(data)

    async def list_keys(self, filters: Optional[KeyListFilters] = None) -> List[ScopedKey]:
        return (await self.list_keys_page(filters)).keys

    async def list_keys_page(self, filters: Optional[KeyListFilters] = None) -> KeyPage:
        data = await self._request(
            "GET",
            "/admin/keys",
            params=filters.to_params() if filters else None,
        )
        return KeyPage.from_dict(data)

    async def get_key(self, key_id: str) -> ScopedKey:
        data = await self._request("GET", f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    async def update_key(
        self,
        key_id: str,
        *,
        name: Any = _UNSET,
        ip_whitelist: Any = _UNSET,
        metadata: Any = _UNSET,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
    ) -> ScopedKey:
        data = await self._request(
            "PATCH",
            f"/admin/keys/{key_id}",
            json=_update_body(
                name=name,
                ip_whitelist=ip_whitelist,
                metadata=metadata,
                max_activations=max_activations,
                max_tokens=max_tokens,
                max_spend_cents=max_spend_cents,
                expires_at=expires_at,
            ),
        )
        return ScopedKey.from_dict(data["key"])

    async def clone_key(
        self,
        key_id: str,
        upstream_key: str,
        *,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
        metadata: Any = _UNSET,
    ) -> ScopedKey:
        body = _update_body(
            max_activations=max_activations,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
            expires_at=expires_at,
            metadata=metadata,
        )
        body["upstream_key"] = upstream_key
        data = await self._request("POST", f"/admin/keys/{key_id}/clone", json=body)
        return ScopedKey.from_dict(data["key"])

    async def rotate_key(self, key_id: str, upstream_key: str) -> RotatedKey:
        data = await self._request(
            "POST",
            f"/admin/keys/{key_id}/rotate",
            json={"upstream_key": upstream_key},
        )
        return RotatedKey(id=str(data["id"]), scoped_key=str(data["scopedKey"]))

    async def reactivate_key(
        self,
        key_id: str,
        *,
        max_activations: Any = _UNSET,
        max_tokens: Any = _UNSET,
        max_spend_cents: Any = _UNSET,
        expires_at: Any = _UNSET,
    ) -> ScopedKey:
        data = await self._request(
            "POST",
            f"/admin/keys/{key_id}/reactivate",
            json=_update_body(
                max_activations=max_activations,
                max_tokens=max_tokens,
                max_spend_cents=max_spend_cents,
                expires_at=expires_at,
            ),
        )
        return ScopedKey.from_dict(data["key"])

    async def get_key_usage(self, key_id: str) -> KeyUsage:
        data = await self._request("GET", f"/admin/keys/{key_id}/usage")
        return KeyUsage.from_dict(data["usage"])

    async def key_stats(self, tenant_id: Optional[str] = None) -> KeyStats:
        params = {"tenant_id": tenant_id} if tenant_id is not None else None
        data = await self._request("GET", "/admin/keys/stats", params=params)
        return KeyStats.from_dict(data["stats"])

    async def revoke_key(self, key_id: str) -> ScopedKey:
        data = await self._request("DELETE", f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    async def bulk_revoke_keys(self, key_ids: Sequence[str]) -> BulkRevokeResult:
        data = await self._request(
            "POST", "/admin/keys/bulk-revoke", json={"ids": list(key_ids)}
        )
        return BulkRevokeResult.from_dict(data)

    async def _request(self, method: str, path: str, **kwargs: Any) -> Dict[str, Any]:
        return _handle_response(await self._http.request(method, path, **kwargs))
