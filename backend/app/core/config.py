import os
import shutil
from pathlib import Path
from pydantic import BaseModel

class Settings(BaseModel):
    APP_NAME: str = "SAMYAK: Making Chart Images Machine-Readable for Accessibility"
    API_V1_STR: str = "/api"
    PROJECT_CODE: str = "AIML-72"
    DEFAULT_CONFIDENCE_THRESHOLD: float = 0.60
    MAX_FILE_SIZE_BYTES: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_EXTENSIONS: list[str] = [".png", ".jpg", ".jpeg", ".bmp"]
    
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ]
    
    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    SAMPLE_CHARTS_DIR: Path = BASE_DIR / "sample_charts" / "images"
    
    # Tesseract configuration
    TESSERACT_CMD: str = os.getenv("TESSERACT_CMD", "")
    
    def get_tesseract_path(self) -> str:
        if self.TESSERACT_CMD and os.path.exists(self.TESSERACT_CMD):
            return self.TESSERACT_CMD
        # Check standard Windows paths
        win_paths = [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
        for p in win_paths:
            if os.path.exists(p):
                return p
        # Check PATH
        which_path = shutil.which("tesseract")
        if which_path:
            return which_path
        return "tesseract"

settings = Settings()
