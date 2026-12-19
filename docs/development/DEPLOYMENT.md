# Despliegue Whale

## Política

Whale se despliega en paralelo. Haniel continúa como servicio activo hasta que Agile, contratos, datos, frontend, seguridad y rollback estén aprobados.

## Docker local

`docker-compose.whale.yml` crea un PostgreSQL independiente y un Web Service Whale en el puerto 8001. El worker depende del health check web para evitar ejecutar migraciones en paralelo.

```bash
docker compose -f docker-compose.whale.yml up --build
```

No se comparte el volumen de base de datos de Haniel.

## Render — arquitectura objetivo

### Web Service

- Runtime: Docker.
- Dockerfile: `Dockerfile.whale`.
- Health check: `/api/health`.
- El entrypoint aplica migraciones, ejecuta bootstrap idempotente de administrador, recopila estáticos y levanta Gunicorn.
- Conectar a un PostgreSQL Whale separado.
- Reutilizar las variables existentes; no crear alias ni nombres alternativos.

### Background Worker

- Mismo repositorio/imagen.
- Start command: `python manage.py run_outbox_worker`.
- Mismas variables existentes que requiera el worker.
- No ejecutar `migrate` desde el worker; espera a que exista el esquema.

### PostgreSQL

- Base separada de Haniel.
- Backups antes de cada ensayo de migración.
- No apuntar Whale a la base de producción de Haniel.

## Configuración de proxy e IP

Whale valida `CF-Connecting-IP` como IP y lo utiliza para rate limiting solo cuando se verifica que el servicio recibe tráfico exclusivamente a través de la capa Cloudflare de Render y que no existe bypass directo al origen. Cloudflare documenta este header como IP del visitante, pero también exige autenticar el trayecto Cloudflare→origen antes de usarlo para controles de acceso o rate limiting. En staging se debe probar un intento de spoofing y comprobar que no se puede alcanzar el origen por una ruta alternativa. Si esa garantía no existe, el fallback es `REMOTE_ADDR` hasta configurar un proxy chain confiable; no se debe parsear una cadena arbitraria `X-Forwarded-For`.

Si Whale se despliega fuera de Render/Cloudflare, revisar `whale/security/client_ip.py` y configurar explícitamente el perímetro confiable antes de aceptar tráfico.

## Dominio y HTTPS

- `DEBUG=False` para staging/producción.
- `SECRET_KEY` debe tener longitud suficiente.
- `ALLOWED_HOSTS` actualmente permite solo localhost/testserver. Agregar el hostname Render exacto confirmado antes de staging; no se permite un wildcard compartido de `onrender.com`.
- HTTPS, HSTS, cookies seguras y CSP se aplican en entornos no locales.
- Confirmar que Turnstile acepta el hostname final.

## SMTP / Outbox

El worker usa el transporte de correo existente de Haniel. Si ese transporte no está configurado en el entorno actual, los eventos no se marcan como enviados: quedan pendientes, reintentan con backoff y generan alerta en logs después de 24 horas. No se inventan nuevas variables SMTP para ocultar esta dependencia.

## Cutover

1. Deploy staging.
2. Smoke tests y regresión.
3. Ventana de solo lectura en Haniel.
4. Migración de datos y verificación.
5. Reconciliación de registros creados durante la ventana.
6. Aprobación del propietario.
7. Cambio de tráfico.
8. Observación y rollback preparado.

No se incluye un cambio automático de producción en este paquete.
