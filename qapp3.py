import streamlit as st
import pandas as pd
import requests
from fpdf import FPDF
import math
import tempfile

# ===== CONFIG =====
API_KEY = st.secrets["GROQ_API_KEY"]
API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"

# ===== FUNCTIONS =====
def call_groq(prompt):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}]
    }
    r = requests.post(API_URL, headers=headers, json=payload)
    return r.json()["choices"][0]["message"]["content"]

def create_pdf(subject, total_marks, content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    # Header
    pdf.cell(140, 10, subject)
    pdf.cell(50, 10, f"Total Marks: {total_marks}", ln=True)
    pdf.ln(5)

    for line in content.split("\n"):
        pdf.multi_cell(0, 8, line)

    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf.output(temp_file.name)
    return temp_file.name

# ===== UI =====
st.title("📝 Question Paper Generator")

subject = st.text_input("Enter Subject Name")
uploaded_file = st.file_uploader("Upload Syllabus CSV", type=["csv"])

difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

paper_mode = st.radio(
    "Paper Generation Mode",
    ["Entire Syllabus", "Unit / Section Wise"]
)

# Question options
st.subheader("Question Types")
mcq = st.checkbox("MCQ")
short_ans = st.checkbox("Short Answer")
long_ans = st.checkbox("Long Answer")
optional = st.checkbox("Add Optional Questions")

if paper_mode == "Entire Syllabus":
    total_marks = st.number_input("Total Marks", min_value=20, step=10)
else:
    section_marks = st.number_input("Marks per Unit", min_value=10, step=5)

# ===== GENERATE =====
if st.button("Generate Question Paper"):

    if not subject or uploaded_file is None:
        st.error("Subject name and CSV file required")
        st.stop()

    df = pd.read_csv(uploaded_file)

    if not {"unit", "topic"}.issubset(df.columns):
        st.error("CSV must have columns: unit, topic")
        st.stop()

    paper_text = ""

    def section_prompt(section, qtype, marks, topics):
        return f"""
        Create {difficulty} level {qtype} questions.
        Section: {section}
        Marks: {marks}
        Topics: {topics}
        {'Add optional questions.' if optional else ''}
        Number questions clearly.
        """

    # ===== ENTIRE SYLLABUS =====
    if paper_mode == "Entire Syllabus":
        topics = ", ".join(df["topic"].tolist())

        if mcq:
            paper_text += "\nSECTION A (MCQ)\n"
            paper_text += call_groq(section_prompt("A", "MCQ", total_marks//4, topics))

        if short_ans:
            paper_text += "\n\nSECTION B (Short Answer)\n"
            paper_text += call_groq(section_prompt("B", "Short Answer", total_marks//3, topics))

        if long_ans:
            paper_text += "\n\nSECTION C (Long Answer)\n"
            paper_text += call_groq(section_prompt("C", "Long Answer", total_marks//2, topics))

        final_marks = total_marks

    # ===== UNIT WISE =====
    else:
        final_marks = section_marks * df["unit"].nunique()

        for unit, unit_df in df.groupby("unit"):
            topics = ", ".join(unit_df["topic"].tolist())
            paper_text += f"\n\n{unit}\n"

            if mcq:
                paper_text += call_groq(section_prompt("MCQ", "MCQ", section_marks//3, topics))
            if short_ans:
                paper_text += call_groq(section_prompt("Short", "Short Answer", section_marks//3, topics))
            if long_ans:
                paper_text += call_groq(section_prompt("Long", "Long Answer", section_marks//3, topics))

    # ===== DISPLAY =====
    st.subheader("📄 Question Paper")
    st.text(paper_text)

    # ===== PDF =====
    pdf_path = create_pdf(subject, final_marks, paper_text)

    with open(pdf_path, "rb") as f:
        st.download_button(
            label="⬇ Download Question Paper (PDF)",
            data=f,
            file_name="Question_Paper.pdf",
            mime="application/pdf"
        )
