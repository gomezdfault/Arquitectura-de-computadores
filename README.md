# Arquitectura-de-computadores
Proyecto de Arquitectura de Computadores basado en la modificación del **computador Hack** para soportar **multiprocesamiento con dos CPUs (CPU 0 y CPU 1)**. 

El proyecto abarca modificaciones tanto al conjunto de instrucciones (ISA) como a la arquitectura del computador, implementada mediante una Máquina Virtual en Python.

---

## Integrantes

### Subequipo A (ISA y Programas)
* Maximiliano Alonso Sanchez Escobar
* Joaquin Hernan Rodriguez Satalinas

### Subequipo B (Arquitectura y Máquina Virtual)
* Joaquin Andres Ureta Muñoz
* Matias Nicolas Gomez Osorio

---

## Ejecución

Requisitos: Python 3.12

PENDIENTE

---

## Acuerdos de Arquitectura y Memoria

* **ROM Compartida:** Ambas CPUs leen las instrucciones de un único archivo `.hack`. Cada CPU mantiene su propio *Program Counter* (`PC`), lo que les permite ejecutar distintas secciones del programa en paralelo.
* **RAM Compartida (16K — direcciones `0` a `16383`):**
  * `0` a `8191`: Zona de escritura asignada a **CPU 0**.
  * `8192` a `16382`: Zona de escritura asignada a **CPU 1**.
  * `16383`: Dirección reservada como **bandera de sincronización** para notificar cuando una CPU finaliza su tarea.
  * *Nota:* Ambas CPUs pueden leer toda la RAM para coordinarse y recolectar resultados finales.
* **Modelo de Ejecución:**
  * Cada CPU cuenta con registros independientes (`A`, `D`, `PC`) y un estado de actividad (`activa`).
  * Al iniciar la máquina, `CPU 0` comienza activa en `PC = 0`, mientras que `CPU 1` permanece inactiva hasta recibir la instrucción de arranque.
  * La Máquina Virtual ejecuta las instrucciones de forma alternada ciclo a ciclo (*Round-Robin*).

---

## Modificaciones al Conjunto de Instrucciones (ISA)

Aprovechando el prefijo libre `101` en las instrucciones de 16 bits de Hack (que no colisiona con instrucciones A `0...` ni instrucciones C `111...`), se agregaron las siguientes instrucciones:

| Mnemonic | Código Binario (16 bits) | Descripción |
| :--- | :--- | :--- |
| `CPU1_START` | `1010000000000000` | Ejecutada por `CPU 0`: activa la `CPU 1` y asigna su `PC` a la dirección contenida en el registro `A` de `CPU 0`. |
| `CPU_STOP` | `1010000000000001` | Detiene la ejecución de la CPU que ejecuta esta instrucción (`activa = False`). |
| `D=CPUID` | `1010000000000010` | Almacena en el registro `D` el identificador del núcleo actual (`0` para `CPU 0`, `1` para `CPU 1`). |

---

## Estructura del Repositorio

Arquitectura-de-computadores/
├── README.md
├── .gitignore
├── docs/          # Documentación, diagramas de arquitectura y evidencias
└── vm/            # Máquina Virtual del computador Hack Dual-CPU (Python)
    └── vm.py
