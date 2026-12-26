
import pytesseract
import pymupdf
import cv2
from PIL import Image

print("Tesseract:", pytesseract.get_tesseract_version())
print("PyMuPDF:", pymupdf.__version__)
print("OpenCV:", cv2.__version__)
print("Pillow:", Image.__version__ if hasattr(Image, "__version__") else "Imported successfully")

print("OCR environment ready!")
