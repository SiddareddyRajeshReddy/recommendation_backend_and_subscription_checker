# Job Portal API Documentation

**Base URL:** `http://localhost:8000/api`

**Authentication:** JWT tokens stored in HTTP-only cookies (`auth_token`)

---

## Table of Contents

1. [Authentication](#authentication)
2. [User Management](#user-management)
3. [Subscription Management](#subscription-management)
4. [Skills Management](#skills-management)
5. [Job Recommendations](#job-recommendations)
6. [ML Model Management](#ml-model-management)
7. [Ultra Pro Features](#ultra-pro-features)
8. [ML Model Details](#ml-model-details)

---

## Authentication

All authenticated endpoints require the `auth_token` cookie to be present. Tokens expire after 7 days.

### POST `/signup/`
Create a new user account.

**Request:**
```json
{
  "full_name": "John Doe",
  "email": "john@example.com",
  "phone": "1234567890",
  "password": "securepass123"
}
```

**Response (201):**
```json
{
  "message": "Signup successful",
  "user": {
    "id": 1,
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone": "1234567890",
    "subscription_level": "none",
    "subscription_expiry": null,
    "created_at": "2026-01-18T10:30:00Z"
  }
}
```

**Notes:**
- Password must be at least 6 characters
- Email must be unique
- Sets `auth_token` cookie automatically

---

### POST `/login/`
Authenticate user.

**Request:**
```json
{
  "email": "john@example.com",
  "password": "securepass123"
}
```

**Response (200):**
```json
{
  "message": "Login successful",
  "user": {
    "id": 1,
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone": "1234567890",
    "subscription_level": "pro",
    "subscription_expiry": "2026-02-17T10:30:00Z",
    "is_subscription_active": true,
    "created_at": "2026-01-18T10:30:00Z"
  }
}
```

**Errors:**
- `401`: Invalid credentials

---

### POST `/logout/`
Logout user and clear auth cookie.

**Response (200):**
```json
{
  "message": "Logout successful"
}
```

---

## User Management

### GET `/user/`
Get current authenticated user details.

**Auth Required:** Yes

**Response (200):**
```json
{
  "user": {
    "id": 1,
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone": "1234567890",
    "subscription_level": "pro",
    "subscription_status": "active",
    "has_premium_access": true,
    "subscription_expiry": "2026-02-17T10:30:00Z",
    "is_subscription_active": true,
    "skills": ["python", "javascript", "docker"],
    "has_skills": true,
    "created_at": "2026-01-18T10:30:00Z",
    "can_access_recommendations": true
  }
}
```

---

## Subscription Management

### POST `/subscription/upgrade/`
Upgrade user subscription.

**Auth Required:** Yes

**Request:**
```json
{
  "subscription_level": "pro"
}
```

**Valid Subscription Levels:**
- `pro` - Basic ML recommendations
- `ultra_pro` - Advanced ML recommendations + upcoming jobs

**Valid Upgrade Paths:**
- `none` → `pro` or `ultra_pro`
- `pro` → `ultra_pro`
- `ultra_pro` → (no upgrades available)

**Response (200):**
```json
{
  "message": "Subscription updated successfully",
  "user": {
    "id": 1,
    "full_name": "John Doe",
    "email": "john@example.com",
    "phone": "1234567890",
    "subscription_level": "pro",
    "subscription_expiry": "2026-02-17T10:30:00Z",
    "updated_at": "2026-01-18T10:30:00Z"
  }
}
```

**Notes:**
- Subscription lasts 30 days from upgrade
- Returns `400` if invalid upgrade path

---

### GET `/subscription/check/`
Check current subscription status.

**Auth Required:** Yes

**Response (200):**
```json
{
  "user": {
    "id": 1,
    "full_name": "John Doe",
    "subscription_level": "pro",
    "subscription_status": "active",
    "subscription_expiry": "2026-02-17T10:30:00Z",
    "is_subscription_active": true
  }
}
```

---

## Skills Management

### POST `/skills/user/add/`
Add a single skill to user profile.

**Auth Required:** Yes

**Request:**
```json
{
  "skill_name": "python"
}
```

**Response (201):**
```json
{
  "message": "Skill added successfully",
  "skill": {
    "id": 5,
    "name": "python",
    "description": "",
    "is_new": true
  }
}
```

**Notes:**
- Skill names are automatically lowercased
- Creates skill if it doesn't exist
- Returns existing skill if already added

---

### POST `/skills/user/add-multiple/`
Add multiple skills at once.

**Auth Required:** Yes

**Request:**
```json
{
  "skills": ["python", "javascript", "docker", "kubernetes"]
}
```

**Response (200):**
```json
{
  "message": "Skills processed successfully",
  "added_skills": ["docker", "kubernetes"],
  "existing_skills": ["python", "javascript"],
  "total_added": 2,
  "total_existing": 2,
  "errors": null
}
```

---

## Job Recommendations

### GET `/recommendations/`
Get personalized job recommendations based on user skills and subscription level.

**Auth Required:** Yes  
**Subscription Required:** `pro` or `ultra_pro`

**Query Parameters:**
- `top_n` (optional): Number of recommendations (default: 10, max: 50)

**Example Request:**
```
GET /api/recommendations/?top_n=5
```

**PRO Response (200):**
```json
{
  "user": {
    "id": 1,
    "name": "John Doe",
    "subscription_level": "pro"
  },
  "model_type": "PRO",
  "model": "PRO",
  "seeker_skills": ["python", "docker", "kubernetes"],
  "subscription_level": "pro",
  "user_skills_used": ["python", "docker", "kubernetes"],
  "total_jobs_analyzed": 150,
  "filtered_to": "database",
  "total_recommendations": 5,
  "recommendations": [
    {
      "job_id": 42,
      "title": "Backend Developer",
      "company": "Company",
      "salary": "$80k-$120k",
      "location": "Remote",
      "source": "database",
      "similarity_score": 85.5,
      "match_percentage": 75.0,
      "required_skills": ["python", "docker", "kubernetes", "aws"],
      "matching_skills": ["python", "docker", "kubernetes"],
      "missing_skills": ["aws"],
      "num_matching": 3,
      "num_missing": 1
    }
  ]
}
```

**ULTRA PRO Response (200):**
```json
{
  "user": {
    "id": 1,
    "name": "John Doe",
    "subscription_level": "ultra_pro"
  },
  "model_type": "ULTRA_PRO",
  "model": "ULTRA_PRO",
  "seeker_skills": ["python", "docker", "kubernetes"],
  "subscription_level": "ultra_pro",
  "user_skills_used": ["python", "docker", "kubernetes"],
  "total_jobs_analyzed": 150,
  "filtered_to": "database",
  "total_recommendations": 5,
  "recommendations": [
    {
      "job_id": 42,
      "title": "Backend Developer",
      "salary": "$80k-$120k",
      "location": "Remote",
      "company": "Company",
      "source": "database",
      "match_tier": "Strong Match",
      "ultra_pro_score": 88.3,
      "match_percentage": 75.0,
      "quality_score": 82.5,
      "market_demand_score": 65.2,
      "required_skills": ["python", "docker", "kubernetes", "aws"],
      "matching_skills": ["python", "docker", "kubernetes"],
      "missing_skills": ["aws"],
      "high_demand_skills": ["python", "docker"],
      "num_matching": 3,
      "num_missing": 1,
      "career_growth_potential": "High"
    }
  ]
}
```

**Match Tiers (Ultra Pro):**
- `Perfect Match`: 80%+ skill match
- `Strong Match`: 60-79% skill match
- `Good Match`: 40-59% skill match
- `Growth Opportunity`: <40% match but high quality score
- `Stretch Role`: Lower quality score

**Errors:**
- `401`: Not authenticated
- `403`: Subscription required (no active Pro or Ultra Pro subscription)
- `500`: Model not available

---

## ML Model Management

### GET `/model/status/`
Get ML model training status and statistics.

**Auth Required:** No (Public endpoint)

**Response (200):**
```json
{
  "status": "trained",
  "last_trained": "2026-01-18T10:00:00Z",
  "database_jobs": 25,
  "dataset_jobs": 1500,
  "total_training_jobs": 1525,
  "models": {
    "pro": {
      "exists": true,
      "n_clusters": 8,
      "skills": 156
    },
    "ultra_pro": {
      "exists": true,
      "n_clusters": 10,
      "skills": 156
    }
  },
  "dataset_file_exists": true
}
```

**Response if not trained:**
```json
{
  "status": "not_trained",
  "message": "Models need training",
  "dataset_file_exists": true
}
```

---

### POST `/model/retrain/`
Force retrain both PRO and ULTRA PRO models.

**Auth Required:** Yes

**Response (200):**
```json
{
  "message": "Both PRO and ULTRA PRO models retrained successfully",
  "total_jobs": 1525,
  "models": {
    "pro": {
      "clusters": 8,
      "skills": 156
    },
    "ultra_pro": {
      "clusters": 10,
      "skills": 156
    }
  }
}
```

**Notes:**
- Models automatically retrain every 7 days
- Retraining uses both dataset CSV and database jobs
- May take 30-60 seconds for large datasets

---

## Ultra Pro Features

### GET `/upcomingjobs/`
Get upcoming job postings (scheduled for future).

**Auth Required:** Yes  
**Subscription Required:** `ultra_pro` only

**Query Parameters:**
- `limit` (optional): Number of jobs per page (default: 20)
- `offset` (optional): Pagination offset (default: 0)

**Example Request:**
```
GET /api/upcomingjobs/?limit=10&offset=0
```

**Response (200):**
```json
{
  "user_id": 1,
  "subscription_level": "ultra_pro",
  "total_jobs": 35,
  "limit": 10,
  "offset": 0,
  "has_more": true,
  "upcoming_jobs": [
    {
      "id": 5,
      "title": "Senior DevOps Engineer",
      "description": "Leading cloud infrastructure team...",
      "location": "Remote",
      "salary_range": "$120k-$180k",
      "scheduled_date": "2026-01-25T09:00:00Z",
      "days_until_posting": 7,
      "status": "active",
      "skills": ["kubernetes", "terraform", "aws", "python"],
      "total_skills": 4,
      "created_at": "2026-01-15T10:00:00Z",
      "updated_at": "2026-01-15T10:00:00Z"
    }
  ]
}
```

**Errors:**
- `401`: Not authenticated
- `403`: Ultra Pro subscription required

---

## ML Model Details

### Overview

The system uses two machine learning models for job recommendations:

1. **PRO Model** - Basic skill matching with clustering
2. **ULTRA PRO Model** - Advanced recommendations with market insights

Both models are trained on:
- **Dataset Jobs**: Jobs from `job_market.csv` (negative IDs)
- **Database Jobs**: Active jobs from the database (positive IDs)

**Recommendation Filter:** Both models recommend **ONLY database jobs** to users.

---

### PRO Model

**Algorithm:** K-Means Clustering + Cosine Similarity

**Features:**
- Skill-based job vectorization using MultiLabelBinarizer
- K-means clustering (default: 8 clusters)
- Cosine similarity matching between user skills and job requirements
- Simple skill match percentage calculation

**Scoring:**
- Primary: Number of matching skills
- Secondary: Cosine similarity score

**Output Fields:**
- `similarity_score`: Cosine similarity (0-100)
- `match_percentage`: % of job skills that user has
- `matching_skills`: Skills user has
- `missing_skills`: Skills user needs to learn
- `num_matching` / `num_missing`: Counts

**Training:**
```python
# Uses all jobs for training
jobs = dataset_jobs + database_jobs

# Creates skill vectors
job_vectors = MultiLabelBinarizer().fit_transform(all_skills)

# Clusters jobs by skill similarity
kmeans = KMeans(n_clusters=8).fit(job_vectors)
```

---

### ULTRA PRO Model

**Algorithm:** Enhanced K-Means + Multi-factor Scoring + Market Analysis

**Features:**
- All PRO features PLUS:
- Skill demand scoring (market analysis)
- Quality scoring with demand bonuses
- Multi-factor recommendation scoring
- Career growth potential assessment
- Skill development insights

**Advanced Scoring Formula:**
```
ultra_pro_score = (
    40% × cosine_similarity +
    30% × quality_score +
    20% × market_demand_score +
    10% × cluster_centroid_score
)
```

**Quality Score Calculation:**
```
quality_score = match_percentage + (demand_bonus from high-demand skills)
```

**Market Demand Score:**
- Calculated per skill: `skill_frequency / total_jobs`
- High-demand skills get bonus in quality scoring
- Skills with >30% market presence are highlighted

**Output Fields (Additional):**
- `match_tier`: Perfect Match | Strong Match | Good Match | Growth Opportunity | Stretch Role
- `ultra_pro_score`: Combined score (0-100)
- `quality_score`: Enhanced match quality (0-100)
- `market_demand_score`: Job's market relevance (0-100)
- `high_demand_skills`: Matching skills with >30% market demand
- `career_growth_potential`: High (≤3 missing skills) | Medium (>3 missing skills)

**Training:**
```python
# Calculate skill demand across all jobs
skill_demand_scores = {
    skill: count_in_jobs / total_jobs
    for skill in all_skills
}

# Enhanced clustering
kmeans = KMeans(n_clusters=10, max_iter=300).fit(job_vectors)

# Add market metadata to each job
job['market_demand_score'] = avg(skill_demand_scores for job.skills)
```

---

### Model Comparison

| Feature | PRO | ULTRA PRO |
|---------|-----|-----------|
| **Clustering** | K-Means (8 clusters) | K-Means (10 clusters) |
| **Skill Matching** | ✅ Basic | ✅ Advanced |
| **Market Insights** | ❌ | ✅ |
| **Quality Scoring** | ❌ | ✅ |
| **Demand Analysis** | ❌ | ✅ |
| **Match Tiers** | ❌ | ✅ |
| **Growth Potential** | ❌ | ✅ |
| **Scoring Factors** | 1 (similarity) | 4 (similarity, quality, demand, cluster) |

---

### Model Training

**Trigger Conditions:**
1. No existing model files
2. Model files >7 days old
3. Manual retrain via `/model/retrain/`

**Training Data Sources:**
```
Dataset (CSV) → Negative IDs → Used for training only
    ↓
Database Jobs → Positive IDs → Used for training + recommendations
    ↓
Combined → Train both models → Filter database jobs for users
```

**Training Process:**
```
1. Load job_market.csv (processed to JSON cache)
2. Load active jobs from database
3. Combine both sources
4. Train PRO model (8 clusters)
5. Train ULTRA PRO model (10 clusters)
6. Calculate market demand scores (Ultra Pro)
7. Save models as .pkl files
8. Save training metadata
```

**Files Created:**
- `pro_model.pkl` - PRO model weights
- `ultra_pro_model.pkl` - ULTRA PRO model weights
- `processed_jobs.json` - Cached dataset
- `training_metadata.json` - Training info

---

### User Skills Fallback

If a user has no skills:
1. Extract top 3 most common skills from database jobs
2. Use as default for recommendations
3. Falls back to: `['python', 'javascript', 'docker']` if no database jobs

---

### Dataset Format

**Required CSV Columns:**
- `job_title` or `title` - Job title
- `skills` - Comma-separated skills
- `salary_min` - Minimum salary (optional)
- `salary_max` - Maximum salary (optional)

**Example:**
```csv
job_title,skills,salary_min,salary_max
Backend Developer,"python,docker,kubernetes,aws",80000,120000
Frontend Developer,"javascript,react,typescript",70000,110000
```

---

## 📊 Response Status Codes

| Code | Meaning |
|------|---------|
| `200` | Success |
| `201` | Created |
| `400` | Bad Request (validation error) |
| `401` | Unauthorized (not authenticated) |
| `403` | Forbidden (subscription required) |
| `404` | Not Found |
| `500` | Internal Server Error |

---

## Security Notes

- All passwords are hashed using Django's `make_password()`
- JWT tokens stored in HTTP-only cookies
- CSRF protection enabled (use `@csrf_exempt` decorators carefully)
- Cookie settings: `httponly=True`, `samesite='Lax'`, `secure=False` (set to `True` in production)

---

## Best Practices

1. **Add user skills** before requesting recommendations
2. **Upgrade subscription** to Pro or Ultra Pro for recommendations
3. **Check model status** before first recommendation request
4. **Retrain models** when adding significant number of database jobs
5. **Use Ultra Pro** for market insights and upcoming jobs access

---

## Quick Start Example

```bash
# 1. Sign up
curl -X POST http://localhost:8000/api/signup/ \
  -H "Content-Type: application/json" \
  -d '{"full_name":"John Doe","email":"john@example.com","password":"secret123"}' \
  -c cookies.txt

# 2. Add skills
curl -X POST http://localhost:8000/api/skills/user/add-multiple/ \
  -H "Content-Type: application/json" \
  -d '{"skills":["python","docker","kubernetes"]}' \
  -b cookies.txt

# 3. Upgrade to Pro
curl -X POST http://localhost:8000/api/subscription/upgrade/ \
  -H "Content-Type: application/json" \
  -d '{"subscription_level":"pro"}' \
  -b cookies.txt

# 4. Get recommendations
curl -X GET http://localhost:8000/api/recommendations/?top_n=5 \
  -b cookies.txt
```

---