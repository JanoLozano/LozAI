import tkinter as tk
from tkinter import ttk
from red import obtener_ip, obtener_ips

class LozAIAgent:

    def __init__(self, ventana):

        self.ventana = ventana

        self.ventana.title("LozAI Agent")
        self.ventana.geometry("450x330")
        self.ventana.resizable(False, False)

        self.ip = tk.StringVar()
        self.estado = tk.StringVar(value="Detenido")

        self.crear_interfaz()
        self.actualizar_red()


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

        ttk.Button(
            contenedor,
            text="Actualizar direcciones IP",
            command=self.actualizar_red
        ).pack(fill="x", pady=5)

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
            textvariable=self.estado
        ).pack()


    def actualizar_red(self):

        ips = obtener_ips()
        ip_actual = obtener_ip()

        self.selector_ip["values"] = ips

        if ip_actual:
            self.ip.set(ip_actual)
            self.estado.set("Detenido - Red detectada")
        else:
            self.ip.set("")
            self.estado.set("Sin conexión de red")


if __name__ == "__main__":

    ventana = tk.Tk()

    aplicacion = LozAIAgent(ventana)

    ventana.mainloop()