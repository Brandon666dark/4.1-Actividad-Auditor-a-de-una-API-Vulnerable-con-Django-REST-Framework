from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import Project, Task
from .permissions import IsProjectOwner, IsTaskProjectOwnerOrAssignee
from .serializers import (
    ProjectSerializer,
    RegisterSerializer,
    TaskSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    """
    VULNERABILIDAD ORIGINAL: ModelViewSet + AllowAny = cualquiera podía
    listar, crear, editar o borrar usuarios sin autenticarse.

    CORRECCIÓN:
      - Solo lectura (ReadOnlyModelViewSet): la creación de usuarios se
        hace exclusivamente por /api/register/.
      - Requiere autenticación para consultar la lista/datos de usuarios.
    """

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]


class RegisterViewSet(mixins.CreateModelMixin, viewsets.GenericViewSet):
    """
    VULNERABILIDAD ORIGINAL: ModelViewSet completo (permitía GET/PUT/DELETE
    sobre /api/register/, exponiendo y permitiendo editar/borrar cualquier
    usuario sin autenticación).

    CORRECCIÓN: solo se expone la acción "create" (POST), que es la única
    operación que tiene sentido para un endpoint de registro. AllowAny es
    correcto aquí porque un usuario no autenticado necesita poder
    registrarse.
    """

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class ProjectViewSet(viewsets.ModelViewSet):
    """
    VULNERABILIDAD ORIGINAL: AllowAny en todo el ViewSet + add_member y
    change_owner sin ningún control -> cualquiera podía manipular
    cualquier proyecto (IDOR / Broken Object Level Authorization).

    CORRECCIÓN:
      - Requiere autenticación para todo.
      - IsProjectOwner controla quién puede modificar cada proyecto.
      - owner se asigna automáticamente al crear (perform_create), no se
        acepta del body.
      - Uso de get_object_or_404 en vez de .get() para no filtrar
        tracebacks con DEBUG=True.
    """

    queryset = Project.objects.all()
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated, IsProjectOwner]

    def get_serializer_context(self):
        return {"request": self.request}

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def get_queryset(self):
        # Un usuario solo ve proyectos donde es owner o miembro
        # (evita enumeración de proyectos ajenos vía /api/projects/).
        user = self.request.user
        if user.is_staff:
            return Project.objects.all()
        return Project.objects.filter(owner=user) | Project.objects.filter(
            members=user
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsProjectOwner])
    def add_member(self, request, pk=None):
        project = get_object_or_404(Project, pk=pk)
        self.check_object_permissions(request, project)

        user_id = request.data.get("user_id")
        if not user_id:
            return Response(
                {"detail": "user_id es requerido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = get_object_or_404(User, pk=user_id)
        project.members.add(user)

        return Response(
            {
                "message": "Member added.",
                "project": ProjectSerializer(project, context={"request": request}).data,
            },
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"], permission_classes=[IsAuthenticated, IsProjectOwner])
    def change_owner(self, request, pk=None):
        project = get_object_or_404(Project, pk=pk)
        self.check_object_permissions(request, project)

        new_owner_id = request.data.get("owner")
        if not new_owner_id:
            return Response(
                {"detail": "owner es requerido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        new_owner = get_object_or_404(User, pk=new_owner_id)
        project.owner = new_owner
        project.save()

        return Response(
            ProjectSerializer(project, context={"request": request}).data
        )


class TaskViewSet(viewsets.ModelViewSet):
    """
    VULNERABILIDAD ORIGINAL: AllowAny + assign/complete sin control ->
    cualquiera podía reasignar o marcar como completada cualquier tarea,
    y actual_hours se guardaba sin validar tipo/rango.

    CORRECCIÓN:
      - Requiere autenticación.
      - IsTaskProjectOwnerOrAssignee limita quién puede modificar.
      - Validación básica de actual_hours.
      - get_object_or_404 en vez de .get() sin manejar excepciones.
    """

    queryset = Task.objects.all()
    serializer_class = TaskSerializer
    permission_classes = [IsAuthenticated, IsTaskProjectOwnerOrAssignee]

    def get_serializer_context(self):
        return {"request": self.request}

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Task.objects.all()
        return Task.objects.filter(project__owner=user) | Task.objects.filter(
            project__members=user
        ) | Task.objects.filter(assigned_to=user)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated, IsTaskProjectOwnerOrAssignee],
    )
    def assign(self, request, pk=None):
        task = get_object_or_404(Task, pk=pk)
        self.check_object_permissions(request, task)

        user_id = request.data.get("user_id")
        if not user_id:
            return Response(
                {"detail": "user_id es requerido."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = get_object_or_404(User, pk=user_id)
        # Solo se puede asignar a un miembro del proyecto o al owner.
        if user != task.project.owner and user not in task.project.members.all():
            return Response(
                {"detail": "El usuario no pertenece a este proyecto."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        task.assigned_to = user
        task.save()

        return Response(TaskSerializer(task, context={"request": request}).data)

    @action(
        detail=True,
        methods=["post"],
        permission_classes=[IsAuthenticated, IsTaskProjectOwnerOrAssignee],
    )
    def complete(self, request, pk=None):
        task = get_object_or_404(Task, pk=pk)
        self.check_object_permissions(request, task)

        actual_hours = request.data.get("actual_hours")
        if actual_hours is not None:
            try:
                actual_hours = int(actual_hours)
                if actual_hours < 0:
                    raise ValueError
            except (TypeError, ValueError):
                return Response(
                    {"detail": "actual_hours debe ser un entero positivo."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            task.actual_hours = actual_hours

        task.status = "completed"
        task.save()

        return Response(TaskSerializer(task, context={"request": request}).data)
