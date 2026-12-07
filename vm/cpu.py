"""CPU Hack: registros A, D, PC y ciclo de ejecución de una instrucción."""
from alu import alu
from decodificador import (decodificar, debe_saltar, CPU1_START, CPU_STOP,
                           D_CPUID)
from memoria import ROM, RAM

MASCARA_16 = 0xFFFF


class InstruccionInvalida(Exception):
    """Instrucción especial desconocida o usada en un contexto no permitido."""


class CPU:
    """CPU Hack que usa una ROM y una RAM recibidas desde afuera.

    id_cpu y activa son para la máquina con dos CPUs: la CPU no consulta
    'activa' al ejecutar, eso lo decide quien la maneja (la Maquina).
    """

    def __init__(self, rom: ROM, ram: RAM, id_cpu: int = 0,
                 activa: bool = True, arrancar_cpu1=None) -> None:
        # arrancar_cpu1(pc): función que entrega la Maquina para que
        # CPU1_START pueda activar la CPU 1 (la CPU no conoce a la otra).
        self.arrancar_cpu1 = arrancar_cpu1
        self.rom = rom
        self.ram = ram
        self.id = id_cpu
        self.activa = activa
        self.A = 0
        self.D = 0
        self.PC = 0
        
        # Estado visual de la ALU (para la interfaz gráfica)
        self.alu_activa = False
        self.alu_d_in = 0
        self.alu_ma_in = 0
        self.alu_fuente_y = "A"
        self.alu_comp = 0
        self.alu_out = 0
        self.alu_zr = False
        self.alu_ng = False
        self.alu_dest = 0

    def step(self) -> None:
        """Ejecuta UNA instrucción: la que está en ROM[PC]."""
        instr = self.decodificar_actual()

        if instr.es_especial:
            self.alu_activa = False
            self._ejecutar_especial(instr)
            return

        if instr.es_a:
            self.alu_activa = False
            self.A = instr.valor
            self.PC = (self.PC + 1) & MASCARA_16
            return

        a_antes = self.A  # dirección M y destino del salto usan el A previo
        x = self.D
        y = self.ram.leer(a_antes) if instr.a else a_antes
        salida, zr, ng = alu(x, y, instr.comp)
        salida &= MASCARA_16
        
        # --- guardar estado de la ALU para la GUI ---
        self.alu_activa = True
        self.alu_d_in = x
        self.alu_ma_in = y
        self.alu_fuente_y = "M" if instr.a else "A"
        self.alu_comp = instr.comp
        self.alu_out = salida
        self.alu_zr = zr
        self.alu_ng = ng
        self.alu_dest = instr.dest

        if instr.dest & 0b001:  # M (se escribe en la dirección A anterior)
            self.ram.escribir(a_antes, salida)
        if instr.dest & 0b010:  # D
            self.D = salida
        if instr.dest & 0b100:  # A
            self.A = salida

        if debe_saltar(instr.jump, zr, ng):
            self.PC = a_antes
        else:
            self.PC = (self.PC + 1) & MASCARA_16

    def _ejecutar_especial(self, instr) -> None:
        """CPU1_START, CPU_STOP y D=CPUID (prefijo 101)."""
        if instr.crudo == D_CPUID:
            self.D = self.id
        elif instr.crudo == CPU_STOP:
            # La CPU queda detenida con el PC apuntando a esta instrucción.
            self.activa = False
            return
        elif instr.crudo == CPU1_START:
            if self.id != 0 or self.arrancar_cpu1 is None:
                raise InstruccionInvalida(
                    f"CPU1_START solo la puede ejecutar la CPU 0 (CPU {self.id}, "
                    f"PC={self.PC}).")
            self.arrancar_cpu1(self.A)  # PC de CPU 1 = A de CPU 0
        else:
            raise InstruccionInvalida(
                f"Instrucción especial desconocida 0b{instr.crudo:016b} "
                f"en PC={self.PC}.")
        self.PC = (self.PC + 1) & MASCARA_16

    def decodificar_actual(self):
        """Decodifica la instrucción en ROM[PC] sin ejecutarla."""
        return decodificar(self.rom.leer(self.PC))

    def ejecutar(self, pasos: int) -> None:
        """Ejecuta una cantidad fija de instrucciones."""
        for _ in range(pasos):
            self.step()
