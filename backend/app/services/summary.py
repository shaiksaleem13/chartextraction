from typing import Optional
from app.schemas.models import PointData, AxisInfo, Counts

def generate_accessible_summary(
    chart_type: str,
    type_confidence: float,
    axis_info: AxisInfo,
    points: list[PointData],
    counts: Counts,
    threshold: float
) -> str:
    """
    Generate a clear, structured natural language summary optimized
    for non-visual consumption by screen-reader users.
    Explicitly states reported vs withheld counts and the rationale
    for abstention.
    """
    friendly_type = chart_type.replace("_", " ").title()
    summary_lines = []
    
    # 1. Headline & Structure
    summary_lines.append(
        f"Accessible Summary for {friendly_type} (Classification Confidence: {type_confidence * 100:.1f}%)."
    )
    
    # 2. Axis Calibration Details
    axis_desc = f"Axes calibration status: {axis_info.status}. X-scale is {axis_info.x_scale}, Y-scale is {axis_info.y_scale}."
    if axis_info.residual > 0:
        axis_desc += f" Calibration fit residual: {axis_info.residual:.4f}."
    summary_lines.append(axis_desc)
    
    # 3. Counts & Abstention Banner
    if counts.withheld > 0:
        summary_lines.append(
            f"RELIABILITY NOTICE: {counts.withheld} of {counts.detected} detected values were WITHHELD due to low confidence (below threshold {threshold:.2f}). "
            f"Only {counts.reported} values met the reliability standard for safe reporting."
        )
    else:
        summary_lines.append(
            f"All {counts.reported} detected values met the confidence threshold ({threshold:.2f}) and are safely reported."
        )
        
    # 4. Reported Data Points
    reported_points = [p for p in points if p.status == "reported"]
    if reported_points:
        summary_lines.append(f"Reported Data Series ({len(reported_points)} items):")
        for i, pt in enumerate(reported_points, start=1):
            lbl = f" '{pt.label}'" if pt.label else ""
            x_val = f"{pt.x:.2f}" if pt.x is not None else "N/A"
            y_val = f"{pt.y:.2f}" if pt.y is not None else "N/A"
            summary_lines.append(
                f"  Item {i}{lbl}: X = {x_val}, Y = {y_val} (Confidence: {pt.confidence * 100:.1f}%)"
            )
    else:
        summary_lines.append("No data points met the confidence threshold. All detected points have been withheld.")
        
    # 5. Abstention Explanation
    withheld_points = [p for p in points if p.status == "withheld"]
    if withheld_points:
        min_conf = min(p.confidence for p in withheld_points)
        max_conf = max(p.confidence for p in withheld_points)
        reasons = set(p.withhold_reason for p in withheld_points if p.withhold_reason)
        reason_str = "; ".join(reasons) if reasons else "Score below threshold"
        summary_lines.append(
            f"Withheld Points Rationale: {len(withheld_points)} items scored between {min_conf * 100:.1f}% and {max_conf * 100:.1f}% confidence. "
            f"Primary factors: {reason_str}. A confidently incorrect value is worse than no value, so these numbers are omitted."
        )
        
    return "\n".join(summary_lines)
