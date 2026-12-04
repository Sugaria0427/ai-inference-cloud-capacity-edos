#!/usr/bin/env python3
"""Export PPTX to PDF via PowerPoint COM SaveAs(32) and render 150 DPI slide PNGs + verify metadata."""
import subprocess
import sys
import zipfile
from pathlib import Path
import fitz  # PyMuPDF

ROOT = Path(r"e:\[课件]\【大三上】\云计算技术\汇报")
PPTX = Path(sys.argv[1]) if len(sys.argv) > 1 else (ROOT / "云计算前沿汇报-AI推理云容量规划与EDoS防护.pptx")
QA_DIR = ROOT / "qa_render"
QA_DIR.mkdir(parents=True, exist_ok=True)
PDF_OUT = QA_DIR / "deck_preview.pdf"

with zipfile.ZipFile(PPTX, "r") as zf:
    core_xml = zf.read("docProps/core.xml").decode("utf-8", errors="replace")
    print("=== docProps/core.xml ===")
    print(core_xml)

if PDF_OUT.exists():
    PDF_OUT.unlink()
for old_png in QA_DIR.glob("slide-*.png"):
    old_png.unlink()

ps_script = f"""
$ErrorActionPreference = 'Stop'
$ppt = New-Object -ComObject PowerPoint.Application
$pres = $null
try {{
    $pres = $ppt.Presentations.Open('{PPTX}', $true, $false, $false)
    $pres.SaveAs('{PDF_OUT}', 32)
    $pres.Close()
}} finally {{
    if ($ppt.Presentations.Count -eq 0) {{
        $ppt.Quit()
    }}
    [System.Runtime.Interopservices.Marshal]::ReleaseComObject($ppt) | Out-Null
}}
"""
subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], check=True)
print(f"Exported PDF: {PDF_OUT} ({PDF_OUT.stat().st_size / 1024:.1f} KB)")

doc = fitz.open(str(PDF_OUT))
print(f"Rendering {len(doc)} pages to {QA_DIR} ...")
for i, page in enumerate(doc, start=1):
    pix = page.get_pixmap(dpi=150)
    out_png = QA_DIR / f"slide-{i:02d}.png"
    pix.save(str(out_png))
    print(f"  {out_png.name}: {pix.width}x{pix.height}")
doc.close()
