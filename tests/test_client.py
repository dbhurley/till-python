import inspect
import json
from typing import Any, Dict

import httpx
import pytest

from till import (
    AsyncTillClient,
    KeyListFilters,
    ScopedKeyCreate,
    TillClient,
    TillError,
)

KEY: Dict[str, Any] = {
    "id": "key_123",
    "tenantId": "tenant_123",
    "provider": "openai",
    "maxActivations": 10,
    "usedActivations": 2,
    "maxTokens": 1000,
    "usedTokens": 200,
    "maxSpendCents": 500,
    "usedSpendCents": 25,
    "status": "active",
    "ipWhitelist": ["192.0.2.0/24"],
    "createdAt": "2026-07-14T00:00:00.000Z",
    "lastUsedAt": None,
    "expiresAt": "2026-08-01T00:00:00.000Z",
    "metadata": {"name": "agent"},
    "remainingActivations": 8,
    "activationPercent": 20,
}


def response(request: httpx.Request, status: int = 200, **payload: Any) -> httpx.Response:
    return httpx.Response(
        status,
        json=payload,
        headers={"x-till-request-id": "req_test"},
        request=request,
    )


def api_handler(request: httpx.Request) -> httpx.Response:
    assert request.headers["authorization"] == "Bearer admin_test"
    path = request.url.path
    method = request.method

    if (method, path) == ("GET", "/admin/account"):
        return response(
            request,
            account={
                "scope": "tenant",
                "tenant": {
                    "id": "tenant_123",
                    "email": "owner@example.com",
                    "plan": "free",
                    "maxKeys": 3,
                    "maxActivationsPerMonth": 1000,
                    "activationsThisMonth": 2,
                    "status": "active",
                },
                "keysUsed": 1,
            },
            stats={"total": 1, "active": 1, "byProvider": {"openai": {"total": 1}}},
        )
    if (method, path) == ("POST", "/admin/keys"):
        body = json.loads(request.content)
        assert body["provider"] == "openai"
        assert body["expires_at"] == "2026-08-01T00:00:00Z"
        return response(request, status=201, key={**KEY, "scopedKey": "till_sk_secret"})
    if (method, path) == ("POST", "/admin/keys/bulk"):
        body = json.loads(request.content)
        return response(
            request,
            status=201,
            created=len(body["keys"]),
            failed=0,
            results=[{"index": 0, "key": {**KEY, "scopedKey": "till_sk_secret"}}],
        )
    if (method, path) == ("GET", "/admin/keys"):
        assert request.url.params["provider"] == "openai"
        assert request.url.params["never_used"] == "true"
        return response(request, keys=[KEY], total=7, limit=1, offset=2)
    if (method, path) == ("GET", "/admin/keys/stats"):
        return response(
            request,
            stats={
                "total": 1,
                "active": 1,
                "totalActivationsUsed": 2,
                "utilizationPercent": 20,
                "byProvider": {"openai": {"total": 1, "active": 1}},
            },
        )
    if (method, path) == ("POST", "/admin/keys/bulk-revoke"):
        return response(
            request,
            revoked=1,
            results=[{"id": "key_123", "status": "revoked"}],
        )
    if path == "/admin/keys/key_123/usage":
        return response(
            request,
            usage={
                "id": "key_123",
                "provider": "openai",
                "status": "active",
                "activations": {"used": 2, "max": 10, "remaining": 8, "percent": 20},
                "tokens": {"used": 200, "max": 1000, "remaining": 800, "percent": 20},
                "spend": {"usedCents": 25, "maxCents": 500, "remainingCents": 475, "percent": 5},
                "efficiency": {
                    "avg_tokens_per_activation": 100,
                    "avg_spend_cents_per_activation": 12.5,
                },
                "createdAt": KEY["createdAt"],
                "lastUsedAt": None,
                "expiresAt": KEY["expiresAt"],
            },
        )
    if path == "/admin/keys/key_123/rotate":
        return response(request, id="key_123", scopedKey="till_sk_rotated")
    if path in {"/admin/keys/key_123/clone", "/admin/keys/key_123/reactivate"}:
        return response(request, key={**KEY, "scopedKey": "till_sk_new"})
    if path == "/admin/keys/key_123":
        if method == "PATCH":
            body = json.loads(request.content)
            assert body["max_tokens"] is None
            if "expires_at" in body:
                assert body["expires_at"] is None
        return response(request, key=KEY)
    return response(
        request,
        status=404,
        error={"code": "not_found", "message": "No route"},
    )


def test_sync_client_covers_admin_resources() -> None:
    with TillClient("admin_test", transport=httpx.MockTransport(api_handler)) as client:
        account = client.account()
        assert account.tenant is not None
        assert account.tenant.email == "owner@example.com"
        assert account.stats is not None and account.stats.active == 1

        created = client.create_key(
            "openai",
            "sk-upstream",
            10,
            expires_at="2026-08-01T00:00:00Z",
        )
        assert created.scoped_key == "till_sk_secret"

        bulk = client.bulk_create_keys(
            [ScopedKeyCreate("openai", "sk-upstream", 10)]
        )
        assert bulk.created == 1 and bulk.results[0].key is not None

        filters = KeyListFilters(
            provider="openai", never_used=True, limit=1, offset=2
        )
        page = client.list_keys_page(filters)
        assert page.total == 7 and len(page.keys) == 1
        assert client.list_keys(filters)[0].remaining_activations == 8

        assert client.get_key("key_123").id == "key_123"
        assert client.update_key(
            "key_123", max_tokens=None, expires_at=None
        ).max_tokens == 1000
        assert client.clone_key("key_123", "sk-new").scoped_key == "till_sk_new"
        assert client.rotate_key("key_123", "sk-new").scoped_key == "till_sk_rotated"
        assert client.reactivate_key("key_123", max_activations=20).status == "active"
        assert client.get_key_usage("key_123").avg_tokens_per_activation == 100
        assert client.key_stats().total_activations_used == 2
        assert client.revoke_key("key_123").id == "key_123"
        assert client.bulk_revoke_keys(["key_123"]).revoked == 1


@pytest.mark.asyncio
async def test_async_client_resources() -> None:
    async with AsyncTillClient(
        "admin_test", transport=httpx.MockTransport(api_handler)
    ) as client:
        assert (await client.account()).scope == "tenant"
        assert (
            await client.create_key(
                "openai",
                "sk-upstream",
                10,
                expires_at="2026-08-01T00:00:00Z",
            )
        ).scoped_key == "till_sk_secret"
        page = await client.list_keys_page(
            KeyListFilters(provider="openai", never_used=True)
        )
        assert page.total == 7
        assert (await client.update_key("key_123", max_tokens=None)).id == "key_123"
        assert (await client.rotate_key("key_123", "sk-new")).id == "key_123"
        assert (await client.get_key_usage("key_123")).tokens is not None
        assert (await client.bulk_revoke_keys(["key_123"])).revoked == 1


def test_sync_and_async_public_methods_match() -> None:
    ignored = {"close"}
    sync = {
        name
        for name, member in inspect.getmembers(TillClient, inspect.isfunction)
        if not name.startswith("_") and name not in ignored
    }
    async_ = {
        name
        for name, member in inspect.getmembers(AsyncTillClient, inspect.isfunction)
        if not name.startswith("_") and name not in ignored
    }
    assert sync == async_


def test_structured_and_non_json_errors() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("structured"):
            return httpx.Response(
                429,
                json={"error": {"code": "rate_limited", "message": "Slow down"}},
                headers={"x-till-request-id": "req_429"},
                request=request,
            )
        return httpx.Response(502, text="Bad gateway", request=request)

    with TillClient("admin_test", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(TillError) as caught:
            client.get_key("structured")
        assert caught.value.code == "rate_limited"
        assert caught.value.request_id == "req_429"

        with pytest.raises(TillError) as caught_text:
            client.get_key("plain")
        assert caught_text.value.status_code == 502
        assert caught_text.value.message == "Bad gateway"


def test_success_must_be_json_object() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="ok", request=request)

    with TillClient("admin_test", transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(TillError, match="non-JSON") as caught:
            client.account()
        assert caught.value.code == "invalid_response"
