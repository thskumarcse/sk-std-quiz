from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BRANDING_DIR = Path(settings.BASE_DIR) / "branding"
UNIVERSITY_NAME = "The Assam Royal Global University"
UNIVERSITY_ADDRESS = "Betkuchi, Opposite Tirupati Balaji Temple"
LOGO_CANDIDATES = (
    "university_logo.png",
    "rgu_logo_1.jpeg",
    "rgu_logo_1.jpg",
    "university_logo.jpg",
)


def logo_path():
    for name in LOGO_CANDIDATES:
        path = BRANDING_DIR / name
        if path.exists():
            return path
    return None


def local_stamp(value):
    if not value:
        return ""
    if isinstance(value, str):
        value = timezone.datetime.fromisoformat(value)
    return timezone.localtime(value).strftime("%d-%m-%Y %H:%M")


def report_context(quiz):
    subject = quiz.subject
    program = subject.program
    faculty = subject.faculty or quiz.created_by
    total_marks = sum(item.marks for item in quiz.quiz_questions.all())
    return {
        "department": program.department.name,
        "program_semester": f"{program.name}, Semester {subject.semester.number}",
        "faculty_name": faculty.full_name if faculty else "",
        "quiz_title": quiz.title,
        "total_marks": total_marks,
    }


def question_rows(quiz):
    rows = []
    questions = quiz.quiz_questions.select_related("question").prefetch_related("question__options")
    for item in questions:
        options = list(item.question.options.all())
        correct = next((option.label for option in options if option.is_correct), "")
        rows.append(
            {
                "order": item.order,
                "question_text": item.question.question_text,
                "marks": item.marks,
                "options": [
                    {"label": option.label, "option_text": option.option_text}
                    for option in options
                ],
                "correct_option": correct,
            }
        )
    return rows


def build_pdf(context, title, body, quiz_aside=None):
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=16 * mm,
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle(
        "UniversityName",
        parent=styles["Heading1"],
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#1F4E5F"),
        spaceAfter=1,
    )
    address_style = ParagraphStyle(
        "UniversityAddress",
        parent=styles["Normal"],
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#4B5563"),
        spaceAfter=3,
    )
    line_style = ParagraphStyle(
        "HeadingLine",
        parent=styles["Normal"],
        fontSize=10,
        leading=13,
        spaceAfter=1,
    )
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading2"],
        fontSize=13,
        leading=16,
        spaceBefore=8,
        spaceAfter=8,
        textColor=colors.HexColor("#12263A"),
    )
    heading = [
        Paragraph(UNIVERSITY_NAME, name_style),
        Paragraph(UNIVERSITY_ADDRESS, address_style),
    ]
    if context.get("department"):
        heading.append(Paragraph(f"<b>Department:</b> {context['department']}", line_style))
    if context.get("program_semester"):
        heading.append(Paragraph(f"<b>Program:</b> {context['program_semester']}", line_style))
    heading.append(Paragraph(f"<b>Faculty:</b> {context['faculty_name']}", line_style))
    logo_file = logo_path()
    if logo_file:
        logo = Image(str(logo_file), width=52 * mm, height=17 * mm)
        header = Table([[logo, heading]], colWidths=[56 * mm, 122 * mm])
    else:
        header = Table([[heading]], colWidths=[178 * mm])
    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (0, 0), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LINEBELOW", (0, 0), (-1, 0), 1, colors.HexColor("#1F4E5F")),
            ]
        )
    )
    quiz_style = ParagraphStyle(
        "QuizName",
        parent=styles["Normal"],
        fontSize=11,
        leading=14,
        spaceAfter=8,
        textColor=colors.HexColor("#12263A"),
    )
    if context.get("quiz_title"):
        quiz_name = Paragraph(f"<b>Quiz:</b> {context['quiz_title']}", quiz_style)
    else:
        quiz_name = Paragraph(f"<b>Semester:</b> {context['period_label']}", quiz_style)
    if quiz_aside:
        aside_style = ParagraphStyle(
            "QuizAside",
            parent=styles["Normal"],
            fontSize=8,
            leading=11,
            alignment=2,
            textColor=colors.HexColor("#4B5563"),
        )
        quiz_line = Table(
            [[quiz_name, Paragraph(quiz_aside, aside_style)]],
            colWidths=[120 * mm, 58 * mm],
        )
        quiz_line.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
    else:
        quiz_line = quiz_name
    story = [
        header,
        Paragraph(title, title_style),
        quiz_line,
        *body,
    ]
    document.build(story)
    return buffer.getvalue()


def styled_table(data, col_widths, extra=None, row_heights=None):
    table = Table(data, colWidths=col_widths, rowHeights=row_heights, repeatRows=1)
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E5F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8CFC0")),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#FFFDF8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if extra:
        commands.extend(extra)
    table.setStyle(TableStyle(commands))
    return table


def excel_workbook(context, title, headers, data_rows, column_widths, data_row_height=None, quiz_aside=None):
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = title[:31]
    sheet["C1"] = UNIVERSITY_NAME
    sheet["C1"].font = Font(bold=True, size=16, color="1F4E5F")
    sheet["C2"] = UNIVERSITY_ADDRESS
    sheet["C2"].font = Font(size=9, italic=True, color="4B5563")
    sheet["C3"] = f"Department: {context['department']}" if context.get("department") else ""
    sheet["C4"] = f"Program: {context['program_semester']}" if context.get("program_semester") else ""
    sheet["C5"] = f"Faculty: {context['faculty_name']}"
    logo = logo_path()
    if logo:
        image = ExcelImage(str(logo))
        image.width = 150
        image.height = 48
        sheet.add_image(image, "A1")
    sheet.merge_cells("C1:H1")
    sheet["A7"] = title
    sheet["A7"].font = Font(bold=True, size=13)
    if context.get("quiz_title"):
        sheet["A8"] = f"Quiz: {context['quiz_title']}"
    else:
        sheet["A8"] = f"Semester: {context['period_label']}"
    sheet["A8"].font = Font(bold=True, size=11)
    if quiz_aside:
        aside_col = chr(64 + len(headers))
        sheet[f"{aside_col}8"] = quiz_aside
        sheet[f"{aside_col}8"].font = Font(size=8, italic=True, color="4B5563")
        sheet[f"{aside_col}8"].alignment = Alignment(horizontal="right", vertical="center")
    sheet.append([])
    sheet.append(headers)
    header_row = 10
    for cell in sheet[header_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E5F")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    thin = Border(
        left=Side(style="thin", color="D8CFC0"),
        right=Side(style="thin", color="D8CFC0"),
        top=Side(style="thin", color="D8CFC0"),
        bottom=Side(style="thin", color="D8CFC0"),
    )
    for row in data_rows:
        sheet.append(row)
        for cell in sheet[sheet.max_row]:
            cell.border = thin
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        if data_row_height:
            sheet.row_dimensions[sheet.max_row].height = data_row_height
    for index, width in enumerate(column_widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width
    sheet.row_dimensions[1].height = 22
    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def questions_pdf(quiz):
    context = report_context(quiz)
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle("QuestionBody", parent=styles["Normal"], fontSize=9, leading=12)
    blocks = []
    for item in question_rows(quiz):
        options = "<br/>".join(
            f"{option['label']}. {option['option_text']}" for option in item["options"]
        )
        text = (
            f"<b>{item['order']}. {item['question_text']}</b> ({item['marks']} mark"
            f"{'' if item['marks'] == 1 else 's'})<br/>{options}<br/>"
            f"<b>Correct option:</b> {item['correct_option']}"
        )
        blocks.append(Paragraph(text, body_style))
        blocks.append(Spacer(1, 8))
    if not blocks:
        blocks.append(Paragraph("No questions were added to this quiz.", styles["Normal"]))
    return build_pdf(context, "Quiz questions", blocks)


def questions_excel(quiz):
    context = report_context(quiz)
    rows = []
    for item in question_rows(quiz):
        option_text = {option["label"]: option["option_text"] for option in item["options"]}
        rows.append(
            [
                item["order"],
                item["question_text"],
                option_text.get("A", ""),
                option_text.get("B", ""),
                option_text.get("C", ""),
                option_text.get("D", ""),
                item["correct_option"],
                item["marks"],
            ]
        )
    return excel_workbook(
        context,
        "Quiz questions",
        ["No.", "Question", "A", "B", "C", "D", "Correct option", "Marks"],
        rows,
        [8, 48, 24, 24, 24, 24, 16, 10],
    )


def attended_students(students):
    return [student for student in students if student["status"] in {"submitted", "in_progress"}]


def attendance_pdf(quiz, students):
    context = report_context(quiz)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=9, leading=11)
    attendees = attended_students(students)
    data = [["Roll No.", "Student", "Time of submission", "Signature"]]
    for student in attendees:
        data.append(
            [
                Paragraph(student["roll_no"], cell),
                Paragraph(student["full_name"], cell),
                local_stamp(student.get("submitted_at")),
                "",
            ]
        )
    if not attendees:
        return build_pdf(
            context,
            "Student attendance",
            [Paragraph("No student attended this quiz.", styles["Normal"])],
        )
    row_heights = [8 * mm] + [11.6 * mm] * len(attendees)
    table = styled_table(
        data,
        [32 * mm, 58 * mm, 42 * mm, 46 * mm],
        [("ALIGN", (2, 1), (2, -1), "CENTER")],
        row_heights=row_heights,
    )
    return build_pdf(context, "Student attendance", [table])


def attendance_excel(quiz, students):
    context = report_context(quiz)
    rows = [
        [
            student["roll_no"],
            student["full_name"],
            local_stamp(student.get("submitted_at")),
            "",
        ]
        for student in attended_students(students)
    ]
    return excel_workbook(
        context,
        "Student attendance",
        ["Roll No.", "Student", "Time of submission", "Signature"],
        rows,
        [16, 32, 24, 32],
        data_row_height=22.5,
    )


def assessment_pdf(quiz, students):
    context = report_context(quiz)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=9, leading=11)
    data = [["Roll No.", "Student", "Marks obtained", "Percentage"]]
    for student in students:
        data.append(
            [
                Paragraph(student["roll_no"], cell),
                Paragraph(student["full_name"], cell),
                "" if student["score"] is None else str(student["score"]),
                "" if student["percentage"] is None else str(student["percentage"]),
            ]
        )
    table = styled_table(
        data,
        [34 * mm, 70 * mm, 40 * mm, 34 * mm],
        [("ALIGN", (2, 1), (-1, -1), "CENTER")],
    )
    return build_pdf(
        context,
        "Assessment record",
        [table],
        quiz_aside=f"Maximum marks: {context['total_marks']}",
    )


def assessment_excel(quiz, students):
    context = report_context(quiz)
    rows = [
        [
            student["roll_no"],
            student["full_name"],
            "" if student["score"] is None else student["score"],
            "" if student["percentage"] is None else student["percentage"],
        ]
        for student in students
    ]
    return excel_workbook(
        context,
        "Assessment record",
        ["Roll No.", "Student", "Marks obtained", "Percentage"],
        rows,
        [16, 32, 18, 16],
        quiz_aside=f"Maximum marks: {context['total_marks']}",
    )


PERIODS = {
    "jan-jun": ("January–June", 1, 6),
    "jul-dec": ("July–December", 7, 12),
}


def semester_period(year, period):
    label, start_month, end_month = PERIODS[period]
    return f"{label} {year}", start_month, end_month


def quiz_conducted_on(quiz):
    value = quiz.starts_at or quiz.started_at
    if not value:
        return None
    return timezone.localtime(value).date()


def semester_rows(quizzes, year, period):
    _, start_month, end_month = semester_period(year, period)
    rows = []
    for quiz in quizzes:
        conducted = quiz_conducted_on(quiz)
        if conducted is None or conducted.year != year:
            continue
        if conducted.month < start_month or conducted.month > end_month:
            continue
        if quiz.status == quiz.Status.DRAFT:
            continue
        batches = [
            {
                "label": f"{item.program.code} Semester {item.semester.number}",
                "department_id": item.program.department_id,
            }
            for item in quiz.class_assignments.select_related("program", "semester")
        ]
        if not batches and quiz.student_assignments.exists():
            batches = [{"label": "Individual students", "department_id": None}]
        if not batches:
            batches = [{"label": "Not assigned", "department_id": None}]
        for batch in batches:
            rows.append(
                {
                    "quiz_name": quiz.title,
                    "batch": batch["label"],
                    "department_id": batch["department_id"],
                    "date": conducted.strftime("%d-%m-%Y"),
                    "sort_date": conducted.isoformat(),
                }
            )
    rows.sort(key=lambda item: (item["sort_date"], item["quiz_name"], item["batch"]))
    return rows


def semester_context(user, year, period, department):
    period_label, _, _ = semester_period(year, period)
    return {
        "department": department.name,
        "program_semester": "All programs",
        "faculty_name": user.full_name,
        "period_label": period_label,
    }


def semester_pdf(user, rows, year, period, department):
    context = semester_context(user, year, period, department)
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=9, leading=11)
    data = [["Quiz name", "Batch", "Date"]]
    for row in rows:
        data.append(
            [
                Paragraph(row["quiz_name"], cell),
                Paragraph(row["batch"], cell),
                row["date"],
            ]
        )
    if len(data) == 1:
        return build_pdf(
            context,
            "Consolidated semester report",
            [Paragraph("No quiz was conducted in this semester.", styles["Normal"])],
        )
    table = styled_table(data, [70 * mm, 68 * mm, 40 * mm])
    return build_pdf(context, "Consolidated semester report", [table])


def semester_excel(user, rows, year, period, department):
    context = semester_context(user, year, period, department)
    return excel_workbook(
        context,
        "Consolidated semester report",
        ["Quiz name", "Batch", "Date"],
        [[row["quiz_name"], row["batch"], row["date"]] for row in rows],
        [32, 28, 16],
    )


REPORTS = {
    "questions": (questions_pdf, questions_excel, "quiz_questions"),
    "attendance": (attendance_pdf, attendance_excel, "student_attendance"),
    "assessment": (assessment_pdf, assessment_excel, "assessment_record"),
}
