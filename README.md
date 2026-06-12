# UX Research Knowledge Assistant

A local desktop application for building PDF knowledge bases, performing semantic search, and asking questions with a local LLM. Built with **PyQt6**, **SQLite + sqlite-vec**, **Sentence Transformers**, and **Ollama**.

Everything runs on your machine — no cloud API required after setup.

## Features

- Create and delete knowledge bases
- Upload PDF documents with drag-and-drop
- Automatic text extraction, chunking (~500 words), and embedding
- Semantic search over document chunks using sqlite-vec
- Chat interface powered by Ollama (`phi3:mini`)

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- Enough disk space for the embedding model (~130 MB) and Ollama model (~2.5 GB)

## Setup

### 1. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 2. Install Python dependencies

```bash
pip install -r requirements.txt
```

The `sqlite-vec` PyPI package bundles the vector extension — no manual DLL/SO download is required when using the pip package.

### 3. Install and start Ollama

1. Download Ollama from https://ollama.com
2. Pull the model:

```bash
ollama pull phi3:mini
```

Alternative tag:

```bash
ollama pull phi3:3.8b-mini-4k-instruct
```

3. Ensure Ollama is running (it usually starts automatically after install)

### 4. Run the application

```bash
python main.py
```

## Project Structure

```
project/
├── main.py                  # Entry point
├── database.py              # SQLite + sqlite-vec
├── models.py                # Data classes
├── controller.py            # Business logic
├── workers.py               # Background QThread workers
├── views/
│   ├── main_window.py
│   ├── dashboard_widget.py
│   ├── create_kb_widget.py
│   ├── manage_kb_widget.py
│   └── chat_widget.py
├── pdf_processor.py
├── embedding.py
├── ollama_client.py
└── utils.py
```

## Data Storage

- Database: `./data/app.db`
- Uploaded PDFs: `./data/uploads/<kb_id>/`

## Usage

1. **Dashboard** — view all knowledge bases
2. **Create New** — add a name and optional description
3. **Manage Files** — upload PDFs, view documents, delete files
4. **Ask Questions** — chat with your documents using retrieved context + Ollama

## Troubleshooting

### Ollama not connected

- Start Ollama from the system tray or run `ollama serve`
- Verify with: `curl http://localhost:11434/api/tags`
- Pull the model: `ollama pull phi3:mini`

### sqlite-vec / extension errors on macOS

The system Python on macOS may not support SQLite extensions. Use Homebrew Python:

```bash
brew install python
/opt/homebrew/bin/python3 -m venv .venv
```

### First PDF upload is slow

The embedding model (`BAAI/bge-small-en-v1.5`) downloads on first use. Subsequent uploads are faster.

## Manual sqlite-vec extension (optional)

If you prefer loading a compiled extension manually instead of the pip package, see:

https://github.com/asg017/sqlite-vec

Place the compiled library next to your executable and load it with:

```python
conn.load_extension("vec0")
```

This project uses the official `sqlite-vec` pip package by default.

## License

MIT
