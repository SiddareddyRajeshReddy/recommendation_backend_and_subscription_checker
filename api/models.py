from django.db import models
from datetime import datetime, timezone

class User(models.Model):
    full_name = models.CharField(max_length=200)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    password = models.CharField(max_length=255)
    subscription_level = models.CharField(
        max_length=20,
        choices=[('none', 'None'), ('pro', 'Pro'), ('ultra_pro', 'Ultra Pro')],
        default='none'
    )
    subscription_expiry = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'users'
        managed = False
    
    def is_subscription_active(self):
        """Check if user's subscription is still active"""
        if self.subscription_level == 'none':
            return False
        if not self.subscription_expiry:
            return False
        
        # Always work with timezone-aware datetimes
        now = datetime.now(timezone.utc)
        
        # If subscription_expiry is naive, assume it's UTC
        if self.subscription_expiry.tzinfo is None:
            expiry_aware = self.subscription_expiry.replace(tzinfo=timezone.utc)
        else:
            expiry_aware = self.subscription_expiry
        
        return now < expiry_aware

    def get_active_subscription_level(self):
        """Get subscription level only if active, otherwise return 'none'"""
        if self.is_subscription_active():
            return self.subscription_level
        return 'none'

class Skill(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'skills'
        managed = False

class UserSkill(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, db_column='skill_id')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'user_skills'
        managed = False
        unique_together = ('user', 'skill')

class Job(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200, blank=True, null=True)
    salary_range = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'jobs'
        managed = False

class JobSkill(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, db_column='job_id')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, db_column='skill_id')

    class Meta:
        db_table = 'job_skills'
        managed = False
        unique_together = ('job', 'skill')

class UpcomingJob(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=200, blank=True, null=True)
    salary_range = models.CharField(max_length=100, blank=True, null=True)
    scheduled_date = models.DateTimeField()
    status = models.CharField(max_length=20, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'upcoming_jobs'
        managed = False

class UpcomingJobSkill(models.Model):
    upcoming_job = models.ForeignKey(UpcomingJob, on_delete=models.CASCADE, db_column='upcoming_job_id')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, db_column='skill_id')

    class Meta:
        db_table = 'upcoming_job_skills'
        managed = False
        unique_together = ('upcoming_job', 'skill')