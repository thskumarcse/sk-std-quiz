import csv
import io

from django.db import transaction

from accounts.models import Program, Semester, User
from students.models import StudentProfile

TEMPLATE_HEADERS = [
    "roll_no",
    "full_name",
    "program_code",
    "semester",
]

TEMPLATE_SAMPLE = [
    "24BCA001",
    "Anita Sharma",
    "BCA",
    "2",
]


def template_csv():
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(TEMPLATE_HEADERS)
    writer.writerow(TEMPLATE_SAMPLE)
    return buffer.getvalue()


def parse_upload(uploaded_file):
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

    programs = {program.code.upper(): program for program in Program.objects.all()}
    rows = []
    errors = []
    seen_rolls = set()
    for index, raw_row in enumerate(reader, start=2):
        row = {key.strip().lower(): (value or "").strip() for key, value in raw_row.items() if key}
        if not any(row.get(header) for header in TEMPLATE_HEADERS):
            continue
        roll_no = row.get("roll_no", "")
        program = programs.get(row.get("program_code", "").upper())
        try:
            semester_number = int(row.get("semester") or "0")
        except ValueError:
            semester_number = 0
        row_errors = []
        if not roll_no:
            row_errors.append("roll_no is required")
        elif roll_no.lower() in seen_rolls:
            row_errors.append("roll_no is repeated in the file")
        elif User.objects.filter(username__iexact=roll_no).exists():
            row_errors.append("roll_no is already registered")
        if not row.get("full_name"):
            row_errors.append("full_name is required")
        semester = None
        if program is None:
            row_errors.append("program_code was not found")
        elif semester_number < 1:
            row_errors.append("semester must be a number such as 2")
        else:
            semester = Semester.objects.filter(program=program, number=semester_number).first()
            if semester is None:
                row_errors.append(
                    f"{program.code} Semester {semester_number} has not been added yet"
                )
        if row_errors:
            errors.append(f"Row {index}: " + "; ".join(row_errors))
            continue
        seen_rolls.add(roll_no.lower())
        rows.append(
            {
                "roll_no": roll_no,
                "full_name": row["full_name"],
                "program": program,
                "semester": semester,
            }
        )

    if errors:
        raise ValueError(" ".join(errors))
    if not rows:
        raise ValueError("The file has no student rows.")
    return rows


@transaction.atomic
def import_students(uploaded_file):
    rows = parse_upload(uploaded_file)
    created = []
    for row in rows:
        user = User.objects.create_user(
            username=row["roll_no"],
            full_name=row["full_name"],
            role=User.Role.STUDENT,
        )
        StudentProfile.objects.create(
            user=user,
            roll_no=row["roll_no"],
            program=row["program"],
            semester=row["semester"],
        )
        created.append(user)
    return created
