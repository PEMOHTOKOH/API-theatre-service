from django.contrib import admin

from theatre.models import Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket

admin.site.register([Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket])
