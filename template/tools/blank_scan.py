r"""blank_scan.py — 半空页扫描（扩展检查器）。

断言：非「下一页即章首页」的正文页，版心内容底部不得高于页高 ratio（默认 0.55）。
触发原因通常是大图/大表被 break-inside:avoid 整页推走；章末页属自然收尾不报。
统计底部时自动忽略页脚区（默认页高 92% 以下起始的块视为页眉页脚，--footer-cut 可调）。

用法：
  python tools\blank_scan.py                 # 扫 nch.OUT_PDF
  python tools\blank_scan.py --pdf x.pdf     # 扫任意 PDF（脱离工程使用）
  python tools\blank_scan.py --ratio 0.5 --strict

--strict：关闭「章末页豁免」，凡内容止于上半页一律报告。
退出码：0=无半空页；1=存在半空页（清单见输出）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pymupdf

CH_FONT_LO, CH_FONT_HI = 17.0, 20.0   # 章标题字号门控（与 toc_pages/final_check 一致）


def is_chapter_first(page):
    """该页是否章/附录首页：出现章标题字号门控内的『第…章/附录』行。"""
    for blk in page.get_text("dict").get("blocks", []):
        for line in blk.get("lines", []):
            t = "".join(s["text"] for s in line["spans"]).strip()
            sz = max((s["size"] for s in line["spans"]), default=0)
            if not (CH_FONT_LO <= sz <= CH_FONT_HI):
                continue
            if (t.startswith("第") and "章" in t[:14]) or t.startswith("附录"):
                return True
    return False


def page_bottom(page, footer_cut=0.92):
    """版心内容底部 y（文本块 + 图片 + 矢量绘图的并集最大 y1），无内容返回 0。
    起始位置低于 page_height*footer_cut 的块视为页脚，不计入。"""
    h = page.rect.height
    ys = []
    for blk in page.get_text("dict").get("blocks", []):
        if blk["bbox"][1] < h * footer_cut:
            ys.append(blk["bbox"][3])
    for img in page.get_images(full=True):
        try:
            for r in page.get_image_rects(img[0]):
                if r.y0 < h * footer_cut:
                    ys.append(r.y1)
        except Exception:
            pass
    try:
        for d in page.get_drawings():
            if d["rect"].y0 < h * footer_cut:
                ys.append(d["rect"].y1)
    except Exception:
        pass
    return max(ys) if ys else 0.0


def main():
    pdf = None
    ratio, strict, footer_cut = 0.55, False, 0.92
    for a in sys.argv[1:]:
        if a.startswith("--pdf="):
            pdf = a.split("=", 1)[1]
        elif a.startswith("--ratio="):
            ratio = float(a.split("=", 1)[1])
        elif a.startswith("--footer-cut="):
            footer_cut = float(a.split("=", 1)[1])
        elif a == "--strict":
            strict = True
    if not pdf:
        try:
            import nch
            pdf = nch.OUT_PDF
        except Exception:
            print("!! 未找到 nch.py（请在工程目录运行）或用 --pdf= 指定文件")
            sys.exit(2)
    if not os.path.isfile(pdf):
        print("!! PDF 不存在：%s（先跑 build_all 生成）" % pdf)
        sys.exit(2)

    doc = pymupdf.open(pdf)
    n = len(doc)
    first_ch = {0}   # 封面跳过
    for pno in range(n):
        if is_chapter_first(doc[pno]):
            first_ch.add(pno)

    bad = []
    for pno in range(1, n - 1):          # 跳过封面与末页
        if pno in first_ch:
            continue
        h = doc[pno].rect.height
        bottom = page_bottom(doc[pno], footer_cut)
        if bottom >= h * ratio:
            continue
        if not strict and (pno + 1) in first_ch:
            continue                     # 章末页自然收尾，豁免
        bad.append((pno + 1, bottom / h))

    doc.close()
    if bad:
        print("!! 半空页 %d 处（内容底部 < 版心 %.0f%%）—— 疑大图/大表被 break-inside:avoid 推走：" % (
            len(bad), ratio * 100))
        for pno, frac in bad:
            print("   第 %d 页：内容仅到版心 %.0f%%" % (pno, frac * 100))
        print("修法：给推走的元素减高/拆分，或对该处放行 break-inside。")
        sys.exit(1)
    print("blank_scan: PASS（无半空页）")
    sys.exit(0)


if __name__ == "__main__":
    main()
