# Migración FastAPI → Django/DRF

## Alcance

Whale reemplaza FastAPI/SQLAlchemy como backend de destino, no como cambio cosmético. React permanece como frontend. PostgreSQL se conserva como motor de datos.

## Decisiones

| Haniel | Whale |
|---|---|
| FastAPI | Django + Django REST Framework |
| SQLAlchemy 2 | Django ORM |
| Alembic | Django migrations |
| Pydantic schemas | DRF serializers |
| FastAPI dependencies | DRF authentication/permissions y servicios |
| JWT HS256 | JWT HS256 compatible |
| bcrypt legado | Verificación bcrypt y actualización progresiva a PBKDF2 |
| BackgroundTasks/outbox | Tabla outbox + worker separado |
| Uvicorn/Gunicorn | Gunicorn WSGI Django |
| Static frontend deployment | Vite build servido por WhiteNoise en imagen integrada |

## Compatibilidad de datos

- Se conservan nombres de tablas y columnas.
- Se conservan IDs y claves foráneas.
- Los enums SQLAlchemy se representan como `VARCHAR` con validación de choices Django y constraints PostgreSQL equivalentes.
- JSON se conserva como JSONB.
- Las contraseñas bcrypt existentes no se reescriben durante la migración; se actualizan al iniciar sesión correctamente.
- El código de migración difiere de la migración de esquema: el script de datos no borra la fuente.

## Implementado inicialmente

- App Django `whale` y proyecto `whale_config`.
- Modelos sobre las tablas heredadas.
- Snapshot SQL PostgreSQL.
- JWT y roles.
- Serializers y viewsets para dominios públicos/comerciales principales.
- IP guard y rate limits persistentes.
- Auditoría, backup email y outbox.
- Contenedor Docker paralelo.

## Pendiente

- Portar el router Agile completo.
- Verificar cada ruta y schema frente a FastAPI.
- Confirmar contratos de paginación y errores.
- Confirmar todos los endpoints administrativos y tareas.
- Ejecutar pruebas de regresión reales.
- Validar SMTP/Turnstile.
- Migrar una copia real y reconciliar datos externos.

## Reglas

- No apagar FastAPI por el hecho de que Django arranque.
- No retirar dependencias o routers legacy antes de tener equivalentes.
- No reescribir la API frontend para ocultar endpoints ausentes.
- No usar mocks para declarar una migración funcional.
- No hacer cutover con Agile incompleto.
