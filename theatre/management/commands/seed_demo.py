from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from theatre.models import Actor, Genre, Performance, Play, TheatreHall


class Command(BaseCommand):
    help = "Create a small local catalogue for trying the theatre API."

    @transaction.atomic
    def handle(self, *args, **options):
        genre, _ = Genre.objects.get_or_create(name="Tragedy")
        actor, _ = Actor.objects.get_or_create(first_name="Diana", last_name="Lane")
        play = Play.objects.filter(title="Hamlet").order_by("pk").first()
        if play is None:
            play = Play.objects.create(
                title="Hamlet", description="A prince returns to Denmark to avenge his father."
            )
        play.actors.add(actor)
        play.genres.add(genre)
        hall = TheatreHall.objects.filter(name="Main Hall").order_by("pk").first()
        if hall is None:
            hall = TheatreHall.objects.create(name="Main Hall", rows=6, seats_in_row=10)

        now = timezone.now()
        performances = Performance.objects.filter(play=play, theatre_hall=hall)
        if not performances.filter(show_time__gte=now).exists():
            show_time = (timezone.localtime(now) + timedelta(days=7)).replace(
                hour=19, minute=0, second=0, microsecond=0
            )
            Performance.objects.create(play=play, theatre_hall=hall, show_time=show_time)

        self.stdout.write(self.style.SUCCESS("Demo catalogue is ready."))
