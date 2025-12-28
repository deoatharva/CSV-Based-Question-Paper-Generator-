import streamlit as st
import pandas as pd
import requests
from fpdf import FPDF
import tempfile
import textwrap
import os

# ================= CONFIG =================
API_KEY = st.secrets["GROQ_API_KEY"]
API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"

BASE_DIR = os.path.dirname(__file__)
FONT_REGULAR = os.path.join(BASE_DIR, "DejaVuSans.ttf")
FONT_BOLD = os.path.join(BASE_DIR, "DejaVuSans-Bold.ttf")

# ================= AI CALL =================
def generate_ai(prompt):
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}]
    }

    r = requests.post(API_URL, headers=headers, json=payload, timeout=60)
    return r.json()["choices"][0]["message"]["content"]

# ================= STRICT PROMPT =================
def build_prompt(qtype, topics, difficulty, num_questions, marks_per_q, optional):
    return f"""
You are generating a university examination question paper.

Rules:
- Output ONLY questions
- NO headings, NO explanations
- NO markdown, NO ** symbols
- NO topic names
- Start every question strictly as Q1., Q2., etc.

Question Type: {qtype}
Difficulty: {difficulty}
Topics: {topics}
Number of Questions: {num_questions}
Marks per Question: {marks_per_q}
{"Include optional questions using OR." if optional else ""}
"""

# ================= PDF =================
def create_pdf(subject, total_marks, content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.add_font("DejaVu", "", FONT_REGULAR, uni=True)
    pdf.add_font("DejaVuBold", "", FONT_BOLD, uni=True)

    page_width = pdf.w - 2 * pdf.l_margin

    # Header
    pdf.set_font("DejaVuBold", size=14)
    pdf.cell(0, 10, f"Subject : {subject}", ln=False)
    pdf.cell(0, 10, f"Total Marks : {total_marks}", ln=True, align="R")
    pdf.ln(8)

    # Content
    pdf.set_font("DejaVu", size=12)

    for para in content.split("\n"):
        para = para.strip()
        if not para:
            pdf.ln(4)
            continue

        wrapped = textwrap.wrap(para, width=95)
        for line in wrapped:
            pdf.multi_cell(page_width, 8, line)

    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf.output(temp.name)
    return temp.name

# ================= UI =================
st.title("📝 Question Paper Generator")

subject = st.text_input("Subject Name")
uploaded_file = st.file_uploader("Upload Syllabus CSV", type=["csv"])

difficulty = st.selectbox("Difficulty Level", ["Easy", "Medium", "Hard"])

paper_mode = st.radio(
    "Paper Mode",
    ["Entire Syllabus", "Unit-wise"]
)

st.subheader("Question Types")
mcq = st.checkbox("MCQ")
short_ans = st.checkbox("Short Answer")
long_ans = st.checkbox("Long Answer")

optional = st.checkbox("Add Optional (OR) Questions")

if paper_mode == "Entire Syllabus":
    total_marks = st.number_input("Total Marks", min_value=10, step=10)
else:
    unit_marks = st.number_input("Marks per Unit", min_value=10, step=5)

# ================= GENERATE =================
if st.button("Generate Question Paper"):

    if not subject or uploaded_file is None:
        st.error("Subject name and CSV file are required")
        st.stop()

    if not (mcq or short_ans or long_ans):
        st.error("Select at least one question type")
        st.stop()

    df = pd.read_csv(uploaded_file)

    if not {"unit", "topic"}.issubset(df.columns):
        st.error("CSV must have unit and topic columns")
        st.stop()

    paper = ""
    section_letter = ord("A")
    topics_all = ", ".join(df["topic"].tolist())

    selected_sections = []
    if mcq:
        selected_sections.append("MCQ")
    if short_ans:
        selected_sections.append("Short Answer")
    if long_ans:
        selected_sections.append("Long Answer")

    # ===== ENTIRE SYLLABUS =====
    if paper_mode == "Entire Syllabus":
        final_marks = total_marks

        for sec in selected_sections:
            paper += f"\nSECTION {chr(section_letter)} – {sec}\n\n"

            if sec == "Long Answer":
                num_q = 2
                marks_per_q = total_marks // num_q
            elif sec == "Short Answer":
                num_q = 5
                marks_per_q = total_marks // num_q
            else:  # MCQ
                num_q = total_marks
                marks_per_q = 1

            response = generate_ai(
                build_prompt(
                    sec,
                    topics_all,
                    difficulty,
                    num_q,
                    marks_per_q,
                    optional
                )
            )

            paper += response.strip() + "\n"
            section_letter += 1

    # ===== UNIT WISE =====
    else:
        final_marks = unit_marks * df["unit"].nunique()

        for unit, unit_df in df.groupby("unit"):
            paper += f"\n{unit}\n\n"
            topics = ", ".join(unit_df["topic"].tolist())
            section_letter = ord("A")

            for sec in selected_sections:
                paper += f"SECTION {chr(section_letter)} – {sec}\n\n"

                num_q = 2 if sec == "Long Answer" else 5
                marks_per_q = unit_marks // num_q

                response = generate_ai(
                    build_prompt(
                        sec,
                        topics,
                        difficulty,
                        num_q,
                        marks_per_q,
                        optional
                    )
                )

                paper += response.strip() + "\n"
                section_letter += 1

    # Show output
    st.subheader("Generated Question Paper")
    st.text(paper)

    # PDF
    pdf_path = create_pdf(subject, final_marks, paper)

    with open(pdf_path, "rb") as f:
        st.download_button(
            "⬇ Download Question Paper (PDF)",
            data=f,
            file_name="Question_Paper.pdf",
            mime="application/pdf"
        )
