# Panel de Deska

Versión de Recetas-video como panel de comunidad para [Deska](https://deska.dev/docs/community-panels).

- Pegas el link y ves a los 4 agentes trabajar; la receta, la lista del súper y el menú se quedan guardados en el panel.
- **Acciones para agentes:** Dex o una tarea pueden usar `cocinar_video`, `leer_receta`, `leer_lista_super` y `marcar_comprado`. Por ejemplo: "Dex, saca la receta de este video" y luego "¿cuánto me falta por comprar?".
- Copia la lista al portapapeles y avisa con una notificación cuando la receta está lista.

## Antes de cargarlo

1. Despliega la API (ver README principal).
2. Cambia `API` en `app.js` y el host en `panel.json > network` por tu dominio de Render (por defecto `recetas-video-api.onrender.com`). Deben coincidir exactamente.
3. En Deska: *Build a panel* → *Load a folder* → elige esta carpeta.
4. Para enviarlo a revisión agrega 1 a 5 capturas en `screenshots/` y sube `version` en cada envío.
