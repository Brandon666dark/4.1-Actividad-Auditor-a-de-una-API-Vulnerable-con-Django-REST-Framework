from rest_framework import permissions


class IsProjectOwner(permissions.BasePermission):
    """
    Solo el owner del proyecto puede: agregar miembros, cambiar owner,
    editar o borrar el proyecto. Lectura permitida a owner y miembros.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return request.user == obj.owner or request.user in obj.members.all()
        return request.user == obj.owner


class IsTaskProjectOwnerOrAssignee(permissions.BasePermission):
    """
    Solo el owner del proyecto de la tarea, o el usuario asignado a la
    tarea, pueden modificarla (assign/complete/editar/borrar).
    Lectura permitida a cualquier miembro del proyecto.
    """

    def has_object_permission(self, request, view, obj):
        is_member = request.user in obj.project.members.all()
        is_owner = request.user == obj.project.owner
        is_assignee = request.user == obj.assigned_to

        if request.method in permissions.SAFE_METHODS:
            return is_owner or is_member or is_assignee
        return is_owner or is_assignee
