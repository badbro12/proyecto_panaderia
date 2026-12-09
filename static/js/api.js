/**
 * Módulo auxiliar para consumir la API REST con Fetch y manejar el token JWT.
 */

const API_BASE = "/api";

function obtenerToken() {
  return localStorage.getItem("panaderia_token") || "";
}

function obtenerUsuario() {
  const raw = localStorage.getItem("panaderia_usuario");
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function guardarSesion(token, usuario) {
  localStorage.setItem("panaderia_token", token);
  localStorage.setItem("panaderia_usuario", JSON.stringify(usuario));
}

function limpiarSesion() {
  localStorage.removeItem("panaderia_token");
  localStorage.removeItem("panaderia_usuario");
}

async function apiFetch(ruta, opciones = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(opciones.headers || {}),
  };

  const token = obtenerToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  let respuesta;
  try {
    respuesta = await fetch(`${API_BASE}${ruta}`, {
      ...opciones,
      headers,
    });
  } catch {
    const errRed = new Error("No se pudo conectar con el servidor Flask (verifica que python app.py esté ejecutándose).");
    errRed.tipo = "db_error";
    throw errRed;
  }

  const data = await respuesta.json().catch(() => ({}));

  if (!respuesta.ok) {
    if (respuesta.status === 401 && token && !ruta.startsWith("/auth/")) {
      limpiarSesion();
      if (typeof actualizarBarraUsuario === "function") {
        actualizarBarraUsuario();
      }
    }

    const mensajeError = data.detalles
      ? `${data.error} (${data.detalles.join(" | ")})`
      : (data.error || `Error del servidor (HTTP ${respuesta.status})`);

    const error = new Error(mensajeError);
    error.status = respuesta.status;
    error.tipo = data.tipo || (respuesta.status === 503 ? "db_error" : "api_error");

    if (error.tipo === "db_error" && typeof mostrarBannerErrorBD === "function") {
      mostrarBannerErrorBD(mensajeError);
    }
    throw error;
  }

  if (typeof ocultarBannerErrorBD === "function") {
    ocultarBannerErrorBD();
  }
  return data;
}

function mostrarAlerta(mensaje, tipo = "success") {
  const contenedor = document.getElementById("contenedorToasts");
  if (!contenedor) return;

  const yaExiste = Array.from(contenedor.querySelectorAll(".toast-body"))
    .some((el) => el.textContent === mensaje);
  if (yaExiste) return;

  while (contenedor.children.length >= 2) {
    contenedor.firstElementChild.remove();
  }

  const estilos = {
    success: { box: "text-bg-success", close: "btn-close-white" },
    danger: { box: "text-bg-danger", close: "btn-close-white" },
    warning: { box: "text-bg-warning text-dark", close: "" },
    info: { box: "text-bg-primary", close: "btn-close-white" },
  }[tipo] || { box: "text-bg-dark", close: "btn-close-white" };

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center ${estilos.box} border-0 shadow mb-2`;
  toastEl.setAttribute("role", "alert");
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body fw-semibold">${escaparHtml(mensaje)}</div>
      <button type="button" class="btn-close ${estilos.close} me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>
  `;
  contenedor.appendChild(toastEl);

  const toast = new bootstrap.Toast(toastEl, { delay: 3500 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function crearDebounce(fn, esperaMs = 280) {
  let timer = null;
  return (...args) => {
    clearTimeout(timer);
    timer = setTimeout(() => fn(...args), esperaMs);
  };
}

function escaparHtml(texto) {
  if (texto === null || texto === undefined) return "";
  return String(texto)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function formatearNumero(n) {
  const num = Number(n);
  if (Number.isNaN(num)) return n;
  return num.toLocaleString("es-BO", { maximumFractionDigits: 2 });
}
