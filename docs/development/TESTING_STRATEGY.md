# Estrategia de pruebas Whale

## Backend

Las pruebas se ejecutan sobre PostgreSQL. No se admite SQLite como sustituto porque el esquema y los mecanismos de concurrencia dependen de PostgreSQL.

### Checks

```bash
cd backend
python manage.py check
python manage.py check --deploy
python manage.py showmigrations
python -m pytest
```

### Suites requeridas

1. Autenticación: registro, login, JWT expirado, usuario inexistente, contraseña incorrecta.
2. Hashes: login con bcrypt legado y actualización a PBKDF2.
3. Autorización: roles y ownership horizontal/vertical.
4. Turnstile: token faltante, inválido, timeout, error del proveedor y éxito.
5. Rate limiting: límites por usuario/IP/destino y concurrencia entre réplicas.
6. IP guard: bloqueo persistente, expiración, liberación admin y encabezados confiables.
7. Pedidos: create, list, mine, status, arrepentimiento público y de cuenta.
8. Postulaciones: validaciones, Turnstile, consentimiento, estados y papelera.
9. Portfolio: style, blocks, marks, media, legacy image_url y reorder atómico.
10. Tickets: ownership, transiciones, aprobación, costo, comentarios y locks.
11. Soporte: ownership, estados, límite de mensajes consecutivos y concurrencia.
12. Auditoría: filtros, timezone Argentina, paginación y ausencia de secretos.
13. Backup email: HMAC, TTL, cooldown, reenvío, intentos, límites, dirección duplicada y reautenticación.
14. Outbox: entrega, retry, SKIP LOCKED, error SMTP, dedupe y alerta >24 h.
15. Migración: conteos, hashes, constraints, IDs, secuencias y referencias self-FK.
16. Agile: todos los endpoints y reglas antes del cutover.

## Frontend

```bash
cd frontend
npm ci
npm run build
npm run test:e2e
```

Playwright debe cubrir:

- shell y rail contraído por defecto;
- navegación GENERAL y rutas privadas;
- login/registro y sesión;
- pedidos y arrepentimiento;
- postulaciones;
- portfolio público y editor CRUD;
- tickets y soporte;
- backup email;
- auditoría, equipo y papelera;
- módulo Agile;
- tema claro/oscuro;
- reduced motion;
- responsive en móvil/tablet/escritorio.

## Integración

- Ejecutar contra una copia anonimizada y reciente de la base Haniel.
- Comparar request/response entre FastAPI y Django con los mismos datos.
- No usar mocks para SMTP/Turnstile en pruebas de aceptación; se permiten dobles solo en tests unitarios aislados y nunca como evidencia de integración real.
- Medir consultas N+1 y tiempos de endpoints.
- Ejecutar pruebas de carga sobre login, listados, outbox y rate limit.

## Evidencia

Cada gate debe guardar:

- comando exacto;
- fecha y entorno;
- resultado;
- logs relevantes sin secretos/PII;
- versión de commit;
- incidencias abiertas.

Una suite no ejecutada se marca `PENDIENTE`, nunca `PASS`.
