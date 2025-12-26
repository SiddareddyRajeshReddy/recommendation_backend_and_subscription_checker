# api/views.py
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.hashers import make_password, check_password
from django.views.decorators.http import require_http_methods
from .models import User, Skill, UserSkill
import json
import jwt
from datetime import datetime, timedelta, timezone
from django.conf import settings

SECRET_KEY = getattr(settings, 'SECRET_KEY', 'your-secret-key-change-this')

def generate_token(user_id):
    now = datetime.now(timezone.utc)
    payload = {
        'user_id': user_id,
        'exp': now + timedelta(days=7),
        'iat': now
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def verify_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload['user_id']
    except:
        return None

def get_token_from_request(request):
    """
    Get token ONLY from cookies
    """
    token = request.COOKIES.get('auth_token')
    # DEBUG: Print cookies for troubleshooting
    # print(f"DEBUG - Cookies: {request.COOKIES}")
    # print(f"DEBUG - Auth token from cookie: {token}")
    
    return token

def get_authenticated_user(request):
    """Helper to get authenticated user using cookies only"""
    token = get_token_from_request(request)
    if not token:
        print(f"DEBUG - No auth_token cookie found")
        return None, JsonResponse({'error': 'Authentication required'}, status=401)
    
    user_id = verify_token(token)
    if not user_id:
        print(f"DEBUG - Invalid token")
        return None, JsonResponse({'error': 'Invalid token'}, status=401)
    
    try:
        user = User.objects.get(id=user_id)
        return user, None
    except User.DoesNotExist:
        return None, JsonResponse({'error': 'User not found'}, status=404)

# ============ AUTH ENDPOINTS ============
@csrf_exempt
@require_http_methods(["POST"])
def signup(request):
    try:
        data = json.loads(request.body)
        
        full_name = data.get('full_name', '').strip()
        email = data.get('email', '').strip()
        phone = data.get('phone', '').strip()
        password = data.get('password', '')
        
        if not full_name or not email or not password:
            return JsonResponse({
                'error': 'full_name, email, and password are required'
            }, status=400)
        
        if len(password) < 6:
            return JsonResponse({
                'error': 'Password must be at least 6 characters'
            }, status=400)
        
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'error': 'Email already exists'
            }, status=400)
        
        user = User.objects.create(
            full_name=full_name,
            email=email,
            phone=phone,
            password=make_password(password)
        )
        
        token = generate_token(user.id)
        
        response = JsonResponse({
            'message': 'Signup successful',
            'user': {
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'phone': user.phone,
                'subscription_level': user.subscription_level,
                'subscription_expiry': None,
                'created_at': user.created_at.isoformat()
            }
        }, status=201)
        
        # Set cookie
        response.set_cookie(
            key='auth_token',
            value=token,
            max_age=7*24*60*60,
            httponly=True,
            secure=False,
            samesite='Lax'
        )
        
        return response
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def login(request):
    try:
        data = json.loads(request.body)
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not email or not password:
            return JsonResponse({
                'error': 'email and password are required'
            }, status=400)
        
        try:
            user = User.objects.get(email=email)
            if check_password(password, user.password):
                token = generate_token(user.id)
                
                active_level = user.get_active_subscription_level()
                
                response = JsonResponse({
                    'message': 'Login successful',
                    'user': {
                        'id': user.id,
                        'full_name': user.full_name,
                        'email': user.email,
                        'phone': user.phone,
                        'subscription_level': active_level,
                        'subscription_expiry': user.subscription_expiry.isoformat() if user.subscription_expiry else None,
                        'is_subscription_active': user.is_subscription_active(),
                        'created_at': user.created_at.isoformat()
                    }
                }, status=200)
                
                # Set cookie
                response.set_cookie(
                    key='auth_token',
                    value=token,
                    max_age=7*24*60*60,
                    httponly=True,
                    secure=False,
                    samesite='Lax'
                )
                
                return response
            else:
                return JsonResponse({'error': 'Invalid credentials'}, status=401)
        except User.DoesNotExist:
            return JsonResponse({'error': 'Invalid credentials'}, status=401)
            
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def update_subscription(request):
    try:
        user, error_response = get_authenticated_user(request)
        if error_response:
            return error_response
        
        data = json.loads(request.body)
        new_level = data.get('subscription_level', '').strip()
        
        if new_level not in ['pro', 'ultra_pro']:
            return JsonResponse({
                'error': 'subscription_level must be pro or ultra_pro'
            }, status=400)
        
        # Validate upgrade paths
        current = user.get_active_subscription_level()
        valid_upgrades = {
            'none': ['pro', 'ultra_pro'],
            'pro': ['ultra_pro'],
            'ultra_pro': []
        }
        
        if new_level not in valid_upgrades.get(current, []):
            return JsonResponse({
                'error': f'Cannot upgrade from {current} to {new_level}'
            }, status=400)
        
        # Update subscription with 30-day expiry
        user.subscription_level = new_level
        user.subscription_expiry = datetime.now(timezone.utc) + timedelta(days=30)
        user.save()
        
        return JsonResponse({
            'message': 'Subscription updated successfully',
            'user': {
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'phone': user.phone,
                'subscription_level': user.subscription_level,
                'subscription_expiry': user.subscription_expiry.isoformat(),
                'updated_at': user.updated_at.isoformat()
            }
        }, status=200)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def logout(request):
    try:
        auth_token = request.COOKIES.get('auth_token')
        if auth_token:
            response = JsonResponse({
                'message': 'Logout successful'
            }, status=200)
            response.delete_cookie('auth_token')
        else:
            response = JsonResponse({
                'message': 'Unauthorised'
            }, status=401)
        
        return response
        
    except Exception as e:
        return JsonResponse({
            'message': 'Logout completed with issues',
            'error': str(e)
        }, status=200)

@csrf_exempt
@require_http_methods(["GET"])
def get_current_user(request):
    try:
        user, error_response = get_authenticated_user(request)
        if error_response:
            return error_response
        
        active_level = user.get_active_subscription_level()
        
        # Get user skills
        user_skills = UserSkill.objects.filter(user=user).select_related('skill')
        skills = [us.skill.name for us in user_skills]
        
        return JsonResponse({
            'user': {
                'id': user.id,
                'full_name': user.full_name,
                'email': user.email,
                'phone': user.phone,
                'subscription_level': active_level,
                'subscription_status': 'active' if user.is_subscription_active() else 'inactive',
                'has_premium_access': active_level in ['pro', 'ultra_pro'],
                'subscription_expiry': user.subscription_expiry.isoformat() if user.subscription_expiry else None,
                'is_subscription_active': user.is_subscription_active(),
                'skills': skills,
                'has_skills': len(skills) > 0,
                'created_at': user.created_at.isoformat(),
                'can_access_recommendations': active_level in ['pro', 'ultra_pro']
            }
        }, status=200)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_current_subscription(request):
    try:
        user, error_response = get_authenticated_user(request)
        if error_response:
            return error_response
        
        active_level = user.get_active_subscription_level()

        user_skills = UserSkill.objects.filter(user=user).select_related('skill')
        skills = [us.skill.name for us in user_skills]
        
        return JsonResponse({
            'user': {
                'id': user.id,
                'full_name': user.full_name,
                'subscription_level': active_level,
                'subscription_status': 'active' if user.is_subscription_active() else 'inactive',
                'subscription_expiry': user.subscription_expiry.isoformat() if user.subscription_expiry else None,
                'is_subscription_active': user.is_subscription_active()
            }
        }, status=200)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
# ============ SKILL MANAGEMENT ENDPOINTS ===========

@csrf_exempt
@require_http_methods(["POST"])
def add_user_skill(request):
    """Add a skill to the authenticated user"""
    try:
        user, error_response = get_authenticated_user(request)
        if error_response:
            return error_response
        
        data = json.loads(request.body)
        skill_name = data.get('skill_name', '').strip().lower()
        
        if not skill_name:
            return JsonResponse({
                'error': 'skill_name is required'
            }, status=400)
        
        # Get or create the skill
        skill, created = Skill.objects.get_or_create(
            name=skill_name,
            defaults={'description': ''}
        )
        
        # Add skill to user if not already added
        user_skill, created = UserSkill.objects.get_or_create(
            user=user,
            skill=skill
        )
        
        if created:
            message = 'Skill added successfully'
        else:
            message = 'Skill already exists for user'
        
        return JsonResponse({
            'message': message,
            'skill': {
                'id': skill.id,
                'name': skill.name,
                'description': skill.description,
                'is_new': created
            }
        }, status=201)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def add_multiple_skills(request):
    """Add multiple skills to the authenticated user at once"""
    try:
        user, error_response = get_authenticated_user(request)
        if error_response:
            return error_response
        
        data = json.loads(request.body)
        skill_names = data.get('skills', [])
        
        if not skill_names or not isinstance(skill_names, list):
            return JsonResponse({
                'error': 'skills must be a non-empty list'
            }, status=400)
        
        added_skills = []
        existing_skills = []
        errors = []
        
        for skill_name in skill_names:
            try:
                skill_name_clean = str(skill_name).strip().lower()
                if not skill_name_clean:
                    continue
                
                # Get or create the skill
                skill, skill_created = Skill.objects.get_or_create(
                    name=skill_name_clean,
                    defaults={'description': ''}
                )
                
                # Add skill to user if not already added
                user_skill, user_skill_created = UserSkill.objects.get_or_create(
                    user=user,
                    skill=skill
                )
                
                if user_skill_created:
                    added_skills.append(skill_name_clean)
                else:
                    existing_skills.append(skill_name_clean)
                    
            except Exception as e:
                errors.append(f"{skill_name}: {str(e)}")
        
        return JsonResponse({
            'message': 'Skills processed successfully',
            'added_skills': added_skills,
            'existing_skills': existing_skills,
            'total_added': len(added_skills),
            'total_existing': len(existing_skills),
            'errors': errors if errors else None
        }, status=200)
        
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
