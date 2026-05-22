# CUH R&D Bot

CUH R&D Bot is a Streamlit-based research navigation assistant for Cambridge University Hospitals Research and Development. It adapts the JRO-style SOP assistant pattern for CUH R&D workflows, with a curated source pack based on the Cambridge BRC "For our researchers" resource tree.

The application is designed to help researchers quickly identify relevant CUH R&D guidance, linked resources, contacts, and next steps. It is a navigation aid only: it does not approve studies, replace sponsor or governance decisions, or provide study-specific regulatory advice.

## Key Features

- Source-grounded answers from `data/cuh_rd_sources.json`.
- Built-in CUH/Cambridge BRC research resource map covering setup, governance, HR and research passports, PPIE, funding, training, GCP, EDGE, Epic, publishing, acknowledgements, open access, impact, and contacts.
- Optional upload of plain-text SOP extracts in the sidebar.
- Optional Gemini or OpenAI-compatible LLM synthesis using retrieved CUH source snippets.
- Professional tone prompt and answer-length control.
- ElevenLabs read-aloud mode for the latest assistant answer.
- Retrieval confidence, source coverage, and expandable source cards with linked resources.
- No API key is required for local retrieval mode.

## Project Structure

```text
.
├── app.py                    # Streamlit user interface
├── cuh_rd_bot.py             # Local retrieval and answer helpers
├── elevenlabs_client.py      # ElevenLabs text-to-speech REST client
├── llm_clients.py            # Gemini and OpenAI-compatible LLM clients
├── data/
│   └── cuh_rd_sources.json   # Curated source pack and resource links
├── assets/                   # App logo, icon, and hero images
├── tests/
│   └── test_cuh_rd_bot.py    # Retrieval, prompt, and narration tests
├── requirements.txt          # Python dependencies
└── .streamlit/
    └── config.toml           # Streamlit theme and server settings
```

## Run Locally

```bash
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

Then open the local URL Streamlit prints, usually:

```text
http://localhost:8501
```

## Usage

1. Ask a CUH R&D question in the chat input.
2. Review the answer and expandable source cards.
3. Use the sidebar to adjust answer length and tone.
4. Optionally paste a Gemini or OpenAI-compatible API key to generate more polished answers from the retrieved source snippets.
5. Optionally paste an ElevenLabs API key and press `Read with ElevenLabs` to hear the latest answer.

## Optional LLM Mode

The app works without an LLM API key. If a key is provided, the retrieved source snippets and user question are sent to the selected provider for synthesis.

Supported modes:

- `Local retrieval only`: no external LLM call.
- `Gemini`: uses the Google Gemini `generateContent` REST endpoint.
- `OpenAI-compatible`: uses a chat completions endpoint and model name supplied in the sidebar.

The professional tone prompt is included before LLM answer generation. Keep it aligned with NHS R&D communication standards: clear, careful, helpful, and explicit about when study-specific confirmation is needed.

## ElevenLabs Read-Aloud Mode

Add an ElevenLabs API key, voice ID, model ID, and voice settings in the sidebar. After an answer is generated, press `Read with ElevenLabs` to send the latest assistant answer to ElevenLabs and play the returned audio in the app.

Only the latest generated answer is sent when the button is pressed. The app displays the narration text so users can inspect what will be read aloud.

## Updating the Source Pack

Edit `data/cuh_rd_sources.json` and add one object per guidance page, SOP section, or policy extract:

```json
{
  "title": "Document title",
  "section": "Section name",
  "url": "https://example.org/source",
  "tags": ["approval", "setup"],
  "text": "Plain-language source text used by the bot.",
  "links": [
    {
      "label": "Resource label",
      "url": "https://example.org/resource"
    }
  ]
}
```

Keep chunks short and focused. One SOP section per record usually retrieves better than one large record per SOP.

## Validation

Run the test suite:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS='-p no:cacheprovider' python3 -m pytest -q
```

Current coverage checks:

- Token normalization for CUH R&D queries.
- Source retrieval ranking.
- Fallback answer behavior.
- Resource-link loading.
- LLM prompt grounding.
- Narration text cleanup before ElevenLabs synthesis.

## Deployment

This project can be deployed on Streamlit Community Cloud:

1. Push this repository to GitHub.
2. Create a new Streamlit app from the repository.
3. Set the main file path to `app.py`.
4. Add access controls if API keys will be pasted into a shared deployment.

## Privacy and Safety Notes

- Local retrieval mode does not send user questions to an external LLM.
- Gemini/OpenAI-compatible mode sends the question and retrieved source snippets to the selected provider.
- ElevenLabs mode sends only the latest answer text when the read-aloud button is pressed.
- Do not paste production API keys into an uncontrolled shared deployment.
- The assistant is a navigation tool and should not be treated as formal governance, sponsor, legal, regulatory, or clinical advice.

## Primary Source Areas

The built-in source pack is based on Cambridge BRC researcher resources, including:

- Setting up a research project
- Governance and approvals
- HR and research passports
- Funding and finance
- PPIE in research
- Training and development opportunities
- Good Clinical Practice
- EDGE and Epic research systems
- Acknowledging NIHR Cambridge BRC support
- Publishing, open access, dissemination, and impact

## Contact

For study-specific guidance, contact CUH R&D:

- Email: CUH.research@nhs.net
- Phone: 01223 348490
