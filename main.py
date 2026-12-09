#!/usr/bin/env python3
"""Batch maze solver for "64-Maze Blitz: Fastest Python Solver Wins" (v2).

Reads the batch of mazes from /input/<id>.in (or MAKEFUN_INPUT_DIR under the
kit's process driver) and writes the answers to /output/<id>.out
(MAKEFUN_OUTPUT_DIR). When no input file is present, reads the batch from
standard input and writes the answers to standard output (the listing's
sample check pipes stdin/stdout).

Input: first line T, then per maze "R C" + R lines of exactly C chars
('.', '#', 'S', 'E'). Answer: T lines, shortest steps S->E (4-dir, no
wrap, no diagonals) or -1. Python 3.13, standard library only.

Method: 1-bit-per-cell bitboard BFS. Each maze becomes one big int with one
bit per cell (1 = open, 0 = wall), rows laid out most-significant first
with one 0 guard bit appended to every row (stride C+1 bits), so a shift
by +-1 bit steps left/right and by +-(C+1) bits steps up/down without ever
bleeding across a row edge. One BFS layer is a handful of big-int ops on
the whole grid at once, so wide frontiers cost O(layers) instead of
O(visited cells). A maze whose frontier stays narrow (a corridor: few new
cells per layer) aborts the bitboard after 32 layers and falls back to the
flat-grid per-cell BFS, which is optimal there.
"""
import os
import sys

# bytes.translate table for bit packing: '.'/'S'/'E' -> b'1', else b'0'.
_BIN = bytes(49 if i in (46, 69, 83) else 48 for i in range(256))


def _solve_cell(rows, r, c):
    """Flat-grid per-cell BFS: optimal for narrow mazes."""
    w = c + 1
    flat = bytearray(b"#" * ((r + 2) * w))
    for i, row in enumerate(rows):
        flat[(i + 1) * w:(i + 1) * w + c] = row
    s = flat.find(83)  # 'S'
    e = flat.find(69)  # 'E'
    dist = [-1] * ((r + 2) * w)
    dist[s] = 0
    q = [s]
    head = 0
    fl = flat
    di = dist
    while head < len(q):
        cur = q[head]
        head += 1
        d = di[cur] + 1
        nb = cur - 1
        if fl[nb] != 35 and di[nb] < 0:
            if nb == e:
                return d
            di[nb] = d
            q.append(nb)
        nb = cur + 1
        if fl[nb] != 35 and di[nb] < 0:
            if nb == e:
                return d
            di[nb] = d
            q.append(nb)
        nb = cur - w
        if fl[nb] != 35 and di[nb] < 0:
            if nb == e:
                return d
            di[nb] = d
            q.append(nb)
        nb = cur + w
        if fl[nb] != 35 and di[nb] < 0:
            if nb == e:
                return d
            di[nb] = d
            q.append(nb)
    return -1


def _solve_maze(rows, r, c):
    # Bit layout: bit (R-1-i)*(C+1) + (C-j) is cell (i, j); the low bit of
    # every row block is a 0 guard, so +-1 shifts never cross a row edge.
    stride = c + 1
    bits = b"".join(row.translate(_BIN) + b"0" for row in rows)
    open_mask = int(bits, 2)
    si = ej = -1
    for i, row in enumerate(rows):
        j = row.find(b"S")
        if j >= 0:
            si = (r - 1 - i) * stride + (c - j)
        j = row.find(b"E")
        if j >= 0:
            ej = (r - 1 - i) * stride + (c - j)
    s_bit = 1 << si
    e_bit = 1 << ej
    frontier = s_bit
    visited = s_bit
    d = 0
    while True:
        d += 1
        f = frontier
        nxt = ((f << 1) | (f >> 1) | (f << stride) | (f >> stride)) & open_mask
        nxt &= ~visited
        if not nxt:
            return -1
        if nxt & e_bit:
            return d
        visited |= nxt
        frontier = nxt
        # Narrow-frontier abort: after 32 layers, a corridor has visited
        # ~1 cell/layer while an open grid has visited ~layers^2/2 cells.
        # Fall back to per-cell BFS (correct everywhere, optimal there);
        # the wasted bitboard work is bounded to 32 layers.
        if d == 32 and visited.bit_count() < 128:
            return _solve_cell(rows, r, c)


def solve_all(data):
    tokens = data.split()
    t = int(tokens[0])
    pos = 1
    out = []
    for _ in range(t):
        r = int(tokens[pos])
        c = int(tokens[pos + 1])
        pos += 2
        rows = tokens[pos:pos + r]
        pos += r
        out.append(str(_solve_maze(rows, r, c)))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = os.listdir(in_dir)
    except OSError:
        names = []
    files = [n for n in names if n.endswith(".in")]
    if files:
        name = files[0]
        with open(os.path.join(in_dir, name), "rb") as f:
            data = f.read()
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, name[:-3] + ".out"), "wb") as f:
            f.write(solve_all(data).encode())
    else:
        data = sys.stdin.buffer.read()
        sys.stdout.write(solve_all(data))


if __name__ == "__main__":
    main()
