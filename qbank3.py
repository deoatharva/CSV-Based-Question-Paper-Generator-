import streamlit as st
import pandas as pd
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# ---------------- CONFIG ----------------
st.set_page_config("Question Paper Generator", "📄", "wide")
st.title("📄 Smart Question Paper Generator")

# ---------------- BASIC DETAILS ----------------
st.markdown("## 📝 Paper Details")
title = st.text_input("Question Paper Title *")
time = st.text_input("Time Duration *")
instructions = st.text_area("Instructions (Optional)")

# ---------------- MODE ----------------
st.markdown("## ⚙️ Question Arrangement")
mode = st.radio(
    "Select Mode",
    ["All Questions Together", "Unit / Section Wise"]
)

# ---------------- GLOBAL TOTAL MARKS ----------------
global_total_marks = None
if mode == "All Questions Together":
    global_total_marks = st.number_input(
        "Total Marks *",
        min_value=1,
        step=1
    )

# ---------------- CSV UPLOAD ----------------
uploaded_file = st.file_uploader("Upload Question Bank CSV", type=["csv"])

def parse_csv(file):
    df = pd.read_csv(file)
    if not {"Unit", "Question"}.issubset(df.columns):
        st.error("CSV must contain Unit and Question columns")
        return pd.DataFrame()
    df.fillna("", inplace=True)
    return df

# ---------------- MARK DISTRIBUTION ----------------
def distribute(total, questions):
    n = len(questions)
    base = total // n
    rem = total % n
    for i, q in enumerate(questions):
        q["Marks"] = base + (1 if i < rem else 0)

# ---------------- PDF ----------------
def generate_pdf(sections):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    x, y = 50, h - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(w / 2, y, title)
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

    qno = 1
    for sec in sections:
        if y < 120:
            c.showPage()
            y = h - 80

        if sec["AnswerAny"] > 0:
            sec_marks = sec["AnswerAny"] * sec["Questions"][0]["Marks"]
            header = f"{sec['Name']} (Answer ANY {sec['AnswerAny']})"
        else:
            sec_marks = sum(q["Marks"] for q in sec["Questions"])
            header = sec["Name"]

        c.setFont("Helvetica-Bold", 13)
        c.drawString(x, y, header)
        c.drawRightString(w - 50, y, f"{sec_marks} Marks")
        y -= 20

        c.setFont("Helvetica", 11)
        for q in sec["Questions"]:
            c.drawString(x, y, f"Q{qno}. {q['Text']} ({q['Marks']} Marks)")
            y -= 15
            for opt in q["Options"]:
                c.drawString(x + 20, y, opt)
                y -= 13
            y -= 5
            qno += 1

    c.save()
    return buf.getvalue()

# ---------------- MAIN ----------------
if uploaded_file:
    df = parse_csv(uploaded_file)
    if not df.empty:
        st.success("✅ CSV Loaded")

        sections = []

        # ---------- SECTION SETTINGS ----------
        if mode == "Unit / Section Wise":
            st.markdown("## 📚 Sections")
            sec_count = st.number_input("Number of Sections", 1, 10, 1)

            for i in range(sec_count):
                st.markdown(f"### Section {chr(65+i)}")
                sections.append({
                    "Name": st.text_input("Section Name", f"Section {chr(65+i)}", key=i),
                    "Total": st.number_input("Section Total Marks", min_value=1, key=f"tm{i}"),
                    "AnswerAny": st.number_input("Answer ANY (0 = compulsory)", 0, key=f"any{i}"),
                    "Questions": []
                })
        else:
            sections.append({
                "Name": "Questions",
                "Total": global_total_marks,
                "AnswerAny": 0,
                "Questions": []
            })

        # ---------- QUESTION SELECTION ----------
        st.markdown("## 🧾 Question Selection")

        for idx, row in df.iterrows():
            cols = st.columns([0.05, 0.6, 0.2, 0.15])
            include = cols[0].checkbox("", key=f"inc{idx}")

            options = []
            for opt in ["OptionA", "OptionB", "OptionC", "OptionD"]:
                if opt in df.columns and row[opt]:
                    options.append(f"{chr(65+len(options))}. {row[opt]}")

            text = row["Question"]
            if options:
                text += "\n" + "\n".join(options)

            cols[1].markdown(text)

            sec_idx = 0
            if mode == "Unit / Section Wise":
                sec_idx = cols[2].selectbox(
                    "Section",
                    range(len(sections)),
                    format_func=lambda x: sections[x]["Name"],
                    key=f"s{idx}"
                )

            if include:
                sections[sec_idx]["Questions"].append({
                    "Text": row["Question"],
                    "Options": options,
                    "Marks": 0
                })

        # ---------- PREVIEW ----------
        if st.button("👀 Preview Question Paper"):
            valid_sections = [s for s in sections if s["Questions"]]

            if not title or not time:
                st.error("Title and Time required")
            elif not valid_sections:
                st.error("No questions selected")
            else:
                for s in valid_sections:
                    distribute(s["Total"], s["Questions"])

                st.markdown("## 📘 Preview")
                for s in valid_sections:
                    st.markdown(f"### {s['Name']}")
                    for i, q in enumerate(s["Questions"], 1):
                        st.write(f"Q{i}. {q['Text']} ({q['Marks']} Marks)")

                pdf = generate_pdf(valid_sections)
                st.download_button(
                    "📥 Download PDF",
                    pdf,
                    "Question_Paper.pdf",
                    "application/pdf"
                )
else:
    st.info("Upload CSV to start")
