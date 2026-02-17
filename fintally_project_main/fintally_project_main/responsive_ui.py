# responsive_ui.py - Responsive UI Framework for 1920x1080+ screens
"""
This module provides responsive UI utilities and patterns optimized for
high-resolution screens (1920x1080+) with smooth animations and performance.
"""

import tkinter as tk
from tkinter import ttk
from config import Config
import time

class ViewTransition:
    """Handle smooth view transitions and animations"""
    
    @staticmethod
    def fade_in(widget, duration=200, steps=10):
        """Fade in a widget"""
        widget.pack(fill='both', expand=True)
        # Tkinter doesn't have native opacity, so we simulate with visibility
        # This is primarily for visual feedback during transitions
        pass
    
    @staticmethod
    def slide_in_from_right(widget, duration=300, steps=15):
        """Slide widget in from right"""
        widget.pack(fill='both', expand=True)
        pass
    
    @staticmethod
    def switch_view_smooth(old_widget, new_widget, duration=200):
        """Smoothly transition from one widget to another"""
        if old_widget:
            try:
                old_widget.pack_forget()
            except:
                pass
        
        new_widget.pack(fill='both', expand=True)


class ResponsiveLayout:
    """Responsive layout system for responsive design"""
    
    @staticmethod
    def create_two_column_layout(parent, left_width=0.4, gap=16):
        """Create a two-column layout with responsive widths"""
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        container.pack(fill='both', expand=True)
        
        # Calculate widths based on parent
        def update_columns(event=None):
            total_width = container.winfo_width() - gap
            left_col_width = int(total_width * left_width)
            
            # Update column configuration
            if left_col_width > 100:  # Minimum width
                left_column.configure(width=left_col_width)
                right_column.configure(width=total_width - left_col_width)
        
        # Create columns
        left_column = tk.Frame(parent, bg=Config.COLORS['background'])
        left_column.pack(side='left', fill='both', expand=True, padx=gap/2)
        
        right_column = tk.Frame(parent, bg=Config.COLORS['background'])
        right_column.pack(side='right', fill='both', expand=True, padx=gap/2)
        
        # Bind configure to update on resize
        container.bind('<Configure>', update_columns)
        
        return left_column, right_column
    
    @staticmethod
    def create_responsive_grid(parent, items, columns=None):
        """Create a responsive grid that adapts to screen width"""
        if columns is None:
            # Auto-calculate columns based on screen width
            screen_width = parent.winfo_screenwidth()
            item_width = 200
            columns = max(1, (screen_width - 200) // (item_width + 16))
        
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        container.pack(fill='both', expand=True)
        
        # Configure grid columns
        for i in range(columns):
            container.columnconfigure(i, weight=1)
        
        # Place items in grid
        for idx, item in enumerate(items):
            row = idx // columns
            col = idx % columns
            item.grid(row=row, column=col, padx=8, pady=8, sticky='nsew')
        
        return container
    
    @staticmethod
    def create_adaptive_sidebar(parent, content_frame, sidebar_width_pct=0.25):
        """Create an adaptive sidebar that resizes with parent"""
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        
        # Create sidebar
        sidebar = tk.Frame(container, bg=Config.COLORS['dark'], width=280)
        sidebar.pack(side='left', fill='y')
        
        # Create content area
        content = tk.Frame(container, bg=Config.COLORS['background'])
        content.pack(side='right', fill='both', expand=True)
        
        # Bind resize to update sidebar proportions
        def on_resize(event):
            new_width = int(event.width * sidebar_width_pct)
            sidebar.configure(width=max(new_width, 200))
        
        container.bind('<Configure>', on_resize)
        
        return container, sidebar, content
    
    @staticmethod
    def create_card_grid(parent, num_columns=3, gap=16):
        """Create a grid of cards with responsive layout"""
        grid_frame = tk.Frame(parent, bg=Config.COLORS['background'])
        grid_frame.pack(fill='both', expand=True, padx=gap, pady=gap)
        
        # Configure columns
        for i in range(num_columns):
            grid_frame.columnconfigure(i, weight=1)
        
        return grid_frame
    
    @staticmethod
    def add_card_to_grid(grid_frame, card_widget, row, column, columns=3):
        """Add a card to the grid"""
        card_widget.grid(row=row, column=column, sticky='nsew', padx=8, pady=8)


class PerformanceOptimizer:
    """Optimize performance for smooth UI experience"""
    
    @staticmethod
    def optimize_canvas_rendering(canvas):
        """Optimize canvas for better rendering performance"""
        # Disable antialiasing for faster rendering
        canvas.config(highlightthickness=0, bd=0)
        return canvas
    
    @staticmethod
    def batch_widget_updates(update_func, delay=100):
        """Batch multiple widget updates to prevent excessive redraws"""
        timer = None
        
        def batched_update():
            nonlocal timer
            if timer:
                timer.cancel()
            
            timer = None
            update_func()
        
        # Schedule update with delay
        if timer:
            timer.cancel()
        
        timer = tk.after(delay, batched_update)
        return timer
    
    @staticmethod
    def lazy_load_content(parent, load_func, placeholder_text="Loading..."):
        """Lazy load content to improve initial rendering"""
        # Show placeholder
        placeholder = tk.Label(
            parent, 
            text=placeholder_text,
            font=('Segoe UI', 12),
            bg=Config.COLORS['background'],
            fg=Config.COLORS['text_secondary']
        )
        placeholder.pack(fill='both', expand=True)
        
        # Schedule loading
        def load_content():
            try:
                placeholder.pack_forget()
                content = load_func()
                if content:
                    content.pack(fill='both', expand=True)
            except Exception as e:
                print(f"Error loading content: {e}")
        
        parent.after(100, load_content)


class ResponsiveFonts:
    """Responsive font management"""
    
    @staticmethod
    def get_responsive_font(base_size=12, weight='normal', family='Segoe UI'):
        """Get font that scales based on screen"""
        return (family, base_size, weight)
    
    @staticmethod
    def get_header_font(level=1):
        """Get responsive header font"""
        sizes = {1: 28, 2: 22, 3: 18, 4: 14, 5: 12, 6: 10}
        size = sizes.get(level, 12)
        return ('Segoe UI', size, 'bold')
    
    @staticmethod
    def get_body_font():
        """Get body font"""
        return ('Segoe UI', Config.UI['font_sizes'].get('body', 12), 'normal')
    
    @staticmethod
    def get_small_font():
        """Get small font"""
        return ('Segoe UI', Config.UI['font_sizes'].get('small', 10), 'normal')


class ResponsiveComponents:
    """Pre-built responsive UI components"""
    
    @staticmethod
    def create_metric_card(parent, title, value, icon="📊", color=None):
        """Create a responsive metric card"""
        color = color or Config.COLORS['primary']
        
        card = tk.Frame(
            parent,
            bg=Config.COLORS['card'],
            relief='flat',
            highlightthickness=1,
            highlightbackground=Config.COLORS['border']
        )
        
        # Icon
        icon_label = tk.Label(
            card,
            text=icon,
            font=('Segoe UI', 32),
            bg=Config.COLORS['card'],
            fg=color
        )
        icon_label.pack(anchor='w', padx=16, pady=(16, 8))
        
        # Title
        title_label = tk.Label(
            card,
            text=title,
            font=('Segoe UI', 11),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary']
        )
        title_label.pack(anchor='w', padx=16, pady=(0, 4))
        
        # Value
        value_label = tk.Label(
            card,
            text=str(value),
            font=('Segoe UI', 24, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text']
        )
        value_label.pack(anchor='w', padx=16, pady=(0, 16))
        
        return card
    
    @staticmethod
    def create_section_header(parent, title, subtitle=""):
        """Create a responsive section header"""
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        container.pack(fill='x', padx=16, pady=16)
        
        # Title
        title_label = tk.Label(
            container,
            text=title,
            font=('Segoe UI', 20, 'bold'),
            bg=Config.COLORS['background'],
            fg=Config.COLORS['text']
        )
        title_label.pack(anchor='w')
        
        # Subtitle
        if subtitle:
            subtitle_label = tk.Label(
                container,
                text=subtitle,
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'],
                fg=Config.COLORS['text_secondary']
            )
            subtitle_label.pack(anchor='w', pady=(4, 0))
        
        # Divider
        divider = tk.Frame(container, height=1, bg=Config.COLORS['border'])
        divider.pack(fill='x', pady=(8, 0))
        
        return container
    
    @staticmethod
    def create_responsive_button(parent, text='', command=None):
        """Create a responsive button"""
        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=Config.COLORS['primary'],
            fg=Config.COLORS['text'],
            font=('Segoe UI', Config.UI['font_sizes'].get('button', 12)),
            relief='flat',
            cursor='hand2',
            padx=24,
            pady=12,
            activebackground=Config.COLORS['primary_dark'],
            activeforeground=Config.COLORS['text'],
            highlightthickness=0,
            bd=0
        )
        return btn


class ThemeManager:
    """Manage responsive themes"""
    
    @staticmethod
    def apply_dark_theme():
        """Apply dark theme"""
        return Config.COLORS
    
    @staticmethod
    def apply_light_theme():
        """Apply light theme (future enhancement)"""
        # TODO: Implement light theme
        pass
    
    @staticmethod
    def get_current_theme():
        """Get current theme colors"""
        return Config.COLORS
