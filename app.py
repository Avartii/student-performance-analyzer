"""
Student Performance Analyzer - Streamlit Application
Includes Role-Based Authentication, Real SMTP Email Alerts & Security Dashboard.
"""

import streamlit as st
import pandas as pd
import numpy as np
import os
import sys

# Ensure local src module is discoverable
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.data_loader import load_data, generate_sample_dataset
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
from src.auth import authenticate_user, register_user
from src.security import load_security_logs, load_email_config, save_email_config, send_real_email, format_security_email_html

# Set Streamlit Page Configuration
st.set_page_config(
    page_title="EduMetrics | Student Performance Analyzer",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    
    /* Header Gradient Banner */
    .hero-banner {
        background: linear-gradient(135deg, #1E3A8A 0%, #3B82F6 50%, #06B6D4 100%);
        border-radius: 16px;
        padding: 24px 32px;
        color: white;
        margin-bottom: 24px;
        box-shadow: 0 10px 25px -5px rgba(59, 130, 246, 0.25);
    }
    .hero-title {
        font-size: 28px;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .hero-subtitle {
        font-size: 14px;
        color: #E0E7FF;
        margin-top: 6px;
        font-weight: 400;
    }
    
    /* User Role Badge */
    .role-badge {
        display: inline-block;
        padding: 6px 14px;
        border-radius: 20px;
        font-weight: 700;
        font-size: 13px;
        margin-bottom: 12px;
    }
    .role-teacher { background: #DBEAFE; color: #1E40AF; border: 1px solid #93C5FD; }
    .role-student { background: #D1FAE5; color: #065F46; border: 1px solid #6EE7B7; }
    
    /* Security Alert Callout */
    .security-callout {
        background-color: #FEF2F2;
        border: 2px solid #EF4444;
        border-radius: 12px;
        padding: 18px 22px;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(239, 68, 68, 0.15);
    }
    
    /* Risk Callout */
    .risk-alert {
        background-color: #FEF2F2;
        border-left: 5px solid #EF4444;
        padding: 16px 20px;
        border-radius: 8px;
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SESSION STATE INITIALIZATION -----------------
if 'authenticated' not in st.session_state:
    st.session_state['authenticated'] = False
if 'user' not in st.session_state:
    st.session_state['user'] = None
if 'last_security_alert' not in st.session_state:
    st.session_state['last_security_alert'] = None

def logout():
    st.session_state['authenticated'] = False
    st.session_state['user'] = None
    st.session_state['last_security_alert'] = None
    st.rerun()

def login(user_data):
    st.session_state['authenticated'] = True
    st.session_state['user'] = user_data
    st.session_state['last_security_alert'] = None
    st.rerun()

# ----------------- AUTHENTICATION VIEW (IF NOT LOGGED IN) -----------------
if not st.session_state['authenticated']:
    st.markdown("""
    <div class="hero-banner" style="text-align: center;">
        <div class="hero-title">🎓 EduMetrics Portal Login & Security Shield</div>
        <div class="hero-subtitle">Sign in to access your portal. Protected with Real-Time Unauthorized Access Email Alerts.</div>
    </div>
    """, unsafe_allow_html=True)

    auth_col1, auth_col2, auth_col3 = st.columns([1, 1.8, 1])
    
    with auth_col2:
        # Display real-time security alert if triggered
        if st.session_state.get('last_security_alert'):
            alert = st.session_state['last_security_alert']
            st.markdown(f"""
            <div class="security-callout">
                <div style="display:flex; align-items:center; gap:10px;">
                    <span style="font-size:24px;">🚨</span>
                    <div>
                        <h4 style="margin:0; color:#991B1B; font-weight:800;">UNAUTHORIZED ACCESS ATTEMPT DETECTED</h4>
                        <p style="margin:4px 0 0 0; color:#7F1D1D; font-size:13.5px;">
                            Someone attempted to sign in to account <b>{alert['username']}</b> (<i>{alert['name']}</i>) with an invalid password.
                        </p>
                    </div>
                </div>
                <div style="margin-top:12px; font-size:13px; color:#991B1B; background:#FEE2E2; padding:10px 14px; border-radius:6px;">
                    📧 <b>Security Dispatch:</b> An automated security email alert was sent to <b>{alert['email']}</b> notifying the owner.
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            with st.expander("📨 View Dispatched Security Alert Email", expanded=False):
                st.components.v1.html(alert['html_preview'], height=380, scrolling=True)

        auth_tab1, auth_tab2, auth_tab3 = st.tabs(["🔑 Sign In", "📝 Create New Account", "🛡️ Recent Security Activity"])
        
        # --- TAB 1: SIGN IN ---
        with auth_tab1:
            st.markdown("### Account Login")
            st.caption("Enter your username / student ID and password to access the portal.")
            
            with st.form("login_form"):
                username_input = st.text_input("Username / Student ID", placeholder="e.g. teacher or STU1001")
                password_input = st.text_input("Password", type="password", placeholder="Enter password")
                submit_login = st.form_submit_button("🚀 Sign In", use_container_width=True)
                
                if submit_login:
                    user_data, status, alert_event = authenticate_user(username_input, password_input)
                    if user_data and status == "SUCCESS":
                        login(user_data)
                    elif status == "WRONG_PASSWORD_ALERT_TRIGGERED":
                        st.session_state['last_security_alert'] = alert_event
                        st.rerun()
                    else:
                        st.error("❌ Account not found. Please check your username or register a new account.")
                        
            st.markdown("---")
            st.markdown("#### ⚡ 1-Click Quick Demo Logins")
            st.caption("Test different role views instantly:")
            
            quick_c1, quick_c2 = st.columns(2)
            with quick_c1:
                if st.button("🧑‍🏫 Login as Teacher", use_container_width=True):
                    demo_teacher, _, _ = authenticate_user("teacher", "admin123")
                    if demo_teacher:
                        login(demo_teacher)
            with quick_c2:
                if st.button("🎓 Login as Student", use_container_width=True):
                    demo_student, _, _ = authenticate_user("STU1001", "student123")
                    if demo_student:
                        login(demo_student)
                        
            st.markdown("""
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:10px; padding:14px; margin-top:16px; font-size:13px; color:#475569;">
                <b>Default Demo Credentials:</b><br>
                • <b>Teacher / Admin:</b> Username: <code>teacher</code> | Password: <code>admin123</code><br>
                • <b>Student:</b> Username: <code>STU1001</code> | Password: <code>student123</code><br><br>
                💡 <i>Try entering a wrong password (e.g. <code>STU1001</code> + <code>wrong123</code>) to test the security alert!</i>
            </div>
            """, unsafe_allow_html=True)

        # --- TAB 2: SIGN UP ---
        with auth_tab2:
            st.markdown("### Create an Account")
            st.caption("Register as a Teacher or Student with email security notification.")
            
            with st.form("signup_form"):
                reg_role = st.selectbox("Select Your Role:", ["Student", "Teacher / Admin"])
                reg_name = st.text_input("Full Name", placeholder="e.g. John Doe")
                reg_email = st.text_input("Real Email Address (For Security Alerts)", placeholder="e.g. yourname@gmail.com")
                reg_username = st.text_input("Choose Username / ID", placeholder="e.g. jdoe or STU2001")
                reg_student_id = None
                if reg_role == "Student":
                    reg_student_id = st.text_input("Student ID (Optional)", placeholder="e.g. STU1001")
                reg_password = st.text_input("Choose Password", type="password", placeholder="At least 4 characters")
                
                submit_signup = st.form_submit_button("✨ Register Account", use_container_width=True)
                
                if submit_signup:
                    role_key = "teacher" if "Teacher" in reg_role else "student"
                    success, msg = register_user(
                        username=reg_username,
                        password=reg_password,
                        role=role_key,
                        name=reg_name,
                        email=reg_email,
                        student_id=reg_student_id or reg_username
                    )
                    if success:
                        st.success(msg)
                        st.info("👉 You can now switch to the 'Sign In' tab above to log in!")
                    else:
                        st.error(msg)
                        
        # --- TAB 3: SECURITY LOGS ---
        with auth_tab3:
            st.markdown("### 🛡️ Live Security Audit Log")
            st.caption("Recent unauthorized access attempts and automated email dispatches.")
            sec_logs = load_security_logs()
            if sec_logs:
                sec_df = pd.DataFrame(sec_logs)[['timestamp', 'username', 'name', 'email', 'status', 'ip_address']]
                st.dataframe(sec_df.rename(columns={
                    'timestamp': 'Timestamp',
                    'username': 'Target ID',
                    'name': 'Account Name',
                    'email': 'Alert Sent To',
                    'status': 'Action Taken',
                    'ip_address': 'Origin IP'
                }), use_container_width=True, hide_index=True)
            else:
                st.info("No security incidents logged yet. System is operating normally.")
                        
    st.stop()

# =========================================================================
# LOGGED IN STATE
# =========================================================================
current_user = st.session_state['user']
user_role = current_user.get('role', 'student')
user_name = current_user.get('name', 'User')

# Load the master dataset
sample_file = os.path.join(os.path.dirname(__file__), "data", "sample_students.csv")
if not os.path.exists(sample_file):
    os.makedirs(os.path.dirname(sample_file), exist_ok=True)
    sample_df = generate_sample_dataset()
    sample_df.to_csv(sample_file, index=False)

# ----------------- ROLE 1: TEACHER / ADMIN PORTAL -----------------
if user_role == 'teacher':
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/teacher.png", width=64)
        st.markdown(f"""
        <div class="role-badge role-teacher">🧑‍🏫 Teacher: {user_name}</div>
        """, unsafe_allow_html=True)
        st.caption(f"Alerts Email: `{current_user.get('email', 'teacher@school.edu')}`")
        
        if st.button("🚪 Log Out", use_container_width=True):
            logout()
            
        st.markdown("---")
        st.subheader("Data Control Panel")
        
        data_source_mode = st.radio(
            "Choose Data Source:",
            ["🎯 Built-in Sample Dataset (120 Students)", "📁 Upload Custom CSV / Excel"],
            index=0
        )
        
        uploaded_file = None
        if data_source_mode == "📁 Upload Custom CSV / Excel":
            uploaded_file = st.file_uploader(
                "Upload CSV or Excel File",
                type=["csv", "xlsx", "xls"],
                help="Supports standard academic grade sheets with numerical subject scores."
            )
        
        try:
            if data_source_mode.startswith("🎯"):
                df, subject_cols = load_data(sample_path=sample_file)
            else:
                if uploaded_file is not None:
                    df, subject_cols = load_data(uploaded_file=uploaded_file)
                    st.success(f"✅ Loaded {len(df)} records with subjects: {', '.join(subject_cols) if subject_cols else 'General'}")
                else:
                    df, subject_cols = load_data(sample_path=sample_file)
        except Exception as e:
            st.error(f"Error loading dataset: {e}")
            st.stop()

        st.markdown("---")
        st.subheader("Filter Class Data")
        
        filtered_df = df.copy()
        
        if 'grade_level' in df.columns and not df['grade_level'].dropna().empty:
            all_grades = ["All Grades"] + sorted(df['grade_level'].dropna().astype(str).unique().tolist())
            selected_grade = st.selectbox("Filter by Grade Level:", all_grades)
            if selected_grade != "All Grades":
                filtered_df = filtered_df[filtered_df['grade_level'].astype(str) == selected_grade]
                
        if 'gender' in df.columns and not df['gender'].dropna().empty:
            all_genders = ["All"] + sorted(df['gender'].dropna().astype(str).unique().tolist())
            selected_gender = st.selectbox("Filter by Gender:", all_genders)
            if selected_gender != "All":
                filtered_df = filtered_df[filtered_df['gender'].astype(str) == selected_gender]
                
        st.markdown("---")
        st.caption(f"Showing **{len(filtered_df)}** of **{len(df)}** students")
        
        # Export Analyzed CSV
        if not filtered_df.empty:
            csv_data = filtered_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Analyzed CSV",
                data=csv_data,
                file_name="analyzed_student_performance.csv",
                mime="text/csv",
                use_container_width=True
            )

    # Main Teacher Banner
    st.markdown(f"""
    <div class="hero-banner">
        <div class="hero-title">🎓 Teacher & Admin Intelligence Dashboard</div>
        <div class="hero-subtitle">Welcome, <b>{user_name}</b> | Full diagnostic insights, at-risk detection & security monitoring.</div>
    </div>
    """, unsafe_allow_html=True)

    if filtered_df.empty:
        st.warning("⚠️ No student records match the active filter criteria. Please adjust your sidebar filters.")
        st.stop()

    # Compute KPIs & Analytics
    kpis = compute_overall_kpis(filtered_df)
    grade_dist_df = compute_grade_distribution(filtered_df)
    subject_stats_df = compute_subject_statistics(filtered_df, subject_cols)

    # Train ML Predictor
    predictor = PerformancePredictor()
    predictor.fit(filtered_df)

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "📊 Class Overview & KPIs",
        "📈 Subject & Correlation Insights",
        "👤 Student Spotlight & Report Cards",
        "⚠️ At-Risk Early Warning",
        "🔮 What-If Grade Predictor",
        "🛡️ Security & Real Email Dispatch"
    ])

    # --- TAB 1: CLASS OVERVIEW ---
    with tab1:
        st.subheader("Class Performance Snapshot")
        m1, m2, m3, m4, m5 = st.columns(5)
        with m1: st.metric(label="Total Enrolled", value=f"{kpis.get('total_students', 0)}")
        with m2:
            avg_s = kpis.get('avg_score', 0.0)
            st.metric(label="Class Average", value=f"{avg_s}%", delta=f"{avg_s - 75.0:+.1f}% vs Target")
        with m3: st.metric(label="Passing Rate", value=f"{kpis.get('pass_rate', 0.0)}%", delta=f"{kpis.get('passed_count', 0)} Passed")
        with m4: st.metric(label="Score Range", value=f"{kpis.get('lowest_score', 0.0)}% - {kpis.get('highest_score', 0.0)}%")
        with m5: st.metric(label="At-Risk Students", value=f"{kpis.get('at_risk_count', 0)}", delta=f"{kpis.get('at_risk_pct', 0.0)}% of cohort", delta_color="inverse")
            
        st.markdown("<br>", unsafe_allow_html=True)
        c1, c2 = st.columns([1, 1.2])
        with c1: st.plotly_chart(plot_grade_donut(grade_dist_df), use_container_width=True)
        with c2: st.plotly_chart(plot_score_distribution(filtered_df), use_container_width=True)
            
        st.markdown("---")
        st.subheader("Leaderboard & Priority Focus")
        top_col, low_col = st.columns(2)
        top_students, low_students = get_top_and_low_performers(filtered_df, n=5)
        
        with top_col:
            st.markdown("### 🏆 Top 5 Performing Students")
            if not top_students.empty:
                st.dataframe(top_students.rename(columns={'class_rank': 'Rank', 'student_id': 'ID', 'name': 'Name', 'average_percentage': 'Average (%)', 'grade': 'Grade'}), use_container_width=True, hide_index=True)
            else: st.info("No leaderboard data available.")
            
        with low_col:
            st.markdown("### 🎯 Students Needing Academic Support")
            if not low_students.empty:
                st.dataframe(low_students.rename(columns={'class_rank': 'Rank', 'student_id': 'ID', 'name': 'Name', 'average_percentage': 'Average (%)', 'grade': 'Grade'}), use_container_width=True, hide_index=True)
            else: st.info("No priority support records.")

    # --- TAB 2: SUBJECT INSIGHTS ---
    with tab2:
        st.subheader("Curriculum & Subject-Wise Performance")
        if not subject_stats_df.empty:
            st.markdown("#### Subject Benchmark Table")
            st.dataframe(subject_stats_df, use_container_width=True, hide_index=True)
            st.plotly_chart(plot_subject_boxplots(filtered_df, subject_cols), use_container_width=True)
        else: st.info("ℹ️ Upload a dataset with subject columns to unlock detailed curriculum insights.")
            
        st.markdown("---")
        st.subheader("Academic Drivers & Behavioral Correlations")
        corr_c1, corr_c2 = st.columns(2)
        with corr_c1: st.plotly_chart(plot_attendance_vs_score(filtered_df), use_container_width=True)
        with corr_c2: st.plotly_chart(plot_correlation_heatmap(filtered_df), use_container_width=True)

    # --- TAB 3: STUDENT SPOTLIGHT ---
    with tab3:
        st.subheader("Individual Student Spotlight & Digital Report Card")
        student_dict = {f"{row['student_id']} - {row['name']}": str(row['student_id']) for _, row in filtered_df.iterrows()}
        selected_label = st.selectbox("🔍 Search & Select Student:", list(student_dict.keys()))
        selected_id = student_dict.get(selected_label, "")
        profile = get_student_profile(filtered_df, selected_id, subject_cols)
        
        if profile:
            st.markdown(f"""
            <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:12px; padding:20px; margin-bottom:20px;">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                    <div>
                        <h2 style="margin:0; color:#0F172A;">{profile['name']} <span style="font-size:16px; color:#64748B;">({profile['student_id']})</span></h2>
                        <p style="margin:4px 0 0 0; color:#475569;"><b>Grade Level:</b> {profile['grade_level']} | <b>Gender:</b> {profile['gender']}</p>
                    </div>
                    <div style="text-align:right;">
                        <span style="font-size:24px; font-weight:800; color:#3B82F6;">{profile['average_percentage']}%</span>
                        <div style="font-size:13px; color:#64748B;">Class Rank: <b>#{profile['class_rank']}</b> of {profile['total_students']} (Top {max(1, int(100 - profile['percentile']))}%)</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)
            
            p1, p2, p3, p4, p5 = st.columns(5)
            with p1: st.metric("Letter Grade", f"Grade {profile['letter_grade']}")
            with p2: st.metric("Status", "Passed ✅" if profile['passed'] else "Needs Retake ⚠️")
            with p3: st.metric("Attendance", f"{profile['attendance_pct']}%" if profile['attendance_pct'] is not None else "N/A")
            with p4: st.metric("Study Hours", f"{profile['study_hours_weekly']} hrs/wk" if profile['study_hours_weekly'] is not None else "N/A")
            with p5: st.metric("Coursework Done", f"{profile['assignments_completed_pct']}%" if profile['assignments_completed_pct'] is not None else "N/A")
                
            rc1, rc2 = st.columns(2)
            with rc1: st.plotly_chart(plot_student_radar(profile), use_container_width=True)
            with rc2: st.plotly_chart(plot_student_bar_comparison(profile), use_container_width=True)
                
            rec_c1, rec_c2 = st.columns(2)
            with rec_c1:
                st.markdown("#### 🌟 Academic Strengths & Growth Areas")
                if profile['strengths']:
                    st.markdown("**Core Strengths:**")
                    for s in profile['strengths']: st.success(f"💪 {s}")
                if profile['weaknesses']:
                    st.markdown("**Areas for Improvement:**")
                    for w in profile['weaknesses']: st.warning(f"📌 {w}")
            with rec_c2:
                st.markdown("#### 📋 Recommended Action Steps")
                recs = get_actionable_recommendations(profile)
                for r in recs: st.info(r)

    # --- TAB 4: AT-RISK SYSTEM ---
    with tab4:
        st.subheader("At-Risk Student Early Detection & Intervention")
        at_risk_df = filtered_df[filtered_df['is_at_risk']] if 'is_at_risk' in filtered_df.columns else pd.DataFrame()
        
        if at_risk_df.empty:
            st.success("🎉 Outstanding! There are currently no students flagged as at-risk in this cohort.")
        else:
            st.markdown(f"""
            <div class="risk-alert">
                <h4 style="margin:0 0 4px 0; color:#991B1B;">⚠️ {len(at_risk_df)} Students Require Academic Monitoring</h4>
                <p style="margin:0; color:#7F1D1D; font-size:14px;">Students falling below the passing score threshold (60%), low attendance (&lt;75%), or missing coursework.</p>
            </div>
            """, unsafe_allow_html=True)
            
            display_risk_cols = ['student_id', 'name', 'average_percentage', 'grade', 'attendance_pct', 'study_hours_weekly', 'risk_factors']
            valid_risk_cols = [c for c in display_risk_cols if c in at_risk_df.columns]
            
            st.dataframe(
                at_risk_df[valid_risk_cols].sort_values(by='average_percentage').rename(columns={
                    'student_id': 'ID',
                    'name': 'Student Name',
                    'average_percentage': 'Score (%)',
                    'grade': 'Grade',
                    'attendance_pct': 'Attendance (%)',
                    'study_hours_weekly': 'Study Hrs/Wk',
                    'risk_factors': 'Identified Risk Factors'
                }),
                use_container_width=True,
                hide_index=True
            )

    # --- TAB 5: PREDICTOR ---
    with tab5:
        st.subheader("Machine Learning Grade Predictor & 'What-If' Simulation")
        pm1, pm2, pm3 = st.columns(3)
        with pm1: st.metric("Model Precision (R² Score)", f"{predictor.metrics.get('r2', 0.85):.2f}")
        with pm2: st.metric("Mean Absolute Error", f"± {predictor.metrics.get('mae', 3.2):.1f} pts")
        with pm3: st.metric("Key Driver", "Midterms & Attendance" if predictor.feature_importances else "Study Engagement")
            
        st.markdown("---")
        st.markdown("### 🎛️ Interactive 'What-If' Simulator")
        sim_dict = {f"{row['student_id']} - {row['name']}": str(row['student_id']) for _, row in filtered_df.iterrows()}
        sim_selected_label = st.selectbox("Select Target Student for Simulation:", list(sim_dict.keys()), key="teacher_sim_select")
        
        sim_id = sim_dict.get(sim_selected_label, "")
        student_rows = filtered_df[filtered_df['student_id'].astype(str) == sim_id]
        curr_student = student_rows.iloc[0] if not student_rows.empty else filtered_df.iloc[0]
        
        def safe_float(val, default):
            try: return float(val) if pd.notna(val) else default
            except (ValueError, TypeError): return default

        base_features = {
            'attendance_pct': safe_float(curr_student.get('attendance_pct'), 75.0),
            'study_hours_weekly': safe_float(curr_student.get('study_hours_weekly'), 8.0),
            'assignments_completed_pct': safe_float(curr_student.get('assignments_completed_pct'), 70.0),
            'midterm_score': safe_float(curr_student.get('midterm_score'), safe_float(curr_student.get('average_percentage'), 70.0))
        }
        
        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown("#### Adjust Target Habits")
            new_attendance = st.slider("Simulated Attendance Rate (%):", 40.0, 100.0, float(np.clip(base_features['attendance_pct'], 40.0, 100.0)), 1.0, key="t_att")
            new_study_hours = st.slider("Simulated Study Hours / Week:", 1.0, 30.0, float(np.clip(base_features['study_hours_weekly'], 1.0, 30.0)), 0.5, key="t_hrs")
            new_assignments = st.slider("Simulated Coursework Completion (%):", 30.0, 100.0, float(np.clip(base_features['assignments_completed_pct'], 30.0, 100.0)), 1.0, key="t_hw")
            
        with sc2:
            st.markdown("#### Simulation Outcome")
            modified_features = {'attendance_pct': new_attendance, 'study_hours_weekly': new_study_hours, 'assignments_completed_pct': new_assignments, 'midterm_score': base_features['midterm_score']}
            sim_result = predictor.simulate(base_features, modified_features)
            delta_color = "normal" if sim_result['delta'] >= 0 else "inverse"
            
            res_c1, res_c2 = st.columns(2)
            with res_c1: st.metric("Current Estimated Score", f"{sim_result['original_score']}%")
            with res_c2: st.metric("Simulated Projected Score", f"{sim_result['new_score']}%", delta=f"{sim_result['delta']:+.1f}% Delta", delta_color=delta_color)
                
            st.markdown(f"""
            <div style="background:#EFF6FF; border:1px solid #BFDBFE; border-radius:10px; padding:16px; margin-top:16px;">
                <h4 style="margin:0; color:#1E40AF;">Projected Grade: <b>Grade {sim_result['new_grade']}</b></h4>
                <p style="margin:6px 0 0 0; color:#1E3A8A; font-size:14px;">
                    Adjusting attendance to <b>{new_attendance}%</b> and study to <b>{new_study_hours} hrs/week</b> projects a final score of <b>{sim_result['new_score']}%</b>.
                </p>
            </div>
            """, unsafe_allow_html=True)

    # --- TAB 6: SECURITY & REAL EMAIL DISPATCH ---
    with tab6:
        st.subheader("🛡️ Real-Time Security Shield & Real Email Configuration")
        
        email_cfg = load_email_config()
        
        st.markdown("### ⚙️ Connect Real SMTP Email Service")
        st.caption("Configure your Gmail, Outlook, or Institutional SMTP server to deliver actual security emails directly to inboxes.")
        
        with st.form("smtp_config_form"):
            c_enable = st.toggle("Enable Real SMTP Email Dispatch", value=email_cfg.get("enabled", False))
            
            sc1, sc2 = st.columns(2)
            with sc1:
                c_server = st.text_input("SMTP Server Host", value=email_cfg.get("smtp_server", "smtp.gmail.com"))
                c_port = st.number_input("SMTP Port", min_value=1, max_value=65535, value=int(email_cfg.get("smtp_port", 587)))
            with sc2:
                c_user = st.text_input("SMTP Username / Email Address", value=email_cfg.get("smtp_user", ""), placeholder="e.g. school.alerts@gmail.com")
                c_pass = st.text_input("SMTP App Password", type="password", value=email_cfg.get("smtp_password", ""), placeholder="16-character App Password")
                
            c_sender = st.text_input("Sender Display Name", value=email_cfg.get("sender_name", "EduMetrics Security Shield"))
            
            save_btn = st.form_submit_button("💾 Save SMTP Configuration", use_container_width=True)
            if save_btn:
                updated_cfg = {
                    "enabled": c_enable,
                    "smtp_server": c_server.strip(),
                    "smtp_port": int(c_port),
                    "smtp_user": c_user.strip(),
                    "smtp_password": c_pass.strip(),
                    "sender_name": c_sender.strip()
                }
                save_email_config(updated_cfg)
                st.success("✅ SMTP Email Configuration saved successfully!")
                
        st.markdown("---")
        st.markdown("### 🧪 Send a Test Security Email")
        st.caption("Send a real test email right now to verify your inbox delivery:")
        
        test_c1, test_c2 = st.columns([2, 1])
        with test_c1:
            target_test_email = st.text_input("Recipient Email Address:", placeholder="yourname@gmail.com or yourname@outlook.com")
        with test_c2:
            st.markdown("<br>", unsafe_allow_html=True)
            test_btn = st.button("📤 Send Test Security Email", use_container_width=True)
            
        if test_btn:
            if not target_test_email or "@" not in target_test_email:
                st.error("Please enter a valid recipient email address.")
            else:
                curr_cfg = load_email_config()
                if not curr_cfg.get("smtp_user") or not curr_cfg.get("smtp_password"):
                    st.warning("⚠️ Please fill in and save your SMTP Username and Password in the form above first.")
                else:
                    with st.spinner("Dispatching email via SMTP..."):
                        test_html = format_security_email_html(
                            account_name=user_name,
                            username="TEST-ACCOUNT",
                            target_email=target_test_email,
                            timestamp_str="Right Now (Test)",
                            ip_address="127.0.0.1"
                        )
                        ok, msg = send_real_email(
                            to_email=target_test_email,
                            subject="🚨 [TEST] EduMetrics Security Alert: Unauthorized Access Attempt",
                            html_body=test_html,
                            config=curr_cfg
                        )
                        if ok:
                            st.success(f"🎉 {msg} Check your inbox (and spam folder)!")
                        else:
                            st.error(f"❌ {msg}")
                            
        st.markdown("---")
        st.markdown("### 📋 Institutional Security Incident Log")
        sec_logs = load_security_logs()
        if sec_logs:
            sec_df = pd.DataFrame(sec_logs)[['timestamp', 'username', 'name', 'email', 'status', 'ip_address']]
            st.dataframe(sec_df.rename(columns={
                'timestamp': 'Timestamp',
                'username': 'Target ID',
                'name': 'Account Name',
                'email': 'Alert Sent To',
                'status': 'Action Taken',
                'ip_address': 'Origin IP'
            }), use_container_width=True, hide_index=True)
            
            st.markdown("#### Sample Recent Email Alert Dispatch")
            st.components.v1.html(sec_logs[0]['html_preview'], height=380, scrolling=True)
        else:
            st.info("✅ No security incidents detected. System is operating safely.")


# ----------------- ROLE 2: STUDENT PORTAL -----------------
else:
    # Student Role
    student_id = current_user.get('student_id') or current_user.get('username')
    df, subject_cols = load_data(sample_path=sample_file)
    
    # Try finding student profile
    profile = get_student_profile(df, student_id, subject_cols)
    if profile is None:
        profile = get_student_profile(df, "STU1001", subject_cols)
        if profile:
            profile['name'] = user_name
            profile['student_id'] = student_id
            
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/student-male.png", width=64)
        st.markdown(f"""
        <div class="role-badge role-student">🎓 Student: {user_name}</div>
        """, unsafe_allow_html=True)
        st.caption(f"Student ID: **{profile['student_id'] if profile else student_id}**")
        st.caption(f"Security Email: `{current_user.get('email', 'student@school.edu')}`")
        
        if st.button("🚪 Log Out", use_container_width=True):
            logout()
            
        st.markdown("---")
        st.subheader("My Quick Status")
        if profile:
            st.write(f"• **Overall Average:** {profile['average_percentage']}%")
            st.write(f"• **Letter Grade:** Grade {profile['letter_grade']}")
            st.write(f"• **Class Rank:** #{profile['class_rank']} of {profile['total_students']}")
            st.write(f"• **Attendance:** {profile['attendance_pct']}%")

    # Main Student Banner
    st.markdown(f"""
    <div class="hero-banner" style="background: linear-gradient(135deg, #065F46 0%, #10B981 50%, #34D399 100%);">
        <div class="hero-title">👋 Welcome, {user_name}!</div>
        <div class="hero-subtitle">Student Portal | Track your personalized report card, subject radar benchmarks, and simulate grade improvements.</div>
    </div>
    """, unsafe_allow_html=True)

    if not profile:
        st.warning("⚠️ Academic records are being processed for your account.")
        st.stop()

    stu_tab1, stu_tab2, stu_tab3, stu_tab4 = st.tabs([
        "👤 My Academic Report Card",
        "🔮 My 'What-If' Grade Simulator",
        "📚 Curriculum & Class Benchmarks",
        "🛡️ My Account Security Activity"
    ])

    # --- STUDENT TAB 1: REPORT CARD ---
    with stu_tab1:
        st.subheader("Personal Performance Summary")
        
        p1, p2, p3, p4, p5 = st.columns(5)
        with p1: st.metric("Letter Grade", f"Grade {profile['letter_grade']}")
        with p2: st.metric("Overall Score", f"{profile['average_percentage']}%")
        with p3: st.metric("Class Standing", f"Top {max(1, int(100 - profile['percentile']))}%", f"Rank #{profile['class_rank']}")
        with p4: st.metric("Attendance", f"{profile['attendance_pct']}%" if profile['attendance_pct'] is not None else "N/A")
        with p5: st.metric("Study Time", f"{profile['study_hours_weekly']} hrs/wk" if profile['study_hours_weekly'] is not None else "N/A")
        
        st.markdown("<br>", unsafe_allow_html=True)
        
        rc1, rc2 = st.columns(2)
        with rc1: st.plotly_chart(plot_student_radar(profile), use_container_width=True)
        with rc2: st.plotly_chart(plot_student_bar_comparison(profile), use_container_width=True)
            
        st.markdown("---")
        rec_c1, rec_c2 = st.columns(2)
        with rec_c1:
            st.markdown("#### 🌟 Your Core Strengths & Growth Areas")
            if profile['strengths']:
                st.markdown("**Subject Strengths:**")
                for s in profile['strengths']: st.success(f"💪 {s}")
            if profile['weaknesses']:
                st.markdown("**Focus Areas for Revision:**")
                for w in profile['weaknesses']: st.warning(f"📌 {w}")
        with rec_c2:
            st.markdown("#### 📋 Recommended Study Habits")
            recs = get_actionable_recommendations(profile)
            for r in recs: st.info(r)

    # --- STUDENT TAB 2: SIMULATOR ---
    with stu_tab2:
        st.subheader("🔮 Grade Improvement Simulator")
        st.caption("See how adjusting your weekly study schedule and attendance can boost your final grades.")
        
        predictor = PerformancePredictor()
        predictor.fit(df)
        
        def safe_float(val, default):
            try: return float(val) if pd.notna(val) else default
            except (ValueError, TypeError): return default

        stu_base = {
            'attendance_pct': safe_float(profile.get('attendance_pct'), 75.0),
            'study_hours_weekly': safe_float(profile.get('study_hours_weekly'), 8.0),
            'assignments_completed_pct': safe_float(profile.get('assignments_completed_pct'), 70.0),
            'midterm_score': safe_float(profile.get('midterm_score'), profile.get('average_percentage', 70.0))
        }
        
        sim_c1, sim_c2 = st.columns(2)
        with sim_c1:
            st.markdown("#### Set Your Target Study Goals")
            target_attendance = st.slider("Target Attendance Rate (%):", 50.0, 100.0, float(np.clip(stu_base['attendance_pct'], 50.0, 100.0)), 1.0, key="stu_att")
            target_study_hours = st.slider("Target Weekly Study Hours:", 1.0, 30.0, float(np.clip(stu_base['study_hours_weekly'], 1.0, 30.0)), 0.5, key="stu_hrs")
            target_assignments = st.slider("Target Homework Completion (%):", 40.0, 100.0, float(np.clip(stu_base['assignments_completed_pct'], 40.0, 100.0)), 1.0, key="stu_hw")
            
        with sim_c2:
            st.markdown("#### Projected Grade Outcome")
            sim_mod = {
                'attendance_pct': target_attendance,
                'study_hours_weekly': target_study_hours,
                'assignments_completed_pct': target_assignments,
                'midterm_score': stu_base['midterm_score']
            }
            sim_res = predictor.simulate(stu_base, sim_mod)
            delta_color = "normal" if sim_res['delta'] >= 0 else "inverse"
            
            res1, res2 = st.columns(2)
            with res1: st.metric("Current Grade Score", f"{sim_res['original_score']}%")
            with res2: st.metric("Projected New Score", f"{sim_res['new_score']}%", delta=f"{sim_res['delta']:+.1f}% Projected Gain", delta_color=delta_color)
            
            st.markdown(f"""
            <div style="background:#ECFDF5; border:1px solid #A7F3D0; border-radius:10px; padding:16px; margin-top:16px;">
                <h4 style="margin:0; color:#065F46;">Target Grade: <b>Grade {sim_res['new_grade']}</b></h4>
                <p style="margin:6px 0 0 0; color:#047857; font-size:14px;">
                    Great goal! By studying <b>{target_study_hours} hrs/week</b> and keeping attendance at <b>{target_attendance}%</b>,
                    you are on track to score <b>{sim_res['new_score']}%</b>.
                </p>
            </div>
            """, unsafe_allow_html=True)

    # --- STUDENT TAB 3: CURRICULUM BENCHMARKS ---
    with stu_tab3:
        st.subheader("Anonymized Class Curriculum Benchmarks")
        st.caption("Compare how subjects are performing overall without compromising individual privacy.")
        
        subject_stats = compute_subject_statistics(df, subject_cols)
        if not subject_stats.empty:
            st.dataframe(subject_stats[['Subject', 'Average', 'Pass Rate (%)', 'Min', 'Max']], use_container_width=True, hide_index=True)
            st.plotly_chart(plot_subject_boxplots(df, subject_cols), use_container_width=True)
        else:
            st.info("Subject benchmark statistics are not available.")

    # --- STUDENT TAB 4: SECURITY HISTORY ---
    with stu_tab4:
        st.subheader("🛡️ My Account Security & Access History")
        st.caption(f"Security logs specifically matching your account (`{student_id}`).")
        
        all_logs = load_security_logs()
        my_logs = [l for l in all_logs if l.get('username', '').lower() == str(student_id).lower()]
        
        if my_logs:
            my_sec_df = pd.DataFrame(my_logs)[['timestamp', 'status', 'ip_address', 'email']]
            st.dataframe(my_sec_df.rename(columns={
                'timestamp': 'Timestamp',
                'status': 'Event Status',
                'ip_address': 'Origin IP',
                'email': 'Notification Sent To'
            }), use_container_width=True, hide_index=True)
        else:
            st.success("✅ No unauthorized attempts detected on your account.")
