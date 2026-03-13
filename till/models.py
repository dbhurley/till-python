"""Data models for Till API responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class ScopedKey:
    """A scoped API key with activation limits."""

    id: str
    tenant_id: str
    provider: str
    max_activations: int
    used_activations: int
    status: str
    ip_whitelist: list[str] = field(default_factory=list)
    created_at: str = ""
    last_used_at: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)
    # Token/spend limits (available when server supports them)
    max_tokens: Optional[int] = None
    used_tokens: int = 0
    max_spend_cents: Optional[int] = None
    used_spend_cents: int = 0
    # Only present on creation response
    scoped_key: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ScopedKey:
        return cls(
            id=data.get("id", ""),
            tenant_id=data.get("tenantId", ""),
            provider=data.get("provider", ""),
            max_activations=data.get("maxActivations", 0),
            used_activations=data.get("usedActivations", 0),
            status=data.get("status", ""),
            ip_whitelist=data.get("ipWhitelist", []),
            created_at=data.get("createdAt", ""),
            last_used_at=data.get("lastUsedAt"),
            metadata=data.get("metadata", {}),
            max_tokens=data.get("maxTokens"),
            used_tokens=data.get("usedTokens", 0),
            max_spend_cents=data.get("maxSpendCents"),
            used_spend_cents=data.get("usedSpendCents", 0),
            scoped_key=data.get("scopedKey"),
        )


@dataclass(frozen=True)
class ScopedKeyCreate:
    """Parameters for creating a scoped key."""

    provider: str
    upstream_key: str
    max_activations: int
    name: Optional[str] = None
    ip_whitelist: Optional[list[str]] = None
    metadata: Optional[dict[str, Any]] = None
    max_tokens: Optional[int] = None
    max_spend_cents: Optional[int] = None

    def to_dict(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "provider": self.provider,
            "upstream_key": self.upstream_key,
            "max_activations": self.max_activations,
        }
        meta = dict(self.metadata or {})
        if self.name:
            meta["name"] = self.name
        if meta:
            body["metadata"] = meta
        if self.ip_whitelist:
            body["ip_whitelist"] = self.ip_whitelist
        if self.max_tokens is not None:
            body["max_tokens"] = self.max_tokens
        if self.max_spend_cents is not None:
            body["max_spend_cents"] = self.max_spend_cents
        return body


@dataclass(frozen=True)
class Tenant:
    """Tenant account information."""

    id: str
    email: str
    plan: str
    max_keys: int
    max_activations_per_month: int
    activations_this_month: int
    status: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Tenant:
        return cls(
            id=data.get("id", ""),
            email=data.get("email", ""),
            plan=data.get("plan", ""),
            max_keys=data.get("maxKeys", 0),
            max_activations_per_month=data.get("maxActivationsPerMonth", 0),
            activations_this_month=data.get("activationsThisMonth", 0),
            status=data.get("status", ""),
        )


@dataclass(frozen=True)
class AccountSummary:
    """Account summary from /admin/account."""

    scope: str
    tenant: Optional[Tenant] = None
    keys_used: int = 0
    tenants: int = 0
    activations_used_this_month: int = 0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AccountSummary:
        scope = data.get("scope", "")
        tenant = None
        if scope == "tenant" and "tenant" in data:
            tenant = Tenant.from_dict(data["tenant"])
        return cls(
            scope=scope,
            tenant=tenant,
            keys_used=data.get("keysUsed", 0),
            tenants=data.get("tenants", 0),
            activations_used_this_month=data.get("activationsUsedThisMonth", 0),
        )
