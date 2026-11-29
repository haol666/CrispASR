#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""评测：专名KER / 句级CER / 空输出率 / 误插率 / 耗时，按组汇总。
KER 拆两个口径：raw（空输出按全错计）与 nonempty（仅统计有输出的句）。"""
import argparse, csv, os, re, glob

def norm(s):
    return re.sub(r"[\s\W]+", "", s or "")

def cer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    if not r: return 0.0
    dp = list(range(len(h) + 1))
    for i in range(1, len(r) + 1):
        prev, dp[0] = dp[0], i
        for j in range(1, len(h) + 1):
            cur = dp[j]
            dp[j] = min(dp[j] + 1, dp[j-1] + 1, prev + (r[i-1] != h[j-1]))
            prev = cur
    return dp[len(h)] / len(r)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--testset", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--hotwords", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    man = {r["id"]: r for r in csv.DictReader(open(os.path.join(a.testset, "manifest.csv"), encoding="utf-8-sig"))}
    inj = []
    if a.hotwords and os.path.exists(a.hotwords):
        inj = [r["热词"] for r in csv.DictReader(open(a.hotwords, encoding="utf-8-sig")) if r["层级"] != "L4-抑制"]

    timings = {}
    tf = os.path.join(a.results, "timings.csv")
    if os.path.exists(tf):
        for r in csv.DictReader(open(tf)):
            timings[(r["group"], r["id"])] = (int(r["rc"]), float(r["seconds"]))

    groups = sorted(os.path.basename(p) for p in glob.glob(os.path.join(a.results, "*")) if os.path.isdir(p))
    rows = []
    for g in groups:
        n_all = n_empty = 0
        hot_tot = hot_err = hot_tot_ne = hot_err_ne = 0
        cer_sum = n_cer = cer_ne = n_cer_ne = 0
        ins_tot = ins_hit = 0
        t_sum = t_n = 0
        empties = []
        for f in glob.glob(os.path.join(a.results, g, "*.txt")):
            sid = os.path.basename(f)[:-4]
            if sid not in man: continue
            m = man[sid]
            hyp = open(f, encoding="utf-8", errors="ignore").read().strip()
            empty = (len(hyp) == 0)
            n_all += 1
            if empty:
                n_empty += 1; empties.append(sid)
            hyp_n = norm(hyp)
            if m["type"] == "hot":
                wrong = 0; tot = 0
                for w in m["hotwords_or_trap_note"].split("|"):
                    if not w: continue
                    tot += 1
                    if norm(w) not in hyp_n: wrong += 1
                hot_tot += tot; hot_err += wrong
                if not empty:
                    hot_tot_ne += tot; hot_err_ne += wrong
                c = cer(m["text"], hyp)
                cer_sum += c; n_cer += 1
                if not empty:
                    cer_ne += c; n_cer_ne += 1
            else:
                ins_tot += 1
                if any(norm(w) and norm(w) in hyp_n for w in inj): ins_hit += 1
                cer_sum += cer(m["text"], hyp); n_cer += 1
                if not empty:
                    cer_ne += cer(m["text"], hyp); n_cer_ne += 1
            if (g, sid) in timings:
                t_sum += timings[(g, sid)][1]; t_n += 1
        rows.append({
            "group": g, "n": n_all,
            "空输出": f"{n_empty}/{n_all}",
            "hot_KER%": round(hot_err / hot_tot * 100, 1) if hot_tot else "",
            "KER_非空%": round(hot_err_ne / hot_tot_ne * 100, 1) if hot_tot_ne else "",
            "CER%": round(cer_sum / n_cer * 100, 1) if n_cer else "",
            "CER_非空%": round(cer_ne / n_cer_ne * 100, 1) if n_cer_ne else "",
            "误插率%": round(ins_hit / ins_tot * 100, 1) if ins_tot else "",
            "平均耗时s": round(t_sum / t_n, 1) if t_n else "",
            "空输出清单": ",".join(empties) or "-",
        })
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()) if rows else ["group"])
        w.writeheader(); w.writerows(rows)
    print(open(a.out, encoding="utf-8-sig").read())

if __name__ == "__main__":
    main()
