"""Swap two operands in copies of existing tests and compare two llvm-diff builds."""
import collections, concurrent.futures as cf, difflib, glob, os, random, re, subprocess, sys, tempfile
base, fix, probe = map(os.path.abspath, sys.argv[1:4])
random.seed(1)
OP = re.compile(r"^(\s+%[\w.]+ = (?:add|sub|mul|and|or|xor|shl|lshr|udiv|icmp \w+|fadd|fsub|fmul|fcmp \w+)\b[^%,]* )(%[\w.]+), (%[\w.]+)(.*)$", re.M)
files = [f for d in ("Transforms", "CodeGen/X86") for f in glob.glob(f"llvm/test/{d}/**/*.ll", recursive=True) if os.path.getsize(f) < 60000]
random.shuffle(files)
tmp = tempfile.mkdtemp()
def run(b, x, y):
    try:
        p = subprocess.run([b, x, y], capture_output=True, timeout=20)
        return p.returncode, re.sub(rb"0x[0-9a-f]+", b"0xADDR", p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return "timeout", b""
def check(x, y):
    b, f = run(base, x, y), run(fix, x, y)
    note = ""
    if kind(f) == "CRASH":
        marks = re.findall(rb"@(first pass|block diff)", run(probe, x, y)[1])
        note = "crash in " + (marks[-1].decode() if marks else "?")
    elif b != f and kind(b) != "CRASH":
        seen = {run(base, x, y) for _ in range(20)}
        note = f"base alone prints {len(seen | {b})} outputs, fix output among them: {f in seen}"
        print(x, note, *list(difflib.unified_diff(b[1].decode().splitlines(), f[1].decode().splitlines(), lineterm=""))[:30], sep="\n")
    return b, f, note
def one(job):
    i, f = job
    text = open(f, errors="replace").read()
    out = [("self", f, *check(f, f))]
    ms = [m for m in OP.finditer(text) if m[2] != m[3]]
    for k, m in enumerate(random.Random(i).sample(ms, min(3, len(ms)))):
        g = f"{tmp}/{i}_{k}.ll"
        open(g, "w").write(text[:m.start()] + m[1] + m[3] + ", " + m[2] + m[4] + text[m.end():])
        out.append(("swap", f"{f}:{text[:m.start()].count(chr(10)) + 2}", *check(f, g)))
    return out
C = collections.Counter(); ex = collections.defaultdict(list)
def kind(r):
    rc = r[0]
    return {0: "same", 1: "differs"}.get(rc, "CRASH" if isinstance(rc, int) and rc < 0 else str(rc))
with cf.ThreadPoolExecutor(os.cpu_count()) as p:
    for rs in p.map(one, enumerate(files[:6000])):
        for w, name, b, f, note in rs:
            key = (w, "base " + kind(b), "fix " + kind(f), "same output" if b == f else "other output", note)
            C[key] += 1
            if len(ex[key]) < 4: ex[key].append(name)
for k, v in sorted(C.items()): print(v, *k, "| e.g.", ex[k][:3])
bad = [k for k in C if ("CRASH" not in k[1] and k[3] == "other output" and "among them: True" not in k[4])]
print("changed results where base did not crash:", bad)
sys.exit(bool(bad))
