"""
Core Analytics Engine for Student Performance Analyzer.
Calculates class KPIs, subject statistics, grade distributions, correlations,
and individual student performance profiles with robust error handling.
"""

import pandas as pd
import numpy as np

def compute_overall_kpis(df: pd.DataFrame) -> dict:
    """Calculate high-level key performance indicators for the class."""
    if df.empty or 'average_percentage' not in df.columns:
        return {
            'total_students': 0,
            'avg_score': 0.0,
            'median_score': 0.0,
            'highest_score': 0.0,
            'lowest_score': 0.0,
            'pass_rate': 0.0,
            'passed_count': 0,
            'failed_count': 0,
            'at_risk_count': 0,
            'at_risk_pct': 0.0,
            'avg_attendance': None,
            'avg_study_hours': None
        }
        
    total_students = len(df)
    avg_score = float(df['average_percentage'].mean())
    median_score = float(df['average_percentage'].median())
    highest_score = float(df['average_percentage'].max())
    lowest_score = float(df['average_percentage'].min())
    
    passed_count = int(df['passed'].sum()) if 'passed' in df.columns else int((df['average_percentage'] >= 60).sum())
    pass_rate = (passed_count / max(1, total_students)) * 100.0
    
    at_risk_count = int(df['is_at_risk'].sum()) if 'is_at_risk' in df.columns else 0
    at_risk_pct = (at_risk_count / max(1, total_students)) * 100.0
    
    avg_attendance = float(df['attendance_pct'].mean()) if 'attendance_pct' in df.columns and not df['attendance_pct'].isna().all() else None
    avg_study_hours = float(df['study_hours_weekly'].mean()) if 'study_hours_weekly' in df.columns and not df['study_hours_weekly'].isna().all() else None
    
    return {
        'total_students': total_students,
        'avg_score': round(avg_score, 1),
        'median_score': round(median_score, 1),
        'highest_score': round(highest_score, 1),
        'lowest_score': round(lowest_score, 1),
        'pass_rate': round(pass_rate, 1),
        'passed_count': passed_count,
        'failed_count': max(0, total_students - passed_count),
        'at_risk_count': at_risk_count,
        'at_risk_pct': round(at_risk_pct, 1),
        'avg_attendance': round(avg_attendance, 1) if avg_attendance is not None else None,
        'avg_study_hours': round(avg_study_hours, 1) if avg_study_hours is not None else None
    }

def compute_grade_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Compute count and percentage distribution across letter grades."""
    order = ['A', 'B', 'C', 'D', 'F']
    if df.empty or 'grade' not in df.columns:
        return pd.DataFrame({
            'Grade': order,
            'Count': [0]*5,
            'Percentage': [0.0]*5,
            'Description': [
                'Excellent (90-100%)',
                'Good (80-89%)',
                'Satisfactory (70-79%)',
                'Needs Improvement (60-69%)',
                'Failing (<60%)'
            ]
        })
        
    counts = df['grade'].value_counts().reindex(order, fill_value=0)
    total = max(1, len(df))
    percentages = (counts / total * 100).round(1)
    
    dist_df = pd.DataFrame({
        'Grade': order,
        'Count': counts.values,
        'Percentage': percentages.values,
        'Description': [
            'Excellent (90-100%)',
            'Good (80-89%)',
            'Satisfactory (70-79%)',
            'Needs Improvement (60-69%)',
            'Failing (<60%)'
        ]
    })
    return dist_df

def compute_subject_statistics(df: pd.DataFrame, subject_cols: list[str]) -> pd.DataFrame:
    """Compute mean, median, min, max, std dev, and pass rate for each subject."""
    if df.empty or not subject_cols:
        return pd.DataFrame(columns=['Subject', 'Average', 'Median', 'Std Dev', 'Min', 'Max', 'Pass Rate (%)'])
        
    records = []
    for sub in subject_cols:
        if sub not in df.columns:
            continue
        series = pd.to_numeric(df[sub], errors='coerce').dropna()
        if len(series) == 0:
            continue
        mean_val = float(series.mean())
        median_val = float(series.median())
        std_val = float(series.std()) if len(series) > 1 else 0.0
        min_val = float(series.min())
        max_val = float(series.max())
        pass_rate = float((series >= 60.0).sum() / len(series) * 100.0)
        
        records.append({
            'Subject': sub,
            'Average': round(mean_val, 1),
            'Median': round(median_val, 1),
            'Std Dev': round(std_val, 1),
            'Min': round(min_val, 1),
            'Max': round(max_val, 1),
            'Pass Rate (%)': round(pass_rate, 1)
        })
        
    return pd.DataFrame(records)

def get_top_and_low_performers(df: pd.DataFrame, n: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retrieve top ranking students and students in need of academic support."""
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()
        
    cols_to_show = ['class_rank', 'student_id', 'name', 'average_percentage', 'grade', 'is_at_risk']
    available_cols = [c for c in cols_to_show if c in df.columns]
    
    top_students = df.sort_values(by='average_percentage', ascending=False).head(n)[available_cols]
    low_students = df.sort_values(by='average_percentage', ascending=True).head(n)[available_cols]
    
    return top_students, low_students

def get_student_profile(df: pd.DataFrame, identifier: str, subject_cols: list[str]) -> dict | None:
    """Fetch complete academic profile, radar benchmark data, and strengths/weaknesses for a student."""
    if df.empty:
        return None
        
    str_id = str(identifier).strip().lower()
    matches = df[
        (df['student_id'].astype(str).str.strip().str.lower() == str_id) |
        (df['name'].astype(str).str.strip().str.lower() == str_id)
    ]
    
    if matches.empty:
        return None
        
    student = matches.iloc[0]
    total_students = max(1, len(df))
    
    # Class averages for subjects
    class_subject_avg = {}
    student_subject_scores = {}
    
    for sub in subject_cols:
        if sub in df.columns:
            class_subject_avg[sub] = round(float(df[sub].mean()), 1)
            if pd.notna(student.get(sub)):
                student_subject_scores[sub] = round(float(student[sub]), 1)
                
    # Identify Strengths & Weaknesses
    subject_diffs = {sub: student_subject_scores[sub] - class_subject_avg[sub] for sub in student_subject_scores if sub in class_subject_avg}
    sorted_diffs = sorted(subject_diffs.items(), key=lambda x: x[1], reverse=True)
    
    strengths = [f"{sub} (+{diff:+.1f} vs class avg)" for sub, diff in sorted_diffs if diff > 0]
    weaknesses = [f"{sub} ({diff:+.1f} vs class avg)" for sub, diff in sorted_diffs if diff < 0]
    
    # Percentile calculation
    percentile = round(float((df['average_percentage'] < student['average_percentage']).sum() / total_students * 100), 1)
    
    def safe_val(val):
        return round(float(val), 1) if pd.notna(val) else None
        
    return {
        'student_id': str(student['student_id']),
        'name': str(student['name']),
        'gender': str(student.get('gender', 'N/A')),
        'grade_level': str(student.get('grade_level', 'N/A')),
        'average_percentage': round(float(student['average_percentage']), 1),
        'letter_grade': str(student.get('grade', 'N/A')),
        'class_rank': int(student.get('class_rank', 1)),
        'total_students': total_students,
        'percentile': percentile,
        'passed': bool(student.get('passed', True)),
        'is_at_risk': bool(student.get('is_at_risk', False)),
        'risk_factors': str(student.get('risk_factors', 'None')),
        'attendance_pct': safe_val(student.get('attendance_pct')),
        'study_hours_weekly': safe_val(student.get('study_hours_weekly')),
        'assignments_completed_pct': safe_val(student.get('assignments_completed_pct')),
        'midterm_score': safe_val(student.get('midterm_score')),
        'final_exam_score': safe_val(student.get('final_exam_score')),
        'subject_scores': student_subject_scores,
        'class_subject_avg': class_subject_avg,
        'strengths': strengths,
        'weaknesses': weaknesses
    }

def get_actionable_recommendations(profile: dict) -> list[str]:
    """Generate personalized recommendations and interventions based on student data."""
    if not profile:
        return ["✅ Maintain standard study progress."]
        
    recs = []
    avg_score = profile.get('average_percentage', 70.0)
    
    if avg_score < 60:
        recs.append("🚨 **Academic Intervention Needed**: Schedule 1-on-1 tutoring sessions focusing on foundational concepts.")
    elif avg_score >= 85:
        recs.append("🌟 **Advanced Enrichment**: Encourage participation in academic competitions, honors tracks, or peer mentoring.")
        
    attendance = profile.get('attendance_pct')
    if attendance is not None and attendance < 75:
        recs.append(f"⚠️ **Attendance Alert**: Attendance is currently at {attendance}%. Contact parent/guardian to address absence patterns.")
        
    study_hrs = profile.get('study_hours_weekly')
    if study_hrs is not None and study_hrs < 5:
        recs.append("⏱️ **Study Habit Coaching**: Recommend establishing a structured daily study schedule of at least 8-10 hours/week.")
        
    assignments = profile.get('assignments_completed_pct')
    if assignments is not None and assignments < 70:
        recs.append("📝 **Homework Accountability**: Implement a weekly assignment tracker to improve completion rate.")
        
    if profile.get('weaknesses'):
        weakest_sub = profile['weaknesses'][-1]
        recs.append(f"🎯 **Targeted Focus**: Prioritize extra practice and revision in {weakest_sub}.")
        
    if not recs:
        recs.append("✅ **Consistent Performance**: Maintain current study habits and engagement levels.")
        
    return recs
