from __future__ import annotations

import io
import zipfile
from pathlib import Path

import markdown
from weasyprint import CSS, HTML

DEFAULT_CSS = Path(__file__).parent / "styles" / "default.css"

MD_EXTENSIONS = [
    "extra",
    "tables",
    "fenced_code",
    "sane_lists",
    "toc",
    "codehilite",
    "pymdownx.tasklist",
    "pymdownx.tilde",
    "pymdownx.superfences",
]

MD_EXTENSION_CONFIGS = {
    "codehilite": {"guess_lang": False, "css_class": "codehilite"},
    "pymdownx.tasklist": {"custom_checkbox": False},
}


def _wrap_html(body_html: str, title: str) -> str:
    safe_title = (title or "Document").replace("<", "&lt;").replace(">", "&gt;")
    return (
        "<!DOCTYPE html><html><head>"
        f"<meta charset=\"utf-8\"><title>{safe_title}</title>"
        "</head><body>"
        f"{body_html}"
        "</body></html>"
    )


def md_to_html(md_text: str) -> str:
    return markdown.markdown(
        md_text or "",
        extensions=MD_EXTENSIONS,
        extension_configs=MD_EXTENSION_CONFIGS,
        output_format="html5",
    )


def md_to_pdf(
    md_text: str,
    title: str = "Document",
    css_path: str | Path = DEFAULT_CSS,
) -> bytes:
    body_html = md_to_html(md_text)
    full_html = _wrap_html(body_html, title)
    stylesheets = []
    css_file = Path(css_path)
    if css_file.is_file():
        stylesheets.append(CSS(filename=str(css_file)))
    return HTML(string=full_html).write_pdf(stylesheets=stylesheets)


def batch_to_zip(
    files: list[tuple[str, str]],
    css_path: str | Path = DEFAULT_CSS,
) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for filename, md_text in files:
            stem = Path(filename).stem or "document"
            pdf_bytes = md_to_pdf(md_text, title=stem, css_path=css_path)
            zf.writestr(f"{stem}.pdf", pdf_bytes)
    return buf.getvalue()
