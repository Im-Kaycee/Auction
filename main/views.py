from django.shortcuts import render, get_object_or_404
from rest_framework import generics, status, permissions
from django.contrib.auth.models import User
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from django.conf import settings
from django.core.files import File
import os

from .models import Room, Participant, Slide, AuctionItem
from .serializers import UserSerializer, RoomSerializer, CreateRoomSerializer, SlideSerializer
from .utils.pptx_converter import convert_pptx_to_images
from rest_framework_simplejwt.tokens import RefreshToken
class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        
        # If creation was successful, add tokens
        if response.status_code == status.HTTP_201_CREATED:
            user = User.objects.get(username=request.data['username'])
            refresh = RefreshToken.for_user(user)
            
            response.data['access'] = str(refresh.access_token)
            response.data['refresh'] = str(refresh)
        
        return response
    
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def create_room(request):
    serializer = CreateRoomSerializer(data=request.data)
    if serializer.is_valid():
        room = serializer.save(owner=request.user)
        participant, created = Participant.objects.get_or_create(
            user=request.user, 
            room=room,
            defaults={'role': Participant.ROLE_OWNER}  
        )
        return Response(RoomSerializer(room, context={'request': request}).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def upload_pptx(request, room_id):
    try:
        room = Room.objects.get(id=room_id)
    except Room.DoesNotExist:
        return Response({'detail': 'Room not found'}, status=status.HTTP_404_NOT_FOUND)
    participant = None
    if room.owner != request.user:
        #Check to see if user is a speaker or room owner
        from .models import Participant
        if not Participant.objects.filter(room=room, user=request.user, role__in=[Participant.ROLE_SPEAKER, Participant.ROLE_OWNER]).exists():
            return Response({'detail': 'Not allowed to upload slides'}, status=status.HTTP_403_FORBIDDEN)

    file_obj = request.FILES.get('pptx')
    if not file_obj:
        return Response({'detail': 'No file uploaded'}, status=status.HTTP_400_BAD_REQUEST)

    # Save uploaded pptx to room.pptx_file
    room.pptx_file.save(file_obj.name, file_obj, save=True)

    
    pptx_path = room.pptx_file.path
    slide_files = convert_pptx_to_images(pptx_path)

    # Create Slide records
    created_slides = []
    for idx, path in enumerate(slide_files, start=1):
        # attach to Slide.image using Django File abstraction
        with open(path, 'rb') as f:
            django_file = File(f)
            # Build a stable name under media
            dest_name = os.path.join('flashcards', 'slides', os.path.basename(path))
            slide = Slide.objects.create(room=room, index=idx)
            slide.image.save(dest_name, django_file, save=True)
            created_slides.append(slide)
    for p in slide_files:
        try:
            os.remove(p)
        except Exception:
            pass

    serializer = SlideSerializer(created_slides, many=True, context={'request': request})
    return Response({'slides': serializer.data}, status=status.HTTP_201_CREATED)
from django.shortcuts import get_object_or_404
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def join_room(request, room_id):
    room = get_object_or_404(Room, id=room_id, is_active=True)
    participant, created = Participant.objects.get_or_create(user=request.user, room=room)
    return Response({'message': f'{request.user.username} joined {room.title}'})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def leave_room(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    Participant.objects.filter(user=request.user, room=room).delete()
    return Response({'message': f'{request.user.username} left {room.title}'})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def end_room(request, room_id):
    room = get_object_or_404(Room, id=room_id, owner=request.user)
    room.end_room()
    return Response({'message': f'{room.title} has ended.'})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def make_speaker(request, room_id):
    room = get_object_or_404(Room, id=room_id, owner=request.user)
    user_id = request.data.get('user_id')
    participant = get_object_or_404(Participant, room=room, user_id=user_id)
    participant.role = 'speaker'
    participant.save()
    return Response({'message': f'{participant.user.username} is now a speaker.'})
@api_view(['POST'])
@permission_classes({IsAuthenticated})
def remove_participant(request, room_id):
    room = get_object_or_404(Room, id=room_id, owner=request.user)
    user_id = request.data.get('user_id')
    participant = get_object_or_404(Participant, room=room, user_id=user_id)
    participant.delete()
    return Response({'message': f'{participant.user.username} has been removed from the room.'})
@api_view(['POST'])
@permission_classes({IsAuthenticated})
def remove_speaker(request, room_id):
    room = get_object_or_404(Room, id=room_id, owner=request.user)
    user_id = request.data.get('user_id')
    participant = get_object_or_404(Participant, room=room, user_id=user_id)
    participant.role = 'participant'
    participant.save()
    return Response({'message': f'{participant.user.username} is no longer a speaker.'})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def set_auction_item(request, room_id):
    room = get_object_or_404(Room, id=room_id, owner=request.user)
    AuctionItem.objects.update_or_create(
        room=room,
        defaults={
            'photo': request.FILES.get('photo'),
            'target_user_id': request.data.get('target_user'),
        }
    )
    return Response({'message': 'Auction item updated successfully!'})
@api_view(['GET'])
@permission_classes([IsAuthenticated])
def UserDetailView(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)
from .serializers import RoomDetailSerializer
@api_view(['GET'])
@permission_classes({IsAuthenticated})
def RoomDetailView(request, room_id):
    room = get_object_or_404(Room, id=room_id)
    
    # Check if user is a participant in the room
    if not Participant.objects.filter(room=room, user=request.user).exists():
        return Response({'error': 'You are not a participant in this room'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = RoomDetailSerializer(room, context={'request': request})
    return Response(serializer.data)