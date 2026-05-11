from __future__ import annotations

import re
import traceback
from datetime import datetime
from pathlib import Path

import streamlit as st

from converter import batch_to_zip, md_to_pdf

OUTPUT_DIR = Path("/app/output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_MD = """# Welcome to Markdown → PDF

Type or paste your markdown on the left. The **live preview** appears on the right.
When you're happy, click **Convert to PDF** in the sidebar.

## Features

- Live preview as you type
- Drag-and-drop file upload (`.md`, `.markdown`, `.txt`)
- Batch convert multiple files into a single ZIP
- Tables, fenced code, task lists, footnotes

## Code

```python
def greet(name: str) -> str:
    return f"Hello, {name}!"

print(greet("world"))
```

## Table

| Feature        | Supported |
|----------------|:---------:|
| Headings       | ✅        |
| Tables         | ✅        |
| Code blocks    | ✅        |
| Task lists     | ✅        |

## Task list

- [x] Set up project
- [x] Build UI
- [ ] Ship it

> Edit `styles/default.css` to customise the look of generated PDFs.
"""


def _safe_filename(name: str) -> str:
    stem = Path(name).stem or "document"
    return re.sub(r"[^A-Za-z0-9._-]+", "_", stem).strip("._-") or "document"


def _save_to_output(filename: str, data: bytes) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe = _safe_filename(filename)
    path = OUTPUT_DIR / f"{timestamp}_{safe}.pdf"
    path.write_bytes(data)
    return path


st.set_page_config(
    page_title="Markdown → PDF",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container { padding-top: 1.5rem; }
      .preview-pane {
          background: #ffffff;
          border: 1px solid #e3e6ea;
          border-radius: 8px;
          padding: 1rem 1.25rem;
          height: 560px;
          overflow-y: auto;
      }
      .pane-label {
          font-size: 0.85rem;
          color: #6b7280;
          margin-bottom: 0.35rem;
          font-weight: 500;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.title("📄 Markdown → PDF")
    st.caption("Convert markdown to beautifully styled PDFs.")

    mode = st.radio(
        "Input mode",
        ["Paste markdown", "Upload file(s)"],
        index=0,
        help="Paste markdown directly, or upload one/many .md files.",
    )

    uploaded = None
    if mode == "Upload file(s)":
        uploaded = st.file_uploader(
            "Drop .md files here",
            type=["md", "markdown", "txt"],
            accept_multiple_files=True,
        )

    st.divider()
    doc_title = st.text_input(
        "Document title",
        value="Document",
        help="Used as the PDF document title (paste mode only).",
    )
    convert_clicked = st.button("✨ Convert to PDF", type="primary", use_container_width=True)

    st.divider()
    st.caption(
        f"Generated PDFs are also saved to `./output/` on the host.\n\n"
        f"Edit `styles/default.css` to customise the look."
    )


# Main area --------------------------------------------------------------

if mode == "Paste markdown":
    if "md_text" not in st.session_state:
        st.session_state.md_text = SAMPLE_MD

    col_l, col_r = st.columns(2, gap="medium")
    with col_l:
        st.markdown('<div class="pane-label">📝 Markdown source</div>', unsafe_allow_html=True)
        st.text_area(
            "Markdown source",
            key="md_text",
            height=560,
            label_visibility="collapsed",
        )
    with col_r:
        st.markdown('<div class="pane-label">👁️ Live preview</div>', unsafe_allow_html=True)
        with st.container(border=True, height=560):
            st.markdown(st.session_state.md_text or "_Nothing to preview yet._")

    if convert_clicked:
        text = st.session_state.md_text or ""
        if not text.strip():
            st.warning("Nothing to convert — the markdown box is empty.")
        else:
            try:
                with st.spinner("Rendering PDF…"):
                    pdf_bytes = md_to_pdf(text, title=doc_title)
                saved_path = _save_to_output(doc_title, pdf_bytes)
                st.success(f"PDF generated · saved to `{saved_path.name}`")
                st.download_button(
                    "⬇️ Download PDF",
                    data=pdf_bytes,
                    file_name=f"{_safe_filename(doc_title)}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(f"Conversion failed: {exc}")
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())

else:  # Upload mode
    st.markdown("### Upload markdown file(s)")
    if not uploaded:
        st.info("Drop one or more `.md` / `.markdown` / `.txt` files in the sidebar to get started.")
    else:
        st.write(f"**{len(uploaded)} file(s) ready:**")
        previews = []
        for f in uploaded:
            try:
                content = f.getvalue().decode("utf-8")
            except UnicodeDecodeError:
                content = f.getvalue().decode("utf-8", errors="replace")
            previews.append((f.name, content))
            with st.expander(f"📄 {f.name} ({len(content):,} chars)"):
                col_l, col_r = st.columns(2, gap="medium")
                with col_l:
                    st.markdown('<div class="pane-label">Source</div>', unsafe_allow_html=True)
                    st.code(content[:4000] + ("\n…(truncated)" if len(content) > 4000 else ""), language="markdown")
                with col_r:
                    st.markdown('<div class="pane-label">Preview</div>', unsafe_allow_html=True)
                    st.markdown(content)

        if convert_clicked:
            try:
                if len(previews) == 1:
                    name, text = previews[0]
                    with st.spinner(f"Rendering {name}…"):
                        pdf_bytes = md_to_pdf(text, title=Path(name).stem)
                    saved_path = _save_to_output(name, pdf_bytes)
                    st.success(f"PDF generated · saved to `{saved_path.name}`")
                    st.download_button(
                        "⬇️ Download PDF",
                        data=pdf_bytes,
                        file_name=f"{_safe_filename(name)}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )
                else:
                    with st.spinner(f"Rendering {len(previews)} files…"):
                        zip_bytes = batch_to_zip(previews)
                        per_file_pdfs: list[tuple[str, bytes]] = []
                        for name, text in previews:
                            pdf_bytes = md_to_pdf(text, title=Path(name).stem)
                            _save_to_output(name, pdf_bytes)
                            per_file_pdfs.append((name, pdf_bytes))

                    st.success(f"Converted {len(previews)} files. PDFs also saved to `./output/`.")
                    st.download_button(
                        "⬇️ Download all (ZIP)",
                        data=zip_bytes,
                        file_name=f"markdown-pdfs-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip",
                        mime="application/zip",
                        use_container_width=True,
                    )
                    with st.expander("Download files individually"):
                        for name, pdf in per_file_pdfs:
                            st.download_button(
                                f"⬇️ {Path(name).stem}.pdf",
                                data=pdf,
                                file_name=f"{_safe_filename(name)}.pdf",
                                mime="application/pdf",
                                key=f"dl-{name}",
                            )
            except Exception as exc:
                st.error(f"Conversion failed: {exc}")
                with st.expander("Show error details"):
                    st.code(traceback.format_exc())
