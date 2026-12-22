from django.urls import path
from .views import overview, session
urlpatterns = [
    path("session/", session, name="admin-session"),
    path("overview/", overview, name="admin-overview"),
]
