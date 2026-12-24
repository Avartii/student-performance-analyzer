# 🎓 EduMetrics - Student Performance Analyzer

An interactive, user-friendly, and powerful academic data analytics application built with **Python**, **Streamlit**, **Pandas**, **Plotly**, and **Scikit-Learn**.

Designed for educators, counselors, administrators, and students to diagnose academic trends, uncover correlations, spot at-risk students early, and simulate grade improvements.

---

## 🌟 Key Features

1. **📊 Executive Class Dashboard & KPIs**:
   - Class average, pass rate, highest/lowest scores, and at-risk count.
   - Interactive donut chart for Grade Distribution (A, B, C, D, F).
   - Score distribution histogram with Mean & Median benchmarks.
   - Top Achievers Leaderboard & Priority Support list.

2. **📈 Subject & Correlation Analytics**:
   - Subject-wise statistical summary (Mean, Median, Std Dev, Min/Max, Pass Rate).
   - Box plots analyzing subject difficulty and score dispersion.
   - Interactive Correlation Heatmap between attendance, study hours, assignments, and grades.
   - Attendance vs. Performance scatter plot with trendline.

3. **👤 Individual Student Spotlight & Digital Report Card**:
   - Search & select any student by ID or Name.
   - **Competency Radar (Spider) Chart** benchmarking student performance against class averages.
   - Automatic identification of subject strengths & areas for growth.
   - Personalized, actionable intervention suggestions.

4. **⚠️ At-Risk Early Warning System**:
   - Automated detection of students with failing scores, low attendance (<75%), or missing coursework.
   - Categorized risk triggers and suggested intervention protocols.

5. **🔮 Machine Learning "What-If" Grade Predictor**:
   - Trained regression model forecasting academic outcomes based on engagement habits.
   - Interactive simulation sliders allowing users to test: *"What happens to my grade if I increase attendance or study hours?"*

6. **📁 Flexible Data Management**:
   - 1-Click built-in sample dataset (120 synthetic student records across grades 10–12).
   - Drag-and-drop support for custom CSV and Excel (`.xlsx`) grade sheets.
   - Export analyzed metrics to CSV.

---

## 🚀 Quick Start Guide

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Installation
Navigate to the project directory and install the required dependencies:
```powershell
pip install -r requirements.txt
```

### 3. Run the Application
Launch the Streamlit app:
```powershell
streamlit run app.py
```
or via Python module:
```powershell
python -m streamlit run app.py
```

The application will automatically open in your default browser at `http://localhost:8501`.

---

## 📂 Project Structure

```
student-performance-analyzer/
├── app.py                      # Main Streamlit dashboard application
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation & User Guide
├── data/
│   └── sample_students.csv     # Pre-generated realistic student dataset
├── src/
│   ├── __init__.py
│   ├── data_loader.py          # Data ingestion, cleaning & risk detection
│   ├── analytics.py            # KPI calculations, student profiles & recommendations
│   ├── visualizations.py       # Interactive Plotly chart generators
│   └── ml_model.py             # Machine learning predictor & simulation engine
└── tests/
    └── test_analytics.py       # Automated unit tests
```

---

## 🧪 Running Tests

To run the automated unit test suite:
```powershell
python -m unittest tests/test_analytics.py
```

---

## 🔐 Accounts and security

- Accounts live in a local SQLite database, `data/edumetrics.db`, which is created on first run and never committed.
- Passwords are stored as PBKDF2-HMAC-SHA256 hashes (600,000 iterations, random salt per user). Older SHA-256 hashes are upgraded at the next sign-in.
- Password reset codes come from Python's `secrets` module and expire after 15 minutes.
- **The first run creates demo accounts with public default passwords.** Change them with `python reset_password.py <username> <new password>` before you host the app anywhere.
