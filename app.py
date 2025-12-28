import streamlit as st
import pdfplumber
import docx
import re
import io
from fpdf import FPDF
import tempfile
import fitz
from PIL import Image
import pytesseract

# ---------------------------------------------------------
# Text Extraction Function (handles text & scanned PDFs)
# ---------------------------------------------------------
def extract_text_from_pdf(file):
    text = ""

    try:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
    except Exception:
        pass

    # OCR fallback if no text found
    if not text.strip():
        st.warning("No text detected, trying OCR... (may take a few seconds)")
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(file.getbuffer())
            tmp_path = tmp.name

        doc = fitz.open(tmp_path)
        for page_num in range(len(doc)):
            page = doc.load_page(page_num)
            pix = page.get_pixmap()
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            text += pytesseract.image_to_string(img)

    text = re.sub(r'\s+', ' ', text)
    return text.strip()

# ---------------------------------------------------------
# Question Detection Function
# ---------------------------------------------------------
def extract_questions(text):
    # Handles Q1., 1), 1:, etc.
    pattern = r'(?:^|\n)(?:Q?\s*[-–]?\s*\d+[\).:>]?)\s*(.+?)(?=(?:\nQ?\s*[-–]?\s*\d+[\).:>]?|$))'
    questions = re.findall(pattern, text, flags=re.DOTALL)
    cleaned = [q.strip().replace('\n', ' ') for q in questions if len(q.strip()) > 3]
    return cleaned

# ---------------------------------------------------------
# PDF Generation
# ---------------------------------------------------------
def generate_pdf(questions_with_marks):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("Arial", size=12)

    total_marks = sum(q[1] for q in questions_with_marks)
    pdf.cell(0, 10, txt=f"Question Paper (Total Marks: {total_marks})", ln=True, align='C')
    pdf.ln(10)

    for i, (question, marks) in enumerate(questions_with_marks, 1):
        pdf.multi_cell(0, 10, f"Q{i}. {question.strip()}  ({marks} marks)")
        pdf.ln(5)

    pdf_buffer = io.BytesIO()
    pdf.output(pdf_buffer, 'S')
    pdf_buffer.seek(0)
    return pdf_buffer

# ---------------------------------------------------------
# Streamlit App UI
# ---------------------------------------------------------
st.set_page_config(page_title="Question Paper Generator", layout="wide")
st.title("📝 Smart Question Paper Generator")

if "stage" not in st.session_state:
    st.session_state.stage = "upload"
if "selected_questions" not in st.session_state:
    st.session_state.selected_questions = []
if "marks_list" not in st.session_state:
    st.session_state.marks_list = []

# ---------------------------------------------------------
# Stage 1: Upload PDF
# ---------------------------------------------------------
if st.session_state.stage == "upload":
    uploaded_file = st.file_uploader("Upload your Question Bank (.pdf only)", type=["pdf"])

    if uploaded_file:
        text = extract_text_from_pdf(uploaded_file)
        questions = extract_questions(text)

        if not questions:
            st.error("No questions detected. Try uploading a clearer PDF.")
        else:
            st.session_state.questions = questions
            st.session_state.stage = "select"
            st.experimental_rerun()

# ---------------------------------------------------------
# Stage 2: Select Questions and Marks
# ---------------------------------------------------------
elif st.session_state.stage == "select":
    st.subheader("📋 Select Questions for the Paper")
    questions = st.session_state.questions

    selected_questions = []
    marks_list = []

    total_marks = 0
    for i, q in enumerate(questions):
        col1, col2 = st.columns([6, 1])
        with col1:
            select = st.checkbox(q, key=f"q_{i}")
        with col2:
            marks = st.number_input("Marks", min_value=1, max_value=50, value=5, key=f"m_{i}")
        if select:
            selected_questions.append(q)
            marks_list.append(marks)
            total_marks += marks

    st.markdown(f"### 🧮 Total Marks: **{total_marks}**")

    colA, colB = st.columns(2)
    with colA:
        if st.button("✅ Submit and Preview"):
            if not selected_questions:
                st.warning("Select at least one question.")
            else:
                st.session_state.selected_questions = selected_questions
                st.session_state.marks_list = marks_list
                st.session_state.stage = "preview"
                st.experimental_rerun()

    with colB:
        if st.button("🔄 Reset"):
            for i in range(len(questions)):
                st.session_state[f"q_{i}"] = False
            st.experimental_rerun()

# ---------------------------------------------------------
# Stage 3: Preview and Download
# ---------------------------------------------------------
elif st.session_state.stage == "preview":
    st.subheader("👁️ Preview Question Paper")

    q_with_marks = list(zip(st.session_state.selected_questions, st.session_state.marks_list))
    pdf_buffer = generate_pdf(q_with_marks)

    total_marks = sum(st.session_state.marks_list)
    st.markdown(f"### 🧮 Total Marks: **{total_marks}**")

    st.download_button(
        label="⬇️ Download PDF",
        data=pdf_buffer,
        file_name="question_paper.pdf",
        mime="application/pdf"
    )

    st.info("Scroll below to view how the Question Paper will look 👇")

    # Inline preview
    st.download_button(
        label="📄 View PDF in Browser (Right click → Open in new tab)",
        data=pdf_buffer,
        file_name="question_paper_preview.pdf",
        mime="application/pdf"
    )

    if st.button("🔙 Go Back & Edit"):
        st.session_state.stage = "select"
        st.experimental_rerun()