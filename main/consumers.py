import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Room, Bid, Vote, Slide, Participant

# In consumers.py - Update BidConsumer
class BidConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group = f"bids_{self.room_id}"
        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        amount = data.get("amount")

        # Check if user is in the room
        if not await self.is_user_in_room(user.id):
            await self.send(text_data=json.dumps({"error": "You are not a participant in this room"}))
            return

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
    def is_user_in_room(self, user_id):
        return Participant.objects.filter(room_id=self.room_id, user_id=user_id).exists()

    @database_sync_to_async
    def save_bid(self, user_id, amount):
        room = Room.objects.get(id=self.room_id)
        Bid.objects.create(room=room, user_id=user_id, amount=amount)

# In consumers.py - Update VoteConsumer
class VoteConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        await self.channel_layer.group_add(f"votes_{self.room_id}", self.channel_name)
        await self.accept()

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        choice = data.get("choice")

        # Check if user is in the room
        if not await self.is_user_in_room(user.id):
            await self.send(text_data=json.dumps({"error": "You are not a participant in this room"}))
            return

        # Check if user already voted
        if await self.has_user_voted(user.id):
            await self.send(text_data=json.dumps({"error": "You have already voted in this room"}))
            return

        await self.save_vote(user.id, choice)
        await self.channel_layer.group_send(
            f"votes_{self.room_id}",
            {"type": "broadcast_vote", "user": user.username, "choice": choice}
        )

    async def broadcast_vote(self, event):
        await self.send(text_data=json.dumps(event))

    @database_sync_to_async
    def is_user_in_room(self, user_id):
        return Participant.objects.filter(room_id=self.room_id, user_id=user_id).exists()

    @database_sync_to_async
    def has_user_voted(self, user_id):
        return Vote.objects.filter(room_id=self.room_id, user_id=user_id).exists()

    @database_sync_to_async
    def save_vote(self, user_id, choice):
        room = Room.objects.get(id=self.room_id)
        # This will create or update the vote (due to unique_together)
        Vote.objects.update_or_create(
            room=room, 
            user_id=user_id,
            defaults={'choice': choice}
        )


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

class RoomManagementConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.room_group = f"room_management_{self.room_id}"
        
        user = self.scope["user"]
        if user.is_authenticated:
            # Auto-join the room when WebSocket connects
            participant = await self.save_participant(user.id)
            
            await self.channel_layer.group_add(self.room_group, self.channel_name)
            await self.accept()
            
            # Broadcast that user joined
            await self.channel_layer.group_send(
                self.room_group,
                {
                    "type": "broadcast_room_event",
                    "event_type": "user_joined",
                    "user": user.username,
                    "participant_id": participant.id,
                    "role": participant.role
                }
            )
        else:
            await self.close()

    async def receive(self, text_data):
        data = json.loads(text_data)
        user = self.scope["user"]
        action = data.get("action")
        
        if action == "leave_room":
            await self.handle_leave_room(user)
        elif action == "make_speaker":
            await self.handle_make_speaker(user, data.get("target_user_id"))
        elif action == "remove_speaker":
            await self.handle_remove_speaker(user, data.get("target_user_id"))
        elif action == "remove_participant":
            await self.handle_remove_participant(user, data.get("target_user_id"))
        elif action == "end_room":
            await self.handle_end_room(user)

    async def handle_leave_room(self, user):
        await self.delete_participant(user.id)
        
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_room_event", 
                "event_type": "user_left",
                "user": user.username
            }
        )

    async def handle_make_speaker(self, user, target_user_id):
        # Check if current user is room owner
        if not await self.is_user_owner(user.id):
            await self.send(text_data=json.dumps({"error": "Only room owner can make speakers"}))
            return
            
        participant = await self.update_participant_role(target_user_id, "speaker")
        
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_room_event",
                "event_type": "user_made_speaker", 
                "user": participant.user.username,
                "by_user": user.username
            }
        )

    async def handle_remove_speaker(self, user, target_user_id):
        if not await self.is_user_owner(user.id):
            await self.send(text_data=json.dumps({"error": "Only room owner can remove speakers"}))
            return
            
        participant = await self.update_participant_role(target_user_id, "audience")
        
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_room_event",
                "event_type": "user_removed_speaker",
                "user": participant.user.username, 
                "by_user": user.username
            }
        )

    async def handle_remove_participant(self, user, target_user_id):
        if not await self.is_user_owner(user.id):
            await self.send(text_data=json.dumps({"error": "Only room owner can remove participants"}))
            return
            
        participant = await self.delete_participant_by_id(target_user_id)
        
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_room_event",
                "event_type": "user_removed",
                "user": participant.user.username,
                "by_user": user.username
            }
        )

    async def handle_end_room(self, user):
        if not await self.is_user_owner(user.id):
            await self.send(text_data=json.dumps({"error": "Only room owner can end room"}))
            return
            
        await self.end_room()
        
        await self.channel_layer.group_send(
            self.room_group,
            {
                "type": "broadcast_room_event",
                "event_type": "room_ended",
                "by_user": user.username
            }
        )

    async def broadcast_room_event(self, event):
        await self.send(text_data=json.dumps(event))

    # Database operations - FIXED
    @database_sync_to_async
    def is_user_in_room(self, user_id):
        return Participant.objects.filter(room_id=self.room_id, user_id=user_id).exists()

    @database_sync_to_async
    def is_user_owner(self, user_id):
        return Room.objects.filter(id=self.room_id, owner_id=user_id).exists()

    @database_sync_to_async
    def save_participant(self, user_id):
        room = Room.objects.get(id=self.room_id)
        participant, created = Participant.objects.get_or_create(
            user_id=user_id, 
            room=room,
            defaults={'role': Participant.ROLE_AUDIENCE}
        )
        return participant  # Return just the participant object

    @database_sync_to_async
    def delete_participant(self, user_id):
        Participant.objects.filter(room_id=self.room_id, user_id=user_id).delete()

    @database_sync_to_async
    def update_participant_role(self, user_id, role):
        participant = Participant.objects.get(room_id=self.room_id, user_id=user_id)
        participant.role = role
        participant.save()
        return participant

    @database_sync_to_async
    def delete_participant_by_id(self, user_id):
        participant = Participant.objects.get(room_id=self.room_id, user_id=user_id)
        participant.delete()
        return participant

    @database_sync_to_async
    def end_room(self):
        room = Room.objects.get(id=self.room_id)
        room.end_room()