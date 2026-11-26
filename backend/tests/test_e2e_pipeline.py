import asyncio
import cv2
import httpx
import pytest
from pathlib import Path

from app.main import app
from app.pipeline.runner import PipelineRunner

def _get(url: str):
    async def _do():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            return await ac.get(url)
    return asyncio.run(_do())

def _post(url: str, **kwargs):
    async def _do():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            return await ac.post(url, **kwargs)
    return asyncio.run(_do())

def test_e2e_health_endpoint():
    resp = _get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert data["project_code"] == "AIML-72"

def test_e2e_sample_charts_catalog():
    resp = _get("/api/samples")
    assert resp.status_code == 200
    samples = resp.json()
    assert len(samples) >= 3
    sample_ids = [s["id"] for s in samples]
    assert "sample_bar" in sample_ids
    assert "sample_scatter" in sample_ids
    assert "sample_line" in sample_ids

def test_e2e_sample_scatter_chart(sample_charts_dir):
    img_path = sample_charts_dir / "sample_scatter.png"
    assert img_path.exists()
    img = cv2.imread(str(img_path))

    runner = PipelineRunner()
    res = runner.run(img, threshold=0.60)

    assert res.chart_type == "scatter"
    assert res.type_confidence >= 0.60
    assert res.axis_info.status == "OK"
    # Expected ~48 points all reported, 0 withheld
    assert abs(res.counts.detected - 48) <= 8
    assert res.counts.reported == res.counts.detected
    assert res.counts.withheld == 0
    assert res.annotated_image.startswith("data:image/png;base64,")

def test_e2e_sample_line_chart(sample_charts_dir):
    img_path = sample_charts_dir / "sample_line.png"
    assert img_path.exists()
    img = cv2.imread(str(img_path))

    runner = PipelineRunner()
    res = runner.run(img, threshold=0.60)

    assert res.chart_type == "line"
    assert res.type_confidence >= 0.75
    assert res.axis_info.status == "OK"
    # Sample line chart has 191 generated points; allow ±20 for edge sampling gaps
    assert abs(res.counts.detected - 191) <= 20
    assert res.counts.reported == res.counts.detected
    assert res.counts.withheld == 0

def test_e2e_sample_bar_chart_abstention(sample_charts_dir):
    img_path = sample_charts_dir / "sample_bar.png"
    assert img_path.exists()
    img = cv2.imread(str(img_path))

    runner = PipelineRunner()
    res = runner.run(img, threshold=0.60)

    assert res.chart_type == "vertical_bar"
    assert res.counts.detected == 16
    assert res.counts.reported == 5
    assert res.counts.withheld == 11
    assert "RELIABILITY NOTICE: 11 of 16 detected values were WITHHELD" in res.accessible_summary

def test_e2e_api_analyze_upload(sample_charts_dir):
    img_path = sample_charts_dir / "sample_bar.png"
    with open(img_path, "rb") as f:
        resp = _post(
            "/api/analyze",
            files={"file": ("sample_bar.png", f, "image/png")},
            data={"threshold": "0.60"}
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["chart_type"] == "vertical_bar"
    assert data["counts"]["detected"] == 16
    assert data["counts"]["reported"] == 5
    assert data["counts"]["withheld"] == 11

def test_e2e_api_invalid_file_handling():
    # Empty file
    resp = _post(
        "/api/analyze",
        files={"file": ("empty.png", b"", "image/png")}
    )
    assert resp.status_code == 400
    assert "empty" in resp.json()["detail"].lower()

    # Unsupported extension
    resp = _post(
        "/api/analyze",
        files={"file": ("doc.pdf", b"%PDF-1.4...", "application/pdf")}
    )
    assert resp.status_code == 400
    assert "invalid file format" in resp.json()["detail"].lower()
