# Política de configuración y variables de entorno

## Instrucción del propietario

El propietario comunicó los nombres de las variables con las que opera actualmente, sin compartir valores. Esa información se utiliza únicamente como contexto para mantener compatibilidad.

**Este documento no vuelve a enumerar esos nombres y no autoriza a agregarlos, duplicarlos, renombrarlos ni crear alias.** No se deben editar `.env`, secretos de Render ni valores de despliegue como parte de la migración documental.

## Reglas obligatorias

1. No crear variables nuevas de aplicación.
2. No renombrar variables existentes.
3. No copiar valores secretos a código, Markdown, logs, reportes ni artefactos.
4. No generar `.env.example` con nombres o valores nuevos.
5. Reutilizar la configuración actual y mapearla internamente desde Django cuando corresponda.
6. Si un requisito no puede satisfacerse con la configuración existente, detenerse y documentar la incompatibilidad; no inventar una clave.
7. `GET`, `POST` y `DELETE` son métodos HTTP, no variables ENV.
8. La clave pública de Turnstile se usa solo en build frontend; el secreto permanece exclusivamente en backend.
9. La clave de firma de JWT/Django y el secreto HMAC del código de correo alternativo deben seguir siendo secretos independientes.

## Mapeo interno

- La conexión PostgreSQL reutiliza la variable de conexión ya existente; Whale no introduce un alias.
- El selector de entorno reutiliza la clave actual y falla ante valores desconocidos.
- La clave de firma de Django/JWT reutiliza el secreto principal existente; en entornos no locales se exige longitud mínima.
- La verificación server-side de Turnstile utiliza el secreto privado existente; su ausencia falla cerrada en producción.
- La clave pública de Turnstile se reutiliza solo durante el build frontend.
- Los campos existentes de bootstrap administrativo se reutilizan de forma idempotente; no se reescribe la contraseña en cada arranque.
- Los límites, TTL, cooldown, retención y secreto HMAC del correo alternativo reutilizan exclusivamente las claves actuales.

Este mapeo describe el uso de claves ya existentes; no crea claves adicionales ni duplica su inventario.

## Métodos HTTP

Los verbos HTTP se definen en los contratos de `docs/architecture/API_CONTRACTS.md` y en las rutas DRF. Nunca se guardan como variables de entorno.
