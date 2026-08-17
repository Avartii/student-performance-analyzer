"""
Interactive Visualizations Engine using Plotly for Student Performance Analyzer.
Provides modern, visually stunning, resilient, theme-compatible interactive charts.
"""

import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go

# Professional, modern color palette
GRADE_COLORS = {
    'A': '#10B981', # Emerald Green
    'B': '#3B82F6', # Royal Blue
    'C': '#F59E0B', # Amber Yellow
    'D': '#F97316', # Vibrant Orange
    'F': '#EF4444'  # Rose Red
}

THEME_LAYOUT = dict(
    font=dict(family="Inter, Roboto, sans-serif", size=13),
    paper_bgcolor='rgba(0,0,0,0)',
    plot_bgcolor='rgba(0,0,0,0)',
    margin=dict(l=30, r=30, t=50, b=30),
    hoverlabel=dict(bgcolor="#1E293B", font_size=12, font_color="#FFFFFF")
)

def plot_grade_donut(dist_df: pd.DataFrame) -> go.Figure:
    """Create a sleek donut chart for grade distribution."""
    if dist_df.empty:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Grade Data Available</b>")
        return fig
        
    colors = [GRADE_COLORS.get(g, '#6B7280') for g in dist_df['Grade']]
    
    fig = go.Figure(data=[go.Pie(
        labels=dist_df['Grade'],
        values=dist_df['Count'],
        hole=0.55,
        marker=dict(colors=colors, line=dict(color='#FFFFFF', width=2)),
        textinfo='label+percent',
        hoverinfo='label+value+percent',
        hovertemplate='<b>Grade %{label}</b><br>Students: %{value}<br>Share: %{percent}<extra></extra>',
        sort=False
    )])
    
    fig.update_layout(
        **THEME_LAYOUT,
        title=dict(text="<b>Grade Distribution</b>", x=0.5, font=dict(size=16)),
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5)
    )
    return fig

def plot_score_distribution(df: pd.DataFrame) -> go.Figure:
    """Create an interactive score distribution histogram with mean and median indicators."""
    if df.empty or 'average_percentage' not in df.columns:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Score Data Available</b>")
        return fig
        
    avg_score = float(df['average_percentage'].mean())
    median_score = float(df['average_percentage'].median())
    
    fig = px.histogram(
        df,
        x="average_percentage",
        nbins=15,
        color="grade",
        color_discrete_map=GRADE_COLORS,
        category_orders={"grade": ['A', 'B', 'C', 'D', 'F']},
        labels={'average_percentage': 'Average Score (%)', 'count': 'Number of Students'}
    )
    
    fig.add_vline(x=avg_score, line_dash="dash", line_color="#3B82F6", line_width=2,
                  annotation_text=f"Mean: {avg_score:.1f}%", annotation_position="top left")
    fig.add_vline(x=median_score, line_dash="dot", line_color="#10B981", line_width=2,
                  annotation_text=f"Median: {median_score:.1f}%", annotation_position="top right")
    
    fig.update_layout(
        **THEME_LAYOUT,
        title=dict(text="<b>Score Distribution & Benchmark Lines</b>", x=0.5, font=dict(size=16)),
        xaxis_title="Overall Score (%)",
        yaxis_title="Student Count",
        bargap=0.08
    )
    return fig

def plot_subject_boxplots(df: pd.DataFrame, subject_cols: list[str]) -> go.Figure:
    """Generate box plots to showcase spread, median, and difficulty across subjects."""
    if df.empty or not subject_cols:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Subject Data Available</b>")
        return fig
        
    available_subjects = [s for s in subject_cols if s in df.columns]
    if not available_subjects:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Subject Data Available</b>")
        return fig

    melted_df = df.melt(
        id_vars=['student_id', 'name'] if 'name' in df.columns else ['student_id'],
        value_vars=available_subjects,
        var_name='Subject',
        value_name='Score'
    ).dropna(subset=['Score'])
    
    fig = px.box(
        melted_df,
        x='Subject',
        y='Score',
        color='Subject',
        points='all',
        labels={'Score': 'Score (0 - 100)'}
    )
    
    fig.add_hline(y=60, line_dash="dash", line_color="#EF4444", line_width=1.5,
                  annotation_text="Passing Cutoff (60%)", annotation_position="bottom right")
    
    fig.update_layout(
        **THEME_LAYOUT,
        title=dict(text="<b>Subject Performance Spread & Outliers</b>", x=0.5, font=dict(size=16)),
        showlegend=False,
        yaxis=dict(range=[0, 105])
    )
    return fig

def plot_correlation_heatmap(df: pd.DataFrame) -> go.Figure:
    """Generate an annotated correlation heatmap for key behavioral & academic variables."""
    if df.empty:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Data for Correlation</b>")
        return fig
        
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    # Filter out non-analytical columns
    cols_to_corr = [c for c in numeric_cols if c not in ['class_rank', 'total_score', 'is_at_risk', 'passed']]
    
    if len(cols_to_corr) < 2 or len(df) < 2:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>Insufficient Numeric Features for Correlation</b>")
        return fig
        
    corr_matrix = df[cols_to_corr].corr().fillna(0).round(2)
    
    # Friendly labels
    clean_labels = [c.replace('_', ' ').title() for c in cols_to_corr]
    
    fig = px.imshow(
        corr_matrix.values,
        x=clean_labels,
        y=clean_labels,
        text_auto=True,
        aspect="auto",
        color_continuous_scale="Blues",
        labels=dict(color="Correlation")
    )
    
    fig.update_layout(
        **THEME_LAYOUT,
        title=dict(text="<b>Feature Correlation Heatmap</b>", x=0.5, font=dict(size=16)),
        xaxis_tickangle=-45
    )
    return fig

def plot_student_radar(profile: dict) -> go.Figure:
    """Create a high-impact Radar (Spider) chart comparing student vs class average."""
    if not profile or not profile.get('subject_scores'):
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Subject Scores for Radar Profile</b>")
        return fig
        
    subjects = list(profile['subject_scores'].keys())
    if len(subjects) < 2:
        # Fallback if fewer than 2 subjects
        return plot_student_bar_comparison(profile)
        
    student_vals = [profile['subject_scores'][s] for s in subjects]
    class_vals = [profile['class_subject_avg'].get(s, 70.0) for s in subjects]
    
    # Close the radar polygon loop
    radar_subjects = subjects + [subjects[0]]
    radar_student = student_vals + [student_vals[0]]
    radar_class = class_vals + [class_vals[0]]
    
    fig = go.Figure()
    
    # Class average polygon
    fig.add_trace(go.Scatterpolar(
        r=radar_class,
        theta=radar_subjects,
        fill='toself',
        name='Class Average',
        line=dict(color='#94A3B8', dash='dash', width=2),
        fillcolor='rgba(148, 163, 184, 0.25)',
        hoverinfo='theta+r'
    ))
    
    # Student performance polygon
    fig.add_trace(go.Scatterpolar(
        r=radar_student,
        theta=radar_subjects,
        fill='toself',
        name=f"{profile['name']}",
        line=dict(color='#3B82F6', width=3),
        fillcolor='rgba(59, 130, 246, 0.40)',
        hoverinfo='theta+r'
    ))
    
    fig.update_layout(
        **THEME_LAYOUT,
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickfont=dict(size=10)),
            angularaxis=dict(tickfont=dict(size=12, family="Inter, sans-serif"))
        ),
        title=dict(text=f"<b>Competency Radar: {profile['name']} vs Class Benchmark</b>", x=0.5, font=dict(size=15)),
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
    )
    return fig

def plot_student_bar_comparison(profile: dict) -> go.Figure:
    """Bar chart comparing a student's marks with class averages across subjects."""
    if not profile or not profile.get('subject_scores'):
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>No Subject Scores Available</b>")
        return fig
        
    subjects = list(profile['subject_scores'].keys())
    student_scores = [profile['subject_scores'][s] for s in subjects]
    class_averages = [profile['class_subject_avg'].get(s, 70.0) for s in subjects]
    
    fig = go.Figure(data=[
        go.Bar(name='Student Score', x=subjects, y=student_scores, marker_color='#3B82F6', text=student_scores, textposition='auto'),
        go.Bar(name='Class Average', x=subjects, y=class_averages, marker_color='#94A3B8', text=class_averages, textposition='auto')
    ])
    
    fig.update_layout(
        **THEME_LAYOUT,
        barmode='group',
        title=dict(text="<b>Subject-by-Subject Score Comparison</b>", x=0.5, font=dict(size=15)),
        yaxis=dict(range=[0, 105], title="Score (%)"),
        legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
    )
    return fig

def plot_attendance_vs_score(df: pd.DataFrame) -> go.Figure:
    """Scatter plot illustrating relation between Attendance Rate and Academic Average with robust trendline."""
    if df.empty or 'attendance_pct' not in df.columns or 'average_percentage' not in df.columns:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>Attendance Data Not Available</b>")
        return fig
        
    clean_df = df.dropna(subset=['attendance_pct', 'average_percentage']).copy()
    if clean_df.empty:
        fig = go.Figure()
        fig.update_layout(**THEME_LAYOUT, title="<b>Attendance Data Not Available</b>")
        return fig

    # Base scatter plot
    fig = px.scatter(
        clean_df,
        x='attendance_pct',
        y='average_percentage',
        color='grade',
        color_discrete_map=GRADE_COLORS,
        category_orders={"grade": ['A', 'B', 'C', 'D', 'F']},
        hover_data=['student_id', 'name'] if 'name' in clean_df.columns else ['student_id'],
        labels={'attendance_pct': 'Attendance (%)', 'average_percentage': 'Overall Average (%)'}
    )
    
    # Calculate robust OLS trendline manually without hard statsmodels dependency
    if len(clean_df) >= 2:
        try:
            x_vals = clean_df['attendance_pct'].values
            y_vals = clean_df['average_percentage'].values
            slope, intercept = np.polyfit(x_vals, y_vals, 1)
            x_range = np.linspace(x_vals.min(), x_vals.max(), 50)
            y_trend = slope * x_range + intercept
            
            fig.add_trace(go.Scatter(
                x=x_range,
                y=y_trend,
                mode='lines',
                name=f'Trendline (m={slope:+.2f})',
                line=dict(color='#475569', dash='dash', width=2),
                hoverinfo='skip'
            ))
        except Exception:
            pass # Fallback cleanly if collinear or single value
            
    fig.update_layout(
        **THEME_LAYOUT,
        title=dict(text="<b>Attendance Rate vs Overall Performance</b>", x=0.5, font=dict(size=16)),
        xaxis=dict(range=[max(0, clean_df['attendance_pct'].min() - 5), 105]),
        yaxis=dict(range=[max(0, clean_df['average_percentage'].min() - 5), 105])
    )
    return fig
