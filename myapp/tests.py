from datetime import date, timedelta
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from .models import UserAccount, Job, Application
from .nlp_utils import extract_cv_details, calculate_job_match, analyze_application_cv


class JobPortalNLPTests(TestCase):
    def setUp(self):
        self.company = UserAccount.objects.create_user(
            username='techcorp',
            password='Password123!',
            full_name='TechCorp Ltd',
            email='hr@techcorp.com',
            phone='9876543210',
            role='company',
            is_active=True,
        )
        self.candidate1 = UserAccount.objects.create_user(
            username='alice',
            password='Password123!',
            full_name='Alice Johnson',
            email='alice@example.com',
            phone='9123456789',
            role='student',
        )
        self.candidate2 = UserAccount.objects.create_user(
            username='bob',
            password='Password123!',
            full_name='Bob Smith',
            email='bob@example.com',
            phone='9988776655',
            role='student',
        )
        self.job = Job.objects.create(
            title='Backend Python Developer',
            description='Build scalable APIs with Django and PostgreSQL.',
            skills='Python, Django, PostgreSQL, Docker, REST API',
            qualification='B.Tech',
            experience='2+ years',
            location='Bangalore',
            job_type='Full-Time',
            application_deadline=date.today() + timedelta(days=30),
            company=self.company,
        )

    def test_job_model_fields_removed_duration_stipend(self):
        field_names = {f.name for f in Job._meta.get_fields()}
        self.assertNotIn('duration', field_names)
        self.assertNotIn('stipend', field_names)
        for required in ['skills', 'qualification', 'experience', 'location', 'job_type', 'application_deadline']:
            self.assertIn(required, field_names)

    def test_nlp_cv_extraction_and_skill_gap(self):
        cv_text = """
        Alice Johnson
        alice.johnson@example.com | +91 9123456789
        Summary: Software Engineer with 3 years of experience in backend development.
        Education: B.Tech in Computer Science
        Skills: Python, Django, REST API, Git, SQL
        """
        details = extract_cv_details(cv_text, job_skills=self.job.get_skills_list())
        self.assertEqual(details['email'], 'alice.johnson@example.com')
        self.assertIn('Python', details['skills'])
        self.assertIn('Django', details['skills'])
        self.assertIn("Bachelor's", details['qualification'])
        self.assertEqual(details['experience_years'], 3.0)

        match = calculate_job_match(details, self.job)
        self.assertGreater(match['match_percentage'], 60.0)
        self.assertIn('Python', match['matched_skills'])
        self.assertIn('Django', match['matched_skills'])
        self.assertIn('PostgreSQL', match['missing_skills'])
        self.assertIn('Docker', match['missing_skills'])

    def test_ranking_and_shortlisting_views(self):
        cv1 = SimpleUploadedFile(
            'alice_cv.txt',
            b'Alice Johnson\nalice@example.com\n3 years experience\nB.Tech\nSkills: Python, Django, PostgreSQL, Docker, REST API',
            content_type='text/plain',
        )
        cv2 = SimpleUploadedFile(
            'bob_cv.txt',
            b'Bob Smith\nbob@example.com\nFresher\nDiploma\nSkills: HTML, CSS',
            content_type='text/plain',
        )
        app1 = Application.objects.create(student=self.candidate1, job=self.job, name='Alice', resume=cv1)
        app2 = Application.objects.create(student=self.candidate2, job=self.job, name='Bob', resume=cv2)
        analyze_application_cv(app1)
        analyze_application_cv(app2)

        self.assertGreater(app1.match_percentage, app2.match_percentage)

        client = Client()
        client.force_login(self.company)

        resp = client.get(f'/company/job/{self.job.id}/ranking/')
        self.assertEqual(resp.status_code, 200)
        ranked_apps = list(resp.context['applications'])
        self.assertEqual(ranked_apps[0].id, app1.id)
        self.assertEqual(ranked_apps[1].id, app2.id)

        # Quick shortlist
        shortlist_resp = client.post(f'/company/applicant/{app1.id}/quick-status/', {
            'status': 'Shortlisted',
            'next': f'/company/job/{self.job.id}/ranking/',
        })
        self.assertEqual(shortlist_resp.status_code, 302)
        app1.refresh_from_db()
        self.assertEqual(app1.status, 'Shortlisted')
