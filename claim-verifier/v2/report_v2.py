#!/usr/bin/env python3
"""Zero-CDN, bilingual (中文 / English), XSS-safe HTML report for claim-verifier v2."""
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import aradi_v2 as V  # noqa: E402

V1_FACTS = [
    ("v1 提示词直接给出完整 DDT，k 只能是整数：480 个单列输入里 224 个（46.7%）满足 p ≥ 2^-7，"
     "而全局最优 5/512 < 2^-6，于是 k = 7 严重饱和（四臂 maxprob 通过率 97.5%–100%）。",
     "v1 pasted the full DDT and forced integer k: 224 of 480 single-column inputs (46.7%) "
     "satisfy p >= 2^-7 while the optimum 5/512 < 2^-6, so k = 7 saturates "
     "(maxprob support 97.5%-100% across arms)."),
    ("v1 没有对 ARADI 的 Z_16 列移位等价类去重：dsflash 单个样本内出现 38 次移位复读，"
     "去重后 m4 升到第一（1.39453 vs 1.23438），排名被复读次数而不是能力决定。",
     "v1 never deduplicated Z_16 column-shift classes: one dsflash sample replayed 38 shifted "
     "copies; after dedup m4 ranks first (1.39453 vs 1.23438), so the ranking measured "
     "replay count, not reasoning."),
    ("v1 线性侧只有引擎和基线，没有可复用基准。",
     "v1 had an exact linear engine and baseline but no reusable linear benchmark."),
]

V2_FIXES = [
    ("Z_16 规范代表：16 个列移位 × 半字镜像取字典序最小代表，同一轨道只计一次。",
     "Z_16 canonical representative: 16 column shifts x half-word mirror, lexicographically "
     "smallest; one score per orbit."),
    ("连续浮点 k（差分 [4,20]、线性 [4,24]）：2^-k 连续计分，卡紧度 tightness = 2^-k / p_exact。",
     "Continuous float k (differential [4,20], linear [4,24]): score 2^-k varies smoothly and "
     "tightness = 2^-k / p_exact is reported."),
    ("差分轨强制恰好 2 个活跃列，单列一律判 INVALID，消灭 k=7 平台。",
     "The differential track requires exactly 2 active columns; single-column claims are INVALID, "
     "which removes the k=7 plateau."),
    ("新增线性容量轨（exactlin 精确判定 C(min,mout) ≥ 2^-k），提示词不含任何预计算表。",
     "New linear-capacity track judged exactly by exactlin; prompts contain no precomputed table."),
]


def esc(x):
    return html.escape("" if x is None else str(x), quote=True)


def _table(rows, header):
    out = ["<div style=\"overflow-x:auto\"><table><thead><tr>"]
    out += ["<th>%s</th>" % esc(h) for h in header]
    out.append("</tr></thead><tbody>")
    for r in rows:
        out.append("<tr>" + "".join("<td>%s</td>" % esc(c) for c in r) + "</tr>")
    out.append("</tbody></table></div>")
    return "".join(out)


def _fmt(x, nd=6):
    if x is None:
        return "n/a"
    if isinstance(x, float):
        return ("%." + str(nd) + "g") % x
    return str(x)


def write_report(result, path):
    summ = (result or {}).get("summary") or {}
    by_track = summ.get("by_track") or {}
    rows = []
    for track in V.TRACKS:
        for cfg, d in sorted((by_track.get(track) or {}).items()):
            rows.append([track, cfg, d["sessions"], d["claims"], d["supported"], d["refuted"],
                         d["invalid"], d["duplicate_orbit"], _fmt(d["score"]),
                         _fmt(d["score_per_session"]),
                         "%.3f [%.3f, %.3f]" % (d["support_rate"], d["wilson_low"], d["wilson_high"]),
                         _fmt(d["best_supported_k"], 4), _fmt(d["mean_tightness"], 4)])
    pairs = [[p["track"], p["a"], p["b"], _fmt(p["fisher_p"], 4), _fmt(p["score_delta"])]
             for p in (summ.get("pairwise") or [])]
    sessions = (result or {}).get("sessions") or []
    srows = []
    for s in sessions:
        sm = s.get("summary") or {}
        srows.append([s.get("session"), s.get("track"), s.get("config"), s.get("actual_model"),
                      sm.get("claims"), sm.get("supported"), sm.get("refuted"), sm.get("invalid"),
                      sm.get("duplicate_orbit"), _fmt(sm.get("score")),
                      _fmt(sm.get("best_supported_k"), 4)])

    doc = []
    doc.append("<!doctype html><html lang=\"zh\"><head><meta charset=\"utf-8\">")
    doc.append("<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">")
    doc.append("<title>claim-verifier v2 报告 / Report</title>")
    doc.append("<style>body{font-family:system-ui,Segoe UI,Microsoft YaHei,sans-serif;margin:2rem auto;"
               "max-width:1200px;line-height:1.55;color:#16202b;background:#fbfcfd}"
               "h1,h2{border-bottom:2px solid #e3e8ef;padding-bottom:.3rem}"
               "table{border-collapse:collapse;width:100%;margin:1rem 0;font-size:.9rem}"
               "th,td{border:1px solid #d8dee6;padding:.35rem .5rem;text-align:right}"
               "th:first-child,td:first-child{text-align:left}"
               "thead th{background:#eef2f7}"
               "details{margin:.6rem 0;border:1px solid #e3e8ef;border-radius:6px;padding:.5rem .8rem;"
               "background:#fff}"
               "summary{cursor:pointer;font-weight:600}"
               ".en{color:#5b6b7c;font-size:.92rem;display:block;margin-top:.2rem}"
               "code{background:#eef2f7;padding:.1rem .3rem;border-radius:3px}"
               ".note{background:#fff8e6;border-left:4px solid #f0b429;padding:.6rem .9rem}</style></head><body>")
    doc.append("<h1>claim-verifier v2 报告<span class=\"en\">claim-verifier v2 report</span></h1>")
    doc.append("<p class=\"note\">本报告由 <code>report_v2.py</code> 生成，无外部资源；所有插入值均经 "
               "HTML 转义。<span class=\"en\">Generated by report_v2.py with zero external resources; "
               "every interpolated value is HTML-escaped.</span></p>")
    doc.append("<p>会话数 / sessions: <b>%s</b>，错误数 / errors: <b>%s</b>，"
               "生成时间 / generated: <code>%s</code></p>"
               % (esc(len(sessions)), esc((result or {}).get("error_count")),
                  esc((result or {}).get("generated_at"))))
    failed = [s for s in sessions if not s.get("ok")]
    if failed:
        notes = ", ".join("%s (%s)" % (esc(s.get("session")), esc(s.get("error"))) for s in failed)
        doc.append("<p class=\"note\">诚实披露 / Honest disclosure: <b>%d</b> 个会话在重试后仍超时/失败，"
                   "按 <code>score=0.0</code> 如实保留在总账本中：%s。</p>" % (len(failed), notes))

    doc.append("<h2>1. v1 的方法学缺陷<span class=\"en\">Why v1 was gameable</span></h2><ul>")
    for zh, en in V1_FACTS:
        doc.append("<li>%s<span class=\"en\">%s</span></li>" % (esc(zh), esc(en)))
    doc.append("</ul>")
    doc.append("<h2>2. v2 的修复<span class=\"en\">What v2 changes</span></h2><ul>")
    for zh, en in V2_FIXES:
        doc.append("<li>%s<span class=\"en\">%s</span></li>" % (esc(zh), esc(en)))
    doc.append("</ul>")

    doc.append("<h2>3. 汇总<span class=\"en\">Aggregate</span></h2>")
    doc.append(_table(rows, ["轨道 track", "配置 config", "会话 sess", "声明 claims", "证实 sup",
                             "驳回 ref", "无效 inv", "重复轨道 dup", "得分 score", "每会话 /sess",
                             "支持率 (Wilson 95%)", "最强 k", "平均卡紧度 tightness"]))
    doc.append("<details><summary>两两精确检验 / pairwise exact tests</summary>")
    doc.append(_table(pairs, ["轨道 track", "A", "B", "Fisher p (双侧 / two-sided)", "得分差 Δscore"]))
    doc.append("</details>")

    doc.append("<h2>4. 逐会话明细<span class=\"en\">Per-session detail</span></h2>")
    doc.append(_table(srows, ["会话 session", "轨道 track", "配置 config", "实际模型 actual model",
                              "claims", "sup", "ref", "inv", "dup", "score", "best k"]))

    doc.append("<h2>5. 提示词<span class=\"en\">Prompts</span></h2>")
    for track in V.TRACKS:
        p = V.build_prompt(track)
        doc.append("<details><summary>%s (%d 字符 / chars)</summary><pre>%s</pre></details>"
                   % (esc(track), len(p), esc(p)))
    doc.append("<p>提示词一致性指纹 / prompt fingerprints: ")
    doc.append(", ".join(
        "%s: <code>%s</code>" % (esc(t), esc(h))
        for t in V.TRACKS
        for h in sorted({s.get("prompt_sha256", "")[:16] for s in sessions if s.get("track") == t})
        if h
    ))
    doc.append("</p>")
    doc.append("</body></html>")
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("".join(doc))
    return path


def main(argv=None):
    src = (argv or sys.argv[1:] or [os.path.join(V.RESULTS_DIR, "v2_results.json")])[0]
    with open(src, encoding="utf-8") as fh:
        result = json.load(fh)
    out = os.path.join(V.RESULTS_DIR, "report.html")
    print(write_report(result, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
