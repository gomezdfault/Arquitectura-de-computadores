from tablas_codigo import NUEVAS_ISA, DEST, COMP, JUMP


def limpiar_linea(linea):
    # Quita los comentarios // y todos los espacios en blanco
    if "//" in linea:
        linea = linea.split("//")[0]
    return "".join(linea.split())


def traducir_tipo_c(inst):
    dest = ""
    comp = inst
    jump = ""

    if "=" in comp:
        dest, comp = comp.split("=")
    if ";" in comp:
        comp, jump = comp.split(";")

    return "111" + COMP[comp] + DEST[dest] + JUMP[jump]


def ensamblar(ruta_asm, ruta_hack):
    # Cargamos los simbolos predefinidos de Hack
    tabla_simbolos = {f"R{i}": i for i in range(16)}
    tabla_simbolos.update({
        "SP": 0,
        "LCL": 1,
        "ARG": 2,
        "THIS": 3,
        "THAT": 4,
        "SCREEN": 16384,
        "KBD": 24576,
    })
    siguiente_ram = 16

    with open(ruta_asm, "r", encoding="utf-8") as f:
        lineas_crudas = f.readlines()

    # Primera pasada: limpiamos lineas y guardamos las posiciones de las etiquetas
    instrucciones = []
    linea_rom = 0
    for linea in lineas_crudas:
        limpia = limpiar_linea(linea)
        if not limpia:
            continue

        if limpia.startswith("(") and limpia.endswith(")"):
            etiqueta = limpia[1:-1]
            tabla_simbolos[etiqueta] = linea_rom
        else:
            instrucciones.append(limpia)
            linea_rom += 1

    # Segunda pasada: traducimos cada instruccion a 16 bits
    salida_binaria = []
    for inst in instrucciones:
        if inst.startswith("@"):
            simbolo = inst[1:]
            if simbolo.isdigit():
                valor = int(simbolo)
            else:
                if simbolo not in tabla_simbolos:
                    tabla_simbolos[simbolo] = siguiente_ram
                    siguiente_ram += 1
                valor = tabla_simbolos[simbolo]
            # Convierte a binario de 16 bits rellenando con ceros a la izquierda
            salida_binaria.append(f"{valor:016b}")

        elif inst in NUEVAS_ISA:
            salida_binaria.append(NUEVAS_ISA[inst])

        else:
            salida_binaria.append(traducir_tipo_c(inst))

    with open(ruta_hack, "w", encoding="utf-8") as f:
        for linea in salida_binaria:
            f.write(linea + "\n")