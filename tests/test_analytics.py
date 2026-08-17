"""
Comprehensive Unit, Resilience, Authentication, and Security Alert Tests.
"""

import unittest
import os
import sys
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.data_loader import generate_sample_dataset, preprocess_student_data, assign_grade, detect_subject_columns
from src.analytics import (
    compute_overall_kpis,
    compute_grade_distribution,
    compute_subject_statistics,
    get_top_and_low_performers,
    get_student_profile,
    get_actionable_recommendations
)
from src.visualizations import (
    plot_grade_donut,
    plot_score_distribution,
    plot_subject_boxplots,
    plot_correlation_heatmap,
    plot_student_radar,
    plot_student_bar_comparison,
    plot_attendance_vs_score
)
from src.ml_model import PerformancePredictor
from src.auth import authenticate_user, register_user, hash_password
from src.security import record_and_dispatch_security_alert, load_security_logs

class TestStudentPerformanceAnalyzer(unittest.TestCase):
    
    def setUp(self):
        self.df = generate_sample_dataset(num_students=60, seed=42)
        self.processed_df, self.subjects = preprocess_student_data(self.df)

    def test_sample_generation(self):
        self.assertEqual(len(self.df), 60)
        self.assertIn('student_id', self.df.columns)
        self.assertIn('Math', self.df.columns)
        self.assertIn('attendance_pct', self.df.columns)

    def test_assign_grade(self):
        self.assertEqual(assign_grade(95), 'A')
        self.assertEqual(assign_grade(85), 'B')
        self.assertEqual(assign_grade(75), 'C')
        self.assertEqual(assign_grade(65), 'D')
        self.assertEqual(assign_grade(55), 'F')
        self.assertEqual(assign_grade(np.nan), 'F')

    def test_preprocessing(self):
        self.assertIn('average_percentage', self.processed_df.columns)
        self.assertIn('grade', self.processed_df.columns)
        self.assertIn('class_rank', self.processed_df.columns)
        self.assertIn('is_at_risk', self.processed_df.columns)
        self.assertTrue(len(self.subjects) > 0)

    def test_detect_subject_columns(self):
        test_df = pd.DataFrame({
            'student_id': ['STU1'],
            'student_name': ['Alice'],
            'Physics': [88],
            'Chemistry': [92],
            'Biology': [79],
            'attendance_pct': [90]
        })
        subs = detect_subject_columns(test_df)
        self.assertIn('Physics', subs)
        self.assertIn('Chemistry', subs)
        self.assertIn('Biology', subs)
        self.assertNotIn('attendance_pct', subs)

    def test_compute_kpis(self):
        kpis = compute_overall_kpis(self.processed_df)
        self.assertEqual(kpis['total_students'], 60)
        self.assertTrue(0 <= kpis['pass_rate'] <= 100)
        self.assertIn('avg_score', kpis)
        self.assertIn('at_risk_count', kpis)

    def test_grade_distribution(self):
        dist = compute_grade_distribution(self.processed_df)
        self.assertEqual(len(dist), 5)
        self.assertEqual(dist['Count'].sum(), 60)

    def test_subject_statistics(self):
        stats = compute_subject_statistics(self.processed_df, self.subjects)
        self.assertEqual(len(stats), len(self.subjects))
        for _, row in stats.iterrows():
            self.assertTrue(0 <= row['Average'] <= 100)

    def test_student_profile(self):
        sample_id = self.processed_df['student_id'].iloc[0]
        profile = get_student_profile(self.processed_df, sample_id, self.subjects)
        self.assertIsNotNone(profile)
        self.assertEqual(profile['student_id'], sample_id)
        self.assertIn('strengths', profile)
        self.assertIn('weaknesses', profile)
        
        recs = get_actionable_recommendations(profile)
        self.assertTrue(len(recs) > 0)

    def test_visualizations_render_without_error(self):
        dist = compute_grade_distribution(self.processed_df)
        sample_id = self.processed_df['student_id'].iloc[0]
        profile = get_student_profile(self.processed_df, sample_id, self.subjects)
        
        fig_donut = plot_grade_donut(dist)
        fig_hist = plot_score_distribution(self.processed_df)
        fig_box = plot_subject_boxplots(self.processed_df, self.subjects)
        fig_corr = plot_correlation_heatmap(self.processed_df)
        fig_radar = plot_student_radar(profile)
        fig_bar = plot_student_bar_comparison(profile)
        fig_scatter = plot_attendance_vs_score(self.processed_df)
        
        self.assertIsNotNone(fig_donut)
        self.assertIsNotNone(fig_hist)
        self.assertIsNotNone(fig_box)
        self.assertIsNotNone(fig_corr)
        self.assertIsNotNone(fig_radar)
        self.assertIsNotNone(fig_bar)
        self.assertIsNotNone(fig_scatter)

    def test_ml_predictor_and_simulation(self):
        predictor = PerformancePredictor()
        trained = predictor.fit(self.processed_df)
        self.assertTrue(trained)
        self.assertTrue(predictor.is_trained)
        
        base_features = {
            'attendance_pct': 70.0,
            'study_hours_weekly': 5.0,
            'assignments_completed_pct': 60.0,
            'midterm_score': 65.0
        }
        pred_score = predictor.predict(base_features)
        self.assertTrue(0 <= pred_score <= 100)
        
        sim_res = predictor.simulate(base_features, {'attendance_pct': 95.0, 'study_hours_weekly': 15.0})
        self.assertIn('new_score', sim_res)
        self.assertIn('delta', sim_res)
        self.assertIn('new_grade', sim_res)

    def test_authentication_and_registration(self):
        teacher, status, _ = authenticate_user("teacher", "admin123")
        self.assertIsNotNone(teacher)
        self.assertEqual(status, "SUCCESS")
        self.assertEqual(teacher['role'], 'teacher')
        
        student, status, _ = authenticate_user("STU1001", "student123")
        self.assertIsNotNone(student)
        self.assertEqual(status, "SUCCESS")
        self.assertEqual(student['role'], 'student')
        
        # Test Invalid User
        none_user, status, _ = authenticate_user("non_existent_user_999", "password")
        self.assertIsNone(none_user)
        self.assertEqual(status, "USER_NOT_FOUND")

    def test_unauthorized_access_triggers_security_alert(self):
        # When an unauthorized person tries to enter wrong password for STU1001
        user, status, alert_event = authenticate_user("STU1001", "WRONG_PASSWORD_ATTEMPT")
        self.assertIsNone(user)
        self.assertEqual(status, "WRONG_PASSWORD_ALERT_TRIGGERED")
        self.assertIsNotNone(alert_event)
        self.assertEqual(alert_event['username'], "STU1001")
        self.assertIn("aarav.smith", alert_event['email'])
        self.assertIn("html_preview", alert_event)
        
        # Verify log entry persisted
        logs = load_security_logs()
        self.assertTrue(len(logs) > 0)
        self.assertEqual(logs[0]['username'], "STU1001")

if __name__ == '__main__':
    unittest.main()
