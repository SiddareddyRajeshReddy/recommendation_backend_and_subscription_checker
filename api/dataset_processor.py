import pandas as pd
import json
import os

class DatasetProcessor:
    """Processes CSV dataset for ML training"""
    
    @staticmethod
    def load_and_process_csv(file_path):
        """Load and process job market CSV - STRICT parsing"""
        print(f"📁 Loading dataset from: {file_path}")
        
        # Check file exists
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Dataset file not found: {file_path}")
        
        # Try different encodings
        encodings = ['utf-8', 'latin-1', 'cp1252']
        df = None
        
        for encoding in encodings:
            try:
                df = pd.read_csv(file_path, encoding=encoding)
                print(f"✓ Read file with {encoding} encoding")
                break
            except Exception as e:
                continue
        
        if df is None:
            raise ValueError(f"Could not read file {file_path} with any encoding")
        
        print(f"✓ Loaded {len(df)} rows from dataset")
        
        processed_jobs = []
        skipped_rows = 0
        
        for idx, row in df.iterrows():
            try:
                # Get skills - handle missing/NaN values
                skills_str = str(row.get('skills', '')).strip()
                
                if not skills_str or skills_str.lower() in ['nan', 'null', 'none', '']:
                    skills = []
                else:
                    # Clean and split skills
                    skills = []
                    for skill in skills_str.split(','):
                        skill_clean = skill.strip().lower()
                        if skill_clean and skill_clean not in ['nan', 'null', 'none']:
                            skills.append(skill_clean)
                
                # Get title
                title = str(row.get('job_title', row.get('title', 'Unknown Position'))).strip()
                if not title or title.lower() in ['nan', 'null', 'none']:
                    title = 'Unknown Position'
                
                # Generate salary range
                try:
                    salary_min = float(row.get('salary_min', 50000))
                    salary_max = float(row.get('salary_max', 100000))
                    salary_range = f"${int(salary_min/1000)}k-${int(salary_max/1000)}k"
                except:
                    salary_range = "$50k-$100k"
                
                # Generate unique ID (negative for dataset jobs)
                job_id = -1 * (idx + 1)  # Negative IDs for dataset jobs
                
                processed_jobs.append({
                    'id': job_id,
                    'title': title,
                    'skills': skills,
                    'salary': salary_range,
                    'source': 'dataset',
                    'original_index': idx
                })
                
            except Exception as e:
                skipped_rows += 1
                if skipped_rows < 5:  # Only show first few errors
                    print(f"  ⚠ Skipping row {idx}: {e}")
                continue
        
        print(f"✓ Processed {len(processed_jobs)} jobs ({skipped_rows} rows skipped)")
        
        if not processed_jobs:
            raise ValueError("No valid jobs found in dataset after processing")
        
        return processed_jobs
    
    @staticmethod
    def save_processed_data(jobs, output_path):
        """Save processed data to JSON for quick loading"""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(jobs, f, indent=2, ensure_ascii=False)
        print(f"✓ Saved processed data to: {output_path}")
    
    @staticmethod
    def load_processed_data(input_path):
        """Load processed data from JSON"""
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data