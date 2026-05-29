import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async

logger = logging.getLogger(__name__)


class SummaryProgressConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close()
            return
        self.summary_id = self.scope["url_route"]["kwargs"]["summary_id"]
        self.group_name = f"summary_{self.summary_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()
        await self.send(json.dumps({"type": "connected", "summary_id": self.summary_id}))

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def summary_progress(self, event):
        await self.send(json.dumps(event))

    async def summary_done(self, event):
        await self.send(json.dumps(event))

    async def summary_error(self, event):
        await self.send(json.dumps(event))


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.user = self.scope.get("user")
        if not self.user or not self.user.is_authenticated:
            await self.close()
            return
        self.session_id = self.scope["url_route"]["kwargs"]["session_id"]
        self.group_name = f"chat_{self.session_id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message = data.get("message", "").strip()
            if not message:
                return
            user_msg = await self.save_user_message(message)
            await self.send(json.dumps({"type": "user_message", "id": str(user_msg.id), "content": message}))
            from services.ai.router import ai_router
            from services.ai.prompts import CHAT_SYSTEM
            response = await ai_router.complete(message, CHAT_SYSTEM)
            ai_msg = await self.save_ai_message(response.content, response.provider)
            await self.send(json.dumps({
                "type": "ai_message",
                "id": str(ai_msg.id),
                "content": response.content,
                "provider": response.provider,
            }))
        except Exception as e:
            logger.error(f"ChatConsumer error: {e}")
            await self.send(json.dumps({"type": "error", "message": str(e)}))

    @database_sync_to_async
    def save_user_message(self, content):
        from apps.chat.models import ChatSession, ChatMessage
        session = ChatSession.objects.get(id=self.session_id, user=self.user)
        return ChatMessage.objects.create(session=session, role=ChatMessage.Role.USER, content=content)

    @database_sync_to_async
    def save_ai_message(self, content, provider):
        from apps.chat.models import ChatSession, ChatMessage
        session = ChatSession.objects.get(id=self.session_id, user=self.user)
        return ChatMessage.objects.create(session=session, role=ChatMessage.Role.ASSISTANT, content=content, ai_provider=provider)

    async def chat_message(self, event):
        await self.send(json.dumps(event))
