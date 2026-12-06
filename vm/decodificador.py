"""Decodificador de instrucciones Hack."""
from dataclasses import dataclass


# Instrucciones nuevas de la ISA (prefijo 101), acordadas con el subequipo A.
CPU1_START = 0b1010000000000000  # CPU 0 activa la CPU 1 con PC = A
CPU_STOP = 0b1010000000000001    # detiene la CPU que la ejecuta
D_CPUID = 0b1010000000000010     # D = id de la CPU que la ejecuta


@dataclass(frozen=True)
class Instruccion:
    """Instrucción Hack ya separada en sus campos."""
    es_a: bool   # True si es A-instruction (bit 15 = 0)
    valor: int   # A-instruction: constante de 15 bits; C-instruction: 0
    a: int       # bit 12: 0 -> y = A, 1 -> y = M
    comp: int    # bits 11..6 (6 bits de control de la ALU)
    dest: int    # bits 5..3 como número: 0b100 = A, 0b010 = D, 0b001 = M
    jump: int    # bits 2..0 como número: 0b100 = <0, 0b010 = ==0, 0b001 = >0
    es_especial: bool = False  # prefijo 101 (CPU1_START, CPU_STOP, D=CPUID)
    crudo: int = 0             # la instrucción original de 16 bits


def decodificar(instr: int) -> Instruccion:
    """Separa una instrucción de 16 bits en sus campos."""
    instr &= 0xFFFF
    if (instr & 0x8000) == 0:
        return Instruccion(es_a=True, valor=instr, a=0, comp=0, dest=0,
                           jump=0, crudo=instr)
    if (instr >> 13) != 0b111:  # 101...: instrucciones nuevas de la ISA
        return Instruccion(es_a=False, valor=0, a=0, comp=0, dest=0, jump=0,
                           es_especial=True, crudo=instr)
    return Instruccion(
        es_a=False,
        valor=0,
        a=(instr >> 12) & 1,
        comp=(instr >> 6) & 0x3F,
        dest=(instr >> 3) & 0x7,
        jump=instr & 0x7,
        crudo=instr,
    )


def debe_saltar(jump: int, zr: bool, ng: bool) -> bool:
    """Decide si se salta según los bits jump y las banderas de la ALU."""
    positivo = (not zr) and (not ng)
    return bool(
        ((jump & 0b100) and ng)
        or ((jump & 0b010) and zr)
        or ((jump & 0b001) and positivo)
    )
