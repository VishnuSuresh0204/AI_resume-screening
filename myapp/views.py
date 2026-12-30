from collections import Counter
from datetime import date
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import UserAccount, Job, Application, Notification
from .nlp_utils import analyze_application_cv, get_student_skills, recommend_jobs_for_student
from .validators import (
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_RESUME_EXTENSIONS,
    validate_email_address,
    validate_experience_field,
    validate_job_fields,
    validate_name,
    validate_phone,
    validate_uploaded_file,
)


def index(request):
    if request.user.is_authenticated and request.user.role == 'company':
        return redirect('/company/dashboard')
    return render(request, "index.html")


def about(request):
    return render(request, 'about.html')


def contact(request):
    return render(request, 'contact.html')


def student_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if username and full_name and email and phone and password and confirm_password:
            name_err = validate_name(full_name, "Full Name")
            if name_err:
                messages.error(request, name_err)
                return render(request, 'student/register.html')

            if len(password) < 8:
                messages.error(request, 'Password must be at least 8 characters long.')
                return render(request, 'student/register.html')

            if password != confirm_password:
                messages.error(request, 'Passwords do not match!')
                return render(request, 'student/register.html')

            email_err = validate_email_address(email)
            if email_err:
                messages.error(request, email_err)
                return render(request, 'student/register.html')

            phone_err = validate_phone(phone)
            if phone_err:
                messages.error(request, phone_err)
                return render(request, 'student/register.html')

            if UserAccount.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists. Please choose a different one.')
                return render(request, 'student/register.html')

            if UserAccount.objects.filter(email=email).exists():
                messages.error(request, 'Email is already registered. Please use a different email or login.')
                return render(request, 'student/register.html')

            try:
                UserAccount.objects.create_user(
                    username=username,
                    password=password,
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    role='student',
                    visible_password=password
                )
                messages.success(request, 'Registration successful. Please login.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Error during registration: {str(e)}')
                return render(request, 'student/register.html')

    return render(request, 'student/register.html')


def company_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if username and full_name and email and phone and password and confirm_password:
            if len(full_name.strip()) < 2:
                messages.error(request, 'Company name must be at least 2 characters long.')
                return render(request, 'company/register.html')

            if len(password) < 8:
                messages.error(request, 'Password must be at least 8 characters long.')
                return render(request, 'company/register.html')

            if password != confirm_password:
                messages.error(request, 'Passwords do not match!')
                return render(request, 'company/register.html')

            email_err = validate_email_address(email)
            if email_err:
                messages.error(request, email_err)
                return render(request, 'company/register.html')

            phone_err = validate_phone(phone)
            if phone_err:
                messages.error(request, phone_err)
                return render(request, 'company/register.html')

            if UserAccount.objects.filter(username=username).exists():
                messages.error(request, 'Username already exists. Please choose a different one.')
                return render(request, 'company/register.html')

            if UserAccount.objects.filter(email=email).exists():
                messages.error(request, 'Email is already registered. Please use a different email or login.')
                return render(request, 'company/register.html')

            try:
                UserAccount.objects.create_user(
                    username=username,
                    password=password,
                    full_name=full_name,
                    email=email,
                    phone=phone,
                    role='company',
                    is_active=False,
                    visible_password=password
                )
                messages.success(request, 'Registration successful. Please wait for admin approval before logging in.')
                return redirect('login')
            except Exception as e:
                messages.error(request, f'Error during registration: {str(e)}')
                return render(request, 'company/register.html')

    return render(request, 'company/register.html')


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.role == "company" and not user.is_active:
                messages.error(request, "Your company account is pending admin approval.")
                return redirect('/login')

            login(request, user)

            if user.role == 'student':
                return redirect('/student/dashboard')
            elif user.role == 'company':
                return redirect('/company/dashboard')
            elif user.role == 'admin':
                return redirect('/customadmin/dashboard/')
        else:
            messages.error(request, 'Invalid username or password')

    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    return redirect('/')


def adminpg(request):
    return render(request, 'admin/admin.html')


def clgreject(request):
    return render(request, 'admin/clgreject.html')


def clgapprove(request):
    return render(request, 'admin/clgapprove.html')


def addquestions(request):
    return render(request, 'admin/addquestions.html')


def student_dashboard(request):
    recommended_jobs = []
    student_skills = []
    if request.user.is_authenticated and request.user.role == 'student':
        applied_ids = Application.objects.filter(student=request.user).values_list('job_id', flat=True)
        open_jobs = Job.objects.exclude(id__in=applied_ids).select_related('company').order_by('-created_at')
        student_skills = get_student_skills(request.user)
        recommended_jobs = recommend_jobs_for_student(request.user, open_jobs, limit=4)

    return render(request, 'student/dashboard.html', {
        'recommended_jobs': recommended_jobs,
        'student_skills': student_skills,
    })


@login_required(login_url='/login')
def company_dashboard(request):
    if request.user.role != "company":
        return redirect('/login')

    if not request.user.is_active:
        messages.error(request, "Your company account is pending admin approval.")
        return redirect('/login')

    total_jobs = Job.objects.filter(company=request.user).count()
    total_applicants = Application.objects.filter(job__company=request.user).count()
    shortlisted_count = Application.objects.filter(job__company=request.user, status='Shortlisted').count()

    return render(request, 'company/dashboard.html', {
        'total_jobs': total_jobs,
        'total_applicants': total_applicants,
        'shortlisted_count': shortlisted_count,
    })


def add_job(request):
    if not request.user.is_authenticated or request.user.role != 'company':
        return redirect('/login')

    if request.method == 'POST':
        valid_types = {choice[0] for choice in Job.JOB_TYPE_CHOICES}
        errors = validate_job_fields(request.POST, valid_types)
        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'company/add_internship.html', {
                'job_types': Job.JOB_TYPE_CHOICES,
                'today': date.today(),
            })

        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        skills = request.POST.get('skills', '').strip()
        qualification = request.POST.get('qualification', '').strip()
        experience = request.POST.get('experience', '').strip()
        location = request.POST.get('location', 'Remote').strip()
        job_type = request.POST.get('job_type', 'Full-Time').strip()
        application_deadline = request.POST.get('application_deadline', '').strip()

        new_job = Job.objects.create(
            title=title,
            description=description,
            skills=skills,
            qualification=qualification,
            experience=experience,
            location=location,
            job_type=job_type,
            application_deadline=application_deadline,
            company=request.user
        )
        # Notify candidates (with tailored skill-match alert when skills overlap)
        req_skills_lower = {s.lower() for s in new_job.get_skills_list()}
        for cand in UserAccount.objects.filter(role='student', is_active=True):
            cand_skills = {s.lower() for s in get_student_skills(cand)}
            overlap = req_skills_lower & cand_skills
            if overlap:
                notif_title = f"Skill Match Alert: {new_job.title}"
                notif_msg = f"{request.user.full_name} posted a {new_job.job_type} role in {new_job.location} matching your skills ({', '.join(sorted(overlap))})."
            else:
                notif_title = f"New Job Posted: {new_job.title}"
                notif_msg = f"{request.user.full_name} posted a new {new_job.job_type} job in {new_job.location}."
            Notification.objects.create(
                user=cand,
                title=notif_title,
                message=notif_msg,
                link=f"/job/{new_job.id}",
            )
        messages.success(request, 'Job posted successfully!')
        return redirect('/company/jobs')

    return render(request, 'company/add_internship.html', {
        'job_types': Job.JOB_TYPE_CHOICES,
        'today': date.today(),
    })


def company_jobs(request):
    if not request.user.is_authenticated or request.user.role != 'company':
        return redirect('/login')

    jobs = Job.objects.filter(company=request.user).order_by('-created_at')
    return render(request, 'company/internships.html', {'jobs': jobs})


def upload_resume(request):
    if not request.user.is_authenticated or request.user.role != 'student':
        return redirect('/login')

    if request.method == 'POST':
        if 'resume' in request.FILES:
            resume_file = request.FILES['resume']
            file_err = validate_uploaded_file(resume_file, ALLOWED_RESUME_EXTENSIONS, "CV / Resume")
            if file_err:
                messages.error(request, file_err)
                return render(request, 'student/upload_resume.html')
            request.user.resume = resume_file
            request.user.save()
            messages.success(request, 'Resume uploaded successfully!')
            return redirect('/student/dashboard')
        else:
            messages.error(request, 'Please select a resume file')

    return render(request, 'student/upload_resume.html')


def view_jobs(request):
    search_title = request.GET.get('title', '').strip()
    search_skills = request.GET.get('skills', '').strip()
    search_location = request.GET.get('location', '').strip()
    search_type = request.GET.get('job_type', '').strip()

    jobs = Job.objects.all().select_related('company').order_by('-created_at')

    if search_title:
        jobs = jobs.filter(title__icontains=search_title)

    if search_skills:
        skill_terms = [s.strip() for s in search_skills.split(',') if s.strip()]
        skill_q = Q()
        for term in skill_terms:
            skill_q |= Q(skills__icontains=term)
        if skill_q:
            jobs = jobs.filter(skill_q)

    if search_location:
        jobs = jobs.filter(location__icontains=search_location)

    if search_type:
        jobs = jobs.filter(job_type__iexact=search_type)

    applied_jobs = []
    recommended_jobs = []
    if request.user.is_authenticated and request.user.role == 'student':
        applied_jobs = list(Application.objects.filter(student=request.user).values_list('job_id', flat=True))
        open_jobs = Job.objects.exclude(id__in=applied_jobs).select_related('company').order_by('-created_at')
        recommended_jobs = recommend_jobs_for_student(request.user, open_jobs, limit=4)

    return render(request, 'student/internships.html', {
        'jobs': jobs,
        'applied_jobs': applied_jobs,
        'recommended_jobs': recommended_jobs,
        'job_types': Job.JOB_TYPE_CHOICES,
    })


def job_detail(request, id):
    job = get_object_or_404(Job, id=id)

    has_applied = False
    if request.user.is_authenticated and request.user.role == 'student':
        has_applied = Application.objects.filter(student=request.user, job=job).exists()

    return render(request, 'student/internship_detail.html', {
        'job': job,
        'has_applied': has_applied,
        'skills': job.get_skills_list(),
    })


def apply_job(request, id):
    if not request.user.is_authenticated or request.user.role != 'student':
        return redirect('/login')

    job = get_object_or_404(Job, id=id)

    if not request.user.resume:
        messages.warning(request, 'Please upload your resume before applying for jobs.')
        return redirect('/student/uploadresume')

    if Application.objects.filter(student=request.user, job=job).exists():
        messages.error(request, 'You have already applied for this job.')
        return redirect('/jobs')

    app = Application.objects.create(
        student=request.user,
        job=job,
        name=request.user.full_name,
        email=request.user.email,
        phone=request.user.phone,
        resume=request.user.resume
    )
    analyze_application_cv(app)
    Notification.objects.create(
        user=job.company,
        title=f"New Applicant for {job.title}",
        message=f"{app.extracted_name or app.name} applied ({app.match_percentage}% match).",
        link=f"/company/job/{job.id}/ranking/",
    )

    messages.success(request, 'Application submitted successfully!')
    return redirect('/jobs')


def student_applied(request):
    if not request.user.is_authenticated or request.user.role != 'student':
        return redirect('/login')

    applications = Application.objects.filter(student=request.user).select_related('job', 'job__company').order_by('-applied_at')
    return render(request, 'student/applied.html', {'applications': applications})


@login_required(login_url='/login')
def view_single_job(request, id):
    if not request.user.is_authenticated or request.user.role != 'company':
        messages.error(request, 'You do not have permission to view this page.')
        return redirect('/login')

    try:
        job = Job.objects.get(id=id, company=request.user)
        applications = Application.objects.filter(job=job).order_by('-match_percentage', '-applied_at')
        skills_list = job.get_skills_list()

        return render(request, 'company/view_internship.html', {
            'job': job,
            'applications': applications,
            'skills': skills_list,
        })

    except Job.DoesNotExist:
        messages.error(request, 'Job not found or you do not have permission to view it.')
        return redirect('/company/jobs')


@login_required(login_url='/login')
def edit_job(request, id):
    if not request.user.is_authenticated or request.user.role != 'company':
        messages.error(request, 'You do not have permission to edit jobs.')
        return redirect('/login')

    try:
        job = Job.objects.get(id=id, company=request.user)

        if request.method == 'POST':
            valid_types = {choice[0] for choice in Job.JOB_TYPE_CHOICES}
            errors = validate_job_fields(request.POST, valid_types)
            if errors:
                for err in errors:
                    messages.error(request, err)
                return render(request, 'company/edit_internship.html', {
                    'job': job,
                    'job_types': Job.JOB_TYPE_CHOICES,
                    'today': date.today(),
                })

            job.title = request.POST.get('title', '').strip()
            job.description = request.POST.get('description', '').strip()
            job.skills = request.POST.get('skills', '').strip()
            job.qualification = request.POST.get('qualification', '').strip()
            job.experience = request.POST.get('experience', '').strip()
            job.location = request.POST.get('location', 'Remote').strip()
            job.job_type = request.POST.get('job_type', 'Full-Time').strip()
            job.application_deadline = request.POST.get('application_deadline', '').strip()
            job.save()
            messages.success(request, 'Job updated successfully!')
            return redirect('view_company_job', id=job.id)

        return render(request, 'company/edit_internship.html', {
            'job': job,
            'job_types': Job.JOB_TYPE_CHOICES,
            'today': date.today(),
        })

    except Job.DoesNotExist:
        messages.error(request, 'Job not found or you do not have permission to edit it.')
        return redirect('/company/jobs')


@login_required(login_url='/login')
def delete_job(request, id):
    if not request.user.is_authenticated or request.user.role != 'company':
        messages.error(request, 'You do not have permission to delete jobs.')
        return redirect('/login')

    try:
        job = Job.objects.get(id=id, company=request.user)
        job.delete()
        messages.success(request, 'Job deleted successfully!')
    except Job.DoesNotExist:
        messages.error(request, 'Job not found or you do not have permission to delete it.')

    return redirect('/company/jobs')


@login_required(login_url='/login')
def apply_form(request, id):
    if request.user.role != "student":
        return redirect('/login')

    job = get_object_or_404(Job, id=id)

    if job.application_deadline and job.application_deadline < date.today():
        messages.error(request, "The application deadline for this job has passed.")
        return redirect('job_detail', id=job.id)

    if Application.objects.filter(student=request.user, job=job).exists():
        messages.info(request, "You have already applied for this job.")
        return redirect('/student/applied')

    if request.method == "POST":
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        uploaded_resume = request.FILES.get('resume')
        resume = uploaded_resume or request.user.resume

        if not name:
            messages.error(request, "Name is missing.")
            return redirect(f"/apply/{id}")

        if len(address) < 5:
            messages.error(request, "Please enter a valid address (at least 5 characters).")
            return redirect(f"/apply/{id}")

        if phone:
            phone_err = validate_phone(phone)
            if phone_err:
                messages.error(request, phone_err)
                return redirect(f"/apply/{id}")

        if not resume:
            messages.error(request, "Please upload your CV / Resume.")
            return redirect(f"/apply/{id}")

        if uploaded_resume:
            file_err = validate_uploaded_file(uploaded_resume, ALLOWED_RESUME_EXTENSIONS, "CV / Resume")
            if file_err:
                messages.error(request, file_err)
                return redirect(f"/apply/{id}")

        app = Application.objects.create(
            student=request.user,
            job=job,
            name=name,
            email=email,
            phone=phone,
            address=address,
            resume=resume,
        )
        analyze_application_cv(app)
        Notification.objects.create(
            user=job.company,
            title=f"New Applicant for {job.title}",
            message=f"{app.extracted_name or app.name} applied ({app.match_percentage}% match).",
            link=f"/company/job/{job.id}/ranking/",
        )

        messages.success(request, "Application submitted and CV analyzed successfully!")
        return redirect('/student/applied')

    return render(request, 'student/apply_form.html', {
        'job': job,
        'student': request.user
    })


@login_required(login_url='/login')
def company_applicants(request):
    if not request.user.is_authenticated or request.user.role != "company":
        messages.error(request, "You need to be logged in as a company to view applicants.")
        return redirect('login')

    company_jobs_qs = Job.objects.filter(company=request.user).order_by('-created_at')
    selected_job_id = request.GET.get('job_id', '').strip()
    selected_status = request.GET.get('status', '').strip()

    applications = Application.objects.filter(job__company=request.user).select_related('student', 'job')

    if selected_job_id:
        applications = applications.filter(job_id=selected_job_id)
    if selected_status:
        applications = applications.filter(status=selected_status)

    applications = applications.order_by('-match_percentage', '-applied_at')

    return render(request, 'company/applicants.html', {
        'applications': applications,
        'company_jobs': company_jobs_qs,
        'selected_job_id': selected_job_id,
        'selected_status': selected_status,
        'status_choices': Application.STATUS_CHOICES,
    })


@login_required(login_url='/login')
def company_job_ranking(request, id):
    if not request.user.is_authenticated or request.user.role != "company":
        messages.error(request, "You need to be logged in as a company to view rankings.")
        return redirect('login')

    job = get_object_or_404(Job, id=id, company=request.user)
    applications = Application.objects.filter(job=job).select_related('student').order_by('-match_percentage', '-applied_at')

    # Compute job-level skill gap summary across all applicants
    missing_counter = Counter()
    for app in applications:
        if not app.cv_extracted_at and (app.resume or app.student.resume):
            analyze_application_cv(app)
        for skill in app.get_missing_skills_list():
            missing_counter[skill] += 1

    # Re-fetch sorted after any auto-analysis
    applications = Application.objects.filter(job=job).select_related('student').order_by('-match_percentage', '-applied_at')

    skill_gap_summary = [
        {
            'skill': skill,
            'missing_count': count,
            'total_applicants': applications.count(),
            'gap_percent': round((count / applications.count()) * 100, 1) if applications.count() else 0,
        }
        for skill, count in missing_counter.most_common()
    ]

    shortlisted_count = applications.filter(status='Shortlisted').count()

    return render(request, 'company/job_ranking.html', {
        'job': job,
        'applications': applications,
        'required_skills': job.get_skills_list(),
        'skill_gap_summary': skill_gap_summary,
        'shortlisted_count': shortlisted_count,
    })


@login_required(login_url='/login')
def extract_applicant_cv(request, app_id):
    if not request.user.is_authenticated or request.user.role != "company":
        return redirect('login')

    application = get_object_or_404(Application, id=app_id, job__company=request.user)
    analyze_application_cv(application)
    messages.success(
        request,
        f"CV analyzed for {application.extracted_name or application.name}: {application.match_percentage}% match."
    )
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER') or f"/company/job/{application.job.id}/ranking/"
    return redirect(next_url)


@login_required(login_url='/login')
def extract_all_job_cvs(request, id):
    if not request.user.is_authenticated or request.user.role != "company":
        return redirect('login')

    job = get_object_or_404(Job, id=id, company=request.user)
    applications = Application.objects.filter(job=job)
    for app in applications:
        analyze_application_cv(app)

    messages.success(request, f"Extracted and ranked {applications.count()} applicant CV(s) for {job.title}.")
    return redirect('company_job_ranking', id=job.id)


@login_required(login_url='/login')
def quick_update_status(request, app_id):
    if not request.user.is_authenticated or request.user.role != "company":
        return redirect('login')

    application = get_object_or_404(Application, id=app_id, job__company=request.user)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ['Applied', 'Under Review', 'Shortlisted', 'Accepted', 'Rejected']:
            application.status = new_status
            application.save()
            Notification.objects.create(
                user=application.student,
                title=f"Application Status: {new_status}",
                message=f"Your application for {application.job.title} at {application.job.company.full_name} is now {new_status}.",
                link="/student/applied",
            )
            messages.success(request, f"{application.extracted_name or application.name} marked as {new_status}.")
        else:
            messages.error(request, "Invalid status.")

    next_url = request.POST.get('next') or request.META.get('HTTP_REFERER') or 'company_applicants'
    return redirect(next_url)


@login_required(login_url='/login')
def update_application_status(request, app_id):
    if not request.user.is_authenticated or request.user.role != "company":
        messages.error(request, "You don't have permission to access this page.")
        return redirect('login')

    try:
        application = Application.objects.select_related('job').get(id=app_id, job__company=request.user)
    except Application.DoesNotExist:
        messages.error(request, "Application not found or you don't have permission to view it.")
        return redirect('company_applicants')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ['Applied', 'Under Review', 'Shortlisted', 'Accepted', 'Rejected']:
            application.status = new_status
            application.save()
            Notification.objects.create(
                user=application.student,
                title=f"Application Status: {new_status}",
                message=f"Your application for {application.job.title} at {application.job.company.full_name} is now {new_status}.",
                link="/student/applied",
            )
            messages.success(request, 'Application status updated successfully.')
            return redirect('company_applicants')
        else:
            messages.error(request, 'Invalid status selected.')

    return render(request, 'company/update_status.html', {
        'application': application
    })


@login_required(login_url='/login')
def student_profile_edit(request):
    if request.user.role != 'student':
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('/')

    student = request.user

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        address = request.POST.get('address', '').strip()
        qualification = request.POST.get('qualification', '').strip()
        experience = request.POST.get('experience', '').strip()
        skills = request.POST.get('skills', '').strip()

        errors = []
        name_err = validate_name(full_name, "Full Name")
        if name_err:
            errors.append(name_err)
        email_err = validate_email_address(email)
        if email_err:
            errors.append(email_err)
        if phone:
            phone_err = validate_phone(phone)
            if phone_err:
                errors.append(phone_err)
        exp_err = validate_experience_field(experience, required=False)
        if exp_err:
            errors.append(exp_err)

        img_file = request.FILES.get('profile_image')
        if img_file:
            img_err = validate_uploaded_file(img_file, ALLOWED_IMAGE_EXTENSIONS, "Profile Image")
            if img_err:
                errors.append(img_err)

        resume_file = request.FILES.get('resume')
        if resume_file:
            res_err = validate_uploaded_file(resume_file, ALLOWED_RESUME_EXTENSIONS, "CV / Resume")
            if res_err:
                errors.append(res_err)

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'student/edit_profile.html', {'student': student})

        student.full_name = full_name
        student.email = email
        student.phone = phone
        student.address = address
        student.qualification = qualification
        student.experience = experience
        student.skills = skills

        if img_file:
            if student.profile_image:
                student.profile_image.delete(save=False)
            student.profile_image = img_file

        if resume_file:
            if student.resume:
                student.resume.delete(save=False)
            student.resume = resume_file

        student.save()
        messages.success(request, "Profile updated successfully!")
        return redirect('student_profile')

    return render(request, 'student/edit_profile.html', {
        'student': student
    })


@login_required(login_url='/login')
def student_profile(request):
    if request.user.role != "student":
        return redirect('/login')

    applications = Application.objects.filter(student=request.user).select_related('job')
    skills_list = [s.strip() for s in request.user.skills.split(',') if s.strip()] if request.user.skills else []

    return render(request, 'student/profile.html', {
        'student': request.user,
        'skills_list': skills_list,
        'total_applied': applications.count(),
        'shortlisted_count': applications.filter(status='Shortlisted').count(),
        'accepted_count': applications.filter(status='Accepted').count(),
    })


def admin_dashboard(request):
    if not request.user.is_authenticated or request.user.role != "admin":
        return redirect('/admin/login/')

    students_count = UserAccount.objects.filter(role='student').count()
    companies_count = UserAccount.objects.filter(role='company').count()
    active_jobs = Job.objects.filter(company__is_active=True).count()
    applications_count = Application.objects.count()

    recent_jobs = Job.objects.select_related('company').order_by('-created_at')[:5]
    recent_applications = Application.objects.select_related('student', 'job').order_by('-applied_at')[:5]

    context = {
        'students_count': students_count,
        'companies_count': companies_count,
        'active_jobs': active_jobs,
        'applications_count': applications_count,
        'recent_jobs': recent_jobs,
        'recent_applications': recent_applications,
    }

    return render(request, 'customadmin/dashboard.html', context)


@login_required(login_url='/login')
def admin_manage_students(request):
    if not request.user.is_authenticated or request.user.role != 'admin':
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('/admin/login/')

    students = UserAccount.objects.filter(role='student').order_by('-date_joined')
    return render(request, 'customadmin/manage_students.html', {'students': students})


@login_required(login_url='/login')
def admin_activate_student(request, id):
    if not request.user.is_authenticated or request.user.role != 'admin':
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('/admin/login/')

    try:
        student = UserAccount.objects.get(id=id, role='student')
        student.is_active = True
        student.save()
        messages.success(request, f'Candidate {student.username} has been activated successfully.')
    except UserAccount.DoesNotExist:
        messages.error(request, 'Candidate not found.')

    return redirect('admin_manage_students')


@login_required(login_url='/login')
def admin_deactivate_student(request, id):
    if not request.user.is_authenticated or request.user.role != 'admin':
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('/admin/login/')

    try:
        student = UserAccount.objects.get(id=id, role='student')
        student.is_active = False
        student.save()
        messages.success(request, f'Candidate {student.username} has been deactivated successfully.')
    except UserAccount.DoesNotExist:
        messages.error(request, 'Candidate not found.')

    return redirect('admin_manage_students')


@login_required(login_url='/login')
def admin_delete_student(request, id):
    if not request.user.is_authenticated or request.user.role != 'admin':
        messages.error(request, 'You do not have permission to perform this action.')
        return redirect('/admin/login/')

    try:
        student = UserAccount.objects.get(id=id, role='student')
        username = student.username
        student.delete()
        messages.success(request, f'Candidate {username} has been deleted successfully.')
    except UserAccount.DoesNotExist:
        messages.error(request, 'Candidate not found.')

    return redirect('admin_manage_students')


@login_required
def admin_manage_jobs(request):
    if not request.user.is_authenticated or request.user.role != 'admin':
        return redirect('/login')

    jobs = Job.objects.select_related('company').all().order_by('-created_at')
    active_companies = Job.objects.values('company').distinct().count()

    return render(request, 'customadmin/internships.html', {
        'jobs': jobs,
        'active_companies': active_companies,
    })


@login_required
def admin_manage_companies(request):
    if not request.user.is_authenticated or request.user.role != 'admin':
        return redirect('/login')

    companies = UserAccount.objects.filter(role='company')

    total_companies = companies.count()
    active_companies = companies.filter(is_active=True).count()
    pending_companies = companies.filter(is_active=False).count()

    return render(request, 'customadmin/companies.html', {
        'companies': companies,
        'total_companies': total_companies,
        'active_companies': active_companies,
        'pending_companies': pending_companies,
    })


@login_required(login_url='/login')
def admin_approve_company(request, id):
    if request.user.role != "admin":
        return redirect('/')

    company = UserAccount.objects.get(id=id, role="company")
    company.is_active = True
    company.save()

    messages.success(request, "Company approved successfully!")
    return redirect('/customadmin/companies/')


@login_required(login_url='/login')
def admin_reject_company(request, id):
    if request.user.role != "admin":
        return redirect('/')

    company = UserAccount.objects.get(id=id, role="company")
    company.delete()

    messages.error(request, "Company rejected and removed from the system.")
    return redirect('/customadmin/companies/')


def browse_jobs(request):
    search_title = request.GET.get('title', '').strip()
    search_skills = request.GET.get('skills', '').strip()
    search_location = request.GET.get('location', '').strip()
    search_type = request.GET.get('job_type', '').strip()

    jobs = Job.objects.all().order_by('-created_at')

    if search_title:
        jobs = jobs.filter(title__icontains=search_title)

    if search_skills:
        skill_terms = [s.strip() for s in search_skills.split(',') if s.strip()]
        skill_q = Q()
        for term in skill_terms:
            skill_q |= Q(skills__icontains=term)
        if skill_q:
            jobs = jobs.filter(skill_q)

    if search_location:
        jobs = jobs.filter(location__icontains=search_location)

    if search_type:
        jobs = jobs.filter(job_type__iexact=search_type)

    return render(request, 'browse.html', {
        'jobs': jobs,
        'search_title': search_title,
        'search_skills': search_skills,
        'search_location': search_location,
        'search_type': search_type,
        'job_types': Job.JOB_TYPE_CHOICES,
    })


@login_required(login_url='/login')
def notifications_view(request):
    notifications = Notification.objects.filter(user=request.user)
    return render(request, 'notifications.html', {
        'notifications': notifications,
    })


@login_required(login_url='/login')
def mark_notification_read(request, notif_id):
    notif = get_object_or_404(Notification, id=notif_id, user=request.user)
    notif.is_read = True
    notif.save()
    if notif.link:
        return redirect(notif.link)
    return redirect('notifications')


@login_required(login_url='/login')
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('notifications')
