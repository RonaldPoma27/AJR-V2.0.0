# Arquitectura de seguridad — Whale

## 1. Identidad

- JWT HS256 compatible con Haniel.
- Tokens Bearer; no se habilita SessionAuthentication.
- Expiración del token según el contrato heredado.
- `sub` se mantiene como string.
- El servidor resuelve el usuario actual desde la base; el rol nunca se toma del token como fuente de autorización.
- Las cuentas antiguas con bcrypt se verifican y, solo tras autenticación válida, se migran a PBKDF2.

## 2. Contraseñas

- Registro y cambio de contraseña usan una política mínima de longitud, mayúscula, número y carácter especial.
- Se respeta el límite de 72 bytes para compatibilidad con bcrypt legacy.
- El login de usuario inexistente ejecuta una verificación dummy para reducir diferencias temporales.
- No se registran contraseñas ni hashes en logs.

## 3. Roles y ownership

- `USER`, `TECHNICIAN`, `ADMIN`.
- Permisos por rol en backend.
- Pedidos, tickets y soporte filtran por propietario.
- Las acciones staff se auditan.
- El usuario no puede modificar `role`, `owner_id`, `user_id`, fechas internas ni códigos de seguridad.
- La aprobación de presupuesto requiere ser el propietario y que el estado sea `WAITING_APPROVAL`.

## 4. Turnstile

- La verificación se realiza en backend contra el endpoint oficial de Cloudflare.
- Timeout y errores de red fallan cerrados en producción.
- En desarrollo local puede omitirse cuando no existe secreto.
- No se almacena el token.
- La clave pública solo se compila en frontend.

## 5. Rate limiting e IP guard

- Eventos persistidos en PostgreSQL.
- Advisory locks serializan límites entre réplicas.
- Los identificadores de sujeto se almacenan como HMAC, no como IP/email en claro en la tabla de eventos.
- El flood guard conserva la política heredada: 60 solicitudes API dentro de 60 segundos disparan un bloqueo persistente de 1 hora.
- Cinco contraseñas incorrectas consecutivas dentro de 10 minutos generan un bloqueo de login de 10 minutos; un login correcto limpia el contador previo.
- Los formularios públicos mantienen el límite heredado de 5 envíos por IP y hora por scope.
- Los bloqueos se pueden consultar/liberar desde auditoría ADMIN.
- En Render se usa `CF-Connecting-IP` validado como dirección IP solo después de verificar que el tráfico llega exclusivamente por Cloudflare y que el origen no es accesible directamente.
- Cloudflare exige autenticar el trayecto hacia el origen antes de usar ese header en controles de acceso/rate limiting; esta verificación es un gate de staging.
- No se confía en una cadena `X-Forwarded-For` arbitraria; fuera del perímetro verificado se usa `REMOTE_ADDR`.

## 6. Correo alternativo

- No es recuperación de cuenta ni bypass de autenticación.
- Código de seis dígitos generado criptográficamente.
- Digest HMAC con secreto separado de `SECRET_KEY`.
- Nonce por desafío.
- Comparación constant-time.
- TTL, cooldown, máximo de intentos y rate limits por usuario/IP/destino.
- Reautenticación con contraseña actual para solicitar, reenviar o quitar.
- Una dirección no puede pertenecer a dos cuentas.
- El desafío no se considera verificado hasta validar el código.
- El estado `recovery_available` permanece `false`.
- El secreto no se devuelve ni se registra.

## 7. Auditoría

- Login de staff, cambios de rol, cambios de estado, operaciones de portfolio, soporte, tickets, IP blocks, papelera y backup email generan eventos según la operación.
- No se registran valores de contraseñas, tokens ni códigos.
- Las fechas se filtran en timezone `America/Argentina/Buenos_Aires` y se conservan en UTC en DB.

## 8. Outbox

- La mutación y el evento se escriben en una transacción.
- Worker independiente procesa con `SKIP LOCKED`.
- Fallos reintentan con backoff.
- Eventos pendientes >24 h generan alerta en logs y se vuelven a alertar cada 6 h.
- No se marca `SENT` si el transporte lanza error.
- La entrega es al menos una vez; los consumidores deben tolerar un reintento si el proveedor aceptó el correo y falló el commit.

## 9. Transporte y despliegue

- `DEBUG=False` en staging/producción.
- `ALLOWED_HOSTS` configurado.
- HTTPS, HSTS, cookies seguras, CSP y `X-Content-Type-Options`.
- `SECURE_PROXY_SSL_HEADER` confía en el proxy de Render.
- WhiteNoise sirve estáticos; API no cae en SPA fallback.
- No se habilita CORS abierto; frontend y API se sirven en mismo origen en producción.

## 10. Límites actuales

La arquitectura y el código inicial requieren pruebas reales. No se debe afirmar cumplimiento absoluto ni auditoría externa. Agile, pruebas de penetración, pruebas de carga, revisión de dominios y SMTP real siguen pendientes.
