import streamlit as st
import pandas as pd
import requests
from fpdf import FPDF
import tempfile
import textwrap

# ================= CONFIG =================
API_KEY = st.secrets["GROQ_API_KEY"]
API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"

# ================= GROQ CALL =================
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

# ================= PDF FIXED =================
def create_pdf(subject, total_marks, content):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # ---- ADD UNICODE FONT ----
    pdf.add_font("DejaVu", "", "DejaVuSans.ttf", uni=True)
    pdf.set_font("DejaVu", size=12)

    # Header
    pdf.cell(0, 10, subject, ln=False)
    pdf.cell(0, 10, f"Total Marks: {total_marks}", ln=True, align="R")
    pdf.ln(6)

    page_width = pdf.w - 2 * pdf.l_margin

    for para in content.split("\n"):
        if para.strip() == "":
            pdf.ln(4)
            continue

        wrapped = textwrap.wrap(
            para,
            width=90,
            break_long_words=True,
            break_on_hyphens=False
        )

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
    ["Entire Syllabus", "Unit / Section Wise"]
)

st.subheader("Question Types")
mcq = st.checkbox("MCQ")
short_ans = st.checkbox("Short Answer")
long_ans = st.checkbox("Long Answer")
optional = st.checkbox("Add Optional Questions")

if paper_mode == "Entire Syllabus":
    total_marks = st.number_input("Total Marks", min_value=20, step=10)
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
        st.error("CSV must contain columns: unit, topic")
        st.stop()

    paper = ""

    def build_prompt(qtype, marks, topics):
        return f"""
        Generate {difficulty} level {qtype} questions.
        Marks: {marks}
        Topics: {topics}
        {"Include optional questions using OR." if optional else ""}
        Format with numbering only.
        """

    # ===== ENTIRE SYLLABUS =====
    if paper_mode == "Entire Syllabus":
        topics = ", ".join(df["topic"].tolist())
        final_marks = total_marks

        if mcq:
            paper += "\nSECTION A – MCQ\n"
            paper += generate_ai(build_prompt("MCQ", total_marks//4, topics))

        if short_ans:
            paper += "\n\nSECTION B – SHORT ANSWER\n"
            paper += generate_ai(build_prompt("Short Answer", total_marks//3, topics))

        if long_ans:
            paper += "\n\nSECTION C – LONG ANSWER\n"
            paper += generate_ai(build_prompt("Long Answer", total_marks//2, topics))

    # ===== UNIT WISE =====
    else:
        final_marks = unit_marks * df["unit"].nunique()

        for unit, unit_df in df.groupby("unit"):
            topics = ", ".join(unit_df["topic"].tolist())
            paper += f"\n\n{unit}\n"

            if mcq:
                paper += generate_ai(build_prompt("MCQ", unit_marks//3, topics))
            if short_ans:
                paper += generate_ai(build_prompt("Short Answer", unit_marks//3, topics))
            if long_ans:
                paper += generate_ai(build_prompt("Long Answer", unit_marks//3, topics))

    # ===== SHOW PAPER =====
    st.subheader("📄 Generated Question Paper")
    st.text(paper)

    # ===== PDF =====
    pdf_path = create_pdf(subject, final_marks, paper)

    with open(pdf_path, "rb") as f:
        st.download_button(
            "⬇ Download Question Paper (PDF)",
            data=f,
            file_name="Question_Paper.pdf",
            mime="application/pdf"
        )
