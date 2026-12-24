"""Exact minimum set cover, batch solver (stdlib only).

Input:  T, then per instance "U M" and M lines "k e1 ... ek".
Output: one integer per instance -- the minimum number of subsets whose
union is {0..U-1}, or -1 when some element is in no subset.

Grader contract: read the single file /input/<id>.in, write
/output/<id>.out. When /input has no .in file (local testing), fall
back to stdin -> stdout.

Method: bitmask branch-and-bound. Dedupe + dominated-set removal,
elements permuted by degree so the first uncovered bit is always a
rarest element (MRV branching), lower bounds ceil(uncovered/maxsize)
and a greedy element-packing bound, three greedy upper bounds, then
iterative-deepening DFS from the lower bound with a failed-mask memo
and a minimum-gain candidate filter.
"""
import os, sys
sys.setrecursionlimit(10000)

def solve_instance(U, masks):
    if U == 0:
        return 0
    full = (1 << U) - 1
    seen = set()
    sets = []
    for m in masks:
        m &= full
        if m and m not in seen:
            seen.add(m)
            sets.append(m)
    union = 0
    for m in sets:
        union |= m
    if union != full:
        return -1
    sizes = [m.bit_count() for m in sets]
    maxsize = max(sizes)
    if min(sizes) != maxsize:
        # drop sets that are subsets of another set
        kept = []
        for m in sorted(sets, key=int.bit_count, reverse=True):
            for k in kept:
                if m & ~k == 0:
                    break
            else:
                kept.append(m)
        sets = kept
        maxsize = kept[0].bit_count()
    # permute elements by degree ascending: first uncovered bit is then
    # always a rarest uncovered element (MRV branching for free)
    degree0 = [0] * U
    for m in sets:
        mm = m
        while mm:
            b = mm & -mm
            degree0[b.bit_length() - 1] += 1
            mm ^= b
    perm = sorted(range(U), key=lambda e: degree0[e])
    inv = [0] * U
    for i, e in enumerate(perm):
        inv[e] = i
    psets = []
    for m in sets:
        nm = 0
        mm = m
        while mm:
            b = mm & -mm
            nm |= 1 << inv[b.bit_length() - 1]
            mm ^= b
        psets.append(nm)
    sets = psets
    degree = [degree0[perm[i]] for i in range(U)]
    inv_degree = [1.0 / d if d else 0.0 for d in degree]
    elem_sets = [[] for _ in range(U)]
    for m in sorted(sets, key=int.bit_count, reverse=True):
        mm = m
        while mm:
            b = mm & -mm
            elem_sets[b.bit_length() - 1].append(m)
            mm ^= b
    # conflict[e] = union of sets containing e; a packing of elements no two
    # of which share a set needs that many distinct sets (lower bound)
    conflict = [0] * U
    for e in range(U):
        c = 0
        for m in elem_sets[e]:
            c |= m
        conflict[e] = c
    pack_items = [(1 << e, conflict[e]) for e in sorted(range(U), key=lambda e: conflict[e].bit_count())]

    def packing_lb(uncovered, rem, pack_items=pack_items):
        blocked = 0
        cnt = 0
        for bit, conf in pack_items:
            if uncovered & bit and not blocked & bit:
                cnt += 1
                if cnt > rem:
                    return cnt
                blocked |= conf
        return cnt

    lb = -(-U // maxsize)
    pack_root = packing_lb(full, 10 ** 9)
    use_packing = pack_root > lb
    if pack_root > lb:
        lb = pack_root

    def greedy(mode):
        uncovered = full
        cnt = 0
        while uncovered:
            if mode == 2:
                e = (uncovered & -uncovered).bit_length() - 1
                cand = elem_sets[e]
            else:
                cand = sets
            best_m = 0
            best_key = -1.0
            for m in cand:
                g = m & uncovered
                if not g:
                    continue
                if mode == 1:
                    s = 0.0
                    gg = g
                    while gg:
                        b = gg & -gg
                        s += inv_degree[b.bit_length() - 1]
                        gg ^= b
                    key = s
                else:
                    key = g.bit_count()
                if key > best_key:
                    best_key = key
                    best_m = m
            uncovered &= ~best_m
            cnt += 1
        return cnt

    ub = greedy(0)
    g1 = greedy(1)
    if g1 < ub:
        ub = g1
    g2 = greedy(2)
    if g2 < ub:
        ub = g2
    if lb >= ub:
        return ub

    failed = {}

    def dfs(uncovered, rem, elem_sets=elem_sets, degree=degree,
            maxsize=maxsize, failed=failed, packing_lb=packing_lb,
            use_packing=use_packing):
        if not uncovered:
            return 0
        if rem == 0:
            return None
        pc = uncovered.bit_count()
        if pc > rem * maxsize:
            return None
        e = (uncovered & -uncovered).bit_length() - 1
        if pc <= maxsize:
            for m in elem_sets[e]:
                if uncovered & ~m == 0:
                    return 1
            if rem == 1:
                return None
        if degree[e] == 1:
            r = dfs(uncovered & ~elem_sets[e][0], rem - 1)
            return None if r is None else r + 1
        if use_packing and packing_lb(uncovered, rem) > rem:
            return None
        if rem >= 3:
            prev = failed.get(uncovered)
            if prev is not None and prev >= rem:
                return None
        else:
            prev = None
        # branch on rarest uncovered element; candidate gains sorted by size,
        # dominated gains dropped, gains too small to finish in rem-1 dropped
        min_gain = pc - (rem - 1) * maxsize
        gains = [m & uncovered for m in elem_sets[e]]
        gains.sort(key=int.bit_count, reverse=True)
        kept = []
        for g in gains:
            if g.bit_count() < min_gain:
                break
            for k in kept:
                if g & ~k == 0:
                    break
            else:
                kept.append(g)
        for g in kept:
            r = dfs(uncovered & ~g, rem - 1)
            if r is not None:
                return r + 1
        if rem >= 3 and (prev is None or rem > prev):
            failed[uncovered] = rem
        return None

    # iterative deepening from the lower bound; failed-mask memo stays
    # valid across k (it stores the largest rem proven impossible)
    k = lb
    while k < ub:
        r = dfs(full, k)
        if r is not None:
            return r
        k += 1
    return ub

def solve_data(data):
    nums = list(map(int, data.split()))
    if not nums:
        return b""
    t = nums[0]
    idx = 1
    out = []
    n = len(nums)
    for _ in range(t):
        if idx >= n:
            break
        U = nums[idx]; M = nums[idx + 1]; idx += 2
        masks = []
        for _ in range(M):
            k = nums[idx]; idx += 1
            m = 0
            for j in range(idx, idx + k):
                e = nums[j]
                if 0 <= e < U:
                    m |= 1 << e
            idx += k
            masks.append(m)
        out.append(str(solve_instance(U, masks)))
    return ("\n".join(out) + "\n").encode()

def main():
    try:
        names = [f for f in os.listdir("/input") if f.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        result = solve_data(data)
        try:
            os.makedirs("/output", exist_ok=True)
        except OSError:
            pass
        with open("/output/" + name[:-3] + ".out", "wb") as f:
            f.write(result)
    else:
        data = sys.stdin.buffer.read()
        if data:
            sys.stdout.buffer.write(solve_data(data))

if __name__ == "__main__":
    main()
