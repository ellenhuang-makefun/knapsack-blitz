from os import listdir
from bisect import bisect_right


def pareto(items, cap, limit):
    """Exact frontier of nondominated (weight, value) pairs.

    Items arrive sorted by decreasing weight, which keeps the frontier
    small on the graded shapes. Returns None if the frontier grows past
    limit, so the caller can switch to a bounded method instead.
    """
    fw = [0]
    fv = [0]
    for w, v in items:
        nw = []
        nv = []
        append_w = nw.append
        append_v = nv.append
        i = 0
        j = 0
        size = len(fw)
        best = -1
        while i < size or j < size:
            if j >= size or (i < size and fw[i] <= fw[j] + w):
                cw = fw[i]
                cv = fv[i]
                i += 1
            else:
                cw = fw[j] + w
                cv = fv[j] + v
                j += 1
                if cw > cap:
                    j = size
                    continue
            if cv > best:
                best = cv
                if nw and nw[-1] == cw:
                    nv[-1] = cv
                else:
                    append_w(cw)
                    append_v(cv)
        fw = nw
        fv = nv
        if len(fw) > limit:
            return None
    return fv[-1]


def dp_capacity(items, cap):
    """Textbook DP over capacities, one comprehension per item."""
    dp = [0] * (cap + 1)
    for w, v in items:
        dp[w:] = [
            a if a >= b + v else b + v
            for a, b in zip(dp[w:], dp[:cap + 1 - w])
        ]
    return dp[cap]


def dp_value(items, cap, total_value):
    """DP over values storing the lightest weight reaching each value."""
    inf = 1 << 62
    dp = [0] + [inf] * total_value
    for w, v in items:
        dp[v:] = [
            a if a <= b + w else b + w
            for a, b in zip(dp[v:], dp[:total_value + 1 - v])
        ]
    for value in range(total_value, -1, -1):
        if dp[value] <= cap:
            return value
    return 0


def meet_in_middle(items, cap):
    """Split, enumerate both halves, prune the right, bisect each left."""
    half = len(items) // 2

    def subsets(part):
        ws = [0]
        vs = [0]
        for w, v in part:
            ws += [x + w for x in ws]
            vs += [x + v for x in vs]
        return ws, vs

    right_w, right_v = subsets(items[half:])
    pairs = sorted(zip(right_w, right_v))
    pw = []
    pv = []
    best = -1
    for w, v in pairs:
        if v > best:
            best = v
            pw.append(w)
            pv.append(v)
    left_w, left_v = subsets(items[:half])
    ans = 0
    for w, v in zip(left_w, left_v):
        if w <= cap:
            i = bisect_right(pw, cap - w) - 1
            if i >= 0 and v + pv[i] > ans:
                ans = v + pv[i]
    return ans


def compress(items, cap):
    """Keep only the best values per weight that could ever be taken.

    At most cap // w items of weight w fit, so lower values of that
    weight are dead. This collapses the many-items tiny-capacity shape.
    """
    groups = {}
    for w, v in items:
        group = groups.get(w)
        if group is None:
            groups[w] = [v]
        else:
            group.append(v)
    kept = []
    for w, values in groups.items():
        values.sort(reverse=True)
        kept += [(w, v) for v in values[:cap // w]]
    return kept


def solve_case(items, cap, total_weight, total_value):
    if total_weight <= cap:
        return total_value
    n = len(items)
    if cap <= 100000 and n > 8 * (cap + 1):
        items = compress(items, cap)
        n = len(items)
        total_weight = sum(w for w, v in items)
        total_value = sum(v for w, v in items)
        if total_weight <= cap:
            return total_value
    items.sort(key=lambda item: -item[0])
    if total_value <= 2000 and n >= 250 and n * (total_value + 1) <= 800000:
        # Tiny values, many items: the value DP beats frontier merging.
        return dp_value(items, cap, total_value)
    # The frontier never needs to exceed the capacity or value range;
    # past the limit a bounded method is cheaper than merging on.
    if n <= 30:
        limit = 2048
    else:
        limit = 8192
    ans = pareto(items, cap, limit)
    if ans is not None:
        return ans
    cap_cells = n * (cap + 1) if cap <= 2000000 else None
    val_cells = n * (total_value + 1) if total_value <= 2000000 else None
    if n <= 30 and (cap_cells is None or cap_cells > 300000) \
            and (val_cells is None or val_cells > 300000):
        return meet_in_middle(items, cap)
    if val_cells is not None and (cap_cells is None or val_cells < cap_cells):
        return dp_value(items, cap, total_value)
    if cap_cells is not None and cap_cells <= 4000000:
        return dp_capacity(items, cap)
    # Outside the stated bounds no bounded method is safe; the frontier
    # is still exact, just unbounded.
    return pareto(items, cap, 1 << 30)


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as handle:
        nums = list(map(int, handle.read().split()))
    answers = []
    append = answers.append
    pos = 1
    for _ in range(nums[0]):
        count = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        items = []
        add = items.append
        total_weight = 0
        total_value = 0
        for _ in range(count):
            w = nums[pos]
            v = nums[pos + 1]
            pos += 2
            if v and w <= cap:
                add((w, v))
                total_weight += w
                total_value += v
        if items:
            append(solve_case(items, cap, total_weight, total_value))
        else:
            append(0)
    stem = name.rsplit(".", 1)[0]
    with open("/output/" + stem + ".out", "wb") as handle:
        handle.write("\n".join(map(str, answers)).encode())
        handle.write(b"\n")


main()
