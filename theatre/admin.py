from django.contrib import admin

from .models import Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket

admin.site.register([Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket])
