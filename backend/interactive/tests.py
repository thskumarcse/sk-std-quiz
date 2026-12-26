from django.urls import reverse
from rest_framework.test import APITestCase

from accounts.models import User
from interactive.models import InteractiveQuiz


class InteractiveQuizTests(APITestCase):
    def setUp(self):
        self.faculty = User.objects.create_user(
            username="EMP200",
            password="FacultyPass123",
            full_name="Interactive Faculty",
            role=User.Role.FACULTY,
        )
        self.payload = {
            "title": "Workshop check",
            "questions": [
                {
                    "question_text": "Which topic should we cover next?",
                    "options": [
                        {"label": "A", "option_text": "Tokenization"},
                        {"label": "B", "option_text": "Embeddings"},
                    ],
                }
            ],
        }

    def test_live_quiz_records_one_answer_per_participant(self):
        self.client.force_login(self.faculty)
        created = self.client.post("/api/interactive/", self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        quiz_id = created.data["quiz"]["id"]
        self.assertNotIn("join_code", created.data["quiz"])
        code = InteractiveQuiz.objects.get(pk=quiz_id).join_code
        self.client.post(f"/api/interactive/{quiz_id}/live/", format="json")

        self.client.logout()
        joined = self.client.get(f"/api/interactive/join/{code}/")
        self.assertEqual(joined.status_code, 200)
        question = joined.data["question"]
        option_id = question["options"][0]["id"]
        answer = self.client.post(
            f"/api/interactive/join/{code}/answer/",
            {
                "participant_key": "participant-one",
                "question_id": question["id"],
                "option_id": option_id,
            },
            format="json",
        )
        self.assertEqual(answer.status_code, 200)
        changed = self.client.post(
            f"/api/interactive/join/{code}/answer/",
            {
                "participant_key": "participant-one",
                "question_id": question["id"],
                "option_id": question["options"][1]["id"],
            },
            format="json",
        )
        self.assertEqual(changed.status_code, 200)

        self.client.force_login(self.faculty)
        results = self.client.get(f"/api/interactive/{quiz_id}/results/")
        options = {item["label"]: item["count"] for item in results.data["question"]["options"]}
        self.assertEqual(options["A"], 0)
        self.assertEqual(options["B"], 1)
        self.assertEqual(results.data["question"]["responses"], 1)
        self.assertTrue(InteractiveQuiz.objects.filter(pk=quiz_id).exists())
        self.assertEqual(reverse("interactive-list"), "/api/interactive/")

    def test_optional_answer_view_is_hidden_until_revealed(self):
        self.payload["questions"][0]["answer_view"] = "I would start with tokenization."
        self.client.force_login(self.faculty)
        created = self.client.post("/api/interactive/", self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(
            created.data["quiz"]["questions"][0]["answer_view"],
            "I would start with tokenization.",
        )
        quiz_id = created.data["quiz"]["id"]
        code = InteractiveQuiz.objects.get(pk=quiz_id).join_code
        self.client.post(f"/api/interactive/{quiz_id}/live/", format="json")

        self.client.logout()
        joined = self.client.get(f"/api/interactive/join/{code}/")
        self.assertEqual(joined.data["question"]["answer_view"], "")

        self.client.force_login(self.faculty)
        question_id = created.data["quiz"]["questions"][0]["id"]
        revealed = self.client.post(
            f"/api/interactive/{quiz_id}/reveal/",
            {"revealed": True, "question_id": question_id},
            format="json",
        )
        self.assertEqual(revealed.status_code, 200)
        self.client.logout()
        shown = self.client.get(f"/api/interactive/join/{code}/")
        self.assertEqual(shown.data["question"]["answer_view"], "I would start with tokenization.")

    def test_participant_can_move_through_questions_without_the_presenter(self):
        self.payload["questions"].append(
            {
                "question_text": "Which tool should we use?",
                "options": [
                    {"option_text": "Notebook"},
                    {"option_text": "Slides"},
                ],
            }
        )
        self.client.force_login(self.faculty)
        created = self.client.post("/api/interactive/", self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        quiz_id = created.data["quiz"]["id"]
        code = InteractiveQuiz.objects.get(pk=quiz_id).join_code
        self.client.post(f"/api/interactive/{quiz_id}/live/", format="json")
        self.client.logout()

        first = self.client.get(f"/api/interactive/join/{code}/", {"question_index": 0})
        self.assertEqual(first.data["question"]["question_text"], "Which topic should we cover next?")
        answer = self.client.post(
            f"/api/interactive/join/{code}/answer/",
            {
                "participant_key": "participant-two",
                "question_id": first.data["question"]["id"],
                "option_id": first.data["question"]["options"][0]["id"],
            },
            format="json",
        )
        self.assertEqual(answer.status_code, 200)
        self.assertEqual(answer.data["results"]["responses"], 1)

        second = self.client.get(f"/api/interactive/join/{code}/", {"question_index": 1})
        self.assertEqual(second.data["question"]["question_text"], "Which tool should we use?")
        later = self.client.post(
            f"/api/interactive/join/{code}/answer/",
            {
                "participant_key": "participant-two",
                "question_id": second.data["question"]["id"],
                "option_id": second.data["question"]["options"][1]["id"],
            },
            format="json",
        )
        self.assertEqual(later.status_code, 200)

        self.client.force_login(self.faculty)
        results = self.client.get(f"/api/interactive/{quiz_id}/results/", {"index": 1})
        self.assertEqual(results.data["question"]["question_text"], "Which tool should we use?")
        counts = {item["label"]: item["count"] for item in results.data["question"]["options"]}
        self.assertEqual(counts["B"], 1)

    def test_question_can_have_more_than_four_options(self):
        self.payload["questions"][0]["options"] = [
            {"option_text": f"Choice {index}"}
            for index in range(1, 7)
        ]
        self.client.force_login(self.faculty)
        created = self.client.post("/api/interactive/", self.payload, format="json")
        self.assertEqual(created.status_code, 201)
        options = created.data["quiz"]["questions"][0]["options"]
        self.assertEqual([item["label"] for item in options], ["A", "B", "C", "D", "E", "F"])
        quiz_id = created.data["quiz"]["id"]
        code = InteractiveQuiz.objects.get(pk=quiz_id).join_code
        self.client.post(f"/api/interactive/{quiz_id}/live/", format="json")
        self.client.logout()
        joined = self.client.get(f"/api/interactive/join/{code}/")
        self.assertEqual(len(joined.data["question"]["options"]), 6)
        answer = self.client.post(
            f"/api/interactive/join/{code}/answer/",
            {
                "participant_key": "participant-six",
                "question_id": joined.data["question"]["id"],
                "option_id": joined.data["question"]["options"][5]["id"],
            },
            format="json",
        )
        self.assertEqual(answer.status_code, 200)
        self.client.force_login(self.faculty)
        results = self.client.get(f"/api/interactive/{quiz_id}/results/")
        counts = {item["label"]: item["count"] for item in results.data["question"]["options"]}
        self.assertEqual(counts["F"], 1)
