# ScholarFlow — AI Research Paper Summarizer

ScholarFlow is a local Streamlit app for turning research-paper PDFs into
readable summaries with the compact `t5-small` model. It includes local account
registration/sign-in, a personal summary library, and a bundled demo paper.

## Features

- Upload a PDF or try `assets/sample_research_paper.pdf`.
- Extract selectable PDF text and see page/word counts before summarizing.
- Summarize the full document in token-sized sections with
  `t5-small` (about 242 MB of model weights).
- Download summaries as plain-text files and revisit them in **My library**.
- Create local accounts; passwords are salted and hashed before storage.
- PDF contents are not saved. Account records and generated summaries are stored
  in `data/research_summarizer.db` on this computer.

## Requirements

- Python 3.10 or later
- Internet access the first time the AI model is downloaded
- Several gigabytes of free disk space for PyTorch and the model

## Windows setup

Open PowerShell in this project folder and run:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, use the interpreter directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m streamlit run app.py
```

## Start the app

In VS Code, choose **Terminal > Run Task > Run ScholarFlow (Streamlit)**. This
uses the project virtual environment and serves the app at
`http://127.0.0.1:8765`. The Live Server extension serves static files and
does not run this Python app. With the Streamlit task running, opening
`index.html` through Live Server redirects to the app.

Alternatively, run:

```powershell
streamlit run app.py
```

The app opens in your browser. Create an account on the welcome screen to begin.
The first summary request downloads and initializes the model. Download time
depends on your internet connection.

## Run tests

```powershell
python -m unittest discover -s tests -v
```

## Notes

- Only PDFs with selectable text are supported; scanned/image-only papers need
  OCR, which is not included.
- AI-generated summaries can omit or misstate details. Check the original paper
  before relying on a summary.
- This is a local personal/classroom project, not a production authentication
  service. Do not expose it directly to the public internet.
