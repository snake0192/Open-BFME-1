"""Read-only control-flow analysis for the hash-checked 1.03 inner display.

Paths overapproximate conditional branches. Calls are assumed to return
normally. No result authorizes a frame, including a balanced sequence.
"""
from functools import lru_cache

from capstone import CS_GRP_JUMP, CS_GRP_RET
from capstone.x86_const import X86_OP_IMM

# These labels describe instructions, not inferred callback names.
EVENTS = {
    0x6eb51e: "lock", 0x6eb537: "device-test",
    0x6eb552: "camera", 0x6eb565: "particles",
    0x6eb5ad: "shroud", 0x6eb5c8: "taint", 0x6eb60c: "begin",
    0x6eb631: "ui=1", 0x6eb656: "ui=-1", 0x6eb66a: "early-end",
    0x6eb702: "ui=1", 0x6eb737: "ui=0", 0x6eb774: "ui=1",
    0x6eb7a8: "ui=0", 0x6eb7bb: "ui=-1", 0x6eb923: "end",
    0x6eb936: "clear-could-render",
    0x6eb676: "unlock", 0x6eb97f: "unlock", 0x6eb9a3: "unlock",
}
BRANCHES = {
    0x6eb532: ("no-device", None),
    0x6eb53c: ("device-error", "device-ok"),
    0x6eb616: ("begin-failed", "begin-ok"),
}


def signatures(instructions):
    graph = {i.address: i for i in instructions}
    if (EVENTS.keys() | BRANCHES.keys()) - graph.keys():
        raise ValueError("missing display boundary")

    @lru_cache(None)
    def visit(pc):
        i = graph[pc]
        prefix = (EVENTS[pc],) if pc in EVENTS else ()
        if i.group(CS_GRP_RET):
            return {prefix}
        edges = []
        if i.group(CS_GRP_JUMP):
            if i.operands[0].type != X86_OP_IMM:
                raise ValueError("unresolved display jump")
            edges.append((i.operands[0].imm, BRANCHES.get(pc, (None, None))[0]))
        if i.mnemonic != "jmp":
            edges.append((pc+i.size, BRANCHES.get(pc, (None, None))[1]))
        result = set()
        for dst, label in edges:
            if dst <= pc or dst not in graph:
                raise ValueError(f"unexpected display edge {pc:#x} -> {dst:#x}")
            for tail in visit(dst):
                result.add(prefix + ((label,) if label else ()) + tail)
        return result

    return visit(0x6eb500)


def verify_path(path):
    if (path[0] != "lock" or path[-1] != "unlock" or
            path.count("lock") != 1 or path.count("unlock") != 1):
        raise ValueError("unbalanced render lock")
    if "device-ok" not in path and ("camera" in path or "particles" in path):
        raise ValueError("updates on missing or failed device")
    results = [e for e in path if e in ("begin-ok", "begin-failed")]
    if len(results) != path.count("begin") or len(results) > 1:
        raise ValueError("ambiguous begin result")
    if results and path.index(results[0]) < path.index("begin"):
        raise ValueError("premature begin result")
    ends = [e for e in path if e in ("early-end", "end")]
    if len(ends) != int("begin-ok" in path):
        raise ValueError("unpaired render exit")
    if ends and not path.index("begin") < path.index("begin-ok") < path.index(ends[0]):
        raise ValueError("misordered render exit")
    ui = tuple(e for e in path if e.startswith("ui="))
    allowed = {()} if not ends else (
        {("ui=1", "ui=-1")} if ends[0] == "early-end"
        else {(), ("ui=1", "ui=0", "ui=-1")})
    if ui and ends and not (path.index("begin-ok") < path.index(ui[0]) and
                            path.index(ui[-1]) < path.index(ends[0])):
        raise ValueError("UI outside render interval")
    if ui not in allowed:
        raise ValueError("unexpected UI lock sequence")


def report(pe, instructions):
    paths = signatures(instructions)
    for path in paths:
        verify_path(path)
    # Independent nested boundaries. No assumption that they execute together.
    probes = {
        0x7143f7: ("ff526c", "visibility"),
        0x7146f3: ("c60001", "shadow ready"),
        0x71471b: ("ff5234", "particle queue"),
        0x715ae5: ("e8e6032300", "pending delete cleanup"),
        0x945f09: ("ff12", "virtual disposal"),
        0x71b89b: ("8915809d2f01", "shroud clock store"),
        0x727adb: ("8915909d2f01", "taint clock store"),
    }
    for rva, (code, name) in probes.items():
        expected = bytes.fromhex(code)
        if pe.get_data(rva, len(expected)) != expected:
            raise ValueError(f"changed {name} site")
        print(f"{rva:#x} {name}")
    print(f"{len(paths)} static display signatures. Extra rendering remains disabled.")
    for path in sorted(paths):
        print(" -> ".join(path))
