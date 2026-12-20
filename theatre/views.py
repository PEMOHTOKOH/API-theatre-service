from django.utils import timezone
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema
from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from theatre.models import Actor, Genre, Performance, Play, Reservation, TheatreHall
from theatre.serializers import (
    ActorSerializer,
    GenreSerializer,
    PerformanceSeatsSerializer,
    PerformanceSerializer,
    PlaySerializer,
    ReservationSerializer,
    TheatreHallSerializer,
)


class ActorViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Actor.objects.order_by("last_name", "first_name", "pk")
    serializer_class = ActorSerializer


class GenreViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Genre.objects.order_by("name")
    serializer_class = GenreSerializer


class PlayViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Play.objects.prefetch_related("actors", "genres").order_by("title", "pk")
    serializer_class = PlaySerializer


class TheatreHallViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TheatreHall.objects.order_by("name", "pk")
    serializer_class = TheatreHallSerializer


class PerformanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Performance.objects.select_related("play", "theatre_hall")
        .prefetch_related("play__actors", "play__genres")
        .order_by("show_time", "pk")
    )
    serializer_class = PerformanceSerializer

    @extend_schema(
        description="Return hall dimensions and occupied seats. Rows and seats start at 1.",
        responses={
            200: PerformanceSeatsSerializer,
            404: OpenApiResponse(description="Performance not found."),
        },
    )
    @action(detail=True, url_path="seats")
    def seats(self, request, pk=None):
        performance = self.get_object()
        hall = performance.theatre_hall
        booked = performance.tickets.order_by("row", "seat")
        seats = PerformanceSeatsSerializer({
            "rows": hall.rows,
            "seats_in_row": hall.seats_in_row,
            "booked_seats": booked,
        })
        return Response(seats.data)


class ReservationViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = ReservationSerializer

    @extend_schema(
        description=(
            "Book one or more seats for the signed-in visitor. "
            "The reservation is rejected if any seat is invalid or already booked."
        ),
        responses={
            201: ReservationSerializer,
            400: OpenApiResponse(
                description=(
                    "Invalid, duplicate, or occupied seat, "
                    "or a performance that has already taken place."
                )
            ),
            403: OpenApiResponse(description="Sign-in required or CSRF validation failed."),
        },
        examples=[
            OpenApiExample(
                "Book two seats",
                value={"tickets": [
                    {"performance": 1, "row": 2, "seat": 5},
                    {"performance": 1, "row": 2, "seat": 6},
                ]},
                request_only=True,
            ),
        ],
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Reservation.objects.none()
        return (
            Reservation.objects.filter(user=self.request.user)
            .prefetch_related("tickets")
            .order_by("-created_at", "-pk")
        )

    @extend_schema(
        description=(
            "Cancel your reservation and release all of its seats. "
            "Reservations for performances that have already started cannot be cancelled."
        ),
        responses={
            204: OpenApiResponse(description="Reservation cancelled."),
            400: OpenApiResponse(
                description="The reservation includes a performance that has already started."
            ),
            403: OpenApiResponse(description="Sign-in required or CSRF validation failed."),
            404: OpenApiResponse(description="Reservation not found for the signed-in visitor."),
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        if instance.tickets.filter(performance__show_time__lte=timezone.now()).exists():
            raise ValidationError(
                "Reservations for performances that have already started cannot be cancelled."
            )
        instance.delete()
