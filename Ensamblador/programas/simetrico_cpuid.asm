// Programa 2: Prueba de ejecucion simetrica usando CPUID
// Ambas CPUs entran a la misma rutina y se separan segun su ID

@16383
M=0                 // Bandera en 0

@TAREA_COMUN
CPU1_START          // Iniciamos CPU 1 en la misma rutina

(TAREA_COMUN)
D=CPUID             // Revisamos que CPU esta ejecutando esto (0 o 1)
@RAMA_CPU1
D;JNE               // Si D != 0 es la CPU 1, asi que salta

// Parte de la CPU 0
@111
D=A
@200
M=D                 // Guarda 111 en su zona privada (RAM[200])

(ESPERA_FIN)
@16383
D=M
@ESPERA_FIN
D;JEQ               // Espera el aviso de la CPU 1

(FIN)
@FIN
0;JMP

// Parte de la CPU 1
(RAMA_CPU1)
@222
D=A
@8300
M=D                 // Guarda 222 en su zona privada (RAM[8300])

@16383
M=1                 // Marca que termino
CPU_STOP            // Se apaga