import tkinter as tk
from tkinter import ttk, messagebox
from red import obtener_ip, obtener_ips
from configuracion import preparar_configuracion
from servidor import ServidorAgent

class LozAIAgent:

    def __init__(self, ventana):

        self.ventana = ventana

        self.ventana.title("LozAI Agent")
        self.ventana.geometry("450x420")
        self.ventana.resizable(False, False)

        self.ip = tk.StringVar()
        self.estado = tk.StringVar(value="Detenido")

        self.servidor = ServidorAgent()
        self.cerrando = False

        self.crear_interfaz()
        self.actualizar_red()
        self.actualizar_estado()

        self.ventana.protocol(
            "WM_DELETE_WINDOW",
            self.cerrar
        )

    def crear_interfaz(self):

        contenedor = ttk.Frame(self.ventana, padding=25)
        contenedor.pack(fill="both", expand=True)

        ttk.Label(
            contenedor,
            text="LozAI Agent",
            font=("Segoe UI", 22, "bold")
        ).pack()

        ttk.Label(
            contenedor,
            text="Agente de diagnóstico remoto"
        ).pack(pady=(0, 20))

        ttk.Label(
            contenedor,
            text="Dirección IP del equipo"
        ).pack(anchor="w")

        self.selector_ip = ttk.Combobox(
            contenedor,
            textvariable=self.ip,
            state="readonly"
        )

        self.selector_ip.pack(fill="x", pady=5)

        self.boton_actualizar = ttk.Button(
            contenedor,
            text="Actualizar direcciones IP",
            command=self.actualizar_red
        )

        self.boton_actualizar.pack(fill="x", pady=5)

        ttk.Label(
            contenedor,
            text="Puerto: 8765"
        ).pack(anchor="w", pady=5)

        ttk.Label(
            contenedor,
            text="Protocolo: HTTPS"
        ).pack(anchor="w")

        ttk.Separator(contenedor).pack(
            fill="x",
            pady=15
        )

        ttk.Label(
            contenedor,
            textvariable=self.estado,
            font=("Segoe UI", 11, "bold")
        ).pack(pady=5)

        self.boton_iniciar = ttk.Button(
            contenedor,
            text="Iniciar agente",
            command=self.iniciar
        )

        self.boton_iniciar.pack(fill="x", pady=5)

        self.boton_detener = ttk.Button(
            contenedor,
            text="Detener agente",
            command=self.detener,
            state="disabled"
        )

        self.boton_detener.pack(fill="x", pady=5)

    def actualizar_red(self):

        ips = obtener_ips()

        self.selector_ip["values"] = ips

        self.ip.set(obtener_ip() or "")

    def iniciar(self):

        if not self.ip.get():
            messagebox.showwarning(
                "LozAI Agent",
                "No hay una dirección IP disponible."
            )
            return

        try:

            configuracion = preparar_configuracion(
                self.ip.get()
            )

            self.servidor.iniciar(configuracion)

        except Exception as error:

            messagebox.showerror(
                "Error al iniciar",
                str(error)
            )

    def detener(self):

        self.servidor.detener()

    def actualizar_estado(self):

        estado = self.servidor.obtener_estado()

        self.estado.set(estado)

        ocupado = (
            self.servidor.hilo is not None
            and self.servidor.hilo.is_alive()
        )

        self.boton_iniciar.config(
            state="disabled" if ocupado or self.cerrando else "normal"
        )

        self.boton_detener.config(
            state="normal" if ocupado and estado != "Deteniendo"
            and not self.cerrando else "disabled"
        )

        self.selector_ip.config(
            state="disabled" if ocupado or self.cerrando else "readonly"
        )

        self.boton_actualizar.config(
            state="disabled" if ocupado or self.cerrando else "normal"
        )

        if estado == "Error":
            self.estado.set(
                f"Error: {self.servidor.error}"
            )

        elif estado == "Detenido" and not self.ip.get():
            self.estado.set("Sin dirección IP disponible")

        if self.cerrando and not ocupado:
            self.ventana.destroy()
            return

        self.ventana.after(
            500,
            self.actualizar_estado
        )

    def cerrar(self):

        self.cerrando = True

        self.servidor.detener()

if __name__ == "__main__":

    ventana = tk.Tk()

    aplicacion = LozAIAgent(ventana)

    ventana.mainloop()