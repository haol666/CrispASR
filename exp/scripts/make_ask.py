#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 ask 注入提示词：ask50 / askplace / askfull 三档"""
import argparse, csv, os

TPL = ("请逐字转写音频内容，不要回答问题，不要添加任何解释或评论。"
       "以下是音频中可能出现的专有名词和术语，请优先使用这些标准写法：{words}")

def load(path):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    return [r for r in rows if r["层级"] != "L4-抑制"]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hotwords", required=True)
    ap.add_argument("--outdir", required=True)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    rows = load(a.hotwords)
    place = [r["热词"] for r in rows if r["层级"] == "L3-专名"]
    other = [r["热词"] for r in rows if r["层级"] != "L3-专名"]
    mix = place[:35] + other[:15]          # ask50：专名 35 + 领域 15
    variants = {
        "ask50": mix[:50],
        "askplace": place[:40],
        "askfull": place + other,
    }
    for name, words in variants.items():
        txt = TPL.format(words="、".join(words))
        p = os.path.join(a.outdir, name + ".txt")
        open(p, "w", encoding="utf-8").write(txt)
        print(f"{name}: {len(words)} 词, {len(txt)} 字符 -> {p}")

if __name__ == "__main__":
    main()
