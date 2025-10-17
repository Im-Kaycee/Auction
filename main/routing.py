
from django.urls import re_path
from main import consumers

websocket_urlpatterns = [
    re_path(r'ws/rooms/(?P<room_id>\d+)/bids/$', consumers.BidConsumer.as_asgi()),
    re_path(r'ws/rooms/(?P<room_id>\d+)/votes/$', consumers.VoteConsumer.as_asgi()),
    re_path(r'ws/rooms/(?P<room_id>\d+)/slides/$', consumers.SlideConsumer.as_asgi()),
    re_path(r'ws/rooms/(?P<room_id>\d+)/management/$', consumers.RoomManagementConsumer.as_asgi()),
]
