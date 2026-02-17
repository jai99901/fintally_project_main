# config.py - COMPLETE VERSION WITH ENHANCED TRANSACTION COLORS
class Config:
    # App settings
    APP_NAME = "FinTally"
    APP_VERSION = "1.0.0"
    
    # Database settings (MySQL)
    DB_HOST = "localhost"
    DB_USER = "root"
    DB_PASSWORD = "root123"  # Your MySQL password
    DB_NAME = "fintally"
    DB_PORT = 3306
    
    # UI settings - RESPONSIVE
    UI = {
        'window_width': 1600,
        'window_height': 900,
        'sidebar_width': 320,
        'table_row_height': 40,
        'table_font_size': 12,
        
        # Responsive Font Sizes (scales with screen)
        'font_sizes': {
            'h1': 28,               # Headers
            'h2': 22,               # Subheaders
            'h3': 18,               # Section titles
            'body': 12,             # Normal text
            'small': 10,            # Small text
            'button': 12,           # Button text
            'input': 12,            # Input field text
            'tooltip': 10,          # Tooltip text
        },
        
        # Responsive Spacing (padding/margin)
        'spacing': {
            'xs': 4,                # Extra small
            's': 8,                 # Small
            'm': 16,                # Medium
            'l': 24,                # Large
            'xl': 32,               # Extra large
            'xxl': 48,              # 2x Extra large
        },
        
        # Element Dimensions
        'button_height': 40,
        'input_height': 36,
        'card_padding': 16,
        'border_radius': 8,
        'border_width': 1,
        
        # Performance Settings
        'animation_duration': 200,  # ms
        'scroll_speed': 3,          # Pixels per scroll wheel unit
        'cache_views': True,        # Cache rendered views for faster switching
    }
    
    # Color scheme for premium dark fintech style
    COLORS = {
        # Core surfaces
        'background': '#0f172a',      # Dark navy background
        'dark': '#020617',            # Sidebar / deepest surface
        'card': '#1e293b',            # Card / content panels
        'border': '#111827',          # Subtle separators

        # Typography
        'text': '#e2e8f0',            # Soft white
        'text_secondary': '#9ca3af',  # Muted grey

        # Accent palette
        'primary': '#2563eb',         # Soft blue (active / buttons)
        'primary_dark': '#1d4ed8',    # Deeper blue for pressed / hover
        'success': '#22c55e',         # Elegant income green
        'danger': '#b91c1c',          # Muted delete red
        'warning': '#facc15',         # Soft amber
        'info': '#38bdf8',            # Cyan/blue info
        'input_bg': '#020617',        # Inputs slightly darker than cards
        
        # ========== ENHANCED TRANSACTION COLORS ==========
        'transaction': {
            # Income/Expense Type Colors
            'income_bg': '#022c22',        # Deep green background
            'income_fg': '#22c55e',        # Elegant green text
            'income_accent': '#22c55e',    # Matching accent
            'income_light': '#14532d',     # Lighter green for hover
            'income_icon': '💰',          # Income icon
            
            'expense_bg': '#3f1d2b',       # Dark wine red background
            'expense_fg': '#ef4444',       # Soft red text
            'expense_accent': '#ef4444',   # Matching accent
            'expense_light': '#7f1d1d',    # Lighter red for hover
            'expense_icon': '💸',         # Expense icon
            
            # Transaction Status Colors
            'pending': '#FFB300',          # Amber
            'completed': '#34C759',        # Green
            'cancelled': '#FF3B30',        # Red
            'recurring': '#AF52DE',        # Purple
            
            # Row Background Colors (alternating subtle dark shades)
            'row_even': '#020617',         # Deep navy for even rows
            'row_odd': '#0b1120',          # Slightly lighter for odd rows
            'row_hover': '#111827',        # Hover state
            'row_selected': '#1e40af',     # Selected row highlight
            
            # Amount Colors
            'positive_amount': '#22c55e',  # Income green
            'negative_amount': '#ef4444',  # Expense red
            
            # Category Tag Colors
            'category_tags': {
                'Salary': '#2196F3',       # Blue
                'Rent': '#FF9800',         # Orange
                'Food': '#4CAF50',         # Green
                'Transport': '#9C27B0',    # Purple
                'Entertainment': '#E91E63', # Pink
                'Healthcare': '#00BCD4',   # Cyan
                'Education': '#009688',    # Teal
                'Shopping': '#FF5722',     # Deep Orange
                'Bills': '#795548',        # Brown
                'Investment': '#3F51B5',   # Indigo
                'Bonus': '#FFC107',        # Amber
                'Freelance': '#00ACC1',    # Light Blue
                'Business': '#7E57C2',     # Deep Purple
                'Interest': '#26A69A',     # Teal Green
                'Other': '#78909C',        # Blue Grey
            },
            
            # Priority Colors
            'high_priority': '#FF3B30',    # Red
            'medium_priority': '#FF9500',  # Orange
            'low_priority': '#34C759',     # Green
            
            # Payment Method Colors
            'cash': '#4CAF50',             # Green
            'card': '#2196F3',             # Blue
            'digital': '#9C27B0',          # Purple
            'bank_transfer': '#FF9800',    # Orange
            
            # Date Colors
            'today': '#FF3B30',            # Red for today's transactions
            'yesterday': '#FF9500',        # Orange for yesterday
            'this_week': '#FFC107',        # Yellow for this week
            'older': '#A0A0C0',            # Grey for older
        }
    }
    
    # Default Categories for UI (not stored in database)
    DEFAULT_EXPENSE_CATEGORIES = [
        {'id': 1, 'name': 'Food', 'icon': '🍔', 'type': 'expense', 'color': '#4CAF50'},
        {'id': 2, 'name': 'Rent', 'icon': '🏠', 'type': 'expense', 'color': '#FF9800'},
        {'id': 3, 'name': 'Transport', 'icon': '🚗', 'type': 'expense', 'color': '#9C27B0'},
        {'id': 4, 'name': 'Shopping', 'icon': '🛍️', 'type': 'expense', 'color': '#FF5722'},
        {'id': 5, 'name': 'Bills', 'icon': '🧾', 'type': 'expense', 'color': '#795548'},
        {'id': 6, 'name': 'Medical', 'icon': '🏥', 'type': 'expense', 'color': '#00BCD4'},
        {'id': 7, 'name': 'Entertainment', 'icon': '🎬', 'type': 'expense', 'color': '#E91E63'},
        {'id': 8, 'name': 'Travel', 'icon': '✈️', 'type': 'expense', 'color': '#009688'},
        {'id': 9, 'name': 'Other', 'icon': '📊', 'type': 'expense', 'color': '#78909C'}
    ]
    
    DEFAULT_INCOME_SOURCES = [
        {'id': 101, 'name': 'Salary', 'icon': '💰', 'type': 'income', 'color': '#2196F3'},
        {'id': 102, 'name': 'Freelance', 'icon': '💼', 'type': 'income', 'color': '#00ACC1'},
        {'id': 103, 'name': 'Business', 'icon': '🏢', 'type': 'income', 'color': '#7E57C2'},
        {'id': 104, 'name': 'Investment Return', 'icon': '📈', 'type': 'income', 'color': '#3F51B5'},
        {'id': 105, 'name': 'Bonus', 'icon': '🎁', 'type': 'income', 'color': '#FFC107'},
        {'id': 106, 'name': 'Interest', 'icon': '🏦', 'type': 'income', 'color': '#26A69A'},
        {'id': 107, 'name': 'Other', 'icon': '📊', 'type': 'income', 'color': '#78909C'}
    ]
    
    # Date Format
    DATE_FORMAT = '%Y-%m-%d'
    DISPLAY_DATE_FORMAT = '%d/%m/%Y'
    
    # App Settings
    APP_SETTINGS = {
        'currency': '₹',
        'currency_code': 'INR',
        'default_theme': 'dark',
        'language': 'en',
        'enable_transaction_colors': True,
        'show_category_colors': True,
        'highlight_recent_transactions': True,
        'transaction_date_format': 'relative'  # relative, absolute, or both
    }
    
    # Transaction Table Settings
    TRANSACTION_TABLE = {
        'show_type_icons': True,
        'show_category_colors': True,
        'alternate_row_colors': True,
        'hover_effect': True,
        'compact_mode': False,
        'show_quick_actions': True,
        'default_sort_column': 'date',
        'default_sort_order': 'desc'
    }