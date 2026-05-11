from __future__ import annotations

from app.adapters.contracts import IncomingChatMessage, OutgoingChatMessage


class WhatsAppCloudStub:
    """Contrato preparado para futura integración con WhatsApp Cloud API.

    Esta clase no llama a Meta ni necesita tokens. Sirve como frontera limpia
    para que el MVP local no se mezcle con credenciales externas.
    """

    def parse_incoming(self, payload: dict) -> IncomingChatMessage:
        return IncomingChatMessage(
            external_user_id=str(payload.get("from", "demo-user")),
            text=str(payload.get("text", "")),
            channel="whatsapp",
        )

    def build_reply(self, message: OutgoingChatMessage) -> dict:
        return {
            "to": message.external_user_id,
            "type": "text",
            "text": {"body": message.text},
        }
