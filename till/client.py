"""Till Python SDK client."""

from __future__ import annotations

from typing import Any, Optional

import httpx

from till.models import AccountSummary, ScopedKey, ScopedKeyCreate


class TillError(Exception):
    """Error returned by the Till API."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class TillClient:
    """Client for the Till admin API.

    Usage::

        from till import TillClient

        client = TillClient(admin_key="till_admin_...")

        # Create a scoped key
        key = client.create_key(
            provider="openai",
            upstream_key="sk-...",
            max_activations=50,
        )
        print(key.scoped_key)  # till_sk_abc123.xyz...

        # List keys
        keys = client.list_keys()

        # Revoke a key
        client.revoke_key(key.id)

    Use the scoped key as a drop-in API key replacement::

        import openai

        # Point OpenAI client at Till proxy
        client = openai.OpenAI(
            api_key="till_sk_abc123.xyz...",
            base_url="https://api.till.ac/v1",
        )

        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": "Hello"}],
        )
    """

    DEFAULT_BASE_URL = "https://api.till.ac"

    def __init__(
        self,
        admin_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self._admin_key = admin_key
        self._base_url = base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=self._base_url,
            headers={
                "Authorization": f"Bearer {admin_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._http.close()

    def __enter__(self) -> TillClient:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    # -- Admin API --

    def account(self) -> AccountSummary:
        """Get account summary."""
        data = self._get("/admin/account")
        return AccountSummary.from_dict(data["account"])

    def create_key(
        self,
        provider: str,
        upstream_key: str,
        max_activations: int,
        *,
        name: Optional[str] = None,
        ip_whitelist: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        max_spend_cents: Optional[int] = None,
    ) -> ScopedKey:
        """Create a new scoped key.

        Args:
            provider: API provider ("openai", "anthropic", or "google").
            upstream_key: The real API key to proxy through.
            max_activations: Maximum number of requests before the key expires.
            name: Optional human-readable name.
            ip_whitelist: Optional list of allowed IPs/CIDRs.
            metadata: Optional key-value metadata.
            max_tokens: Optional max total tokens (input + output).
            max_spend_cents: Optional max spend in cents.

        Returns:
            ScopedKey with the ``scoped_key`` field set (shown once).
        """
        params = ScopedKeyCreate(
            provider=provider,
            upstream_key=upstream_key,
            max_activations=max_activations,
            name=name,
            ip_whitelist=ip_whitelist,
            metadata=metadata,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
        )
        data = self._post("/admin/keys", params.to_dict())
        return ScopedKey.from_dict(data["key"])

    def list_keys(self) -> list[ScopedKey]:
        """List all scoped keys for this tenant."""
        data = self._get("/admin/keys")
        return [ScopedKey.from_dict(k) for k in data.get("keys", [])]

    def get_key(self, key_id: str) -> ScopedKey:
        """Get a single scoped key by ID."""
        data = self._get(f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    def revoke_key(self, key_id: str) -> ScopedKey:
        """Revoke a scoped key."""
        data = self._delete(f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    # -- HTTP helpers --

    def _get(self, path: str) -> dict[str, Any]:
        resp = self._http.get(path)
        return self._handle(resp)

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        resp = self._http.post(path, json=body)
        return self._handle(resp)

    def _delete(self, path: str) -> dict[str, Any]:
        resp = self._http.delete(path)
        return self._handle(resp)

    @staticmethod
    def _handle(resp: httpx.Response) -> dict[str, Any]:
        data = resp.json()
        if resp.status_code >= 400:
            error = data.get("error", {})
            raise TillError(
                status_code=resp.status_code,
                code=error.get("code", "unknown"),
                message=error.get("message", f"HTTP {resp.status_code}"),
            )
        return data


class AsyncTillClient:
    """Async client for the Till admin API.

    Usage::

        import asyncio
        from till import AsyncTillClient

        async def main():
            async with AsyncTillClient(admin_key="till_admin_...") as client:
                key = await client.create_key(
                    provider="openai",
                    upstream_key="sk-...",
                    max_activations=50,
                )
                print(key.scoped_key)

        asyncio.run(main())
    """

    DEFAULT_BASE_URL = "https://api.till.ac"

    def __init__(
        self,
        admin_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
    ) -> None:
        self._admin_key = admin_key
        self._base_url = base_url.rstrip("/")
        self._http = httpx.AsyncClient(
            base_url=self._base_url,
            headers={
                "Authorization": f"Bearer {admin_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> AsyncTillClient:
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def account(self) -> AccountSummary:
        data = await self._get("/admin/account")
        return AccountSummary.from_dict(data["account"])

    async def create_key(
        self,
        provider: str,
        upstream_key: str,
        max_activations: int,
        *,
        name: Optional[str] = None,
        ip_whitelist: Optional[list[str]] = None,
        metadata: Optional[dict[str, Any]] = None,
        max_tokens: Optional[int] = None,
        max_spend_cents: Optional[int] = None,
    ) -> ScopedKey:
        params = ScopedKeyCreate(
            provider=provider,
            upstream_key=upstream_key,
            max_activations=max_activations,
            name=name,
            ip_whitelist=ip_whitelist,
            metadata=metadata,
            max_tokens=max_tokens,
            max_spend_cents=max_spend_cents,
        )
        data = await self._post("/admin/keys", params.to_dict())
        return ScopedKey.from_dict(data["key"])

    async def list_keys(self) -> list[ScopedKey]:
        data = await self._get("/admin/keys")
        return [ScopedKey.from_dict(k) for k in data.get("keys", [])]

    async def get_key(self, key_id: str) -> ScopedKey:
        data = await self._get(f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    async def revoke_key(self, key_id: str) -> ScopedKey:
        data = await self._delete(f"/admin/keys/{key_id}")
        return ScopedKey.from_dict(data["key"])

    async def _get(self, path: str) -> dict[str, Any]:
        resp = await self._http.get(path)
        return self._handle(resp)

    async def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        resp = await self._http.post(path, json=body)
        return self._handle(resp)

    async def _delete(self, path: str) -> dict[str, Any]:
        resp = await self._http.delete(path)
        return self._handle(resp)

    @staticmethod
    def _handle(resp: httpx.Response) -> dict[str, Any]:
        data = resp.json()
        if resp.status_code >= 400:
            error = data.get("error", {})
            raise TillError(
                status_code=resp.status_code,
                code=error.get("code", "unknown"),
                message=error.get("message", f"HTTP {resp.status_code}"),
            )
        return data
