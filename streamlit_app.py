import base64
import csv
import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import streamlit as st
import streamlit.components.v1 as components

# Add backend/ to Python path so app.* imports work on Streamlit Cloud
ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.pipeline.runner import PipelineRunner

st.set_page_config(
    page_title="Chart Extractor — Accessible Chart Reader (AIML-72)",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---- Custom Modern CSS ----
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.5rem;
        max-width: 1280px;
    }
    .hero-box {
        background: linear-gradient(120deg, #0f172a 0%, #1e3a8a 60%, #2563eb 100%);
        color: #ffffff;
        padding: 1.75rem 2rem;
        border-radius: 16px;
        margin-bottom: 1.5rem;
        box-shadow: 0 10px 28px rgba(15, 23, 42, 0.16);
    }
    .hero-badges {
        display: flex;
        gap: 0.5rem;
        flex-wrap: wrap;
        margin-bottom: 0.75rem;
    }
    .hero-badge {
        background: rgba(255, 255, 255, 0.16);
        border: 1px solid rgba(255, 255, 255, 0.32);
        color: #ffffff;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
        letter-spacing: 0.02em;
    }
    .hero-title {
        font-size: 1.9rem;
        font-weight: 800;
        margin: 0 0 0.35rem 0;
        letter-spacing: -0.02em;
        color: #ffffff;
    }
    .hero-sub {
        font-size: 0.98rem;
        opacity: 0.9;
        margin: 0;
        color: #e2e8f0;
    }
    .stage-bar {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 0.65rem;
        margin: 1rem 0 1.25rem 0;
    }
    .stage-pill {
        background: #ecfdf5;
        border: 1px solid #86efac;
        color: #166534;
        border-radius: 10px;
        padding: 0.6rem 0.85rem;
        font-size: 0.84rem;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 0.45rem;
    }
    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    }
    .metric-label {
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        color: #64748b;
        margin-bottom: 0.25rem;
    }
    .metric-val {
        font-size: 1.25rem;
        font-weight: 800;
        color: #0f172a;
        font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
        text-transform: capitalize;
    }
    .metric-sub {
        font-size: 0.75rem;
        color: #64748b;
        margin-top: 0.15rem;
    }
    .section-card {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 1.15rem 1.25rem;
        margin-bottom: 1rem;
    }
    @media (max-width: 768px) {
        .stage-bar { grid-template-columns: repeat(2, 1fr); }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

SAMPLE_FILES = {
    "📊 Bar (Abstention)": "sample_bar.png",
    "🔵 Scatter Plot": "sample_scatter.png",
    "📈 Line Chart": "sample_line.png",
    "⚪ Dot Plot": "sample_dot.png",
}


@st.cache_resource
def get_runner() -> PipelineRunner:
    return PipelineRunner()


def decode_b64_image(data_uri: str) -> bytes:
    b64_part = data_uri.split(",", 1)[1] if "," in data_uri else data_uri
    return base64.b64decode(b64_part)


def to_csv_bytes(result) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "label", "x", "y", "confidence", "status", "withhold_reason"])
    for p in result.points:
        writer.writerow([p.id, p.label or "", p.x, p.y, round(p.confidence, 4), p.status, p.withhold_reason or ""])
    return buf.getvalue().encode("utf-8")


# ---- Hero Header ----
st.markdown(
    """
    <div class="hero-box">
      <div class="hero-badges">
        <span class="hero-badge">AIML-72</span>
        <span class="hero-badge">KL University (KLEF)</span>
        <span class="hero-badge">4-Stage CV + OCR Pipeline</span>
        <span class="hero-badge">Confidence-Gated Abstention</span>
      </div>
      <div class="hero-title">📊 Chart Extractor for Accessibility</div>
      <p class="hero-sub">
        Converts bar, line, scatter, and dot chart images into calibrated numerical data,
        screen-reader summaries, and annotated visual verification.
      </p>
    </div>
    """,
    unsafe_allow_html=True,
)

# ---- Sidebar Controls ----
with st.sidebar:
    st.header("⚙ Pipeline Settings")
    threshold = st.slider(
        "Confidence Gate Threshold (θ)",
        min_value=0.0,
        max_value=1.0,
        value=0.60,
        step=0.05,
        help="Points scoring below this threshold are withheld rather than reported inaccurately.",
    )
    st.caption(f"Current threshold: **{threshold:.2f}** ({int(threshold * 100)}%)")

    st.markdown("---")
    st.subheader("Supported Charts")
    st.markdown(
        "✅ Vertical & horizontal bar\n\n"
        "✅ Line charts\n\n"
        "✅ Scatter & connected-scatter\n\n"
        "✅ Dot plots\n\n"
        "🚫 *Out of scope:* Dual-axis combo, pie, and 3D charts."
    )
    st.markdown("---")
    st.caption("Team AIML-72 · Guide: Dr. Penubaka Balaji")

# ---- Session State for Sample Selection ----
if "selected_sample" not in st.session_state:
    st.session_state.selected_sample = None

# ---- Input Area ----
in_left, in_right = st.columns([1.35, 1], gap="large")

image_bytes: bytes | None = None
source_name: str = ""

with in_left:
    st.markdown("#### 1. Upload Chart Image")
    uploaded = st.file_uploader(
        "Drag & drop or browse (PNG, JPG, JPEG, BMP)",
        type=["png", "jpg", "jpeg", "bmp"],
        label_visibility="collapsed",
    )
    if uploaded is not None:
        image_bytes = uploaded.read()
        source_name = uploaded.name
        st.session_state.selected_sample = None

with in_right:
    st.markdown("#### Or Try a Built-In Sample")
    s_cols = st.columns(2)
    for idx, (label, fname) in enumerate(SAMPLE_FILES.items()):
        if s_cols[idx % 2].button(label, use_container_width=True, key=f"btn_{fname}"):
            st.session_state.selected_sample = (label, fname)

if image_bytes is None and st.session_state.selected_sample is not None:
    label, fname = st.session_state.selected_sample
    sample_path = settings.SAMPLE_CHARTS_DIR / fname
    if sample_path.exists():
        image_bytes = sample_path.read_bytes()
        source_name = label

# ---- Run Pipeline & Render Results ----
if image_bytes is not None:
    np_arr = np.frombuffer(image_bytes, np.uint8)
    bgr_img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if bgr_img is None:
        st.error("Unable to decode image. Please upload a valid PNG, JPG, or BMP file.")
        st.stop()

    with st.spinner("Running 4-stage Computer Vision & OCR pipeline..."):
        runner = get_runner()
        result = runner.run(bgr_img, threshold=threshold)

    st.markdown("---")
    st.subheader(f"Results — {source_name}")

    # 4-Stage Pipeline Bar
    st.markdown(
        """
        <div class="stage-bar">
          <div class="stage-pill">✓ Stage 1: Structure</div>
          <div class="stage-pill">✓ Stage 2: Calibration</div>
          <div class="stage-pill">✓ Stage 3: Extraction</div>
          <div class="stage-pill">✓ Stage 4: Confidence Gate</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Metrics Row
    m_cols = st.columns(6)
    metrics_data = [
        ("Chart Type", result.chart_type.replace("_", " "), f"{result.type_confidence * 100:.1f}% confidence"),
        ("X Axis", result.axis_info.x_scale, f"Status: {result.axis_info.status}"),
        ("Y Axis", result.axis_info.y_scale, f"Residual: {result.axis_info.residual:.4f}"),
        ("Detected", str(result.counts.detected), "total points"),
        ("Reported", str(result.counts.reported), "above threshold"),
        ("Withheld", str(result.counts.withheld), "below threshold"),
    ]
    for col, (lbl, val, sub) in zip(m_cols, metrics_data):
        col.markdown(
            f"""
            <div class="metric-card">
              <div class="metric-label">{lbl}</div>
              <div class="metric-val">{val}</div>
              <div class="metric-sub">{sub}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    if result.counts.withheld > 0:
        st.warning(
            f"**{result.counts.withheld} of {result.counts.detected} values withheld due to low confidence** "
            f"(below threshold θ = {threshold:.2f}). Withheld values are omitted rather than guessed."
        )

    st.markdown("")

    # Side-by-side Visual Inspection + Data/Summary
    res_left, res_right = st.columns([1.25, 1], gap="large")

    with res_left:
        st.markdown("#### 🖼 Chart Inspection")
        tab_ann, tab_orig = st.tabs(["Annotated Output", "Original Image"])
        with tab_ann:
            if result.annotated_image:
                st.image(decode_b64_image(result.annotated_image), use_container_width=True)
            st.caption("🟢 Reported points · 🔴 Withheld points · 🟦 Calibrated plot bounds")
        with tab_orig:
            st.image(image_bytes, use_container_width=True)

        dl1, dl2, dl3 = st.columns(3)
        if result.annotated_image:
            dl1.download_button(
                "⬇ PNG",
                data=decode_b64_image(result.annotated_image),
                file_name="chart_annotated.png",
                mime="image/png",
                use_container_width=True,
            )
        dl2.download_button(
            "📄 CSV",
            data=to_csv_bytes(result),
            file_name="chart_data.csv",
            mime="text/csv",
            use_container_width=True,
        )
        dl3.download_button(
            "📥 JSON",
            data=json.dumps(result.model_dump(), indent=2).encode("utf-8"),
            file_name="chart_result.json",
            mime="application/json",
            use_container_width=True,
        )

    with res_right:
        tab_table, tab_summary = st.tabs(["📋 Data Table", "📝 Accessible Summary"])
        with tab_table:
            status_filter = st.radio(
                "Filter points",
                ["All", "Reported", "Withheld"],
                horizontal=True,
                label_visibility="collapsed",
            )
            rows = []
            for p in result.points:
                if status_filter == "Reported" and p.status != "reported":
                    continue
                if status_filter == "Withheld" and p.status != "withheld":
                    continue
                rows.append({
                    "ID": p.id,
                    "Label": p.label or "—",
                    "X": round(p.x, 2) if p.x is not None else "WITHHELD",
                    "Y": round(p.y, 2) if p.y is not None else "WITHHELD",
                    "Conf": f"{p.confidence * 100:.0f}%",
                    "Status": p.status.upper(),
                })
            st.dataframe(rows, use_container_width=True, hide_index=True, height=440)

        with tab_summary:
            # Read-Aloud Speech Synthesis button
            safe_json = json.dumps(result.accessible_summary)
            components.html(
                f"""
                <div style="display:flex;gap:8px;align-items:center;font-family:sans-serif;">
                  <button id="speakBtn" onclick="toggleSpeak()" style="background:#1d4ed8;color:#fff;border:none;padding:7px 14px;border-radius:8px;font-weight:600;cursor:pointer;font-size:13px;">
                    🔊 Read Summary Aloud
                  </button>
                </div>
                <script>
                  const txt = {safe_json};
                  let speaking = false;
                  function toggleSpeak() {{
                    if (!('speechSynthesis' in window)) return;
                    const btn = document.getElementById('speakBtn');
                    if (speaking) {{
                      window.speechSynthesis.cancel();
                      speaking = false;
                      btn.textContent = '🔊 Read Summary Aloud';
                      return;
                    }}
                    window.speechSynthesis.cancel();
                    const u = new SpeechSynthesisUtterance(txt);
                    u.onend = () => {{ speaking = false; btn.textContent = '🔊 Read Summary Aloud'; }};
                    speaking = true;
                    btn.textContent = '⏹ Stop Reading';
                    window.speechSynthesis.speak(u);
                  }}
                </script>
                """,
                height=44,
            )
            st.code(result.accessible_summary, language=None)
else:
    st.markdown(
        """
        <div class="section-card" style="text-align:center; padding: 2.5rem 1.5rem;">
          <h3 style="margin-bottom:0.4rem;">Ready to Analyze a Chart</h3>
          <p style="color:#64748b; margin:0;">
            Upload any PNG/JPG chart on the left or click one of the 4 built-in sample buttons on the right.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
