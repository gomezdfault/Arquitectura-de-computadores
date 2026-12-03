"""CPU Hack: registros A, D, PC y ciclo de ejecución de una instrucción."""
from alu import alu
from decodificador import decodificar, debe_saltar
from memoria import ROM, RAM

MASCARA_16 = 0xFFFF


class CPU:
    """CPU Hack que usa una ROM y una RAM recibidas desde afuera.

    id_cpu y activa son para la máquina con dos CPUs: la CPU no consulta
    'activa' al ejecutar, eso lo decide quien la maneja (la Maquina).
    """

    def __init__(self, rom: ROM, ram: RAM, id_cpu: int = 0,
                 activa: bool = True) -> None:
        self.rom = rom
        self.ram = ram
        self.id = id_cpu
        self.activa = activa
        self.A = 0
        self.D = 0
        self.PC = 0

    def step(self) -> None:
        """Ejecuta UNA instrucción: la que está en ROM[PC]."""
        instr = self.decodificar_actual()

        if instr.es_especial:
            raise NotImplementedError(
                f"Instrucción especial 0b{instr.crudo:016b} en PC={self.PC}: "
                "CPU1_START, CPU_STOP y D=CPUID se implementan en el paso 4."
            )

        if instr.es_a:
            self.A = instr.valor
            self.PC = (self.PC + 1) & MASCARA_16
            return

        a_antes = self.A  # dirección M y destino del salto usan el A previo
        x = self.D
        y = self.ram.leer(a_antes) if instr.a else a_antes
        salida, zr, ng = alu(x, y, instr.comp)
        salida &= MASCARA_16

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

    def decodificar_actual(self):
        """Decodifica la instrucción en ROM[PC] sin ejecutarla."""
        return decodificar(self.rom.leer(self.PC))

    def ejecutar(self, pasos: int) -> None:
        """Ejecuta una cantidad fija de instrucciones."""
        for _ in range(pasos):
            self.step()
