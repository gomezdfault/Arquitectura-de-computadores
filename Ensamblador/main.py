from ensamblador import ensamblar

# Programas de prueba del proyecto
archivos = ["suma_paralela", "simetrico_cpuid"]

for nombre in archivos:
    try:
        entrada = f"programas/{nombre}.asm"
        salida = f"programas/{nombre}.hack"
        ensamblar(entrada, salida)
        print(f"Generado: {salida}")
    except Exception as e:
        print(f"Error en {nombre}.asm: {e}")