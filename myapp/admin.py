from django.contrib import admin
from .models import UserAccount, Job, Application, Notification

admin.site.register(UserAccount)
admin.site.register(Job)
admin.site.register(Application)
admin.site.register(Notification)
