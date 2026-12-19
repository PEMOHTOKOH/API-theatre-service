from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import serializers

from theatre.models import Actor, Genre, Performance, Play, Reservation, TheatreHall, Ticket


class ActorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Actor
        fields = ("id", "first_name", "last_name")


class GenreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Genre
        fields = ("id", "name")


class PlaySerializer(serializers.ModelSerializer):
    actors = ActorSerializer(many=True)
    genres = GenreSerializer(many=True)

    class Meta:
        model = Play
        fields = ("id", "title", "description", "actors", "genres")


class TheatreHallSerializer(serializers.ModelSerializer):
    class Meta:
        model = TheatreHall
        fields = ("id", "name", "rows", "seats_in_row")


class PerformanceSerializer(serializers.ModelSerializer):
    play = PlaySerializer()
    theatre_hall = TheatreHallSerializer()

    class Meta:
        model = Performance
        fields = ("id", "play", "theatre_hall", "show_time")


class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ("row", "seat")


class PerformanceSeatsSerializer(serializers.Serializer):
    rows = serializers.IntegerField(min_value=1)
    seats_in_row = serializers.IntegerField(min_value=1)
    booked_seats = SeatSerializer(many=True)


class TicketSerializer(SeatSerializer):
    performance = serializers.PrimaryKeyRelatedField(
        queryset=Performance.objects.select_related("theatre_hall")
    )

    class Meta(SeatSerializer.Meta):
        fields = ("performance", "row", "seat")

    def validate(self, attrs):
        performance = attrs["performance"]
        if performance.show_time <= timezone.now():
            raise serializers.ValidationError(
                {"performance": "This performance has already taken place."}
            )
        hall = performance.theatre_hall
        errors = {}
        if attrs["row"] > hall.rows:
            errors["row"] = "This row does not exist in the theatre hall."
        if attrs["seat"] > hall.seats_in_row:
            errors["seat"] = "This seat does not exist in the selected row."
        if errors:
            raise serializers.ValidationError(errors)
        return attrs


class ReservationSerializer(serializers.ModelSerializer):
    tickets = TicketSerializer(many=True, allow_empty=False)

    class Meta:
        model = Reservation
        fields = ("id", "created_at", "tickets")

    def validate_tickets(self, tickets):
        seats = set()
        for ticket in tickets:
            seat = (ticket["performance"].pk, ticket["row"], ticket["seat"])
            if seat in seats:
                raise serializers.ValidationError("The same seat was selected twice.")
            seats.add(seat)
        return tickets

    def create(self, validated_data):
        tickets = validated_data.pop("tickets")
        try:
            with transaction.atomic():
                reservation = Reservation.objects.create(**validated_data)
                Ticket.objects.bulk_create([
                    Ticket(reservation=reservation, **ticket) for ticket in tickets
                ])
        except IntegrityError:
            if any(Ticket.objects.filter(**ticket).exists() for ticket in tickets):
                raise serializers.ValidationError(
                    {"tickets": "One or more selected seats are already booked."}
                )
            raise
        return reservation
