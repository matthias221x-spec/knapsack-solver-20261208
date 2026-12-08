"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads one batch from /input/<id>.in (or $MAKEFUN_INPUT_DIR, falling back to
stdin when no input directory is present) and writes one answer line per case
to /output/<id>.out (or $MAKEFUN_OUTPUT_DIR, falling back to stdout).

Input: T, then per case "N W", then N lines "weight value".
Output: one line per case, the maximum total value within capacity W.

Method picked per case (all exact):
  * every usable item fits  -> sum of values
  * n <= 30 and meet-in-the-middle is cheapest -> MITM
  * otherwise the cheaper of DP over capacity (n*W cells) and DP over
    total value (n*sum(v) cells)
Zero-value items never change the answer and are dropped; zero-weight
positive-value items are always taken and added to a base value.
"""

import os
import sys
from bisect import bisect_right


def _dp_capacity(items, W):
    """Max value with total weight <= W. items: list of (weight, value).

    dp[j] is the max value with total weight EXACTLY j (-INF when unreachable),
    so entries beyond the processed total weight stay -INF (never a stale 0)
    and the range limit lim is safe. Answer is max(dp).
    """
    NEG = -(1 << 62)
    dp = [NEG] * (W + 1)
    dp[0] = 0
    lim = 0
    for w, v in items:
        hi = lim + w
        if hi > W:
            hi = W
        # Slice copies on the right are the old values (built before assignment).
        dp[w:hi + 1] = [a if a >= b + v else b + v for a, b in
                        zip(dp[w:hi + 1], dp[:hi + 1 - w])]
        lim = hi
    return max(dp)


def _dp_value(items, W, total_value):
    """Max value whose minimum weight is <= W. items: list of (weight, value)."""
    INF = 1 << 62
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    lim = 0
    for w, v in items:
        hi = lim + v
        if hi > total_value:
            hi = total_value
        # Slice copies on the right are the old values (built before assignment).
        dp[v:hi + 1] = [a if a <= b + w else b + w for a, b in
                        zip(dp[v:hi + 1], dp[:hi + 1 - v])]
        lim = hi
    for v in range(total_value, -1, -1):
        if dp[v] <= W:
            return v
    return 0


def _mitm(items, W):
    """Meet in the middle for small n. items: list of (weight, value)."""
    half = len(items) // 2
    left = items[:half]
    right = items[half:]

    def frontier(part):
        pts = [(0, 0)]
        for w, v in part:
            new = [(pw + w, pv + v) for pw, pv in pts if pw + w <= W]
            pts.extend(new)
            pts.sort(key=lambda p: (p[0], -p[1]))
            out = []
            best = -1
            for pw, pv in pts:
                if pv > best:
                    out.append((pw, pv))
                    best = pv
            pts = out
        return pts

    fa = frontier(left)
    fb = frontier(right)
    bw = [w for w, _ in fb]
    best = 0
    for w, v in fa:
        i = bisect_right(bw, W - w) - 1
        if i >= 0:
            tot = v + fb[i][1]
            if tot > best:
                best = tot
    return best


def _frontier(items, W):
    """Exact Pareto-frontier DP (fallback only, for cases meeting none of
    the four bounds the rules guarantee). Keeps nondominated (weight, value)
    pairs; the answer is the last pair's value."""
    pts = [(0, 0)]
    for w, v in items:
        new = [(pw + w, pv + v) for pw, pv in pts if pw + w <= W]
        if not new:
            continue
        merged = sorted(pts + new)
        out = []
        best = -1
        for pw, pv in merged:
            if pv > best:
                out.append((pw, pv))
                best = pv
        pts = out
    return pts[-1][1] if pts else 0


def solve_case(flat, W):
    """flat: flat list of 2*n ints (weight, value, ...). Returns optimal value."""
    base = 0
    items = []
    sum_w = 0
    sum_v = 0
    it = iter(flat)
    for w, v in zip(it, it):
        if v <= 0:
            continue
        if w <= 0:
            base += v
            continue
        if w > W:
            continue
        items.append((w, v))
        sum_w += w
        sum_v += v
    n = len(items)
    if n == 0 or W == 0:
        return base
    if sum_w <= W:
        return base + sum_v
    cost_cap = n * W
    cost_val = n * sum_v
    if n <= 30:
        cost_mitm = 1 << (n // 2 + 1)
        if cost_mitm < cost_cap and cost_mitm < cost_val:
            return base + _mitm(items, W)
    if cost_cap <= cost_val and cost_cap <= 2_000_000:
        items.sort(key=lambda p: p[0])
        return base + _dp_capacity(items, W)
    if cost_val <= 2_000_000:
        items.sort(key=lambda p: p[1])
        return base + _dp_value(items, W, sum_v)
    if n <= 34:
        return base + _mitm(items, W)
    # No bound met (the rules guarantee this never happens): exact fallback.
    return base + _frontier(items, W)


def solve_all(nums):
    """nums: all ints of the input. Returns list of answer ints."""
    t = nums[0]
    idx = 1
    out = []
    for _ in range(t):
        n = nums[idx]
        W = nums[idx + 1]
        idx += 2
        out.append(solve_case(nums[idx:idx + 2 * n], W))
        idx += 2 * n
    return out


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    in_path = None
    out_path = None
    try:
        names = sorted(n for n in os.listdir(in_dir) if n.endswith(".in"))
    except OSError:
        names = []
    if names:
        in_path = os.path.join(in_dir, names[0])
        out_path = os.path.join(out_dir, names[0][:-3] + ".out")
    if in_path is not None:
        with open(in_path, "rb") as f:
            data = f.read()
    else:
        data = sys.stdin.buffer.read()
    answers = solve_all(list(map(int, data.split())))
    text = "\n".join(map(str, answers)) + "\n"
    if out_path is not None:
        os.makedirs(out_dir, exist_ok=True)
        with open(out_path, "w") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


if __name__ == "__main__":
    main()
