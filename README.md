# till-ac

Typed Python SDK for [Till](https://till.ac), a hosted service for issuing
activation-limited API keys without storing upstream provider credentials in
the Till database.

> **Beta:** Till and this SDK are under active development. Test your limits
> and recovery path before using scoped keys in critical production systems.

## Install

```bash
pip install till-ac
```

Python 3.9 through 3.13 are supported. To install the optional OpenAI helper:

```bash
pip install "till-ac[openai]"
```

## Create and manage a key

```python
from till import TillClient

with TillClient(admin_key="till_admin_...") as till:
    key = till.create_key(
        provider="openai",
        upstream_key="sk-proj-...",
        max_activations=50,
        name="research-agent",
        expires_at="2026-08-01T00:00:00Z",
    )

    # The complete scoped key is returned only when it is issued or rotated.
    print(key.scoped_key)
```

Keep the admin key in a secret manager and use it only from a trusted backend.
It can create, change, rotate, and revoke scoped keys for the account. Never
put an admin key in browser code, a mobile application, logs, or source control.

## Use a scoped key

Till exposes an OpenAI-compatible base URL:

```python
from openai import OpenAI

client = OpenAI(
    api_key="till_sk_...",
    base_url="https://api.till.ac/v1",
)

response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello"}],
)
```

The optional helper configures the same client:

```python
from till.openai_compat import patched_openai

client = patched_openai("till_sk_...")
```

## Pagination and filters

```python
from till import KeyListFilters, TillClient

with TillClient(admin_key="till_admin_...") as till:
    page = till.list_keys_page(
        KeyListFilters(
            provider="anthropic",
            status="active",
            search="research",
            sort="created_at",
            order="desc",
            limit=25,
            offset=0,
        )
    )
    print(page.total, page.keys)
```

`list_keys()` remains available and returns just the keys in one page. The
server accepts up to 200 keys per page.

## Current admin resources

The synchronous and asynchronous clients provide matching methods:

| Operation | Method |
| --- | --- |
| Account summary | `account()` |
| Create one key | `create_key(...)` |
| Create up to 100 keys | `bulk_create_keys([...])` |
| List/filter keys | `list_keys_page(filters)` |
| Fetch one key | `get_key(key_id)` |
| Change limits, metadata, IPs, or expiry | `update_key(key_id, ...)` |
| Clone with a newly supplied upstream key | `clone_key(key_id, upstream_key, ...)` |
| Rotate the scoped credential | `rotate_key(key_id, upstream_key)` |
| Reactivate an exhausted or expired key | `reactivate_key(key_id, ...)` |
| Inspect utilization | `get_key_usage(key_id)` / `key_stats()` |
| Revoke keys | `revoke_key(key_id)` / `bulk_revoke_keys(ids)` |

The original upstream credential cannot be recovered from Till, so cloning and
rotation require it to be supplied again.

## Supported providers

Till currently accepts provider identifiers for OpenAI, Anthropic, Google,
OpenRouter, Mistral, Groq, Together AI, Fireworks AI, Perplexity, DeepSeek,
xAI, and Cohere. Provider request formats and model availability differ; check
the [live integrations documentation](https://till.ac/integrations) before
assuming OpenAI compatibility for a provider.

## Limits and expiration

```python
key = till.create_key(
    provider="openai",
    upstream_key="sk-proj-...",
    max_activations=1_000,
    max_tokens=100_000,
    max_spend_cents=500,
)
```

Activation limits are reserved before the upstream request. For token- or
spend-limited generation calls, Till also requires a declared output-token cap
and reserves a conservative upper bound before dispatch, preventing concurrent
requests from overshooting the configured budget. The reservation is reconciled
to usage reported by the provider. Spend-limited requests with unknown model
pricing are rejected, and responses without provider usage data do not consume
the reserved token or spend budget. Keep provider-side billing limits as a
second layer of defense.

## Async usage

```python
import asyncio

from till import AsyncTillClient, KeyListFilters


async def main() -> None:
    async with AsyncTillClient(admin_key="till_admin_...") as till:
        page = await till.list_keys_page(KeyListFilters(status="active"))
        print(page.total)


asyncio.run(main())
```

## Errors and timeouts

```python
import httpx

from till import TillClient, TillError

try:
    with TillClient("till_admin_...", timeout=httpx.Timeout(10.0, connect=3.0)) as till:
        till.get_key("key_missing")
except TillError as error:
    print(error.status_code, error.code, error.request_id, error.message)
except httpx.TransportError as error:
    print(f"Network failure: {error}")
```

API failures raise `TillError`. Network errors and timeouts retain httpx's
standard exception types so existing retry and observability code keeps
working. Mutating calls are not retried automatically.

## Security model

Till embeds an encrypted upstream credential in the scoped token instead of
storing that credential in its database. The Till proxy still decrypts and
uses the credential in memory while forwarding a request. Protect scoped keys
as secrets, grant the smallest practical limits, add an expiry when possible,
and revoke them when work ends.

See [Till's site](https://till.ac) for service documentation and policies.

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
mypy
pytest
python -m build
twine check dist/*
```

## License

MIT
