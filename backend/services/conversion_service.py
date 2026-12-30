"""Bounded PDF/A-2 conversion using Ghostscript; output still requires assessment."""
import shutil, subprocess, tempfile
from pathlib import Path
from backend.exceptions import guard

def pdfa(content):
    gs=shutil.which('gs')
    guard(gs and content.startswith(b'%PDF-'),'PDF input and Ghostscript required; use manual upload for other formats')
    profiles=list(Path('/usr/share/color/icc').rglob('srgb.icc'))
    templates=list(Path('/usr/share/ghostscript').glob('*/lib/PDFA_def.ps'))
    guard(profiles and templates,'PDF/A conversion resources unavailable')
    with tempfile.TemporaryDirectory() as directory:
        p=Path(directory); src=p/'source.pdf'; out=p/'output.pdf'; prefix=p/'prefix.ps'; src.write_bytes(content)
        prefix.write_text(templates[0].read_text().replace('(srgb.icc)', '('+str(profiles[0])+')'))
        try:
            subprocess.run([gs,'-dSAFER','-dBATCH','-dNOPAUSE','-dPDFA=2','-dPDFACompatibilityPolicy=2','-sDEVICE=pdfwrite','-sColorConversionStrategy=RGB','--permit-file-read='+str(profiles[0]),'-sOutputFile='+str(out),str(prefix),str(src)],check=True,timeout=45,capture_output=True)
        except (subprocess.SubprocessError,OSError): guard(False,'PDF/A conversion failed; use manual upload')
        guard(out.exists() and 0<out.stat().st_size<=10*1024*1024,'Invalid conversion output')
        return out.read_bytes()
