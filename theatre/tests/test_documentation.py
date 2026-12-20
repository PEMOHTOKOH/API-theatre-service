from django.urls import reverse
from rest_framework import status
from rest_framework.test import APISimpleTestCase


class DocumentationTests(APISimpleTestCase):
    def test_home_redirects_to_the_api(self):
        response = self.client.get(reverse("theatre-root"))
        self.assertRedirects(response, reverse("theatre:api-root"))

    def test_documentation_pages_are_public(self):
        for view_name in ("swagger-ui", "redoc"):
            with self.subTest(view=view_name):
                response = self.client.get(reverse(view_name))
                self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_schema_describes_seats_and_reservations(self):
        response = self.client.get(reverse("schema"), HTTP_ACCEPT="application/json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        schema = response.json()
        paths = schema["paths"]
        seats = paths["/api/theatre/performances/{id}/seats/"]["get"]
        self.assertIn("200", seats["responses"])
        components = schema["components"]["schemas"]
        self.assertIn("booked_seats", components["PerformanceSeats"]["properties"])
        booking = paths["/api/theatre/reservations/"]["post"]
        self.assertIn("tickets", components["ReservationRequest"]["properties"])
        self.assertIn("application/json", booking["requestBody"]["content"])
        self.assertIn("400", booking["responses"])
        self.assertTrue(booking["security"])
