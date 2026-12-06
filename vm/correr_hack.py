"""Ejecuta un programa .hack en la CPU y guarda la traza como evidencia.

Ejemplos (desde la raíz del repositorio):
    python vm/correr_hack.py vm/Add.hack --pasos 20
    python vm/correr_hack.py vm/Max.hack --pasos 60 --ram 0=3 --ram 1=7
    python vm/correr_hack.py vm/Mult.hack --pasos 500 --ram 0=6 --ram 1=7 \
        --salida docs/traza_mult_6x7.txt
"""
import argparse
from pathlib import Path

from cargador import cargar_hack
from cpu import CPU, InstruccionInvalida
from memoria import RAM
from traza import linea_traza, volcar_ram

RAIZ = Path(__file__).resolve().parent.parent


def parsear_ram(texto: str) -> tuple[int, int]:
    """Convierte 'DIRECCION=VALOR' (por ejemplo '0=2') en una tupla de enteros."""
    try:
        direccion, valor = texto.split("=")
        return int(direccion), int(valor)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"'{texto}' no tiene el formato DIRECCION=VALOR (ejemplo: 0=2)")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Ejecuta un .hack en la CPU y guarda la traza en un archivo.")
    parser.add_argument("hack", help="ruta al archivo .hack")
    parser.add_argument("--pasos", type=int, default=1000,
                        help="cantidad de instrucciones a ejecutar (por defecto 1000)")
    parser.add_argument("--ram", action="append", type=parsear_ram, default=[],
                        metavar="DIR=VALOR",
                        help="valor inicial de una posición de RAM (se puede repetir)")
    parser.add_argument("--volcar", nargs=2, type=int, default=[0, 16],
                        metavar=("DESDE", "HASTA"),
                        help="rango de RAM a volcar al final (por defecto 0 16)")
    parser.add_argument("--salida",
                        help="archivo de la traza (por defecto "
                             "docs/traza_<programa>.txt)")
    args = parser.parse_args(argv)

    try:
        rom = cargar_hack(args.hack)
    except (OSError, ValueError, MemoryError) as e:
        print(f"error: no se pudo cargar '{args.hack}': {e}")
        return 2

    ram = RAM()
    try:
        for direccion, valor in args.ram:
            ram.escribir(direccion, valor)
    except IndexError as e:
        print(f"error: {e}")
        return 2

    ruta_salida = (Path(args.salida) if args.salida else
                   RAIZ / "docs" / f"traza_{Path(args.hack).stem}.txt")

    cpu = CPU(rom, ram)
    ram_inicial = ", ".join(f"RAM[{d}]={v}" for d, v in args.ram) or "(todo en 0)"
    lineas = [
        f"Programa: {args.hack}",
        f"Instrucciones cargadas: {rom.largo_programa}",
        f"Pasos pedidos: {args.pasos}",
        f"RAM inicial: {ram_inicial}",
        "",
        "Traza (estado ANTES de ejecutar cada paso):",
    ]

    ejecutados = 0
    error = None
    for paso in range(args.pasos):
        try:
            lineas.append(f"t={paso:05d}  {linea_traza(cpu)}")
            cpu.step()
        except (IndexError, ValueError, NotImplementedError,
                InstruccionInvalida) as e:
            error = f"{type(e).__name__}: {e}"
            break
        ejecutados += 1

    desde, hasta = args.volcar
    hasta = min(hasta, RAM.TAMANO)
    lineas += ["", f"Pasos ejecutados: {ejecutados}"]
    if error:
        lineas.append(f"La ejecución se detuvo por un error -> {error}")
    lineas += [f"Estado final: PC={cpu.PC}  A={cpu.A}  D={cpu.D}",
               "", f"Volcado de RAM [{desde}, {hasta}):", volcar_ram(ram, desde, hasta)]

    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    ruta_salida.write_text("\n".join(lineas) + "\n", encoding="utf-8")

    print(f"Pasos ejecutados: {ejecutados}"
          + (f"  (detenido por error: {error})" if error else ""))
    print(f"Estado final: PC={cpu.PC}  A={cpu.A}  D={cpu.D}")
    print(volcar_ram(ram, desde, hasta))
    print(f"Traza guardada en: {ruta_salida}")
    return 1 if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
