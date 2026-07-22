from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    ProjectViewSet,
    RegisterViewSet,
    TaskViewSet,
    UserViewSet,
)

router = DefaultRouter()

router.register(
    "users",
    UserViewSet
)

router.register(
    "register",
    RegisterViewSet,
    basename="register"
)

router.register(
    "projects",
    ProjectViewSet
)

router.register(
    "tasks",
    TaskViewSet
)

urlpatterns = [
    path("", include(router.urls)),
]
