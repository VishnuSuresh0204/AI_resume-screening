from datetime import date, timedelta
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, Client
from .models import UserAccount, Job, Application, Notification
from .nlp_utils import extract_cv_details, calculate_job_match, analyze_application_cv, recommend_jobs_for_student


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

    def test_student_profile_view_and_edit(self):
        client = Client()
        client.force_login(self.candidate1)

        resp = client.post('/student/profile/edit/', {
            'full_name': 'Alice Updated',
            'email': 'alice.new@example.com',
            'phone': '9123456789',
            'address': 'Kochi, Kerala',
            'qualification': 'B.Tech CS',
            'experience': '2 years',
            'skills': 'Python, Django, SQL',
        })
        self.assertEqual(resp.status_code, 302)

        profile_resp = client.get('/student/profile/')
        self.assertEqual(profile_resp.status_code, 200)
        self.assertContains(profile_resp, 'Alice Updated')
        self.assertContains(profile_resp, 'Kochi, Kerala')
        self.assertContains(profile_resp, 'B.Tech CS')
        self.assertContains(profile_resp, 'Django')

    def test_job_filtering_recommendations_and_notifications(self):
        self.candidate1.skills = 'Python, Django, Docker'
        self.candidate1.save()

        other_job = Job.objects.create(
            title='HR Manager',
            description='Manage recruitment.',
            skills='Communication, Recruitment',
            qualification='MBA',
            experience='2 years',
            location='Kochi',
            job_type='Remote',
            application_deadline=date.today() + timedelta(days=20),
            company=self.company,
        )

        client = Client()
        client.force_login(self.candidate1)

        # Filter by skills, location, and job_type
        filter_resp = client.get('/jobs', {
            'skills': 'Python',
            'location': 'Bangalore',
            'job_type': 'Full-Time',
        })
        self.assertEqual(filter_resp.status_code, 200)
        jobs_list = list(filter_resp.context['jobs'])
        self.assertIn(self.job, jobs_list)
        self.assertNotIn(other_job, jobs_list)

        # Skill-based recommendation
        recs = recommend_jobs_for_student(self.candidate1, Job.objects.all())
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]['job'].id, self.job.id)
        self.assertGreater(recs[0]['score'], 50.0)

        # Notification created when company posts a new matching job
        client.force_login(self.company)
        post_resp = client.post('/company/addjob', {
            'title': 'Senior Django Engineer',
            'description': 'Lead Django services.',
            'skills': 'Python, Django',
            'qualification': 'B.Tech',
            'experience': '3 years',
            'location': 'Remote',
            'job_type': 'Remote',
            'application_deadline': (date.today() + timedelta(days=15)).isoformat(),
        })
        self.assertEqual(post_resp.status_code, 302)
        self.assertTrue(
            Notification.objects.filter(user=self.candidate1, title__icontains='Senior Django Engineer').exists()
        )

        client.force_login(self.candidate1)
        notif_resp = client.get('/notifications/')
        self.assertEqual(notif_resp.status_code, 200)
        self.assertContains(notif_resp, 'Senior Django Engineer')

    def test_field_date_and_numerical_validations(self):
        client = Client()
        client.force_login(self.company)

        # Past deadline & negative experience should fail validation (200 re-render, not 302 redirect)
        bad_job_resp = client.post('/company/addjob', {
            'title': 'QA Engineer',
            'description': 'Write automated tests for web applications.',
            'skills': 'Python, Pytest',
            'qualification': 'B.Tech',
            'experience': '-2 years',
            'location': 'Remote',
            'job_type': 'Remote',
            'application_deadline': (date.today() - timedelta(days=5)).isoformat(),
        })
        self.assertEqual(bad_job_resp.status_code, 200)
        self.assertFalse(Job.objects.filter(title='QA Engineer').exists())

        # Invalid phone & negative experience on profile edit should fail validation
        client.force_login(self.candidate1)
        bad_prof_resp = client.post('/student/profile/edit/', {
            'full_name': 'Alice Johnson',
            'email': 'alice@example.com',
            'phone': '12345abc',
            'experience': '-1 years',
        })
        self.assertEqual(bad_prof_resp.status_code, 200)
        self.candidate1.refresh_from_db()
        self.assertNotEqual(self.candidate1.phone, '12345abc')

        # Expired job application should be blocked
        expired_job = Job.objects.create(
            title='Expired Role',
            description='Old role whose deadline passed.',
            skills='Python',
            qualification='B.Tech',
            experience='1 year',
            location='Remote',
            job_type='Remote',
            application_deadline=date.today() - timedelta(days=1),
            company=self.company,
        )
        expired_resp = client.get(f'/apply/{expired_job.id}')
        self.assertEqual(expired_resp.status_code, 302)
