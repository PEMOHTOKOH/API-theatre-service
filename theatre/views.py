from rest_framework import mixins, permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Actor, Genre, Performance, Play, Reservation, TheatreHall
from .serializers import (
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
    viewsets.GenericViewSet,
):
    permission_classes = (permissions.IsAuthenticated,)
    serializer_class = ReservationSerializer

    def get_queryset(self):
        return (
            Reservation.objects.filter(user=self.request.user)
            .prefetch_related("tickets")
            .order_by("-created_at", "-pk")
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
