import csv
import io

from django.db import transaction

from accounts.models import User
from questions.models import Question
from subjects.models import Subject

TEMPLATE_HEADERS = [
    "subject_code",
    "question_text",
    "option_a",
    "option_b",
    "option_c",
    "option_d",
    "correct_option",
    "difficulty",
    "marks",
]

TEMPLATE_SAMPLE = [
    "NLP",
    "Which language is used to query a relational database?",
    "HTML",
    "SQL",
    "CSS",
    "HTTP",
    "B",
    "easy",
    "1",
]


def template_csv():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(TEMPLATE_HEADERS)
    writer.writerow(TEMPLATE_SAMPLE)
    return buffer.getvalue()


def allowed_subjects(user):
    subjects = Subject.objects.all()
    if user.role != User.Role.ADMIN:
        subjects = subjects.filter(faculty=user)
    return {subject.code.upper(): subject for subject in subjects}


def parse_upload(uploaded_file, user):
    raw = uploaded_file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("Upload a CSV file saved as UTF-8.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError("The file is empty.")
    headers = [name.strip().lower() for name in reader.fieldnames]
    missing = [header for header in TEMPLATE_HEADERS if header not in headers]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    subjects = allowed_subjects(user)
    rows = []
    errors = []
    for index, raw_row in enumerate(reader, start=2):
        row = {key.strip().lower(): (value or "").strip() for key, value in raw_row.items() if key}
        if not any(row.get(header) for header in TEMPLATE_HEADERS):
            continue
        subject = subjects.get(row.get("subject_code", "").upper())
        difficulty = row.get("difficulty", "").lower()
        correct = row.get("correct_option", "").upper()
        try:
            marks = int(row.get("marks") or "0")
        except ValueError:
            marks = 0
        options = [
            {"label": "A", "option_text": row.get("option_a", "")},
            {"label": "B", "option_text": row.get("option_b", "")},
            {"label": "C", "option_text": row.get("option_c", "")},
            {"label": "D", "option_text": row.get("option_d", "")},
        ]
        row_errors = []
        if subject is None:
            row_errors.append("subject_code is not available for this account")
        if not row.get("question_text"):
            row_errors.append("question_text is required")
        if any(not option["option_text"] for option in options):
            row_errors.append("all four options are required")
        if correct not in {"A", "B", "C", "D"}:
            row_errors.append("correct_option must be A, B, C or D")
        if difficulty not in Question.Difficulty.values:
            row_errors.append("difficulty must be easy, medium or hard")
        if marks < 1 or marks > 100:
            row_errors.append("marks must be between 1 and 100")
        if row_errors:
            errors.append(f"Row {index}: " + "; ".join(row_errors))
            continue
        rows.append(
            {
                "subject": subject,
                "question_text": row["question_text"],
                "difficulty": difficulty,
                "marks": marks,
                "options": options,
                "correct_label": correct,
            }
        )

    if errors:
        raise ValueError(" ".join(errors))
    if not rows:
        raise ValueError("The file has no question rows.")
    return rows


@transaction.atomic
def import_questions(uploaded_file, user):
    from questions.views import save_options

    rows = parse_upload(uploaded_file, user)
    created = []
    for row in rows:
        question = Question.objects.create(
            subject=row["subject"],
            created_by=user,
            question_text=row["question_text"],
            difficulty=row["difficulty"],
            marks=row["marks"],
        )
        save_options(question, row["options"], row["correct_label"])
        created.append(question)
    return created
