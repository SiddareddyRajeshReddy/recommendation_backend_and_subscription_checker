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
    """Get job recommendations for current user - Cookie only"""
    try:
        user, error_response = get_authenticated_user_cookie(request)
        if error_response:
            return error_response

        active_level = user.get_active_subscription_level()
        
        if active_level == 'none':
            return JsonResponse({
                'error': 'Subscription required',
                'message': 'You need a Pro or Ultra Pro subscription to access job recommendations.',
                'upgrade_url': '/api/subscription/update/'
            }, status=403)
        
        # Get top_n parameter
        try:
            top_n = int(request.GET.get('top_n', 10))
            top_n = min(top_n, 50)
        except:
            top_n = 10
        
        print(f"\n🎯 Getting recommendations for user {user.id} (subscription: {active_level}), top_n={top_n}")
        
        # Get recommendations
        results = model_manager.recommend_for_user(user.id, top_n=top_n)
        
        if not results:
            return JsonResponse({'error': 'Failed to generate recommendations'}, status=500)
        
        if 'error' in results:
            if 'Subscription required' in results.get('error', ''):
                return JsonResponse(results, status=403)
            return JsonResponse(results, status=500)
        
        return JsonResponse(results, status=200)
        
    except Exception as e:
        print(f"❌ Error in get_recommendations: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET"])
def get_model_status(request):
    """Get current model status - Public endpoint"""
    try:
        meta_path = model_manager.training_meta_file
        
        if os.path.exists(meta_path):
            with open(meta_path, 'r') as f:
                meta = json.load(f)
            
            # Count database jobs safely
            try:
                db_jobs = User.objects.count()  # Just for demo, use any model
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
                'n_clusters': meta.get('n_clusters', 0),
                'dataset_file_exists': os.path.exists(model_manager.dataset_file)
            }, status=200)
        else:
            return JsonResponse({
                'status': 'not_trained',
                'message': 'Model needs training',
                'dataset_file_exists': os.path.exists(model_manager.dataset_file)
            }, status=200)
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def retrain_model(request):
    """Force retrain model - Requires authentication"""
    try:
        user, error_response = get_authenticated_user_cookie(request)
        if error_response:
            return error_response
        
        print("\n🔄 Forcing model retraining...")
        success = model_manager.force_retrain()
        
        if success:
            return JsonResponse({
                'message': 'Model retrained successfully',
                'total_jobs': len(model_manager.engine.jobs_data) if model_manager.engine else 0
            }, status=200)
        else:
            return JsonResponse({'error': 'Failed to retrain model'}, status=500)
        
    except Exception as e:
        print(f"❌ Error in retrain_model: {e}")
        return JsonResponse({'error': str(e)}, status=500)