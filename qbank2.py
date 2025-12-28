import streamlit as st
import pandas as pd
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Question Paper Generator",
    page_icon="📄",
    layout="wide"
)

st.title("📄 Smart Question Paper Generator")

# ---------------- BASIC DETAILS ----------------
st.markdown("## 📝 Question Paper Details")

title = st.text_input("Question Paper Title *")
time = st.text_input("Time Duration * (e.g. 3 Hours)")
instructions = st.text_area("Instructions (Optional)")

if not title or not time:
    st.warning("⚠️ Title and Time are required to generate paper")

# ---------------- CSV UPLOAD ----------------
uploaded_file = st.file_uploader(
    "Upload Question Bank CSV",
    type=["csv"]
)

# ---------------- CSV PARSER ----------------
def parse_csv(file):
    df = pd.read_csv(file)
    if not {"Unit", "Question"}.issubset(df.columns):
        st.error("CSV must contain 'Unit' and 'Question'")
        return pd.DataFrame()
    df.fillna("", inplace=True)
    return df

# ---------------- MARK DISTRIBUTION ----------------
def distribute_marks(section):
    if not section["TotalMarks"].isdigit():
        return

    questions = section["Questions"]
    total = int(section["TotalMarks"])
    n = len(questions)

    if n == 0:
        return

    base = total // n
    rem = total % n

    for i, q in enumerate(questions):
        q["Marks"] = base + (1 if i < rem else 0)

# ---------------- PDF GENERATION ----------------
def generate_pdf(sections):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    x, y = 50, height - 50

    # Header
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width / 2, y, title)
    y -= 25

    c.setFont("Helvetica", 11)
    c.drawString(x, y, f"Time: {time}")
    y -= 20

    if instructions:
        c.drawString(x, y, "Instructions:")
        y -= 15
        for line in instructions.split("\n"):
            c.drawString(x + 15, y, line)
            y -= 14
        y -= 10

    q_global = 1

    for sec in sections:
        if y < 120:
            c.showPage()
            y = height - 80

        # Section Marks
        if sec["AnswerAny"] > 0:
            section_marks = sec["AnswerAny"] * sec["Questions"][0]["Marks"]
            heading = f"{sec['Section']} (Answer ANY {sec['AnswerAny']})"
        else:
            section_marks = sum(q["Marks"] for q in sec["Questions"])
            heading = sec["Section"]

        c.setFont("Helvetica-Bold", 13)
        c.drawString(x, y, heading)
        c.drawRightString(width - 50, y, f"{section_marks} Marks")
        y -= 20

        c.setFont("Helvetica", 11)

        for q in sec["Questions"]:
            c.drawString(x, y, f"Q{q_global}. {q['Question']} ({q['Marks']} Marks)")
            y -= 15

            for opt in q["Options"]:
                c.drawString(x + 20, y, opt)
                y -= 13

            y -= 8
            q_global += 1

    c.save()
    pdf = buffer.getvalue()
    buffer.close()
    return pdf

# ---------------- MAIN APP ----------------
if uploaded_file:
    df = parse_csv(uploaded_file)

    if not df.empty:
        st.success("✅ Question Bank Loaded")

        st.markdown("## ⚙️ Arrangement Mode")
        mode = st.radio(
            "Select Question Arrangement",
            ["All Questions Together", "Unit-wise Separation"]
        )

        # Sections
        st.markdown("## 📚 Sections")
        section_count = st.number_input(
            "Number of Sections",
            min_value=1,
            max_value=10,
            value=len(df["Unit"].unique()) if mode == "Unit-wise Separation" else 1
        )

        sections = []
        for i in range(section_count):
            st.markdown(f"### Section {chr(65+i)} Settings")

            sec_name = st.text_input(
                "Section Name",
                value=f"Section {chr(65+i)}",
                key=f"sec_name_{i}"
            )

            answer_any = st.number_input(
                "Answer ANY (0 = compulsory)",
                min_value=0,
                value=0,
                key=f"any_{i}"
            )

            total_marks = st.text_input(
                "Section Total Marks (optional)",
                key=f"total_{i}"
            )

            sections.append({
                "Section": sec_name,
                "AnswerAny": answer_any,
                "TotalMarks": total_marks,
                "Questions": []
            })

        # ---------------- QUESTION TABLE ----------------
        st.markdown("## 🧾 Question Selection")

        q_no = 1
        for idx, row in df.iterrows():
            cols = st.columns([0.05, 0.08, 0.55, 0.15, 0.12])

            include = cols[0].checkbox("", key=f"inc_{idx}")
            cols[1].write(q_no)

            options = []
            for opt in ["OptionA", "OptionB", "OptionC", "OptionD"]:
                if opt in df.columns and row[opt]:
                    options.append(f"{chr(65+len(options))}. {row[opt]}")

            q_text = row["Question"]
            if options:
                q_text += "\n" + "\n".join(options)

            cols[2].markdown(q_text)

            sec_idx = cols[3].selectbox(
                "Section",
                range(section_count),
                format_func=lambda x: sections[x]["Section"],
                key=f"sec_{idx}"
            )

            marks = cols[4].text_input("Marks", key=f"marks_{idx}")

            if include:
                sections[sec_idx]["Questions"].append({
                    "Question": row["Question"],
                    "Options": options,
                    "Marks": int(marks) if marks.isdigit() else 0
                })

            q_no += 1

        # ---------------- GENERATE ----------------
        if st.button("📄 Generate Question Paper"):
            final_sections = [s for s in sections if s["Questions"]]

            if not final_sections:
                st.error("❌ No questions selected")
            elif not title or not time:
                st.error("❌ Title and Time are required")
            else:
                for sec in final_sections:
                    distribute_marks(sec)

                pdf = generate_pdf(final_sections)

                st.download_button(
                    "📥 Download Question Paper PDF",
                    data=pdf,
                    file_name="Question_Paper.pdf",
                    mime="application/pdf"
                )

else:
    st.info("👆 Upload a Question Bank CSV to begin")
