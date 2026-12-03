class ROM:
    """Memoria de instrucciones de 32K palabras de 16 bits (solo lectura en ejecución)."""

    TAMANO = 32768  # 32K: direcciones 0 a 32767

    def __init__(self):
        self._datos = [0] * self.TAMANO
        self._largo_programa = 0

    def cargar_programa(self, instrucciones):
        # Carga inicial de instrucciones de 16 bits en la ROM.
        if len(instrucciones) > self.TAMANO:
            raise MemoryError(
                f"El programa ({len(instrucciones)} palabras) excede los 32K de la ROM ({self.TAMANO})."
            )
        self._datos = [0] * self.TAMANO
        for i, palabra in enumerate(instrucciones):
            self._datos[i] = palabra & 0xFFFF
        self._largo_programa = len(instrucciones)

    def leer(self, direccion):
        # Lee la instrucción de 16 bits ubicada en 'direccion'
        if not (0 <= direccion < self.TAMANO):
            raise IndexError(f"Dirección de ROM fuera de rango: {direccion} (válido: 0..{self.TAMANO - 1})")
        return self._datos[direccion]

    @property
    def largo_programa(self):
        return self._largo_programa


class RAM:
    """
    Memoria de datos compartida de 16K palabras de 16 bits (lectura y escritura).
    
        - 0     .. 8191  : Zona CPU 0
        - 8192  .. 16382 : Zona CPU 1
        - 16383          : Bandera compartida de sincronización
    """

    TAMANO = 16384  # 16K: direcciones 0 a 16383
    ZONA_CPU0_INICIO = 0
    ZONA_CPU0_FIN = 8191
    ZONA_CPU1_INICIO = 8192
    ZONA_CPU1_FIN = 16382
    DIR_BANDERA = 16383

    def __init__(self):
        self._datos = [0] * self.TAMANO

    def leer(self, direccion):
        # Lee la palabra de 16 bits en 'direccion'.
        if not (0 <= direccion < self.TAMANO):
            raise IndexError(f"Lectura de RAM fuera de rango: {direccion} (válido: 0..{self.TAMANO - 1})")
        return self._datos[direccion]

    def escribir(self, direccion, valor):
        # Escribe 'valor' (enmascarado a 16 bits) en 'direccion'.
        if not (0 <= direccion < self.TAMANO):
            raise IndexError(f"Escritura de RAM fuera de rango: {direccion} (válido: 0..{self.TAMANO - 1})")
        self._datos[direccion] = valor & 0xFFFF

    def leer_con_signo(self, direccion):
        # Lee la dirección interpretando los 16 bits en complemento a 2.
        val = self.leer(direccion)
        return val - 0x10000 if (val & 0x8000) else val