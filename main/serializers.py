from rest_framework import serializers
from django.conf import settings
from .models import Room, Participant, Slide, Bid, Vote
from django.contrib.auth import get_user_model

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    class Meta:
        model = User
        fields = ('id', 'username', 'first_name', 'last_name', 'email', 'password',)
        read_only_fields = ('id',)
    def create(self, validated_data):
        user = User(
            username=validated_data['username'],
            email=validated_data.get('email', ''),
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', '')
        )
        user.set_password(validated_data['password'])
        user.save()
        return user 


class SlideSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Slide
        fields = ('id', 'index', 'image_url')

    def get_image_url(self, obj):
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url


class RoomSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='owner.username', read_only=True)
    slides = SlideSerializer(many=True, read_only=True)

    class Meta:
        model = Room
        fields = ('id', 'title', 'room_type', 'owner', 'created_at',
                  'is_active', 'time_per_speaker', 'pptx_file', 'slides')
        read_only_fields = ('owner', 'created_at', 'is_active', 'slides')


class CreateRoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ('id', 'title', 'room_type', 'time_per_speaker')


class ParticipantSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Participant
        fields = ('id', 'user', 'role', 'coins')


class BidSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Bid
        fields = ('id', 'room', 'user', 'amount', 'timestamp')
        read_only_fields = ('user', 'timestamp')


class VoteSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Vote
        fields = ('id', 'room', 'user', 'choice', 'timestamp')
        read_only_fields = ('user', 'timestamp')
class RoomDetailSerializer(serializers.ModelSerializer):
    owner = serializers.CharField(source='owner.username', read_only=True)
    slides = SlideSerializer(many=True, read_only=True)
    participants = ParticipantSerializer(many=True, read_only=True)
    bids = BidSerializer(many=True, read_only=True)
    votes = VoteSerializer(many=True, read_only=True)

    class Meta:
        model = Room
        fields = ('id', 'title', 'room_type', 'owner', 'created_at',
                  'is_active', 'time_per_speaker', 'pptx_file', 
                  'slides', 'participants', 'bids', 'votes')
        read_only_fields = ('owner', 'created_at', 'is_active', 
                            'slides', 'participants', 'bids', 'votes')