# Plan de implementación — AJR Data 4.0 Whale

## Objetivo

Completar la transición desde Haniel (FastAPI/SQLAlchemy) a Whale (Django/DRF) sin pérdida de datos ni funcionalidades, y evolucionar el frontend en paralelo. La versión solo se considera lista cuando todos los gates de backend, frontend, datos, seguridad y despliegue están aprobados.

## Estado de esta entrega

### Implementado en código (sin validación runtime todavía)

- Proyecto Django y configuración PostgreSQL.
- JWT HS256 compatible con el contrato anterior.
- Compatibilidad de autenticación con hashes bcrypt existentes y actualización a PBKDF2 al autenticar correctamente.
- Roles USER/TECHNICIAN/ADMIN.
- Turnstile server-side.
- Rate limiting persistente y flood guard con PostgreSQL.
- CRUD inicial de servicios, portfolio, blog y partners.
- Pedidos, arrepentimiento, postulaciones, tickets y soporte.
- Auditoría, IP blocks, papelera y restore.
- Correo alternativo con HMAC, expiración, intentos, cooldown y rate limits.
- Outbox y worker independiente.
- Migración PostgreSQL inicial y script de copia/validación.
- Shell frontend Whale, rail cerrado por defecto, navegación GENERAL, auth card y transiciones con reduced motion.
- Documentación principal y matriz de contratos.

### Pendiente / bloqueante

- Portar el router Agile completo y sus operaciones asociadas.
- Revisar todas las diferencias de contratos contra FastAPI y frontend.
- Ejecutar Django checks y tests en PostgreSQL real.
- Ejecutar build TypeScript/Vite y Playwright.
- Ejecutar pruebas responsive y accesibilidad manual.
- Probar el outbox contra el transporte de correo real.
- Validar Turnstile con secretos/host de staging.
- Ensayar la migración de datos con una copia reciente de Haniel.
- Ensayar rollback y cutover.
- Revisar dominio/ALLOWED_HOSTS y configuración de Render.

## Fases y gates

### Fase 0 — Congelación de contratos

- Inventariar todos los routers FastAPI, schemas Pydantic, modelos, dependencias y llamadas frontend.
- Crear matriz ruta por ruta.
- Registrar códigos HTTP, errores, filtros, orden, paginación y roles.
- No eliminar ni renombrar rutas antes de contar con equivalencia.

**Gate:** 100% de rutas clasificadas y dueños funcionales identificados.

### Fase 1 — Base Django y PostgreSQL

- Settings fail-closed.
- Conexión PostgreSQL mediante la URL existente.
- Custom User unmanaged sobre la tabla actual.
- Snapshot SQL del esquema.
- Migraciones Django internas.
- Health endpoint.

**Gate:** `manage.py check`, `migrate`, introspección de tablas, constraints, índices y secuencias sobre base limpia.

### Fase 2 — Identidad y seguridad

- JWT compatible.
- Bcrypt legacy y rehash.
- Registro, login, perfil, cambio de contraseña y email.
- Roles y ownership.
- Turnstile.
- IP guard, rate limiting, auditoría.
- Backup email.

**Gate:** tests de abuso, autorización horizontal/vertical, brute force, token expirado, password hash legacy y fallos de Turnstile.

### Fase 3 — Dominio público y comercial

- Services, Portfolio, Blog, Partners.
- Orders, arrepentimiento y postulaciones.
- Medios, bloques, estilos, estados y paginación.
- Outbox transaccional.

**Gate:** todos los formularios, listados y editores frontend pasan tests de contrato.

### Fase 4 — Tickets y soporte

- Tickets, estados, presupuesto, aprobación y comentarios.
- Support tickets, mensajes, ownership y límite de mensajes consecutivos.
- Auditoría de mutaciones staff.

**Gate:** concurrencia, permisos por propietario, transiciones y flujos completos.

### Fase 5 — Agile (bloqueante)

- Portar todos los endpoints, schemas, servicios, filtros, paginación, import/export, historial y comentarios.
- Preservar reglas de dependencias, sprints, miembros, roles y permisos.
- Portar prompts/plantillas si están conectados a rutas o pantallas.

**Gate:** matriz Agile completa y tests equivalentes. No usar mocks ni eliminar funcionalidades.

### Fase 6 — Frontend Whale

- Tokens visuales claros/oscuros.
- Shell y navegación GENERAL.
- Responsive, auth, cuenta, seguridad, admin y portfolio.
- Chat solo con sesión.
- Transiciones, reduced motion y accesibilidad.

**Gate:** build, TypeScript, Playwright, QA desktop/tablet/mobile y contraste WCAG.

### Fase 7 — Migración de datos

- Congelar escrituras.
- Snapshot Repeatable Read del origen.
- Copia por lotes a DB destino vacía.
- Verificación de conteos y hashes por tabla.
- Secuencias y constraints.
- Reconciliación de outbox y datos externos.

**Gate:** cero diferencias no explicadas y evidencia archivada.

### Fase 8 — Staging, cutover y rollback

- Deploy paralelo.
- Smoke tests y pruebas de carga.
- Ventana de solo lectura.
- Cutover DNS/service.
- Observación y rollback ensayado.

**Gate:** aprobación explícita del propietario; no se automatiza el cambio de producción desde este artefacto.

## Reglas de ejecución

- Una fase no se cierra por haber escrito código: requiere tests ejecutados y evidencia.
- No afirmar que una prueba pasó si no se ejecutó.
- No usar mocks para reemplazar integraciones reales en producción.
- No tocar el despliegue activo Haniel durante el trabajo paralelo.
- No modificar ni duplicar variables ENV existentes.
- Mantener los documentos sincronizados con el estado real del repositorio.
