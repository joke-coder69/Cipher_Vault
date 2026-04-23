# CipherVault

CipherVault is a desktop encryption application built with `customtkinter`.

## Why deployment failed

This repository is a desktop GUI app, not a web app.

- Web hosts (Vercel, Netlify, Render web services) expect a web server or static website.
- `app.py` launches a desktop window with Tkinter and cannot run in a browser.
- The repo also needed deployment/build metadata (`requirements.txt` and CI workflow), which are now included.

## Run locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

## Recommended deployment for this project (Desktop Release)

Use GitHub Releases to publish a downloadable Windows `.exe`.

### What is configured

- Workflow file: `.github/workflows/build-windows-exe.yml`
- Trigger: when you publish a GitHub Release (tag like `v1.0.0`)
- Output: `CipherVault-windows.zip` attached to the release

### How to publish

1. Push this repository to GitHub.
2. Open GitHub -> `Releases` -> `Draft a new release`.
3. Create a tag (example: `v1.0.0`) and publish.
4. Wait for the Action run to finish.
5. Download `CipherVault-windows.zip` from the release assets.
6. Share that zip; users run `CipherVault.exe` inside it.

## Optional: If you want browser/cloud deployment

To deploy on a public URL, the UI must be rewritten to a web framework like:

- `Streamlit` (fastest conversion)
- `Flask` or `FastAPI` with HTML frontend

The encryption engine modules can be reused as-is; only the UI layer changes.
