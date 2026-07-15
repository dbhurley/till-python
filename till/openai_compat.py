"""OpenAI SDK compatibility helpers.

Drop-in helpers that make it trivial to use Till with the OpenAI Python SDK.

Usage::

    from till.openai_compat import patched_openai

    # Returns an openai.OpenAI client pointed at Till
    client = patched_openai("till_sk_abc123.xyz...")

    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "Hello"}],
    )

Or manually::

    import openai

    client = openai.OpenAI(
        api_key="till_sk_abc123.xyz...",
        base_url="https://api.till.ac/v1",
    )
"""

from __future__ import annotations

from typing import Any

TILL_BASE_URL = "https://api.till.ac/v1"


def patched_openai(
    scoped_key: str,
    base_url: str = TILL_BASE_URL,
    **kwargs: Any,
) -> Any:
    """Create an OpenAI client that routes through Till.

    Args:
        scoped_key: A Till scoped key (``till_sk_...``).
        base_url: Till proxy base URL (default: https://api.till.ac/v1).
        **kwargs: Additional arguments passed to ``openai.OpenAI()``.

    Returns:
        An ``openai.OpenAI`` instance configured to use Till.

    Raises:
        ImportError: If the ``openai`` package is not installed.
            Install it with: ``pip install till-ac[openai]``
    """
    try:
        import openai  # type: ignore[import-not-found]
    except ImportError:
        raise ImportError(
            "The openai package is required for patched_openai(). "
            "Install it with: pip install till-ac[openai]"
        ) from None

    return openai.OpenAI(api_key=scoped_key, base_url=base_url, **kwargs)


def patched_async_openai(
    scoped_key: str,
    base_url: str = TILL_BASE_URL,
    **kwargs: Any,
) -> Any:
    """Create an async OpenAI client that routes through Till.

    Args:
        scoped_key: A Till scoped key (``till_sk_...``).
        base_url: Till proxy base URL.
        **kwargs: Additional arguments passed to ``openai.AsyncOpenAI()``.

    Returns:
        An ``openai.AsyncOpenAI`` instance configured to use Till.
    """
    try:
        import openai
    except ImportError:
        raise ImportError(
            "The openai package is required. "
            "Install with: pip install till-ac[openai]"
        ) from None

    return openai.AsyncOpenAI(api_key=scoped_key, base_url=base_url, **kwargs)
