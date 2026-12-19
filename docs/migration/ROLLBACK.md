# Rollback Whale → Haniel

## Principio

El rollback primario es volver a dirigir tráfico a Haniel, cuya base no se modifica por el proceso de copia Whale. No se considera rollback una restauración improvisada de una base ya mutada.

## Antes del cutover

- Mantener servicio y base Haniel intactos.
- Mantener backup pre-migración.
- Registrar el commit desplegado en ambos servicios.
- Confirmar acceso al despliegue anterior.
- Mantener configuración y variables de Haniel sin cambios.

## Durante el cutover

1. Pausar escrituras en Haniel.
2. Ejecutar copia y verificación.
3. Ejecutar smoke tests en Whale.
4. No habilitar escrituras hasta aprobar todos los gates.
5. Si falla cualquier gate, mantener o restaurar tráfico a Haniel.

## Después de habilitar Whale

Si ya hubo escrituras en Whale, no se debe redirigir tráfico a Haniel sin reconciliar esas escrituras. Procedimiento:

1. Activar mantenimiento/solo lectura en Whale.
2. Exportar los registros nuevos/modificados desde el último checkpoint.
3. Determinar si pueden aplicarse a Haniel sin conflicto de IDs, estados o relaciones.
4. Si la reconciliación no es segura, mantener Whale en mantenimiento y recuperar desde backup siguiendo un plan aprobado.
5. Cambiar tráfico a Haniel solo con evidencia de consistencia.

## Prohibiciones

- No borrar la base Whale para “volver atrás” sin backup.
- No ejecutar migraciones inversas destructivas en la base origen.
- No asumir que un cambio DNS revierte escrituras.
- No afirmar rollback completo hasta reconciliar pedidos, postulaciones, soporte, auditoría y outbox creados durante el período Whale.

## Ensayo requerido

El equipo debe simular un fallo en staging después de una escritura de prueba y demostrar cómo se conserva/reconcilia antes de aprobar producción.
