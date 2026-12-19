# Migración de datos Haniel → Whale

## Objetivo

Copiar los registros PostgreSQL existentes a un esquema Whale separado, manteniendo identificadores, relaciones, timestamps, estados, hashes de contraseña, auditoría, medios y outbox.

## Requisitos previos

- Base Whale nueva y vacía.
- PostgreSQL compatible en origen y destino.
- Dependencias de `requirements.txt` y `requirements-whale.txt` instaladas.
- Backup verificable de la base origen.
- Ventana de mantenimiento: pausar escrituras en Haniel.
- Confirmar que los medios externos referenciados por URL siguen disponibles.

## Procedimiento

1. Crear base destino Whale separada.
2. Configurar `DATABASE_URL` hacia destino.
3. Ejecutar `python manage.py migrate` en backend Whale.
4. Confirmar que las tablas de negocio destino están vacías.
5. Ejecutar:

```bash
python whale/scripts/migrate_haniel_data.py
```

6. Introducir la URL de origen cuando el script la solicite. La entrada no se muestra en pantalla.
7. El script abre un snapshot de solo lectura `REPEATABLE READ` en origen.
8. Copia por lotes las tablas del inventario, preservando IDs.
9. Para `agile_work_items`, inserta temporalmente referencias de epic como NULL y las restablece tras copiar todos los work items, evitando fallos de FK autorreferencial.
10. Verifica conteo y SHA-256 canónico de cada tabla.
11. Ajusta secuencias `SERIAL`/`IDENTITY` al máximo ID copiado.
12. Escribe un reporte JSON local con conteos y hashes; no incluye secretos.

## Seguridad y no destructividad

- El script no ejecuta `DROP`, `TRUNCATE` ni `DELETE` sobre origen.
- Rechaza tablas destino no vacías.
- La copia destino corre en una transacción; ante error se revierte.
- La URL origen se solicita por `getpass`; no se guarda en el reporte.
- No copiar valores ENV ni secretos al archivo de reporte.

## Inventario

Se incluyen las tablas heredadas declaradas en el metadata SQLAlchemy de Haniel: usuarios, pedidos, postulaciones, partners, servicios, portfolio y medios, blog, tickets y comentarios/historial, soporte y mensajes, auditoría, bloqueos IP, correo alternativo y sus desafíos/rate events, outbox, prompt templates y todas las tablas Agile.

La tabla nueva `security_rate_events` es propia de Whale y comienza vacía.

## Validación posterior

- Todos los conteos coinciden.
- Todos los hashes por tabla coinciden.
- No hay FK huérfanas.
- Constraints, índices y secuencias están activos.
- Login con usuarios legacy bcrypt funciona y el hash solo se actualiza tras login válido.
- Portfolio media y JSON blocks se representan correctamente.
- Outbox pendiente se conserva y se procesa según su estado.
- Los archivos externos y URLs se verifican por separado.

## Limitación

La herramienta todavía no fue ejecutada contra una copia real de la base. Su compilación sintáctica no demuestra integridad operacional. El cutover requiere ensayo con evidencia y reconciliación de escrituras ocurridas durante la ventana.
