r"""doctor.py — 构建环境体检：Python 依赖、Edge 打印链、CJK 字体。

用法：python tools\doctor.py
退出码：0=可以构建；1=致命缺失（Python 依赖）；2=Edge 缺失（仅 HTML/检查可用，打印不可用）。
"""
import os
import shutil
import sys

# Windows 常见 Edge 安装位置（print_pdf.ps1 实际拉起时也会再探测一次）
EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe"),
]


def find_edge():
    for p in EDGE_PATHS:
        if os.path.isfile(p):
            return p
    for name in ("msedge", "edge"):
        w = shutil.which(name)
        if w:
            return w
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

    edge = find_edge()
    if edge:
        print("ok  Edge: %s" % edge)
    else:
        print("!! 未找到 Microsoft Edge —— HTML 构建与各检查器可用，PDF 打印环节不可用")
        print("   安装后重试；PowerShell 需能运行 print_pdf.ps1（默认执行策略受限时：")
        print("   Set-ExecutionPolicy -Scope CurrentUser RemoteSigned）")

    # CJK 字体（打印链字体栈要求 CJK 打头；缺失会在数百页后触发整本回退宋体）
    if os.name == "nt":
        fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        has_cjk = os.path.isfile(os.path.join(fonts, "msyh.ttc")) or \
            os.path.isfile(os.path.join(fonts, "msyh.ttf"))
        print(("ok  " if has_cjk else "!! ") +
              ("微软雅黑（msyh）在位" if has_cjk else
               "未找到微软雅黑 msyh —— 长任务字体回退风险，请安装后再打印"))
    elif shutil.which("fc-list"):
        out = subprocess_cjk()
        print(("ok  " if out else "!! ") +
              ("CJK 字体 %d 个（非 Windows 平台打印环节需自行替换，见 README）" % out
               if out else "未找到 CJK 字体（fc-list :lang=zh）"))
    else:
        print("!! 无 fontconfig，跳过字体检查")

    if fatal:
        print("")
        for f in fatal:
            print("!! %s" % f)
        sys.exit(1)
    code = 0 if edge else 2
    print("")
    print("体检完成%s" % ("" if edge else "：可构建 HTML，缺 Edge 无法打印 PDF"))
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
