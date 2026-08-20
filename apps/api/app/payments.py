from abc import ABC, abstractmethod
from uuid import uuid4

from .schemas import PaymentMethod, PaymentResult


class PaymentProvider(ABC):
    name: str
    simulated: bool

    @abstractmethod
    def create_order(self, amount: int, currency: str, receipt: str) -> str: ...

    @abstractmethod
    def pay(self, order_id: str, amount: int, method: PaymentMethod, attempt: int) -> PaymentResult: ...


class DemoPaymentProvider(PaymentProvider):
    name = "Demo Payment Provider"
    simulated = True

    def create_order(self, amount: int, currency: str, receipt: str) -> str:
        return f"order_demo_{uuid4().hex[:14]}"

    def pay(self, order_id: str, amount: int, method: PaymentMethod, attempt: int) -> PaymentResult:
        failed = attempt == 1
        return PaymentResult(
            id=f"pay_demo_{uuid4().hex[:14]}",
            provider=self.name,
            method=method,
            status="FAILED" if failed else "SUCCESS",
            reason="AUTHORIZATION_EXPIRED" if failed else None,
            provider_order_id=order_id,
            simulated=True,
        )

class RazorpayPaymentProvider(PaymentProvider):
    name = "Razorpay Test Mode"
    simulated = False

    def __init__(self, key_id: str, key_secret: str):
        import razorpay

        self.client = razorpay.Client(auth=(key_id, key_secret))

    def create_order(self, amount: int, currency: str, receipt: str) -> str:
        order = self.client.order.create({"amount": amount * 100, "currency": currency, "receipt": receipt})
        return str(order["id"])

    def pay(self, order_id: str, amount: int, method: PaymentMethod, attempt: int) -> PaymentResult:
        # Razorpay Checkout owns customer-side instrument authorization. The API creates
        # the real test order; demo orchestration reports an explicit simulated payment
        # outcome until a Checkout payment/webhook is supplied by the browser.
        return PaymentResult(
            id=f"pay_pending_{uuid4().hex[:14]}",
            provider=self.name,
            method=method,
            status="PENDING_CHECKOUT",
            reason=None,
            provider_order_id=order_id,
            simulated=True,
        )
