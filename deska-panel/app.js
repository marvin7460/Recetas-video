// Panel de Mandado para Deska.
// Deska no deja que un panel con acciones de agente salga a internet, así que el trabajo se reparte:
// el agente de Deska llama a la API de Mandado (que corre los agentes Extractor, Chef, Comprador y
// Planificador) y guarda el resultado aquí con guardar_receta. El panel guarda, muestra y junta listas.
const API = 'https://recetas-video-api.onrender.com'
const MAX_RECETAS = 100
const $ = (id) => document.getElementById(id)

let oculto = false // true cuando Deska abre el panel solo para responder a un agente
let vista = 'receta'
let datos = vacio()

function vacio() {
  return { recetas: [], actual: null, semana: [], comprados_semana: [], sig: 1 }
}

async function cargar() {
  try { datos = { ...vacio(), ...((await deska.storage.get('datos')) ?? {}) } } catch (e) { console.warn('storage', e.code) }
}
async function guardar() {
  await deska.storage.set('datos', datos)
  pintar()
}

// ---------- Utilidades ----------
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
const pesos = (n) => '$' + Math.round(n ?? 0).toLocaleString('es-MX')
const norm = (s) => String(s).toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/\s+/g, ' ').trim()
const recetaPor = (id) => datos.recetas.find((r) => r.id === id) ?? null
const abierta = () => recetaPor(datos.actual)

/** Junta las listas de las recetas de la semana: un producto repetido se compra una vez. */
function listaSemana() {
  const porProducto = new Map()
  for (const id of datos.semana) {
    const r = recetaPor(id)
    if (!r) continue
    for (const a of r.articulos) {
      const k = norm(a.producto)
      const previo = porProducto.get(k)
      if (previo) {
        if (!previo.para.includes(r.nombre)) previo.para.push(r.nombre)
        previo.precio_mxn = Math.max(previo.precio_mxn, a.precio_mxn)
      } else {
        porProducto.set(k, { ...a, para: [r.nombre] })
      }
    }
  }
  return [...porProducto.values()].sort((a, b) => a.producto.localeCompare(b.producto, 'es'))
}

function lista(semana) {
  if (semana) {
    const articulos = listaSemana().map((a) => ({ ...a, comprado: datos.comprados_semana.includes(norm(a.producto)) }))
    return { de: `Súper de la semana (${datos.semana.length} recetas)`, articulos }
  }
  const r = abierta()
  if (!r) return { de: 'Sin receta abierta', articulos: [] }
  return { de: r.nombre, articulos: r.articulos.map((a) => ({ ...a, comprado: r.comprados.includes(norm(a.producto)) })) }
}

function totales(articulos) {
  const total = articulos.reduce((s, a) => s + a.precio_mxn, 0)
  const falta = articulos.reduce((s, a) => s + (a.comprado ? 0 : a.precio_mxn), 0)
  return { total_mxn: Math.round(total * 100) / 100, falta_mxn: Math.round(falta * 100) / 100 }
}

function marcar(producto, comprado, semana) {
  const buscado = norm(producto)
  const { articulos } = lista(semana)
  const a = articulos.find((x) => norm(x.producto) === buscado) ?? articulos.find((x) => norm(x.producto).includes(buscado))
  if (!a) return false
  const k = norm(a.producto)
  const conjunto = new Set(semana ? datos.comprados_semana : abierta().comprados)
  if (comprado) conjunto.add(k); else conjunto.delete(k)
  if (semana) datos.comprados_semana = [...conjunto]
  else abierta().comprados = [...conjunto]
  return true
}

// ---------- Acciones para agentes ----------
async function responder(action, input) {
  await cargar() // otra ventana del panel pudo cambiar los datos
  switch (action) {
    case 'como_usar_mandado': {
      const clave = (await deska.storage.get('clave')) ?? ''
      return {
        api: API,
        hay_clave: Boolean(clave),
        ...(clave ? { clave } : {}),
        pasos: [
          clave ? '' : 'Todavía no hay clave: pide al usuario que en la app de Mandado vaya a Cuenta > Copiar clave para Deska y la pegue en la pestaña Conexión de este panel.',
          `1. POST ${API}/trabajos con las cabeceras "Authorization: Bearer <clave>" y "Content-Type: application/json", y el cuerpo {"url": "<link del video>", "con_menu": true}. Responde {"id": "..."}.`,
          `2. Cada 5 segundos haz GET ${API}/trabajos/<id>. Mientras "estado" sea "trabajando", cuéntale al usuario el último "estado" de "eventos" (qué agente va trabajando). Tarda de 1 a 3 minutos; si el servidor estaba dormido, la primera llamada tarda hasta 1 minuto más.`,
          '3. Cuando "estado" sea "listo", toma "resultado": receta, lista y menu. Si es "error", muestra "mensaje" y no reintentes sin preguntar: cada video nuevo cuesta saldo de la API.',
          '4. Llama a guardar_receta con url, nombre, porciones, tiempo_minutos, ingredientes como textos ("2 tazas de arroz"), pasos, articulos (producto, presentacion, tienda, precio_mxn), total_mxn, consejo_ahorro y menu (dia, comida).',
          '5. Respóndele al usuario con el nombre de la receta, el total del súper y lo que más le conviene comprar. Si pide el súper de varias recetas, usa mis_recetas y armar_semana.',
        ].filter(Boolean).join('\n'),
      }
    }
    case 'guardar_receta': {
      const r = {
        id: datos.sig++,
        url: input.url ?? '',
        guardada: new Date().toISOString(),
        nombre: input.nombre,
        porciones: input.porciones ?? null,
        tiempo_minutos: input.tiempo_minutos ?? null,
        ingredientes: input.ingredientes,
        pasos: input.pasos,
        articulos: input.articulos.map((a) => ({ producto: a.producto, presentacion: a.presentacion ?? '', tienda: a.tienda ?? '', precio_mxn: a.precio_mxn })),
        total_mxn: input.total_mxn ?? input.articulos.reduce((s, a) => s + a.precio_mxn, 0),
        consejo_ahorro: input.consejo_ahorro ?? '',
        menu: input.menu ?? [],
        comprados: [],
      }
      // Si es el mismo video, reemplaza la receta anterior en lugar de duplicarla.
      const previa = r.url ? datos.recetas.find((x) => x.url === r.url) : null
      if (previa) { r.id = previa.id; datos.recetas = datos.recetas.filter((x) => x !== previa) }
      datos.recetas.unshift(r)
      datos.recetas = datos.recetas.slice(0, MAX_RECETAS)
      datos.actual = r.id
      await guardar()
      deska.notify({ title: 'Receta lista', body: `${r.nombre} · súper ${pesos(r.total_mxn)} MXN`.slice(0, 240) }).catch(() => {})
      return { ok: true, revision: String(r.id) }
    }
    case 'mis_recetas':
      return {
        recetas: datos.recetas.map((r) => ({
          id: r.id, nombre: r.nombre.slice(0, 200), total_mxn: r.total_mxn,
          abierta: r.id === datos.actual, en_semana: datos.semana.includes(r.id),
        })),
      }
    case 'leer_receta': {
      const r = input.id != null ? recetaPor(input.id) : abierta()
      if (!r) return { encontrada: false }
      return {
        encontrada: true, id: r.id, nombre: r.nombre.slice(0, 200),
        ...(r.porciones ? { porciones: r.porciones } : {}),
        ...(r.tiempo_minutos != null ? { tiempo_minutos: r.tiempo_minutos } : {}),
        ingredientes: r.ingredientes.slice(0, 80), pasos: r.pasos.slice(0, 40),
        menu: r.menu.slice(0, 7).map((d) => `${d.dia}: ${d.comida}`.slice(0, 340)),
      }
    }
    case 'abrir_receta':
      if (!recetaPor(input.id)) return { ok: false, error: 'not_found' }
      datos.actual = input.id
      vista = 'receta'
      await guardar()
      return { ok: true }
    case 'armar_semana': {
      const ids = [...new Set(input.ids)]
      if (ids.some((id) => !recetaPor(id))) return { ok: false, error: 'not_found' }
      datos.semana = ids
      datos.comprados_semana = []
      vista = 'semana'
      await guardar()
      return { ok: true }
    }
    case 'leer_lista_super': {
      const l = lista(Boolean(input.semana))
      return {
        de: l.de.slice(0, 300),
        articulos: l.articulos.slice(0, 100).map((a) => ({
          producto: a.producto.slice(0, 200), presentacion: (a.presentacion ?? '').slice(0, 200),
          precio_mxn: a.precio_mxn, comprado: a.comprado,
          ...(a.para ? { para: a.para.join(', ').slice(0, 400) } : {}),
        })),
        ...totales(l.articulos),
      }
    }
    case 'marcar_comprado':
      if (!input.semana && !abierta()) return { ok: false, error: 'not_found' }
      if (!marcar(input.producto, input.comprado, Boolean(input.semana))) return { ok: false, error: 'not_found' }
      await guardar()
      return { ok: true }
  }
  return { ok: false, error: 'invalid' }
}

deska.on('agent.action', async ({ callId, action, input }) => {
  try {
    await deska.agent.respond(callId, await responder(action, input ?? {}))
  } catch (e) {
    console.warn('agent.action', e)
    deska.agent.respond(callId, { ok: false, error: 'failed' }).catch(() => {})
  }
})

// ---------- Pintar ----------
function filasLista(articulos, semana) {
  return articulos.map((a, i) => `
    <label class="fila ${a.comprado ? 'tachado' : ''}">
      <input type="checkbox" data-i="${i}" data-semana="${semana ? 1 : ''}" ${a.comprado ? 'checked' : ''}>
      <span class="prod">${esc(a.producto)}<span class="det">${esc([a.presentacion, a.tienda, a.para?.join(', ')].filter(Boolean).join(' · '))}</span></span>
      <span class="precio">${pesos(a.precio_mxn)}</span>
    </label>`).join('')
}

function bloqueTotal(articulos, semana) {
  const t = totales(articulos)
  return `<div class="total"><span>Total ${pesos(t.total_mxn)} · te falta</span><b>${pesos(t.falta_mxn)}</b></div>
    <div class="acciones"><button type="button" class="sec" data-copiar="${semana ? 1 : ''}">Copiar lista</button></div>`
}

function pintarReceta() {
  const r = abierta()
  $('vacio').classList.toggle('oculto', datos.recetas.length > 0)
  $('lista-recetas').innerHTML = datos.recetas.length > 1
    ? `<div class="chips">${datos.recetas.slice(0, 12).map((x) =>
      `<button type="button" class="chip ${x.id === datos.actual ? 'activa' : ''}" data-abrir="${x.id}">${esc(x.nombre)}</button>`).join('')}</div>`
    : ''
  $('receta').classList.toggle('oculto', !r)
  if (!r) return
  const l = lista(false)
  $('receta').innerHTML = `
    <h2>${esc(r.nombre)}</h2>
    <div class="meta">${r.porciones ? `<span>${r.porciones} porciones</span>` : ''}${r.tiempo_minutos ? `<span>${r.tiempo_minutos} min</span>` : ''}<span>Súper ${pesos(r.total_mxn)}</span></div>
    <h3>Ingredientes</h3><ul>${r.ingredientes.map((g) => `<li>${esc(g)}</li>`).join('')}</ul>
    <h3>Preparación</h3><ol>${r.pasos.map((p) => `<li>${esc(p)}</li>`).join('')}</ol>
    <h3>Lista del súper</h3>${filasLista(l.articulos, false)}${bloqueTotal(l.articulos, false)}
    ${r.consejo_ahorro ? `<p class="ayuda">${esc(r.consejo_ahorro)}</p>` : ''}
    ${r.menu.length ? `<h3>Menú de la semana</h3><ul>${r.menu.map((d) => `<li><b>${esc(d.dia)}:</b> ${esc(d.comida)}</li>`).join('')}</ul>` : ''}`
  deska.setTitle(r.nombre.slice(0, 60)).catch(() => {})
}

function pintarSemana() {
  const l = lista(true)
  $('v-semana').innerHTML = `
    <div class="tarjeta">
      <h2>Súper de la semana</h2>
      <p class="ayuda">Elige las recetas que vas a cocinar. Juntamos sus listas y un producto repetido se compra una vez.</p>
      ${datos.recetas.length ? datos.recetas.map((r) => `
        <label class="semana-item"><input type="checkbox" data-semana-id="${r.id}" ${datos.semana.includes(r.id) ? 'checked' : ''}>
          <span>${esc(r.nombre)} <span class="ayuda">· ${pesos(r.total_mxn)}</span></span></label>`).join('')
        : '<p class="ayuda">Todavía no hay recetas. Pídele una a tu agente.</p>'}
    </div>
    ${l.articulos.length ? `<div class="tarjeta"><h3 style="margin-top:0">${esc(l.de)}</h3>${filasLista(l.articulos, true)}${bloqueTotal(l.articulos, true)}</div>` : ''}`
}

function pintar() {
  if (oculto) return
  document.querySelectorAll('.pestanas button').forEach((b) => b.classList.toggle('activa', b.dataset.vista === vista))
  for (const v of ['receta', 'semana', 'ajustes']) $(`v-${v}`).classList.toggle('oculto', v !== vista)
  pintarReceta()
  pintarSemana()
}

async function copiar(semana, boton) {
  const l = lista(semana)
  const texto = `${l.de}\n` + l.articulos.filter((a) => !a.comprado)
    .map((a) => `- ${a.producto}${a.presentacion ? ` (${a.presentacion})` : ''} ${pesos(a.precio_mxn)}`).join('\n') +
    `\nTe falta: ${pesos(totales(l.articulos).falta_mxn)} MXN`
  try { await deska.clipboard.write(texto); boton.textContent = 'Copiada' } catch (e) {
    boton.textContent = e.code === 'permission_denied' ? 'Sin permiso para copiar' : 'No se pudo copiar'
  }
}

async function pintarClave() {
  const clave = await deska.storage.get('clave').catch(() => null)
  $('estado-clave').textContent = clave ? 'Clave guardada. Tu agente ya puede usar Mandado.' : 'Sin clave todavía.'
}

// ---------- Arranque ----------
const init = await deska.ready()
oculto = init.place === 'connector'
await cargar()
if (!oculto) {
  document.querySelector('.pestanas').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-vista]')
    if (b) { vista = b.dataset.vista; pintar() }
  })
  document.addEventListener('click', async (e) => {
    const abrir = e.target.closest('[data-abrir]')
    if (abrir) { datos.actual = +abrir.dataset.abrir; await guardar() }
    const c = e.target.closest('[data-copiar]')
    if (c) copiar(Boolean(c.dataset.copiar), c)
  })
  document.addEventListener('change', async (e) => {
    const t = e.target
    if (t.dataset.semanaId) {
      const id = +t.dataset.semanaId
      datos.semana = t.checked ? [...new Set([...datos.semana, id])] : datos.semana.filter((x) => x !== id)
      await guardar()
    } else if (t.dataset.i != null) {
      const semana = Boolean(t.dataset.semana)
      marcar(lista(semana).articulos[+t.dataset.i].producto, t.checked, semana)
      await guardar()
    }
  })
  $('forma-clave').addEventListener('submit', async (e) => {
    e.preventDefault()
    const v = $('clave').value.trim()
    if (!v) return
    await deska.storage.set('clave', v)
    $('clave').value = ''
    pintarClave()
  })
  // Cuando el agente guarda algo desde la página oculta, esta ventana se entera.
  deska.on('storage', async ({ key }) => {
    if (key === 'datos') { await cargar(); pintar() }
    if (key === 'clave') pintarClave()
  })
  pintarClave()
  pintar()
}
