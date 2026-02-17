"""
Utility functions for FinTally
"""
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from datetime import datetime, timedelta
from config import CHART_COLORS, CURRENCY_SYMBOL, DATE_FORMAT, DEFAULT_MONTH_FORMAT

def format_currency(amount):
    """Format amount as currency"""
    return f"{CURRENCY_SYMBOL}{abs(amount):,.2f}"

def format_percentage(value):
    """Format value as percentage"""
    return f"{value:.1f}%"

def parse_date(date_str):
    """Parse date string to datetime object"""
    try:
        return datetime.strptime(date_str, DATE_FORMAT)
    except ValueError:
        return datetime.now()

def format_date(date_obj):
    """Format datetime object to string"""
    return date_obj.strftime(DATE_FORMAT)

def get_current_month_year():
    """Get current month and year"""
    now = datetime.now()
    return now.strftime("%Y-%m"), now.strftime(DEFAULT_MONTH_FORMAT)

def get_months_list(count=6):
    """Get list of recent months"""
    months = []
    current = datetime.now()
    
    for i in range(count):
        month_date = current - timedelta(days=30*i)
        months.append({
            'value': month_date.strftime("%Y-%m"),
            'display': month_date.strftime(DEFAULT_MONTH_FORMAT)
        })
    
    return months

def create_pie_chart(data, colors=None, title="", theme_colors=None):
    """Create a pie chart"""
    if not data:
        return None
    
    fig = Figure(figsize=(5, 4), dpi=80)
    ax = fig.add_subplot(111)
    
    labels = list(data.keys())
    values = list(data.values())
    
    if not colors:
        colors = CHART_COLORS[:len(labels)]
    
    wedges, texts, autotexts = ax.pie(
        values, 
        labels=labels, 
        colors=colors,
        autopct='%1.1f%%',
        startangle=90,
        textprops={'fontsize': 9}
    )
    
    ax.axis('equal')  # Equal aspect ratio
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold')
    
    # Apply theme if provided
    if theme_colors:
        apply_chart_theme(fig, ax, theme_colors)
    
    return fig

def create_bar_chart(labels, values, title="", color=None, theme_colors=None):
    """Create a bar chart"""
    fig = Figure(figsize=(6, 4), dpi=80)
    ax = fig.add_subplot(111)
    
    bars = ax.bar(labels, values, color=color or CHART_COLORS[0])
    
    # Add value labels on bars
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
               f'{CURRENCY_SYMBOL}{height:,.0f}', 
               ha='center', va='bottom', fontsize=9)
    
    ax.set_ylabel(f'Amount ({CURRENCY_SYMBOL})', fontsize=10)
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold')
    
    # Rotate x-axis labels if needed
    if len(labels) > 5:
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
    
    # Apply theme if provided
    if theme_colors:
        apply_chart_theme(fig, ax, theme_colors)
    
    return fig

def create_line_chart(x_labels, y_values, title="", color=None, theme_colors=None):
    """Create a line chart"""
    fig = Figure(figsize=(6, 4), dpi=80)
    ax = fig.add_subplot(111)
    
    ax.plot(x_labels, y_values, marker='o', color=color or CHART_COLORS[0], linewidth=2)
    ax.fill_between(x_labels, y_values, alpha=0.3, color=color or CHART_COLORS[0])
    
    ax.set_ylabel(f'Amount ({CURRENCY_SYMBOL})', fontsize=10)
    
    if title:
        ax.set_title(title, fontsize=12, fontweight='bold')
    
    # Apply theme if provided
    if theme_colors:
        apply_chart_theme(fig, ax, theme_colors)
    
    return fig

def apply_chart_theme(fig, ax, theme_colors):
    """Apply theme colors to matplotlib chart"""
    if not theme_colors:
        return
    
    fig.patch.set_facecolor(theme_colors['card_bg'])
    ax.set_facecolor(theme_colors['card_bg'])
    
    # Set title color
    if ax.get_title():
        ax.title.set_color(theme_colors['fg'])
    
    # Set axis label colors
    ax.xaxis.label.set_color(theme_colors['fg'])
    ax.yaxis.label.set_color(theme_colors['fg'])
    
    # Set tick colors
    ax.tick_params(axis='x', colors=theme_colors['fg'])
    ax.tick_params(axis='y', colors=theme_colors['fg'])
    
    # Set spine colors
    for spine in ax.spines.values():
        spine.set_color(theme_colors['secondary'])
    
    return fig, ax

def embed_chart_in_tk(parent, fig):
    """Embed matplotlib figure in Tkinter frame"""
    for widget in parent.winfo_children():
        widget.destroy()
    
    canvas = FigureCanvasTkAgg(fig, parent)
    canvas.draw()
    canvas.get_tk_widget().pack(fill='both', expand=True)
    
    return canvas

def calculate_savings_rate(income, expenses):
    """Calculate savings rate"""
    if income <= 0:
        return 0.0
    return ((income - expenses) / income) * 100

def validate_amount(amount_str):
    """Validate amount string"""
    try:
        amount = float(amount_str)
        if amount < 0:
            return False, "Amount cannot be negative"
        return True, amount
    except ValueError:
        return False, "Please enter a valid number"

def get_color_for_category(category, categories_dict):
    """Get color for a category"""
    return categories_dict.get(category, CHART_COLORS[-1])

def truncate_text(text, max_length=30):
    """Truncate text to maximum length"""
    if len(text) > max_length:
        return text[:max_length-3] + "..."
    return text