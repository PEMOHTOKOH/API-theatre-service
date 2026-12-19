from rest_framework.routers import DefaultRouter

from theatre import views

app_name = "theatre"
router = DefaultRouter()
router.register("actors", views.ActorViewSet)
router.register("genres", views.GenreViewSet)
router.register("plays", views.PlayViewSet)
router.register("halls", views.TheatreHallViewSet)
router.register("performances", views.PerformanceViewSet)
router.register("reservations", views.ReservationViewSet, basename="reservation")

urlpatterns = router.urls
