
"""
ULTRA PRO Model - Advanced recommendation with market insights
Recommends database jobs with enhanced scoring
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.preprocessing import MultiLabelBinarizer
from sklearn.metrics.pairwise import cosine_similarity
from collections import Counter
import pickle

class UltraProJobRecommendationEngine:
    """ULTRA PRO tier recommendation engine - Advanced features"""
    
    def __init__(self, n_clusters=10):
        self.n_clusters = n_clusters
        self.mlb = MultiLabelBinarizer()
        self.kmeans = None
        self.job_vectors = None
        self.jobs_data = []
        self.is_trained = False
        self.skill_demand_scores = {}
        
    def prepare_and_train(self, jobs_list):
        """Train with enhanced features"""
        if not jobs_list:
            raise ValueError("No jobs provided for training")
        
        self.jobs_data = jobs_list
        
        # Calculate skill demand scores
        all_skills_flat = []
        for job in jobs_list:
            all_skills_flat.extend(job.get('skills', []))
        
        skill_counts = Counter(all_skills_flat)
        total_jobs = len(jobs_list)
        self.skill_demand_scores = {
            skill: count / total_jobs 
            for skill, count in skill_counts.items()
        }
        
        # Create feature vectors
        all_skills = [job['skills'] for job in jobs_list]
        self.job_vectors = self.mlb.fit_transform(all_skills)
        
        # Train K-means
        self.kmeans = KMeans(
            n_clusters=self.n_clusters, 
            random_state=42, 
            n_init=10,
            max_iter=300
        )
        clusters = self.kmeans.fit_predict(self.job_vectors)
        
        # Add enhanced metadata
        for i, job in enumerate(self.jobs_data):
            job['cluster'] = int(clusters[i])
            job['skill_count'] = len(job['skills'])
            
            # Calculate job's market demand score
            job_demand = sum(
                self.skill_demand_scores.get(skill, 0) 
                for skill in job['skills']
            ) / len(job['skills']) if job['skills'] else 0
            job['market_demand_score'] = round(job_demand, 3)
        
        self.is_trained = True
        print(f"✓ ULTRA PRO Model trained: {len(jobs_list)} jobs, "
              f"{len(self.mlb.classes_)} skills, {self.n_clusters} clusters")
        
        return True
    
    def calculate_skill_match_quality(self, user_skills, job_skills):
        """Calculate advanced skill match quality"""
        user_set = set(user_skills)
        job_set = set(job_skills)
        
        matching = list(user_set & job_set)
        missing = list(job_set - user_set)
        
        # Base match percentage
        match_percent = (len(matching) / len(job_set) * 100) if job_set else 0
        
        # Bonus for high-demand matching skills
        demand_bonus = sum(
            self.skill_demand_scores.get(skill, 0) * 10 
            for skill in matching
        )
        
        # Quality score (0-100)
        quality_score = min(100, match_percent + demand_bonus)
        
        return {
            'match_percent': round(match_percent, 1),
            'quality_score': round(quality_score, 1),
            'matching': matching,
            'missing': missing,
            'high_demand_matches': [
                skill for skill in matching 
                if self.skill_demand_scores.get(skill, 0) > 0.3
            ]
        }
    
    def recommend_ultra_pro(self, seeker_skills, top_n=10, filter_source='database'):
        """Get ULTRA PRO recommendations - ONLY database by default"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        seeker_skills_lower = [s.lower().strip() for s in seeker_skills]
        seeker_vector = self.mlb.transform([seeker_skills_lower])
        seeker_cluster = self.kmeans.predict(seeker_vector)[0]
        
        # Calculate centroid distances
        centroid_distances = self.kmeans.transform(seeker_vector)[0]
        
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
            
            # Calculate skill match quality
            match_info = self.calculate_skill_match_quality(
                seeker_skills_lower, 
                job['skills']
            )
            
            # Get cluster-based score
            job_cluster = job['cluster']
            distance_to_cluster = centroid_distances[job_cluster]
            max_distance = max(centroid_distances) if max(centroid_distances) > 0 else 1
            centroid_score = 1 - (distance_to_cluster / max_distance)
            
            # Combined scoring
            similarity_score = float(all_similarities[i])
            
            # ULTRA PRO scoring formula
            ultra_pro_score = (
                0.40 * similarity_score +
                0.30 * (match_info['quality_score'] / 100) +
                0.20 * job.get('market_demand_score', 0) +
                0.10 * centroid_score
            )
            
            # Determine job tier
            if match_info['match_percent'] >= 80:
                tier = "Perfect Match"
            elif match_info['match_percent'] >= 60:
                tier = "Strong Match"
            elif match_info['match_percent'] >= 40:
                tier = "Good Match"
            elif match_info['quality_score'] >= 50:
                tier = "Growth Opportunity"
            else:
                tier = "Stretch Role"
            
            recommendations.append({
                'job_id': job['id'],
                'title': job['title'],
                'salary': job['salary'],
                'location': job.get('location', 'Remote'),
                'company': job.get('company', 'Company'),
                'source': job.get('source', 'unknown'),
                'match_tier': tier,
                'ultra_pro_score': round(ultra_pro_score * 100, 1),
                'match_percentage': match_info['match_percent'],
                'quality_score': match_info['quality_score'],
                'market_demand_score': round(job['market_demand_score'] * 100, 1),
                'required_skills': job['skills'],
                'matching_skills': match_info['matching'],
                'missing_skills': match_info['missing'],
                'high_demand_skills': match_info['high_demand_matches'],
                'num_matching': len(match_info['matching']),
                'num_missing': len(match_info['missing']),
                'career_growth_potential': 'High' if len(match_info['missing']) <= 3 else 'Medium'
            })
        
        # Sort by Ultra Pro score
        recommendations.sort(
            key=lambda x: (x['ultra_pro_score'], x['num_matching']), 
            reverse=True
        )
        
        # Get skill development insights
        skill_gaps = self._analyze_skill_gaps(recommendations[:top_n])
        
        return {
            'model': 'ULTRA_PRO',
            'seeker_skills': seeker_skills_lower,
            'total_jobs_analyzed': len(self.jobs_data),
            'filtered_to': filter_source,
            'total_recommendations': len(recommendations),
            'recommendations': recommendations[:top_n]
            # 'skill_development_insights': skill_gaps,
            # 'market_insights': self._get_market_insights(seeker_skills_lower)
        }
    
    def _analyze_skill_gaps(self, top_recommendations):
        """Analyze which skills to learn"""
        missing_skills_freq = Counter()
        
        for rec in top_recommendations:
            for skill in rec['missing_skills']:
                missing_skills_freq[skill] += 1
        
        top_gaps = [
            {
                'skill': skill,
                'frequency': count,
                'impact': f"Opens {count} of top {len(top_recommendations)} matches",
                'demand_score': round(self.skill_demand_scores.get(skill, 0) * 100, 1)
            }
            for skill, count in missing_skills_freq.most_common(5)
        ]
        
        return top_gaps
    
    def _get_market_insights(self, user_skills):
        """Get market demand insights"""
        insights = []
        
        for skill in user_skills:
            demand = self.skill_demand_scores.get(skill, 0)
            
            if demand > 0.5:
                category = "Very High Demand"
            elif demand > 0.3:
                category = "High Demand"
            elif demand > 0.15:
                category = "Moderate Demand"
            else:
                category = "Niche Skill"
            
            insights.append({
                'skill': skill,
                'demand_category': category,
                'demand_score': round(demand * 100, 1),
                'jobs_requiring': int(demand * len(self.jobs_data))
            })
        
        return sorted(insights, key=lambda x: x['demand_score'], reverse=True)
    
    def save_model(self, filepath='ultra_pro_model.pkl'):
        """Save trained model to file"""
        if not self.is_trained:
            raise ValueError("Model not trained")
        
        model_data = {
            'mlb': self.mlb,
            'kmeans': self.kmeans,
            'job_vectors': self.job_vectors,
            'jobs_data': self.jobs_data,
            'n_clusters': self.n_clusters,
            'skill_demand_scores': self.skill_demand_scores
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✓ ULTRA PRO Model saved to {filepath}")
    
    def load_model(self, filepath='ultra_pro_model.pkl'):
        """Load trained model from file"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.mlb = model_data['mlb']
        self.kmeans = model_data['kmeans']
        self.job_vectors = model_data['job_vectors']
        self.jobs_data = model_data['jobs_data']
        self.n_clusters = model_data['n_clusters']
        self.skill_demand_scores = model_data['skill_demand_scores']
        self.is_trained = True
        
        print(f"✓ ULTRA PRO Model loaded from {filepath}")