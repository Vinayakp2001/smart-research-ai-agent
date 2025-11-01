"""Style loader utility for Streamlit apps."""

import streamlit as st
import os
from pathlib import Path

def load_css(file_path: str) -> str:
    """Load CSS from file and return as string."""
    try:
        css_path = Path(file_path)
        if css_path.exists():
            with open(css_path, 'r', encoding='utf-8') as f:
                return f.read()
        else:
            st.warning(f"CSS file not found: {file_path}")
            return ""
    except Exception as e:
        st.error(f"Error loading CSS: {e}")
        return ""

def inject_css(css_content: str) -> None:
    """Inject CSS into Streamlit app."""
    if css_content:
        st.markdown(f"""
        <style>
        {css_content}
        </style>
        """, unsafe_allow_html=True)

def load_and_inject_css(file_path: str) -> None:
    """Load CSS from file and inject into Streamlit app."""
    css_content = load_css(file_path)
    inject_css(css_content)

def load_all_styles() -> None:
    """Load all CSS files for the application."""
    css_files = [
        'styles/main.css',
        'styles/animations.css', 
        'styles/themes.css',
        'styles/icons.css'
    ]
    
    for css_file in css_files:
        load_and_inject_css(css_file)

def get_css_variables() -> dict:
    """Get CSS variables that can be used in Python."""
    return {
        'primary_gradient': 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
        'secondary_gradient': 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
        'success_color': '#28a745',
        'warning_color': '#ffc107',
        'error_color': '#dc3545',
        'info_color': '#17a2b8',
        'border_radius': '12px',
        'shadow_md': '0 4px 8px rgba(0,0,0,0.15)'
    }

def create_styled_component(content: str, css_class: str = "", style: str = "") -> str:
    """Create a styled HTML component."""
    class_attr = f'class="{css_class}"' if css_class else ""
    style_attr = f'style="{style}"' if style else ""
    
    return f"""
    <div {class_attr} {style_attr}>
        {content}
    </div>
    """