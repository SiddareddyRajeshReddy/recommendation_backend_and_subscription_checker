# api/recommendation_views.py
"""
Updated recommendation views with PRO and ULTRA PRO support
"""

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from .ml_model_manager import model_manager
from .models import User
import json
import os

def get_authenticated_user_cookie(request):
    """Helper to get authenticated user using cookies only"""
    from .views import get_token_from_request, verify_token
    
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

@csrf_exempt
@require_http_methods(["GET"])
def get_recommendations(request):
    """Get job recommendations - PRO or ULTRA PRO based on subscription"""
    try:
        user, error_response = get_authenticated_user_cookie(request)
        if error_response:
            return error_response

        active_level = user.get_active_subscription_level()
        
        # Check subscription
        if active_level == 'none':
            return JsonResponse({
                'error': 'Subscription required',
                'message': 'You need a Pro or Ultra Pro subscription to access job recommendations.',
                'upgrade_url': '/api/subscription/upgrade/'
            }, status=403)
        
        # Get top_n parameter
        try:
            top_n = int(request.GET.get('top_n', 10))
            top_n = min(top_n, 50)
        except:
            top_n = 10
        
        print(f"\n🎯 Getting recommendations for user {user.id}")
        print(f"   Subscription: {active_level}")
        print(f"   Requesting top {top_n} jobs")
        
        # Get recommendations (model manager handles PRO vs ULTRA PRO)
        results = model_manager.recommend_for_user(user.id, top_n=top_n)
        
        if not results:
            return JsonResponse({'error': 'Failed to generate recommendations'}, status=500)
        
        if 'error' in results:
            if 'Subscription required' in results.get('error', ''):
                return JsonResponse(results, status=403)
            return JsonResponse(results, status=500)
        
        # Add user info to response
        response_data = {
            'user': {
                'id': user.id,
                'name': user.full_name,
                'subscription_level': active_level
            },
            'model_type': results.get('model', 'UNKNOWN'),
            **results
        }
        
        return JsonResponse(response_data, status=200)
        
    except Exception as e:
        print(f"❌ Error in get_recommendations: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_model_status(request):
    """Get current models status - Public endpoint"""
    try:
        meta_path = model_manager.training_meta_file
        
        if os.path.exists(meta_path):
            with open(meta_path, 'r') as f:
                meta = json.load(f)
            
            # Count database jobs safely
            try:
                from .models import Job
                db_jobs = Job.objects.filter(status='active').count()
            except:
                db_jobs = 0
            
            # Get dataset jobs from cache
            dataset_jobs = 0
            if os.path.exists(model_manager.processed_dataset_file):
                try:
                    with open(model_manager.processed_dataset_file, 'r') as f:
                        dataset_jobs = len(json.load(f))
                except:
                    dataset_jobs = 0
            
            return JsonResponse({
                'status': 'trained',
                'last_trained': meta.get('last_trained', 'unknown'),
                'database_jobs': db_jobs,
                'dataset_jobs': dataset_jobs,
                'total_training_jobs': meta.get('total_training_jobs', 0),
                'models': {
                    'pro': {
                        'exists': os.path.exists(model_manager.pro_model_file),
                        'n_clusters': meta.get('pro_model', {}).get('n_clusters', 0),
                        'skills': meta.get('pro_model', {}).get('skills', 0)
                    },
                    'ultra_pro': {
                        'exists': os.path.exists(model_manager.ultra_pro_model_file),
                        'n_clusters': meta.get('ultra_pro_model', {}).get('n_clusters', 0),
                        'skills': meta.get('ultra_pro_model', {}).get('skills', 0)
                    }
                },
                'dataset_file_exists': os.path.exists(model_manager.dataset_file)
            }, status=200)
        else:
            return JsonResponse({
                'status': 'not_trained',
                'message': 'Models need training',
                'dataset_file_exists': os.path.exists(model_manager.dataset_file)
            }, status=200)
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def retrain_models(request):
    """Force retrain both PRO and ULTRA PRO models - Requires authentication"""
    try:
        user, error_response = get_authenticated_user_cookie(request)
        if error_response:
            return error_response
        
        print("\n🔄 Forcing models retraining...")
        success = model_manager.force_retrain()
        
        if success:
            total_jobs = 0
            if model_manager.pro_engine:
                total_jobs = len(model_manager.pro_engine.jobs_data)
            
            return JsonResponse({
                'message': 'Both PRO and ULTRA PRO models retrained successfully',
                'total_jobs': total_jobs,
                'models': {
                    'pro': {
                        'clusters': model_manager.pro_engine.n_clusters if model_manager.pro_engine else 0,
                        'skills': len(model_manager.pro_engine.mlb.classes_) if model_manager.pro_engine else 0
                    },
                    'ultra_pro': {
                        'clusters': model_manager.ultra_pro_engine.n_clusters if model_manager.ultra_pro_engine else 0,
                        'skills': len(model_manager.ultra_pro_engine.mlb.classes_) if model_manager.ultra_pro_engine else 0
                    }
                }
            }, status=200)
        else:
            return JsonResponse({'error': 'Failed to retrain models'}, status=500)
        
    except Exception as e:
        print(f"❌ Error in retrain_models: {e}")
        return JsonResponse({'error': str(e)}, status=500)

# @csrf_exempt
# @require_http_methods(["GET"])
# def compare_recommendations(request):
#     """Compare PRO vs ULTRA PRO recommendations - For testing only"""
#     try:
#         user, error_response = get_authenticated_user_cookie(request)
#         if error_response:
#             return error_response
        
#         active_level = user.get_active_subscription_level()
        
#         # Only allow if user has Ultra Pro subscription
#         if active_level != 'ultra_pro':
#             return JsonResponse({
#                 'error': 'Ultra Pro subscription required',
#                 'message': 'This comparison feature is only available for Ultra Pro subscribers.'
#             }, status=403)
        
#         # Ensure models are loaded
#         if not model_manager.pro_engine or not model_manager.ultra_pro_engine:
#             if not model_manager.train_or_load_models():
#                 return JsonResponse({'error': 'Models not available'}, status=500)
        
#         # Get user skills
#         user_skills = model_manager.get_user_skills(user.id)
#         if not user_skills:
#             user_skills = ['python', 'javascript', 'sql']
        
#         top_n = int(request.GET.get('top_n', 10))
        
#         # Get both recommendations
#         pro_results = model_manager.pro_engine.recommend(
#             user_skills, 
#             top_n=top_n,
#             filter_source='database'
#         )
        
#         ultra_results = model_manager.ultra_pro_engine.recommend_ultra_pro(
#             user_skills,
#             top_n=top_n,
#             filter_source='database'
#         )
        
#         return JsonResponse({
#             'user': {
#                 'id': user.id,
#                 'skills': user_skills
#             },
#             'pro_recommendations': pro_results,
#             'ultra_pro_recommendations': ultra_results,
#             'comparison': {
#                 'pro_model': 'Basic skill matching with clustering',
#                 'ultra_pro_model': 'Advanced scoring with market insights',
#                 'key_differences': [
#                     'Ultra Pro uses quality scoring and market demand',
#                     'Ultra Pro provides skill development insights',
#                     'Ultra Pro includes market demand analysis',
#                     'Ultra Pro offers career growth potential assessment'
#                 ]
#             }
#         }, status=200)
        
#     except Exception as e:
#         print(f"❌ Error in compare_recommendations: {e}")
#         import traceback
#         traceback.print_exc()
#         return JsonResponse({'error': str(e)}, status=500)