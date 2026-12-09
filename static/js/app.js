/**
 * Lógica principal del Frontend — Sistema de Control de Producción para una Panadería.
 */

let cacheProductos = [];
let cacheIngredientes = [];
let graficoProductos = null;
let graficoIngredientes = null;
let bdConectada = false;

const cargarProductosDebounced = crearDebounce(() => cargarProductos(), 280);
const cargarIngredientesDebounced = crearDebounce(() => cargarIngredientes(), 280);

// =========================================================================
// 1. INICIALIZACIÓN Y VERIFICACIÓN DE BASE DE DATOS
// =========================================================================
document.addEventListener("DOMContentLoaded", () => {
  configurarNavegacion();
  configurarFormularios();
  actualizarBarraUsuario();
  verificarEstadoYCargar();
});

async function verificarEstadoYCargar() {
  const badge = document.getElementById("badgeEstadoBD");
  try {
    const estado = await apiFetch("/estado");
    bdConectada = true;
    ocultarBannerErrorBD();
    if (badge) {
      badge.innerHTML = `<span class="punto-estado"></span> MySQL Conectado (${escaparHtml(estado.base_datos)} · :${estado.puerto})`;
    }
    await Promise.all([cargarProductos(), cargarIngredientes()]);
    await cargarDashboard();
  } catch (err) {
    bdConectada = false;
    if (badge) {
      badge.innerHTML = `<span class="punto-estado error"></span> Sin conexión a MySQL`;
    }
    mostrarBannerErrorBD(err.message);
  }
}

function mostrarBannerErrorBD(mensaje) {
  const banner = document.getElementById("bannerErrorBD");
  const txt = document.getElementById("textoErrorBD");
  if (banner && txt) {
    txt.textContent = mensaje;
    banner.classList.remove("d-none");
  }
}

function ocultarBannerErrorBD() {
  const banner = document.getElementById("bannerErrorBD");
  if (banner) banner.classList.add("d-none");
}

function manejarErrorUI(err) {
  if (err && err.tipo === "db_error") {
    mostrarBannerErrorBD(err.message);
    return;
  }
  mostrarAlerta(err.message || "Ocurrió un error inesperado.", "danger");
}

function configurarNavegacion() {
  document.querySelectorAll("[data-seccion]").forEach((enlace) => {
    enlace.addEventListener("click", (e) => {
      e.preventDefault();
      cambiarSeccion(enlace.dataset.seccion);
    });
  });
}

function cambiarSeccion(nombre) {
  document.querySelectorAll(".vista-seccion").forEach((s) => s.classList.remove("activa"));
  const destino = document.getElementById(`sec-${nombre}`);
  if (destino) destino.classList.add("activa");

  document.querySelectorAll(".nav-pills-pan .nav-link").forEach((link) => {
    link.classList.toggle("active", link.dataset.seccion === nombre);
  });

  if (nombre === "dashboard") cargarDashboard();
  if (nombre === "productos") cargarProductos();
  if (nombre === "ingredientes") cargarIngredientes();
  if (nombre === "recetas") cargarRecetas();
  if (nombre === "produccion") cargarLotes();
  if (nombre === "reportes") cargarReportes();
}

// =========================================================================
// 2. AUTENTICACIÓN JWT Y ROLES
// =========================================================================
function actualizarBarraUsuario() {
  const usuario = obtenerUsuario();
  const zonaInvitado = document.getElementById("zonaInvitado");
  const zonaUsuario = document.getElementById("zonaUsuario");
  const bannerInvitado = document.getElementById("bannerInvitado");

  if (usuario && obtenerToken()) {
    zonaInvitado.classList.add("d-none");
    zonaUsuario.classList.remove("d-none");
    bannerInvitado.classList.add("d-none");

    document.getElementById("lblNombreUsuario").textContent = usuario.nombre;
    const badgeRol = document.getElementById("lblRolUsuario");
    badgeRol.textContent = usuario.rol === "admin" ? "Admin" : "Panadero";
    badgeRol.className = usuario.rol === "admin"
      ? "badge bg-warning text-dark ms-1"
      : "badge bg-info text-dark ms-1";

    const campoResp = document.getElementById("loteResponsable");
    if (campoResp && !campoResp.value) campoResp.value = usuario.nombre;
  } else {
    zonaInvitado.classList.remove("d-none");
    zonaUsuario.classList.add("d-none");
    bannerInvitado.classList.remove("d-none");
  }
}

function exigirSesion() {
  if (!obtenerToken()) {
    mostrarAlerta("Inicia sesión primero para crear, editar o eliminar (protegido con JWT).", "warning");
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalAuth")).show();
    return false;
  }
  return true;
}

function cerrarSesion() {
  limpiarSesion();
  actualizarBarraUsuario();
  mostrarAlerta("Sesión cerrada correctamente.", "info");
}

function abrirModalToken() {
  const token = obtenerToken();
  const usuario = obtenerUsuario();
  document.getElementById("textoTokenJwt").textContent = token || "No hay token activo.";
  document.getElementById("infoUsuarioToken").textContent = usuario
    ? `${usuario.nombre} (@${usuario.username}) — Rol: ${usuario.rol}`
    : "Sin sesión";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalToken")).show();
}

function copiarTokenJwt() {
  const token = obtenerToken();
  if (!token) return;
  navigator.clipboard.writeText(token).then(() => {
    mostrarAlerta("Token JWT copiado al portapapeles.", "success");
  });
}

// =========================================================================
// 3. DASHBOARD
// =========================================================================
async function cargarDashboard() {
  try {
    const [resumen, stockBajo, lotes] = await Promise.all([
      apiFetch("/reportes/resumen"),
      apiFetch("/reportes/stock-bajo?umbral=5000"),
      apiFetch("/lotes"),
    ]);

    document.getElementById("kpiProductos").textContent = formatearNumero(resumen.total_productos);
    document.getElementById("kpiStockTerminado").textContent = formatearNumero(resumen.stock_terminado_total);
    document.getElementById("kpiLotes").textContent = formatearNumero(resumen.total_lotes);
    document.getElementById("kpiUnidades").textContent = formatearNumero(resumen.unidades_producidas);
    document.getElementById("kpiStockBajo").textContent = formatearNumero(resumen.ingredientes_stock_bajo);

    const tbodyStock = document.getElementById("tablaAlertasStock");
    if (stockBajo.length === 0) {
      tbodyStock.innerHTML = `<tr><td colspan="3" class="text-center text-success py-4"><i class="bi bi-check-circle me-1"></i>Todos los ingredientes tienen stock saludable.</td></tr>`;
    } else {
      tbodyStock.innerHTML = stockBajo.map((i) => `
        <tr>
          <td class="fw-semibold">${escaparHtml(i.nombre)}</td>
          <td><span class="badge bg-danger-subtle text-danger border border-danger-subtle">${formatearNumero(i.stock_actual)} ${escaparHtml(i.unidad_medida)}</span></td>
          <td class="text-end">
            <button class="btn btn-sm btn-accion-reponer" onclick="abrirModalReponer(${i.id}, '${escaparHtml(i.nombre)}', '${escaparHtml(i.unidad_medida)}')">
              <i class="bi bi-plus-circle me-1"></i>Reponer
            </button>
          </td>
        </tr>
      `).join("");
    }

    const tbodyUltimos = document.getElementById("tablaUltimosLotes");
    const recientes = lotes.slice(0, 6);
    if (recientes.length === 0) {
      tbodyUltimos.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">No hay lotes registrados todavía.</td></tr>`;
    } else {
      tbodyUltimos.innerHTML = recientes.map((l) => `
        <tr>
          <td class="fw-bold text-muted">#${l.id}</td>
          <td class="fw-semibold">${escaparHtml(l.producto_nombre)}</td>
          <td><span class="fw-semibold">${formatearNumero(l.cantidad_producida)} u.</span></td>
          <td><small class="text-muted">${escaparHtml(l.fecha_produccion)}</small></td>
          <td><span class="badge badge-${l.estado}">${escaparHtml(l.estado.replace("_", " "))}</span></td>
        </tr>
      `).join("");
    }
  } catch (err) {
    manejarErrorUI(err);
  }
}

// =========================================================================
// 4. PRODUCTOS
// =========================================================================
function claseCategoria(cat) {
  const c = (cat || "").toLowerCase();
  if (c.includes("pan")) return "badge-cat-panes";
  if (c.includes("masita")) return "badge-cat-masitas";
  return "badge-cat-otra";
}

async function cargarProductos() {
  const buscar = document.getElementById("filtroBuscarProducto")?.value.trim() || "";
  const categoria = document.getElementById("filtroCategoriaProducto")?.value || "";
  const qs = new URLSearchParams();
  if (buscar) qs.set("buscar", buscar);
  if (categoria) qs.set("categoria", categoria);

  try {
    const productos = await apiFetch(`/productos?${qs.toString()}`);
    if (!buscar && !categoria) {
      cacheProductos = productos;
      poblarSelectsProductos();
    }

    const tbody = document.getElementById("tablaProductos");
    if (productos.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">No se encontraron productos con ese criterio.</td></tr>`;
      return;
    }

    tbody.innerHTML = productos.map((p) => `
      <tr>
        <td class="text-muted fw-semibold">#${p.id}</td>
        <td class="fw-bold">${escaparHtml(p.nombre)}</td>
        <td><span class="badge-cat ${claseCategoria(p.categoria)}">${escaparHtml(p.categoria)}</span></td>
        <td><span class="fw-bold text-success">${formatearNumero(p.stock_terminado)}</span> <small class="text-muted">unidades</small></td>
        <td>
          <button class="btn btn-sm btn-accion-ver rounded-pill px-3" onclick="verRecetaProducto(${p.id})">
            <i class="bi bi-journal-text me-1"></i>${p.total_ingredientes} ingredientes
          </button>
        </td>
        <td class="text-end">
          <button class="btn btn-sm btn-accion-editar me-1" title="Editar" onclick="editarProducto(${p.id})">
            <i class="bi bi-pencil"></i>
          </button>
          <button class="btn btn-sm btn-accion-eliminar" title="Eliminar (Admin)" onclick="eliminarProducto(${p.id}, '${escaparHtml(p.nombre)}')">
            <i class="bi bi-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    manejarErrorUI(err);
  }
}

function poblarSelectsProductos() {
  const opciones = cacheProductos
    .map((p) => `<option value="${p.id}">${escaparHtml(p.nombre)} (${escaparHtml(p.categoria)})</option>`)
    .join("");

  ["recetaProductoId", "loteProductoId"].forEach((id) => {
    const sel = document.getElementById(id);
    if (sel) sel.innerHTML = `<option value="">-- Selecciona un producto --</option>${opciones}`;
  });

  ["filtroRecetaProducto", "filtroLoteProducto"].forEach((id) => {
    const sel = document.getElementById(id);
    if (sel) sel.innerHTML = `<option value="">Todos los productos</option>${opciones}`;
  });
}

function abrirModalProducto() {
  if (!exigirSesion()) return;
  document.getElementById("formProducto").reset();
  document.getElementById("prodId").value = "";
  document.getElementById("tituloModalProducto").textContent = "Nuevo Producto";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalProducto")).show();
}

async function editarProducto(id) {
  if (!exigirSesion()) return;
  try {
    const p = await apiFetch(`/productos/${id}`);
    document.getElementById("prodId").value = p.id;
    document.getElementById("prodNombre").value = p.nombre;
    document.getElementById("prodCategoria").value = p.categoria;
    document.getElementById("prodStock").value = p.stock_terminado;
    document.getElementById("tituloModalProducto").textContent = `Editar Producto #${p.id}`;
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalProducto")).show();
  } catch (err) {
    manejarErrorUI(err);
  }
}

async function eliminarProducto(id, nombre) {
  if (!exigirSesion()) return;
  if (!confirm(`¿Seguro que deseas eliminar el producto "${nombre}"?`)) return;
  try {
    const res = await apiFetch(`/productos/${id}`, { method: "DELETE" });
    mostrarAlerta(res.mensaje, "success");
    await cargarProductos();
    cargarDashboard();
  } catch (err) {
    manejarErrorUI(err);
  }
}

async function verRecetaProducto(id) {
  try {
    const data = await apiFetch(`/productos/${id}/receta`);
    document.getElementById("tituloRecetaDetalle").textContent = `Receta por unidad: ${data.producto.nombre}`;
    const tbody = document.getElementById("tablaRecetaDetalle");
    if (data.receta.length === 0) {
      tbody.innerHTML = `<tr><td colspan="3" class="text-center text-muted py-3">Este producto aún no tiene ingredientes asignados.</td></tr>`;
    } else {
      tbody.innerHTML = data.receta.map((r) => `
        <tr>
          <td class="fw-semibold">${escaparHtml(r.ingrediente_nombre)}</td>
          <td>${formatearNumero(r.cantidad_requerida)} ${escaparHtml(r.unidad_medida)}</td>
          <td>${formatearNumero(r.stock_actual)} ${escaparHtml(r.unidad_medida)}</td>
        </tr>
      `).join("");
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalDetalleReceta")).show();
  } catch (err) {
    manejarErrorUI(err);
  }
}

// =========================================================================
// 5. INGREDIENTES
// =========================================================================
async function cargarIngredientes() {
  const buscar = document.getElementById("filtroBuscarIngrediente")?.value.trim() || "";
  const qs = buscar ? `?buscar=${encodeURIComponent(buscar)}` : "";
  try {
    const ingredientes = await apiFetch(`/ingredientes${qs}`);
    if (!buscar) {
      cacheIngredientes = ingredientes;
      poblarSelectsIngredientes();
    }

    const tbody = document.getElementById("tablaIngredientes");
    if (ingredientes.length === 0) {
      tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">No se encontraron ingredientes.</td></tr>`;
      return;
    }

    tbody.innerHTML = ingredientes.map((i) => {
      const porcentaje = Math.min(100, Math.round((i.stock_actual / 20000) * 100));
      const esBajo = i.stock_actual <= 5000;
      const colorBar = esBajo ? "bg-danger" : (i.stock_actual <= 10000 ? "bg-warning" : "bg-success");
      const estadoBadge = esBajo
        ? `<span class="badge badge-cancelado">Stock Bajo</span>`
        : `<span class="badge badge-finalizado">Disponible</span>`;
      return `
        <tr>
          <td class="text-muted fw-semibold">#${i.id}</td>
          <td class="fw-bold">${escaparHtml(i.nombre)}</td>
          <td><span class="badge bg-light text-dark border">${escaparHtml(i.unidad_medida)}</span></td>
          <td>
            <div class="d-flex align-items-center gap-2">
              <span class="fw-bold">${formatearNumero(i.stock_actual)} ${escaparHtml(i.unidad_medida)}</span>
              <div class="barra-stock d-none d-md-block">
                <div class="${colorBar} h-100" style="width:${Math.max(8, porcentaje)}%"></div>
              </div>
            </div>
          </td>
          <td>${estadoBadge}</td>
          <td class="text-end">
            <button class="btn btn-sm btn-accion-reponer me-1" title="Reponer stock" onclick="abrirModalReponer(${i.id}, '${escaparHtml(i.nombre)}', '${escaparHtml(i.unidad_medida)}')">
              <i class="bi bi-plus-circle"></i>
            </button>
            <button class="btn btn-sm btn-accion-editar me-1" title="Editar" onclick="editarIngrediente(${i.id})">
              <i class="bi bi-pencil"></i>
            </button>
            <button class="btn btn-sm btn-accion-eliminar" title="Eliminar (Admin)" onclick="eliminarIngrediente(${i.id}, '${escaparHtml(i.nombre)}')">
              <i class="bi bi-trash"></i>
            </button>
          </td>
        </tr>
      `;
    }).join("");
  } catch (err) {
    manejarErrorUI(err);
  }
}

function poblarSelectsIngredientes() {
  const sel = document.getElementById("recetaIngredienteId");
  if (!sel) return;
  sel.innerHTML = `<option value="">-- Selecciona un ingrediente --</option>` +
    cacheIngredientes.map((i) => `<option value="${i.id}">${escaparHtml(i.nombre)} (${escaparHtml(i.unidad_medida)})</option>`).join("");
}

function abrirModalIngrediente() {
  if (!exigirSesion()) return;
  document.getElementById("formIngrediente").reset();
  document.getElementById("ingId").value = "";
  document.getElementById("tituloModalIngrediente").textContent = "Nuevo Ingrediente";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalIngrediente")).show();
}

async function editarIngrediente(id) {
  if (!exigirSesion()) return;
  try {
    const i = await apiFetch(`/ingredientes/${id}`);
    document.getElementById("ingId").value = i.id;
    document.getElementById("ingNombre").value = i.nombre;
    document.getElementById("ingUnidad").value = i.unidad_medida;
    document.getElementById("ingStock").value = i.stock_actual;
    document.getElementById("tituloModalIngrediente").textContent = `Editar Ingrediente #${i.id}`;
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalIngrediente")).show();
  } catch (err) {
    manejarErrorUI(err);
  }
}

function abrirModalReponer(id, nombre, unidad) {
  if (!exigirSesion()) return;
  document.getElementById("reponerIngId").value = id;
  document.getElementById("reponerIngNombre").textContent = `${nombre} (${unidad})`;
  document.getElementById("reponerCantidad").value = "";
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReponer")).show();
}

async function eliminarIngrediente(id, nombre) {
  if (!exigirSesion()) return;
  if (!confirm(`¿Seguro que deseas eliminar el ingrediente "${nombre}"?`)) return;
  try {
    const res = await apiFetch(`/ingredientes/${id}`, { method: "DELETE" });
    mostrarAlerta(res.mensaje, "success");
    await cargarIngredientes();
    cargarDashboard();
  } catch (err) {
    manejarErrorUI(err);
  }
}

// =========================================================================
// 6. RECETAS
// =========================================================================
async function cargarRecetas() {
  const productoId = document.getElementById("filtroRecetaProducto")?.value || "";
  const qs = productoId ? `?producto_id=${productoId}` : "";
  try {
    const recetas = await apiFetch(`/recetas${qs}`);
    const tbody = document.getElementById("tablaRecetas");
    if (recetas.length === 0) {
      tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">No hay recetas registradas para este filtro.</td></tr>`;
      return;
    }

    tbody.innerHTML = recetas.map((r) => `
      <tr>
        <td class="fw-bold">${escaparHtml(r.producto_nombre)}</td>
        <td><span class="badge-cat ${claseCategoria(r.producto_categoria)}">${escaparHtml(r.producto_categoria)}</span></td>
        <td>${escaparHtml(r.ingrediente_nombre)}</td>
        <td class="fw-bold text-primary">${formatearNumero(r.cantidad_requerida)} ${escaparHtml(r.unidad_medida)}</td>
        <td class="text-end">
          <button class="btn btn-sm btn-accion-editar me-1" title="Editar cantidad" onclick="editarReceta(${r.id}, ${r.cantidad_requerida})">
            <i class="bi bi-pencil"></i>
          </button>
          <button class="btn btn-sm btn-accion-eliminar" title="Quitar de receta" onclick="eliminarReceta(${r.id})">
            <i class="bi bi-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    manejarErrorUI(err);
  }
}

function abrirModalReceta() {
  if (!exigirSesion()) return;
  document.getElementById("formReceta").reset();
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReceta")).show();
}

async function editarReceta(id, cantidadActual) {
  if (!exigirSesion()) return;
  const nueva = prompt("Ingresa la nueva cantidad requerida por unidad:", cantidadActual);
  if (nueva === null) return;
  try {
    const res = await apiFetch(`/recetas/${id}`, {
      method: "PUT",
      body: JSON.stringify({ cantidad_requerida: parseFloat(nueva) }),
    });
    mostrarAlerta(res.mensaje, "success");
    cargarRecetas();
  } catch (err) {
    manejarErrorUI(err);
  }
}

async function eliminarReceta(id) {
  if (!exigirSesion()) return;
  if (!confirm("¿Quitar este ingrediente de la receta?")) return;
  try {
    const res = await apiFetch(`/recetas/${id}`, { method: "DELETE" });
    mostrarAlerta(res.mensaje, "success");
    cargarRecetas();
    cargarProductos();
  } catch (err) {
    manejarErrorUI(err);
  }
}

// =========================================================================
// 7. LOTES DE PRODUCCIÓN
// =========================================================================
async function cargarLotes() {
  const qs = new URLSearchParams();
  const prod = document.getElementById("filtroLoteProducto")?.value || "";
  const estado = document.getElementById("filtroLoteEstado")?.value || "";
  const fInicio = document.getElementById("filtroLoteInicio")?.value || "";
  const fFin = document.getElementById("filtroLoteFin")?.value || "";

  if (prod) qs.set("producto_id", prod);
  if (estado) qs.set("estado", estado);
  if (fInicio) qs.set("fecha_inicio", fInicio);
  if (fFin) qs.set("fecha_fin", fFin);

  try {
    const lotes = await apiFetch(`/lotes?${qs.toString()}`);
    const tbody = document.getElementById("tablaLotes");
    if (lotes.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted py-4">No se encontraron lotes de producción con esos filtros.</td></tr>`;
      return;
    }

    tbody.innerHTML = lotes.map((l) => `
      <tr>
        <td class="fw-bold text-muted">#${l.id}</td>
        <td class="fw-bold">${escaparHtml(l.producto_nombre)}</td>
        <td><span class="fw-semibold">${formatearNumero(l.cantidad_producida)} u.</span></td>
        <td><small class="text-muted">${escaparHtml(l.fecha_produccion)}</small></td>
        <td>${escaparHtml(l.responsable)}</td>
        <td><span class="badge badge-${l.estado}">${escaparHtml(l.estado.replace("_", " "))}</span></td>
        <td class="text-end">
          <button class="btn btn-sm btn-accion-ver me-1" title="Ver consumo de ingredientes" onclick="verConsumoLote(${l.id})">
            <i class="bi bi-list-check me-1"></i>Consumo
          </button>
          <button class="btn btn-sm btn-accion-editar me-1" title="Cambiar estado" onclick="abrirModalEstadoLote(${l.id}, '${l.estado}', '${escaparHtml(l.responsable)}')">
            <i class="bi bi-arrow-repeat"></i>
          </button>
          <button class="btn btn-sm btn-accion-eliminar" title="Eliminar lote (Admin)" onclick="eliminarLote(${l.id})">
            <i class="bi bi-trash"></i>
          </button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    manejarErrorUI(err);
  }
}

function limpiarFiltrosLotes() {
  document.getElementById("filtroLoteProducto").value = "";
  document.getElementById("filtroLoteEstado").value = "";
  document.getElementById("filtroLoteInicio").value = "";
  document.getElementById("filtroLoteFin").value = "";
  cargarLotes();
}

function abrirModalLote() {
  if (!exigirSesion()) return;
  document.getElementById("formLote").reset();
  const usuario = obtenerUsuario();
  if (usuario) document.getElementById("loteResponsable").value = usuario.nombre;
  document.getElementById("previewConsumoLote").innerHTML =
    `<p class="text-muted small mb-0"><i class="bi bi-calculator me-1"></i>Selecciona un producto y una cantidad para calcular automáticamente los ingredientes necesarios.</p>`;
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalLote")).show();
}

async function actualizarPreviewLote() {
  const productoId = document.getElementById("loteProductoId").value;
  const cantidad = parseInt(document.getElementById("loteCantidad").value || "0", 10);
  const contenedor = document.getElementById("previewConsumoLote");

  if (!productoId || cantidad <= 0) {
    contenedor.innerHTML = `<p class="text-muted small mb-0"><i class="bi bi-calculator me-1"></i>Selecciona un producto y una cantidad mayor a 0.</p>`;
    return;
  }

  try {
    const data = await apiFetch(`/productos/${productoId}/receta`);
    if (data.receta.length === 0) {
      contenedor.innerHTML = `<div class="alert alert-warning py-2 mb-0 small">Este producto no tiene receta registrada todavía.</div>`;
      return;
    }

    const filas = data.receta.map((r) => {
      const requerido = +(r.cantidad_requerida * cantidad).toFixed(2);
      const alcanza = r.stock_actual >= requerido;
      const badge = alcanza
        ? `<span class="badge badge-finalizado">Suficiente</span>`
        : `<span class="badge badge-cancelado">Falta stock</span>`;
      return `
        <tr>
          <td class="fw-medium">${escaparHtml(r.ingrediente_nombre)}</td>
          <td class="fw-bold">${formatearNumero(requerido)} ${escaparHtml(r.unidad_medida)}</td>
          <td>${formatearNumero(r.stock_actual)} ${escaparHtml(r.unidad_medida)}</td>
          <td>${badge}</td>
        </tr>
      `;
    }).join("");

    contenedor.innerHTML = `
      <div class="small fw-bold mb-2 text-secondary"><i class="bi bi-check2-circle me-1"></i>Consumo estimado para ${formatearNumero(cantidad)} unidades:</div>
      <table class="table table-sm table-bordered mb-0 bg-white">
        <thead class="table-light">
          <tr><th>Ingrediente</th><th>A consumir</th><th>Stock actual</th><th>Disponibilidad</th></tr>
        </thead>
        <tbody>${filas}</tbody>
      </table>
    `;
  } catch (err) {
    contenedor.innerHTML = `<div class="text-danger small">${escaparHtml(err.message)}</div>`;
  }
}

async function verConsumoLote(loteId) {
  try {
    const data = await apiFetch(`/lotes/${loteId}`);
    document.getElementById("tituloDetalleLote").textContent =
      `Consumo de Ingredientes — Lote #${data.lote.id} (${data.lote.producto_nombre})`;
    document.getElementById("subtituloDetalleLote").textContent =
      `Producido: ${formatearNumero(data.lote.cantidad_producida)} u. | Responsable: ${data.lote.responsable} | Fecha: ${data.lote.fecha_produccion}`;

    const tbody = document.getElementById("tablaDetalleConsumoLote");
    if (data.consumos.length === 0) {
      tbody.innerHTML = `<tr><td colspan="3" class="text-center text-muted py-3">Sin registros de consumo para este lote.</td></tr>`;
    } else {
      tbody.innerHTML = data.consumos.map((c) => `
        <tr>
          <td class="fw-semibold">${escaparHtml(c.ingrediente_nombre)}</td>
          <td class="fw-bold text-primary">${formatearNumero(c.cantidad_usada)} ${escaparHtml(c.unidad_medida)}</td>
          <td><small class="text-muted">${escaparHtml(c.fecha_registro)}</small></td>
        </tr>
      `).join("");
    }
    bootstrap.Modal.getOrCreateInstance(document.getElementById("modalDetalleLote")).show();
  } catch (err) {
    manejarErrorUI(err);
  }
}

function abrirModalEstadoLote(id, estadoActual, responsableActual) {
  if (!exigirSesion()) return;
  document.getElementById("editLoteId").value = id;
  document.getElementById("editLoteEstado").value = estadoActual;
  document.getElementById("editLoteResponsable").value = responsableActual;
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalEstadoLote")).show();
}

async function eliminarLote(id) {
  if (!exigirSesion()) return;
  if (!confirm(`¿Eliminar el lote #${id}? Se revertirán los consumos de ingredientes y el stock terminado.`)) return;
  try {
    const res = await apiFetch(`/lotes/${id}`, { method: "DELETE" });
    mostrarAlerta(res.mensaje, "success");
    await Promise.all([cargarLotes(), cargarProductos(), cargarIngredientes(), cargarDashboard()]);
  } catch (err) {
    manejarErrorUI(err);
  }
}

// =========================================================================
// 8. REPORTES Y GRÁFICOS
// =========================================================================
async function cargarReportes() {
  const fInicio = document.getElementById("filtroRepInicio")?.value || "";
  const fFin = document.getElementById("filtroRepFin")?.value || "";
  const qs = new URLSearchParams();
  if (fInicio) qs.set("fecha_inicio", fInicio);
  if (fFin) qs.set("fecha_fin", fFin);

  try {
    const [repProd, repIng] = await Promise.all([
      apiFetch(`/reportes/productos-elaborados?${qs.toString()}`),
      apiFetch(`/reportes/consumo-ingredientes?${qs.toString()}`),
    ]);

    document.getElementById("tablaRepProductos").innerHTML = repProd.map((r) => `
      <tr>
        <td class="fw-bold">${escaparHtml(r.producto)}</td>
        <td><span class="badge-cat ${claseCategoria(r.categoria)}">${escaparHtml(r.categoria)}</span></td>
        <td class="text-center">${r.total_lotes}</td>
        <td class="text-end fw-bold text-primary">${formatearNumero(r.total_unidades)} u.</td>
        <td class="text-end">${formatearNumero(r.stock_terminado)} u.</td>
      </tr>
    `).join("");

    document.getElementById("tablaRepIngredientes").innerHTML = repIng.map((r) => `
      <tr>
        <td class="fw-bold">${escaparHtml(r.ingrediente)}</td>
        <td class="text-center">${r.veces_usado}</td>
        <td class="text-end fw-bold text-warning-emphasis">${formatearNumero(r.total_consumido)} ${escaparHtml(r.unidad_medida)}</td>
        <td class="text-end">${formatearNumero(r.stock_actual)} ${escaparHtml(r.unidad_medida)}</td>
      </tr>
    `).join("");

    renderizarGraficos(repProd, repIng);
  } catch (err) {
    manejarErrorUI(err);
  }
}

function limpiarFiltrosReportes() {
  document.getElementById("filtroRepInicio").value = "";
  document.getElementById("filtroRepFin").value = "";
  cargarReportes();
}

function renderizarGraficos(repProd, repIng) {
  if (typeof Chart === "undefined") return;

  const paletaCalida = ["#d97706", "#8d5524", "#f59e0b", "#6d4332", "#b45309", "#c08457"];

  const ctxP = document.getElementById("chartProductos");
  if (graficoProductos) graficoProductos.destroy();
  graficoProductos = new Chart(ctxP, {
    type: "bar",
    data: {
      labels: repProd.map((r) => r.producto),
      datasets: [{
        label: "Unidades producidas",
        data: repProd.map((r) => r.total_unidades),
        backgroundColor: repProd.map((_, i) => paletaCalida[i % paletaCalida.length]),
        borderRadius: 8,
        maxBarThickness: 54,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, grid: { color: "#f1e8dc" } } },
    },
  });

  const ctxI = document.getElementById("chartIngredientes");
  if (graficoIngredientes) graficoIngredientes.destroy();
  graficoIngredientes = new Chart(ctxI, {
    type: "bar",
    data: {
      labels: repIng.map((r) => r.ingrediente),
      datasets: [{
        label: "Cantidad consumida",
        data: repIng.map((r) => r.total_consumido),
        backgroundColor: "#6d4332",
        borderRadius: 8,
        maxBarThickness: 48,
      }],
    },
    options: {
      responsive: true,
      plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, grid: { color: "#f1e8dc" } } },
    },
  });
}

// =========================================================================
// 9. FORMULARIOS
// =========================================================================
function configurarFormularios() {
  document.getElementById("formLogin").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          username: document.getElementById("loginUsername").value.trim(),
          password: document.getElementById("loginPassword").value,
        }),
      });
      guardarSesion(res.access_token, res.usuario);
      actualizarBarraUsuario();
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalAuth")).hide();
      document.getElementById("formLogin").reset();
      mostrarAlerta(`Bienvenido, ${res.usuario.nombre}. Sesión JWT activa.`, "success");
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formRegistro").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/auth/register", {
        method: "POST",
        body: JSON.stringify({
          nombre: document.getElementById("regNombre").value.trim(),
          username: document.getElementById("regUsername").value.trim(),
          password: document.getElementById("regPassword").value,
          rol: document.getElementById("regRol").value,
        }),
      });
      mostrarAlerta(`${res.mensaje} Ahora inicia sesión con tu cuenta.`, "success");
      document.getElementById("formRegistro").reset();
      document.querySelector('[data-bs-target="#tabLogin"]').click();
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formProducto").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("prodId").value;
    const payload = {
      nombre: document.getElementById("prodNombre").value.trim(),
      categoria: document.getElementById("prodCategoria").value.trim(),
      stock_terminado: parseInt(document.getElementById("prodStock").value, 10),
    };
    try {
      const res = id
        ? await apiFetch(`/productos/${id}`, { method: "PUT", body: JSON.stringify(payload) })
        : await apiFetch("/productos", { method: "POST", body: JSON.stringify(payload) });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalProducto")).hide();
      mostrarAlerta(res.mensaje, "success");
      await cargarProductos();
      cargarDashboard();
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formIngrediente").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("ingId").value;
    const payload = {
      nombre: document.getElementById("ingNombre").value.trim(),
      unidad_medida: document.getElementById("ingUnidad").value.trim(),
      stock_actual: parseFloat(document.getElementById("ingStock").value),
    };
    try {
      const res = id
        ? await apiFetch(`/ingredientes/${id}`, { method: "PUT", body: JSON.stringify(payload) })
        : await apiFetch("/ingredientes", { method: "POST", body: JSON.stringify(payload) });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalIngrediente")).hide();
      mostrarAlerta(res.mensaje, "success");
      await cargarIngredientes();
      cargarDashboard();
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formReponer").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("reponerIngId").value;
    const cantidad = parseFloat(document.getElementById("reponerCantidad").value);
    try {
      const res = await apiFetch(`/ingredientes/${id}/reponer`, {
        method: "PUT",
        body: JSON.stringify({ cantidad }),
      });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReponer")).hide();
      mostrarAlerta(res.mensaje, "success");
      await Promise.all([cargarIngredientes(), cargarDashboard()]);
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formReceta").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/recetas", {
        method: "POST",
        body: JSON.stringify({
          producto_id: parseInt(document.getElementById("recetaProductoId").value, 10),
          ingrediente_id: parseInt(document.getElementById("recetaIngredienteId").value, 10),
          cantidad_requerida: parseFloat(document.getElementById("recetaCantidad").value),
        }),
      });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReceta")).hide();
      mostrarAlerta(res.mensaje, "success");
      await Promise.all([cargarRecetas(), cargarProductos()]);
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formLote").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      const res = await apiFetch("/lotes", {
        method: "POST",
        body: JSON.stringify({
          producto_id: parseInt(document.getElementById("loteProductoId").value, 10),
          cantidad_producida: parseInt(document.getElementById("loteCantidad").value, 10),
          responsable: document.getElementById("loteResponsable").value.trim(),
          estado: document.getElementById("loteEstado").value,
          fecha_produccion: document.getElementById("loteFecha").value,
        }),
      });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalLote")).hide();
      mostrarAlerta(res.mensaje, "success");
      await Promise.all([cargarLotes(), cargarProductos(), cargarIngredientes(), cargarDashboard()]);
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("formEstadoLote").addEventListener("submit", async (e) => {
    e.preventDefault();
    const id = document.getElementById("editLoteId").value;
    try {
      const res = await apiFetch(`/lotes/${id}`, {
        method: "PUT",
        body: JSON.stringify({
          estado: document.getElementById("editLoteEstado").value,
          responsable: document.getElementById("editLoteResponsable").value.trim(),
        }),
      });
      bootstrap.Modal.getOrCreateInstance(document.getElementById("modalEstadoLote")).hide();
      mostrarAlerta(res.mensaje, "success");
      await Promise.all([cargarLotes(), cargarProductos(), cargarDashboard()]);
    } catch (err) {
      manejarErrorUI(err);
    }
  });

  document.getElementById("loteProductoId").addEventListener("change", actualizarPreviewLote);
  document.getElementById("loteCantidad").addEventListener("input", actualizarPreviewLote);
}
