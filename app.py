from __future__ import annotations

from pathlib import Path

import streamlit as st

from cuh_rd_bot import (
    build_answer,
    load_source_documents,
    make_uploaded_document,
    search_documents,
)
from elevenlabs_client import (
    ELEVENLABS_LOGO_WHITE,
    ElevenLabsSettings,
    prepare_narration_text,
    synthesize_speech,
)
from llm_clients import LLMSettings, generate_llm_answer


ROOT = Path(__file__).parent
ASSET_PATH = ROOT / "assets"
APP_LOGO = ASSET_PATH / "cuh-rd-logo.png"
APP_ICON = ASSET_PATH / "favicon.png"
HERO_IMAGE = ASSET_PATH / "cuh-rd-hero.png"
SOURCE_PATH = ROOT / "data" / "cuh_rd_sources.json"
DEFAULT_STYLE_PROMPT = (
    "Use a professional, warm, helpful personality. Sound like a calm NHS R&D "
    "navigator: clear, practical, respectful, and specific about when the user "
    "should contact CUH R&D for study-specific confirmation."
)


st.set_page_config(
    page_title="CUH R&D Bot",
    page_icon=str(APP_ICON),
    layout="centered",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def cached_sources():
    return load_source_documents(SOURCE_PATH)


def read_uploaded_text(files):
    documents = []
    for uploaded in files:
        raw = uploaded.read()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            text = raw.decode("latin-1", errors="ignore")
        if text.strip():
            documents.append(make_uploaded_document(uploaded.name, text))
    return documents


def render_source_card(result):
    document = result.document
    with st.expander(f"{document.section}  |  score {result.score:.1f}", expanded=False):
        st.write(document.text)
        if document.links:
            st.markdown("**Resource links**")
            for link in document.links:
                st.markdown(f"- [{link.label}]({link.url})")
        if document.url:
            st.caption(document.url)


def make_llm_settings(provider, api_key, model, endpoint, style_prompt, answer_length):
    if provider == "Local retrieval only" or not api_key.strip():
        return None
    return LLMSettings(
        provider=provider,
        api_key=api_key.strip(),
        model=model.strip(),
        endpoint=endpoint.strip(),
        style_prompt=style_prompt.strip(),
        answer_length=answer_length,
    )


def make_elevenlabs_settings(
    api_key,
    voice_id,
    model_id,
    output_format,
    stability,
    similarity_boost,
    style,
    use_speaker_boost,
):
    if not api_key.strip():
        return None
    return ElevenLabsSettings(
        api_key=api_key.strip(),
        voice_id=voice_id.strip(),
        model_id=model_id.strip(),
        output_format=output_format,
        stability=stability,
        similarity_boost=similarity_boost,
        style=style,
        use_speaker_boost=use_speaker_boost,
    )


def confidence_label(results):
    if not results:
        return "No source match"
    score = results[0].score
    if score >= 7:
        return "High"
    if score >= 4:
        return "Moderate"
    return "Exploratory"


with st.sidebar:
    st.image(str(APP_LOGO), width=88)
    st.title("CUH R&D Bot")
    st.caption("A Cambridge University Hospitals R&D SOP navigation assistant.")

    st.divider()
    st.markdown("**Answer style**")
    answer_length = st.select_slider(
        "Answer length",
        options=["Brief", "Standard", "Detailed"],
        value="Standard",
        help="Controls how much source-grounded detail the assistant includes.",
    )
    style_prompt = st.text_area(
        "Professional tone prompt",
        value=DEFAULT_STYLE_PROMPT,
        height=120,
        help="Used as the tone instruction before LLM answer generation.",
    )

    st.divider()
    st.markdown("**Optional LLM answer upgrade**")
    llm_provider = st.selectbox(
        "Answer mode",
        ["Local retrieval only", "Gemini", "OpenAI-compatible"],
        help="Use local retrieval by default, or paste an API key to let an LLM synthesize from the retrieved source pack.",
    )
    llm_api_key = ""
    llm_model = ""
    llm_endpoint = ""
    if llm_provider != "Local retrieval only":
        llm_api_key = st.text_input(
            "API key",
            type="password",
            help="Stored only in this Streamlit session and sent to the selected provider when you ask a question.",
        )
        if llm_provider == "Gemini":
            llm_model = st.text_input("Model", value="gemini-2.5-flash-lite")
        else:
            llm_endpoint = st.text_input(
                "Chat completions endpoint",
                value="https://api.openai.com/v1/chat/completions",
            )
            llm_model = st.text_input("Model", value="")
        st.caption("When enabled, your question and retrieved CUH source snippets are sent to the selected LLM provider.")

    st.divider()
    st.markdown("**Read aloud with ElevenLabs**")
    st.image(ELEVENLABS_LOGO_WHITE, width=150)
    elevenlabs_api_key = st.text_input(
        "ElevenLabs API key",
        type="password",
        help="Used only when you press the read-aloud button.",
    )
    elevenlabs_voice_id = st.text_input("Voice ID", value="JBFqnCBsd6RMkjVDRZzb")
    elevenlabs_model_id = st.text_input("TTS model", value="eleven_multilingual_v2")
    elevenlabs_output_format = st.selectbox(
        "Audio format",
        ["mp3_44100_128", "mp3_22050_32", "mp3_44100_64"],
        index=0,
    )
    elevenlabs_stability = st.slider("Voice stability", 0.0, 1.0, 0.45, 0.05)
    elevenlabs_similarity = st.slider("Similarity boost", 0.0, 1.0, 0.75, 0.05)
    elevenlabs_style = st.slider("Expressiveness", 0.0, 1.0, 0.2, 0.05)
    elevenlabs_speaker_boost = st.checkbox("Speaker boost", value=True)
    st.caption("Press the read-aloud button after an answer is generated to send that answer to ElevenLabs.")

    st.divider()
    uploaded_files = st.file_uploader(
        "Add example SOP text files",
        type=["txt", "md"],
        accept_multiple_files=True,
        help="Optional: add local SOP extracts while the permanent document set is being prepared.",
    )

    st.divider()
    st.markdown("**Built-in source pack**")
    st.write("Cambridge BRC For our researchers resource tree")
    st.write("Setup, governance, funding, PPIE, HR, training, GCP, EDGE, publishing, impact, and linked resources")

    st.divider()
    st.markdown("**Contact**")
    st.write("CUH.research@nhs.net")
    st.write("01223 348490")


base_documents = cached_sources()
uploaded_documents = read_uploaded_text(uploaded_files or [])
documents = base_documents + uploaded_documents
llm_settings = make_llm_settings(
    llm_provider,
    llm_api_key,
    llm_model,
    llm_endpoint,
    style_prompt,
    answer_length,
)
elevenlabs_settings = make_elevenlabs_settings(
    elevenlabs_api_key,
    elevenlabs_voice_id,
    elevenlabs_model_id,
    elevenlabs_output_format,
    elevenlabs_stability,
    elevenlabs_similarity,
    elevenlabs_style,
    elevenlabs_speaker_boost,
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #f7fbfb 0%, #ffffff 28%);
    }
    [data-testid="stSidebar"] {
        background: #083b3f;
        color: #ffffff;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] a {
        color: #ffffff;
    }
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] button * {
        color: #0f2f33 !important;
    }
    .cuh-hero {
        border-bottom: 1px solid #d8e4e4;
        margin-bottom: 1.25rem;
        padding-bottom: 1rem;
    }
    .cuh-hero-logo {
        margin-top: 0.2rem;
    }
    .cuh-kicker {
        color: #007c89;
        font-size: 0.82rem;
        font-weight: 700;
        letter-spacing: 0;
        text-transform: uppercase;
    }
    .cuh-title {
        color: #0f2f33;
        font-size: 2.4rem;
        font-weight: 760;
        line-height: 1.08;
        margin: 0.3rem 0 0.55rem;
    }
    .cuh-subtitle {
        color: #40595d;
        font-size: 1.04rem;
        line-height: 1.55;
        max-width: 42rem;
    }
    .stChatMessage {
        border-radius: 8px;
    }
    div[data-testid="stMetric"] {
        background: #eef7f4;
        border: 1px solid #d7e8e4;
        border-radius: 8px;
        padding: 0.75rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.image(str(HERO_IMAGE), width="stretch")

hero_logo, hero_text = st.columns([0.18, 0.82], vertical_alignment="center")
with hero_logo:
    st.image(str(APP_LOGO), width=104)
with hero_text:
    st.markdown(
        """
        <div class="cuh-hero">
        <div class="cuh-kicker">Cambridge University Hospitals R&D</div>
        <div class="cuh-title">CUH R&D Bot</div>
        <div class="cuh-subtitle">
            Ask questions about setting up and navigating research at CUH. Answers are grounded in
            the local source pack and any SOP extracts you add in the sidebar.
        </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.info(
    "This assistant is a navigation tool. It does not make governance decisions, approve studies, "
    "or replace advice from the CUH Research and Development team.",
)

metric_cols = st.columns(4)
metric_cols[0].metric("Source items", len(documents))
metric_cols[1].metric("Uploaded SOPs", len(uploaded_documents))
metric_cols[2].metric("Answer mode", llm_settings.provider if llm_settings else "Local")
metric_cols[3].metric("Voice", "Ready" if elevenlabs_settings else "Add key")

example_questions = [
    "How do I register a new study with CUH R&D?",
    "What should I do before beginning a research project at CUH?",
    "Where can I find GCP training guidance?",
    "Who should I contact about HR and research passports?",
    "What should I consider before publishing research findings?",
    "Where are the PPIE resources and patient group links?",
]

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Hello, I can help you navigate CUH R&D guidance. "
                "Ask about approvals, setup, training, PPIE, HR passports, or where to go next."
            ),
        }
    ]
if "latest_answer_text" not in st.session_state:
    st.session_state.latest_answer_text = ""
if "latest_source_sections" not in st.session_state:
    st.session_state.latest_source_sections = []
if "elevenlabs_audio" not in st.session_state:
    st.session_state.elevenlabs_audio = None
if "elevenlabs_narration_text" not in st.session_state:
    st.session_state.elevenlabs_narration_text = ""

with st.container():
    st.caption("Try one of these")
    cols = st.columns(2)
    for index, question in enumerate(example_questions):
        if cols[index % 2].button(question, width="stretch"):
            st.session_state.pending_question = question

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Ask CUH R&D Bot a question")
if "pending_question" in st.session_state:
    prompt = st.session_state.pop("pending_question")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    search_limit = 5 if answer_length == "Detailed" else 4
    results = search_documents(prompt, documents, limit=search_limit)
    answer = build_answer(prompt, results, answer_length=answer_length)
    llm_notice = ""
    if llm_settings and results:
        try:
            with st.spinner(f"Asking {llm_settings.provider} to synthesize from the CUH source pack..."):
                answer = generate_llm_answer(prompt, results, llm_settings)
                llm_notice = f"\n\n_Response generated with {llm_settings.provider} from retrieved CUH source snippets._"
        except Exception as exc:
            llm_notice = (
                "\n\n_LLM synthesis was not available, so I used the local retrieval answer. "
                f"Provider error: {exc}_"
            )
    answer_with_notice = answer + llm_notice
    st.session_state.messages.append({"role": "assistant", "content": answer_with_notice})
    st.session_state.latest_answer_text = answer_with_notice
    st.session_state.latest_source_sections = [result.document.section for result in results]
    st.session_state.elevenlabs_audio = None
    st.session_state.elevenlabs_narration_text = ""

    with st.chat_message("assistant"):
        st.markdown(answer_with_notice)
        if results:
            st.caption(
                f"Retrieval confidence: {confidence_label(results)} | "
                f"Top source: {results[0].document.section} | "
                f"Sources reviewed: {len(results)}"
            )
        if results:
            st.markdown("**Sources used**")
            for result in results:
                render_source_card(result)

with st.container():
    st.markdown("**Read latest answer aloud**")
    if st.session_state.latest_answer_text:
        narration_text = prepare_narration_text(st.session_state.latest_answer_text)
        st.caption(
            f"Narration length: {len(narration_text)} characters | "
            f"Sources: {', '.join(st.session_state.latest_source_sections[:3]) or 'none'}"
        )
        read_disabled = elevenlabs_settings is None
        if st.button("Read with ElevenLabs", disabled=read_disabled, width="stretch"):
            try:
                with st.spinner("Sending the latest answer to ElevenLabs..."):
                    audio_bytes = synthesize_speech(narration_text, elevenlabs_settings)
                st.session_state.elevenlabs_audio = audio_bytes
                st.session_state.elevenlabs_narration_text = narration_text
            except Exception as exc:
                st.error(f"Could not generate ElevenLabs audio: {exc}")
        if read_disabled:
            st.caption("Add an ElevenLabs API key in the sidebar to enable read-aloud.")
        if st.session_state.elevenlabs_audio:
            st.audio(st.session_state.elevenlabs_audio, format="audio/mpeg", autoplay=True)
            with st.expander("Narration text sent to ElevenLabs", expanded=False):
                st.write(st.session_state.elevenlabs_narration_text)
    else:
        st.caption("Ask a question first, then use this button to read the answer.")

with st.expander("What is in the current source pack?", expanded=False):
    for source in base_documents:
        st.markdown(f"**{source.section}**")
        st.caption(source.url)
        if source.links:
            st.caption(f"{len(source.links)} linked resource(s)")
