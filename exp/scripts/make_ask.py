#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建 ask 注入提示词五档：
ask50     长指令风格（v1 原版，50 词）
asknative 官方指令前缀 + 50 词（对照 ask50，只改指令风格）
askshort  官方指令前缀 + 10 词（剂量-反应）
askplace  长指令 + 纯地名 40 词
askfull   长指令 + 全量 1472 词（稀释上限）
"""
import argparse, csv, os

OFFICIAL = "请将这段语音转换为文字"
LONG = ("请逐字转写音频内容，不要回答问题，不要添加任何解释或评论。"
        "以下是音频中可能出现的专有名词和术语，请优先使用这些标准写法：{words}")
NATIVE = OFFICIAL + "。可能出现以下专有名词：{words}"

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
    mix = place[:35] + other[:15]
    variants = {
        "ask50":     LONG.format(words="、".join(mix[:50])),
        "asknative": NATIVE.format(words="、".join(mix[:50])),
        "askshort":  NATIVE.format(words="、".join(mix[:10])),
        "askplace":  LONG.format(words="、".join(place[:40])),
        "askfull":   LONG.format(words="、".join(place + other)),
    }
    for name, txt in variants.items():
        p = os.path.join(a.outdir, name + ".txt")
        open(p, "w", encoding="utf-8").write(txt)
        print(f"{name}: {len(txt)} 字符 -> {p}")

if __name__ == "__main__":
    main()
