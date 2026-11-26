from typing import Optional, Literal
from pydantic import BaseModel, Field

PointStatus = Literal["reported", "withheld"]
ScaleType = Literal["linear", "logarithmic", "categorical"]
CalibrationStatus = Literal["OK", "WARN", "FAILED"]

class PointData(BaseModel):
    id: int
    label: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    pixel_x: float
    pixel_y: float
    confidence: float = Field(ge=0.0, le=1.0)
    status: PointStatus
    abstained: bool
    withhold_reason: Optional[str] = None

class AxisInfo(BaseModel):
    x_scale: ScaleType = "linear"
    y_scale: ScaleType = "linear"
    status: CalibrationStatus = "OK"
    residual: float = 0.0
    x_label: Optional[str] = None
    y_label: Optional[str] = None
    message: Optional[str] = None

class Counts(BaseModel):
    detected: int
    reported: int
    withheld: int
    mean_confidence: float

class AnalysisResult(BaseModel):
    chart_type: str
    type_confidence: float = Field(ge=0.0, le=1.0)
    axis_info: AxisInfo
    points: list[PointData]
    counts: Counts
    accessible_summary: str
    annotated_image: Optional[str] = None  # data:image/png;base64,...
    threshold_applied: float

class SampleChartItem(BaseModel):
    id: str
    name: str
    chart_type: str
    filename: str
    description: str
    expected_detected: int
    expected_reported: int
    expected_withheld: int

class HealthResponse(BaseModel):
    status: str
    app_name: str
    project_code: str
    tesseract_available: bool
    tesseract_version: Optional[str] = None
