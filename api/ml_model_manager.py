# api/ml_model_manager.py
"""
Updated Model Manager - Manages both PRO and ULTRA PRO models
"""

import os
import json
from datetime import datetime, timedelta
from django.conf import settings
from .ml_pro_engine import ProJobRecommendationEngine
from .ml_ultra_pro_engine import UltraProJobRecommendationEngine
from .dataset_processor import DatasetProcessor

class ModelManager:
    """Manages both PRO and ULTRA PRO ML models"""
    
    def __init__(self):
        # File paths
        self.pro_model_file = os.path.join(settings.BASE_DIR, 'pro_model.pkl')
        self.ultra_pro_model_file = os.path.join(settings.BASE_DIR, 'ultra_pro_model.pkl')
        self.training_meta_file = os.path.join(settings.BASE_DIR, 'training_metadata.json')
        self.dataset_file = os.path.join(settings.BASE_DIR, 'job_market.csv')
        self.processed_dataset_file = os.path.join(settings.BASE_DIR, 'processed_jobs.json')
        
        # Model instances
        self.pro_engine = None
        self.ultra_pro_engine = None
        
        # Configuration
        self.retrain_interval_days = 7
    
    def should_retrain(self):
        """Check if models need retraining"""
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
        """Load and process dataset CSV file"""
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
        """Get jobs from database - returns empty list if fails"""
        try:
            from .models import Job, JobSkill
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
                    'company': 'Company',  # Add if you have company field
                    'location': job.location or 'Remote',
                    'skills': skills,
                    'salary': job.salary_range or "$50k-$100k",
                    'source': 'database'
                })
            
            print(f"✓ Loaded {len(job_data)} jobs from database")
            return job_data
            
        except Exception as e:
            print(f"⚠ Could not load database jobs: {e}")
            return []
    
    def get_combined_training_data(self):
        """Get training data: dataset + database"""
        print("\n" + "="*50)
        print("COLLECTING TRAINING DATA")
        print("="*50)
        
        # 1. Try dataset (required)
        try:
            dataset_jobs = self.get_dataset_jobs()
        except Exception as e:
            print(f"❌ CRITICAL: {e}")
            print("Models cannot be trained without dataset.")
            raise
        
        # 2. Try database (optional)
        db_jobs = self.get_database_jobs()
        
        # 3. Combine
        all_jobs = dataset_jobs + db_jobs
        
        print(f"\n📊 TRAINING DATA SUMMARY:")
        print(f"   Dataset jobs: {len(dataset_jobs)}")
        print(f"   Database jobs: {len(db_jobs)}")
        print(f"   Total jobs: {len(all_jobs)}")
        print("="*50)
        
        return all_jobs, len(dataset_jobs), len(db_jobs)
    
    def train_or_load_model(self):
        """Train or load both PRO and ULTRA PRO models"""
        return self.train_or_load_models()
    
    def train_or_load_models(self):
        """Train or load both PRO and ULTRA PRO models"""
        if (os.path.exists(self.pro_model_file) and 
            os.path.exists(self.ultra_pro_model_file) and 
            not self.should_retrain()):
            
            print("\nLoading existing models...")
            try:
                # Load PRO model
                self.pro_engine = ProJobRecommendationEngine(n_clusters=8)
                self.pro_engine.load_model(self.pro_model_file)
                
                # Load ULTRA PRO model
                self.ultra_pro_engine = UltraProJobRecommendationEngine(n_clusters=10)
                self.ultra_pro_engine.load_model(self.ultra_pro_model_file)
                
                print("Both models loaded successfully")
                return True
            except Exception as e:
                print(f"Failed to load models: {e}")
                print("Retraining...")
        
        print("\n🎯 Training new models...")
        return self.retrain_models()
    
    def retrain_models(self):
        """Retrain both PRO and ULTRA PRO models"""
        try:
            # Get training data
            all_jobs, dataset_count, db_count = self.get_combined_training_data()
            
            if not all_jobs:
                raise ValueError("No training data available")
            
            # Train PRO model
            print("\n🔵 Training PRO Model...")
            pro_clusters = min(8, len(all_jobs) // 10) if len(all_jobs) >= 10 else 2
            self.pro_engine = ProJobRecommendationEngine(n_clusters=pro_clusters)
            self.pro_engine.prepare_and_train(all_jobs)
            self.pro_engine.save_model(self.pro_model_file)
            
            # Train ULTRA PRO model
            print("\nTraining ULTRA PRO Model...")
            ultra_clusters = min(10, len(all_jobs) // 8) if len(all_jobs) >= 8 else 2
            self.ultra_pro_engine = UltraProJobRecommendationEngine(n_clusters=ultra_clusters)
            self.ultra_pro_engine.prepare_and_train(all_jobs)
            self.ultra_pro_engine.save_model(self.ultra_pro_model_file)
            
            # Save training metadata
            meta = {
                'last_trained': datetime.now().isoformat(),
                'total_training_jobs': len(all_jobs),
                'dataset_jobs': dataset_count,
                'database_jobs': db_count,
                'pro_model': {
                    'n_clusters': self.pro_engine.n_clusters,
                    'skills': len(self.pro_engine.mlb.classes_)
                },
                'ultra_pro_model': {
                    'n_clusters': self.ultra_pro_engine.n_clusters,
                    'skills': len(self.ultra_pro_engine.mlb.classes_)
                }
            }
            
            with open(self.training_meta_file, 'w') as f:
                json.dump(meta, f, indent=2)
            
            print("\nBoth models trained successfully!")
            print(f"   Total jobs: {len(all_jobs)}")
            print(f"   PRO: {self.pro_engine.n_clusters} clusters, {len(self.pro_engine.mlb.classes_)} skills")
            print(f"   ULTRA PRO: {self.ultra_pro_engine.n_clusters} clusters, {len(self.ultra_pro_engine.mlb.classes_)} skills")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Error training models: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def get_user_skills(self, user_id):
        """Get skills for a specific user"""
        try:
            from .models import UserSkill
            user_skills = UserSkill.objects.filter(user_id=user_id).select_related('skill')
            skills = [us.skill.name.lower() for us in user_skills]
            if not skills:
                print(f"⚠ User {user_id} has no skills")
            return skills if skills else []
        except Exception as e:
            print(f"⚠ Could not get user skills: {e}")
            return []
    
    def recommend_for_user(self, user_id, top_n=10):
        """Get recommendations based on user's subscription level"""
        # Check user subscription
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
        
        # Ensure models are loaded
        if not self.pro_engine or not self.ultra_pro_engine:
            if not self.train_or_load_models():
                return {
                    'error': 'Models not available',
                    'recommendations': []
                }
        
        # Get user skills
        user_skills = self.get_user_skills(user_id)
        
        if not user_skills:
            # Get common skills from database jobs
            user_skills = self._get_common_skills_from_db_jobs()
            print(f"⚠ User has no skills, using common database skills: {user_skills}")
        
        # Get recommendations based on subscription level
        if active_level == 'ultra_pro':
            # ULTRA PRO users get advanced recommendations
            print(f"🌟 Generating ULTRA PRO recommendations for user {user_id}")
            results = self.ultra_pro_engine.recommend_ultra_pro(
                user_skills, 
                top_n=top_n,
                filter_source='database'
            )
        elif active_level == 'pro':
            # PRO users get basic recommendations
            print(f"🔵 Generating PRO recommendations for user {user_id}")
            results = self.pro_engine.recommend(
                user_skills, 
                top_n=top_n,
                filter_source='database'
            )
        else:
            # Should never reach here due to earlier check
            return {
                'error': 'Subscription required',
                'message': 'You need a Pro or Ultra Pro subscription.',
                'recommendations': []
            }
        
        # Add subscription level to results
        results['subscription_level'] = active_level
        results['user_skills_used'] = user_skills
        
        # Debug info
        db_jobs_count = len([j for j in self.pro_engine.jobs_data if j.get('id', 0) > 0])
        print(f"   User skills: {user_skills}")
        print(f"   Total jobs in model: {len(self.pro_engine.jobs_data)}")
        print(f"   Database jobs (positive IDs): {db_jobs_count}")
        print(f"   Recommendations returned: {len(results.get('recommendations', []))}")
        
        # Show database job details for debugging
        if db_jobs_count > 0:
            print(f"   Sample database job IDs: {[j['id'] for j in self.pro_engine.jobs_data if j.get('id', 0) > 0][:5]}")
        
        return results
    
    def _get_common_skills_from_db_jobs(self):
        """Get most common skills from database jobs as fallback"""
        if not self.pro_engine or not self.pro_engine.jobs_data:
            return ['python', 'javascript', 'docker']
        
        from collections import Counter
        skill_counter = Counter()
        
        # Count skills only from database jobs
        for job in self.pro_engine.jobs_data:
            if job.get('source') == 'database':
                skill_counter.update(job.get('skills', []))
        
        # Return top 3 most common skills
        if skill_counter:
            common_skills = [skill for skill, count in skill_counter.most_common(3)]
            return common_skills
        else:
            return ['python', 'javascript', 'docker']
    
    def force_retrain(self):
        """Force retraining of both models"""
        print("\n🔄 Forcing models retraining...")
        return self.retrain_models()

# Global model manager instance
model_manager = ModelManager()