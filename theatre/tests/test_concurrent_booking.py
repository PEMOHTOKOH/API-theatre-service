import threading
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import TransactionTestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from theatre.models import Performance, Play, Reservation, TheatreHall, Ticket


class ConcurrentBookingTests(TransactionTestCase):
    """Two simultaneous requests must never book the same seat twice.

    TransactionTestCase is required: the worker threads use their own database
    connections and can only see data that has actually been committed.
    """

    attempts = 2

    def setUp(self):
        play = Play.objects.create(title="Hamlet", description="A tragedy.")
        hall = TheatreHall.objects.create(name="Main", rows=3, seats_in_row=6)
        self.performance = Performance.objects.create(
            play=play, theatre_hall=hall, show_time=timezone.now() + timedelta(days=1)
        )
        user_model = get_user_model()
        self.visitors = [
            user_model.objects.create_user(username=f"visitor{number}")
            for number in range(self.attempts)
        ]

    def book_same_seat_simultaneously(self):
        payload = {
            "tickets": [{"performance": self.performance.pk, "row": 1, "seat": 1}]
        }
        url = reverse("theatre:reservation-list")
        barrier = threading.Barrier(self.attempts)
        statuses = [None] * self.attempts
        errors = []

        def worker(index):
            try:
                client = APIClient()
                client.force_authenticate(self.visitors[index])
                barrier.wait(timeout=10)
                statuses[index] = client.post(url, payload, format="json").status_code
            except Exception as exc:  # reported from the main thread below
                errors.append(exc)
            finally:
                connections.close_all()

        threads = [
            threading.Thread(target=worker, args=(index,))
            for index in range(self.attempts)
        ]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30)

        self.assertFalse(errors, errors)
        return statuses

    def test_two_simultaneous_requests_cannot_book_the_same_seat(self):
        statuses = self.book_same_seat_simultaneously()

        self.assertEqual(
            sorted(statuses),
            [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST],
            statuses,
        )
        self.assertEqual(
            Ticket.objects.filter(performance=self.performance, row=1, seat=1).count(), 1
        )
        # The losing request is rolled back completely, no empty reservation is left.
        self.assertEqual(Reservation.objects.count(), 1)
