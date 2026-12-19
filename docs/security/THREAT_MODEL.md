# Threat model — Whale

| Amenaza | Control implementado/inicial | Riesgo residual / prueba pendiente |
|---|---|---|
| Escalada de rol en registro | Rol `USER` asignado por servidor; serializer no expone role | Tests de fuzzing y concurrencia |
| Acceso horizontal a pedidos/tickets | Querysets por propietario + permisos | Pruebas IDOR por todos los endpoints |
| Robo/replay de JWT | HS256, expiración, secreto robusto | No hay revocación inmediata; conservar limitación heredada y evaluar estrategia futura sin romper contratos |
| Password spraying | Rate limit persistente y lock por IP | Prueba distribuida multi-réplica |
| Enumeración por login | Mensaje genérico y hash dummy | Comparación temporal automatizada |
| IP spoofing | Solo `CF-Connecting-IP` en perímetro Render validado; fallback REMOTE_ADDR | Verificar comportamiento exacto del entorno final |
| Bypass de Turnstile | Verificación server-side y fail-closed en producción | Pruebas con hostname/secret de staging |
| Abuso de formularios | Rate limit, honeypot y Turnstile en formularios públicos | Pruebas de carga/automatización |
| Código de backup interceptado | TTL, nonce, HMAC, intentos, cooldown y reauth | SMTP real, entregabilidad y revisión externa |
| Reutilización de código | Desafío de un solo uso, eliminación tras éxito | Tests concurrentes |
| Filtración de secretos | No se devuelven ni registran | Revisión de logs y proveedor de correo |
| Outbox duplicado | Dedupe key y locks | Entrega al menos una vez, posible duplicado si commit falla tras aceptación SMTP |
| Pérdida de datos | Snapshot, transacción, conteos y hashes | Ensayo real y reconciliación de escrituras |
| Borrado accidental | Soft delete y papelera | Purga irreversible tras retención; backup obligatorio |
| XSS en contenido portfolio | Serializers y CSP inicial | Sanitización/rendering del frontend y revisión de HTML/URLs |
| CSRF | JWT Bearer y sin SessionAuthentication | Revisar si se incorporan cookies en el futuro |
| Host header poisoning | ALLOWED_HOSTS | Agregar dominio exacto y probar Render/custom domain |
| Caída de SMTP | Outbox, backoff y alertas | SMTP no validado en esta entrega |
| Agilidad no portada | Cutover bloqueado | Completar router Agile y regresión |

## Activos críticos

- Credenciales y hashes de usuarios.
- `SECRET_KEY` y secreto HMAC de backup email.
- Tokens JWT.
- Datos personales de pedidos y postulantes.
- Conversaciones de soporte y tickets.
- Auditoría y registros de IP.
- Base PostgreSQL y archivos/URLs de medios.

## Límites de confianza

- Browser: no confiable.
- API: valida toda entrada.
- PostgreSQL: perímetro privado; acceso solo desde servicios autorizados.
- Cloudflare/Render edge: proxy confiable solo en el despliegue documentado.
- SMTP: proveedor externo; no se asume entregabilidad.
- Worker: servicio con permisos mínimos para leer outbox y enviar correo.
