# Markdown → PDF

A self-contained, browser-based **Markdown to PDF converter**. Runs entirely inside Docker — no Python or system dependencies required on the host.

## Features

- 📝 **Paste markdown** directly with a live side-by-side preview
- 📂 **Drag-and-drop file upload** for one or many `.md` files
- 📦 **Batch convert** multiple files into a downloadable ZIP
- 🎨 PDFs styled via `styles/default.css` (hot-reload on the host — edit and refresh)
- 💾 Generated PDFs also land in `./output/` on the host

## Stack

- **UI**: [Streamlit](https://streamlit.io)
- **Conversion**: [Python-Markdown](https://python-markdown.github.io/) → HTML → [WeasyPrint](https://weasyprint.org/) → PDF
- **Runtime**: Docker Compose

## Quick start

```bash
docker compose up --build
```

Then open <http://localhost:8501> in your browser.

To stop:

```bash
docker compose down
```

## Project layout

```
md_to_pdf/
├── app.py              # Streamlit UI
├── converter.py        # md → html → pdf
├── styles/
│   └── default.css     # Edit me to change PDF look
├── output/             # Generated PDFs land here on the host
├── requirements.txt
├── Dockerfile
└── docker-compose.yml
```

## Customising PDF styling

The `styles/` directory is bind-mounted into the container as read-only, so any edit to `styles/default.css` is picked up on the next conversion — no rebuild required.

## Troubleshooting

**Port 8501 already in use**
Either stop the conflicting process, or change the host port in `docker-compose.yml`:

```yaml
ports:
  - "8600:8501"   # then open http://localhost:8600
```

**Build is slow on first run**
Native dependencies for WeasyPrint (Pango, Cairo, HarfBuzz) are installed during the build. Subsequent builds are cached.

**Output folder is empty after restart**
Make sure you ran `docker compose up` from this directory — the bind mount uses a relative path (`./output`).
