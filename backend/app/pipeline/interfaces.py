from abc import ABC, abstractmethod
from typing import NamedTuple, Literal, Optional
import numpy as np

ChartType = Literal["vertical_bar", "horizontal_bar", "line", "scatter", "dot", "unknown"]

class ChartClassificationResult(NamedTuple):
    chart_type: ChartType
    confidence: float
    description: str = ""

class IChartClassifier(ABC):
    """
    Abstract interface for chart type classification.
    Allows swappable implementations: heuristic OpenCV classifier,
    or future CNN / Vision Transformer (ViT) model.
    """
    @abstractmethod
    def classify(self, image: np.ndarray, plot_bbox: Optional[tuple[int, int, int, int]] = None) -> ChartClassificationResult:
        """
        Classify the chart image into vertical_bar, horizontal_bar, line, scatter, or dot.
        Returns ChartClassificationResult with chart_type and confidence (0.0 to 1.0).
        """
        pass
