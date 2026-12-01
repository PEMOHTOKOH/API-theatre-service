from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="theatre:api-root"), name="theatre-root"),
    path("admin/", admin.site.urls),
    path("api/theatre/", include("theatre.urls")),
    path("api-auth/", include("rest_framework.urls")),
]
