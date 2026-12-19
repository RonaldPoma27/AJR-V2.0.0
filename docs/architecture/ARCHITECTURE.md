# Arquitectura objetivo — AJR Data 4.0 Whale

## 1. Principios

1. Migración por equivalencia: cada ruta y comportamiento de Haniel debe tener un reemplazo comprobado antes del cutover.
2. React permanece como frontend independiente; Django expone JSON API.
3. PostgreSQL es la única base soportada en Whale, incluidos desarrollo y pruebas.
4. Los datos existentes se conservan: IDs, relaciones, estados, hashes de contraseña, auditoría, medios y fechas.
5. Los cambios sensibles se validan en el servidor y no dependen de la UI.
6. Las mutaciones administrativas y los eventos críticos se auditan.
7. Los correos se procesan mediante transactional outbox; el request web no marca como enviado un correo que no salió.
8. El worker es un proceso separado; no se lanzan tareas de larga duración desde workers HTTP.
9. La configuración existente se reutiliza; no se agregan nombres de variables por conveniencia.
10. Haniel permanece disponible como rollback hasta completar la aceptación.

## 2. Topología

```text
Browser
  └── React 18 / Vite build
       ├── rutas públicas y autenticadas
       └── /api/* ──> Django 6.1 + DRF
                       ├── JWT Authentication
                       ├── serializers / validation
                       ├── role & ownership permissions
                       ├── domain viewsets / services
                       ├── PostgreSQL
                       └── EmailOutbox
                              └── Background Worker
                                   ├── email delivery
                                   └── scheduled cleanup
```

En desarrollo, Vite puede ejecutarse aparte y usar el proxy API configurado. En el contenedor integrado, WhiteNoise sirve el build estático y Django resuelve el fallback SPA. Las rutas `/api/*` nunca deben caer en `index.html`.

## 3. Backend

- `whale_config`: configuración, URLs, WSGI y ASGI.
- `whale.models`: modelos Django que reflejan las tablas PostgreSQL existentes.
- `whale.serializers`: validación y representación de contratos JSON.
- `whale.permissions`: roles ADMIN/TECHNICIAN/USER y permisos públicos.
- `whale.authentication`: JWT HS256 compatible con Haniel.
- `whale.security`: Turnstile, IP guard, rate limits y correo alternativo.
- `whale.middleware`: flood guard persistente por IP.
- `whale.management.commands`: bootstrap de administrador y worker outbox.
- `whale/scripts`: migración de datos con verificación.

Las tablas heredadas se crean en la migración inicial mediante SQL PostgreSQL generado desde el metadata real de SQLAlchemy. Los modelos heredados se marcan `managed=False` para que Django no intente recrear un esquema divergente. Las tablas internas de Django (contenttypes/auth) sí son gestionadas por sus migraciones.

## 4. Identidad y autorización

- `USER`: acceso a sus pedidos, tickets y soporte.
- `TECHNICIAN`: acceso operativo al equipo, tickets, pedidos, postulaciones y contenido permitido.
- `ADMIN`: administración de equipo, auditoría, papelera, bloqueos y operaciones administrativas.

Nunca se acepta `role`, `user_id`, `owner_id`, estados protegidos o campos de auditoría enviados por el cliente en endpoints donde son controlados por servidor.

La autorización combina rol y propiedad del objeto. Conocer un ID no concede acceso.

## 5. Persistencia y transacciones

- PostgreSQL es requerido.
- `transaction.atomic()` protege las operaciones multi-tabla.
- `select_for_update()` serializa operaciones concurrentes sobre pedidos, tickets, soporte y desafíos.
- Rate limiting usa advisory locks y tablas persistentes para coordinar réplicas.
- El outbox guarda evento y mutación de negocio en la misma transacción.
- El worker usa `select_for_update(skip_locked=True)` para distribuir trabajo.
- La migración de datos usa un snapshot `REPEATABLE READ READ ONLY` de origen y una transacción destino.

## 6. Frontend

- React conserva rutas y contratos de Haniel.
- El shell Whale agrega tokens visuales, navegación GENERAL, rail cerrado por defecto y transiciones secuenciales.
- El chat solo se muestra cuando existe sesión autenticada.
- La preferencia de rail usa una clave nueva para que la primera sesión Whale inicie contraída sin borrar la preferencia histórica de Haniel.
- Las animaciones respetan `prefers-reduced-motion`.
- Las vistas deben probarse a 360 px, 768 px, 1024 px y escritorio.

## 7. Límites actuales

La implementación inicial todavía no porta el router Agile completo ni su conjunto de operaciones. El esquema Agile sí está preservado en el snapshot y en el migrador, pero eso no equivale a disponer de sus endpoints. El frontend no debe apuntarse a Whale en producción hasta cerrar esta brecha y ejecutar las pruebas descritas en `API_CONTRACTS.md` e `IMPLEMENTATION_PLAN.md`.
