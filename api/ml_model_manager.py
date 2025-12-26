import os
import pickle
import json
import pandas as pd
from datetime import datetime, timedelta
from django.conf import settings
from .ml_engine import JobRecommendationEngine
from .dataset_processor import DatasetProcessor

class ModelManager:
    """Manages ML model training - works even with empty database"""
    
    def __init__(self):
        self.model_file = os.path.join(settings.BASE_DIR, 'ml_model.pkl')
        self.training_meta_file = os.path.join(settings.BASE_DIR, 'training_metadata.json')
        self.dataset_file = os.path.join(settings.BASE_DIR, 'job_market.csv')
        self.processed_dataset_file = os.path.join(settings.BASE_DIR, 'processed_jobs.json')
        
        self.engine = None
        self.job_count_threshold = 50
        self.retrain_interval_days = 7
    
    def should_retrain(self):
        """Check if model needs retraining"""
        if not os.path.exists(self.training_meta_file):
            print("No training metadata found - needs training")
            return True
        
        try:
            with open(self.training_meta_file, 'r') as f:
                meta = json.load(f)
            
            # Check time interval
            last_trained = datetime.fromisoformat(meta['last_trained'])
            days_since = (datetime.now() - last_trained).days
            
            if days_since >= self.retrain_interval_days:
                print(f"Retraining needed: {days_since} days since last training")
                return True
            
            return False
        except Exception as e:
            print(f"Error reading training metadata: {e}")
            return True
    
    def get_dataset_jobs(self):
        """STRICTLY load and process dataset CSV file"""
        if not os.path.exists(self.dataset_file):
            raise FileNotFoundError(
                f"Dataset file not found at: {self.dataset_file}\n"
                f"Please place your job_market.csv in the project root directory."
            )
        
        # Use cached processed data if exists
        if os.path.exists(self.processed_dataset_file):
            try:
                processed = DatasetProcessor.load_processed_data(self.processed_dataset_file)
                print(f"✓ Loaded {len(processed)} jobs from processed cache")
                return processed
            except Exception as e:
                print(f"Cache corrupted, reprocessing: {e}")
        
        # Process CSV
        print(f"Processing dataset: {self.dataset_file}")
        dataset_jobs = DatasetProcessor.load_and_process_csv(self.dataset_file)
        
        if not dataset_jobs:
            raise ValueError(f"No jobs found in dataset file: {self.dataset_file}")
        
        # Cache processed data
        DatasetProcessor.save_processed_data(dataset_jobs, self.processed_dataset_file)
        print(f"✓ Processed {len(dataset_jobs)} jobs from dataset")
        
        return dataset_jobs
    
    def get_database_jobs(self):
        """STRICTLY get jobs from database - returns empty list if fails"""
        try:
            from .models import Job, JobSkill, Skill
            jobs = Job.objects.filter(status='active')
            if not jobs.exists():
                print("⚠ No jobs in database (table is empty)")
                return []
            
            job_data = []
            for job in jobs:
                # Get skills for this job
                job_skills = JobSkill.objects.filter(job=job).select_related('skill')
                skills = [js.skill.name.lower() for js in job_skills]
                
                job_data.append({
                    'id': job.id,
                    'title': job.title,
                    'skills': skills,
                    'salary': job.salary_range or "$50k-$100k",
                    'source': 'database'
                })
            
            print(f"✓ Loaded {len(job_data)} jobs from database")
            return job_data
            
        except Exception as e:
            print(f"⚠ Could not load database jobs (tables may not exist): {e}")
            return []
    
    def get_combined_training_data(self):
        """Get training data: dataset FIRST, database SECOND"""
        print("\n" + "="*50)
        print("COLLECTING TRAINING DATA")
        print("="*50)
        
        # 1. Always try dataset first (required)
        try:
            dataset_jobs = self.get_dataset_jobs()
        except Exception as e:
            print(f"❌ CRITICAL: {e}")
            print("Model cannot be trained without dataset.")
            raise
        
        # 2. Try database (optional - can be empty)
        db_jobs = self.get_database_jobs()
        
        # 3. Combine
        all_jobs = dataset_jobs + db_jobs
        
        print(f"\n📊 TRAINING DATA SUMMARY:")
        print(f"   Dataset jobs: {len(dataset_jobs)}")
        print(f"   Database jobs: {len(db_jobs)}")
        print(f"   Total jobs: {len(all_jobs)}")
        print("="*50)
        
        return all_jobs
    
    def train_or_load_model(self):
        """Train model if needed, otherwise load existing"""
        if os.path.exists(self.model_file) and not self.should_retrain():
            print("\n🔄 Loading existing model...")
            try:
                self.engine = JobRecommendationEngine(n_clusters=8)
                self.engine.load_model(self.model_file)
                print("✅ Model loaded successfully")
                return True
            except Exception as e:
                print(f"❌ Failed to load model: {e}")
                print("Retraining...")
        
        print("\n🎯 Training new model...")
        return self.retrain_model()
    
    def retrain_model(self):
        """Retrain the model with combined data"""
        try:
            # Get training data
            all_jobs = self.get_combined_training_data()
            
            if not all_jobs:
                raise ValueError("No training data available")
            
            # Determine optimal number of clusters
            n_clusters = min(10, len(all_jobs) // 10)
            if n_clusters < 2:
                n_clusters = 2
            
            # Initialize and train engine
            self.engine = JobRecommendationEngine(n_clusters=n_clusters)
            self.engine.prepare_and_train(all_jobs)
            
            # Save model
            self.engine.save_model(self.model_file)
            
            # Save training metadata
            meta = {
                'last_trained': datetime.now().isoformat(),
                'total_training_jobs': len(all_jobs),
                'n_clusters': self.engine.n_clusters,
                'dataset_jobs': len([j for j in all_jobs if j.get('source') == 'dataset']),
                'database_jobs': len([j for j in all_jobs if j.get('source') == 'database'])
            }
            
            with open(self.training_meta_file, 'w') as f:
                json.dump(meta, f, indent=2)
            
            print("\n✅ Model trained successfully!")
            print(f"   Total jobs: {len(all_jobs)}")
            print(f"   Skills: {len(self.engine.mlb.classes_)}")
            print(f"   Clusters: {self.engine.n_clusters}")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Error training model: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_user_skills(self, user_id):
        """Get skills for a specific user"""
        try:
            from .models import UserSkill
            user_skills = UserSkill.objects.filter(user_id=user_id).select_related('skill')
            return [us.skill.name.lower() for us in user_skills]
        except Exception as e:
            # If user has no skills or table doesn't exist
            print(f"⚠ Could not get user skills: {e}")
            return []
    
    def recommend_for_user(self, user_id, top_n=10):
        """Get recommendations for a specific user - STRICT subscription check"""
        # First, check user subscription
        try:
            from .models import User
            user = User.objects.get(id=user_id)
            active_level = user.get_active_subscription_level()
            
            # STRICT CHECK: No recommendations for 'none' subscription
            if active_level == 'none':
                return {
                    'error': 'Subscription required',
                    'message': 'You need a Pro or Ultra Pro subscription to access job recommendations.',
                    'recommendations': []
                }
                
        except Exception as e:
            print(f"⚠ User check failed: {e}")
            return {
                'error': 'User authentication failed',
                'recommendations': []
            }
        
        # Only proceed if user has pro/ultra_pro subscription
        
        # Ensure model is loaded/trained
        if not self.engine:
            if not self.train_or_load_model():
                return {
                    'error': 'Model not available',
                    'recommendations': []
                }
        
        # Get user skills
        user_skills = self.get_user_skills(user_id)
        
        if not user_skills:
            # If user has no skills, use most common skills from dataset
            user_skills = self.get_most_common_skills(top_n=5)
            print(f"⚠ User has no skills, using common skills: {user_skills}")
        
        # Get recommendations
        results = self.engine.recommend(user_skills, top_n=top_n)
        
        # Subscription filtering (redundant but safe)
        if active_level in ['pro', 'ultra_pro']:
            return results
        else:
            # This should never be reached due to initial check, but just in case
            return {
                'error': 'Subscription required',
                'message': 'You need a Pro or Ultra Pro subscription to access job recommendations.',
                'recommendations': []
            }
    
    def force_retrain(self):
        """Force retraining of the model"""
        print("\n🔄 Forcing model retraining...")
        return self.retrain_model()

# Global model manager instance
model_manager = ModelManager()