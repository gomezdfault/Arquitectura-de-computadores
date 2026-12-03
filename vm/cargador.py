from memoria import ROM


def cargar_hack(ruta_archivo, rom=None):
    """
    Lee un archivo .hack, valida que cada línea tenga 16 bits ('0' y '1')
    y lo carga en una instancia de ROM de 32K.

    Parámetros:
        ruta_archivo (str): Ruta al archivo .hack generado por el Subequipo A.
        rom (ROM | None): Instancia de ROM existente. Si es None, crea una nueva.

    Retorna:
        ROM: La ROM cargada con las instrucciones del programa.
    """
    if rom is None:
        rom = ROM()

    instrucciones = []

    with open(ruta_archivo, "r", encoding="utf-8") as archivo:
        for num_linea, linea_cruda in enumerate(archivo, start=1):
            linea = linea_cruda.strip()

            # Ignorar líneas en blanco
            if not linea:
                continue

            # Validar largo exacto de 16 bits
            if len(linea) != 16:
                raise ValueError(
                    f"Error en línea {num_linea} de '{ruta_archivo}': "
                    f"se esperaban 16 bits, se encontraron {len(linea)} ('{linea}')."
                )

            # Validar que solo contenga '0' y '1'
            if not set(linea).issubset({"0", "1"}):
                raise ValueError(
                    f"Error en línea {num_linea} de '{ruta_archivo}': "
                    f"contiene caracteres inválidos distintos de '0' y '1' ('{linea}')."
                )

            instrucciones.append(int(linea, 2))

    rom.cargar_programa(instrucciones)
    return rom


if __name__ == "__main__":
    # Ejemplo rápido de prueba si lo corres directo
    import sys
    if len(sys.argv) > 1:
        rom_cargada = cargar_hack(sys.argv[1])
        print(f"Cargadas {rom_cargada.largo_programa} instrucciones en ROM.")
        if rom_cargada.largo_programa > 0:
            print(f"Instrucción 0: {rom_cargada.leer(0):016b}")