from django.contrib import admin
from .models import *
# Register your models here.
admin.site.register(Room)
admin.site.register(Participant)
admin.site.register(Vote)
admin.site.register(Slide)
admin.site.register(Bid)