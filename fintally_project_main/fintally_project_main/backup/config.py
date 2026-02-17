"""
Configuration settings for FinTally
"""
import os
from pathlib import Path

# Base directory
BASE_DIR = Path(__file__).parent

# Database configuration
DATABASE_PATH = BASE_DIR / "fintally.db"

# Theme configurations
THEME_CONFIG = {
    'light': {
        'bg': '#F5F7FA',
        'fg': '#2D3748',
        'card_bg': '#FFFFFF',
        'accent': '#4F46E5',
        'secondary': '#6B7280',
        'success': '#10B981',
        'warning': '#F59E0B',
        'danger': '#EF4444',
        'sidebar_bg': '#1E293B',
        'sidebar_fg': '#F8FAFC'
    },
    'dark': {
        'bg': '#0F172A',
        'fg': '#E2E8F0',
        'card_bg': '#1E293B',
        'accent': '#818CF8',
        'secondary': '#94A3B8',
        'success': '#34D399',
        'warning': '#FBBF24',
        'danger': '#F87171',
        'sidebar_bg': '#0F172A',
        'sidebar_fg': '#F1F5F9'
    }
}

# Default categories
DEFAULT_CATEGORIES = {
    "Food & Dining": "#FF6B6B",
    "Transportation": "#4ECDC4", 
    "Shopping": "#FFD166",
    "Entertainment": "#06D6A0",
    "Bills & Utilities": "#118AB2",
    "Healthcare": "#EF476F",
    "Education": "#7209B7",
    "Others": "#8A8A8A"
}

# Application settings
APP_NAME = "FinTally v2.0"
APP_VERSION = "2.0.0"
CURRENCY_SYMBOL = "₹"
DEFAULT_MONTH_FORMAT = "%B %Y"
DATE_FORMAT = "%Y-%m-%d"

# Chart colors
CHART_COLORS = [
    '#FF6B6B', '#4ECDC4', '#FFD166', '#06D6A0',
    '#118AB2', '#EF476F', '#7209B7', '#8A8A8A',
    '#FF9A76', '#7BD3EA', '#A367B1', '#5D9C59'
]