# Runs llvm-diff on small hand written pairs and prints output and exit code.
B=$(realpath "$1"); D=$(mktemp -d); cd "$D"
run() { echo "##### $1"; "$B" "$1.a.ll" "$1.b.ll" 2>&1 | grep -vE '^ *#?[0-9]+ .*0x|^Stack dump|^PLEASE'; echo "exit ${PIPESTATUS[0]}"; }
body() { printf 'define i1 @f(i32 %%a, i32 %%b) {\nentry:\n  %%x = icmp eq i32 %%a, 0\n  %%y = icmp eq i32 %%b, 0\n  %%and = and i1 %s\n  ret i1 %%and\n}\n' "$1"; }
body '%x, %y' > reported.a.ll; body '%y, %x' > reported.b.ll; run reported
phi() { printf 'define void @f() {\nentry:\n  br label %%loop\nloop:\n  %%p = phi i32 [ 0, %%entry ], [ %%q, %%loop ]\n  %%q = phi i32 [ 1, %%entry ], [ %s, %%loop ]\n  br label %%loop\n}\n' "$1"; }
phi '%p' > phiswap.a.ll; phi '%q' > phiswap.b.ll; run phiswap
cp phiswap.a.ll phisame.a.ll; cp phiswap.a.ll phisame.b.ll; run phisame
twin() { printf 'define i32 @f(ptr %%p) {\nentry:\n  %%x = load volatile i32, ptr %%p\n  %%y = load volatile i32, ptr %%p\n  %%s = sub i32 %s\n  ret i32 %%s\n}\n' "$1"; }
twin '%x, %y' > twins.a.ll; twin '%y, %x' > twins.b.ll; run twins
later() { printf 'define i32 @f(i32 %%a, i32 %%b) {\nentry:\n  %%x = add i32 %%a, 1\n  %%y = add i32 %%b, 2\n  %%s = sub i32 %s\n  br label %%next\nnext:\n  %%t = add i32 %%s, %s\n  ret i32 %%t\n}\n' "$1" "$2"; }
later '%x, %y' 5 > laterblock.a.ll; later '%y, %x' 6 > laterblock.b.ll; run laterblock
later '%x, %y' 5 > laterdirect.a.ll; later '%x, 7' 6 > laterdirect.b.ll; run laterdirect
