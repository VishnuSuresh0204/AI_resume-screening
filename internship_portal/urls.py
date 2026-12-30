from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from myapp import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.index),
    path('about', views.about),
    path('contact', views.contact),
    path('registerstudent', views.student_register),
    path('registercompany', views.company_register),
    path('login', views.login_view, name='login'),
    path('logout', views.logout_view, name='logout'),

    # Admin URLs
    path('customadmin/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('customadmin/students/', views.admin_manage_students, name='admin_manage_students'),
    path('customadmin/jobs/', views.admin_manage_jobs, name='admin_manage_jobs'),
    path('customadmin/internships/', views.admin_manage_jobs, name='admin_manage_internships'),
    path('customadmin/companies/', views.admin_manage_companies, name='admin_manage_companies'),
    path('customadmin/student/activate/<int:id>/', views.admin_activate_student, name='admin_activate_student'),
    path('customadmin/student/deactivate/<int:id>/', views.admin_deactivate_student, name='admin_deactivate_student'),
    path('customadmin/student/delete/<int:id>/', views.admin_delete_student, name='admin_delete_student'),
    path('customadmin/companies/approve/<int:id>/', views.admin_approve_company, name='admin_approve_company'),
    path('customadmin/companies/reject/<int:id>/', views.admin_reject_company, name='admin_reject_company'),

    path('adminpg', views.adminpg),
    path('clgreject', views.clgreject),
    path('clgapprove', views.clgapprove),
    path('addquestions', views.addquestions),

    # Student / Candidate URLs
    path('student/dashboard', views.student_dashboard),
    path('student/uploadresume', views.upload_resume),
    path('student/applied', views.student_applied),
    path('student/profile/', views.student_profile, name='student_profile'),
    path('student/profile/edit/', views.student_profile_edit, name='student_profile_edit'),

    # Company URLs
    path('company/dashboard', views.company_dashboard),
    path('company/addjob', views.add_job, name='add_job'),
    path('company/addinternship', views.add_job),
    path('company/jobs', views.company_jobs, name='company_jobs'),
    path('company/internships', views.company_jobs),
    path('company/job/<int:id>', views.view_single_job, name='view_company_job'),
    path('company/internship/<int:id>', views.view_single_job, name='view_company_internship'),
    path('company/job/<int:id>/edit', views.edit_job, name='edit_job'),
    path('company/internship/<int:id>/edit', views.edit_job, name='edit_internship'),
    path('company/job/<int:id>/delete', views.delete_job, name='delete_job'),
    path('company/internship/<int:id>/delete', views.delete_job, name='delete_internship'),
    path('company/job/<int:id>/ranking/', views.company_job_ranking, name='company_job_ranking'),
    path('company/job/<int:id>/extract-all/', views.extract_all_job_cvs, name='extract_all_job_cvs'),
    path('company/applicants/', views.company_applicants, name='company_applicants'),
    path('company/applicant/<int:app_id>/extract/', views.extract_applicant_cv, name='extract_applicant_cv'),
    path('company/applicant/<int:app_id>/quick-status/', views.quick_update_status, name='quick_update_status'),
    path('company/update-status/<int:app_id>/', views.update_application_status, name='update_application_status'),

    # Public & Job Application URLs
    path('jobs', views.view_jobs, name='view_jobs'),
    path('internships', views.view_jobs),
    path('job/<int:id>', views.job_detail, name='job_detail'),
    path('internship/<int:id>', views.job_detail, name='internship_detail'),
    path('apply/<int:id>', views.apply_form, name='apply_form'),
    path('browse/', views.browse_jobs, name='browse_jobs'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('notifications/<int:notif_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
