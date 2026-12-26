from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer
from django.db.models import Q
from redis.exceptions import RedisError

from apps.common.ratelimit import allow

from .models import Conversation, Message


class ChatConsumer(AsyncJsonWebsocketConsumer):
    async def receive(self, text_data=None, bytes_data=None, **kwargs):
        if bytes_data is not None or (text_data is not None and len(text_data) > 32_000):
            await self.close(code=1009)
            return
        try:
            await super().receive(text_data=text_data, bytes_data=bytes_data, **kwargs)
        except JSONDecodeError:
            await self.send_json({"type": "error", "detail": "Noto'g'ri JSON"})

    async def connect(self):
        user = self.scope.get("user")
        if not user or not user.is_authenticated:
            await self.close(code=4401)
            return
        if not (user.is_superuser or user.email_verified):
            await self.close(code=4403)
            return
        if not await self._is_participant(user.id, self.scope["url_route"]["kwargs"]["conversation_id"]):
            await self.close(code=4403)
            return
        self.conversation_id = self.scope["url_route"]["kwargs"]["conversation_id"]
        self.room = f"chat_{self.conversation_id}"
        await self.channel_layer.group_add(self.room, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, "room"):
            await self.channel_layer.group_discard(self.room, self.channel_name)

    async def receive_json(self, content):
        if not isinstance(content, dict):
            await self.send_json({"type": "error", "detail": "JSON object kerak"})
            return
        body = content.get("body")
        if not isinstance(body, str) or not body.strip() or len(body) > 4_000:
            await self.send_json({"type": "error", "detail": "Xabar 1–4000 belgi bo'lishi kerak."})
            return
        try:
            allowed = await database_sync_to_async(allow)(f"chat:{self.scope['user'].pk}", 30, 60)
        except (RedisError, OSError):
            await self.close(code=1013)
            return
        if not allowed:
            await self.send_json({"type": "error", "detail": "Xabarlar limiti oshdi. Bir daqiqa kuting."})
            return

        message = await self._create_message(self.scope["user"].id, self.conversation_id, body.strip())
        if message is None:
            await self.close(code=4403)
            return
        await self.channel_layer.group_send(
            self.room,
            {
                "type": "chat.message",
                "payload": {
                    "type": "message",
                    "id": str(message["id"]),
                    "body": message["body"],
                    "sender_id": message["sender_id"],
                    "created_at": message["created_at"],
                },
            },
        )

    async def chat_message(self, event):
        if not await self._is_participant(self.scope["user"].pk, self.conversation_id):
            await self.close(code=4403)
            return
        await self.send_json(event["payload"])

    @database_sync_to_async
    def _is_participant(self, user_id, conversation_id):
        return self._authorized_conversations(user_id, conversation_id).exists()

    @staticmethod
    def _authorized_conversations(user_id, conversation_id):
        return Conversation.objects.filter(
            Q(participants__email_verified=True) | Q(participants__is_superuser=True),
            id=conversation_id, participants__id=user_id, participants__is_active=True,
        )

    @database_sync_to_async
    def _create_message(self, user_id, conversation_id, body):
        conversation = self._authorized_conversations(user_id, conversation_id).first()
        if conversation is None:
            return None
        message = Message.objects.create(conversation=conversation, sender_id=user_id, body=body)
        return {
            "id": message.id,
            "body": message.body,
            "sender_id": message.sender_id,
            "created_at": message.created_at.isoformat(),
        }
from json import JSONDecodeError

