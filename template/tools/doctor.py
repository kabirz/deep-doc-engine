r"""doctor.py — 构建环境体检：Python 依赖、Chromium 系浏览器（Edge/Chrome）、CJK 字体。

用法：python tools/doctor.py
平台差异：Windows 查 msyh 字体；macOS 查 PingFang/Hiragino；Linux 走 fontconfig。
退出码：0=可以构建；1=致命缺失（Python 依赖）；2=无可用浏览器（仅 HTML/检查可用，打印不可用）。
"""
import os
import shutil
import sys

# Chromium 系浏览器候选（print_pdf.ps1 / nch.find_browser 按同序探测）
BROWSERS = [
    ("Edge", [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        os.path.expanduser("~/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
    ], ("msedge", "edge")),
    ("Chrome", [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    ], ("chrome", "google-chrome", "chromium", "chromium-browser")),
]


def find_browser():
    for label, paths, names in BROWSERS:
        for p in paths:
            if p and os.path.isfile(p):
                return label, p
        for n in names:
            w = shutil.which(n)
            if w:
                return label, w
    return None


def main():
    fatal = []

    v = sys.version_info
    if v >= (3, 8):
        print("ok  Python %d.%d.%d" % (v.major, v.minor, v.micro))
    else:
        fatal.append("Python 版本过低（需 >=3.8）")

    for mod, hint in (("pygments", "pip install pygments"),
                      ("pymupdf", "pip install pymupdf")):
        try:
            m = __import__(mod)
            print("ok  %s %s" % (mod, getattr(m, "__version__", "?")))
        except Exception as e:
            fatal.append("%s 不可用：%s（%s）" % (mod, e, hint))

    found = find_browser()
    if found:
        print("ok  浏览器（打印用）: %s —— %s" % (found[1], found[0]))
    else:
        print("!! 未找到 Edge/Chrome —— HTML 构建与各检查器可用，PDF 打印环节不可用")
        print("   二选一安装即可；PowerShell 需能运行 print_pdf.ps1（执行策略受限时：")
        print("   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned）")

    # CJK 字体（打印链字体栈要求 CJK 打头；缺失会在数百页后触发整本回退宋体）
    if os.name == "nt":
        fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        has_cjk = os.path.isfile(os.path.join(fonts, "msyh.ttc")) or \
            os.path.isfile(os.path.join(fonts, "msyh.ttf"))
        print(("ok  " if has_cjk else "!! ") +
              ("微软雅黑（msyh）在位" if has_cjk else
               "未找到微软雅黑 msyh —— 长任务字体回退风险，请安装后再打印"))
    elif sys.platform == "darwin":
        mac_fonts = ["/System/Library/Fonts/PingFang.ttc",
                     "/System/Library/Fonts/Hiragino Sans GB.ttc",
                     "/Library/Fonts/Arial Unicode.ttf"]
        hit = [f for f in mac_fonts if os.path.isfile(f)]
        print(("ok  " if hit else "!! ") +
              ("macOS CJK 字体在位: " + "、".join(os.path.basename(f) for f in hit)
               if hit else "未找到 macOS 自带 CJK 字体（PingFang/Hiragino）"))
    elif shutil.which("fc-list"):
        out = subprocess_cjk()
        print(("ok  " if out else "!! ") +
              ("CJK 字体 %d 个（Linux 打印链需 pwsh + chromium 系浏览器，见 README）" % out
               if out else "未找到 CJK 字体（fc-list :lang=zh）"))
    else:
        print("!! 无 fontconfig，跳过字体检查")

    if fatal:
        print("")
        for f in fatal:
            print("!! %s" % f)
        sys.exit(1)
    code = 0 if found else 2
    print("")
    print("体检完成%s" % ("" if found else "：可构建 HTML，无 Edge/Chrome 无法打印 PDF"))
    sys.exit(code)


def subprocess_cjk():
    try:
        import subprocess
        out = subprocess.run(["fc-list", ":lang=zh", "family"],
                             capture_output=True, text=True, timeout=15).stdout
        return len({x.strip() for x in out.splitlines() if x.strip()})
    except Exception:
        return 0


if __name__ == "__main__":
    main()
