from __future__ import annotations


class PaymentsStub:
    """Adaptador simulado de pagos.

    En producción aquí iría Stripe, MercadoPago, PayPal o Paddle.
    """

    def create_checkout(self, user_id: str, plan_id: str) -> str:
        return f"/upgrade?simulated_checkout=1&user_id={user_id}&plan={plan_id}"

    def verify_webhook(self, payload: dict, headers: dict) -> bool:
        return bool(payload) and isinstance(headers, dict)
