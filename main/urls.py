from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from .views import *

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('rooms/', create_room, name='create_room'),
    path('rooms/<int:room_id>/upload/', upload_pptx, name='upload_pptx'),
    path('rooms/<int:room_id>/join/', join_room, name='join_room'), 
    path('rooms/<int:room_id>/leave/', leave_room, name='leave_room'),
    path('rooms/<int:room_id>/end/', end_room, name='end_room'),
    path('rooms/<int:room_id>/make_speaker/', make_speaker, name='make_speaker'),
    path('rooms/<int:room_id>/set_item/', set_auction_item, name='set_auction_item'),
    path('rooms/<int:room_id>/remove_participant/', remove_participant, name='remove_participant'),
    path('rooms/<int:room_id>/remove_speaker/', remove_speaker, name='remove_speaker'),
    path('user/', UserDetailView, name='user_detail'),
    path('rooms/<int:room_id>/', RoomDetailView, name='room_detail'),
]
