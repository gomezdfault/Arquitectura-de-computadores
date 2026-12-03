"""Herramientas de depuración: traza por instrucción y volcado de RAM."""
from cpu import CPU
from memoria import RAM


def linea_traza(cpu: CPU) -> str:
    """Una línea con PC, instrucción pendiente, A, D y M[A]."""
    instr = cpu.rom.leer(cpu.PC)
    try:
        m = f"{cpu.ram.leer(cpu.A):5d}"
    except IndexError:
        m = "  ---"  # A apunta fuera de la RAM
    return (f"PC={cpu.PC:5d}  instr={instr:016b}  "
            f"A={cpu.A:5d}  D={cpu.D:5d}  M[A]={m}")


def volcar_ram(ram: RAM, desde: int, hasta: int) -> str:
    """Volcado de RAM[desde:hasta], 8 palabras por fila."""
    valores = [ram.leer(i) for i in range(desde, hasta)]
    filas = []
    for i in range(0, len(valores), 8):
        trozo = " ".join(f"{v:5d}" for v in valores[i:i + 8])
        filas.append(f"RAM[{desde + i:5d}]: {trozo}")
    return "\n".join(filas)


def linea_traza_maquina(maquina) -> str:
    """Una línea con el tick y el estado de CADA CPU (o '(detenida)')."""
    partes = [f"tick={maquina.ticks:05d}"]
    for cpu in maquina.cpus:
        estado = linea_traza(cpu) if cpu.activa else "(detenida)"
        partes.append(f"CPU{cpu.id} {estado}")
    return " | ".join(partes)
