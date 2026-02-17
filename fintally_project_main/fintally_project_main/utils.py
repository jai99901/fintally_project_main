# utils.py
from datetime import datetime, timedelta
import calendar
from decimal import Decimal
from config import Config
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import os
import json
import webbrowser

class DateUtils:
    @staticmethod
    def get_current_month_range():
        """Get start and end date of current month"""
        today = datetime.now()
        start_date = today.replace(day=1)
        
        # Get last day of month
        last_day = calendar.monthrange(today.year, today.month)[1]
        end_date = today.replace(day=last_day)
        
        return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')
    @staticmethod
    def get_previous_month_range():
        """Return start and end date of previous month"""
        today = datetime.now()

        first_day_current_month = today.replace(day=1)
        last_day_prev_month = first_day_current_month - timedelta(days=1)
        first_day_prev_month = last_day_prev_month.replace(day=1)
        return (
        first_day_prev_month.strftime('%Y-%m-%d'),
        last_day_prev_month.strftime('%Y-%m-%d')
    )

    
    @staticmethod
    def get_last_month_range():
        """Get start and end date of last month"""
        today = datetime.now()
        first_day_this_month = today.replace(day=1)
        last_day_last_month = first_day_this_month - timedelta(days=1)
        first_day_last_month = last_day_last_month.replace(day=1)
        
        return first_day_last_month.strftime('%Y-%m-%d'), last_day_last_month.strftime('%Y-%m-%d')
    
    @staticmethod
    def get_month_range(year, month):
        """Get start and end date for any given year and month"""
        first_day = datetime(year, month, 1)
        last_day = datetime(year, month, calendar.monthrange(year, month)[1])
        
        return first_day.strftime('%Y-%m-%d'), last_day.strftime('%Y-%m-%d')
    
    @staticmethod
    def format_date(date_str, format='%d %b %Y'):
        """Format date string"""
        try:
            date_obj = datetime.strptime(str(date_str), '%Y-%m-%d')
            return date_obj.strftime(format)
        except:
            return str(date_str)
    
    @staticmethod
    def format_currency(amount):
        """Format amount as currency"""
        try:
            amount = Decimal(str(amount))
            return f"₹{amount:,.2f}" if amount >= 0 else f"-₹{abs(amount):,.2f}"
        except:
            return f"₹0.00"

class UIUtils:
    @staticmethod
    def create_rounded_button(parent, text, command, **kwargs):
        """Create a modern rounded button"""
        bg = kwargs.get('bg', Config.COLORS['primary'])
        fg = kwargs.get('fg', 'white')
        font = kwargs.get('font', Config.FONTS['body'])
        padding = kwargs.get('padding', Config.UI['button_padding'])
        
        style_name = f"Rounded.TButton.{text.replace(' ', '_')}"
        
        style = ttk.Style()
        style.configure(style_name,
                       background=bg,
                       foreground=fg,
                       font=font,
                       borderwidth=0,
                       focuscolor="none")
        style.map(style_name,
                 background=[('active', Config.COLORS['primary_dark']),
                            ('disabled', Config.COLORS['secondary'])])
        
        btn = ttk.Button(parent, text=text, command=command, style=style_name)
        return btn
    
    @staticmethod
    def create_card_frame(parent, **kwargs):
        """Create a card-style frame"""
        card = tk.Frame(parent,
                       bg=Config.COLORS['card'],
                       highlightbackground=Config.COLORS['border'],
                       highlightthickness=1,
                       relief='flat',
                       padx=15, pady=15)
        
        if 'bd' in kwargs:
            card.configure(bd=kwargs['bd'])
        
        return card
    
    @staticmethod
    def create_metric_card(parent, title, value, change=None, icon="📊", color=None):
        """Create a metric card for dashboard"""
        color = color or Config.COLORS['primary']
        
        card = UIUtils.create_card_frame(parent)
        
        # Icon
        icon_label = tk.Label(card, text=icon, font=('Segoe UI', 24),
                             bg=Config.COLORS['card'], fg=color)
        icon_label.pack(anchor='w')
        
        # Title
        title_label = tk.Label(card, text=title, font=Config.FONTS['small'],
                              bg=Config.COLORS['card'], fg=Config.COLORS['secondary'])
        title_label.pack(anchor='w', pady=(10, 0))
        
        # Value
        value_label = tk.Label(card, text=value, font=('Segoe UI', 20, 'bold'),
                              bg=Config.COLORS['card'], fg=Config.COLORS['text'])
        value_label.pack(anchor='w', pady=(5, 0))
        
        # Change (optional)
        if change is not None:
            change_color = Config.COLORS['success'] if change >= 0 else Config.COLORS['danger']
            change_text = f"▲ {abs(change):.1f}%" if change >= 0 else f"▼ {abs(change):.1f}%"
            
            change_label = tk.Label(card, text=change_text, font=Config.FONTS['small'],
                                   bg=Config.COLORS['card'], fg=change_color)
            change_label.pack(anchor='w', pady=(5, 0))
        
        return card
    
    @staticmethod
    def create_progress_bar(parent, percentage, height=8, color=None):
        """Create a custom progress bar"""
        color = color or Config.COLORS['primary']
        
        frame = tk.Frame(parent, bg=Config.COLORS['background'])
        
        # Background
        bg = tk.Frame(frame, height=height, bg=Config.COLORS['border'])
        bg.pack(fill='x')
        
        # Progress
        progress_width = min(max(percentage, 0), 100)
        progress = tk.Frame(frame, height=height, bg=color)
        progress.place(in_=bg, relx=0, rely=0, relwidth=progress_width/100)
        
        return frame
    
    @staticmethod
    def center_window(window):
        """Center window on screen"""
        window.update_idletasks()
        width = window.winfo_width()
        height = window.winfo_height()
        x = (window.winfo_screenwidth() // 2) - (width // 2)
        y = (window.winfo_screenheight() // 2) - (height // 2)
        window.geometry(f'{width}x{height}+{x}+{y}')
    
    @staticmethod
    def create_modern_entry(parent, placeholder="", **kwargs):
        """Create a modern entry with placeholder"""
        frame = tk.Frame(parent, bg=Config.COLORS['card'])
        
        entry = tk.Entry(frame, **kwargs)
        entry.pack(fill='x', ipady=8)
        
        # Add bottom border
        border = tk.Frame(frame, height=2, bg=Config.COLORS['border'])
        border.pack(fill='x', pady=(2, 0))
        
        # Placeholder functionality
        if placeholder:
            entry.insert(0, placeholder)
            entry.config(fg=Config.COLORS.get('text_secondary', Config.COLORS.get('secondary', '#A0A0C0')))
            
            def on_focus_in(event):
                if entry.get() == placeholder:
                    entry.delete(0, tk.END)
                    entry.config(fg=Config.COLORS['text'])
            
            def on_focus_out(event):
                if not entry.get():
                    entry.insert(0, placeholder)
                    entry.config(fg=Config.COLORS.get('text_secondary', Config.COLORS.get('secondary', '#A0A0C0')))
            
            entry.bind('<FocusIn>', on_focus_in)
            entry.bind('<FocusOut>', on_focus_out)
        
        return frame

def load_debtors(path=None):
    """Load debtors list from JSON file. Returns list of dicts: {name, phone, amount}."""
    path = path or os.path.join(os.getcwd(), 'debtors.json')
    try:
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, list):
                    return data
    except Exception:
        pass
    return []

def save_debtors(debtors, path=None):
    path = path or os.path.join(os.getcwd(), 'debtors.json')
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(debtors, f, indent=2, ensure_ascii=False)
        return True
    except Exception:
        return False

def open_whatsapp(phone, message):
    """Open WhatsApp Web with prefilled message. Phone optional (international format).
    If phone is empty, open general wa.me with text.
    """
    try:
        text = webbrowser.quote(message)
    except Exception:
        # fallback simple replace
        from urllib.parse import quote_plus
        text = quote_plus(message)

    if phone:
        # remove non-digits
        digits = ''.join(ch for ch in str(phone) if ch.isdigit())
        url = f"https://wa.me/{digits}?text={text}"
    else:
        url = f"https://wa.me/?text={text}"

    try:
        webbrowser.open(url)
        return True
    except Exception:
        return False

class Validation:
    @staticmethod
    def validate_amount(amount_str):
        """Validate amount input"""
        try:
            amount = Decimal(amount_str)
            return amount > 0
        except:
            return False
    
    @staticmethod
    def validate_date(date_str):
        """Validate date input (YYYY-MM-DD)"""
        try:
            datetime.strptime(date_str, '%Y-%m-%d')
            return True
        except:
            return False


class ResponsiveUI:
    """Responsive design utilities for 1920x1080+ screens"""
    
    @staticmethod
    def get_scale_factor(screen_width=1920, screen_height=1080):
        """Calculate scaling factor based on actual screen size"""
        # Base resolution: 1920x1080
        base_width = 1920
        base_height = 1080
        
        width_scale = screen_width / base_width
        height_scale = screen_height / base_height
        
        # Use average of both scales
        return min(width_scale, height_scale)
    
    @staticmethod
    def scale_value(value, scale_factor=1.0):
        """Scale a value by the scale factor"""
        return int(value * scale_factor)
    
    @staticmethod
    def scale_coordinate(root, value):
        """Auto-scale dimension based on root window"""
        screen_width = root.winfo_screenwidth()
        scale = ResponsiveUI.get_scale_factor(screen_width)
        return ResponsiveUI.scale_value(value, scale)
    
    @staticmethod
    def get_responsive_font_size(base_size, root=None):
        """Get responsive font size"""
        if root:
            screen_width = root.winfo_screenwidth()
            scale = ResponsiveUI.get_scale_factor(screen_width)
            return max(8, int(base_size * scale))
        return base_size
    
    @staticmethod
    def create_responsive_frame(parent, bg=None, padx=None, pady=None):
        """Create a frame with responsive spacing"""
        bg = bg or Config.COLORS['background']
        padx = padx or Config.UI['spacing']['m']
        pady = pady or Config.UI['spacing']['m']
        
        frame = tk.Frame(parent, bg=bg)
        frame.pack(fill='both', expand=True, padx=padx, pady=pady)
        return frame
    
    @staticmethod
    def create_responsive_grid(parent, columns=2, gap=16):
        """Create a responsive grid layout"""
        grid_frame = tk.Frame(parent, bg=Config.COLORS['background'])
        grid_frame.pack(fill='both', expand=True)
        
        # Configure columns to distribute evenly
        for i in range(columns):
            grid_frame.columnconfigure(i, weight=1, minsize=200)
        
        grid_frame.gap = gap
        return grid_frame
    
    @staticmethod
    def add_widget_to_responsive_grid(grid_frame, widget, row, column, sticky='nsew'):
        """Add widget to responsive grid with proper spacing"""
        gap = getattr(grid_frame, 'gap', 16)
        widget.grid(row=row, column=column, sticky=sticky, padx=gap/2, pady=gap/2)
    
    @staticmethod
    def create_responsive_columns(parent, num_columns=2, gap=16):
        """Create responsive columns that adapt to screen width"""
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        container.pack(fill='both', expand=True, padx=gap, pady=gap)
        
        columns = []
        for i in range(num_columns):
            col = tk.Frame(container, bg=Config.COLORS['background'])
            col.pack(side='left', fill='both', expand=True, padx=gap/2)
            columns.append(col)
        
        return columns
    
    @staticmethod
    def enable_smooth_scrolling(canvas, container, scroll_speed=3):
        """Enable smooth scrolling with mouse wheel"""
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120) * scroll_speed), "units")
        
        canvas.bind("<MouseWheel>", on_mousewheel)
        container.bind("<MouseWheel>", on_mousewheel)
    
    @staticmethod
    def create_animated_frame(parent, show_delay=0):
        """Create a frame that animates in"""
        frame = tk.Frame(parent, bg=Config.COLORS['background'])
        
        if show_delay > 0:
            frame.pack(fill='both', expand=True)
            parent.after(show_delay, lambda: frame.pack(fill='both', expand=True))
        
        return frame
    
    @staticmethod
    def get_responsive_padding(size='m'):
        """Get responsive padding value"""
        spacing = Config.UI.get('spacing', {})
        return spacing.get(size, 16)
    
    @staticmethod
    def get_responsive_font(base_size=12, weight='normal'):
        """Get responsive font tuple (family, size, weight)"""
        font_size = Config.UI['font_sizes'].get('body', base_size)
        return ('Segoe UI', font_size, weight)
    
    @staticmethod
    def apply_hover_effect(widget, default_color, hover_color):
        """Apply hover effect to a widget"""
        def on_enter(event):
            widget.config(bg=hover_color)
        
        def on_leave(event):
            widget.config(bg=default_color)
        
        widget.bind("<Enter>", on_enter)
        widget.bind("<Leave>", on_leave)
    
    @staticmethod
    def create_responsive_button(parent, text='', command=None, width=None):
        """Create a responsive button that scales with screen"""
        btn_height = Config.UI.get('button_height', 40)
        btn_font = ResponsiveUI.get_responsive_font(Config.UI['font_sizes']['button'])
        
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=Config.COLORS['primary'],
            fg=Config.COLORS['text'],
            font=btn_font,
            height=2,
            relief='flat',
            cursor='hand2',
            activebackground=Config.COLORS['primary_dark'],
            activeforeground=Config.COLORS['text']
        )
        
        if width:
            btn.config(width=width)
        
        return btn
    
    @staticmethod
    def create_responsive_label(parent, text='', size='body', weight='normal', color=None):
        """Create a responsive label that scales with screen"""
        font_key = size
        font_size = Config.UI['font_sizes'].get(font_key, 12)
        color = color or Config.COLORS['text']
        
        label = tk.Label(
            parent,
            text=text,
            font=('Segoe UI', font_size, weight),
            bg=Config.COLORS['background'],
            fg=color,
            wraplength=None
        )
        
        return label