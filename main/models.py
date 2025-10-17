from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Room(models.Model):
    ROOM_TYPES = (
        ('auction', 'Auction'),
        ('panel', 'Panel'),
    )
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rooms')
    title = models.CharField(max_length=150)
    room_type = models.CharField(max_length=10, choices=ROOM_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)
    time_per_speaker = models.PositiveIntegerField(default=120)  
    pptx_file = models.FileField(upload_to='flashcards/pptx/', null=True, blank=True)
    def end_room(self):
        #Terminate the room and clean up related data
        self.is_active = False
        self.save()
        self.participants.all().delete()
        self.delete() 
   
    def __str__(self):
        return f"{self.title} ({self.room_type})"


class Participant(models.Model):
    ROLE_OWNER = 'owner'
    ROLE_SPEAKER = 'speaker'
    ROLE_AUDIENCE = 'audience'
    ROLE_CHOICES = (
        (ROLE_OWNER, 'Owner'),
        (ROLE_SPEAKER, 'Speaker'),
        (ROLE_AUDIENCE, 'Audience'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='participants')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_AUDIENCE)
    coins = models.PositiveIntegerField(default=100)
    class Meta:
        unique_together = ('user', 'room')

    def __str__(self):
        return f"{self.user} in {self.room}"


class Slide(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='slides')
    image = models.ImageField(upload_to='flashcards/slides/')
    index = models.PositiveIntegerField()

    class Meta:
        unique_together = ('room', 'index')
        ordering = ['index']

    def __str__(self):
        return f"Slide {self.index} in {self.room.title}"


class Bid(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bids')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    amount = models.PositiveIntegerField()
    timestamp = models.DateTimeField(auto_now_add=True)


class Vote(models.Model):
    CHOICES = (
        ('yes', 'Convinced'),
        ('no', 'Not Convinced'),
    )
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='votes')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    choice = models.CharField(max_length=3, choices=CHOICES)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ('room', 'user')
class AuctionItem(models.Model):
    room = models.OneToOneField(Room, on_delete=models.CASCADE, related_name='auction_item')
    photo = models.ImageField(upload_to='auction_items/', null=True, blank=True)
    target_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)