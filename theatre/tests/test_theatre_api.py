from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from theatre.models import Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket


class TheatreAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.actor = Actor.objects.create(first_name="Diana", last_name="Lane")
        cls.genre = Genre.objects.create(name="Tragedy")
        cls.play = Play.objects.create(title="Hamlet", description="A tragedy.")
        cls.play.actors.add(cls.actor)
        cls.play.genres.add(cls.genre)
        cls.hall = TheatreHall.objects.create(name="Main", rows=3, seats_in_row=6)
        cls.performance = Performance.objects.create(
            play=cls.play, theatre_hall=cls.hall, show_time=timezone.now() + timedelta(days=1)
        )
        cls.visitor = get_user_model().objects.create_user(username="visitor")
        cls.other_visitor = get_user_model().objects.create_user(username="other")

    def ticket(self, row, seat):
        return {"performance": self.performance.pk, "row": row, "seat": seat}

    def reserve(self, *tickets):
        return self.client.post(
            reverse("theatre:reservation-list"), {"tickets": tickets}, format="json"
        )

    def test_catalogue_lists_and_retrieves_records(self):
        catalogue = (
            ("actor", self.actor, "last_name", self.actor.last_name),
            ("genre", self.genre, "name", self.genre.name),
            ("play", self.play, "title", self.play.title),
            ("theatrehall", self.hall, "name", self.hall.name),
            ("performance", self.performance, "id", self.performance.pk),
        )
        for resource, instance, field, value in catalogue:
            with self.subTest(resource=resource):
                listing = self.client.get(reverse(f"theatre:{resource}-list"))
                detail = self.client.get(
                    reverse(f"theatre:{resource}-detail", args=[instance.pk])
                )
                self.assertEqual(listing.status_code, status.HTTP_200_OK)
                self.assertEqual(detail.status_code, status.HTTP_200_OK)
                self.assertEqual(listing.data["count"], 1)
                self.assertEqual(listing.data["results"], [detail.data])
                self.assertEqual(detail.data[field], value)

        play = self.client.get(reverse("theatre:play-detail", args=[self.play.pk]))
        self.assertEqual(play.data["actors"][0]["id"], self.actor.pk)
        self.assertEqual(play.data["genres"][0]["id"], self.genre.pk)

    def test_seats_show_hall_dimensions_and_occupied_positions(self):
        reservation = Reservation.objects.create(user=self.other_visitor)
        Ticket.objects.create(
            reservation=reservation, performance=self.performance, row=2, seat=4
        )
        response = self.client.get(
            reverse("theatre:performance-seats", args=[self.performance.pk])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {
            "rows": 3,
            "seats_in_row": 6,
            "booked_seats": [{"row": 2, "seat": 4}],
        })

    def test_reservations_require_sign_in(self):
        response = self.client.get(reverse("theatre:reservation-list"))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.reserve(self.ticket(1, 1)).status_code, status.HTTP_403_FORBIDDEN
        )
        self.assertFalse(Reservation.objects.exists())

    def test_visitor_can_book_multiple_seats(self):
        self.client.force_authenticate(self.visitor)
        tickets = [self.ticket(1, 2), self.ticket(1, 3)]
        response = self.reserve(*tickets)

        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["tickets"], tickets)
        reservation = Reservation.objects.get(pk=response.data["id"])
        self.assertEqual(reservation.user, self.visitor)
        self.assertEqual(reservation.tickets.count(), 2)

    def test_invalid_and_duplicate_seats_are_rejected(self):
        self.client.force_authenticate(self.visitor)
        invalid_requests = (
            (),
            (self.ticket(0, 1),),
            (self.ticket(4, 1),),
            (self.ticket(1, 0),),
            (self.ticket(1, 7),),
            (self.ticket(1, 1), self.ticket(1, 1)),
        )
        for tickets in invalid_requests:
            with self.subTest(tickets=tickets):
                self.assertEqual(self.reserve(*tickets).status_code, status.HTTP_400_BAD_REQUEST)

        self.assertFalse(Reservation.objects.exists())
        self.assertFalse(Ticket.objects.exists())

    def test_past_performance_cannot_be_booked(self):
        past = Performance.objects.create(
            play=self.play,
            theatre_hall=self.hall,
            show_time=timezone.now() - timedelta(minutes=1),
        )
        self.client.force_authenticate(self.visitor)

        response = self.reserve({"performance": past.pk, "row": 1, "seat": 1})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertIn("performance", response.data["tickets"][0])
        self.assertFalse(Reservation.objects.exists())
        self.assertFalse(Ticket.objects.exists())

    def test_one_past_ticket_rejects_the_whole_reservation(self):
        past = Performance.objects.create(
            play=self.play,
            theatre_hall=self.hall,
            show_time=timezone.now() - timedelta(days=1),
        )
        self.client.force_authenticate(self.visitor)

        response = self.reserve(
            self.ticket(1, 1), {"performance": past.pk, "row": 1, "seat": 2}
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertFalse(Reservation.objects.exists())

    def test_occupied_seat_rolls_back_the_whole_reservation(self):
        reservation = Reservation.objects.create(user=self.other_visitor)
        Ticket.objects.create(
            reservation=reservation, performance=self.performance, row=1, seat=2
        )
        self.client.force_authenticate(self.visitor)

        response = self.reserve(self.ticket(1, 1), self.ticket(1, 2))

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST, response.data)
        self.assertFalse(Reservation.objects.filter(user=self.visitor).exists())
        self.assertEqual(Ticket.objects.count(), 1)

    def test_visitor_can_view_only_own_reservations(self):
        own = Reservation.objects.create(user=self.visitor)
        other = Reservation.objects.create(user=self.other_visitor)
        self.client.force_authenticate(self.visitor)

        listing = self.client.get(reverse("theatre:reservation-list"))
        allowed = self.client.get(reverse("theatre:reservation-detail", args=[own.pk]))
        denied = self.client.get(reverse("theatre:reservation-detail", args=[other.pk]))

        self.assertEqual(listing.status_code, status.HTTP_200_OK)
        self.assertEqual([item["id"] for item in listing.data["results"]], [own.pk])
        self.assertEqual(allowed.status_code, status.HTTP_200_OK)
        self.assertEqual(denied.status_code, status.HTTP_404_NOT_FOUND)

    def test_cancelling_own_reservation_releases_seats_for_another_visitor(self):
        self.client.force_authenticate(self.visitor)
        booking = self.reserve(self.ticket(1, 2))
        self.assertEqual(booking.status_code, status.HTTP_201_CREATED)
        url = reverse("theatre:reservation-detail", args=[booking.data["id"]])

        self.client.force_authenticate(self.other_visitor)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertTrue(Ticket.objects.filter(reservation_id=booking.data["id"]).exists())

        self.client.force_authenticate(self.visitor)
        self.assertEqual(self.client.delete(url).status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Reservation.objects.filter(pk=booking.data["id"]).exists())
        self.assertFalse(Ticket.objects.filter(reservation_id=booking.data["id"]).exists())

        self.client.force_authenticate(self.other_visitor)
        self.assertEqual(self.reserve(self.ticket(1, 2)).status_code, status.HTTP_201_CREATED)

    def test_reservation_for_past_performance_cannot_be_cancelled(self):
        past = Performance.objects.create(
            play=self.play,
            theatre_hall=self.hall,
            show_time=timezone.now() - timedelta(days=1),
        )
        reservation = Reservation.objects.create(user=self.visitor)
        Ticket.objects.create(reservation=reservation, performance=past, row=1, seat=1)
        self.client.force_authenticate(self.visitor)

        response = self.client.delete(
            reverse("theatre:reservation-detail", args=[reservation.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(Reservation.objects.filter(pk=reservation.pk).exists())
        self.assertTrue(Ticket.objects.filter(reservation=reservation).exists())

    def test_list_endpoints_are_paginated(self):
        for number in range(25):
            Genre.objects.create(name=f"Genre {number:02d}")

        first = self.client.get(reverse("theatre:genre-list"))
        second = self.client.get(reverse("theatre:genre-list"), {"page": 2})

        self.assertEqual(first.data["count"], 26)
        self.assertEqual(len(first.data["results"]), 20)
        self.assertIsNotNone(first.data["next"])
        self.assertEqual(len(second.data["results"]), 6)

    def test_hall_and_play_with_performances_cannot_be_deleted(self):
        reservation = Reservation.objects.create(user=self.visitor)
        Ticket.objects.create(
            reservation=reservation, performance=self.performance, row=1, seat=1
        )
        for instance in (self.hall, self.play):
            with self.subTest(instance=instance):
                with self.assertRaises(ProtectedError):
                    instance.delete()
        self.assertTrue(Ticket.objects.filter(reservation=reservation).exists())

    def test_reservation_and_ticket_have_readable_names(self):
        reservation = Reservation.objects.create(user=self.visitor)
        ticket = Ticket.objects.create(
            reservation=reservation, performance=self.performance, row=2, seat=3
        )
        self.assertTrue(str(reservation).startswith("visitor ("))
        self.assertEqual(str(ticket), f"{self.performance}: row 2, seat 3")
