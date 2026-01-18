# api/ml_pro_engine.py
"""
PRO Model - Basic skill matching with clustering
Recommends ONLY database jobs
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics.pairwise import cosine_similarity
import pickle

class ProJobRecommendationEngine:
    """PRO tier recommendation engine - Basic matching"""
    
    def __init__(self, n_clusters=6):
        self.n_clusters = n_clusters
        self.mlb = MultiLabelBinarizer()
        self.kmeans = None
        self.job_vectors = None
        self.jobs_data = []
        self.is_trained = False
        
    def prepare_and_train(self, jobs_list):
        """Train the model with all jobs (database + dataset)"""
        if not jobs_list:
            raise ValueError("No jobs provided for training")
        
        self.jobs_data = jobs_list
        
        # Extract skills and create vectors
        all_skills = [job['skills'] for job in jobs_list]
        self.job_vectors = self.mlb.fit_transform(all_skills)
        
        # Train K-means
        self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
        clusters = self.kmeans.fit_predict(self.job_vectors)
        
        # Add cluster info
        for i, job in enumerate(self.jobs_data):
            job['cluster'] = int(clusters[i])
        
        self.is_trained = True
        print(f"✓ PRO Model trained: {len(jobs_list)} jobs, {len(self.mlb.classes_)} skills")
        
        return True
    
    def recommend(self, seeker_skills, top_n=10, filter_source='database'):
        """Get recommendations - ONLY from database by default"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        seeker_skills_lower = [s.lower().strip() for s in seeker_skills]
        seeker_vector = self.mlb.transform([seeker_skills_lower])
        
        # Calculate similarities
        all_similarities = cosine_similarity(seeker_vector, self.job_vectors)[0]
        
        recommendations = []
        for i, job in enumerate(self.jobs_data):
            # Filter by source AND positive job ID (database jobs have positive IDs)
            if filter_source == 'database':
                # STRICT: Only positive ID jobs (database jobs)
                if job.get('id', 0) <= 0:
                    continue
            elif filter_source and job.get('source') != filter_source:
                continue
            
            job_skills_set = set(job['skills'])
            seeker_skills_set = set(seeker_skills_lower)
            
            matching_skills = list(job_skills_set & seeker_skills_set)
            missing_skills = list(job_skills_set - seeker_skills_set)
            match_percent = (len(matching_skills) / len(job['skills']) * 100) if job['skills'] else 0
            
            recommendations.append({
                'job_id': job['id'],
                'title': job['title'],
                'company': job.get('company', 'N/A'),
                'salary': job['salary'],
                'location': job.get('location', 'Remote'),
                'source': job.get('source', 'unknown'),
                'similarity_score': round(float(all_similarities[i]) * 100, 1),
                'match_percentage': round(match_percent, 1),
                'required_skills': job['skills'],
                'matching_skills': matching_skills,
                'missing_skills': missing_skills,
                'num_matching': len(matching_skills),
                'num_missing': len(missing_skills)
            })
        
        # Sort by number of matching skills (simple PRO logic)
        recommendations.sort(key=lambda x: x['num_matching'], reverse=True)
        
        return {
            'model': 'PRO',
            'seeker_skills': seeker_skills_lower,
            'total_jobs_analyzed': len(self.jobs_data),
            'filtered_to': filter_source,
            'total_recommendations': len(recommendations),
            'recommendations': recommendations[:top_n]
        }
    
    def save_model(self, filepath='pro_model.pkl'):
        """Save trained model to file"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        model_data = {
            'mlb': self.mlb,
            'kmeans': self.kmeans,
            'job_vectors': self.job_vectors,
            'jobs_data': self.jobs_data,
            'n_clusters': self.n_clusters
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✓ PRO Model saved to {filepath}")
    
    def load_model(self, filepath='pro_model.pkl'):
        """Load trained model from file"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.mlb = model_data['mlb']
        self.kmeans = model_data['kmeans']
        self.job_vectors = model_data['job_vectors']
        self.jobs_data = model_data['jobs_data']
        self.n_clusters = model_data['n_clusters']
        self.is_trained = True
        
        print(f"✓ PRO Model loaded from {filepath}")