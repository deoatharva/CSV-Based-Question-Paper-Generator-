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
FONT_REG = os.path.join(BASE_DIR, "DejaVuSans.ttf")
FONT_BOLD = os.path.join(BASE_DIR, "DejaVuSans-Bold.ttf")

# ================= AI =================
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
    return r.json()["choices"][0]["message"]["content"].strip()

# ================= MARKS =================
def marks_per_question(qtype, difficulty):
    if qtype == "Short Answer":
        return {"Easy": 2, "Medium": 3, "Hard": 5}[difficulty]
    if qtype == "Long Answer":
        return {"Easy": 7, "Medium": 8, "Hard": 10}[difficulty]
    return 1

# ================= PROMPT =================
def build_prompt(qtype, topics, difficulty, num_q, marks_q):
    return f"""
Generate ONLY questions.

Rules:
- No headings
- No explanations
- No markdown
- Start exactly as Q1., Q2., etc.
- End each question with ({marks_q} marks)

Question Type: {qtype}
Difficulty: {difficulty}
Topics: {topics}
Number of Questions: {num_q}
"""

# ================= PDF =================
def create_pdf(subject, total_marks, content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    pdf.add_font("Reg", "", FONT_REG, uni=True)
    pdf.add_font("Bold", "", FONT_BOLD, uni=True)

    width = pdf.w - 2 * pdf.l_margin

    # Header
    pdf.set_font("Bold", size=14)
    pdf.cell(0, 10, f"Subject : {subject}", ln=False)
    pdf.cell(0, 10, f"Total Marks : {total_marks}", ln=True, align="R")
    pdf.ln(8)

    pdf.set_font("Reg", size=12)

    for line in content.split("\n"):
        if not line.strip():
            pdf.ln(4)
            continue

        wrapped = textwrap.wrap(line, width=90)
        for w in wrapped:
            pdf.multi_cell(width, 8, w)

    temp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    pdf.output(temp.name)
    return temp.name

# ================= UI =================
st.title("📝 Question Paper Generator")

subject = st.text_input("Subject Name")
file = st.file_uploader("Upload CSV (unit, topic)", type="csv")
difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])

mcq = st.checkbox("MCQ")
short = st.checkbox("Short Answer")
long = st.checkbox("Long Answer")

optional = st.checkbox("Add Optional Questions (Choice Based)")
total_marks = st.number_input("Total Marks", min_value=20, step=10)

# ================= GENERATE =================
if st.button("Generate"):

    if not subject or not file:
        st.error("Missing inputs")
        st.stop()

    df = pd.read_csv(file)
    topics = ", ".join(df["topic"].tolist())

    paper = ""
    section = ord("A")
    final_marks = total_marks

    for qtype in ["MCQ", "Short Answer", "Long Answer"]:
        if (qtype == "MCQ" and not mcq) or \
           (qtype == "Short Answer" and not short) or \
           (qtype == "Long Answer" and not long):
            continue

        marks_q = marks_per_question(qtype, difficulty)
        base_q = total_marks // marks_q
        extra = 2 if optional else 0
        total_q = base_q + extra

        paper += f"\nSECTION {chr(section)} – {qtype}\n"
        if optional:
            paper += f"Answer any {base_q} questions.\n\n"

        response = generate_ai(
            build_prompt(qtype, topics, difficulty, total_q, marks_q)
        )

        paper += response + "\n"
        section += 1

    st.text(paper)

    pdf = create_pdf(subject, final_marks, paper)
    with open(pdf, "rb") as f:
        st.download_button("⬇ Download PDF", f, "Question_Paper.pdf", "application/pdf")
