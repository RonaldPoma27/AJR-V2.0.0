# Frontend Whale — especificación visual y estado

## Dirección visual

Whale continúa la identidad Dark Premium Tech de AJR Data, con una presentación más limpia, consistente y madura. No debe convertirse en una UI genérica ni en una interfaz saturada de tarjetas.

- Fondo oscuro principal y superficies diferenciadas.
- Acentos cian/azul/violeta usados con moderación.
- Tipografía Space Grotesk para marca/títulos e Inter para interfaz cuando estén empaquetadas localmente.
- Bordes sutiles, foco visible y elevación moderada.
- Bento portfolio como lenguaje visual, con composición asimétrica controlada.
- Sin glass navbar/paneles como efecto dominante.
- Sin partículas que comprometan legibilidad o rendimiento.

## Shell y navegación

- Sidebar flotante/rail contraído por defecto en escritorio.
- La preferencia Whale usa una clave de almacenamiento nueva, para no heredar una expansión persistida en Haniel.
- Grupo principal rotulado `GENERAL` y navegación por secciones.
- Drawer móvil cerrado por defecto y accesible por botón.
- Navegación de cuenta, seguridad y administración separada de las secciones públicas.
- Chat visible únicamente con sesión autenticada.

## Transiciones

- Contenedor de ruta con key por pathname.
- Entrada desde la izquierda y stagger secuencial de los hijos.
- Duración moderada; no bloquear interacción.
- `prefers-reduced-motion: reduce` elimina animaciones y desplazamientos.
- No animar layout de forma que produzca saltos o scroll horizontal.

## Tema claro/oscuro

- Dark es el tema principal.
- Light debe usar superficies claras, texto oscuro, bordes visibles y controles nativos en `color-scheme: light`.
- No alcanza con invertir el fondo: botones, placeholders, labels, iconos, estados y foco deben mantener contraste.
- El tema se debe validar en todas las rutas, no solo en Home.

## Formularios y seguridad visual

- Labels visibles; placeholders nunca reemplazan labels.
- Errores asociados al campo y anunciados a tecnologías asistivas.
- Turnstile no debe ocultar el CTA ni romper el layout móvil.
- Password fields con reveal accesible.
- No mostrar secretos, códigos ni tokens en logs o UI persistente.

## Responsive QA

Resoluciones mínimas de prueba:

- 360 × 800 (móvil compacto).
- 390 × 844 (móvil común).
- 768 × 1024 (tablet vertical).
- 1024 × 768 (tablet horizontal).
- 1366 × 768 y 1920 × 1080 (escritorio).

Verificar:

- Sin overflow horizontal.
- Sidebar no tapa contenido ni scrollbar.
- Drawer se cierra al navegar y con Escape.
- Bento se reordena sin aplastar proporciones.
- Fondos animados no se deforman en móvil.
- Botones no parpadean al hover/focus.
- Transiciones no cambian el scroll de forma inesperada.
- Light/dark con contraste suficiente.

## Estado implementado en esta entrega

- Shell marcado como Whale.
- Rail inicialmente contraído y persistencia independiente.
- Grupo de navegación principal `GENERAL`.
- Transiciones Whale secuenciales.
- Reglas de reduced motion.
- Tratamiento inicial del tema claro para shell, rail, auth y formularios.
- Wrapper visual inicial de Login/Register.
- Test E2E de shell y reduced motion.

## Pendiente

- Auditoría visual de cada ruta.
- Corrección integral de componentes con colores hardcodeados.
- Validación real del tema claro en todas las vistas.
- QA manual responsive y accesibilidad.
- Ejecutar build y Playwright cuando estén disponibles las dependencias.
