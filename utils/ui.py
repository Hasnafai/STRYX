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
            .stApp { background-color: #F4FAFE; color: #1B312D; }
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
    """Render a clean healthcare page or section header."""
    badge_html = f'<div class="stryx-badge">{badge}</div>' if badge else ""
    subtitle_html = f'<p style="color: #5C7971; font-size: 0.95rem; margin-top: 0.35rem; margin-bottom: 1.25rem;">{subtitle}</p>' if subtitle else ""
    
    st.markdown(
        f"""
        <div style="margin-bottom: 1rem;">
            {badge_html}
            <h1 style="margin: 0.3rem 0 0 0; font-size: 2rem; font-weight: 700; color: #1B312D;">{title}</h1>
            {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True
    )

def render_metric_card(label, value, delta=None, delta_type="neutral", sublabel=None):
    """
    Render a clean white healthcare metric card on Pale Sky background.
    delta_type: 'positive' (seaweed), 'negative' (coral red), 'neutral' (pale sky / teal)
    """
    delta_class = f"stryx-delta-{delta_type}"
    delta_html = f'<div class="stryx-metric-delta {delta_class}">{delta}</div>' if delta else ""
    sublabel_html = f'<div style="font-size: 0.75rem; color: #5C7971; margin-top: 0.35rem;">{sublabel}</div>' if sublabel else ""
    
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
    alert_type: 'info' (pearl aqua/sky), 'warning' (amber), 'danger' (crimson), 'success' (seaweed)
    """
    type_class = f"stryx-alert-{alert_type}"
    icons = {
        "info": "ℹ️",
        "warning": "⚠️",
        "danger": "🚨",
        "success": "✅"
    }
    icon = icons.get(alert_type, "ℹ️")
    
    html = f"""
    <div class="stryx-alert-banner {type_class}">
        <div style="display: flex; align-items: flex-start; gap: 10px;">
            <span style="font-size: 1.2rem; line-height: 1.2;">{icon}</span>
            <div>
                <strong style="color: #1B312D; font-size: 0.94rem; letter-spacing: 0.01em;">{title}</strong>
                <p style="margin: 0.2rem 0 0 0; color: #3A534D; font-size: 0.86rem; line-height: 1.48;">{message}</p>
            </div>
        </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)

def get_plotly_layout_defaults():
    """
    Standard Plotly layout matching the STRYX Teal, Seaweed, and Sky healthcare palette.
    """
    return dict(
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FAFDFE",
        font=dict(family="Inter, sans-serif", color="#1B312D", size=12),
        title_font=dict(family="Poppins, sans-serif", color="#1B312D", size=15),
        margin=dict(l=40, r=30, t=55, b=40),
        xaxis=dict(
            gridcolor="#E2E7E5",
            zerolinecolor="#A7B7B2",
            tickfont=dict(color="#3A534D", size=11),
            title_font=dict(color="#1B312D", size=12)
        ),
        yaxis=dict(
            gridcolor="#E2E7E5",
            zerolinecolor="#A7B7B2",
            tickfont=dict(color="#3A534D", size=11),
            title_font=dict(color="#1B312D", size=12)
        ),
        legend=dict(
            bgcolor="rgba(255, 255, 255, 0.92)",
            bordercolor="#DFF0FB",
            borderwidth=1,
            font=dict(color="#1B312D", size=11)
        ),
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            font_size=12,
            font_family="Inter, sans-serif",
            font_color="#1B312D",
            bordercolor="#58A67F"
        ),
        colorway=[
            "#3A534D",  # Deep Teal 700
            "#58A67F",  # Seaweed 500
            "#45878A",  # Pearl Aqua 700
            "#4E869D",  # Frozen Lake 700
            "#6FD2D9",  # Pearl Aqua 500
            "#7FD1FA",  # Frozen Lake 500
            "#5C7971",  # Deep Teal 500
            "#386D55"   # Seaweed 700
        ]
    )
