import math
import os
import random

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PASTA = os.path.dirname(os.path.abspath(__file__))
SAIDA = os.path.join(PASTA, "graficos")
CORES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]
ALGORITMOS = {
    "Ordenação": "ordenacao.asm",
    "Seno": "seno.asm",
    "Cosseno": "cosseno.asm",
}
CATEGORIAS = {
    "Aritmética": ("add", "sub", "mul", "div", "abs"),
    "Memória": ("lw", "sw"),
    "Movimentação": ("li", "mov"),
    "Comparação e desvio": ("slt", "beq", "bne", "j", "jr", "jal", "stop"),
}


def carregar(CPU, arquivo):
    cpu = CPU()
    cpu.load(os.path.join(PASTA, arquivo))
    return cpu


def executar(cpu, **entradas):
    cpu.reset()
    for label, valor in entradas.items():
        cpu.mem[cpu.address_of(label)] = float(valor)
    cpu.run()
    return cpu


def salvar(figura, nome):
    figura.tight_layout()
    figura.savefig(os.path.join(SAIDA, nome), dpi=200)
    plt.close(figura)


def eixos(titulo, xlabel, ylabel, tamanho=(8, 4.5)):
    figura, ax = plt.subplots(figsize=tamanho)
    ax.set_title(titulo)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    return figura, ax


def grafico_totais(execucoes):
    figura, ax = eixos("Instruções e ciclos por algoritmo", "", "Quantidade")
    posicoes = range(len(execucoes))
    series = [
        ("Instruções", "instruction_count", -0.2),
        ("Ciclos (modelo adotado)", "cycle_count", 0.2),
    ]
    for cor, (nome, atributo, desloc) in zip(CORES, series):
        valores = [getattr(c, atributo) for c in execucoes.values()]
        barras = ax.bar(
            [p + desloc for p in posicoes], valores, 0.38, label=nome, color=cor
        )
        ax.bar_label(barras, padding=2)
    ax.set_xticks(list(posicoes), list(execucoes))
    ax.legend(frameon=False)
    salvar(figura, "1_totais.png")


def grafico_mix(execucoes, CPU):
    figura, paineis = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for ax, titulo, por_ciclo in zip(
        paineis, ("% das instruções", "% dos ciclos (modelo adotado)"), (False, True)
    ):
        base = [0.0] * len(execucoes)
        for cor, (categoria, ops) in zip(CORES, CATEGORIAS.items()):
            valores = []
            for cpu in execucoes.values():
                peso = {
                    op: n * (CPU.CYCLES[op] if por_ciclo else 1)
                    for op, n in cpu.histogram.items()
                }
                valores.append(
                    100 * sum(peso.get(op, 0) for op in ops) / sum(peso.values())
                )
            barras = ax.bar(
                list(execucoes),
                valores,
                0.6,
                bottom=base,
                label=categoria,
                color=cor,
                edgecolor="white",
                linewidth=1.5,
            )
            ax.bar_label(
                barras,
                labels=[f"{v:.0f}%" if v >= 6 else "" for v in valores],
                label_type="center",
            )
            base = [b + v for b, v in zip(base, valores)]
        ax.set_title(titulo)
        ax.spines[["top", "right"]].set_visible(False)
    figura.suptitle("Mix de instruções por algoritmo")
    figura.legend(
        *paineis[0].get_legend_handles_labels(),
        loc="lower center",
        ncol=4,
        frameon=False,
    )
    figura.tight_layout(rect=(0, 0.07, 1, 1))
    figura.savefig(os.path.join(SAIDA, "2_mix.png"), dpi=200)
    plt.close(figura)


def grafico_ordenacao(CPU):
    cpu = carregar(CPU, ALGORITMOS["Ordenação"])
    tamanhos = [4, 8, 16, 32, 64, 128]
    sorteio = random.Random(42)
    casos = {
        "Ordenado": lambda n: list(range(n)),
        "Aleatório (média de 10)": None,
        "Invertido": lambda n: list(range(n, 0, -1)),
    }
    figura, ax = eixos(
        "Bubble Sort: ciclos por tamanho do vetor",
        "Elementos (n)",
        "Ciclos (modelo adotado)",
    )
    for cor, marca, (nome, gerar) in zip(CORES, "os^", casos.items()):
        ciclos = []
        for n in tamanhos:
            if gerar:
                vetores = [gerar(n)]
            else:
                vetores = [
                    [sorteio.uniform(-100, 100) for _ in range(n)] for _ in range(10)
                ]
            total = 0
            for vetor in vetores:
                cpu.data = [float(v) for v in [n, *vetor]]
                total += executar(cpu).cycle_count
                assert cpu.read("vetor", n) == sorted(vetor), "ordenação falhou"
            ciclos.append(total / len(vetores))
        ax.plot(tamanhos, ciclos, marker=marca, linewidth=2, label=nome, color=cor)
    ax.legend(frameon=False)
    salvar(figura, "3_ordenacao.png")


def grafico_erro(CPU):
    figura, paineis = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    angulos = {"x = π/6": math.pi / 6, "x = π/2": math.pi / 2, "x = π": math.pi}
    for ax, nome, referencia in zip(paineis, ("Seno", "Cosseno"), (math.sin, math.cos)):
        cpu = carregar(CPU, ALGORITMOS[nome])
        termos = range(2, 16)
        for cor, marca, (rotulo, x) in zip(CORES, "os^", angulos.items()):
            erros = []
            for k in termos:
                executar(cpu, x=x, max=k, eps=0)
                erros.append(max(abs(cpu.read("resultado") - referencia(x)), 1e-17))
            ax.semilogy(
                termos, erros, marker=marca, linewidth=2, label=rotulo, color=cor
            )
        ax.set_title(nome)
        ax.set_xlabel("Número de termos")
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    paineis[0].set_ylabel("Erro absoluto (mínimo exibido: 1e-17)")
    paineis[0].legend(frameon=False)
    figura.suptitle("Convergência da Série de Taylor")
    salvar(figura, "4_erro_taylor.png")


def grafico_angulos(CPU):
    figura, ax = eixos(
        "Taylor: ciclos em função de x", "x (radianos)", "Ciclos (modelo adotado)"
    )
    valores = [i * 0.5 for i in range(201)]
    for cor, estilo, nome in zip(CORES, ("-", "--"), ("Seno", "Cosseno")):
        cpu = carregar(CPU, ALGORITMOS[nome])
        ciclos = [executar(cpu, x=x).cycle_count for x in valores]
        ax.plot(valores, ciclos, estilo, linewidth=1.5, label=nome, color=cor)
    ax.legend(frameon=False)
    salvar(figura, "5_ciclos_x.png")


def gerar_graficos(CPU):
    os.makedirs(SAIDA, exist_ok=True)
    execucoes = {
        nome: executar(carregar(CPU, arquivo)) for nome, arquivo in ALGORITMOS.items()
    }
    grafico_totais(execucoes)
    grafico_mix(execucoes, CPU)
    grafico_ordenacao(CPU)
    grafico_erro(CPU)
    grafico_angulos(CPU)
    print(f"Gráficos salvos em: {SAIDA}")
