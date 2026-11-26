import base64
import csv
import io
import json
import sys
from pathlib import Path

import cv2
import numpy as np
import streamlit as st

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
)

SAMPLE_FILES = {
    "Sample Bar Chart (Abstention Demo)": "sample_bar.png",
    "Sample Scatter Plot": "sample_scatter.png",
    "Sample Line Chart": "sample_line.png",
    "Sample Dot Plot": "sample_dot.png",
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


# ---- Header ----
st.title("📊 Chart Extractor")
st.caption("Making Chart Images Machine-Readable for Accessibility · AIML-72 · KL University (KLEF)")

# ---- Sidebar Controls ----
with st.sidebar:
    st.header("Settings")
    threshold = st.slider(
        "Confidence Gate Threshold (θ)",
        min_value=0.0,
        max_value=1.0,
        value=0.60,
        step=0.05,
        help="Points scoring below this threshold are withheld rather than reported inaccurately.",
    )
    st.markdown("---")
    st.markdown(
        "**Supported Charts:**\n"
        "- Single-series vertical & horizontal bar\n"
        "- Line charts\n"
        "- Scatter & connected-scatter plots\n"
        "- Dot plots\n\n"
        "**Not Supported:** Dual-axis combo, pie, and 3D charts."
    )

# ---- Input Selection ----
col_up, col_sample = st.columns([1.4, 1])
image_bytes: bytes | None = None
source_name: str = ""

with col_up:
    uploaded = st.file_uploader(
        "Upload a chart image (PNG, JPG, JPEG, BMP)",
        type=["png", "jpg", "jpeg", "bmp"],
    )
    if uploaded is not None:
        image_bytes = uploaded.read()
        source_name = uploaded.name

with col_sample:
    sample_choice = st.selectbox(
        "Or try a built-in sample chart",
        ["— Select a sample —", *SAMPLE_FILES.keys()],
    )
    if uploaded is None and sample_choice in SAMPLE_FILES:
        sample_path = settings.SAMPLE_CHARTS_DIR / SAMPLE_FILES[sample_choice]
        if sample_path.exists():
            image_bytes = sample_path.read_bytes()
            source_name = sample_choice

# ---- Run Pipeline ----
if image_bytes is not None:
    np_arr = np.frombuffer(image_bytes, np.uint8)
    bgr_img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if bgr_img is None:
        st.error("Unable to decode image. Please upload a valid PNG, JPG, or BMP file.")
        st.stop()

    with st.spinner("Running 4-stage Computer Vision & OCR pipeline..."):
        runner = get_runner()
        result = runner.run(bgr_img, threshold=threshold)

    st.subheader(f"Results — {source_name}")

    # Overview metrics
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("Chart Type", result.chart_type.replace("_", " ").title(), f"{result.type_confidence * 100:.1f}% conf")
    m2.metric("X Axis", result.axis_info.x_scale, f"Status: {result.axis_info.status}")
    m3.metric("Y Axis", result.axis_info.y_scale, f"Residual: {result.axis_info.residual:.4f}")
    m4.metric("Detected", result.counts.detected)
    m5.metric("Reported", result.counts.reported)
    m6.metric("Withheld", result.counts.withheld)

    if result.counts.withheld > 0:
        st.warning(
            f"**{result.counts.withheld} of {result.counts.detected} values withheld due to low confidence** "
            f"(below threshold θ = {threshold:.2f})."
        )

    # Chart visual inspection
    view_tab_ann, view_tab_orig = st.tabs(["Annotated Chart", "Original Chart"])
    with view_tab_ann:
        if result.annotated_image:
            ann_bytes = decode_b64_image(result.annotated_image)
            st.image(ann_bytes, use_container_width=True)
    with view_tab_orig:
        st.image(image_bytes, use_container_width=True)

    # Downloads
    dl1, dl2, dl3 = st.columns(3)
    if result.annotated_image:
        dl1.download_button(
            "⬇ Download Annotated PNG",
            data=decode_b64_image(result.annotated_image),
            file_name="chart_annotated.png",
            mime="image/png",
            use_container_width=True,
        )
    dl2.download_button(
        "📄 Download CSV",
        data=to_csv_bytes(result),
        file_name="chart_data.csv",
        mime="text/csv",
        use_container_width=True,
    )
    dl3.download_button(
        "📥 Download JSON",
        data=json.dumps(result.model_dump(), indent=2).encode("utf-8"),
        file_name="chart_result.json",
        mime="application/json",
        use_container_width=True,
    )

    # Data Table & Accessible Summary
    tab_table, tab_summary = st.tabs(["📋 Extracted Data Table", "📝 Accessible Summary"])
    with tab_table:
        status_filter = st.radio(
            "Filter points",
            ["All", "Reported", "Withheld"],
            horizontal=True,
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
                "Confidence": f"{p.confidence * 100:.0f}%",
                "Status": p.status.upper(),
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)

    with tab_summary:
        st.code(result.accessible_summary, language=None)
else:
    st.info("Upload a chart image above or select a built-in sample chart from the dropdown to begin.")
