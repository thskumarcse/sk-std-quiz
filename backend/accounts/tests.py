from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import Department, FacultyProfile, Program, School, Semester, User
from students.models import StudentProfile


class AuthFlowTests(APITestCase):
    def setUp(self):
        self.school = School.objects.create(name="School of Engineering", code="SOE")
        self.department = Department.objects.create(
            name="Computer Science and Engineering",
            code="CSE",
            school=self.school,
        )
        self.program = Program.objects.create(
            name="B.Tech CSE",
            code="BTCSE",
            department=self.department,
            duration_semesters=8,
        )
        self.program.ensure_semesters()
        self.semester = Semester.objects.get(program=self.program, number=3)
        self.student = User.objects.create_user(
            username="21CS001",
            full_name="Rahul Verma",
            role=User.Role.STUDENT,
            date_of_birth=date(2004, 8, 12),
        )
        StudentProfile.objects.create(
            user=self.student,
            roll_no="21CS001",
            program=self.program,
            semester=self.semester,
        )
        self.admin = User.objects.create_user(
            username="skumar",
            password="AdminPass123",
            full_name="S Kumar",
            role=User.Role.ADMIN,
            date_of_birth=date(1990, 1, 1),
            is_staff=True,
            is_superuser=True,
        )

    def test_first_login_activation_and_password_login(self):
        identify = self.client.post(
            reverse("auth-identify"), {"login_id": "21CS001"}, format="json"
        )
        self.assertEqual(identify.status_code, 200)
        self.assertEqual(identify.data["next_step"], "activate")

        bad_dob = self.client.post(
            reverse("auth-verify-dob"),
            {"login_id": "21CS001", "date_of_birth": "01-01-2000"},
            format="json",
        )
        self.assertEqual(bad_dob.status_code, 400)

        verify = self.client.post(
            reverse("auth-verify-dob"),
            {"login_id": "21CS001", "date_of_birth": "12-08-2004"},
            format="json",
        )
        self.assertEqual(verify.status_code, 200)
        token = verify.data["activation_token"]

        activate = self.client.post(
            reverse("auth-set-password"),
            {
                "activation_token": token,
                "password": "StudentPass123",
                "confirm_password": "StudentPass123",
            },
            format="json",
        )
        self.assertEqual(activate.status_code, 200)
        self.assertEqual(activate.data["user"]["role"], "student")

        self.client.post(reverse("auth-logout"), format="json")
        login = self.client.post(
            reverse("auth-login"),
            {"login_id": "21CS001", "password": "StudentPass123"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)
        me = self.client.get(reverse("auth-me"))
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["user"]["username"], "21CS001")

    def test_activated_user_can_reset_password_with_date_of_birth(self):
        self.student.set_password("StudentPass123")
        self.student.is_activated = True
        self.student.save()

        verify = self.client.post(
            reverse("auth-verify-dob"),
            {"login_id": "21CS001", "date_of_birth": "12-08-2004"},
            format="json",
        )
        self.assertEqual(verify.status_code, 200)

        reset = self.client.post(
            reverse("auth-set-password"),
            {
                "activation_token": verify.data["activation_token"],
                "password": "NewStudentPass123",
                "confirm_password": "NewStudentPass123",
            },
            format="json",
        )
        self.assertEqual(reset.status_code, 200)

        self.client.post(reverse("auth-logout"), format="json")
        old_login = self.client.post(
            reverse("auth-login"),
            {"login_id": "21CS001", "password": "StudentPass123"},
            format="json",
        )
        self.assertEqual(old_login.status_code, 400)
        new_login = self.client.post(
            reverse("auth-login"),
            {"login_id": "21CS001", "password": "NewStudentPass123"},
            format="json",
        )
        self.assertEqual(new_login.status_code, 200)

    def test_student_cannot_open_admin_user_list(self):
        self.student.set_password("StudentPass123")
        self.student.is_activated = True
        self.student.save()
        self.client.force_login(self.student)
        response = self.client.get(reverse("admin-users"))
        self.assertEqual(response.status_code, 403)

    def test_admin_can_register_faculty(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("admin-create-faculty"),
            {
                "emp_id": "EMP009",
                "full_name": "New Faculty",
                "date_of_birth": "20-02-1980",
                "department_id": self.department.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(FacultyProfile.objects.filter(emp_id="EMP009").exists())
        self.assertFalse(User.objects.get(username="EMP009").is_activated)

    def test_admin_can_create_school_department_and_program(self):
        self.client.force_login(self.admin)
        school = self.client.post(
            reverse("admin-create-school"),
            {"name": "School of Computing", "code": "SOC"},
            format="json",
        )
        self.assertEqual(school.status_code, 201)
        department = self.client.post(
            reverse("admin-create-department"),
            {
                "name": "Information Technology",
                "code": "IT",
                "school_id": school.data["school"]["id"],
            },
            format="json",
        )
        self.assertEqual(department.status_code, 201)
        program = self.client.post(
            reverse("admin-create-program"),
            {
                "name": "B.Tech Information Technology",
                "code": "BTIT",
                "department_id": department.data["department"]["id"],
                "duration_semesters": 8,
            },
            format="json",
        )
        self.assertEqual(program.status_code, 201)
        self.assertEqual(program.data["program"]["semesters"], [])

        semester = self.client.post(
            reverse("admin-create-semester"),
            {
                "program_id": program.data["program"]["id"],
                "number": 1,
            },
            format="json",
        )
        self.assertEqual(semester.status_code, 201)
        too_far = self.client.post(
            reverse("admin-create-semester"),
            {
                "program_id": program.data["program"]["id"],
                "number": 9,
            },
            format="json",
        )
        self.assertEqual(too_far.status_code, 400)

    def test_pg_program_allows_four_semesters_only(self):
        self.client.force_login(self.admin)
        program = self.client.post(
            reverse("admin-create-program"),
            {
                "name": "MCA",
                "code": "MCA",
                "department_id": self.department.id,
                "duration_semesters": 4,
            },
            format="json",
        )
        self.assertEqual(program.status_code, 201)
        self.assertEqual(program.data["program"]["semesters"], [])
        rejected = self.client.post(
            reverse("admin-create-semester"),
            {"program_id": program.data["program"]["id"], "number": 5},
            format="json",
        )
        self.assertEqual(rejected.status_code, 400)

    def test_admin_can_edit_and_delete_unused_school(self):
        self.client.force_login(self.admin)
        created = self.client.post(
            reverse("admin-create-school"),
            {"name": "School of Computing", "code": "SOC"},
            format="json",
        )
        school_id = created.data["school"]["id"]
        updated = self.client.patch(
            reverse("admin-school-detail", args=[school_id]),
            {"name": "School of Computer Applications", "code": "SOC"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["school"]["name"], "School of Computer Applications")
        deleted = self.client.delete(reverse("admin-school-detail", args=[school_id]))
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(School.objects.filter(pk=school_id).exists())

    def test_admin_cannot_delete_school_with_departments(self):
        self.client.force_login(self.admin)
        response = self.client.delete(
            reverse("admin-school-detail", args=[self.school.id])
        )
        self.assertEqual(response.status_code, 400)
        self.assertTrue(School.objects.filter(pk=self.school.id).exists())

    def test_admin_can_edit_student(self):
        self.client.force_login(self.admin)
        response = self.client.patch(
            reverse("admin-student-detail", args=[self.student.id]),
            {
                "roll_no": "21CS001",
                "full_name": "Rahul Verma Updated",
                "date_of_birth": "12-08-2004",
                "program_id": self.program.id,
                "semester_id": self.semester.id,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.full_name, "Rahul Verma Updated")

    def test_admin_can_download_student_template(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("admin-student-template"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("program_code", response.content.decode())
        self.assertIn("semester", response.content.decode())

    def test_admin_can_bulk_upload_students_into_a_batch(self):
        self.client.force_login(self.admin)
        csv_body = (
            "roll_no,full_name,program_code,semester\n"
            "24BCA001,Anita Sharma,BTCSE,3\n"
            "24BCA002,Rahul Das,BTCSE,3\n"
        )
        uploaded = SimpleUploadedFile(
            "students.csv", csv_body.encode("utf-8"), content_type="text/csv"
        )
        response = self.client.post(
            reverse("admin-student-bulk"), {"file": uploaded}, format="multipart"
        )
        self.assertEqual(response.status_code, 201)
        first = StudentProfile.objects.get(roll_no="24BCA001")
        second = StudentProfile.objects.get(roll_no="24BCA002")
        self.assertEqual(first.program_id, self.program.id)
        self.assertEqual(first.semester_id, self.semester.id)
        self.assertEqual(second.semester.number, 3)

    def test_bulk_upload_requires_existing_batch_semester(self):
        Semester.objects.filter(program=self.program, number=2).delete()
        self.client.force_login(self.admin)
        csv_body = (
            "roll_no,full_name,program_code,semester\n"
            "24BCA009,Missing Batch,BTCSE,2\n"
        )
        uploaded = SimpleUploadedFile(
            "students.csv", csv_body.encode("utf-8"), content_type="text/csv"
        )
        response = self.client.post(
            reverse("admin-student-bulk"), {"file": uploaded}, format="multipart"
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("Semester 2", response.data["detail"])
        self.assertFalse(StudentProfile.objects.filter(roll_no="24BCA009").exists())

    def test_anyone_can_register_as_student_or_faculty(self):
        options = self.client.get(reverse("auth-register-options"))
        self.assertEqual(options.status_code, 200)
        self.assertTrue(options.data["schools"])

        student = self.client.post(
            reverse("auth-register"),
            {
                "role": "student",
                "login_id": "24CS100",
                "full_name": "Open Student",
                "school_id": self.school.id,
                "department_id": self.department.id,
                "program_id": self.program.id,
                "semester_id": self.semester.id,
                "password": "StudentPass123",
                "confirm_password": "StudentPass123",
            },
            format="json",
        )
        self.assertEqual(student.status_code, 201)
        self.assertEqual(student.data["user"]["username"], "24CS100")
        self.assertTrue(User.objects.get(username="24CS100").is_activated)
        me = self.client.get(reverse("auth-me"))
        self.assertEqual(me.status_code, 200)

        self.client.post(reverse("auth-logout"), format="json")
        faculty = self.client.post(
            reverse("auth-register"),
            {
                "role": "faculty",
                "login_id": "EMP100",
                "full_name": "Open Faculty",
                "school_id": self.school.id,
                "department_id": self.department.id,
                "password": "FacultyPass123",
                "confirm_password": "FacultyPass123",
            },
            format="json",
        )
        self.assertEqual(faculty.status_code, 201)
        self.assertEqual(faculty.data["user"]["role"], "faculty")
        self.assertTrue(FacultyProfile.objects.filter(emp_id="EMP100").exists())

        duplicate = self.client.post(
            reverse("auth-register"),
            {
                "role": "student",
                "login_id": "24CS100",
                "full_name": "Another Student",
                "school_id": self.school.id,
                "department_id": self.department.id,
                "program_id": self.program.id,
                "semester_id": self.semester.id,
                "password": "StudentPass123",
                "confirm_password": "StudentPass123",
            },
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
