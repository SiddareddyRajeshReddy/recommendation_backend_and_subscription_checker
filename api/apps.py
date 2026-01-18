# api/apps.py
from django.apps import AppConfig
import os

class ApiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    
    def ready(self):
        """Initialize ML models on startup"""
        if os.environ.get('RUN_MAIN') == 'true':  # Avoid running twice in dev
            try:
                from .ml_model_manager import model_manager
                print("Initializing ML models...")
                model_manager.train_or_load_models()  # Changed from train_or_load_model
                print("✅ Both PRO and ULTRA PRO models ready")
            except Exception as e:
                print(f"❌ Error initializing ML models: {e}")
                import traceback
                traceback.print_exc()