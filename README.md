# TaskFlow API — Versión corregida

Proyecto de la Actividad 4.1 (Vulnerabilidades en Django) ya corregido:
autenticación por token, autorización por objeto, sin mass assignment,
sin datos confidenciales expuestos, configuración segura y throttling.

## 1. Preparar entorno

```bash
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## 2. Variables de entorno (obligatorio DJANGO_SECRET_KEY)

```bash
export DJANGO_SECRET_KEY="genera-una-clave-larga-aleatoria"
export DJANGO_DEBUG=True                     # solo en desarrollo
export DJANGO_ALLOWED_HOSTS="127.0.0.1,localhost"
export DJANGO_CORS_ALLOWED_ORIGINS="http://localhost:3000"
```

En Windows PowerShell: `$env:DJANGO_SECRET_KEY="..."`

## 3. Migraciones y superusuario

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

## 4. Levantar servidor

```bash
python manage.py runserver
```

## 5. Flujo de autenticación (nuevo respecto al original)

1. `POST /api/register/` — crea el usuario (público).
2. `POST /api/login/` — devuelve `{"token": "..."}`.
3. En cada request subsecuente, agregar el header:
   `Authorization: Token <token>`

## 6. Endpoints

| Método | Endpoint | Auth | Notas |
|---|---|---|---|
| POST | `/api/register/` | pública | crea usuario |
| POST | `/api/login/` | pública | devuelve token |
| GET | `/api/users/` | requerida | solo lectura |
| GET/POST | `/api/projects/` | requerida | ve/crea solo lo propio |
| PUT/PATCH/DELETE | `/api/projects/{id}/` | owner | |
| POST | `/api/projects/{id}/add_member/` | owner | |
| POST | `/api/projects/{id}/change_owner/` | owner | |
| GET/POST | `/api/tasks/` | requerida | |
| PUT/PATCH/DELETE | `/api/tasks/{id}/` | owner o asignado | |
| POST | `/api/tasks/{id}/assign/` | owner o asignado | |
| POST | `/api/tasks/{id}/complete/` | owner o asignado | |
| * | `/admin/` | superuser | Django Admin |

## 7. Diferencias clave vs. la versión vulnerable

Ver `mejoras_implementadas.md` para el detalle completo de cada corrección
(autenticación, autorización, validación, protección de endpoints,
configuración segura, manejo de errores, buenas prácticas DRF).
