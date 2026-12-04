// Programa 1: Suma paralela entre las dos CPUs
// CPU 0 suma del 1 al 5 (guarda en RAM[50])
// CPU 1 suma del 6 al 10 (guarda en RAM[8301])
// Resultado total (55) queda en RAM[52]

// Partimos en CPU 0
@16383
M=0             // Dejamos la bandera compartida en 0

@RUTINA_CPU1
CPU1_START      // Arrancamos la CPU 1 desde su etiqueta

// Bucle de CPU 0 (suma 1..5)
@50
M=0             // Acumulador en 0
@1
D=A
@100
M=D             // i = 1 (memoria privada CPU 0)

(BUCLE_CPU0)
@100
D=M
@5
D=D-A
@FIN_BUCLE_CPU0
D;JGT           // Si i > 5 salimos del ciclo

@100
D=M
@50
M=D+M           // Sumamos i al acumulador
@100
M=M+1           // i++
@BUCLE_CPU0
0;JMP

(FIN_BUCLE_CPU0)
// Esperamos a que la CPU 1 termine su parte
(ESPERA_CPU1)
@16383
D=M
@ESPERA_CPU1
D;JEQ           // Mientras la bandera sea 0 seguimos esperando

// Juntamos los dos subtotales
@50
D=M
@8301
D=D+M
@52
M=D             // Guardamos el 55 final en RAM[52]

CPU_STOP        // Detenemos la CPU 0


// Codigo que ejecuta la CPU 1 (suma 6..10)
(RUTINA_CPU1)
@8301
M=0             // Acumulador en 0
@6
D=A
@8200
M=D             // j = 6 (memoria privada CPU 1)

(BUCLE_CPU1)
@8200
D=M
@10
D=D-A
@FIN_BUCLE_CPU1
D;JGT           // Si j > 10 salimos

@8200
D=M
@8301
M=D+M           // Sumamos j al acumulador
@8200
M=M+1           // j++
@BUCLE_CPU1
0;JMP

(FIN_BUCLE_CPU1)
@16383
M=1             // Avisamos a CPU 0 que ya terminamos
CPU_STOP        // Detenemos la CPU 1
