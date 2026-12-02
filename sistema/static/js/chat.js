
const formulario = document.querySelector(".chat-form");
const campoMensaje = document.querySelector('textarea[name="mensaje"]');
const contenedorMensajes = document.querySelector(".messages");
const botonEnviar = formulario.querySelector('button[type="submit"]');

const panelAutorizacion = document.getElementById("autorizacion-panel");
const botonConfirmar = document.getElementById("confirmar-autorizacion");
const botonCancelar = document.getElementById("cancelar-autorizacion");

const campoHerramienta = document.getElementById("autorizacion-herramienta");
const campoRiesgo = document.getElementById("autorizacion-riesgo");
const campoVencimiento = document.getElementById("autorizacion-vencimiento");
const campoEstado = document.getElementById("autorizacion-estado");

let procesando = false;
let autorizacionActual = null;
let autorizacionBloqueada = false;


formulario.addEventListener("submit", async function (evento) {

    evento.preventDefault();

    if (procesando) return;

    const texto = campoMensaje.value.trim();

    if (!texto) return;

    procesando = true;
    actualizarControles();

    agregarMensajeTecnico(texto);

    campoMensaje.value = "";

    const loader = agregarLoaderLozAI();

    const datos = new FormData(formulario);
    datos.set("mensaje", texto);

    try {

        const respuesta = await fetch(formulario.dataset.url, {
            method: "POST",
            body: datos
        });

        const resultado = await respuesta.json();

        if (!respuesta.ok) {

            agregarMensajeSistema(
                resultado.error || "No se pudo procesar la solicitud."
            );

            return;
        }

        agregarMensajeLozAI(
            resultado.respuesta,
            resultado.fecha,
            resultado.proveedor
        );

        if (resultado.autorizacion) {

            mostrarAutorizacion(resultado.autorizacion);

        }

    } catch (error) {

        agregarMensajeSistema(
            "No se pudo establecer comunicación con el servidor."
        );

    } finally {

        loader.remove();

        procesando = false;

        actualizarControles();

        campoMensaje.focus();

        moverChatAlFinal();
    }

});


campoMensaje.addEventListener("keydown", function (evento) {

    if (evento.key === "Enter" && !evento.shiftKey) {

        evento.preventDefault();

        if (!procesando) {

            formulario.requestSubmit();

        }

    }

});


function actualizarControles() {

    botonEnviar.disabled = procesando;
    campoMensaje.disabled = procesando;

    botonConfirmar.disabled = (
        procesando ||
        !autorizacionActual ||
        autorizacionBloqueada
    );

    botonCancelar.disabled = (
        procesando ||
        !autorizacionActual ||
        autorizacionBloqueada
    );

}


function mostrarAutorizacion(autorizacion) {

    const nuevoId = Number(autorizacion.id);

    if (!Number.isSafeInteger(nuevoId) || nuevoId <= 0) return;

    if (
        autorizacion.nivel_riesgo !== "medio" &&
        autorizacion.nivel_riesgo !== "alto"
    ) return;

    if (
        autorizacionActual &&
        autorizacionActual.id === nuevoId &&
        autorizacionBloqueada
    ) return;

    autorizacionActual = {
        ...autorizacion,
        id: nuevoId
    };

    autorizacionBloqueada = false;

    campoHerramienta.textContent = autorizacion.herramienta;

    campoRiesgo.textContent = `Riesgo ${autorizacion.nivel_riesgo}`;

    campoRiesgo.className = (
        "autorizacion-riesgo riesgo-" +
        autorizacion.nivel_riesgo
    );

    panelAutorizacion.dataset.riesgo = autorizacion.nivel_riesgo;

    const vencimiento = new Date(autorizacion.vencimiento);

    campoVencimiento.textContent = Number.isNaN(vencimiento.getTime())
        ? "No disponible"
        : vencimiento.toLocaleString("es-AR");

    campoEstado.textContent = "";

    panelAutorizacion.hidden = false;

    actualizarControles();

}


function ocultarAutorizacion() {

    autorizacionActual = null;
    autorizacionBloqueada = false;

    panelAutorizacion.hidden = true;

    campoEstado.textContent = "";

    actualizarControles();

}


async function resolverAutorizacion(decision) {

    if (
        procesando ||
        !autorizacionActual ||
        autorizacionBloqueada
    ) return;

    const autorizacionId = autorizacionActual.id;

    procesando = true;

    actualizarControles();

    campoEstado.textContent = decision === "confirmar"
        ? "Procesando autorización..."
        : "Cancelando operación...";

    const url = panelAutorizacion.dataset.url.replace(
        /\/0\/$/,
        `/${autorizacionId}/`
    );

    const datos = new FormData();

    datos.set("decision", decision);

    datos.set(
        "csrfmiddlewaretoken",
        formulario.querySelector(
            'input[name="csrfmiddlewaretoken"]'
        ).value
    );

    try {

        const respuesta = await fetch(url, {
            method: "POST",
            body: datos
        });

        const resultado = await respuesta.json();

        if (!respuesta.ok) {

            agregarMensajeSistema(
                resultado.error || "No se pudo resolver la autorización."
            );

            autorizacionBloqueada = true;

            campoEstado.textContent = (
                "Recargá la página para consultar el estado actualizado."
            );

            return;
        }

        agregarMensajeLozAI(
            resultado.respuesta,
            resultado.fecha
        );

        ocultarAutorizacion();

    } catch (error) {

        autorizacionBloqueada = true;

        campoEstado.textContent = (
            "No se pudo verificar el resultado. " +
            "Recargá la página antes de volver a intentarlo."
        );

        agregarMensajeSistema(
            "Se interrumpió la comunicación con el servidor."
        );

    } finally {

        procesando = false;

        actualizarControles();

        moverChatAlFinal();

    }

}


botonConfirmar.addEventListener("click", function () {

    resolverAutorizacion("confirmar");

});


botonCancelar.addEventListener("click", function () {

    resolverAutorizacion("cancelar");

});


function recuperarAutorizacion() {

    if (!panelAutorizacion.dataset.id) return;

    mostrarAutorizacion({

        id: panelAutorizacion.dataset.id,

        herramienta: panelAutorizacion.dataset.herramienta,

        nivel_riesgo: panelAutorizacion.dataset.riesgo,

        vencimiento: panelAutorizacion.dataset.vencimiento

    });

}


function agregarMensajeTecnico(texto) {

    eliminarChatVacio();

    const mensaje = document.createElement("div");

    mensaje.className = "message message-user";

    mensaje.innerHTML = `
        <strong>Técnico</strong>
        <p>${escaparHTML(texto)}</p>
        <small>Ahora</small>
    `;

    contenedorMensajes.appendChild(mensaje);

    moverChatAlFinal();

}


function agregarMensajeLozAI(
    texto,
    fecha = "Ahora",
    proveedor = null
) {

    eliminarChatVacio();

    const mensaje = document.createElement("div");

    mensaje.className = "message message-ai";

    let informacionProveedor = "";

    if (proveedor) {

        informacionProveedor = `
            <span class="badge bg-secondary ms-2">
                ${escaparHTML(proveedor)}
            </span>
        `;

    }

    mensaje.innerHTML = `
        <strong>
            LozAI
            ${informacionProveedor}
        </strong>
        <p>${escaparHTML(texto).replace(/\n/g, "<br>")}</p>
        <small>${escaparHTML(fecha)}</small>
    `;

    contenedorMensajes.appendChild(mensaje);

    moverChatAlFinal();

}


function agregarMensajeSistema(texto) {

    eliminarChatVacio();

    const mensaje = document.createElement("div");

    mensaje.className = "alert alert-danger mt-2";

    mensaje.setAttribute("role", "alert");

    mensaje.innerHTML = `
        <strong>
            <i class="bi bi-exclamation-triangle"></i>
            Sistema
        </strong>
        <p class="mb-0">${escaparHTML(texto)}</p>
    `;

    contenedorMensajes.appendChild(mensaje);

    moverChatAlFinal();

}


function agregarLoaderLozAI() {

    const loader = document.createElement("div");

    loader.className = "message message-ai message-loading";

    loader.innerHTML = `
        <strong>LozAI</strong>
        <p>Analizando...</p>
    `;

    contenedorMensajes.appendChild(loader);

    moverChatAlFinal();

    return loader;

}


function moverChatAlFinal() {

    contenedorMensajes.scrollTop = contenedorMensajes.scrollHeight;

}


function eliminarChatVacio() {

    const chatVacio = document.querySelector(".empty-chat");

    if (chatVacio) {

        chatVacio.remove();

    }

}


function escaparHTML(texto) {

    const elemento = document.createElement("div");

    elemento.textContent = texto ?? "";

    return elemento.innerHTML;

}


recuperarAutorizacion();

actualizarControles();

moverChatAlFinal();
