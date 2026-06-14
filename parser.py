"""
Verilog Netlist Parser
Handles both Verilog-1995 (body declarations) and Verilog-2001 (header declarations).
Also handles: output reg, escaped identifiers, buses, flat and hierarchical netlists.
"""

import re
from dataclasses import dataclass, field

HARD_MACRO_PREFIXES = ('spram', 'sram', 'dram', 'rom', 'pll', 'serdes', 'fifo')


@dataclass
class Port:
    name: str
    direction: str   # 'input' | 'output'
    width: int = 1
    msb: int = 0
    lsb: int = 0


@dataclass
class CellInstance:
    cell_type: str
    instance_name: str
    connections: dict = field(default_factory=dict)
    is_hard_macro: bool = False


@dataclass
class Module:
    name: str
    ports:      list = field(default_factory=list)
    wires:      list = field(default_factory=list)
    instances:  list = field(default_factory=list)
    submodules: list = field(default_factory=list)

    @property
    def inputs(self):
        return [p for p in self.ports if p.direction == 'input']

    @property
    def outputs(self):
        return [p for p in self.ports if p.direction == 'output']

    @property
    def hard_macro_count(self):
        return sum(1 for i in self.instances if i.is_hard_macro)

    def cell_counts(self):
        d = {}
        for inst in self.instances:
            d[inst.cell_type] = d.get(inst.cell_type, 0) + 1
        return d

    def connectivity(self, known_modules: set) -> dict:
        wire_map = {}
        for inst in self.instances:
            if inst.cell_type not in known_modules:
                continue
            for port, wire in inst.connections.items():
                wire_map.setdefault(wire, []).append((inst.instance_name, port))

        connections = {}
        for wire, endpoints in wire_map.items():
            if len(endpoints) >= 2:
                for i in range(len(endpoints)):
                    for j in range(i+1, len(endpoints)):
                        a, b = endpoints[i][0], endpoints[j][0]
                        key = (min(a,b), max(a,b))
                        connections[key] = connections.get(key, 0) + 1
        return connections


class VerilogParser:
    def __init__(self):
        self.modules = {}

    def parse_file(self, filepath: str):
        self.modules = {}
        with open(filepath, 'r') as f:
            content = f.read()

        # Normalize line endings
        content = content.replace('\r\n', '\n').replace('\r', '\n')

        # Remove single-line comments
        content = re.sub(r'//[^\n]*', '', content)
        # Remove block comments
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)

        # Match each module block
        module_re = re.compile(
            r'\bmodule\b\s+(\w+)\s*(\([^;]*?\))?\s*;(.*?)\bendmodule\b',
            re.DOTALL
        )

        for m in module_re.finditer(content):
            mod_name   = m.group(1)
            header_str = m.group(2) or ''   # everything inside module ( ... )
            body_str   = m.group(3)

            mod = Module(name=mod_name)

            # Parse ports from header (Verilog-2001 style)
            self._parse_port_declarations(header_str, mod)

            # Parse ports from body (Verilog-1995 style) — adds any missed
            self._parse_port_declarations(body_str, mod)

            self._parse_wires(body_str, mod)
            self._parse_instances(body_str, mod)
            self.modules[mod_name] = mod

        # Build submodule hierarchy
        known = set(self.modules.keys())
        for mod in self.modules.values():
            seen = set()
            for inst in mod.instances:
                if inst.cell_type in known and inst.cell_type not in seen:
                    mod.submodules.append(inst.cell_type)
                    seen.add(inst.cell_type)

        return self.modules

    def _parse_port_declarations(self, text: str, mod: Module):
        """
        Handles both:
          input [7:0] a, b;           (semicolon-terminated, body style)
          input [7:0] a,              (comma-terminated, header style)
          output reg [1:0] alu_ctrl   (with reg keyword)
        """
        existing_names = {p.name for p in mod.ports}

        # Pattern: (input|output) [reg] [wire] [[msb:lsb]] name1, name2 [,|;]
        pat = re.compile(
            r'\b(input|output)\b'           # direction
            r'(?:\s+(?:reg|wire))*'         # optional reg/wire
            r'\s*(?:\[(\d+)\s*:\s*(\d+)\])?' # optional bus [msb:lsb]
            r'\s+([\w\s,]+?)'               # port names
            r'\s*(?:;|(?=\s*(?:input|output|wire|reg|always|assign|endmodule|\))))',
            re.DOTALL
        )

        for m in pat.finditer(text):
            direction = m.group(1)
            msb = int(m.group(2)) if m.group(2) else 0
            lsb = int(m.group(3)) if m.group(3) else 0
            width = msb - lsb + 1 if msb else 1
            names_str = m.group(4)
            # Clean up names — remove trailing commas, split
            names = [n.strip().rstrip(',') for n in re.split(r'[,\s]+', names_str)
                     if n.strip().rstrip(',')]
            for name in names:
                if name and name not in existing_names and re.match(r'^\w+$', name):
                    mod.ports.append(Port(
                        name=name, direction=direction,
                        width=width, msb=msb, lsb=lsb
                    ))
                    existing_names.add(name)

    def _parse_wires(self, body: str, mod: Module):
        pat = re.compile(r'\bwire\b\s*(?:\[\d+\s*:\s*\d+\])?\s*([\w,\s\\./]+?)\s*;')
        for m in pat.finditer(body):
            mod.wires.extend([n.strip() for n in m.group(1).split(',') if n.strip()])

    def _parse_instances(self, body: str, mod: Module):
        keywords = {
            'module','endmodule','input','output','wire','reg','always',
            'begin','end','if','else','assign','parameter','localparam',
            'generate','endgenerate','for','case','endcase','inout',
            'posedge','negedge','initial','integer','real','time'
        }
        pat = re.compile(r'\b(\w+)\s+(\\[\S]+|\w+)\s*\((.*?)\)\s*;', re.DOTALL)
        for m in pat.finditer(body):
            ctype, iname, conn_str = m.group(1), m.group(2), m.group(3)
            if ctype in keywords:
                continue
            conns = {c.group(1): c.group(2).strip()
                     for c in re.finditer(r'\.(\w+)\s*\(([^)]*)\)', conn_str)}
            mod.instances.append(CellInstance(
                cell_type=ctype, instance_name=iname, connections=conns,
                is_hard_macro=ctype.lower().startswith(HARD_MACRO_PREFIXES)
            ))

    def get_top_module(self):
        """Top module = not instantiated by any other module."""
        all_instantiated = set()
        for mod in self.modules.values():
            for inst in mod.instances:
                all_instantiated.add(inst.cell_type)
        for name, mod in self.modules.items():
            if name not in all_instantiated and mod.submodules:
                return mod
        # fallback: module with most instances
        return max(self.modules.values(),
                   key=lambda m: len(m.instances), default=None)