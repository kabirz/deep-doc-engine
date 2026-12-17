r"""colon_check.py — 页尾悬空冒号检查（扩展检查器）。

断言：正文页最后一行文字不得以「：/:」结尾。
「如下表所示：」这类引导句与图表被分页拆开时，页尾就会悬空冒号。
代码块内以冒号结尾的行属合法（作者按输出清单自行判断）。

用法：
  python tools\colon_check.py
  python tools\colon_check.py --pdf x.pdf --skip=1
退出码：0=无悬空冒号；1=存在（清单见输出）。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pymupdf

ENDINGS = ("：", ":")


def main():
    pdf, skip = None, 1
    for a in sys.argv[1:]:
        if a.startswith("--pdf="):
            pdf = a.split("=", 1)[1]
        elif a.startswith("--skip="):
            skip = int(a.split("=", 1)[1])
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
    bad = []
    for pno in range(skip, n - 1):       # 封面与末页跳过
        lines = []
        for blk in doc[pno].get_text("dict").get("blocks", []):
            for line in blk.get("lines", []):
                t = "".join(s["text"] for s in line["spans"]).strip()
                if t:
                    lines.append((line["bbox"][1], t))
        if not lines:
            continue
        lines.sort()
        last = lines[-1][1]
        if last.endswith(ENDINGS):
            bad.append((pno + 1, last[:40]))
    doc.close()

    if bad:
        print("!! 页尾悬空冒号 %d 处 —— 引导句与图表被分页拆开：" % len(bad))
        for pno, t in bad:
            print("   第 %d 页 末行：「%s…」" % (pno, t))
        print("修法：给引导句后的元素加 break-inside:avoid，或微调上文篇幅。")
        sys.exit(1)
    print("colon_check: PASS（无页尾悬空冒号）")
    sys.exit(0)


if __name__ == "__main__":
    main()
