import math
import re
import sys
from collections import Counter


class CPU:
    REGISTERS = {
        "$zero": 0,
        "$at": 1,
        "$v0": 2,
        "$v1": 3,
        "$a0": 4,
        "$a1": 5,
        "$a2": 6,
        "$a3": 7,
        "$t0": 8,
        "$t1": 9,
        "$t2": 10,
        "$t3": 11,
        "$t4": 12,
        "$t5": 13,
        "$t6": 14,
        "$t7": 15,
        "$s0": 16,
        "$s1": 17,
        "$s2": 18,
        "$s3": 19,
        "$s4": 20,
        "$s5": 21,
        "$s6": 22,
        "$s7": 23,
        "$t8": 24,
        "$t9": 25,
        "$k0": 26,
        "$k1": 27,
        "$gp": 28,
        "$sp": 29,
        "$fp": 30,
        "$ra": 31,
    }

    # Reservados: $zero (constante), $at (montador), $k0 e $k1 (kernel).
    # O programa do usuário pode lê-los, mas nunca escrever neles.
    PROTECTED = frozenset({0, 1, 26, 27})

    # Formato dos operandos de cada instrução (16 instruções, limite: 16)
    #   W = registrador de destino     R = registrador de origem
    #   I = imediato (número ou label de dados)
    #   M = endereço de memória        T = alvo de salto
    INSTRUCTIONS = {
        "add": "WRR",
        "sub": "WRR",
        "mul": "WRR",
        "div": "WRR",
        "abs": "WR",
        "mov": "WR",
        "li": "WI",
        "lw": "WM",
        "sw": "RM",
        "j": "T",
        "jr": "R",
        "jal": "T",
        "slt": "WRR",
        "beq": "RRT",
        "bne": "RRT",
        "stop": "",
    }

    # Modelo de custo (ciclos por instrução) usado nas métricas.
    # São valores adotados para análise; ajuste e documente no relatório.
    CYCLES = {
        "add": 4,
        "sub": 4,
        "mul": 6,
        "div": 12,
        "abs": 3,
        "mov": 3,
        "li": 3,
        "lw": 5,
        "sw": 4,
        "j": 2,
        "jr": 2,
        "jal": 3,
        "slt": 4,
        "beq": 3,
        "bne": 3,
        "stop": 1,
    }

    NUM_REGS = 32
    MEM_SIZE = 256  # palavras; cada posição guarda um float
    ZERO, GP, SP, FP, RA = 0, 28, 29, 30, 31

    def __init__(self):
        self.opcodes = {
            "add": self.add,
            "sub": self.sub,
            "mul": self.mul,
            "div": self.div,
            "abs": self.op_abs,
            "mov": self.mov,
            "li": self.li,
            "lw": self.lw,
            "sw": self.sw,
            "j": self.j,
            "jr": self.jr,
            "jal": self.jal,
            "slt": self.slt,
            "beq": self.beq,
            "bne": self.bne,
            "stop": self.halt,
        }
        self.program = []
        self.data = []
        self.data_labels = {}
        self.text_labels = {}
        self.reset()

    def reset(self):
        self.regs = [0.0] * self.NUM_REGS
        self.mem = [0.0] * self.MEM_SIZE
        self.mem[: len(self.data)] = self.data

        self.regs[self.GP] = 0.0
        self.regs[self.SP] = float(self.MEM_SIZE - 1)
        self.regs[self.FP] = self.regs[self.SP]

        self.pc = self.text_labels.get("main", 0)
        self.stop = False
        self.instruction_count = 0
        self.cycle_count = 0
        self.histogram = Counter()

    def load(self, filename):
        self.program = self.parse_program(filename)
        self.reset()

    def get_register(self, name):
        name = name.strip().lower()

        if name in self.REGISTERS:
            return self.REGISTERS[name]

        if re.fullmatch(r"\$\d+", name):
            index = int(name[1:])
            if 0 <= index < self.NUM_REGS:
                return index

        raise ValueError(f"Registrador inválido: {name}")

    @staticmethod
    def parse_number(text):
        try:
            value = float(text)
        except ValueError:
            raise ValueError(f"Número inválido: {text}") from None
        if not math.isfinite(value):
            raise ValueError(f"Número não finito: {text}")
        return value

    def parse_program(self, filename):
        data, data_labels, text_labels = [], {}, {}
        instructions = []
        section = ".text"

        with open(filename, "r", encoding="utf-8") as file:
            lines = file.readlines()

        # Primeira passagem: seções, dados, labels e instruções
        for number, line in enumerate(lines, start=1):
            line = line.split("#")[0].strip()
            try:
                # Labels (sozinhos ou na mesma linha de dado/instrução)
                while ":" in line:
                    label, line = line.split(":", 1)
                    label, line = label.strip(), line.strip()
                    if not re.fullmatch(r"[A-Za-z_]\w*", label):
                        raise ValueError(f"Label inválido: {label}")
                    if label in data_labels or label in text_labels:
                        raise ValueError(f"Label duplicado: {label}")
                    if section == ".data":
                        data_labels[label] = len(data)
                    else:
                        text_labels[label] = len(instructions)

                if not line:
                    continue

                parts = line.replace(",", " ").split()
                head, operands = parts[0].lower(), parts[1:]

                if head in (".data", ".text"):
                    if operands:
                        raise ValueError(f"{head} não recebe operandos")
                    section = head
                elif head == ".word":
                    if section != ".data":
                        raise ValueError(".word só é permitido em .data")
                    if not operands:
                        raise ValueError(".word sem valores")
                    data.extend(self.parse_number(v) for v in operands)
                    if len(data) > self.MEM_SIZE:
                        raise ValueError("Dados excedem o tamanho da memória")
                elif head == ".globl":
                    continue
                elif head.startswith("."):
                    raise ValueError(f"Diretiva não suportada: {head}")
                else:
                    if section != ".text":
                        raise ValueError("Instrução fora da seção .text")
                    if head not in self.INSTRUCTIONS:
                        raise ValueError(f"Instrução desconhecida: {head}")
                    if len(operands) != len(self.INSTRUCTIONS[head]):
                        raise ValueError(
                            f"Quantidade incorreta de operandos em: {line}"
                        )
                    instructions.append((number, head, operands))
            except ValueError as error:
                raise ValueError(f"Linha {number}: {error}") from None

        self.data = data
        self.data_labels = data_labels
        self.text_labels = text_labels

        # Segunda passagem: converte operandos e resolve endereços
        program = []
        for number, opcode, operands in instructions:
            try:
                parsed = [
                    self.parse_operand(kind, operand, len(instructions))
                    for kind, operand in zip(self.INSTRUCTIONS[opcode], operands)
                ]
            except ValueError as error:
                raise ValueError(f"Linha {number}: {error}") from None
            program.append((opcode, *parsed))

        return program

    def parse_operand(self, kind, operand, program_size):
        if kind in "RW":
            register = self.get_register(operand)
            if kind == "W" and register in self.PROTECTED:
                raise ValueError(f"Registrador protegido: {operand}")
            return register

        if kind == "I":
            if operand in self.data_labels:
                return float(self.data_labels[operand])
            if operand in self.text_labels:
                return float(self.text_labels[operand])
            return self.parse_number(operand)

        if kind == "T":
            if operand in self.text_labels:
                return self.text_labels[operand]
            if operand.isdecimal() and int(operand) <= program_size:
                return int(operand)
            raise ValueError(f"Alvo de salto inválido: {operand}")

        match = re.fullmatch(r"([^()]*)(?:\((\$\w+)\))?", operand)
        if not match:
            raise ValueError(f"Endereço de memória inválido: {operand}")

        offset_text, base_name = match.groups()
        if offset_text in self.data_labels:
            offset = float(self.data_labels[offset_text])
        elif offset_text:
            offset = self.parse_number(offset_text)
        else:
            offset = 0.0
        base = self.get_register(base_name) if base_name else self.ZERO
        return (offset, base)

    def write_reg(self, rd, value):
        if rd in self.PROTECTED:
            raise PermissionError(f"Escrita em registrador protegido: ${rd}")
        self.regs[rd] = float(value)

    def effective_address(self, address):
        offset, base = address
        value = self.regs[base] + offset
        if not 0 <= value < self.MEM_SIZE:
            raise IndexError(f"Endereço fora da memória: {int(value)}")
        return int(value)

    def add(self, rd, rs, rt):
        self.write_reg(rd, self.regs[rs] + self.regs[rt])

    def sub(self, rd, rs, rt):
        self.write_reg(rd, self.regs[rs] - self.regs[rt])

    def mul(self, rd, rs, rt):
        self.write_reg(rd, self.regs[rs] * self.regs[rt])

    def div(self, rd, rs, rt):
        if self.regs[rt] == 0:
            raise ZeroDivisionError("Divisão por zero")
        self.write_reg(rd, self.regs[rs] / self.regs[rt])

    def op_abs(self, rd, rs):
        self.write_reg(rd, abs(self.regs[rs]))

    def slt(self, rd, rs, rt):
        self.write_reg(rd, self.regs[rs] < self.regs[rt])

    def mov(self, rd, rs):
        self.write_reg(rd, self.regs[rs])

    def li(self, rd, value):
        self.write_reg(rd, value)

    def lw(self, rd, address):
        self.write_reg(rd, self.mem[self.effective_address(address)])

    def sw(self, rs, address):
        self.mem[self.effective_address(address)] = self.regs[rs]

    def j(self, target):
        self.pc = target

    def jal(self, target):
        self.write_reg(self.RA, self.pc)
        self.pc = target

    def jr(self, rs):
        target = self.regs[rs]
        if not (target.is_integer() and 0 <= target <= len(self.program)):
            raise ValueError(f"Endereço de salto inválido: {target}")
        self.pc = int(target)

    def beq(self, rs, rt, target):
        if self.regs[rs] == self.regs[rt]:
            self.pc = target

    def bne(self, rs, rt, target):
        if self.regs[rs] != self.regs[rt]:
            self.pc = target

    def halt(self):
        self.stop = True

    def step(self):
        current = self.pc
        opcode, *operands = self.program[current]
        self.pc += 1
        try:
            self.opcodes[opcode](*operands)
        except (ArithmeticError, ValueError, IndexError, PermissionError) as error:
            raise RuntimeError(f"Erro no PC={current} ({opcode}): {error}") from error
        self.instruction_count += 1
        self.cycle_count += self.CYCLES[opcode]
        self.histogram[opcode] += 1

    def run(self, max_steps=1_000_000):
        while not self.stop and 0 <= self.pc < len(self.program):
            if self.instruction_count >= max_steps:
                raise RuntimeError("Limite de instruções atingido (loop infinito?)")
            self.step()

    def address_of(self, label):
        if label not in self.data_labels:
            raise KeyError(f"Label de dados inexistente: {label}")
        return self.data_labels[label]

    def read(self, label, count=1):
        start = self.address_of(label)
        values = self.mem[start : start + count]
        return values[0] if count == 1 else values

    def print_metrics(self):
        print(f"  Instruções executadas: {self.instruction_count}")
        print(f"  Ciclos estimados:      {self.cycle_count}")
        if self.instruction_count:
            print(
                f"  CPI médio:             {self.cycle_count / self.instruction_count:.2f}"
            )
        print(
            "  Por instrução:        ",
            ", ".join(f"{op}={n}" for op, n in self.histogram.most_common()),
        )

    def dump(self):
        names = {index: name for name, index in self.REGISTERS.items()}
        print("Registradores não nulos:")
        for index, value in enumerate(self.regs):
            if value != 0:
                print(f"  {names[index]:5} = {value}")
        if self.data_labels:
            print("Dados:")
            self.print_data()

    def print_data(self):
        starts = sorted(self.data_labels.items(), key=lambda item: item[1])
        ends = [address for _, address in starts[1:]] + [len(self.data)]
        for (label, start), end in zip(starts, ends):
            print(f"  {label} = {self.mem[start:end]}")


def main():
    if len(sys.argv) != 2:
        print("Uso: python main.py programa.asm")
        print("     python main.py --graficos")
        return

    if sys.argv[1] == "--graficos":
        from graficos import gerar_graficos

        gerar_graficos(CPU)
        return

    cpu = CPU()
    try:
        cpu.load(sys.argv[1])
    except (OSError, ValueError) as error:
        print(f"Erro de montagem: {error}")
        return

    if cpu.data_labels:
        print("Entrada:")
        cpu.print_data()

    try:
        cpu.run()
    except RuntimeError as error:
        print(error)

    cpu.dump()
    print("Métricas:")
    cpu.print_metrics()


main()
