# diskpeek

A fast, colorful disk usage analyzer CLI tool. Scans directories and highlights the biggest space hogs so you can clean up your drives with confidence.

## Features

- Recursive directory scanning with depth control
- Color-coded output (red for large, yellow for medium, green for small)
- Sort by size (ascending or descending)
- Exclude patterns (e.g. `.git`, `node_modules`)
- Human-readable file sizes
- Top-N display mode
- JSON output for scripting

## Installation

```bash
pip install diskpeek
```

Or run directly:

```bash
git clone https://github.com/Jivscko/diskpeek.git
cd diskpeek
python diskpeek.py /path/to/scan
```

No external dependencies — uses only Python standard library.

## Usage

```bash
# Scan current directory, show top 20 entries
python diskpeek.py .

# Scan with depth limit
python diskpeek.py /home --depth 3

# Show only top 10, sorted by size descending
python diskpeek.py /var --top 10

# Exclude patterns
python diskpeek.py . --exclude ".git" "node_modules" "__pycache__"

# JSON output for piping
python diskpeek.py . --json | jq '.entries[:5]'

# Minimum size filter (only show items >= 10MB)
python diskpeek.py / --min-size 10M
```

## Example Output

```
  diskpeek — /home/user/projects
  
  Size       Path
  ───────────────────────────────────────
  2.3 GB     ./node_modules
  845 MB     ./venv/lib/python3.11
  210 MB     ./data/raw
   47 MB     ./src/assets
   12 MB     ./dist/bundle.js
    3 MB     ./README.md

  Total: 3.4 GB across 14,209 items
  Scanned in 1.2s
```

## License

MIT
