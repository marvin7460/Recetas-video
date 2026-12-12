# Mandado para Deska

Panel de comunidad para [Deska](https://deska.dev/docs/community-panels). Tu agente de Deska (por ejemplo Claude Code con tu propia cuenta) usa Mandado como herramienta. Saca la receta de un video, la guarda aquí con su lista del súper y junta el súper de varias recetas para la semana.

![Receta](screenshots/1-receta.png)

## Cómo trabaja

Deska no deja que un panel con acciones de agente salga a internet. Por eso el trabajo se reparte así:

```
Tú: "Saca la receta de este video y dime cuánto cuesta el súper"
 └─ Agente de Deska
     1. como_usar_mandado   → dirección de la API y tu clave
     2. POST /trabajos      → la API de Mandado corre Extractor, Chef, Comprador y Planificador
     3. GET /trabajos/{id}  → cada 5 s hasta que esté lista
     4. guardar_receta      → el panel la guarda y te avisa
     5. leer_lista_super    → te contesta con el total y qué comprar
```

| Acción | Tipo | Qué hace |
|---|---|---|
| `como_usar_mandado` | lectura | Pasos para pedir una receta a la API, con la dirección y la clave del usuario |
| `guardar_receta` | escritura | Guarda receta, lista del súper y menú, y la deja abierta |
| `mis_recetas` | lectura | Recetas guardadas, con su costo y si van en la semana |
| `leer_receta` | lectura | Ingredientes, pasos y menú de la receta abierta o de un id |
| `abrir_receta` | escritura | Abre una receta en el panel |
| `armar_semana` | escritura | Junta las listas de varias recetas, sin repetir productos |
| `leer_lista_super` | lectura | Lista con precios en MXN, total y lo que falta (de la receta o de la semana) |
| `marcar_comprado` | escritura | Tacha o destacha un producto |

Ejemplos para pedirle al agente:

- "Saca la receta de https://vt.tiktok.com/… con Mandado y dime cuánto me cuesta."
- "Junta el súper de mis últimas 3 recetas. ¿Cuánto es en total?"
- "Ya compré la cebolla y las tortillas, márcalas."

## Instalar

1. En la app de Mandado: **Cuenta → Copiar clave para Deska**.
2. En Deska: *Build a panel* → *Load a folder* → esta carpeta. Acepta el MCP del panel.
3. En el panel, pestaña **Conexión**: pega la clave.
4. Abre una tarea con tu agente y pídele una receta.

Solo un video nuevo gasta saldo de la API de Claude, unos $0.40 a $0.50 USD. Un video ya procesado y todas las acciones del panel no cuestan nada.
