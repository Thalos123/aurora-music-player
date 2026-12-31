# -*- coding: utf-8 -*-
"""把实验三带图报告拆成便于逐段复制的 ASCII HTML 片段。"""
import os
import re

DESK = r"C:\Users\33134_zbon5dy\Desktop"
SRC = os.path.join(DESK, "实验三报告_实验报告内容_可复制.html")
OUT = os.path.join(DESK, "实验三报告_带图分段复制")
os.makedirs(OUT, exist_ok=True)

s = open(SRC, encoding="utf-8").read().strip()
# 按顶层 <p ...>...</p> 与 <table>...</table> 切块
raw_blocks = re.findall(r"<(?:p|table)\b[^>]*>.*?</(?:p|table)>", s, re.S)

def split_table(t: str) -> list[str]:
    m = re.search(r"<table[^>]*>(.*)</table>", t, re.S)
    if not m or len(t) < 60000:
        return [t]
    rows = re.findall(r"<tr[^>]*>.*?</tr>", m.group(1), re.S)
    if len(rows) < 3:
        return [t]
    head = rows[0]
    return ["<table>" + head + "".join(rows[i:i + 4]) + "</table>"
            for i in range(1, len(rows), 4)]

blocks = []
for rb in raw_blocks:
    blocks.extend(split_table(rb))

chunks, cur, imgs, size = [], [], 0, 0
for b in blocks:
    n = b.count("<img ")
    if cur and (size + len(b) > 130000 or imgs + n > 2):
        chunks.append("".join(cur))
        cur, imgs, size = [], 0, 0
    cur.append(b)
    imgs += n
    size += len(b)
if cur:
    chunks.append("".join(cur))

for i, c in enumerate(chunks, 1):
    p = os.path.join(OUT, "c%02d.html" % i)
    open(p, "w", encoding="utf-8").write(c)
    print("c%02d.html" % i, len(c), "bytes,", c.count("<img "), "imgs")
print("TOTAL chunks", len(chunks))
