import base64
import io
import os
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from PIL import Image


@st.cache_data(show_spinner=False)
def get_logo_base64(crop_padding: bool = True) -> str:
    """Load assets/logo.png, optionally trim transparent padding, and return base64 string."""
    logo_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "logo.png")
    if not os.path.exists(logo_path):
        return ""
    with Image.open(logo_path) as img:
        if crop_padding and img.mode in ("RGBA", "LA"):
            bbox = img.getbbox()
            if bbox:
                img = img.crop(bbox)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def apply_custom_css():
    """Apply the custom dark futuristic CSS styles to the Streamlit app."""
    css_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets", "style.css")
    if os.path.exists(css_path):
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    else:
        # Fallback inline basic style if file not found
        st.markdown(
            """
            <style>
            .stApp { background-color: #0a0813; color: #f8f7fc; }
            </style>
            """,
            unsafe_allow_html=True
        )

def format_idr(amount, compact=False):
    """
    Format a number as Indonesian Rupiah (IDR).
    compact=True will format as 'Rp 4,10 M' or 'Rp 850,5 Jt'.
    """
    if amount is None or amount == "" or str(amount).lower() == "nan":
        return "Rp 0"
    
    amount = float(amount)
    
    if compact:
        abs_amount = abs(amount)
        sign = "-" if amount < 0 else ""
        if abs_amount >= 1_000_000_000_000:
            return f"{sign}Rp {abs_amount / 1_000_000_000_000:.2f} T".replace(".", ",")
        elif abs_amount >= 1_000_000_000:
            return f"{sign}Rp {abs_amount / 1_000_000_000:.2f} M".replace(".", ",")
        elif abs_amount >= 1_000_000:
            return f"{sign}Rp {abs_amount / 1_000_000:.1f} Jt".replace(".", ",")
        elif abs_amount >= 1_000:
            return f"{sign}Rp {abs_amount / 1_000:.0f} Rb".replace(".", ",")
        else:
            return f"{sign}Rp {abs_amount:.0f}"
    
    # Standard full format: Rp 4.103.100.000
    formatted = f"{abs(amount):,.0f}".replace(",", ".")
    if amount < 0:
        return f"-Rp {formatted}"
    return f"Rp {formatted}"

def render_header(title, subtitle=None, badge=None):
    """Render a futuristic page or section header."""
    badge_html = f'<div class="stryx-badge">{badge}</div>' if badge else ""
    subtitle_html = f'<p style="color: #a7a2bd; font-size: 0.95rem; margin-top: 0.35rem; margin-bottom: 1.25rem;">{subtitle}</p>' if subtitle else ""
    
    st.markdown(
        f"""
        <div style="margin-bottom: 1rem;">
            {badge_html}
            <h1 style="margin: 0.3rem 0 0 0; font-size: 2.1rem; font-weight: 800;">{title}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True
    )

def render_metric_card(label, value, delta=None, delta_type="neutral", sublabel=None):
    """
    Render a custom glassmorphism metric card.
    delta_type: 'positive' (cyan), 'negative' (pink), 'neutral' (violet/gray)
    """
    delta_class = f"stryx-delta-{delta_type}"
    delta_html = f'<div class="stryx-metric-delta {delta_class}">{delta}</div>' if delta else ""
    sublabel_html = f'<div style="font-size: 0.72rem; color: #6e6787; margin-top: 0.35rem;">{sublabel}</div>' if sublabel else ""
    
    card_html = f"""
    <div class="stryx-metric-card">
        <div class="stryx-metric-label">{label}</div>
        <div class="stryx-metric-value">{value}</div>
        {delta_html}
        {sublabel_html}
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)

def render_smart_alert(title, message, alert_type="info"):
    """
    Render a styled smart alert card.
    alert_type: 'info' (violet), 'warning' (amber), 'danger' (pink), 'success' (cyan)
    """
    type_class = f"stryx-alert-{alert_type}"
    icons = {
        "info": "⚡",
        "warning": "⚠️",
        "danger": "🚨",
        "success": "✅"
    }
    icon = icons.get(alert_type, "⚡")
    
    html = f"""
    <div class="stryx-alert-banner {type_class}">
        <div style="display: flex; align-items: flex-start; gap: 10px;">
            <span style="font-size: 1.2rem; line-height: 1;">{icon}</span>
            <div>
                <strong style="color: #ffffff; font-size: 0.92rem; letter-spacing: 0.02em;">{title}</strong>
                <p style="margin: 0.2rem 0 0 0; color: #c4bfd6; font-size: 0.85rem; line-height: 1.45;">{message}</p>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def get_plotly_layout_defaults():
    """
    Standard Plotly layout matching the STRYX dark futuristic aesthetic.
    """
    return dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(18, 14, 36, 0.45)",
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#f8f7fc", size=12),
        margin=dict(l=40, r=30, t=50, b=40),
        xaxis=dict(
            gridcolor="rgba(157, 78, 221, 0.12)",
            zerolinecolor="rgba(157, 78, 221, 0.25)",
            tickfont=dict(color="#a7a2bd", size=11),
            title_font=dict(color="#c77dff", size=12)
        ),
        yaxis=dict(
            gridcolor="rgba(157, 78, 221, 0.12)",
            zerolinecolor="rgba(157, 78, 221, 0.25)",
            tickfont=dict(color="#a7a2bd", size=11),
            title_font=dict(color="#c77dff", size=12)
        ),
        legend=dict(
            bgcolor="rgba(20, 15, 38, 0.8)",
            bordercolor="rgba(157, 78, 221, 0.2)",
            borderwidth=1,
            font=dict(color="#f8f7fc", size=11)
        ),
        hoverlabel=dict(
            bgcolor="#1b1233",
            font_size=12,
            font_family="Plus Jakarta Sans, sans-serif",
            bordercolor="#9d4edd"
        ),
        colorway=[
            "#9d4edd",  # Electric Violet
            "#00f5d4",  # Neon Cyan
            "#f72585",  # Neon Pink
            "#ffb703",  # Amber Glow
            "#4cc9f0",  # Sky Blue
            "#7209b7",  # Deep Purple
            "#3a0ca3",  # Indigo
            "#b5179e"   # Magenta
        ]
    )
