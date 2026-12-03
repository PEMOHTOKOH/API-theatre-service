from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from theatre.models import Performance


class SeedDemoTests(TestCase):
    def test_running_twice_keeps_one_upcoming_demo_performance(self):
        for _ in range(2):
            call_command("seed_demo", stdout=StringIO())

        performance = Performance.objects.get()
        self.assertEqual(performance.play.title, "Hamlet")
        self.assertEqual(performance.theatre_hall.seats_in_row, 10)
        self.assertGreater(performance.show_time, timezone.now())
        self.assertEqual(performance.play.actors.count(), 1)
        self.assertEqual(performance.play.genres.count(), 1)
