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
st.markdown("### 📝 Question Paper Details")

title = st.text_input("Question Paper Title *")
time = st.text_input("Time Duration * (e.g. 3 Hours)")
instructions = st.text_area("Instructions (Optional)")

if not title or not time:
    st.warning("⚠️ Title and Time are required")

# ---------------- CSV UPLOAD ----------------
uploaded_file = st.file_uploader(
    "Upload Question Bank CSV",
    type=["csv"]
)

# ---------------- CSV PARSER ----------------
def parse_csv(file):
    df = pd.read_csv(file)

    if not {"Unit", "Question"}.issubset(df.columns):
        st.error("CSV must contain at least 'Unit' and 'Question'")
        return pd.DataFrame()

    df.fillna("", inplace=True)
    return df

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

    total_marks = sum(int(q["Marks"]) for s in sections for q in s["Questions"])
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 50, height - 75, f"Total Marks: {total_marks}")

    y -= 20

    q_global = 1
    for sec in sections:
        if y < 120:
            c.showPage()
            y = height - 80

        c.setFont("Helvetica-Bold", 13)
        c.drawString(x, y, sec["Section"])
        y -= 20

        c.setFont("Helvetica", 11)
        for q in sec["Questions"]:
            text = f"Q{q_global}. {q['Question']} ({q['Marks']} Marks)"
            c.drawString(x, y, text)
            y -= 15

            if q["Options"]:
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

        # -------- MODE --------
        st.markdown("### ⚙️ Question Arrangement Mode")
        mode = st.radio(
            "Select Mode",
            ["All Questions Together (Default)", "Unit-wise Separation"]
        )

        # -------- SECTIONS --------
        st.markdown("### 📚 Sections")
        section_count = st.number_input(
            "Number of Sections",
            min_value=1,
            max_value=10,
            value=len(df["Unit"].unique()) if mode == "Unit-wise Separation" else 1
        )

        sections = []
        for i in range(section_count):
            sec_name = st.text_input(
                f"Section {i+1} Name",
                value=f"Section {chr(65+i)}"
            )
            sections.append({"Section": sec_name, "Questions": []})

        # -------- QUESTION PREVIEW TABLE --------
        st.markdown("### 🧾 Question Selection & Preview")

        q_no = 1
        for idx, row in df.iterrows():
            with st.container():
                cols = st.columns([0.05, 0.1, 0.55, 0.15, 0.15])

                include = cols[0].checkbox("", key=f"inc_{idx}")
                cols[1].write(q_no)

                # Question + Options
                question_text = row["Question"]
                options = []
                for opt in ["OptionA", "OptionB", "OptionC", "OptionD"]:
                    if opt in df.columns and row[opt]:
                        options.append(f"{chr(65+len(options))}. {row[opt]}")

                display_q = question_text
                if options:
                    display_q += "\n" + "\n".join(options)

                cols[2].markdown(display_q)

                sec_idx = cols[3].selectbox(
                    "Section",
                    range(section_count),
                    format_func=lambda x: sections[x]["Section"],
                    key=f"sec_{idx}"
                )

                marks = cols[4].text_input(
                    "Marks",
                    key=f"marks_{idx}"
                )

                if include and marks.isdigit():
                    sections[sec_idx]["Questions"].append({
                        "Question": question_text,
                        "Options": options,
                        "Marks": marks
                    })

                q_no += 1

        # -------- GENERATE --------
        if st.button("📄 Generate Question Paper"):
            final_sections = [s for s in sections if s["Questions"]]

            if not final_sections:
                st.error("❌ No questions selected")
            elif not title or not time:
                st.error("❌ Title and Time are required")
            else:
                pdf = generate_pdf(final_sections)

                st.download_button(
                    "📥 Download Question Paper PDF",
                    data=pdf,
                    file_name="Question_Paper.pdf",
                    mime="application/pdf"
                )

else:
    st.info("👆 Upload a Question Bank CSV to start")
