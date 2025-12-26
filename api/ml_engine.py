import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics.pairwise import cosine_similarity, euclidean_distances
import pickle
import json

class JobRecommendationEngine:
    """Lightweight job recommendation engine for API usage"""
    
    def __init__(self, n_clusters=6):
        self.n_clusters = n_clusters
        self.mlb = MultiLabelBinarizer()
        self.kmeans = None
        self.job_vectors = None
        self.jobs_data = []
        self.is_trained = False
        
    def prepare_and_train(self, jobs_list):
        """
        Train the model with job data from database
        
        Args:
            jobs_list: List of dicts with 'id', 'title', 'skills', 'salary'
        """
        if not jobs_list:
            raise ValueError("No jobs provided for training")
        
        self.jobs_data = jobs_list
        
        # Extract skills and create vectors
        all_skills = [job['skills'] for job in jobs_list]
        self.job_vectors = self.mlb.fit_transform(all_skills)
        
        # Train K-means
        self.kmeans = KMeans(n_clusters=self.n_clusters, random_state=42, n_init=10)
        clusters = self.kmeans.fit_predict(self.job_vectors)
        
        # Add cluster info to jobs
        for i, job in enumerate(self.jobs_data):
            job['cluster'] = int(clusters[i])
        
        self.is_trained = True
        print(f"✓ Model trained: {len(jobs_list)} jobs, {len(self.mlb.classes_)} skills, {self.n_clusters} clusters")
        
        return True
    
    def recommend(self, seeker_skills, top_n=5, centroid_weight=0.3):
    
        """
        Get recommendations using both similarity and centroid distance
        
        Args:
            centroid_weight: How much to weight centroid distance (0-1)
                            0 = ignore centroids, 1 = only centroids
        """
    
        if not self.is_trained:
            raise ValueError("Model not trained. Call prepare_and_train() first")
        
        seeker_skills_lower = [s.lower().strip() for s in seeker_skills]
        seeker_vector = self.mlb.transform([seeker_skills_lower])
        seeker_cluster = self.kmeans.predict(seeker_vector)[0]
        
        # NEW: Calculate distance from seeker to ALL centroids
        centroid_distances = self.kmeans.transform(seeker_vector)[0]
        
        # Calculate similarities with all jobs
        all_similarities = cosine_similarity(seeker_vector, self.job_vectors)[0]
        
        # Prepare recommendations
        recommendations = []
        for i, job in enumerate(self.jobs_data):
            job_skills_set = set(job['skills'])
            seeker_skills_set = set(seeker_skills_lower)
            
            matching_skills = list(job_skills_set & seeker_skills_set)
            missing_skills = list(job_skills_set - seeker_skills_set)
            match_percent = (len(matching_skills) / len(job['skills']) * 100) if job['skills'] else 0
            
            #NEW: Get distance to this job's cluster centroid
            job_cluster = job['cluster']
            distance_to_cluster = centroid_distances[job_cluster]
            
            #NEW: Normalize distance to 0-1 scale (smaller = better)
            max_distance = max(centroid_distances)
            normalized_distance = distance_to_cluster / max_distance if max_distance > 0 else 0
            centroid_score = 1 - normalized_distance  # Convert to similarity (1 = closest)
            
            #NEW: Combined score = weighted average
            similarity_score = float(all_similarities[i])
            combined_score = (
                (1 - centroid_weight) * similarity_score +
                centroid_weight * centroid_score
            )
            
            recommendations.append({
                'job_id': job['id'],
                'title': job['title'],
                'salary': job['salary'],
                # 'cluster': job['cluster'],
                # 'similarity_score': similarity_score,
                # 'centroid_score': round(centroid_score, 3),        #NEW
                # 'combined_score': round(combined_score, 3),        #NEW
                # 'distance_to_cluster': round(distance_to_cluster, 3),  #NEW
                # 'match_percentage': round(match_percent, 1),
                'required_skills': job['skills'],
                'matching_skills': matching_skills,
                'missing_skills': missing_skills,
                'num_matching': len(matching_skills),
                'num_missing': len(missing_skills)
            })
        
        #NEW: Sort by combined score instead of just similarity
        recommendations.sort(key=lambda x: (x['num_matching']), reverse=True)
        
        return {
            'seeker_skills': seeker_skills_lower,
            'seeker_cluster': int(seeker_cluster),
            # 'centroid_weight': centroid_weight,  #NEW
            'total_jobs_analyzed': len(self.jobs_data),
            'recommendations': recommendations[:top_n]
        }
    
    def get_cluster_info(self):
        """Get information about all clusters"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        cluster_info = []
        for cluster_id in range(self.n_clusters):
            cluster_jobs = [j for j in self.jobs_data if j['cluster'] == cluster_id]
            
            # Get most common skills
            all_cluster_skills = []
            for job in cluster_jobs:
                all_cluster_skills.extend(job['skills'])
            
            from collections import Counter
            skill_counts = Counter(all_cluster_skills)
            top_skills = [skill for skill, _ in skill_counts.most_common(5)]
            
            cluster_info.append({
                'cluster_id': cluster_id,
                'job_count': len(cluster_jobs),
                'top_skills': top_skills,
                'sample_jobs': [j['title'] for j in cluster_jobs[:3]]
            })
        
        return cluster_info
    
    def save_model(self, filepath='job_recommender_model.pkl'):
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
        
        print(f"✓ Model saved to {filepath}")
    
    def load_model(self, filepath='job_recommender_model.pkl'):
        """Load trained model from file"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.mlb = model_data['mlb']
        self.kmeans = model_data['kmeans']
        self.job_vectors = model_data['job_vectors']
        self.jobs_data = model_data['jobs_data']
        self.n_clusters = model_data['n_clusters']
        self.is_trained = True
        
        print(f"✓ Model loaded from {filepath}")


# Example usage
if __name__ == "__main__":
    # Sample data (this would come from your PostgreSQL database)
    sample_jobs = [
        {"id": 1, "title": "Frontend Developer", "skills": ["react", "javascript", "css"], "salary": "$80k-$120k"},
        {"id": 2, "title": "Data Scientist", "skills": ["python", "machine learning", "sql"], "salary": "$95k-$150k"},
        {"id": 3, "title": "DevOps Engineer", "skills": ["docker", "kubernetes", "aws"], "salary": "$100k-$150k"},
    ]
    
    # Initialize and train
    engine = JobRecommendationEngine(n_clusters=3)
    engine.prepare_and_train(sample_jobs)
    
    # Get recommendations
    results = engine.recommend(["python", "javascript"], top_n=2)
    print(json.dumps(results, indent=2))
    