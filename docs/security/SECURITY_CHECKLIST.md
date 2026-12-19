# Checklist de seguridad Whale

## Antes de staging

- [ ] `DEBUG=False` y `ENVIRONMENT` válido.
- [ ] `SECRET_KEY` fuerte y privada.
- [ ] Secreto HMAC backup email independiente y suficientemente largo.
- [ ] `DATABASE_URL` apunta a PostgreSQL Whale separado.
- [ ] `ALLOWED_HOSTS` contiene host final correcto.
- [ ] HTTPS y proxy SSL validados.
- [ ] Turnstile site key/secret y hostname coinciden.
- [ ] El transporte de correo existente está operativo.
- [ ] No hay secretos en logs, repositorio ni artefactos.
- [ ] `.env` no fue modificado ni duplicado.

## Autenticación/autorización

- [ ] Registro no acepta rol enviado por cliente.
- [ ] JWT expira y valida firma/subject.
- [ ] Hash bcrypt legacy verifica y se actualiza solo tras login válido.
- [ ] Password policy aplica en registro/cambio.
- [ ] Todos los endpoints privados requieren JWT.
- [ ] Todos los objetos filtran por owner.
- [ ] Solo ADMIN administra equipo/auditoría/papelera/bloqueos.
- [ ] TECHNICIAN no puede realizar operaciones exclusivas ADMIN.

## Abuso y datos

- [ ] Rate limits compartidos entre réplicas.
- [ ] IP de cliente resuelta solo desde proxy confiable.
- [ ] Turnstile falla cerrado en producción.
- [ ] Honeypot no crea registros reales.
- [ ] Códigos de backup se guardan como HMAC, no en claro.
- [ ] Outbox no pierde eventos ante fallo SMTP.
- [ ] Auditoría no almacena contraseñas, tokens ni códigos.
- [ ] Soft delete y restore comprobados.
- [ ] Purga y backups comprobados.

## Migración

- [ ] Origen respaldado.
- [ ] Origen congelado durante snapshot/copia.
- [ ] Destino vacío.
- [ ] Conteos y hashes coinciden.
- [ ] FK, índices, constraints y secuencias validados.
- [ ] Agile portado y probado.
- [ ] Rollback ensayado.

## Release

- [ ] `manage.py check --deploy` sin warnings críticos.
- [ ] Backend tests PostgreSQL PASS.
- [ ] Frontend build PASS.
- [ ] Playwright desktop/mobile PASS.
- [ ] Pruebas de carga y concurrencia PASS.
- [ ] SMTP/Turnstile reales PASS.
- [ ] Aprobación explícita del propietario.
