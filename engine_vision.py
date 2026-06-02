import cv2
import numpy as np
import pytesseract
import fitz  # PyMuPDF engine for hybrid scanned PDF parsing!

# Point to local Tesseract binary
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def extract_text_from_pdf(uploaded_file):
    """
    Reads a PDF. If it detects a scanned page or image-only layout,
    it automatically falls back to Computer Vision & Tesseract OCR parsing.
    """
    try:
        # Open the file from stream bytes using PyMuPDF
        file_bytes = uploaded_file.read()
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        
        full_text = []
        
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            page_text = page.get_text() # Attempt clean digital read
            
            # HYBRID CHECK: If text extraction fails, it's a scanned page!
            if not page_text.strip():
                # Convert the PDF page vector layout into a pixel matrix (image)
                pix = page.get_pixmap()
                img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape((pix.height, pix.width, pix.n))
                
                # Convert RGB to BGR for OpenCV standard handling
                img_bgr = cv2.cvtColor(img_data, cv2.COLOR_RGB2BGR)
                
                # Run through our localized Tesseract pipeline
                page_text = pytesseract.image_to_string(img_bgr)
                
                # If Tesseract still struggles, apply our adaptive thresholding filter
                if not page_text.strip():
                    gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
                    cleaned = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                    page_text = pytesseract.image_to_string(cleaned)
            
            if page_text.strip():
                full_text.append(f"--- Page {page_num + 1} ---\n{page_text}")
                
        # Reset file pointer stream so streamlit can re-read if needed
        uploaded_file.seek(0)
        
        return "\n\n".join(full_text) if full_text else "⚠️ Document appears completely unreadable."
    except Exception as e:
        return f"Hybrid PDF Engine Error: {str(e)}"

def extract_text_from_image(uploaded_file):
    """
    Processes an uploaded image file using OpenCV filters and Tesseract OCR.
    """
    try:
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
        
        text = pytesseract.image_to_string(img)
        
        if not text.strip():
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            processed_img = cv2.adaptiveThreshold( gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
            text = pytesseract.image_to_string(processed_img)
            
        uploaded_file.seek(0)
        return text.strip() if text.strip() else "⚠️ Unable to clearly extract characters from this image."
    except Exception as e:
        return f"Image Vision Pipeline Error: {str(e)}"