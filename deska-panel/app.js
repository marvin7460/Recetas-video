// Panel de Deska para Recetas-video.
// Cambia API por el dominio de tu backend en Render (y el mismo host en panel.json > network).
const API = 'https://recetas-video-api.onrender.com'
const ORDEN = ['extractor', 'chef', 'comprador', 'planificador']
const $ = (id) => document.getElementById(id)

let oculto = false            // true cuando Deska abre el panel solo para responder a un agente
let trabajando = false
let ultima = { estado: 'Sin recetas todavía.', receta: null, lista: null, menu: null, comprados: [] }

async function guardar() {
  try { await deska.storage.set('ultima', ultima) } catch (e) { console.warn('storage', e.code) }
}

// ---------- Pintar ----------
function esc(s) {
  return String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
}

const FRACCION = { 0.25: '¼', 0.5: '½', 0.75: '¾' }
const ABREV = new Set(['g', 'kg', 'ml', 'l', 'cda', 'cdita', 'gr'])
function cantidad(n) {
  const v = n < 10 ? Math.round(n * 4) / 4 : Math.round(n)
  const entero = Math.floor(v), fr = FRACCION[v - entero]
  return fr ? `${entero || ''}${fr}` : String(v)
}
function unidad(u, n) {
  if (n <= 1 || ABREV.has(u.toLowerCase()) || u.endsWith('s')) return u
  return /[aeiou]$/i.test(u) ? u + 's' : u + 'es'
}

function marcarAgente(id, estado) {
  if (oculto) return
  const i = ORDEN.indexOf(id)
  document.querySelectorAll('.agente').forEach((el, j) => {
    el.classList.remove('trabajando', 'listo')
    if (j < i || (j === i && estado === 'listo')) el.classList.add('listo')
    else if (j === i) el.classList.add('trabajando')
  })
}

function faltaPorPagar() {
  if (!ultima.lista) return 0
  return ultima.lista.articulos.reduce((s, a) => s + (ultima.comprados.includes(a.producto) ? 0 : a.precio_mxn), 0)
}

function pintar() {
  if (oculto) return
  const { receta, lista, menu } = ultima
  $('receta').classList.toggle('oculto', !receta)
  if (receta) {
    $('receta').innerHTML = `<h2>${esc(receta.nombre)}</h2>
      <p class="chico">${receta.porciones} porciones · ${receta.tiempo_minutos} min</p>
      <h3>Ingredientes</h3><ul>${receta.ingredientes.map((g) =>
        `<li>${cantidad(g.cantidad)} ${esc(unidad(g.unidad, g.cantidad))} ${esc(g.nombre)}${g.inferido ? ' <span class="chico">(visto en el video)</span>' : ''}</li>`).join('')}</ul>
      <h3>Pasos</h3><ol>${receta.pasos.map((p) => `<li>${esc(p)}</li>`).join('')}</ol>`
  }
  $('lista').classList.toggle('oculto', !lista)
  if (lista) {
    $('lista').innerHTML = `<h2>🛒 Lista del súper</h2>
      ${lista.articulos.map((a, i) => {
        const hecho = ultima.comprados.includes(a.producto)
        return `<label class="fila ${hecho ? 'tachado' : ''}"><input type="checkbox" data-i="${i}" ${hecho ? 'checked' : ''}>
          <span>${esc(a.producto)} <span class="chico">${esc(a.presentacion)} · ${esc(a.tienda)}${a.fuente === 'estimado' ? ' · estimado' : ''}</span></span>
          <span class="precio">$${Math.round(a.precio_mxn)}</span></label>`
      }).join('')}
      <p><b>Total $${Math.round(lista.total_mxn)} MXN</b> · Te falta $${Math.round(faltaPorPagar())}</p>
      <p class="chico">💡 ${esc(lista.consejo_ahorro)}</p>
      <button class="sec" id="copiar" type="button">Copiar lista</button>`
    $('lista').querySelectorAll('input[type=checkbox]').forEach((c) =>
      c.addEventListener('change', () => alternar(lista.articulos[+c.dataset.i].producto, c.checked)))
    $('copiar').addEventListener('click', copiarLista)
  }
  $('menuSemana').classList.toggle('oculto', !menu)
  if (menu) {
    $('menuSemana').innerHTML = `<h2>📅 Menú de la semana</h2><ul>${menu.dias.map((d) =>
      `<li><b>${esc(d.dia)}:</b> ${esc(d.comida)}</li>`).join('')}</ul>`
  }
  if (receta) deska.setTitle(receta.nombre.slice(0, 60)).catch(() => {})
}

async function alternar(producto, comprado) {
  const set = new Set(ultima.comprados)
  if (comprado) set.add(producto); else set.delete(producto)
  ultima.comprados = [...set]
  await guardar()
  pintar()
}

async function copiarLista() {
  const l = ultima.lista
  const texto = `Lista para ${ultima.receta?.nombre ?? 'la receta'}\n` +
    l.articulos.filter((a) => !ultima.comprados.includes(a.producto))
      .map((a) => `• ${a.producto} (${a.presentacion}) $${Math.round(a.precio_mxn)}`).join('\n') +
    `\nTotal aprox: $${Math.round(faltaPorPagar())} MXN`
  try { await deska.clipboard.write(texto); $('copiar').textContent = '¡Copiada!' } catch (e) {
    $('copiar').textContent = e.code === 'permission_denied' ? 'Sin permiso para copiar' : 'No se pudo copiar'
  }
}

// ---------- Trabajo con la API ----------
async function evento(ev) {
  if (ev.estado) {
    ultima.estado = ev.estado
    marcarAgente(ev.agente, 'trabajando')
    if (!oculto) $('estado').textContent = ev.estado
  }
  if (ev.receta) { ultima.receta = ev.receta; marcarAgente('chef', 'listo') }
  if (ev.lista) { ultima.lista = ev.lista; marcarAgente('comprador', 'listo') }
  if (ev.menu) { ultima.menu = ev.menu; marcarAgente('planificador', 'listo') }
  if (ev.mensaje) throw new Error(ev.mensaje)
  if (ev.resultado) {
    ultima.estado = 'Lista'
    if (!oculto) {
      $('estado').textContent = ev.resultado.desde_cache ? 'Receta guardada, sin costo extra.' : '¡Listo!'
      document.querySelectorAll('.agente').forEach((el) => { el.classList.remove('trabajando'); el.classList.add('listo') })
    }
    deska.notify({ title: 'Receta lista', body: (ultima.receta?.nombre ?? '').slice(0, 240) }).catch(() => {})
  }
  if (ev.receta || ev.lista || ev.menu || ev.resultado) { await guardar(); pintar() }
}

async function cocinar(url, conMenu) {
  if (trabajando) return false
  trabajando = true
  ultima = { url, estado: 'Empezando…', receta: null, lista: null, menu: null, comprados: [] }
  await guardar()
  if (!oculto) {
    $('agentes').classList.remove('oculto')
    $('error').classList.add('oculto')
    $('boton').disabled = true
    $('boton').textContent = 'Cocinando…'
    pintar()
  }
  const corte = new AbortController()
  const reloj = setTimeout(() => corte.abort(), 5 * 60 * 1000)
  try {
    const r = await fetch(`${API}/receta`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, con_menu: conMenu }),
      signal: corte.signal,
    })
    if (!r.ok || !r.body) throw new Error(`El servidor respondió ${r.status}`)
    const lector = r.body.getReader()
    const dec = new TextDecoder()
    let buf = ''
    while (true) {
      const { value, done } = await lector.read()
      if (done) break
      buf += dec.decode(value, { stream: true })
      const lineas = buf.split('\n')
      buf = lineas.pop() ?? ''
      for (const l of lineas.filter(Boolean)) await evento(JSON.parse(l))
    }
  } catch (e) {
    ultima.estado = `Error: ${e.name === 'AbortError' ? 'tardó demasiado' : e.message}`
    if (!oculto) { $('error').textContent = ultima.estado; $('error').classList.remove('oculto') }
  } finally {
    clearTimeout(reloj)
    trabajando = false
    await guardar()
    if (!oculto) { $('boton').disabled = false; $('boton').textContent = 'Sacar receta' }
  }
  return true
}

// ---------- Acciones para agentes (Dex y tareas) ----------
async function responderAccion(action, input) {
  if (action === 'cocinar_video') {
    if (trabajando) return { ok: false, error: 'conflict' }
    cocinar(input.url, input.con_menu ?? true) // no se espera: tarda más que los 30 s que da Deska
    return { ok: true }
  }
  if (action === 'leer_receta') {
    const r = ultima.receta
    const salida = { estado: (trabajando ? `Trabajando: ${ultima.estado}` : ultima.estado).slice(0, 300) }
    if (r) {
      Object.assign(salida, {
        nombre: r.nombre.slice(0, 200),
        porciones: r.porciones,
        ingredientes: r.ingredientes.slice(0, 60).map((g) => `${g.cantidad} ${g.unidad} ${g.nombre}`.slice(0, 200)),
        pasos: r.pasos.slice(0, 40).map((p) => p.slice(0, 1000)),
      })
    }
    return salida
  }
  if (action === 'leer_lista_super') {
    const l = ultima.lista
    return {
      articulos: (l?.articulos ?? []).slice(0, 60).map((a) => ({
        producto: a.producto.slice(0, 200), precio_mxn: a.precio_mxn, comprado: ultima.comprados.includes(a.producto),
      })),
      total_mxn: l?.total_mxn ?? 0,
      falta_mxn: Math.round(faltaPorPagar() * 100) / 100,
    }
  }
  if (action === 'marcar_comprado') {
    const buscado = input.producto.toLowerCase()
    const a = ultima.lista?.articulos.find((x) => x.producto.toLowerCase().includes(buscado))
    if (!a) return { ok: false, error: 'not_found' }
    await alternar(a.producto, input.comprado)
    return { ok: true }
  }
  return { ok: false, error: 'invalid' }
}

deska.on('agent.action', async ({ callId, action, input }) => {
  try {
    await deska.agent.respond(callId, await responderAccion(action, input))
  } catch (e) {
    console.warn('agent.action', e)
    deska.agent.respond(callId, { ok: false, error: 'failed' }).catch(() => {})
  }
})

// ---------- Arranque ----------
const init = await deska.ready()
oculto = init.place === 'connector'
ultima = (await deska.storage.get('ultima')) ?? ultima
if (!oculto) {
  $('forma').addEventListener('submit', (e) => { e.preventDefault(); cocinar($('url').value.trim(), $('menu').checked) })
  if (ultima.url) $('url').value = ultima.url
  pintar()
}
