from django.db import models
from django.contrib.auth.models import AbstractUser


class UserAccount(AbstractUser):
    ROLE_CHOICES = [
        ('admin', 'admin'),
        ('student', 'Student'),
        ('company', 'Company'),
    ]

    full_name = models.CharField(max_length=100)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='student')
    profile_image = models.ImageField(upload_to='profile_images/', null=True, blank=True)
    address = models.TextField(blank=True, default='')
    qualification = models.CharField(max_length=255, blank=True, default='')
    experience = models.CharField(max_length=100, blank=True, default='')
    skills = models.CharField(max_length=500, blank=True, default='')
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)

    # This field is for demo purposes only to see plain passwords in DB
    visible_password = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return self.username


class Job(models.Model):
    JOB_TYPE_CHOICES = [
        ('Full-Time', 'Full-Time'),
        ('Part-Time', 'Part-Time'),
        ('Contract', 'Contract'),
        ('Remote', 'Remote'),
        ('Hybrid', 'Hybrid'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField()
    skills = models.CharField(max_length=500)
    qualification = models.CharField(max_length=255, default='Any Graduate')
    experience = models.CharField(max_length=100, default='0-1 years')
    location = models.CharField(max_length=255, default='Remote')
    job_type = models.CharField(max_length=50, choices=JOB_TYPE_CHOICES, default='Full-Time')
    application_deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    company = models.ForeignKey(UserAccount, on_delete=models.CASCADE)

    def __str__(self):
        return self.title

    def get_skills_list(self):
        return [s.strip() for s in self.skills.split(',') if s.strip()]


class Application(models.Model):
    STATUS_CHOICES = [
        ('Applied', 'Applied'),
        ('Under Review', 'Under Review'),
        ('Shortlisted', 'Shortlisted'),
        ('Accepted', 'Accepted'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(UserAccount, on_delete=models.CASCADE, related_name='applications')
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    name = models.CharField(max_length=150, blank=True, default='')
    email = models.EmailField(blank=True, default='')
    phone = models.CharField(max_length=20, blank=True, default='')
    address = models.TextField(blank=True, default='')
    resume = models.FileField(upload_to='applications/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Applied')
    applied_at = models.DateTimeField(auto_now_add=True)

    # NLP CV Extraction & Job Matching fields
    extracted_name = models.CharField(max_length=150, blank=True, default='')
    extracted_email = models.CharField(max_length=150, blank=True, default='')
    extracted_phone = models.CharField(max_length=50, blank=True, default='')
    extracted_skills = models.TextField(blank=True, default='')
    extracted_qualification = models.CharField(max_length=255, blank=True, default='')
    extracted_experience = models.CharField(max_length=100, blank=True, default='')
    extracted_experience_years = models.FloatField(null=True, blank=True)
    extracted_text = models.TextField(blank=True, default='')
    match_percentage = models.FloatField(default=0.0)
    matched_skills = models.TextField(blank=True, default='')
    missing_skills = models.TextField(blank=True, default='')
    match_details = models.JSONField(default=dict, blank=True)
    cv_extracted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('student', 'job')

    def __str__(self):
        return f"{self.student.username} - {self.job.title}"

    def get_extracted_skills_list(self):
        return [s.strip() for s in self.extracted_skills.split(',') if s.strip()]

    def get_matched_skills_list(self):
        return [s.strip() for s in self.matched_skills.split(',') if s.strip()]

    def get_missing_skills_list(self):
        return [s.strip() for s in self.missing_skills.split(',') if s.strip()]


class Notification(models.Model):
    user = models.ForeignKey(UserAccount, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True, default='')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - {self.title}"
