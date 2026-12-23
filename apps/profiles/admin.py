from django.contrib import admin

from apps.profiles.models import Certification, Education, Experience, Onboarding, Profile, ProfileSkill

admin.site.register(Profile)
admin.site.register(Experience)
admin.site.register(Education)
admin.site.register(Certification)
admin.site.register(ProfileSkill)
admin.site.register(Onboarding)
