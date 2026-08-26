from threading import Lock

from .database import repository
from .schemas import Authorization, DemoResult, MerchantPolicy


class DemoStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self.sessions: dict[str, DemoResult] = {}
        self.merchant_policy = MerchantPolicy()

    def save(
        self,
        result: DemoResult,
        raw_request: str = "",
        authorization: Authorization | None = None,
    ) -> None:
        with self._lock:
            self.sessions[result.session_id] = result
            repository.save_demo(result, raw_request, authorization)

    def get(self, session_id: str) -> DemoResult | None:
        cached = self.sessions.get(session_id)
        if cached:
            return cached
        persisted = repository.get_demo(session_id)
        if persisted:
            self.sessions[session_id] = persisted
        return persisted

    def all(self) -> list[DemoResult]:
        persisted = repository.list_demos()
        return persisted or list(self.sessions.values())

    def load_policy(self) -> None:
        self.merchant_policy = repository.get_merchant_policy()

    def save_policy(self, policy: MerchantPolicy) -> None:
        repository.save_merchant_policy(policy)
        self.merchant_policy = policy

    def reset(self) -> None:
        with self._lock:
            self.sessions.clear()
            repository.reset_demo_data()


store = DemoStore()
