# Las 18 combinaciones válidas de los 6 bits de control (zx, nx, zy, ny, f, no)
COMP_VALIDOS = {
    "101010": "0",
    "111111": "1",
    "111010": "-1",
    "001100": "D",
    "110000": "A/M",
    "001101": "!D",
    "110001": "!A/!M",
    "001111": "-D",
    "110011": "-A/-M",
    "011111": "D+1",
    "110111": "A+1/M+1",
    "001110": "D-1",
    "110010": "A-1/M-1",
    "000010": "D+A/D+M",
    "010011": "D-A/D-M",
    "000111": "A-D/M-D",
    "000000": "D&A/D&M",
    "010101": "D|A/D|M",
}


def alu(x, y, comp):
    """
    Simula la ALU de 16 bits del computador Hack.

    Parámetros:
        x (int): Entrada X (registro D), en 16 bits.
        y (int): Entrada Y (registro A si bit a=0, o RAM[A] si bit a=1), en 16 bits.
        comp (str | int): Campo comp de 6 bits ('c1..c6') o 7 bits ('a c1..c6').

    Retorna:
        tuple: (salida, zr, ng)
            - salida (int): Resultado de 16 bits (0 a 65535).
            - zr (bool): True si salida == 0.
            - ng (bool): True si salida < 0 en complemento a 2 (bit 15 == 1).
    """
    # Normalizar comp a string de 6 bits (zx, nx, zy, ny, f, no)
    if isinstance(comp, int):
        bits = f"{comp:06b}"
    elif isinstance(comp, str):
        bits = comp[1:] if len(comp) == 7 else comp
    else:
        raise TypeError("comp debe ser un string binario de 6 o 7 bits, o un entero.")

    if bits not in COMP_VALIDOS:
        raise ValueError(f"Combinación comp inválida para la ALU Hack: '{bits}'")

    # Asegurar entradas de 16 bits
    x &= 0xFFFF
    y &= 0xFFFF

    zx, nx, zy, ny, f, no = (bit == "1" for bit in bits)

    # Etapa X
    if zx:
        x = 0
    if nx:
        x = (~x) & 0xFFFF

    # Etapa Y
    if zy:
        y = 0
    if ny:
        y = (~y) & 0xFFFF

    # Operación aritmética o lógica
    if f:
        salida = (x + y) & 0xFFFF
    else:
        salida = (x & y) & 0xFFFF

    # Negación de salida
    if no:
        salida = (~salida) & 0xFFFF

    # Flags de estado
    zr = (salida == 0)
    ng = (salida & 0x8000) != 0  # Bit 15 en 1 significa negativo en complemento a 2

    return salida, zr, ng


def a_entero_con_signo(valor):
    """Utilidad para mostrar un valor de 16 bits en formato decimal con signo (-32768 a 32767)."""
    valor &= 0xFFFF
    return valor - 0x10000 if (valor & 0x8000) else valor


if __name__ == "__main__":
    # Pruebas rápidas de la ALU
    print("5 + 3 =", alu(5, 3, "000010"))          # D+A -> (8, False, False)
    print("3 - 5 =", a_entero_con_signo(alu(3, 5, "010011")[0]))  # D-A -> -2
    print("0 == 0:", alu(5, 5, "010011"))          # D-A -> (0, True, False)