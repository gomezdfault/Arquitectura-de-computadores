"""Máquina Hack con dos CPUs que comparten ROM y RAM (paralelismo simulado).

No se usan hilos: en cada tick avanza UNA instrucción de cada CPU activa, en
orden fijo (CPU 0 y luego CPU 1). Así los resultados son reproducibles.
"""
from cpu import CPU, InstruccionInvalida
from memoria import ROM, RAM


class ViolacionDeZona(Exception):
    """Una CPU intentó escribir en la zona de RAM de la otra."""


class VistaRAM:
    """La RAM tal como la ve una CPU: lee todo, escribe solo en su zona.

    La bandera de sincronización (RAM[16383]) la pueden escribir ambas CPUs.
    """

    def __init__(self, ram: RAM, id_cpu: int, verificar: bool = True) -> None:
        self._ram = ram
        self._id = id_cpu
        self._verificar = verificar

    def leer(self, direccion: int) -> int:
        return self._ram.leer(direccion)

    def escribir(self, direccion: int, valor: int) -> None:
        if self._verificar and 0 <= direccion < RAM.TAMANO:
            if not self._es_escribible(direccion):
                raise ViolacionDeZona(
                    f"CPU {self._id} no puede escribir en RAM[{direccion}] "
                    f"(su zona es {self._zona()})")
        self._ram.escribir(direccion, valor)

    def _es_escribible(self, direccion: int) -> bool:
        if direccion == RAM.DIR_BANDERA:
            return True
        if self._id == 0:
            return RAM.ZONA_CPU0_INICIO <= direccion <= RAM.ZONA_CPU0_FIN
        return RAM.ZONA_CPU1_INICIO <= direccion <= RAM.ZONA_CPU1_FIN

    def _zona(self) -> str:
        if self._id == 0:
            return f"{RAM.ZONA_CPU0_INICIO}..{RAM.ZONA_CPU0_FIN}"
        return f"{RAM.ZONA_CPU1_INICIO}..{RAM.ZONA_CPU1_FIN}"


class Maquina:
    """Dos CPUs, una ROM y una RAM compartidas.

    Al iniciar, CPU 0 está activa en PC = 0 y CPU 1 está detenida.
    Orden de cada tick: se anotan las CPUs activas AL INICIO del tick y luego
    avanzan CPU 0 y CPU 1 en ese orden; una CPU arrancada durante el tick
    empieza a ejecutar en el tick siguiente.
    """

    def __init__(self, rom: ROM | None = None, ram: RAM | None = None,
                 verificar_zonas: bool = True) -> None:
        self.rom = rom if rom is not None else ROM()
        self.ram = ram if ram is not None else RAM()
        self.cpus = (
            CPU(self.rom, VistaRAM(self.ram, 0, verificar_zonas), 0, True,
                arrancar_cpu1=self._cpu1_start),
            CPU(self.rom, VistaRAM(self.ram, 1, verificar_zonas), 1, False),
        )
        self.ticks = 0

    @property
    def cpu0(self) -> CPU:
        return self.cpus[0]

    @property
    def cpu1(self) -> CPU:
        return self.cpus[1]

    def arrancar_cpu1(self, pc: int, a: int = 0, d: int = 0) -> None:
        """Activa la CPU 1 con los valores iniciales dados."""
        cpu = self.cpu1
        cpu.PC, cpu.A, cpu.D = pc & 0xFFFF, a & 0xFFFF, d & 0xFFFF
        cpu.activa = True

    def _cpu1_start(self, pc: int) -> None:
        """Llamado por CPU1_START (ejecutada por la CPU 0)."""
        if self.cpu1.activa:
            raise InstruccionInvalida(
                "CPU1_START con la CPU 1 ya en marcha.")
        self.arrancar_cpu1(pc)  # A = D = 0 al arrancar

    def hay_cpu_activa(self) -> bool:
        return any(cpu.activa for cpu in self.cpus)

    def tick(self) -> None:
        """Avanza una instrucción de cada CPU activa (CPU 0 primero)."""
        activas = [cpu for cpu in self.cpus if cpu.activa]
        for cpu in activas:
            cpu.step()
        self.ticks += 1

    def ejecutar(self, max_ticks: int, hasta=None) -> int:
        """Ejecuta ticks hasta max_ticks, hasta que no quede CPU activa o hasta
        que hasta(maquina) sea True. Devuelve cuántos ticks ejecutó."""
        ejecutados = 0
        while ejecutados < max_ticks and self.hay_cpu_activa():
            self.tick()
            ejecutados += 1
            if hasta is not None and hasta(self):
                break
        return ejecutados
