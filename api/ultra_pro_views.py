# api/ultra_pro_views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .models import UpcomingJob, UpcomingJobSkill, Skill
from datetime import datetime, timezone
import json

def get_authenticated_ultra_pro_user(request):
    """Helper to get authenticated user and verify Ultra Pro subscription"""
    from .views import get_token_from_request, verify_token, User
    
    token = get_token_from_request(request)
    if not token:
        return None, JsonResponse({'error': 'Authentication required'}, status=401)
    
    user_id = verify_token(token)
    if not user_id:
        return None, JsonResponse({'error': 'Invalid token'}, status=401)
    
    try:
        user = User.objects.get(id=user_id)
        active_level = user.get_active_subscription_level()
        
        # STRICT CHECK: Only Ultra Pro users allowed
        if active_level != 'ultra_pro':
            return None, JsonResponse({
                'error': 'Ultra Pro subscription required',
                'message': 'This feature is only available for Ultra Pro subscribers.',
                'upgrade_url': '/api/subscription/update/'
            }, status=403)
        
        return user, None
        
    except User.DoesNotExist:
        return None, JsonResponse({'error': 'User not found'}, status=404)
    
@csrf_exempt
@require_http_methods(["GET"])
def get_upcoming_jobs(request):
    """Get all upcoming jobs - ULTRA PRO ONLY"""
    try:
        user, error_response = get_authenticated_ultra_pro_user(request)
        if error_response:
            return error_response
        
        # Get query parameters
        limit = int(request.GET.get('limit', 20))
        offset = int(request.GET.get('offset', 0))
        
        # Get active upcoming jobs (scheduled in future)
        now = datetime.now(timezone.utc)
        upcoming_jobs = UpcomingJob.objects.filter(
            status='active',
            scheduled_date__gt=now
        ).order_by('scheduled_date')[offset:offset + limit]
        
        jobs_list = []
        for job in upcoming_jobs:
            # Get skills for this job
            job_skills = UpcomingJobSkill.objects.filter(upcoming_job=job).select_related('skill')
            skills = [js.skill.name for js in job_skills]
            
            # Calculate days until posting
            days_until = (job.scheduled_date - now).days
            
            jobs_list.append({
                'id': job.id,
                'title': job.title,
                'description': job.description,
                'location': job.location,
                'salary_range': job.salary_range,
                'scheduled_date': job.scheduled_date.isoformat(),
                'days_until_posting': max(0, days_until),
                'status': job.status,
                'skills': skills,
                'total_skills': len(skills),
                'created_at': job.created_at.isoformat(),
                'updated_at': job.updated_at.isoformat()
            })
        
        total_count = UpcomingJob.objects.filter(
            status='active',
            scheduled_date__gt=now
        ).count()
        
        return JsonResponse({
            'user_id': user.id,
            'subscription_level': 'ultra_pro',
            'upcoming_jobs': jobs_list,
            'total_jobs': total_count,
            'limit': limit,
            'offset': offset,
            'has_more': (offset + limit) < total_count
        }, status=200)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
