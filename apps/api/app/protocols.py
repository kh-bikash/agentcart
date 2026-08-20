from abc import ABC, abstractmethod
from typing import Any

from .catalog import CATALOG, get_product, search_catalog
from .schemas import StructuredIntent


class CommerceProtocolAdapter(ABC):
    """Maps a protocol surface to AgentCart's internal commerce contracts."""

    @abstractmethod
    def manifest(self) -> dict[str, Any]: ...

    @abstractmethod
    def catalog(self) -> list[dict[str, Any]]: ...

    @abstractmethod
    def search(self, intent: StructuredIntent) -> list[dict[str, Any]]: ...


class InternalAgentCommerceAdapter(CommerceProtocolAdapter):
    def manifest(self) -> dict[str, Any]:
        return {
            "protocol": "agentcart-internal-v1",
            "capabilities": ["catalog", "search", "quote", "policy_gated_checkout", "order_status"],
        }

    def catalog(self) -> list[dict[str, Any]]:
        return [item.model_dump() for item in CATALOG]

    def search(self, intent: StructuredIntent) -> list[dict[str, Any]]:
        return [item.model_dump() for item in search_catalog(intent)]


# ACPAdapter, AP2Adapter, and x402Adapter are intentionally not implemented. Adding
# one requires a verified protocol mapping and compliance tests; AgentCart never
# advertises support by naming an empty class.
