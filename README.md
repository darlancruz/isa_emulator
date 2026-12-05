# Emulador de ISA customizada (base MIPS, dados float)

## Execução
O emulador requer Python 3.8+, sem bibliotecas externas. Um programa por execução:

    python main.py ordenacao.asm
    python main.py seno.asm
    python main.py cosseno.asm

São mostrados a entrada, o estado final e as métricas.

Gráficos para o relatório (requer `matplotlib`: `pip install matplotlib`):

    python main.py --graficos

## Instruções (16 de 16)
| OpCode | Sintaxe | Operação | Ciclos |
|---|---|---|---|
| add | add rd, rs, rt | rd = rs + rt | 4 |
| sub | sub rd, rs, rt | rd = rs - rt | 4 |
| mul | mul rd, rs, rt | rd = rs * rt | 6 |
| div | div rd, rs, rt | rd = rs / rt | 12 |
| abs | abs rd, rs | rd = valor absoluto de rs | 3 |
| mov | mov rd, rs | rd = rs | 3 |
| li | li rd, imm/label | rd = imediato ou endereço de um label | 3 |
| lw | lw rd, end | rd = mem[end] | 5 |
| sw | sw rs, end | mem[end] = rs | 4 |
| j | j alvo | PC = alvo | 2 |
| jal | jal alvo | $ra = PC + 1; PC = alvo | 3 |
| jr | jr rs | PC = valor de rs | 2 |
| slt | slt rd, rs, rt | rd = 1 se rs < rt, senão 0 | 4 |
| beq | beq rs, rt, alvo | desvia se rs == rt | 3 |
| bne | bne rs, rt, alvo | desvia se rs != rt | 3 |
| stop | stop | encerra | 1 |

Os ciclos são um modelo de custo adotado, não medição de hardware.

### Comparações sem instrução própria
| Condição | Implementação |
|---|---|
| a < b | `slt $t0, a, b` + `bne $t0, $zero, alvo` |
| a > b | `slt $t0, b, a` + `bne $t0, $zero, alvo` |
| a >= b | `slt $t0, a, b` + `beq $t0, $zero, alvo` |
| a <= b | `slt $t0, b, a` + `beq $t0, $zero, alvo` |

### Chamada de função
`jal funcao` chama e `jr $ra` retorna. Argumentos em `$a0-$a3`, retorno em `$v0-$v1`.
Em chamadas aninhadas ou recursivas, salve `$ra` na pilha (cresce para endereços menores):

    li   $t9, 1
    sub  $sp, $sp, $t9
    sw   $ra, 0($sp)
    jal  outra
    lw   $ra, 0($sp)
    add  $sp, $sp, $t9
    jr   $ra

## Formato e endereçamento
- Instruções em texto, montadas para tuplas (opcode, operandos); não há codificação binária.
- Memória: 256 palavras float, endereçada por palavra (vizinhos diferem em 1, não em 4).
- Modos: registrador, imediato, base+deslocamento `4($t0)`, direto `x` ou `x($t0)`.
- Saltos: label ou índice absoluto de instrução (começa em 0).
- Diretivas: `.data`, `.word`, `.text`, `.globl` (ignorada). A execução começa em `main`, se existir.

## Registradores (32)
| Registradores | Uso | Escrita |
|---|---|---|
| $zero (0) | constante 0 | bloqueada |
| $at (1) | reservado ao montador | bloqueada |
| $k0, $k1 (26, 27) | reservados ao kernel | bloqueada |
| $gp (28) | início dos dados (0) | permitida |
| $sp, $fp (29, 30) | pilha (iniciam em 255) | permitida |
| $ra (31) | endereço de retorno (gravado por `jal`, usado por `jr $ra`) | permitida |
| $v0-$v1, $a0-$a3, $t0-$t9, $s0-$s7 | uso geral | permitida |

## Algoritmos
- `ordenacao.asm`: Bubble Sort com parada antecipada; `n` deve ser igual ao tamanho do vetor.
- `seno.asm`, `cosseno.asm`: Taylor com redução de x para [-pi, pi]; termo calculado por recorrência;
  parada com |termo| < 1e-12 ou 20 termos. Entrada em `x`, saída em `resultado`.
  A redução é por subtrações sucessivas, portanto é lenta para |x| muito grande.
