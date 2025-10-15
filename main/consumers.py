import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Room, Bid, Vote, Slide

class BidConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group = f"bids_{self.room_id}"
        print("Connected user:", self.scope["user"])
        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        amount = data.get("amount")

        await self.save_bid(user.id, amount)
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_bid",
                "user": user.username,
                "amount": amount,
            }
        )

    async def broadcast_bid(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def save_bid(self, user_id, amount):
        room = Room.objects.get(id=self.room_id)
        Bid.objects.create(room=room, user_id=user_id, amount=amount)


class VoteConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        await self.channel_layer.group_add(f"votes_{self.room_id}", self.channel_name)
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        choice = data.get("choice")

        await self.save_vote(user.id, choice)
        await self.channel_layer.group_send(
            f"votes_{self.room_id}",
            {"type": "broadcast_vote", "user": user.username, "choice": choice}
        )

    async def broadcast_vote(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def save_vote(self, user_id, choice):
        room = Room.objects.get(id=self.room_id)
        Vote.objects.create(room=room, user_id=user_id, choice=choice)


class SlideConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        await self.channel_layer.group_add(f"slides_{self.room_id}", self.channel_name)
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        index = data.get("index")

        # Broadcast current slide
        await self.channel_layer.group_send(
            f"slides_{self.room_id}",
            {"type": "broadcast_slide", "index": index}
        )

    async def broadcast_slide(self, event):
        await self.send(text_data=json.dumps(event))
