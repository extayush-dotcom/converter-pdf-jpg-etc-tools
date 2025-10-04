import streamlit as st
import pdf2image
from PIL import Image
import img2pdf
import io
import zipfile
import pytesseract
import cv2
import numpy as np
import fitz  # PyMuPDF
from pypdf import PdfReader, PdfWriter
import pikepdf
import base64
import os
import tempfile
import easyocr

# Configure page
st.set_page_config(
    page_title="Multi-Purpose File Processor",
    page_icon="🔧",
    layout="wide"
)

# Custom CSS for better UI
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .feature-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .success-msg {
        background-color: #d4edda;
        color: #155724;
        padding: 0.75rem;
        border-radius: 5px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

# Helper Functions
def create_download_link(data, filename, text="Download"):
    """Create a download link for data"""
    b64 = base64.b64encode(data).decode()
    href = f'<a href="data:application/octet-stream;base64,{b64}" download="{filename}">{text}</a>'
    return href

# OCR Functions
def perform_ocr_on_pdf(pdf_file, language='eng'):
    """Extract text from PDF using EasyOCR"""
    try:
        pdf_file.seek(0)
        pages = pdf2image.convert_from_bytes(pdf_file.read())
        extracted_text = []

        # EasyOCR language codes are different; map as needed
        lang_map = {
            'eng': 'en', 'spa': 'es', 'fra': 'fr', 'deu': 'de', 'hin': 'hi', 'chi_sim': 'ch_sim'
        }
        easyocr_lang = lang_map.get(language, 'en')
        reader = easyocr.Reader([easyocr_lang], gpu=False)

        progress_bar = st.progress(0)
        status_text = st.empty()

        for page_num, page in enumerate(pages):
            status_text.text(f'Processing page {page_num + 1} of {len(pages)}...')
            img_array = np.array(page)
            results = reader.readtext(img_array, detail=0)
            text = "\n".join(results)
            extracted_text.append(f"--- Page {page_num + 1} ---\n{text}\n")
            progress_bar.progress((page_num + 1) / len(pages))

        status_text.text('OCR completed!')
        return extracted_text
    except Exception as e:
        st.error(f"OCR Error: {e}")
        return None



# Security Functions
def encrypt_pdf(pdf_bytes, user_password, owner_password=None):
    """Encrypt PDF using pypdf with AES-256 encryption"""
    try:
        pdf_stream = io.BytesIO(pdf_bytes)
        reader = PdfReader(pdf_stream)
        writer = PdfWriter()

        # Copy all pages
        for page in reader.pages:
            writer.add_page(page)

        # Encrypt with strong AES-256 encryption
        writer.encrypt(
            user_password=user_password,
            owner_password=owner_password or user_password,
            algorithm="AES-256"
        )

        # Return encrypted PDF bytes
        output = io.BytesIO()
        writer.write(output)
        output.seek(0)

        return output.read()

    except Exception as e:
        st.error(f"Encryption error: {e}")
        return None

def decrypt_pdf(encrypted_pdf_bytes, password):
    """Decrypt password-protected PDF"""
    try:
        reader = PdfReader(io.BytesIO(encrypted_pdf_bytes))

        if reader.is_encrypted:
            # Try to decrypt
            if reader.decrypt(password):
                # Create new unencrypted PDF
                writer = PdfWriter()

                for page in reader.pages:
                    writer.add_page(page)

                output = io.BytesIO()
                writer.write(output)
                output.seek(0)

                return output.read()
            else:
                st.error("Incorrect password")
                return None
        else:
            st.info("PDF is not encrypted")
            return encrypted_pdf_bytes

    except Exception as e:
        st.error(f"Decryption error: {e}")
        return None

# Image Processing Functions
def resize_image(image_file, width, height):
    """Resize image to specified dimensions"""
    try:
        img = Image.open(image_file)
        resized_img = img.resize((width, height), Image.Resampling.LANCZOS)

        # Save to bytes
        img_byte_arr = io.BytesIO()
        img_format = img.format if img.format else 'PNG'
        resized_img.save(img_byte_arr, format=img_format)
        img_byte_arr.seek(0)
        return img_byte_arr.getvalue(), img_format.lower()
    except Exception as e:
        st.error(f"Resize error: {e}")
        return None, None

def compress_image(image_file, quality=85):
    """Compress image with specified quality"""
    try:
        img = Image.open(image_file)

        # Convert to RGB if necessary for JPEG
        if img.mode in ("RGBA", "P"):
            img = img.convert("RGB")

        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format="JPEG", quality=quality, optimize=True)
        img_byte_arr.seek(0)
        return img_byte_arr.getvalue()
    except Exception as e:
        st.error(f"Compression error: {e}")
        return None

def images_to_pdf_conversion(image_files):
    """Convert multiple images to PDF"""
    try:
        # Prepare image data
        img_data = []
        for img_file in image_files:
            img_file.seek(0)
            img_data.append(img_file.read())

        pdf_bytes = img2pdf.convert(img_data)
        return pdf_bytes
    except Exception as e:
        st.error(f"Error creating PDF: {e}")
        return None

def pdf_to_images_conversion(pdf_file):
    """Convert PDF to images"""
    try:
        images = pdf2image.convert_from_bytes(pdf_file.read())
        return images
    except Exception as e:
        st.error(f"Error converting PDF: {e}")
        return None

# Main Application
def main():
    # Header
    st.markdown('<h1 class="main-header">🔧 Multi-Purpose File Processor</h1>', unsafe_allow_html=True)
    st.markdown("**Transform, Edit, Secure & Process PDFs and Images with Advanced Features**")

    # Sidebar Navigation
    st.sidebar.title("🚀 Operations")
    operation = st.sidebar.selectbox(
        "Choose operation:",
        [
            "📄 PDF to Images", 
            "🖼️ Images to PDF", 
            "📏 Resize Images", 
            "🗜️ Compress Images",
            "📖 OCR Text Extraction",
            "🔒 PDF Security"
        ]
    )

    # Main content area
    if operation == "📄 PDF to Images":
        pdf_to_images_interface()
    elif operation == "🖼️ Images to PDF":
        images_to_pdf_interface()
    elif operation == "📏 Resize Images":
        resize_images_interface()
    elif operation == "🗜️ Compress Images":
        compress_images_interface()
    elif operation == "📖 OCR Text Extraction":
        ocr_interface()
    elif operation == "🔒 PDF Security":
        security_interface()

def pdf_to_images_interface():
    st.header("📄 PDF to Images Converter")

    with st.container():
        uploaded_file = st.file_uploader("Choose PDF file", type="pdf", key="pdf_to_img")

        if uploaded_file is not None:
            col1, col2 = st.columns(2)

            with col1:
                st.info(f"File size: {len(uploaded_file.getvalue()) / 1024:.1f} KB")
                image_format = st.selectbox("Output format", ["PNG", "JPEG"])

            with col2:
                dpi = st.slider("Image quality (DPI)", 150, 300, 200)

            if st.button("Convert to Images", type="primary"):
                with st.spinner("Converting PDF to images..."):
                    images = pdf_to_images_conversion(uploaded_file)

                    if images:
                        st.success(f"✅ Converted {len(images)} pages successfully!")

                        # Create downloadable zip
                        zip_buffer = io.BytesIO()
                        with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
                            for i, img in enumerate(images):
                                img_buffer = io.BytesIO()
                                img.save(img_buffer, format=image_format)
                                zip_file.writestr(f"page_{i+1}.{image_format.lower()}", img_buffer.getvalue())

                        # Preview first image
                        st.subheader("Preview (First Page)")
                        st.image(images[0], caption="Page 1", width=400)

                        # Download button
                        st.download_button(
                            label="📥 Download Images (ZIP)",
                            data=zip_buffer.getvalue(),
                            file_name=f"converted_images_{image_format.lower()}.zip",
                            mime="application/zip"
                        )

def images_to_pdf_interface():
    st.header("🖼️ Images to PDF Converter")

    uploaded_files = st.file_uploader(
        "Choose image files", 
        type=["png", "jpg", "jpeg", "bmp", "tiff"], 
        accept_multiple_files=True,
        key="img_to_pdf"
    )

    if uploaded_files:
        st.info(f"Selected {len(uploaded_files)} images")

        # Show image previews
        cols = st.columns(min(len(uploaded_files), 4))
        for i, img_file in enumerate(uploaded_files[:4]):
            with cols[i]:
                st.image(img_file, caption=f"Image {i+1}", width=150)

        if len(uploaded_files) > 4:
            st.info(f"...and {len(uploaded_files) - 4} more images")

        # Options
        col1, col2 = st.columns(2)
        with col1:
            page_size = st.selectbox("Page size", ["A4", "Letter", "Original"])
        with col2:
            orientation = st.selectbox("Orientation", ["Portrait", "Landscape"])

        if st.button("Convert to PDF", type="primary"):
            with st.spinner("Creating PDF..."):
                pdf_bytes = images_to_pdf_conversion(uploaded_files)

                if pdf_bytes:
                    st.success("✅ PDF created successfully!")

                    # Show PDF info
                    st.info(f"PDF size: {len(pdf_bytes) / 1024:.1f} KB")

                    st.download_button(
                        label="📥 Download PDF",
                        data=pdf_bytes,
                        file_name="converted_images.pdf",
                        mime="application/pdf"
                    )

def resize_images_interface():
    st.header("📏 Image Resizer")

    uploaded_file = st.file_uploader("Choose image file", type=["png", "jpg", "jpeg", "bmp"], key="resize")

    if uploaded_file is not None:
        # Show original image info
        img = Image.open(uploaded_file)
        orig_width, orig_height = img.size

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Original Image")
            st.image(img, caption=f"Size: {orig_width}x{orig_height}", width=300)
            st.info(f"File size: {len(uploaded_file.getvalue()) / 1024:.1f} KB")

        with col2:
            st.subheader("Resize Options")

            resize_method = st.radio("Resize method", ["Custom dimensions", "Percentage", "Preset sizes"])

            if resize_method == "Custom dimensions":
                new_width = st.number_input("Width", min_value=1, value=800, max_value=5000)
                new_height = st.number_input("Height", min_value=1, value=600, max_value=5000)
            elif resize_method == "Percentage":
                scale = st.slider("Scale (%)", 10, 200, 100)
                new_width = int(orig_width * scale / 100)
                new_height = int(orig_height * scale / 100)
                st.write(f"New size: {new_width}x{new_height}")
            else:
                preset = st.selectbox("Preset", ["Instagram Square (1080x1080)", "Facebook Cover (828x315)", "Twitter Header (1500x500)"])
                if "Instagram" in preset:
                    new_width, new_height = 1080, 1080
                elif "Facebook" in preset:
                    new_width, new_height = 828, 315
                else:
                    new_width, new_height = 1500, 500

            maintain_aspect = st.checkbox("Maintain aspect ratio", value=True)

            if maintain_aspect and resize_method == "Custom dimensions":
                ratio = orig_width / orig_height
                if new_width / new_height > ratio:
                    new_width = int(new_height * ratio)
                else:
                    new_height = int(new_width / ratio)
                st.write(f"Adjusted size: {new_width}x{new_height}")

        if st.button("Resize Image", type="primary"):
            with st.spinner("Resizing image..."):
                uploaded_file.seek(0)
                resized_data, img_format = resize_image(uploaded_file, new_width, new_height)

                if resized_data:
                    # Show resized image
                    st.subheader("Resized Image")
                    st.image(resized_data, caption=f"Resized to {new_width}x{new_height}")

                    st.success("✅ Image resized successfully!")
                    st.info(f"New file size: {len(resized_data) / 1024:.1f} KB")

                    st.download_button(
                        label="📥 Download Resized Image",
                        data=resized_data,
                        file_name=f"resized_image.{img_format}",
                        mime=f"image/{img_format}"
                    )

def compress_images_interface():
    st.header("🗜️ Image Compressor")

    uploaded_file = st.file_uploader("Choose image file", type=["png", "jpg", "jpeg"], key="compress")

    if uploaded_file is not None:
        # Show original image
        original_size = len(uploaded_file.getvalue())

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Original Image")
            st.image(uploaded_file, caption=f"Size: {original_size / 1024:.1f} KB", width=300)

        with col2:
            st.subheader("Compression Settings")
            quality = st.slider("Compression Quality", 10, 100, 85)
            st.info("Lower quality = smaller file size")

            compression_preset = st.selectbox("Preset", ["Custom", "Web optimized (75%)", "High quality (90%)", "Maximum compression (50%)"])

            if compression_preset != "Custom":
                if "Web optimized" in compression_preset:
                    quality = 75
                elif "High quality" in compression_preset:
                    quality = 90
                else:
                    quality = 50
                st.write(f"Quality set to: {quality}%")

        if st.button("Compress Image", type="primary"):
            with st.spinner("Compressing image..."):
                uploaded_file.seek(0)
                compressed_data = compress_image(uploaded_file, quality)

                if compressed_data:
                    compressed_size = len(compressed_data)
                    compression_ratio = (1 - compressed_size/original_size) * 100

                    st.subheader("Compressed Image")
                    st.image(compressed_data, caption=f"Compressed to {compressed_size / 1024:.1f} KB")

                    # Show compression stats
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Original Size", f"{original_size / 1024:.1f} KB")
                    with col2:
                        st.metric("Compressed Size", f"{compressed_size / 1024:.1f} KB")
                    with col3:
                        st.metric("Space Saved", f"{compression_ratio:.1f}%")

                    st.success("✅ Image compressed successfully!")

                    st.download_button(
                        label="📥 Download Compressed Image",
                        data=compressed_data,
                        file_name="compressed_image.jpg",
                        mime="image/jpeg"
                    )

def ocr_interface():
    st.header("📖 OCR Text Extraction")

    uploaded_file = st.file_uploader("Choose PDF or Image file", type=["pdf", "png", "jpg", "jpeg"], key="ocr")

    if uploaded_file is not None:
        col1, col2 = st.columns(2)

        with col1:
            language = st.selectbox("OCR Language", 
                                  {'English': 'eng', 'Spanish': 'spa', 'French': 'fra', 
                                   'German': 'deu', 'Hindi': 'hin', 'Chinese': 'chi_sim'}.items(),
                                  format_func=lambda x: x[0])
            language_code = language[1]

        with col2:
            preprocess = st.checkbox("Enable image preprocessing", value=True)
            st.info("Preprocessing improves OCR accuracy")

        if st.button("Extract Text", type="primary"):
            if uploaded_file.type == "application/pdf":
                with st.spinner("Performing OCR on PDF..."):
                    extracted_text = perform_ocr_on_pdf(uploaded_file, language_code)

                    if extracted_text:
                        st.success("✅ Text extraction completed!")

                        # Show extracted text
                        full_text = "\n".join(extracted_text)
                        st.subheader("Extracted Text")
                        st.text_area("", full_text, height=400)

                        # Download options
                        col1, col2 = st.columns(2)
                        with col1:
                            st.download_button(
                                "📥 Download as TXT",
                                full_text.encode('utf-8'),
                                "extracted_text.txt",
                                "text/plain"
                            )
                        with col2:
                            # Create simple HTML version
                            html_content = f"<html><body><pre>{full_text}</pre></body></html>"
                            st.download_button(
                                "📥 Download as HTML",
                                html_content.encode('utf-8'),
                                "extracted_text.html",
                                "text/html"
                            )
            else:
                # Handle image OCR
                with st.spinner("Performing OCR on image..."):
                    try:
                        img = Image.open(uploaded_file)
                        text = pytesseract.image_to_string(img, lang=language_code)

                        st.success("✅ Text extraction completed!")
                        st.subheader("Extracted Text")
                        st.text_area("", text, height=300)

                        st.download_button(
                            "📥 Download Text",
                            text.encode('utf-8'),
                            "extracted_text.txt",
                            "text/plain"
                        )
                    except Exception as e:
                        st.error(f"OCR Error: {e}")

def security_interface():
    st.header("🔒 PDF Security")

    uploaded_file = st.file_uploader("Choose PDF file", type="pdf", key="security")

    if uploaded_file is not None:
        security_operation = st.selectbox("Security Operation", 
                                        ["Encrypt PDF", "Decrypt PDF", "Check Security"])

        if security_operation == "Encrypt PDF":
            st.subheader("🔐 Encrypt PDF")

            col1, col2 = st.columns(2)
            with col1:
                user_password = st.text_input("User Password", type="password", 
                                            help="Password required to open the PDF")
            with col2:
                owner_password = st.text_input("Owner Password (Optional)", type="password",
                                             help="Password for full access rights")

            # Security options
            st.subheader("Permissions")
            allow_printing = st.checkbox("Allow printing", value=True)
            allow_copying = st.checkbox("Allow copying text/images", value=False)
            allow_forms = st.checkbox("Allow form filling", value=False)

            if st.button("Encrypt PDF") and user_password:
                with st.spinner("Encrypting PDF..."):
                    encrypted_pdf = encrypt_pdf(uploaded_file.read(), user_password, owner_password)

                    if encrypted_pdf:
                        st.success("✅ PDF encrypted successfully!")
                        st.info("🛡️ Your PDF is now protected with AES-256 encryption")

                        st.download_button(
                            label="📥 Download Encrypted PDF",
                            data=encrypted_pdf,
                            file_name="encrypted_pdf.pdf",
                            mime="application/pdf"
                        )

        elif security_operation == "Decrypt PDF":
            st.subheader("🔓 Decrypt PDF")

            password = st.text_input("Enter Password", type="password")

            if st.button("Decrypt PDF") and password:
                with st.spinner("Decrypting PDF..."):
                    decrypted_pdf = decrypt_pdf(uploaded_file.read(), password)

                    if decrypted_pdf:
                        st.success("✅ PDF decrypted successfully!")

                        st.download_button(
                            label="📥 Download Decrypted PDF",
                            data=decrypted_pdf,
                            file_name="decrypted_pdf.pdf",
                            mime="application/pdf"
                        )

        elif security_operation == "Check Security":
            st.subheader("🔍 Security Analysis")

            try:
                reader = PdfReader(uploaded_file)

                # Basic security info
                col1, col2 = st.columns(2)

                with col1:
                    st.metric("Encrypted", "Yes" if reader.is_encrypted else "No")
                    st.metric("Number of Pages", len(reader.pages))

                with col2:
                    if hasattr(reader, 'metadata') and reader.metadata:
                        creator = reader.metadata.get('/Creator', 'Unknown')
                        st.metric("Creator", creator)

                    file_size = len(uploaded_file.getvalue())
                    st.metric("File Size", f"{file_size / 1024:.1f} KB")

                if reader.is_encrypted:
                    st.warning("🔒 This PDF is password protected")
                else:
                    st.info("🔓 This PDF is not encrypted")

            except Exception as e:
                st.error(f"Error analyzing PDF: {e}")

# Footer
def show_footer():
    st.markdown("---")
    st.markdown(
        """
        <div style='text-align: center; color: #666; padding: 20px;'>
        <p>🔧 Multi-Purpose File Processor | Built with Streamlit</p>
        <p>Features: PDF ↔ Images • OCR • Editing • Security • Compression</p>
        </div>
        """, 
        unsafe_allow_html=True
    )

if __name__ == "__main__":
    main()
    show_footer()

