"""Typed data models for the Till admin API."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Literal, Mapping, Optional

Provider = Literal[
    "openai",
    "anthropic",
    "google",
    "openrouter",
    "mistral",
    "groq",
    "together",
    "fireworks",
    "perplexity",
    "deepseek",
    "xai",
    "cohere",
]
KeyStatus = Literal["active", "exhausted", "revoked", "expired"]


@dataclass(frozen=True)
class ScopedKey:
    """A scoped API key and its current limits and utilization."""

    id: str
    tenant_id: str
    provider: str
    max_activations: int
    used_activations: int
    status: str
    ip_whitelist: List[str] = field(default_factory=list)
    created_at: str = ""
    last_used_at: Optional[str] = None
    expires_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    max_tokens: Optional[int] = None
    used_tokens: int = 0
    max_spend_cents: Optional[int] = None
    used_spend_cents: int = 0
    remaining_activations: Optional[int] = None
    remaining_tokens: Optional[int] = None
    remaining_spend_cents: Optional[int] = None
    activation_percent: Optional[int] = None
    token_percent: Optional[int] = None
    spend_percent: Optional[int] = None
    max_usage_percent: Optional[int] = None
    utilization_class: Optional[str] = None
    # Returned only when a key is created, cloned, or rotated.
    scoped_key: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ScopedKey":
        return cls(
            id=str(data.get("id", "")),
            tenant_id=str(data.get("tenantId", "")),
            provider=str(data.get("provider", "")),
            max_activations=int(data.get("maxActivations", 0)),
            used_activations=int(data.get("usedActivations", 0)),
            status=str(data.get("status", "")),
            ip_whitelist=list(data.get("ipWhitelist") or []),
            created_at=str(data.get("createdAt", "")),
            last_used_at=data.get("lastUsedAt"),
            expires_at=data.get("expiresAt"),
            metadata=dict(data.get("metadata") or {}),
            max_tokens=data.get("maxTokens"),
            used_tokens=int(data.get("usedTokens", 0)),
            max_spend_cents=data.get("maxSpendCents"),
            used_spend_cents=int(data.get("usedSpendCents", 0)),
            remaining_activations=data.get("remainingActivations"),
            remaining_tokens=data.get("remainingTokens"),
            remaining_spend_cents=data.get("remainingSpendCents"),
            activation_percent=data.get("activationPercent"),
            token_percent=data.get("tokenPercent"),
            spend_percent=data.get("spendPercent"),
            max_usage_percent=data.get("maxUsagePercent"),
            utilization_class=data.get("utilizationClass"),
            scoped_key=data.get("scopedKey"),
        )


@dataclass(frozen=True)
class ScopedKeyCreate:
    """Parameters for creating a scoped key."""

    provider: Provider
    upstream_key: str
    max_activations: int
    name: Optional[str] = None
    ip_whitelist: Optional[List[str]] = None
    metadata: Optional[Dict[str, Any]] = None
    max_tokens: Optional[int] = None
    max_spend_cents: Optional[int] = None
    expires_at: Optional[str] = None
    tenant_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "provider": self.provider,
            "upstream_key": self.upstream_key,
            "max_activations": self.max_activations,
        }
        metadata = dict(self.metadata or {})
        if self.name:
            metadata["name"] = self.name
        if metadata:
            body["metadata"] = metadata
        if self.ip_whitelist is not None:
            body["ip_whitelist"] = self.ip_whitelist
        if self.max_tokens is not None:
            body["max_tokens"] = self.max_tokens
        if self.max_spend_cents is not None:
            body["max_spend_cents"] = self.max_spend_cents
        if self.expires_at is not None:
            body["expires_at"] = self.expires_at
        if self.tenant_id is not None:
            body["tenant_id"] = self.tenant_id
        return body


@dataclass(frozen=True)
class KeyListFilters:
    """Server-side filters and pagination for listing keys."""

    status: Optional[str] = None
    provider: Optional[str] = None
    search: Optional[str] = None
    name: Optional[str] = None
    tenant_id: Optional[str] = None
    created_after: Optional[str] = None
    created_before: Optional[str] = None
    expiring_before: Optional[str] = None
    last_used_before: Optional[str] = None
    last_used_after: Optional[str] = None
    never_used: Optional[bool] = None
    sort: Optional[str] = None
    order: Optional[Literal["asc", "desc"]] = None
    limit: Optional[int] = None
    offset: Optional[int] = None

    def to_params(self) -> Dict[str, Any]:
        params = {
            key: value
            for key, value in self.__dict__.items()
            if value is not None
        }
        if "never_used" in params:
            params["never_used"] = "true" if params["never_used"] else "false"
        return params


@dataclass(frozen=True)
class KeyPage:
    """A page of scoped keys."""

    keys: List[ScopedKey]
    total: int
    limit: int
    offset: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "KeyPage":
        return cls(
            keys=[ScopedKey.from_dict(item) for item in data.get("keys", [])],
            total=int(data.get("total", 0)),
            limit=int(data.get("limit", 50)),
            offset=int(data.get("offset", 0)),
        )


@dataclass(frozen=True)
class ProviderStats:
    total: int
    active: int
    total_tokens_used: int
    total_spend_cents: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "ProviderStats":
        return cls(
            total=int(data.get("total", 0)),
            active=int(data.get("active", 0)),
            total_tokens_used=int(data.get("totalTokensUsed", 0)),
            total_spend_cents=int(data.get("totalSpendCents", 0)),
        )


@dataclass(frozen=True)
class KeyStats:
    total: int = 0
    active: int = 0
    exhausted: int = 0
    revoked: int = 0
    expired: int = 0
    total_activations_used: int = 0
    total_activations_limit: int = 0
    total_tokens_used: int = 0
    total_spend_cents: int = 0
    utilization_percent: int = 0
    by_provider: Dict[str, ProviderStats] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "KeyStats":
        return cls(
            total=int(data.get("total", 0)),
            active=int(data.get("active", 0)),
            exhausted=int(data.get("exhausted", 0)),
            revoked=int(data.get("revoked", 0)),
            expired=int(data.get("expired", 0)),
            total_activations_used=int(data.get("totalActivationsUsed", 0)),
            total_activations_limit=int(data.get("totalActivationsLimit", 0)),
            total_tokens_used=int(data.get("totalTokensUsed", 0)),
            total_spend_cents=int(data.get("totalSpendCents", 0)),
            utilization_percent=int(data.get("utilizationPercent", 0)),
            by_provider={
                name: ProviderStats.from_dict(stats)
                for name, stats in (data.get("byProvider") or {}).items()
            },
        )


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
    created_at: str = ""
    updated_at: str = ""

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "Tenant":
        return cls(
            id=str(data.get("id", "")),
            email=str(data.get("email", "")),
            plan=str(data.get("plan", "")),
            max_keys=int(data.get("maxKeys", 0)),
            max_activations_per_month=int(data.get("maxActivationsPerMonth", 0)),
            activations_this_month=int(data.get("activationsThisMonth", 0)),
            status=str(data.get("status", "")),
            created_at=str(data.get("createdAt", "")),
            updated_at=str(data.get("updatedAt", "")),
        )


@dataclass(frozen=True)
class AccountSummary:
    """Account summary returned by ``GET /admin/account``."""

    scope: str
    tenant: Optional[Tenant] = None
    keys_used: int = 0
    tenants: int = 0
    activations_used_this_month: int = 0
    stats: Optional[KeyStats] = None

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        stats: Optional[Mapping[str, Any]] = None,
    ) -> "AccountSummary":
        tenant_data = data.get("tenant")
        return cls(
            scope=str(data.get("scope", "")),
            tenant=Tenant.from_dict(tenant_data) if tenant_data else None,
            keys_used=int(data.get("keysUsed", 0)),
            tenants=int(data.get("tenants", 0)),
            activations_used_this_month=int(
                data.get("activationsUsedThisMonth", 0)
            ),
            stats=KeyStats.from_dict(stats) if stats is not None else None,
        )


@dataclass(frozen=True)
class UsageDimension:
    used: int
    max: int
    remaining: int
    percent: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UsageDimension":
        return cls(**{name: int(data.get(name, 0)) for name in cls.__annotations__})


@dataclass(frozen=True)
class SpendUsage:
    used_cents: int
    max_cents: int
    remaining_cents: int
    percent: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "SpendUsage":
        return cls(
            used_cents=int(data.get("usedCents", 0)),
            max_cents=int(data.get("maxCents", 0)),
            remaining_cents=int(data.get("remainingCents", 0)),
            percent=int(data.get("percent", 0)),
        )


@dataclass(frozen=True)
class KeyUsage:
    id: str
    provider: str
    status: str
    activations: UsageDimension
    tokens: Optional[UsageDimension]
    spend: Optional[SpendUsage]
    created_at: str
    last_used_at: Optional[str]
    expires_at: Optional[str]
    avg_tokens_per_activation: Optional[int] = None
    avg_spend_cents_per_activation: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "KeyUsage":
        efficiency = data.get("efficiency") or {}
        return cls(
            id=str(data.get("id", "")),
            provider=str(data.get("provider", "")),
            status=str(data.get("status", "")),
            activations=UsageDimension.from_dict(data.get("activations") or {}),
            tokens=(
                UsageDimension.from_dict(data["tokens"])
                if data.get("tokens") is not None
                else None
            ),
            spend=(
                SpendUsage.from_dict(data["spend"])
                if data.get("spend") is not None
                else None
            ),
            created_at=str(data.get("createdAt", "")),
            last_used_at=data.get("lastUsedAt"),
            expires_at=data.get("expiresAt"),
            avg_tokens_per_activation=efficiency.get("avg_tokens_per_activation"),
            avg_spend_cents_per_activation=efficiency.get(
                "avg_spend_cents_per_activation"
            ),
        )


@dataclass(frozen=True)
class RotatedKey:
    id: str
    scoped_key: str


@dataclass(frozen=True)
class BulkCreateItem:
    index: int
    key: Optional[ScopedKey] = None
    error: Optional[str] = None


@dataclass(frozen=True)
class BulkCreateResult:
    created: int
    failed: int
    results: List[BulkCreateItem]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BulkCreateResult":
        return cls(
            created=int(data.get("created", 0)),
            failed=int(data.get("failed", 0)),
            results=[
                BulkCreateItem(
                    index=int(item.get("index", 0)),
                    key=ScopedKey.from_dict(item["key"]) if item.get("key") else None,
                    error=item.get("error"),
                )
                for item in data.get("results", [])
            ],
        )


@dataclass(frozen=True)
class BulkRevokeItem:
    id: str
    status: str


@dataclass(frozen=True)
class BulkRevokeResult:
    revoked: int
    results: List[BulkRevokeItem]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "BulkRevokeResult":
        return cls(
            revoked=int(data.get("revoked", 0)),
            results=[
                BulkRevokeItem(id=str(item.get("id", "")), status=str(item.get("status", "")))
                for item in data.get("results", [])
            ],
        )
