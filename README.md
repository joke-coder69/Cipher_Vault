# CipherVault Web

CipherVault now runs as a Flask website.

## Features

- Text encryption and decryption in browser
- Image encryption (downloads zip with `.png` + `.meta`)
- Image decryption (upload encrypted `.png` + matching `.meta`)
- Health endpoint at `/health`

## Project Entry Points

- Web app: `app.py`
- Previous desktop UI: `desktop_app.py`

## Run Locally

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Deploy as Website (Render)

This repo includes:

- `Procfile` with `web: gunicorn app:app`
- `render.yaml` for one-click Render setup

### Steps

1. Push your latest code to GitHub.
2. Go to Render -> `New` -> `Blueprint`.
3. Connect your GitHub repo and select this repository.
4. Render reads `render.yaml` and creates the web service.
5. Deploy and open the generated URL.

## Deploy as Website (Any platform with start command)

Use:

- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app`

## Notes

- Uploaded files are processed in temporary folders.
- Max upload size defaults to `20 MB` and can be changed with env var `MAX_UPLOAD_MB`.
- Set `FLASK_SECRET_KEY` in production.
