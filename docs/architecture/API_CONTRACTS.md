# Contratos API — matriz de migración

## Convenciones

- Prefijo: `/api`.
- JSON como formato de request/response.
- JWT Bearer en endpoints autenticados.
- Sin sesión Django ni autenticación por cookie.
- El backend decide roles, ownership y estados.
- Los listados paginados usan `{ total, items, counts }` cuando Haniel/frontend ya lo esperan.

## Rutas portadas inicialmente

| Área | Rutas Whale | Acceso | Estado |
|---|---|---|---|
| Salud | `GET /health` | Público | Implementada |
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` | Público/JWT | Implementada |
| Usuario | `PATCH /users/me`, `PATCH /users/me/password`, `PATCH /users/me/email` | JWT | Implementada |
| Servicios | `/services`, `/services/{id}` | Lectura pública; escritura ADMIN | Implementada |
| Portfolio | `/portfolio`, `/portfolio/{id}`, `POST /portfolio/reorder` | Lectura pública; escritura staff | Implementada inicialmente; requiere E2E |
| Blog | `/blog`, `/blog/{id}` | Lectura pública; escritura ADMIN | Implementada |
| Partners | `/partners`, `/partners/{id}` | Lectura pública; escritura ADMIN | Implementada |
| Pedidos | `/orders`, `/orders/{id}`, `/orders/mine`, `POST /orders`, `PATCH /orders/{id}`, `DELETE /orders/{id}` | JWT/roles | Implementada inicialmente |
| Arrepentimiento | `POST /orders/arrepentimiento`, `POST /orders/{id}/arrepentimiento`, alias `POST /orders/regret` | Público/JWT | Implementada inicialmente; requiere validar UX/contrato |
| Postulaciones | `/applications`, `/applications/{id}` | Crear público; lectura staff | Implementada inicialmente |
| Tickets | `/tickets`, `/tickets/{id}`, `PATCH /tickets/{id}/status`, `POST /tickets/{id}/approve`, `POST /tickets/{id}/comments` | JWT/roles | Implementada inicialmente |
| Soporte | `/support/tickets`, `/support/tickets/mine`, `/support/tickets/{id}`, `/support/tickets/{id}/messages` | JWT/roles | Implementada inicialmente |
| Equipo | `GET/POST /team/technicians`, `DELETE /team/technicians/{user_id}` | Staff/ADMIN | Implementada |
| Auditoría | `GET /audit/logs`, `/audit/filters`, `/audit/blocks`, `DELETE /audit/blocks/{ip}` | ADMIN | Implementada inicialmente |
| Papelera | `GET /trash`, `POST /trash/{kind}/{id}/restore` | ADMIN | Implementada inicialmente |
| Correo alternativo | `GET/DELETE /security/backup-email`, `POST /security/backup-email/request`, `/verify`, `/resend` | JWT | Implementada inicialmente; requiere SMTP y pruebas de seguridad |

## Rutas bloqueantes no portadas

### Agile

El router `backend/app/api/routers/agile.py` de Haniel contiene el módulo de proyectos, miembros, sprints, work items, dependencias, comentarios, historial, asignaciones, estados, importación/exportación y operaciones de planificación. El modelo y las tablas están preservados, pero **no se implementó aún el equivalente Django**.

Hasta portar y probar todos los endpoints Agile, el cutover completo está bloqueado. No se deben reemplazar estas rutas con respuestas vacías, mocks ni placeholders.

### Otros contratos por verificar

- Contratos exactos de error y códigos HTTP en todos los endpoints.
- Campos opcionales, orden de serialización y formatos de fechas.
- Compatibilidad de `Portfolio` con medios, bloques y datos históricos.
- Semántica de filtros y paginación contra cada pantalla real.
- Envíos SMTP y reintentos del outbox.
- Flujos de seguridad con Turnstile real.
- Contratos no cubiertos por los tests iniciales.

## Contratos sensibles

- Registro ignora/rechaza cualquier intento de asignar rol privilegiado; el servidor crea `USER`.
- `user_id`, `owner_id`, `created_at`, `deleted_at`, `regret_code` y campos equivalentes no son asignables por el cliente.
- El cliente solo puede aprobar su propio presupuesto y únicamente desde `WAITING_APPROVAL`.
- El personal no puede aprobar un presupuesto en nombre del cliente.
- El estado de pedido solo puede cambiarse por staff.
- La papelera es soft-delete y la purga es definitiva tras el período configurado en el código/plan.
- La ruta pública de arrepentimiento verifica email, rate limit, honeypot y Turnstile; no revela si un pedido ajeno existe.
- El correo alternativo no constituye un mecanismo de recuperación de cuenta.

## Gate de equivalencia

Una ruta se considera portada solo cuando existe:

1. Ruta Django equivalente.
2. Serializer/validación equivalente.
3. Permisos y ownership equivalentes.
4. Respuesta y códigos HTTP contrastados.
5. Test de integración.
6. Prueba desde el frontend real.
