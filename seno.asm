# sin(x) por Série de Taylor, x em radianos
# Parada: |termo| < 1e-12 ou 20 termos
.data
x:         .word 0.5235987755982988
resultado: .word 0.0
pi:        .word 3.141592653589793
dois_pi:   .word 6.283185307179586
eps:       .word 0.000000000001
max:       .word 20

.text
main:
        lw   $s0, x($zero)
        lw   $s1, pi($zero)
        lw   $s2, dois_pi($zero)
        sub  $s3, $zero, $s1         # -pi

reduz_acima:                         # traz x para [-pi, pi]
        slt  $t0, $s1, $s0
        beq  $t0, $zero, reduz_abaixo
        sub  $s0, $s0, $s2
        j    reduz_acima

reduz_abaixo:
        slt  $t0, $s0, $s3
        beq  $t0, $zero, inicio
        add  $s0, $s0, $s2
        j    reduz_abaixo

inicio:
        mul  $s4, $s0, $s0
        sub  $s4, $zero, $s4         # -x^2
        mov  $t1, $s0                # primeiro termo = x
        mov  $v0, $t1                # soma = primeiro termo
        li   $t2, 1                  # k = expoente do termo atual
        li   $t3, 1                  # termos somados
        li   $t4, 1
        lw   $s5, eps($zero)
        lw   $s6, max($zero)

serie:                               # termo *= -x^2 / ((k+1)(k+2))
        add  $t5, $t2, $t4           # k+1
        add  $t2, $t5, $t4           # k+2
        mul  $t6, $t5, $t2
        mul  $t1, $t1, $s4
        div  $t1, $t1, $t6
        add  $v0, $v0, $t1
        add  $t3, $t3, $t4
        abs  $t7, $t1
        slt  $t0, $t7, $s5
        bne  $t0, $zero, fim
        slt  $t0, $t3, $s6
        bne  $t0, $zero, serie

fim:
        sw   $v0, resultado($zero)
        stop
