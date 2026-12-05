# Bubble Sort crescente com parada antecipada
.data
n:      .word 8
vetor:  .word 5.5, -2.0, 9.25, 0.0, 3.14, -7.5, 3.14, 1.0

.text
main:
        li   $s0, vetor              # endereço base
        lw   $s1, n($zero)           # tamanho
        li   $s2, 1
        sub  $s1, $s1, $s2           # comparações da passada = n - 1

passada:
        slt  $t0, $zero, $s1
        beq  $t0, $zero, fim
        li   $s3, 0                  # houve troca?
        li   $t1, 0                  # i
        mov  $t2, $s0                # endereço de v[i]

laco:
        slt  $t0, $t1, $s1
        beq  $t0, $zero, fim_laco
        lw   $t3, 0($t2)
        lw   $t4, 1($t2)
        slt  $t0, $t4, $t3
        beq  $t0, $zero, proximo
        sw   $t4, 0($t2)
        sw   $t3, 1($t2)
        li   $s3, 1

proximo:
        add  $t1, $t1, $s2
        add  $t2, $t2, $s2
        j    laco

fim_laco:
        beq  $s3, $zero, fim         # sem trocas: já está ordenado
        sub  $s1, $s1, $s2
        j    passada

fim:
        stop
