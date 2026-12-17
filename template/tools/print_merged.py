"""print_merged.py — 分半打印 + pymupdf 合并（规避 Chromium 长任务字体缓存退化）
流程：build part1/part2 HTML -> Chromium 系浏览器（Edge/Chrome）打印两份 -> 合并 -> 落 OUT_PDF
用法：python print_merged.py [--verify]
"""
import io, sys, os, shutil, subprocess
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import nch
import pymupdf

SPLIT = nch.SPLIT    # 1..SPLIT 为上半（分半打印规避 Chromium 长任务字体缓存退化）
PART1 = os.path.join(ROOT, "_part1.html")
PART2 = os.path.join(ROOT, "_part2.html")
P1 = os.path.join(ROOT, "_p1.pdf")
P2 = os.path.join(ROOT, "_p2.pdf")

def sh(args):
    r = subprocess.run(args, cwd=ROOT)
    if r.returncode != 0:
        sys.exit(r.returncode)

def main():
    import re
    bh = os.path.join(HERE, "build_html.py")
    ps = os.path.join(HERE, "print_pdf.ps1")
    browser = nch.find_browser()
    if not browser:
        print("!! 未找到 Edge/Chrome，无法打印（运行 tools/doctor.py 体检，或在 nch.py 设 BROWSER）")
        sys.exit(2)
    print("打印浏览器: %s" % browser)
    # PowerShell：Windows 用系统自带 powershell 5.1，Linux/macOS 用 pwsh（需自行安装）
    ps_exec = "powershell" if os.name == "nt" else "pwsh"
    if os.name != "nt" and not shutil.which(ps_exec):
        print("!! 未找到 %s（PowerShell Core）—— 非 Windows 平台打印需要它：https://aka.ms/pwsh-install" % ps_exec)
        sys.exit(2)
    # 后半段（>SPLIT 的章 + 附录）为空时退化单次打印（迷你书），避免打出空白半本
    later = []
    for f in nch.fragment_order():
        m = re.match(r"ch(\d+)_", f)
        if (m and int(m.group(1)) > SPLIT) or not m:
            later.append(f)
    if later:
        sh([sys.executable, bh, "--range=1:%d" % SPLIT, "--out=" + PART1])
        sh([sys.executable, bh, "--range=%d:99" % (SPLIT + 1), "--out=" + PART2])
        sh([ps_exec, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps,
            "-InFile", PART1, "-OutFile", P1, "-BrowserPath", browser])
        sh([ps_exec, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps,
            "-InFile", PART2, "-OutFile", P2, "-BrowserPath", browser])
        parts = (P1, P2)
    else:
        sh([sys.executable, bh, "--out=" + PART1])
        sh([ps_exec, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps,
            "-InFile", PART1, "-OutFile", P1, "-BrowserPath", browser])
        parts = (P1,)
    out = pymupdf.open()
    for p in parts:
        src = pymupdf.open(p)
        out.insert_pdf(src)
        src.close()
    out.set_metadata({"title": nch.META_TITLE})
    if os.path.exists(nch.OUT_PDF):
        os.remove(nch.OUT_PDF)
    out.save(nch.OUT_PDF, garbage=3, deflate=True)
    print("合并完成: %s（%d 页）" % (nch.OUT_PDF, len(out)))
    out.close()

if __name__ == "__main__":
    main()
