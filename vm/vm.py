"""Simulador gráfico para el computador Hack Dual-CPU."""
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from alu import a_entero_con_signo
from cargador import cargar_hack
from cpu import InstruccionInvalida
from decodificador import CPU1_START, CPU_STOP, D_CPUID, decodificar
from maquina import Maquina, ViolacionDeZona
from memoria import RAM, ROM

COMP_A = {
    "101010": "0",   "111111": "1",   "111010": "-1",  "001100": "D",
    "110000": "A",   "001101": "!D",  "110001": "!A",  "001111": "-D",
    "110011": "-A",  "011111": "D+1", "110111": "A+1", "001110": "D-1",
    "110010": "A-1", "000010": "D+A", "010011": "D-A", "000111": "A-D",
    "000000": "D&A", "010101": "D|A",
}
COMP_M = {
    "101010": "0",   "111111": "1",   "111010": "-1",  "001100": "D",
    "110000": "M",   "001101": "!D",  "110001": "!M",  "001111": "-D",
    "110011": "-M",  "011111": "D+1", "110111": "M+1", "001110": "D-1",
    "110010": "M-1", "000010": "D+M", "010011": "D-M", "000111": "M-D",
    "000000": "D&M", "010101": "D|M",
}
DEST_MNEM = ["", "M", "D", "MD", "A", "AM", "AD", "AMD"]
JUMP_MNEM = ["", "JGT", "JEQ", "JGE", "JLT", "JNE", "JLE", "JMP"]

BG_APP = "#F4F5F7"
BG_SURFACE = "#FFFFFF"
BG_MUTED = "#E5E7EB"
BORDER = "#D1D5DB"
TEXT_PRIMARY = "#111827"
TEXT_SECONDARY = "#4B5563"
TEXT_MUTED = "#9CA3AF"

# Colores CPU 0 (Azul), CPU 1 (Rojo), Ambas (Amarillo)
ACCENT_CPU0 = "#2563EB"
TINT_CPU0 = "#2563EB"
TINT_ALU0 = "#DBEAFE"

ACCENT_CPU1 = "#DC2626"
TINT_CPU1 = "#DC2626"
TINT_ALU1 = "#FEE2E2"

ACCENT_BOTH = "#FACC15"
TINT_BOTH = "#FACC15"

COLOR_ERROR = "#991B1B"


def desensamblar(crudo: int) -> str:
    """Convierte una instrucción de 16 bits a su texto legible Hack."""
    instr = decodificar(crudo)
    if instr.es_a:
        return f"@{instr.valor}"
    if instr.es_especial:
        if crudo == CPU1_START:
            return "CPU1_START"
        if crudo == CPU_STOP:
            return "CPU_STOP"
        if crudo == D_CPUID:
            return "D=CPUID"
        return f"ESPECIAL ({crudo:016b})"

    comp_bits = f"{instr.comp:06b}"
    tabla = COMP_M if instr.a else COMP_A
    comp_txt = tabla.get(comp_bits, f"?{comp_bits}")
    dest_txt = DEST_MNEM[instr.dest]
    jump_txt = JUMP_MNEM[instr.jump]

    texto = f"{dest_txt}={comp_txt}" if dest_txt else comp_txt
    if jump_txt:
        texto = f"{texto};{jump_txt}"
    return texto


class SimuladorGUI:
    def __init__(self, root: tk.Tk, ruta_inicial: str | None = None) -> None:
        self.root = root
        self.root.title("Hack Dual-CPU")
        self.root.geometry("1260x760")
        self.root.minsize(1050, 640)
        self.root.configure(bg=BG_SURFACE)

        self.ruta_hack: str | None = None
        self.rom = ROM()
        self.ram_inicial_manual: dict[int, int] = {}
        self.verificar_zonas = tk.BooleanVar(value=True)
        self.maquina = Maquina(rom=self.rom, verificar_zonas=True)

        self.corriendo = False
        self._after_id: str | None = None
        self.modo_ram = "no_cero"

        self._configurar_estilos()
        self._construir_ui()

        if ruta_inicial:
            self.cargar_archivo(ruta_inicial)
        else:
            self.actualizar_vista()

    def _configurar_estilos(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", background=BG_SURFACE, foreground=TEXT_PRIMARY,
                        font=("Segoe UI", 9))

        style.configure("TPanedwindow", background=BORDER)
        style.configure("Sash", sashthickness=5, gripcount=0, background=BG_APP)

        style.configure("TButton", background=BG_APP, foreground=TEXT_PRIMARY,
                        borderwidth=0, padding=(10, 6), font=("Segoe UI", 9))
        style.map("TButton",
                  background=[("active", BG_MUTED), ("disabled", BG_SURFACE)],
                  foreground=[("disabled", TEXT_MUTED)])

        style.configure("Primary.TButton", background=ACCENT_CPU0, foreground="#FFFFFF",
                        borderwidth=0, padding=(12, 6), font=("Segoe UI", 9, "bold"))
        style.map("Primary.TButton",
                  background=[("active", "#1E40AF"), ("disabled", "#BFDBFE")],
                  foreground=[("disabled", "#FFFFFF")])

        style.configure("Filter.TButton", background=BG_SURFACE, foreground=TEXT_SECONDARY,
                        borderwidth=0, padding=(8, 4), font=("Segoe UI", 8))
        style.map("Filter.TButton", background=[("active", BG_APP)])

        style.configure("FilterActive.TButton", background=BG_MUTED, foreground=TEXT_PRIMARY,
                        borderwidth=0, padding=(8, 4), font=("Segoe UI", 8, "bold"))

        style.configure("TCheckbutton", background=BG_SURFACE, foreground=TEXT_SECONDARY,
                        font=("Segoe UI", 9))
        style.map("TCheckbutton", background=[("active", BG_SURFACE)])

        style.configure("TScale", background=BG_SURFACE, troughcolor=BORDER)

        style.configure("Treeview", background=BG_SURFACE, fieldbackground=BG_SURFACE,
                        foreground=TEXT_PRIMARY, borderwidth=0, rowheight=24,
                        font=("Consolas", 9))
        style.configure("Treeview.Heading", background=BG_APP, foreground=TEXT_SECONDARY,
                        borderwidth=0, relief="flat", font=("Segoe UI", 8, "bold"))
        style.map("Treeview.Heading", background=[("active", BG_MUTED)])

        style.configure("Vertical.TScrollbar", background=BG_MUTED, troughcolor=BG_SURFACE,
                        borderwidth=0, arrowsize=12)

    # ---------------------------------------------------------
    # Construcción de la interfaz (con paneles redimensionables)
    # ---------------------------------------------------------
    def _divisor_h(self, padre: tk.Widget) -> tk.Frame:
        return tk.Frame(padre, bg=BORDER, height=1)

    def _crear_panel_alu(self, padre: tk.Widget, accent: str, tint: str) -> dict:
        """Esquema visual de la ALU integrado directamente sobre la superficie."""
        canvas = tk.Canvas(padre, width=370, height=116, bg=BG_SURFACE,
                           highlightthickness=0)

        # Entrada superior: D input
        canvas.create_text(4, 14, text="D input", anchor="w",
                           font=("Segoe UI", 8), fill=TEXT_SECONDARY)
        canvas.create_rectangle(4, 24, 102, 48, fill=BG_APP, outline=BORDER)
        d_val = canvas.create_text(53, 36, text="—",
                                   font=("Consolas", 10, "bold"), fill=TEXT_MUTED)
        canvas.create_line(102, 36, 136, 36, arrow=tk.LAST, width=1.2, fill=TEXT_MUTED)

        # Entrada inferior: M/A input
        ma_lbl = canvas.create_text(4, 68, text="M/A input", anchor="w",
                                    font=("Segoe UI", 8), fill=TEXT_SECONDARY)
        canvas.create_rectangle(4, 78, 102, 102, fill=BG_APP, outline=BORDER)
        ma_val = canvas.create_text(53, 90, text="—",
                                    font=("Consolas", 10, "bold"), fill=TEXT_MUTED)
        canvas.create_line(102, 90, 136, 90, arrow=tk.LAST, width=1.2, fill=TEXT_MUTED)

        # Símbolo de la ALU
        alu_poly = canvas.create_polygon(
            136, 14,
            136, 46,
            156, 63,
            136, 80,
            136, 112,
            228, 90,
            228, 36,
            fill=BG_APP, outline=BORDER, width=1.5
        )
        canvas.create_text(190, 44, text="ALU", font=("Segoe UI", 8, "bold"), fill=TEXT_SECONDARY)
        alu_op = canvas.create_text(190, 64, text="—", font=("Consolas", 10, "bold"), fill=TEXT_MUTED)
        alu_flags = canvas.create_text(190, 82, text="zr -  ng -",
                                       font=("Consolas", 8), fill=TEXT_MUTED)

        # Salida derecha: ALU output
        canvas.create_line(228, 63, 258, 63, arrow=tk.LAST, width=1.2, fill=TEXT_MUTED)
        canvas.create_text(258, 39, text="ALU output", anchor="w",
                           font=("Segoe UI", 8), fill=TEXT_SECONDARY)
        canvas.create_rectangle(258, 49, 364, 75, fill=BG_APP, outline=BORDER)
        out_val = canvas.create_text(311, 62, text="—",
                                     font=("Consolas", 10, "bold"), fill=TEXT_MUTED)
        out_dest = canvas.create_text(258, 88, text="", anchor="w",
                                      font=("Consolas", 8), fill=TEXT_SECONDARY)

        return {
            "canvas": canvas,
            "d_val": d_val,
            "ma_lbl": ma_lbl,
            "ma_val": ma_val,
            "alu_poly": alu_poly,
            "alu_op": alu_op,
            "alu_flags": alu_flags,
            "out_val": out_val,
            "out_dest": out_dest,
            "accent": accent,
            "tint": tint,
        }

    def _construir_ui(self) -> None:
        # 1. Barra superior
        barra = tk.Frame(self.root, bg=BG_SURFACE, padx=16, pady=10)
        barra.pack(fill="x")

        ttk.Button(barra, text="Cargar .hack", command=self.abrir_dialogo).pack(side="left", padx=(0, 12))

        self.btn_paso = ttk.Button(barra, text="Paso", command=self.dar_paso)
        self.btn_paso.pack(side="left", padx=(0, 6))

        self.btn_run = ttk.Button(barra, text="Ejecutar", style="Primary.TButton",
                                  command=self.iniciar_ejecucion)
        self.btn_run.pack(side="left", padx=(0, 6))

        self.btn_pausa = ttk.Button(barra, text="Pausar", command=self.pausar, state="disabled")
        self.btn_pausa.pack(side="left", padx=(0, 6))

        ttk.Button(barra, text="Reiniciar", command=self.reiniciar).pack(side="left", padx=(0, 16))

        tk.Label(barra, text="Velocidad", bg=BG_SURFACE, fg=TEXT_SECONDARY,
                 font=("Segoe UI", 8)).pack(side="left", padx=(0, 6))
        self.velocidad = tk.IntVar(value=50)
        ttk.Scale(barra, from_=1, to=100, orient="horizontal",
                  variable=self.velocidad, length=120).pack(side="left", padx=(0, 16))

        ttk.Checkbutton(
            barra,
            text="Verificar zonas RAM",
            variable=self.verificar_zonas,
            command=self._cambiar_verificacion_zonas,
        ).pack(side="left")

        self.lbl_ticks = tk.Label(barra, text="Ticks: 0", bg=BG_SURFACE,
                                  fg=TEXT_PRIMARY, font=("Consolas", 10, "bold"))
        self.lbl_ticks.pack(side="right")

        self.lbl_error = tk.Label(barra, text="", bg=BG_SURFACE,
                                  fg=COLOR_ERROR, font=("Segoe UI", 9, "bold"))
        self.lbl_error.pack(side="right", padx=(0, 14))

        self._divisor_h(self.root).pack(fill="x")

        # 2. PanedWindow horizontal para poder ajustar el ancho de ROM, CPUs y RAM
        cuerpo = ttk.PanedWindow(self.root, orient="horizontal")
        cuerpo.pack(fill="both", expand=True)

        # --- Columna 1: ROM ---
        col_rom = tk.Frame(cuerpo, bg=BG_SURFACE, padx=14, pady=12)
        cuerpo.add(col_rom, weight=4)

        hdr_rom = tk.Frame(col_rom, bg=BG_SURFACE)
        hdr_rom.pack(fill="x", pady=(0, 8))
        tk.Label(hdr_rom, text="ROM", bg=BG_SURFACE, fg=TEXT_PRIMARY,
                 font=("Segoe UI", 11, "bold")).pack(side="left")
        self.lbl_archivo = tk.Label(hdr_rom, text="", bg=BG_SURFACE,
                                    fg=TEXT_SECONDARY, font=("Segoe UI", 8))
        self.lbl_archivo.pack(side="right", anchor="s")

        rom_wrap = tk.Frame(col_rom, bg=BG_SURFACE)
        rom_wrap.pack(fill="both", expand=True)

        self.lista_rom = tk.Listbox(
            rom_wrap, font=("Consolas", 10), bg=BG_SURFACE, fg=TEXT_PRIMARY,
            bd=0, highlightthickness=0, activestyle="none", selectmode="browse",
            selectbackground=BG_MUTED, selectforeground=TEXT_PRIMARY
        )
        sb_rom = ttk.Scrollbar(rom_wrap, orient="vertical", command=self.lista_rom.yview)
        self.lista_rom.config(yscrollcommand=sb_rom.set)
        self.lista_rom.pack(side="left", fill="both", expand=True)
        sb_rom.pack(side="right", fill="y")

        # Leyenda abajo a la izquierda: Azul (CPU 0), Rojo (CPU 1), Amarillo (Ambas)
        leyenda = tk.Frame(col_rom, bg=BG_SURFACE, pady=6)
        leyenda.pack(fill="x")
        for texto, bg_col, fg_col in [
            (" CPU 0 ", TINT_CPU0, "#FFFFFF"),
            (" CPU 1 ", TINT_CPU1, "#FFFFFF"),
            (" Ambas ", TINT_BOTH, TEXT_PRIMARY),
        ]:
            tk.Label(
                leyenda, text=texto, bg=bg_col, fg=fg_col,
                font=("Segoe UI", 8, "bold")
            ).pack(side="left", padx=(0, 6))

        # --- Columna 2: CPUs + ALUs arriba y Eventos abajo ---
        col_centro = ttk.PanedWindow(cuerpo, orient="vertical")
        cuerpo.add(col_centro, weight=5)

        panel_cpus = tk.Frame(col_centro, bg=BG_SURFACE, padx=16, pady=12)
        col_centro.add(panel_cpus, weight=4)

        self.widgets_cpu = []
        for idx, accent, tint in [(0, ACCENT_CPU0, TINT_ALU0), (1, ACCENT_CPU1, TINT_ALU1)]:
            if idx == 1:
                self._divisor_h(panel_cpus).pack(fill="x", pady=10)

            bloque = tk.Frame(panel_cpus, bg=BG_SURFACE)
            bloque.pack(fill="x")

            fila_hdr = tk.Frame(bloque, bg=BG_SURFACE)
            fila_hdr.pack(fill="x", pady=(0, 6))

            tk.Frame(fila_hdr, bg=accent, width=3, height=16).pack(side="left", padx=(0, 8))
            tk.Label(fila_hdr, text=f"CPU {idx}", bg=BG_SURFACE, fg=TEXT_PRIMARY,
                     font=("Segoe UI", 11, "bold")).pack(side="left")

            lbl_act = tk.Label(fila_hdr, text="Detenida", bg=BG_SURFACE, fg=TEXT_MUTED,
                               font=("Segoe UI", 9))
            lbl_act.pack(side="left", padx=(10, 0))

            lbl_instr = tk.Label(fila_hdr, text="—", bg=BG_SURFACE, fg=accent,
                                 font=("Consolas", 10, "bold"))
            lbl_instr.pack(side="right")

            fila_regs = tk.Frame(bloque, bg=BG_SURFACE)
            fila_regs.pack(fill="x", pady=(0, 6))

            regs_ui = {}
            for key, titulo in [("pc", "PC"), ("a", "A"), ("d", "D"), ("m", "M[A]")]:
                celda = tk.Frame(fila_regs, bg=BG_SURFACE)
                celda.pack(side="left", padx=(0, 22))
                tk.Label(celda, text=titulo, bg=BG_SURFACE, fg=TEXT_SECONDARY,
                         font=("Segoe UI", 8)).pack(anchor="w")
                val_lbl = tk.Label(celda, text="0", bg=BG_SURFACE, fg=TEXT_PRIMARY,
                                   font=("Consolas", 12, "bold"))
                val_lbl.pack(anchor="w")
                regs_ui[key] = val_lbl

            alu_ui = self._crear_panel_alu(bloque, accent, tint)
            alu_ui["canvas"].pack(anchor="w", pady=(2, 0))

            self.widgets_cpu.append({
                "estado": lbl_act,
                "instr": lbl_instr,
                "pc": regs_ui["pc"],
                "a": regs_ui["a"],
                "d": regs_ui["d"],
                "m": regs_ui["m"],
                "alu": alu_ui,
                "accent": accent,
            })

        panel_eventos = tk.Frame(col_centro, bg=BG_SURFACE, padx=16, pady=10)
        col_centro.add(panel_eventos, weight=1)

        tk.Label(panel_eventos, text="Eventos", bg=BG_SURFACE, fg=TEXT_PRIMARY,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(0, 4))

        log_wrap = tk.Frame(panel_eventos, bg=BG_SURFACE)
        log_wrap.pack(fill="both", expand=True)

        self.txt_log = tk.Text(
            log_wrap, height=4, font=("Consolas", 8), bg=BG_APP, fg=TEXT_SECONDARY,
            bd=0, highlightthickness=0, padx=8, pady=6, state="disabled", wrap="word"
        )
        sb_log = ttk.Scrollbar(log_wrap, orient="vertical", command=self.txt_log.yview)
        self.txt_log.config(yscrollcommand=sb_log.set)
        self.txt_log.pack(side="left", fill="both", expand=True)
        sb_log.pack(side="right", fill="y")

        # --- Columna 3: RAM ---
        col_ram = tk.Frame(cuerpo, bg=BG_SURFACE, padx=14, pady=12)
        cuerpo.add(col_ram, weight=4)

        hdr_ram = tk.Frame(col_ram, bg=BG_SURFACE)
        hdr_ram.pack(fill="x", pady=(0, 8))
        tk.Label(hdr_ram, text="RAM", bg=BG_SURFACE, fg=TEXT_PRIMARY,
                 font=("Segoe UI", 11, "bold")).pack(side="left")

        filtros = tk.Frame(hdr_ram, bg=BG_SURFACE)
        filtros.pack(side="right")
        self.btn_filtros = {}
        for clave, etiqueta in [
            ("no_cero", "Modificadas"),
            ("cpu0", "CPU 0"),
            ("cpu1", "CPU 1"),
            ("bandera", "Bandera"),
        ]:
            btn = ttk.Button(
                filtros,
                text=etiqueta,
                style="FilterActive.TButton" if clave == self.modo_ram else "Filter.TButton",
                command=lambda c=clave: self.cambiar_vista_ram(c),
            )
            btn.pack(side="left", padx=2)
            self.btn_filtros[clave] = btn

        ram_wrap = tk.Frame(col_ram, bg=BG_SURFACE)
        ram_wrap.pack(fill="both", expand=True)

        cols = ("dir", "val", "hex", "zona")
        self.tabla_ram = ttk.Treeview(ram_wrap, columns=cols, show="headings", height=18)
        self.tabla_ram.heading("dir", text="Dir")
        self.tabla_ram.heading("val", text="Valor")
        self.tabla_ram.heading("hex", text="Hex")
        self.tabla_ram.heading("zona", text="Zona")
        self.tabla_ram.column("dir", width=65, anchor="e")
        self.tabla_ram.column("val", width=80, anchor="e")
        self.tabla_ram.column("hex", width=75, anchor="center")
        self.tabla_ram.column("zona", width=75, anchor="center")

        sb_ram = ttk.Scrollbar(ram_wrap, orient="vertical", command=self.tabla_ram.yview)
        self.tabla_ram.config(yscrollcommand=sb_ram.set)
        self.tabla_ram.pack(side="left", fill="both", expand=True)
        sb_ram.pack(side="right", fill="y")

        self._divisor_h(col_ram).pack(fill="x", pady=(8, 8))

        editor_ram = tk.Frame(col_ram, bg=BG_SURFACE)
        editor_ram.pack(fill="x")
        tk.Label(editor_ram, text="Dir", bg=BG_SURFACE, fg=TEXT_SECONDARY,
                 font=("Segoe UI", 8)).pack(side="left")
        self.ent_dir = tk.Entry(editor_ram, width=7, font=("Consolas", 9),
                                bg=BG_APP, fg=TEXT_PRIMARY, bd=0,
                                highlightthickness=1, highlightbackground=BORDER)
        self.ent_dir.pack(side="left", padx=(4, 10), ipady=3)
        tk.Label(editor_ram, text="Valor", bg=BG_SURFACE, fg=TEXT_SECONDARY,
                 font=("Segoe UI", 8)).pack(side="left")
        self.ent_val = tk.Entry(editor_ram, width=8, font=("Consolas", 9),
                                bg=BG_APP, fg=TEXT_PRIMARY, bd=0,
                                highlightthickness=1, highlightbackground=BORDER)
        self.ent_val.pack(side="left", padx=(4, 10), ipady=3)
        ttk.Button(editor_ram, text="Escribir", command=self.escribir_ram_manual).pack(side="left")

    # ---------------------------------------------------------
    # Lógica de carga, control y ejecución
    # ---------------------------------------------------------
    def log(self, mensaje: str) -> None:
        self.txt_log.config(state="normal")
        self.txt_log.insert("end", mensaje + "\n")
        self.txt_log.see("end")
        self.txt_log.config(state="disabled")

    def abrir_dialogo(self) -> None:
        ruta = filedialog.askopenfilename(
            title="Seleccionar archivo .hack",
            filetypes=[("Archivos Hack", "*.hack"), ("Todos", "*.*")],
        )
        if ruta:
            self.cargar_archivo(ruta)

    def cargar_archivo(self, ruta: str) -> None:
        self.pausar()
        try:
            nueva_rom = cargar_hack(ruta)
        except (OSError, ValueError, MemoryError) as e:
            messagebox.showerror("Error al cargar", str(e))
            return

        self.ruta_hack = ruta
        self.rom = nueva_rom
        self.ram_inicial_manual.clear()
        self.lbl_archivo.config(text=f"{Path(ruta).name} · {self.rom.largo_programa} instr.")
        self._poblar_rom()
        self.reiniciar()
        self.log(f"Cargado '{Path(ruta).name}' ({self.rom.largo_programa} instrucciones).")

    def _poblar_rom(self) -> None:
        self.lista_rom.delete(0, "end")
        for i in range(self.rom.largo_programa):
            crudo = self.rom.leer(i)
            asm = desensamblar(crudo)
            self.lista_rom.insert("end", f"{i:04d}  {crudo:016b}   {asm}")

    def reiniciar(self) -> None:
        self.pausar()
        self.lbl_error.config(text="")
        self.maquina = Maquina(rom=self.rom, verificar_zonas=self.verificar_zonas.get())
        for d, v in self.ram_inicial_manual.items():
            self.maquina.ram.escribir(d, v)

        if self.rom.largo_programa > 0:
            self.log("Máquina reiniciada.")
        self.actualizar_vista()

    def _cambiar_verificacion_zonas(self) -> None:
        estado = self.verificar_zonas.get()
        for cpu in self.maquina.cpus:
            cpu.ram._verificar = estado
        self.log(f"Protección de zonas RAM: {'activa' if estado else 'desactivada'}.")

    def escribir_ram_manual(self) -> None:
        try:
            d = int(self.ent_dir.get())
            v = int(self.ent_val.get())
            self.maquina.ram.escribir(d, v)
            self.ram_inicial_manual[d] = v & 0xFFFF
            self.log(f"RAM[{d}] = {v}")
            self.actualizar_vista()
        except (ValueError, IndexError) as e:
            messagebox.showerror("Error en RAM", str(e))

    def _ejecutar_un_tick_seguro(self) -> bool:
        if self.rom.largo_programa == 0 or not self.maquina.hay_cpu_activa():
            self.pausar()
            return False

        cpu1_antes = self.maquina.cpu1.activa
        cpu0_antes = self.maquina.cpu0.activa
        try:
            self.maquina.tick()
        except (IndexError, ValueError, ViolacionDeZona, InstruccionInvalida) as e:
            self.pausar()
            self.lbl_error.config(text=f"ERROR tick {self.maquina.ticks}: {type(e).__name__}")
            self.log(f"Error en tick {self.maquina.ticks}: {type(e).__name__}: {e}")
            self.actualizar_vista()
            messagebox.showerror("Error en ejecución", f"{type(e).__name__}: {e}")
            return False

        if not cpu1_antes and self.maquina.cpu1.activa:
            self.log(f"Tick {self.maquina.ticks}: CPU 1 iniciada en PC={self.maquina.cpu1.PC}")
        if cpu1_antes and not self.maquina.cpu1.activa:
            self.log(f"Tick {self.maquina.ticks}: CPU 1 detenida")
        if cpu0_antes and not self.maquina.cpu0.activa:
            self.log(f"Tick {self.maquina.ticks}: CPU 0 detenida")

        if not self.maquina.hay_cpu_activa():
            self.pausar()
            self.log(f"Completado en {self.maquina.ticks} ticks.")
            return False
        return True

    def dar_paso(self) -> None:
        self._ejecutar_un_tick_seguro()
        self.actualizar_vista()

    def iniciar_ejecucion(self) -> None:
        if self.rom.largo_programa == 0:
            messagebox.showinfo("Aviso", "Carga un archivo .hack para ejecutar.")
            return
        if not self.maquina.hay_cpu_activa():
            return
        self.corriendo = True
        self.btn_run.config(state="disabled")
        self.btn_paso.config(state="disabled")
        self.btn_pausa.config(state="normal")
        self._bucle_ejecucion()

    def _bucle_ejecucion(self) -> None:
        if not self.corriendo:
            return

        vel = self.velocidad.get()
        pasos_por_frame = 1 if vel < 85 else (vel - 80)
        delay_ms = max(10, int(600 - vel * 5.9)) if vel < 85 else 10

        seguir = True
        for _ in range(pasos_por_frame):
            seguir = self._ejecutar_un_tick_seguro()
            if not seguir:
                break

        self.actualizar_vista()
        if seguir and self.corriendo:
            self._after_id = self.root.after(delay_ms, self._bucle_ejecucion)

    def pausar(self) -> None:
        self.corriendo = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self.btn_run.config(state="normal")
        self.btn_paso.config(state="normal")
        self.btn_pausa.config(state="disabled")

    # ---------------------------------------------------------
    # Actualización visual
    # ---------------------------------------------------------
    def cambiar_vista_ram(self, modo: str) -> None:
        self.modo_ram = modo
        for clave, btn in self.btn_filtros.items():
            btn.config(style="FilterActive.TButton" if clave == modo else "Filter.TButton")
        self._actualizar_ram()

    def actualizar_vista(self) -> None:
        self.lbl_ticks.config(text=f"Ticks: {self.maquina.ticks}")
        self._actualizar_rom()
        self._actualizar_cpus()
        self._actualizar_ram()

    def _actualizar_rom(self) -> None:
        total = self.rom.largo_programa
        for i in range(total):
            self.lista_rom.itemconfig(i, bg=BG_SURFACE, fg=TEXT_PRIMARY)

        pc0 = self.maquina.cpu0.PC if self.maquina.cpu0.activa else -1
        pc1 = self.maquina.cpu1.PC if self.maquina.cpu1.activa else -1

        if 0 <= pc0 < total and pc0 == pc1:
            self.lista_rom.itemconfig(pc0, bg=TINT_BOTH, fg=TEXT_PRIMARY)
            self.lista_rom.see(pc0)
        else:
            if 0 <= pc0 < total:
                self.lista_rom.itemconfig(pc0, bg=TINT_CPU0, fg="#FFFFFF")
                self.lista_rom.see(pc0)
            if 0 <= pc1 < total:
                self.lista_rom.itemconfig(pc1, bg=TINT_CPU1, fg="#FFFFFF")

    def _actualizar_cpus(self) -> None:
        for cpu, w in zip(self.maquina.cpus, self.widgets_cpu):
            if cpu.activa:
                w["estado"].config(text="Activa", fg=w["accent"])
            else:
                w["estado"].config(text="Detenida", fg=TEXT_MUTED)

            w["pc"].config(text=str(cpu.PC))
            w["a"].config(text=str(a_entero_con_signo(cpu.A)))
            w["d"].config(text=str(a_entero_con_signo(cpu.D)))

            try:
                m_val = a_entero_con_signo(self.maquina.ram.leer(cpu.A))
                w["m"].config(text=str(m_val))
            except IndexError:
                w["m"].config(text="—")

            if self.rom.largo_programa > 0 and 0 <= cpu.PC < ROM.TAMANO and cpu.activa:
                w["instr"].config(text=desensamblar(self.rom.leer(cpu.PC)), fg=w["accent"])
            else:
                w["instr"].config(text="—", fg=TEXT_MUTED)

            a = w["alu"]
            c = a["canvas"]
            if cpu.alu_activa:
                d_txt = str(a_entero_con_signo(cpu.alu_d_in))
                ma_txt = str(a_entero_con_signo(cpu.alu_ma_in))
                out_txt = str(a_entero_con_signo(cpu.alu_out))

                comp_bits = f"{cpu.alu_comp:06b}"
                tabla = COMP_M if cpu.alu_fuente_y == "M" else COMP_A
                op_txt = tabla.get(comp_bits, comp_bits)
                flags_txt = f"zr {int(cpu.alu_zr)}  ng {int(cpu.alu_ng)}"
                dest_str = DEST_MNEM[cpu.alu_dest]
                dest_txt = f"-> {dest_str}" if dest_str else "sin destino"

                c.itemconfig(a["d_val"], text=d_txt, fill=TEXT_PRIMARY)
                c.itemconfig(a["ma_lbl"], text=f"M/A input ({cpu.alu_fuente_y})")
                c.itemconfig(a["ma_val"], text=ma_txt, fill=TEXT_PRIMARY)
                c.itemconfig(a["alu_poly"], fill=a["tint"], outline=a["accent"])
                c.itemconfig(a["alu_op"], text=op_txt, fill=a["accent"])
                c.itemconfig(a["alu_flags"], text=flags_txt, fill=TEXT_SECONDARY)
                c.itemconfig(a["out_val"], text=out_txt, fill=TEXT_PRIMARY)
                c.itemconfig(a["out_dest"], text=dest_txt, fill=TEXT_SECONDARY)
            else:
                c.itemconfig(a["d_val"], text="—", fill=TEXT_MUTED)
                c.itemconfig(a["ma_lbl"], text="M/A input")
                c.itemconfig(a["ma_val"], text="—", fill=TEXT_MUTED)
                c.itemconfig(a["alu_poly"], fill=BG_APP, outline=BORDER)
                c.itemconfig(a["alu_op"], text="—", fill=TEXT_MUTED)
                c.itemconfig(a["alu_flags"], text="zr -  ng -", fill=TEXT_MUTED)
                c.itemconfig(a["out_val"], text="—", fill=TEXT_MUTED)
                c.itemconfig(a["out_dest"], text="", fill=TEXT_MUTED)

    def _actualizar_ram(self) -> None:
        for item in self.tabla_ram.get_children():
            self.tabla_ram.delete(item)

        ram = self.maquina.ram
        if self.modo_ram == "no_cero":
            direcciones = [
                i for i in range(RAM.TAMANO)
                if ram.leer(i) != 0 or i == RAM.DIR_BANDERA
            ]
            if len(direcciones) <= 1:
                direcciones = list(range(0, 12)) + [RAM.DIR_BANDERA]
        elif self.modo_ram == "cpu0":
            direcciones = list(range(0, 48))
        elif self.modo_ram == "cpu1":
            direcciones = list(range(RAM.ZONA_CPU1_INICIO, RAM.ZONA_CPU1_INICIO + 48))
        else:
            direcciones = list(range(RAM.DIR_BANDERA - 15, RAM.DIR_BANDERA + 1))

        for d in direcciones[:150]:
            val_u = ram.leer(d)
            val_s = ram.leer_con_signo(d)
            if d == RAM.DIR_BANDERA:
                zona = "Bandera"
            elif d <= RAM.ZONA_CPU0_FIN:
                zona = "CPU 0"
            else:
                zona = "CPU 1"
            self.tabla_ram.insert("", "end", values=(d, val_s, f"0x{val_u:04X}", zona))


def main() -> None:
    ruta = sys.argv[1] if len(sys.argv) > 1 else None
    root = tk.Tk()
    SimuladorGUI(root, ruta_inicial=ruta)
    root.mainloop()


if __name__ == "__main__":
    main()