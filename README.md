# AJR Data 4.0 — Whale

**Rama objetivo:** `ajrdata-4.0-whale`  
**Base de evolución:** AJR Data 3.6 — Haniel  
**Estado:** migración en desarrollo; no habilitada para producción ni para cutover.

AJR Data es la plataforma de presentación y operación de AJR Data: portfolio, solicitudes de proyectos, postulaciones, soporte, administración, auditoría y herramientas internas.

Whale inicia una migración arquitectónica del backend de FastAPI/SQLAlchemy a Django/DRF y una evolución visual del frontend React. El trabajo se realiza en paralelo, conservando Haniel como referencia funcional y como ruta de reversión.

> **Importante:** esta entrega incorpora una primera implementación Django funcional a nivel de código y documentación, pero todavía no equivale a una migración completa. El módulo Agile, la verificación integral de contratos, la ejecución de pruebas con PostgreSQL, el build del frontend y el ensayo de datos siguen siendo bloqueantes. No apuntes producción a Whale todavía.

## Estado de la migración

| Área | Estado | Observación |
|---|---|---|
| Django + DRF | Implementación inicial | Proyecto, configuración, autenticación JWT y rutas principales creadas. |
| PostgreSQL | Esquema inicial | Snapshot SQL de las tablas actuales; falta aplicar y validar contra una copia real. |
| Migración de datos | Herramienta creada | Copia por lotes, snapshot de solo lectura, verificación SHA-256 y secuencias; no ejecutada. |
| Autenticación | Portada inicialmente | JWT compatible, roles USER/TECHNICIAN/ADMIN y actualización progresiva de hashes bcrypt. |
| CMS / portfolio | Portado inicialmente | Servicios, portfolio, bloques, estilos y medios anidados. |
| Pedidos / postulaciones | Portados inicialmente | Listados paginados, estados, papelera y outbox. |
| Tickets / soporte | Portados inicialmente | Propiedad, transiciones y mensajes con transacciones. |
| Auditoría / IP guard | Portado inicialmente | Eventos, bloqueos persistentes y límites coordinados en PostgreSQL. |
| Correo alternativo | Portado inicialmente | Código HMAC, límites, caducidad, cooldown y auditoría; requiere transporte de correo operativo. |
| Agile | Pendiente | No se debe retirar FastAPI mientras estas rutas no estén portadas y verificadas. |
| Frontend Whale | Evolución inicial | Shell, navegación GENERAL, rail cerrado por defecto, auth y transiciones. |
| Build y E2E frontend | Pendiente de ejecución | El registro npm no respondió durante esta sesión. |
| Pruebas backend | Pendiente de ejecución | Requieren instalar dependencias y PostgreSQL. |
| Render / producción | No migrado | Haniel debe continuar siendo el despliegue activo hasta superar todos los gates. |

## Stack objetivo

### Backend Whale

- Python 3.13.
- Django 6.1.
- Django REST Framework.
- PostgreSQL.
- Django ORM.
- Migraciones Django con snapshot SQL inicial del esquema existente.
- Gunicorn + WhiteNoise.
- PyJWT para mantener el contrato JWT existente.
- Worker separado para el patrón transactional outbox y purgas.

### Frontend

- React 18.
- TypeScript.
- Vite.
- Tailwind CSS.
- React Router.
- TanStack Query.
- Axios.
- i18next.
- Lucide.
- Playwright para E2E.

No se reemplaza React por Django Templates. Django sirve la API y, en el contenedor integrado, el build estático de React.

## Estructura relevante

```text
.
├── backend/
│   ├── app/                         # FastAPI Haniel conservado como referencia
│   ├── whale/                       # Aplicación Django Whale
│   │   ├── migrations/              # Snapshot inicial PostgreSQL
│   │   ├── management/commands/     # Bootstrap admin y worker outbox
│   │   ├── security/                # JWT, Turnstile, rate limit, backup email
│   │   ├── scripts/                 # Migración de datos Haniel -> Whale
│   │   ├── middleware.py
│   │   ├── models.py
│   │   ├── serializers.py
│   │   └── views.py
│   ├── whale_config/                # Settings, URLs, WSGI/ASGI
│   ├── tests/
│   ├── manage.py
│   ├── requirements-whale.txt
│   └── requirements-whale-dev.txt
├── frontend/
│   ├── src/
│   └── tests/whale.spec.ts
├── docs/
├── Dockerfile                       # Haniel original
├── Dockerfile.whale                 # Imagen Django/React Whale
└── docker-compose.whale.yml         # Entorno Whale aislado
```

## Desarrollo local

### Requisitos

- Python 3.13.
- Node.js 22 o compatible con el lockfile.
- PostgreSQL 15+ (Whale no usa SQLite).
- Docker Desktop opcional.

### Entorno Whale aislado con Docker

1. Conservá tu `.env` actual sin agregar ni renombrar claves.
2. Verificá que las variables que ya usa el despliegue estén presentes en el entorno local.
3. Ejecutá:

```bash
docker compose -f docker-compose.whale.yml up --build
```

4. Whale queda expuesto localmente en `http://localhost:8001`.
5. El PostgreSQL local de Whale utiliza un volumen separado (`whale_pgdata`); no comparte el volumen de Haniel.

El compose local fuerza `ENVIRONMENT=development` y sobrescribe `DATABASE_URL` para apuntar al PostgreSQL aislado. No modifica tu archivo `.env`.

### Backend sin Docker

Desde `backend/`, con PostgreSQL disponible y la variable de conexión PostgreSQL existente apuntando a una base Whale vacía:

```bash
python -m pip install -r requirements-whale.txt
python manage.py migrate
python manage.py create_initial_admin
python manage.py check
python manage.py runserver 8000
```

Para ejecutar el worker en otro proceso:

```bash
python manage.py run_outbox_worker
```

No ejecutes estos comandos contra la base de producción de Haniel.

### Frontend

```bash
cd frontend
npm ci
npm run dev
```

Build y E2E:

```bash
npm run build
npm run test:e2e
```

El build de Whale reutiliza la clave pública de Turnstile ya configurada en el frontend existente.

## Migración PostgreSQL

La migración se realiza en una base Whale vacía y separada:

1. Aplicar el esquema Django Whale.
2. Congelar escrituras en Haniel durante la ventana de copia.
3. Ejecutar `backend/whale/scripts/migrate_haniel_data.py` con la URL de origen solicitada de forma interactiva y sin eco.
4. Verificar conteos, hashes por tabla y secuencias.
5. Ejecutar pruebas funcionales, de permisos y de regresión.
6. Realizar ensayo de cutover y rollback antes de producción.

El script no elimina ni modifica la base de origen. No ejecutes una migración de producción hasta completar `docs/migration/DATA_MIGRATION.md`.

## Seguridad y configuración

- No se incorporaron valores de secretos.
- No se modificó `.env` ni se agregaron claves de configuración de aplicación.
- Los nombres de variables comunicados por el propietario se trataron como contexto de compatibilidad, no como autorización para crear, renombrar o duplicar variables.
- `GET`, `POST` y `DELETE` son métodos HTTP, no variables de entorno.
- La clave de firma y el secreto HMAC de códigos de correo alternativo permanecen separados.
- El registro nunca permite asignarse roles privilegiados.
- Las acciones administrativas mutables generan auditoría dentro de la transacción cuando corresponde.
- El rate limiting usa PostgreSQL y HMAC para no guardar IPs/correos en claro en las tablas de eventos.
- En Render se utiliza `CF-Connecting-IP` solo si se verifica que todo el tráfico llega por Cloudflare y no existe bypass directo al origen; fuera de ese perímetro se utiliza `REMOTE_ADDR`.
- No se activa recuperación de cuenta mediante correo alternativo: `recovery_available` permanece `false`.

Ver `docs/security/SECURITY_ARCHITECTURE.md` y `docs/migration/ENVIRONMENT_VARIABLES.md`.

## Pruebas

Las pruebas backend requieren PostgreSQL y las dependencias de `requirements-whale-dev.txt`:

```powershell
cd backend
python -m pip install -r requirements-whale-dev.txt
$env:ENVIRONMENT = "testing"
python -m pytest
``` 

En Bash, la última parte equivale a `ENVIRONMENT=testing python -m pytest`.

Antes de aceptar Whale deben pasar, como mínimo:

- `python manage.py check --deploy` en configuración de staging.
- Suite pytest sobre PostgreSQL.
- Build TypeScript/Vite.
- Playwright E2E en desktop, tablet y mobile.
- Pruebas de contratos API contra el frontend actual.
- Pruebas de carga y concurrencia de rate limiting/outbox.
- Conteos y hashes de migración de datos.
- Ensayo documentado de rollback.

## Despliegue

Haniel sigue siendo el despliegue productivo hasta que se cierre la matriz de aceptación. Para Render, Whale requiere:

- Un Web Service con `Dockerfile.whale`.
- Un PostgreSQL separado para Whale.
- El hostname Render exacto debe agregarse a `ALLOWED_HOSTS` antes de staging; no se habilita un wildcard compartido de `onrender.com`.
- Un Background Worker con el mismo código y comando `python manage.py run_outbox_worker`.
- Las variables ya existentes compartidas según su función, sin inventar claves nuevas.
- Health check `/api/health`.
- Migraciones ejecutadas por el Web Service; el worker espera a que exista el esquema y no ejecuta migraciones en paralelo.

Ver `docs/development/DEPLOYMENT.md`.

## Documentación

- [Índice de documentación](docs/README.md)
- [Arquitectura](docs/architecture/ARCHITECTURE.md)
- [Contratos API](docs/architecture/API_CONTRACTS.md)
- [Plan de implementación](docs/development/IMPLEMENTATION_PLAN.md)
- [Rediseño frontend](docs/development/FRONTEND_REDESIGN.md)
- [Migración FastAPI → Django](docs/migration/FASTAPI_TO_DJANGO.md)
- [Migración de datos](docs/migration/DATA_MIGRATION.md)
- [Rollback](docs/migration/ROLLBACK.md)
- [Seguridad](docs/security/SECURITY_ARCHITECTURE.md)
- [Threat model](docs/security/THREAT_MODEL.md)

## Licencia

No se añadió ni se inventó una licencia. El ZIP inspeccionado no contiene un archivo `LICENSE`; confirmar la licencia/titularidad del repositorio antes de publicar o redistribuir Whale.
