"""Ejecuta un .hack en la máquina de dos CPUs y guarda la traza como evidencia.

Mientras no existan las instrucciones nuevas (paso 4), CPU 1 se puede arrancar
a mano con --cpu1-pc.

Ejemplos (desde la raíz del repositorio):
    python vm/correr_maquina.py vm/Add.hack --ticks 20
    python vm/correr_maquina.py vm/dos_cpus.hack --ticks 50 --cpu1-pc 6 \
        --volcar 8190 8196
"""
import argparse
from pathlib import Path

from cargador import cargar_hack
from cpu import InstruccionInvalida
from correr_hack import RAIZ, parsear_ram
from maquina import Maquina, ViolacionDeZona
from memoria import RAM
from traza import linea_traza_maquina, volcar_ram


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ejecuta un .hack en la máquina de 2 CPUs y guarda la traza.")
    parser.add_argument("hack", help="ruta al archivo .hack")
    parser.add_argument("--ticks", type=int, default=1000,
                        help="máximo de ticks a ejecutar (por defecto 1000)")
    parser.add_argument("--cpu1-pc", type=int, default=None, metavar="PC",
                        help="arranca la CPU 1 en esta dirección desde el tick 0")
    parser.add_argument("--ram", action="append", type=parsear_ram, default=[],
                        metavar="DIR=VALOR", help="valor inicial de RAM (repetible)")
    parser.add_argument("--volcar", nargs=2, type=int, default=[0, 16],
                        metavar=("DESDE", "HASTA"),
                        help="rango de RAM a volcar al final (por defecto 0 16)")
    parser.add_argument("--sin-zonas", action="store_true",
                        help="desactiva la verificación de zonas de escritura")
    parser.add_argument("--salida", help="archivo de la traza (por defecto "
                        "docs/traza_<programa>_2cpu.txt)")
    args = parser.parse_args(argv)

    try:
        rom = cargar_hack(args.hack)
    except (OSError, ValueError, MemoryError) as e:
        print(f"error: no se pudo cargar '{args.hack}': {e}")
        return 2

    maquina = Maquina(rom=rom, verificar_zonas=not args.sin_zonas)
    try:
        for direccion, valor in args.ram:
            maquina.ram.escribir(direccion, valor)
    except IndexError as e:
        print(f"error: {e}")
        return 2
    if args.cpu1_pc is not None:
        maquina.arrancar_cpu1(args.cpu1_pc)

    ruta_salida = (Path(args.salida) if args.salida else RAIZ / "docs"
                   / f"traza_{Path(args.hack).stem}_2cpu.txt")
    ram_inicial = ", ".join(f"RAM[{d}]={v}" for d, v in args.ram) or "(todo en 0)"
    lineas = [
        f"Programa: {args.hack}",
        f"Instrucciones cargadas: {rom.largo_programa}",
        f"Ticks máximos: {args.ticks}",
        f"CPU 1 arrancada en PC: "
        + (str(args.cpu1_pc) if args.cpu1_pc is not None else "(no)"),
        f"Zonas de escritura verificadas: {'no' if args.sin_zonas else 'sí'}",
        f"RAM inicial: {ram_inicial}",
        "",
        "Traza (estado ANTES de cada tick; orden fijo CPU0 -> CPU1):",
    ]

    error = None
    while maquina.ticks < args.ticks and maquina.hay_cpu_activa():
        try:
            lineas.append(linea_traza_maquina(maquina))
            maquina.tick()
        except (IndexError, ValueError, NotImplementedError, ViolacionDeZona,
                InstruccionInvalida) as e:
            error = f"{type(e).__name__}: {e}"
            break

    desde, hasta = args.volcar
    hasta = min(hasta, RAM.TAMANO)
    lineas += ["", f"Ticks ejecutados: {maquina.ticks}"]
    if error:
        lineas.append(f"La ejecución se detuvo por un error -> {error}")
    elif not maquina.hay_cpu_activa():
        lineas.append("Ninguna CPU activa: la máquina terminó.")
    for cpu in maquina.cpus:
        lineas.append(f"Estado final CPU{cpu.id}: PC={cpu.PC}  A={cpu.A}  D={cpu.D}"
                      f"  activa={cpu.activa}")
    lineas += ["", f"Volcado de RAM [{desde}, {hasta}):",
               volcar_ram(maquina.ram, desde, hasta)]

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"Ticks ejecutados: {maquina.ticks}"
          + (f"  (detenido por error: {error})" if error else ""))
    for cpu in maquina.cpus:
        print(f"CPU{cpu.id}: PC={cpu.PC}  A={cpu.A}  D={cpu.D}  activa={cpu.activa}")
    print(volcar_ram(maquina.ram, desde, hasta))
    print(f"Traza guardada en: {ruta_salida}")
    return 1 if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
