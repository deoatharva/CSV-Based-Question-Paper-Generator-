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

st.title("📄 Smart Question Paper Generator (CSV Based)")
st.write("Upload your **Question Bank CSV file**")

# ---------------- CSV UPLOAD ----------------
uploaded_file = st.file_uploader(
    "Upload Question Bank (CSV)",
    type=["csv"]
)

# ---------------- CSV PARSER ----------------
def parse_csv(file):
    df = pd.read_csv(file)

    if not {"Unit", "Question"}.issubset(df.columns):
        st.error("❌ CSV must contain 'Unit' and 'Question' columns")
        return []

    units_data = []
    for unit, group in df.groupby("Unit"):
        questions = group["Question"].dropna().tolist()
        units_data.append({
            "Unit": unit,
            "Questions": questions
        })

    return units_data

# ---------------- PDF GENERATION ----------------
def generate_pdf(selected_units):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    x_margin, y = 50, height - 50

    total_marks = sum(
        int(q["Marks"]) for unit in selected_units
        for q in unit["Questions"] if q["Marks"].isdigit()
    )

    # Title
    c.setFont("Helvetica-Bold", 16)
    c.drawString(x_margin, y, "Question Paper")
    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(width - 50, y, f"Total Marks: {total_marks}")
    y -= 40

    for unit in selected_units:
        unit_marks = sum(
            int(q["Marks"]) for q in unit["Questions"] if q["Marks"].isdigit()
        )

        if y < 100:
            c.showPage()
            y = height - 80

        # Section heading
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x_margin, y, "Answer the following:")
        c.drawRightString(width - 50, y, f"{unit_marks} Marks")
        y -= 25

        c.setFont("Helvetica", 11)
        q_no = 1
        for q in unit["Questions"]:
            text = f"Q{q_no}. {q['Question']} ({q['Marks']} Marks)"

            if y < 80:
                c.showPage()
                y = height - 80
                c.setFont("Helvetica-Bold", 13)
                c.drawString(x_margin, y, "Answer the following:")
                c.drawRightString(width - 50, y, f"{unit_marks} Marks")
                y -= 25
                c.setFont("Helvetica", 11)

            c.drawString(x_margin, y, text)
            y -= 18
            q_no += 1

        y -= 20

    c.save()
    pdf_data = buffer.getvalue()
    buffer.close()
    return pdf_data

# ---------------- MAIN APP ----------------
if uploaded_file is not None:
    units_data = parse_csv(uploaded_file)

    if units_data:
        st.success(f"✅ {len(units_data)} Units Loaded Successfully!")

        st.write("### ✏️ Select Questions & Assign Marks")

        selected_units = []

        for u_idx, unit in enumerate(units_data):
            st.markdown(f"#### 🧩 {unit['Unit']}")
            selected_questions = []

            for q_idx, question in enumerate(unit["Questions"]):
                cols = st.columns([0.05, 0.75, 0.2])

                with cols[0]:
                    select = st.checkbox(
                        "",
                        key=f"chk_{u_idx}_{q_idx}"
                    )

                with cols[1]:
                    st.markdown(question)

                with cols[2]:
                    marks = st.text_input(
                        "Marks",
                        key=f"marks_{u_idx}_{q_idx}"
                    )

                if select:
                    selected_questions.append({
                        "Question": question,
                        "Marks": marks
                    })

            if selected_questions:
                selected_units.append({
                    "Unit": unit["Unit"],
                    "Questions": selected_questions
                })

        if st.button("📄 Generate Question Paper"):
            if not selected_units:
                st.warning("⚠️ Please select at least one question.")
            else:
                total_marks = sum(
                    int(q["Marks"]) for unit in selected_units
                    for q in unit["Questions"] if q["Marks"].isdigit()
                )

                st.markdown("## 📘 Question Paper")
                st.markdown(
                    f"<div style='text-align:right;font-weight:bold;'>Total Marks: {total_marks}</div>",
                    unsafe_allow_html=True
                )
                st.markdown("---")

                for unit in selected_units:
                    unit_marks = sum(
                        int(q["Marks"]) for q in unit["Questions"] if q["Marks"].isdigit()
                    )

                    st.markdown(
                        f"<div style='display:flex;justify-content:space-between;font-weight:bold;'>"
                        f"<span>Answer the following:</span>"
                        f"<span>{unit_marks} Marks</span></div>",
                        unsafe_allow_html=True
                    )

                    q_no = 1
                    for q in unit["Questions"]:
                        st.markdown(
                            f"**Q{q_no}. {q['Question']} ({q['Marks']} Marks)**"
                        )
                        q_no += 1

                    st.markdown("---")

                pdf_data = generate_pdf(selected_units)

                st.download_button(
                    "📥 Download Question Paper (PDF)",
                    data=pdf_data,
                    file_name="Question_Paper.pdf",
                    mime="application/pdf"
                )

else:
    st.info("👆 Upload a Question Bank CSV to begin")

# ---------------- CSV TEMPLATE DOWNLOAD ----------------
st.markdown("---")
st.write("### 📥 Download CSV Template")

template_df = pd.DataFrame({
    "Unit": ["Unit 1", "Unit 1", "Unit 2"],
    "Question": [
        "Explain data mining",
        "Explain data reduction techniques",
        "Explain decision tree induction"
    ]
})

st.download_button(
    "⬇️ Download CSV Template",
    template_df.to_csv(index=False),
    file_name="question_bank_template.csv",
    mime="text/csv"
)

