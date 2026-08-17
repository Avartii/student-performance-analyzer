"""
Data Loader and Preprocessor for Student Performance Analyzer.
Handles CSV/Excel file loading, schema validation, synthetic data generation,
and feature engineering (total score, percentages, grades, pass status).
"""

import os
import pandas as pd
import numpy as np

DEFAULT_SUBJECTS = ['Math', 'Science', 'English', 'History', 'Computer Science']

SUBJECT_COLUMN_MAP = {
    'math': 'Math',
    'mathematics': 'Math',
    'maths': 'Math',
    'math_score': 'Math',
    'science': 'Science',
    'science_score': 'Science',
    'physics': 'Physics',
    'chemistry': 'Chemistry',
    'biology': 'Biology',
    'english': 'English',
    'english_score': 'English',
    'literature': 'Literature',
    'history': 'History',
    'history_score': 'History',
    'social_studies': 'Social Studies',
    'geography': 'Geography',
    'computer_science': 'Computer Science',
    'computer_science_score': 'Computer Science',
    'cs': 'Computer Science',
    'programming': 'Programming',
    'economics': 'Economics',
    'business_studies': 'Business Studies',
    'accountancy': 'Accountancy'
}

def generate_sample_dataset(num_students=120, seed=42) -> pd.DataFrame:
    """Generate a realistic synthetic student dataset for immediate exploration."""
    np.random.seed(seed)
    
    first_names = [
        "Aarav", "Emma", "Liam", "Sophia", "Noah", "Olivia", "Ethan", "Ava", "Lucas", "Mia",
        "Mason", "Isabella", "Oliver", "Amelia", "Elijah", "Harper", "James", "Evelyn", "Benjamin", "Abigail",
        "Alexander", "Emily", "Sebastian", "Elizabeth", "Henry", "Sofia", "Daniel", "Avery", "Matthew", "Ella",
        "Jackson", "Scarlett", "David", "Grace", "Joseph", "Chloe", "Samuel", "Victoria", "John", "Riley",
        "Leo", "Aria", "Julian", "Lily", "Hudson", "Aubrey", "Gabriel", "Zoey", "Anthony", "Penelope"
    ]
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
        "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin",
        "Lee", "Perez", "Thompson", "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson"
    ]
    
    students = []
    grade_levels = ["Grade 10", "Grade 11", "Grade 12"]
    
    for i in range(num_students):
        s_id = f"STU{1001 + i}"
        fn = np.random.choice(first_names)
        ln = np.random.choice(last_names)
        full_name = f"{fn} {ln}"
        gender = np.random.choice(["Female", "Male"], p=[0.51, 0.49])
        grade = np.random.choice(grade_levels, p=[0.35, 0.35, 0.30])
        
        # Student engagement archetype
        archetype = np.random.choice([1, 2, 3, 4], p=[0.25, 0.50, 0.15, 0.10])
        
        if archetype == 1:
            attendance = np.random.uniform(88, 99)
            study_hrs = np.random.uniform(12, 24)
            assignments = np.random.uniform(85, 100)
            base_score = np.random.normal(87, 5)
        elif archetype == 2:
            attendance = np.random.uniform(75, 92)
            study_hrs = np.random.uniform(6, 14)
            assignments = np.random.uniform(70, 90)
            base_score = np.random.normal(74, 7)
        elif archetype == 3:
            attendance = np.random.uniform(50, 75)
            study_hrs = np.random.uniform(2, 6)
            assignments = np.random.uniform(40, 68)
            base_score = np.random.normal(52, 9)
        else: # High potential / Low attendance
            attendance = np.random.uniform(45, 68)
            study_hrs = np.random.uniform(4, 10)
            assignments = np.random.uniform(50, 75)
            base_score = np.random.normal(68, 12)
        
        # Subject variations
        math = np.clip(base_score + np.random.normal(0, 7) + (study_hrs * 0.4), 25, 100)
        science = np.clip(base_score + np.random.normal(1, 6) + (attendance * 0.08), 28, 100)
        english = np.clip(base_score + np.random.normal(-1, 8), 30, 100)
        history = np.clip(base_score + np.random.normal(2, 7) + (assignments * 0.05), 32, 100)
        cs = np.clip(base_score + np.random.normal(3, 9) + (study_hrs * 0.5), 25, 100)
        
        midterm = np.clip((math + science + english + history + cs) / 5 + np.random.normal(0, 4), 25, 100)
        final_exam = np.clip(0.35 * midterm + 0.25 * attendance + 0.4 * ((math + science + cs)/3) + np.random.normal(0, 3), 20, 100)
        
        students.append({
            'student_id': s_id,
            'name': full_name,
            'gender': gender,
            'grade_level': grade,
            'attendance_pct': round(float(attendance), 1),
            'study_hours_weekly': round(float(study_hrs), 1),
            'assignments_completed_pct': round(float(assignments), 1),
            'midterm_score': round(float(midterm), 1),
            'Math': round(float(math), 1),
            'Science': round(float(science), 1),
            'English': round(float(english), 1),
            'History': round(float(history), 1),
            'Computer Science': round(float(cs), 1),
            'final_exam_score': round(float(final_exam), 1)
        })
        
    df = pd.DataFrame(students)
    return df

def detect_subject_columns(df: pd.DataFrame) -> list[str]:
    """Auto-detect numerical subject score columns in the dataframe."""
    subjects = []
    excluded_keywords = [
        'id', 'roll', 'name', 'gender', 'sex', 'grade_level', 'class', 'section',
        'attendance', 'hours', 'assignments', 'midterm', 'final', 'rank', 'total',
        'average', 'percentage', 'risk', 'passed', 'status', 'dob', 'age', 'phone', 'email'
    ]
    
    for col in df.columns:
        col_str = str(col).strip()
        col_lower = col_str.lower()
        
        # Check if column matches any excluded keyword
        if any(keyword == col_lower or f"_{keyword}" in col_lower or f"{keyword}_" in col_lower for keyword in excluded_keywords):
            continue
            
        # Try converting to numeric
        numeric_series = pd.to_numeric(df[col], errors='coerce').dropna()
        if len(numeric_series) > 0:
            # Check reasonable score range (e.g., min >= 0 and max <= 100)
            if numeric_series.min() >= 0 and numeric_series.max() <= 100:
                subjects.append(col_str)
                
    if not subjects:
        # Fallback to standard subject list if present
        for s in DEFAULT_SUBJECTS:
            if s in df.columns:
                subjects.append(s)
                
    return subjects

def assign_grade(percentage: float) -> str:
    """Calculate standard letter grade from percentage."""
    if pd.isna(percentage):
        return 'F'
    pct = float(percentage)
    if pct >= 90:
        return 'A'
    elif pct >= 80:
        return 'B'
    elif pct >= 70:
        return 'C'
    elif pct >= 60:
        return 'D'
    else:
        return 'F'

def preprocess_student_data(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Clean, standardize, and calculate derived analytical metrics for student records."""
    if df.empty:
        return df, []
        
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    
    # Standardize student ID column
    id_candidates = ['student_id', 'id', 'student id', 'roll_no', 'roll no', 'rollno', 'student_number']
    found_id = next((c for c in df.columns if c.lower() in id_candidates), None)
    if found_id:
        df.rename(columns={found_id: 'student_id'}, inplace=True)
    else:
        df['student_id'] = [f"STU{1001+i}" for i in range(len(df))]
        
    # Standardize name column
    name_candidates = ['name', 'student_name', 'student name', 'full_name', 'full name']
    found_name = next((c for c in df.columns if c.lower() in name_candidates), None)
    if found_name:
        df.rename(columns={found_name: 'name'}, inplace=True)
    else:
        df['name'] = [f"Student {df['student_id'].iloc[i]}" for i in range(len(df))]
        
    # Normalize known subject names
    for raw_col in list(df.columns):
        clean_key = raw_col.lower().replace(' ', '_').replace('-', '_')
        if clean_key in SUBJECT_COLUMN_MAP and SUBJECT_COLUMN_MAP[clean_key] not in df.columns:
            df.rename(columns={raw_col: SUBJECT_COLUMN_MAP[clean_key]}, inplace=True)
            
    subject_cols = detect_subject_columns(df)
    
    # Impute missing numeric values with column median
    for col in subject_cols:
        df[col] = pd.to_numeric(df[col], errors='coerce')
        if df[col].isnull().sum() > 0:
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val if pd.notna(median_val) else 50.0)
            
    # Calculate Total Score and Average Percentage
    if subject_cols:
        df['total_score'] = df[subject_cols].sum(axis=1).round(1)
        df['average_percentage'] = df[subject_cols].mean(axis=1).round(1)
    else:
        if 'final_exam_score' in df.columns:
            df['final_exam_score'] = pd.to_numeric(df['final_exam_score'], errors='coerce').fillna(50.0)
            df['average_percentage'] = df['final_exam_score'].round(1)
            df['total_score'] = df['final_exam_score'].round(1)
        else:
            df['average_percentage'] = 0.0
            df['total_score'] = 0.0
            
    df['grade'] = df['average_percentage'].apply(assign_grade)
    df['passed'] = df['average_percentage'] >= 60.0
    df['class_rank'] = df['average_percentage'].rank(ascending=False, method='min').astype(int)
    
    # Identify At-Risk status
    is_low_academic = df['average_percentage'] < 60.0
    is_low_attendance = (pd.to_numeric(df['attendance_pct'], errors='coerce') < 75.0) if 'attendance_pct' in df.columns else False
    is_low_assignments = (pd.to_numeric(df['assignments_completed_pct'], errors='coerce') < 65.0) if 'assignments_completed_pct' in df.columns else False
    
    df['is_at_risk'] = is_low_academic | is_low_attendance | is_low_assignments
    
    # Risk factor explanation
    def get_risk_reasons(row):
        reasons = []
        if row['average_percentage'] < 60:
            reasons.append("Low Academic Score (< 60%)")
        if 'attendance_pct' in row and pd.notna(row['attendance_pct']) and float(row['attendance_pct']) < 75:
            reasons.append(f"Low Attendance ({row['attendance_pct']}%)")
        if 'assignments_completed_pct' in row and pd.notna(row['assignments_completed_pct']) and float(row['assignments_completed_pct']) < 65:
            reasons.append(f"Missing Coursework ({row['assignments_completed_pct']}%)")
        return ", ".join(reasons) if reasons else "Good Standing"

    df['risk_factors'] = df.apply(get_risk_reasons, axis=1)
    
    return df, subject_cols

def load_data(uploaded_file=None, sample_path=None) -> tuple[pd.DataFrame, list[str]]:
    """Load data from an uploaded file object or fallback to sample CSV."""
    if uploaded_file is not None:
        filename = uploaded_file.name
        if filename.endswith('.csv'):
            raw_df = pd.read_csv(uploaded_file)
        elif filename.endswith(('.xlsx', '.xls')):
            raw_df = pd.read_excel(uploaded_file)
        else:
            raise ValueError("Unsupported file format! Please upload a CSV or Excel file.")
    elif sample_path and os.path.exists(sample_path):
        raw_df = pd.read_csv(sample_path)
    else:
        raw_df = generate_sample_dataset()
        
    return preprocess_student_data(raw_df)
