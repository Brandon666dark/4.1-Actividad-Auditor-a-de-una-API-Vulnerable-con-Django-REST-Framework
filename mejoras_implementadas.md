# Mejoras de seguridad implementadas — API TaskFlow (Django REST Framework)

## 1. Autenticación
- Se sustituyó `AllowAny` global por `IsAuthenticated` como permiso por defecto (`DEFAULT_PERMISSION_CLASSES`), aplicando el principio de *deny by default*.
- Se agregó `TokenAuthentication` (alternativamente JWT con `simplejwt`) para que los endpoints exijan credenciales válidas.
- El endpoint de registro (`/api/register/`) sigue siendo público (`AllowAny`), ya que un usuario no autenticado necesita poder crear su cuenta, pero ahora solo expone la acción `create`.

## 2. Autorización
- Se crearon permisos de nivel de objeto (`IsProjectOwner`, `IsTaskProjectOwnerOrAssignee`) para que solo el *owner* de un proyecto pueda modificarlo, agregar miembros o cambiar el owner, y solo el owner o el usuario asignado puedan modificar una tarea.
- `get_queryset()` se sobreescribió en `ProjectViewSet` y `TaskViewSet` para que cada usuario solo pueda listar/consultar los proyectos y tareas donde participa (evita IDOR por enumeración de IDs).

## 3. Validación de datos
- `RegisterSerializer` valida la contraseña con `validate_password()` (longitud mínima, no común, no numérica) y usa `create_user()` para almacenarla con hash, no en texto plano.
- La acción `complete` de tareas valida que `actual_hours` sea un entero no negativo antes de guardarlo.
- Las acciones personalizadas (`add_member`, `change_owner`, `assign`) validan que los parámetros requeridos existan antes de consultarlos.

## 4. Protección de endpoints (mass assignment)
- Los serializers ya no usan `fields = "__all__"`: se listan explícitamente los campos permitidos.
- Campos sensibles (`is_staff`, `is_superuser`, `password`) quedan fuera de `UserSerializer` o marcados `write_only`/`read_only`.
- `owner` de `Project` se asigna automáticamente desde `request.user` en `perform_create`, ya no se acepta del body.
- `internal_notes` y `confidential_comment` solo se serializan si quien consulta es el owner, el asignado, o staff.

## 5. Configuración segura
- `SECRET_KEY` se lee de una variable de entorno obligatoria (ya no está hardcodeada en el repo).
- `DEBUG` por defecto es `False`; se activa solo vía variable de entorno en desarrollo.
- `ALLOWED_HOSTS` restringido a una lista explícita en vez de `["*"]`.
- `CORS_ALLOW_ALL_ORIGINS` se desactivó, reemplazado por `CORS_ALLOWED_ORIGINS` con la lista de dominios del frontend real.
- Se agregó *throttling* (`AnonRateThrottle`, `UserRateThrottle`) para mitigar fuerza bruta.

## 6. Manejo de errores
- Se reemplazaron los `Model.objects.get(pk=...)` sin manejar excepción por `get_object_or_404`, que devuelve un 404 controlado en vez de un traceback 500 (relevante sobre todo mientras `DEBUG=True`).
- Con `DEBUG=False` en producción, Django ya no expone tracebacks; se añadió `LOGGING` básico para no perder visibilidad de errores.

## 7. Buenas prácticas de DRF
- `UserViewSet` se cambió a `ReadOnlyModelViewSet`: la creación de usuarios pasa exclusivamente por el flujo de registro.
- Permisos declarados también a nivel de `@action` individual, no solo a nivel de ViewSet, para que cada acción tenga el control que le corresponde.
- Contexto (`request`) pasado a los serializers para poder aplicar lógica de visibilidad condicional por usuario.

---
*Nota: la funcionalidad original (CRUD de usuarios, proyectos y tareas, más las acciones `add_member`, `change_owner`, `assign` y `complete`) se conserva íntegra; solo se restringió quién puede ejecutarla y qué datos ve cada quien.*
