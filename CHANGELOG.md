# Changelog

## AJR Data 4.0 — Whale (en desarrollo)

### Added

- Proyecto Django 6.1 + DRF y configuración PostgreSQL paralela.
- Snapshot inicial PostgreSQL de las tablas heredadas.
- Script de migración de datos con snapshot de solo lectura, copia por lotes, hashes y secuencias.
- JWT compatible con Haniel y actualización progresiva de hashes bcrypt.
- Rutas iniciales de auth, CMS, pedidos, postulaciones, tickets, soporte, equipo, auditoría, papelera y backup email.
- Rate limiting persistente, flood guard, outbox y worker independiente.
- Dockerfile y Compose Whale aislados de Haniel.
- Shell visual Whale, rail cerrado por defecto, navegación GENERAL, transiciones y reduced motion.
- Documentación técnica, seguridad, migración, pruebas, despliegue y rollback.

### Changed

- README actualizado a `ajrdata-4.0-whale`.
- Política de configuración: reutilizar las variables existentes sin agregar/renombrar/duplicar claves.

### Pending / release blockers

- Port completo de Agile.
- Verificación de todos los contratos y permisos.
- Tests backend en PostgreSQL.
- Build frontend y Playwright.
- Ensayo de migración de datos con copia real.
- Validación SMTP, Turnstile, Render y dominios.
- QA visual responsive/accesibilidad.
- Ensayo de rollback.

No es un release de producción ni autoriza cutover.
