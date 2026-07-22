from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import Project, Task


class UserSerializer(serializers.ModelSerializer):
    """
    VULNERABILIDAD ORIGINAL: fields = "__all__" exponía password (hash),
    is_staff, is_superuser, is_active, etc. a cualquier cliente y permitía
    mass assignment (mandar is_superuser=True al crear/editar).

    CORRECCIÓN: se listan explícitamente los campos permitidos y los
    sensibles se marcan read_only o se excluyen por completo.
    """

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "email",
            "first_name",
            "last_name",
            "is_active",
            "date_joined",
        ]
        read_only_fields = ["id", "is_active", "date_joined"]


class RegisterSerializer(serializers.ModelSerializer):
    """
    VULNERABILIDAD ORIGINAL:
      - fields = "__all__" permitía mandar is_staff/is_superuser al registrarse
        (escalación de privilegios).
      - create() llamaba a User.objects.create(**validated_data), guardando
        la contraseña EN TEXTO PLANO.

    CORRECCIÓN:
      - password es write_only y se valida con las reglas de Django
        (longitud mínima, no común, no solo numérica, etc.).
      - Solo se aceptan username/email/password del cliente.
      - Se usa create_user() para que Django haga el hash correctamente.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )


class ProjectSerializer(serializers.ModelSerializer):
    """
    VULNERABILIDAD ORIGINAL: fields = "__all__" exponía internal_notes
    (campo pensado como confidencial/interno) a cualquier consumidor de
    la API, autenticado o no.

    CORRECCIÓN:
      - owner es read_only: se asigna automáticamente al usuario
        autenticado que crea el proyecto (antes se podía mandar cualquier
        owner_id en el body).
      - internal_notes solo se incluye si el usuario que hace la petición
        es el owner (o staff); en cualquier otro caso se oculta.
    """

    internal_notes = serializers.SerializerMethodField()

    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "description",
            "owner",
            "members",
            "budget",
            "internal_notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "owner", "created_at", "updated_at"]

    def get_internal_notes(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            if request.user.is_staff or request.user == obj.owner:
                return obj.internal_notes
        return None


class TaskSerializer(serializers.ModelSerializer):
    """
    Misma idea que ProjectSerializer: confidential_comment solo visible
    para el owner del proyecto, el usuario asignado, o staff.
    """

    confidential_comment = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "project",
            "assigned_to",
            "status",
            "estimated_hours",
            "actual_hours",
            "confidential_comment",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def get_confidential_comment(self, obj):
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            allowed = (
                request.user.is_staff
                or request.user == obj.project.owner
                or request.user == obj.assigned_to
            )
            if allowed:
                return obj.confidential_comment
        return None
