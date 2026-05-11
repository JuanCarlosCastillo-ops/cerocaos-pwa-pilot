from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class IncomingChatMessage:
    external_user_id: str
    text: str
    channel: str


@dataclass(frozen=True)
class OutgoingChatMessage:
    external_user_id: str
    text: str
    channel: str


class ChatAdapter(Protocol):
    def parse_incoming(self, payload: dict) -> IncomingChatMessage:
        ...

    def build_reply(self, message: OutgoingChatMessage) -> dict:
        ...


class PaymentAdapter(Protocol):
    def create_checkout(self, user_id: str, plan_id: str) -> str:
        ...

    def verify_webhook(self, payload: dict, headers: dict) -> bool:
        ...
