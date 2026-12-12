<p align="center">
  <img src="docs/portada.png" alt="Mandado: del video de cocina a tu receta, tu lista del súper y tu menú" width="100%">
</p>

<p align="center">
  <a href="https://recetas-video.vercel.app"><b>Probar la app</b></a> ·
  <a href="#cómo-funciona">Cómo funciona</a> ·
  <a href="#correr-en-local">Correr en local</a> ·
  <a href="#despliegue-gratis">Despliegue</a>
</p>

# Mandado

Guardamos recetas de TikTok y YouTube y casi nunca las cocinamos. El video no dice cantidades, no sabemos qué comprar ni cuánto va a costar.

**Mandado** resuelve eso con un link. Pegas el video y un equipo de agentes de IA te entrega:

1. **La receta escrita**, con cantidades y pasos, aunque el video no los diga.
2. **La lista del súper con precios reales** de tu ciudad (Guadalajara por ahora), el total estimado y un botón para mandarla por WhatsApp.
3. **El menú de la semana**, que reaprovecha lo que te sobra.

Proyecto para la **Deskathon UNIAT 2026**, temática *Agentes para todos*: agentes que terminan un trabajo real para gente común, no solo un chat.

## Para quién

- Estudiantes y personas que cocinan con presupuesto.
- Familias que hacen el súper y quieren saber cuánto les va a salir.
- Cualquiera que sepa copiar un link. No hay que escribir prompts.

## Cómo funciona

```mermaid
flowchart LR
    U[Link o video] --> O{Orquestador}
    O --> E[Extractor<br/>yt-dlp · ffmpeg · Whisper]
    E --> C[Chef<br/>Claude con visión]
    C --> B[Comprador<br/>Claude + búsqueda web<br/>+ calculadora de paquetes]
    B --> P[Planificador<br/>Claude]
    P --> R[Receta + lista + menú<br/>guardados en tu cuenta]
```

| Agente | Qué hace | Herramientas |
|---|---|---|
| **Extractor** | Descarga el video, toma subtítulos o transcribe el audio y saca fotogramas de los pasos | `yt-dlp`, `ffmpeg`, `faster-whisper` |
| **Chef** | Mira las imágenes y lee la transcripción para escribir la receta con cantidades | Claude (visión y salida JSON con esquema) |
| **Comprador** | Busca precios reales en súpers de la ciudad, convierte unidades y calcula cuántos paquetes comprar | Claude + `web_search` + herramientas propias (`convertir_a_gramos`, `paquetes_necesarios`, `sumar_total`) |
| **Planificador** | Arma 7 días de comidas que reaprovechan los ingredientes | Claude |
| **Orquestador** | Corre a los agentes en segundo plano, reporta cada paso a la pantalla y guarda el resultado | FastAPI + trabajos en segundo plano |

La web pide la receta y recibe un número de trabajo al instante. Los agentes trabajan en segundo plano y la pantalla muestra en qué paso va cada uno, hasta que dice **Entregado**.

## Funciones

- **Cuentas de usuario**: cada quien tiene su historial en *Mis recetas*.
- **App instalable** (PWA): en el celular, *Agregar a pantalla de inicio*.
- **Pensada para el celular**: navegación inferior, porciones ajustables y lista con casillas.
- **Plan B**: si TikTok o Instagram bloquean la descarga, subes el video desde tu galería.
- **"¿Qué ya tienes en casa?"**: lo que ya tienes no aparece en la lista.
- **No paga dos veces**:
  - el mismo video se sirve de lo guardado;
  - dos pedidos iguales al mismo tiempo se unen en un solo trabajo;
  - si algo falla después del Chef, el reintento reusa la receta.
- **Panel de administración**: cambia el modelo (Opus, Sonnet o Haiku), el esfuerzo y el límite diario por usuario sin reiniciar el servidor. También muestra el gasto de IA.
- **Mandado en Deska**: [`deska-panel/`](deska-panel) es un panel de comunidad con 8 acciones de agente. Tu agente de Deska usa Mandado como herramienta de punta a punta: pide la receta a la API, la guarda en el panel, junta el súper de la semana y tacha lo comprado. Lo conectas con **Cuenta → Copiar clave para Deska**.

<p align="center">
  <img src="docs/capturas/1-acceso.png" width="180">
  <img src="docs/capturas/3-agentes-trabajando.png" width="180">
  <img src="docs/capturas/6-menu-semana.png" width="180">
  <img src="docs/capturas/8-admin.png" width="180">
</p>

## Tecnología

| Parte | Tecnología |
|---|---|
| Web | Next.js 15, React 19, TypeScript, PWA, íconos Lucide |
| API | Python 3.12, FastAPI, Anthropic SDK (Claude Opus 5.5 por defecto) |
| Video | yt-dlp, ffmpeg, faster-whisper (modelo `tiny` en la nube) |
| Datos | Turso (libSQL) en producción, SQLite en local |
| Nube | Vercel (web) + Render (API), ambos en plan gratis |

## Correr en local

Necesitas Python 3.12, Node 20 y `ffmpeg`.

```bash
# API
cd api
cp .env.example .env        # pon tu ANTHROPIC_API_KEY y tu correo en ADMIN_EMAILS
pip install -r requirements.txt
uvicorn main:app --reload   # http://localhost:8000

# Web (otra terminal)
cd web
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
npm install && npm run dev  # http://localhost:3000
```

Crea una cuenta con el correo que pusiste en `ADMIN_EMAILS` y verás la pestaña **Admin**.

## Pruebas

```bash
cd api && pytest -q
```

Las pruebas cubren el flujo completo con agentes simulados:
- trabajos en segundo plano, deduplicación y reanudación;
- límites de tiempo;
- cuentas y permisos de admin;
- que cada usuario vea solo sus recetas;
- la lectura de subtítulos y fotogramas.

GitHub Actions corre las pruebas y el build de la web en cada PR.

## Despliegue gratis

**1. Base de datos en Turso.** Crea una base en [turso.tech](https://turso.tech) y copia su URL (`libsql://…`) y un token.

**2. API en Render.**
- New → Blueprint → este repo. Render lee [`render.yaml`](render.yaml).
- Te pide `ANTHROPIC_API_KEY`, `ADMIN_EMAILS`, `TURSO_URL` y `TURSO_TOKEN`.
- `SECRETO_SESION` se genera solo.
- Revisa `https://<tu-api>.onrender.com/salud`.

**3. Web en Vercel.**
- Importa el repo con **Root Directory = `web`**.
- Agrega `NEXT_PUBLIC_API_URL` = el dominio de Render. Usa el tipo **Config**, no Secret, porque el navegador necesita leerla.

> El plan gratis de Render se duerme tras 15 min sin uso y tarda cerca de un minuto en despertar. Abre la app un par de minutos antes de una demo.

## Costos

Una receta nueva cuesta unos **$0.50 USD** con Opus 5.5, incluida la búsqueda de precios. Con Sonnet 5.5 cuesta más o menos la mitad. Las recetas repetidas no cuestan nada. El límite diario por usuario se ajusta desde el panel de admin.

## Estructura

```
api/            FastAPI + agentes (extractor, chef, comprador, planificador, orquestador)
  agentes/      lógica de cada agente, base de datos, cuentas y trabajos
  tests/        pruebas con pytest
web/            app Next.js (login, Cocinar, Mis recetas, Admin)
deska-panel/    la app como panel de comunidad de Deska
docs/           capturas y portada
```

## Licencia

[MIT](LICENSE)
