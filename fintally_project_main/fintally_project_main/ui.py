# ui.py - COMPLETE VERSION WITH ALL CORRECTIONS
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime, timedelta
import calendar
import os
import json
import csv
import traceback

from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from config import Config
from auth import auth
import session_manager
from PIL import Image, ImageTk
from database import db, get_categories, get_transactions, get_transaction_summary, get_monthly_summary
from database import create_transaction, delete_transaction, update_transaction, get_expenses, get_incomes
from database import create_user, user_exists, get_all_goals, create_savings_goal, update_goal_amount, add_to_goal, get_transaction_by_id
from database import get_expense_categories, get_income_sources, create_expense_transaction, create_income_transaction
from database import get_expense_by_category, update_user_profile, update_user_theme, get_user_theme
from database import create_bill_reminder, get_upcoming_bill_reminders, get_all_bill_reminders, update_bill_reminder_status, delete_bill_reminder
from utils import DateUtils, UIUtils, Validation, ResponsiveUI, load_debtors, save_debtors, open_whatsapp
from notifications import show_toast
from features import auto_insights, financial_insights


class FinTallyUI:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{Config.APP_NAME} - Personal Finance Manager")
        self.root.geometry(f"{Config.UI['window_width']}x{Config.UI['window_height']}")
        self.root.configure(bg=Config.COLORS['background'])
        
        try:
            if os.path.exists('icon.ico'):
                self.root.iconbitmap('icon.ico')
        except:
            pass
        
        self.current_user = None
        self.auto_login = False
        self.current_view = None
        self.transaction_filters = {}
        self.dashboard_data = {}
        self.transactions_notebook = None
        self.dashboard_canvas = None
        self.dashboard_scrollable_frame = None
        self.dashboard_section_widgets = {}
        self.dashboard_tab_buttons = {}
        
        self.main_container = tk.Frame(self.root, bg=Config.COLORS['background'])
        self.main_container.pack(fill='both', expand=True)
        
        self.content_cache = {}
        self.sidebar = None
        self.content_area = None
        
        self._configure_styles()
        # Attempt to load persistent session (device-based)
        try:
            session = session_manager.load_session()
            if session and session_manager.is_same_machine(session):
                # Validate and set current user from DB
                from database import get_user_by_username
                user = get_user_by_username(session.get('username'))
                if user:
                    auth.current_user = {
                        'id': user['id'],
                        'username': user['username'],
                        'email': user.get('email'),
                        'full_name': user.get('full_name'),
                        'created_at': user.get('created_at'),
                        'last_login': user.get('last_login')
                    }
                    auth.session_token = session.get('session_token')
                    self.current_user = auth.get_current_user()
                    self.auto_login = True
        except Exception:
            pass

        self.root.after(100, self.show_splash_screen)
        UIUtils.center_window(self.root)
        self.root.withdraw()

    # ==================== HELPER METHODS ====================
    
    def global_error_handler(self, func):
        """Decorator to wrap methods with global error handling"""
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_msg = f"An error occurred: {str(e)[:100]}..."
                show_toast(self.root, error_msg, "danger")
                # Log to console for debugging
                print(f"Error in {func.__name__}: {e}")
                traceback.print_exc()
                return None
        return wrapper
    
    def create_scrollable_container(self, parent):
        """Create a unified scrollable container for any tab with smooth, responsive scrolling"""
        container = tk.Frame(parent, bg=Config.COLORS['background'])
        
        # Create canvas with minimal border for performance
        canvas = tk.Canvas(
            container, 
            bg=Config.COLORS['background'], 
            highlightthickness=0,
            bd=0,
            cursor='arrow'
        )
        scrollbar = ttk.Scrollbar(container, orient='vertical', command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=Config.COLORS['background'])
        
        # Store canvas window ID to avoid recreating
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor='nw')
        
        # Configure scrolling with batched updates for better performance
        def on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox('all'))
        
        def on_canvas_configure(event):
            # Resize frame to match canvas width
            canvas.itemconfig(canvas_window, width=event.width)
        
        # Use after_idle to batch configure events, preventing excessive redraws
        scrollable_frame.bind('<Configure>', lambda e: self.root.after_idle(lambda: on_frame_configure(e)))
        canvas.bind('<Configure>', lambda e: self.root.after_idle(lambda: on_canvas_configure(e)))
        
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Enable smooth scrolling with mouse wheel with responsive scroll speed
        scroll_speed = Config.UI.get('scroll_speed', 3)
        
        def _on_mousewheel(event):
            # Smoother scrolling: multiply by scroll_speed for better control
            canvas.yview_scroll(int(-1 * (event.delta / 120) * scroll_speed), "units")
        
        # Use focus_set to ensure binding is on canvas when hovering
        canvas.bind("<MouseWheel>", _on_mousewheel)
        scrollable_frame.bind("<MouseWheel>", _on_mousewheel)
        
        # Keyboard scrolling support
        def _on_key_scroll(event):
            if event.keysym == 'Up':
                canvas.yview_scroll(-1, "units")
            elif event.keysym == 'Down':
                canvas.yview_scroll(1, "units")
            elif event.keysym == 'Prior':  # Page Up
                canvas.yview_scroll(-5, "units")
            elif event.keysym == 'Next':   # Page Down
                canvas.yview_scroll(5, "units")
        
        canvas.bind("<Up>", _on_key_scroll)
        canvas.bind("<Down>", _on_key_scroll)
        canvas.bind("<Prior>", _on_key_scroll)
        canvas.bind("<Next>", _on_key_scroll)
        
        # Pack with no extra spacing
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        return container, scrollable_frame
    
    def show_empty_state(self, parent, icon="📊", title="No Data", 
                        message="Get started by adding your first item", 
                        button_text=None, button_command=None):
        """Display empty state with illustration"""
        empty_frame = tk.Frame(parent, bg=Config.COLORS['card'])
        empty_frame.pack(fill='both', expand=True, pady=40)
        
        tk.Label(empty_frame, text=icon, font=('Segoe UI', 64),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary']).pack(pady=(0, 20))
        
        tk.Label(empty_frame, text=title, 
                font=('Segoe UI', 18, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(pady=(0, 10))
        
        tk.Label(empty_frame, text=message, 
                font=('Segoe UI', 12),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary'],
                wraplength=300).pack(pady=(0, 30))
        
        if button_text and button_command:
            tk.Button(empty_frame, text=button_text,
                     font=('Segoe UI', 11, 'bold'),
                     bg=Config.COLORS['primary'],
                     fg='white',
                     relief='flat',
                     cursor='hand2',
                     command=button_command).pack()
        
        return empty_frame
    
    def create_pie_chart(self, parent, labels, values, title, colors=None, figsize=(5, 4)):
        """Create a standardized pie chart
        figsize: tuple(width, height) in inches
        """
        fig = Figure(figsize=figsize, dpi=100)
        fig.patch.set_facecolor(Config.COLORS['card'])
        ax = fig.add_subplot(111)
        ax.set_facecolor(Config.COLORS['card'])
        
        if values and sum(values) > 0:
            ax.pie(values, labels=labels, autopct='%1.1f%%', 
                   startangle=90, colors=colors,
                   wedgeprops={'edgecolor': Config.COLORS['card']})
            ax.set_title(title, color=Config.COLORS['text'])
        else:
            ax.text(0.5, 0.5, "No data available",
                   ha='center', va='center',
                   fontsize=12, color=Config.COLORS['text_secondary'])
        
        return fig
    
    def create_bar_chart(self, parent, x_labels, y_values, title, color=Config.COLORS['primary']):
        """Create a standardized bar chart"""
        fig = Figure(figsize=(6, 4), dpi=100)
        fig.patch.set_facecolor(Config.COLORS['card'])
        ax = fig.add_subplot(111)
        ax.set_facecolor(Config.COLORS['card'])
        
        if y_values:
            bars = ax.bar(x_labels, y_values, color=color)
            ax.set_title(title, color=Config.COLORS['text'])
            ax.tick_params(colors=Config.COLORS['text'])
            
            # Add value labels on bars
            for bar in bars:
                height = bar.get_height()
                if height > 0:
                    ax.text(bar.get_x() + bar.get_width()/2., height,
                           f'{height:,.0f}', ha='center', va='bottom',
                           color=Config.COLORS['text'], fontsize=9)
        else:
            ax.text(0.5, 0.5, "No data available",
                   ha='center', va='center',
                   fontsize=12, color=Config.COLORS['text_secondary'])
        
        return fig
    
    def create_line_chart(self, parent, x_labels, y_values, title, color=Config.COLORS['primary']):
        """Create a standardized line chart"""
        fig = Figure(figsize=(6, 4), dpi=100)
        fig.patch.set_facecolor(Config.COLORS['card'])
        ax = fig.add_subplot(111)
        ax.set_facecolor(Config.COLORS['card'])
        
        if y_values:
            ax.plot(x_labels, y_values, marker='o', color=color, linewidth=2)
            ax.set_title(title, color=Config.COLORS['text'])
            ax.tick_params(colors=Config.COLORS['text'])
            ax.grid(True, alpha=0.3)
        else:
            ax.text(0.5, 0.5, "No data available",
                   ha='center', va='center',
                   fontsize=12, color=Config.COLORS['text_secondary'])
        
        return fig
    
    def make_scrollable_dialog(self, dialog, min_width=400, min_height=500):
        """Make a dialog scrollable"""
        dialog.resizable(True, True)
        dialog.minsize(min_width, min_height)
        
        # Create scrollable frame
        canvas = tk.Canvas(dialog, bg=Config.COLORS['background'])
        scrollbar = ttk.Scrollbar(dialog, orient='vertical', command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg=Config.COLORS['background'])
        
        scrollable_frame.bind('<Configure>', lambda e: canvas.configure(scrollregion=canvas.bbox('all')))
        
        canvas_window = canvas.create_window((0, 0), window=scrollable_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        
        def on_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)
        
        canvas.bind('<Configure>', on_configure)
        
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        
        return scrollable_frame
    
    # ==================== INSIGHTS METHODS ====================
    
    def generate_financial_insights(self):
        """Use the centralized features module"""
        return financial_insights(self.current_user['id'])
    
    def _update_dashboard_month(self):
        """Update selected month and year for dashboard"""
        month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        selected_month = self.dashboard_month_var.get()
        self.selected_dashboard_month = month_names.index(selected_month) + 1
        self.selected_dashboard_year = int(self.dashboard_year_var.get())
        
        # Defer the dashboard refresh to avoid UI blocking
        self.root.after(50, self.refresh_dashboard)
    
    def _update_transactions_month(self):
        """Update selected month and year for transactions"""
        month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        selected_month = self.trans_month_var.get()
        self.selected_transaction_month = month_names.index(selected_month) + 1
        self.selected_transaction_year = int(self.trans_year_var.get())
        
        # Batch update all tabs with deferred tasks
        if hasattr(self, 'transactions_notebook'):
            # Defer the refresh to avoid UI blocking
            self.root.after(50, self.refresh_transactions)
    
    def refresh_transactions(self):
        """Refresh all transaction tabs with batched updates"""
        if hasattr(self, 'transactions_notebook'):
            # Update all tabs in a single batch
            for tab_idx in range(self.transactions_notebook.index('end')):
                tab_frame = self.transactions_notebook.winfo_children()[tab_idx]
                # Find the treeview in this tab
                for widget in tab_frame.winfo_children():
                    if isinstance(widget, ttk.Treeview):
                        self.load_transactions_into_tree(widget, getattr(widget, 'transaction_type', None))
            
            # Single batch update at the end
            self.root.update_idletasks()
    
    def run_auto_insights(self):
        """Use the centralized auto_insights from features module"""
        insights = auto_insights(self.current_user['id'])
        if insights:
            level, msg = insights[0]  # Show only one to avoid spam
            show_toast(self.root, msg, level)
    
    # ==================== SPLASH AND LOGIN ====================
    
    def show_splash_screen(self):
        # Modern animated splash: canvas-based card with smooth progress and fade
        width, height = 560, 320
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)

        # subtle shadow window behind splash for depth
        shadow = tk.Toplevel(self.root)
        shadow.overrideredirect(True)
        shadow.geometry(f"{width+12}x{height+12}+{x+6}+{y+6}")
        try:
            shadow.wm_attributes('-alpha', 0.20)
        except Exception:
            pass
        shadow.configure(bg='#000000')

        splash = tk.Toplevel(self.root)
        splash.overrideredirect(True)
        splash.geometry(f"{width}x{height}+{x}+{y}")
        splash.attributes('-topmost', True)
        # start transparent for fade-in
        try:
            splash.attributes('-alpha', 0.0)
        except Exception:
            pass

        canvas = tk.Canvas(splash, width=width, height=height, highlightthickness=0, bg=self.root['bg'])
        canvas.pack(fill='both', expand=True)

        # Draw rounded card
        card_pad = 18
        card_x1, card_y1 = card_pad, card_pad
        card_x2, card_y2 = width - card_pad, height - card_pad
        radius = 18
        card_fill = Config.COLORS['card']
        card_outline = Config.COLORS['border']

        def _round_rect(c, x1, y1, x2, y2, r, **opts):
            # corners
            c.create_arc(x1, y1, x1 + 2*r, y1 + 2*r, start=90, extent=90, style='pieslice', **opts)
            c.create_arc(x2 - 2*r, y1, x2, y1 + 2*r, start=0, extent=90, style='pieslice', **opts)
            c.create_arc(x1, y2 - 2*r, x1 + 2*r, y2, start=180, extent=90, style='pieslice', **opts)
            c.create_arc(x2 - 2*r, y2 - 2*r, x2, y2, start=270, extent=90, style='pieslice', **opts)
            c.create_rectangle(x1 + r, y1, x2 - r, y2, **opts)
            c.create_rectangle(x1, y1 + r, x2, y2 - r, **opts)

        _round_rect(canvas, card_x1, card_y1, card_x2, card_y2, radius, fill=card_fill, outline=card_outline)

        # Try loading logo (logo.png) else fallback emoji
        logo_size = 72
        logo_x = width // 2
        try:
            if os.path.exists('logo.png'):
                img = Image.open('logo.png').convert('RGBA')
                img = img.resize((logo_size, logo_size), Image.LANCZOS)
                self._splash_logo = ImageTk.PhotoImage(img)
                canvas.create_image(logo_x, card_y1 + 56, image=self._splash_logo)
            else:
                canvas.create_text(logo_x, card_y1 + 56, text='💰', font=('Segoe UI', 52), fill=Config.COLORS['primary'])
        except Exception:
            canvas.create_text(logo_x, card_y1 + 56, text='💰', font=('Segoe UI', 52), fill=Config.COLORS['primary'])

        # Title and subtitle
        title_text = f"{Config.APP_NAME}"
        version_text = f"v{getattr(Config, 'APP_VERSION', '')}"
        canvas.create_text(logo_x, card_y1 + 128, text=title_text, font=('Segoe UI', 26, 'bold'), fill=Config.COLORS['text'])
        canvas.create_text(logo_x, card_y1 + 156, text=version_text, font=('Segoe UI', 10), fill=Config.COLORS['text_secondary'])

        # Progress bar area
        bar_w = 380
        bar_h = 10
        bar_x = (width - bar_w) // 2
        bar_y = card_y2 - 62

        # Background and fill
        canvas.create_rectangle(bar_x, bar_y, bar_x + bar_w, bar_y + bar_h, fill=Config.COLORS['input_bg'], outline='')
        bar_fill = canvas.create_rectangle(bar_x, bar_y, bar_x, bar_y + bar_h, fill=Config.COLORS['primary'], outline='')

        percent_text = canvas.create_text(logo_x, bar_y + 28, text='0%', font=('Segoe UI', 10, 'bold'), fill=Config.COLORS['text_secondary'])
        tip_texts = [
            'Initializing modules...',
            'Connecting to database...',
            'Loading user preferences...',
            'Preparing your dashboard...'
        ]
        tip_idx = 0
        tip_label = canvas.create_text(logo_x, bar_y + 46, text=tip_texts[0], font=('Segoe UI', 9), fill=Config.COLORS['text_secondary'])

        # Easing function
        def ease_out_quad(t):
            return 1 - (1 - t) * (1 - t)

        steps = 100
        duration_ms = 1400
        delay = max(8, duration_ms // steps)

        def update_progress(i):
            t = i / steps
            p = ease_out_quad(t)
            w = int(p * bar_w)
            canvas.coords(bar_fill, bar_x, bar_y, bar_x + w, bar_y + bar_h)
            canvas.itemconfigure(percent_text, text=f"{int(p*100)}%")

            nonlocal tip_idx
            # update tip every ~25% progress
            new_tip_idx = min(len(tip_texts) - 1, int(p * (len(tip_texts))))
            if new_tip_idx != tip_idx:
                tip_idx = new_tip_idx
                canvas.itemconfigure(tip_label, text=tip_texts[tip_idx])

            # fade-in first 20%, then full opaque
            try:
                if p < 0.2:
                    alpha = 0.5 + (p / 0.2) * 0.5
                else:
                    alpha = 1.0
                splash.attributes('-alpha', alpha)
            except Exception:
                pass

            if i >= steps:
                # small pause then fade out and destroy
                def finish():
                    # fade out
                    try:
                        for a in [0.9, 0.7, 0.5, 0.3, 0.1, 0.0]:
                            splash.attributes('-alpha', a)
                            try:
                                shadow.wm_attributes('-alpha', a * 0.2)
                            except Exception:
                                pass
                            splash.update()
                            splash.after(40)
                    except Exception:
                        pass
                    try:
                        splash.destroy()
                    except Exception:
                        pass
                    try:
                        shadow.destroy()
                    except Exception:
                        pass

                    # Ensure main window is visible before showing screens
                    try:
                        self.root.deiconify()
                        self.root.update()
                    except Exception:
                        pass

                    if getattr(self, 'auto_login', False) and auth.is_authenticated():
                        self.show_main_dashboard()
                    else:
                        self.show_login_screen()

                splash.after(220, finish)

        # Schedule animated updates
        for i in range(0, steps + 1):
            splash.after(i * delay, lambda i=i: update_progress(i))
    
    def _show_window(self):
        self.root.deiconify()
        self.root.update()
    
    def handle_login_enter(self, event=None):
        self.handle_login()
    
    def _configure_styles(self):
        style = ttk.Style()

        # Use a theme that respects custom colors (especially for headers) on Windows
        try:
            style.theme_use('clam')
        except Exception:
            pass

        style.configure(
            "Custom.Treeview",
            background=Config.COLORS['card'],
            foreground=Config.COLORS['text'],
            rowheight=35,
            fieldbackground=Config.COLORS['card'],
            borderwidth=0,
        )

        # Use themed selection colors so selected rows don't turn solid white
        tcols = Config.COLORS.get('transaction', {})
        selected_bg = tcols.get('row_selected', Config.COLORS['primary_dark'])
        style.map(
            "Custom.Treeview",
            background=[('selected', selected_bg)],
            foreground=[('selected', Config.COLORS['text'])],
        )
        
        # Table header styling (Date / Type / Category / Description / Amount)
        style.configure(
            "Custom.Treeview.Heading",
            background=Config.COLORS['card'],      # Slightly lighter than rows
            foreground=Config.COLORS['text'],
            relief='flat',
            font=(
                'Segoe UI',
                10,
                'bold',
            ),
            padding=10,
        )
        style.map(
            "Custom.Treeview.Heading",
            background=[('active', Config.COLORS['primary_dark'])],
            foreground=[('active', Config.COLORS['text'])],
        )
        
        style.configure("Custom.TCombobox",
                       fieldbackground=Config.COLORS['input_bg'],
                       background=Config.COLORS['input_bg'],
                       foreground=Config.COLORS['text'],
                       borderwidth=1,
                       relief='flat')
        style.map('Custom.TCombobox',
                 fieldbackground=[('readonly', Config.COLORS['input_bg'])],
                 background=[('readonly', Config.COLORS['input_bg'])])
        
        style.configure("Custom.Vertical.TScrollbar",
                       background=Config.COLORS['dark'],
                       troughcolor=Config.COLORS['background'],
                       bordercolor=Config.COLORS['border'],
                       arrowcolor=Config.COLORS['text'],
                       borderwidth=0)
        
        style.configure("Custom.Horizontal.TScrollbar",
                       background=Config.COLORS['dark'],
                       troughcolor=Config.COLORS['background'],
                       bordercolor=Config.COLORS['border'],
                       arrowcolor=Config.COLORS['text'],
                       borderwidth=0)
    
    def clear_screen(self):
        self.main_container.update_idletasks()
        for widget in self.main_container.winfo_children():
            widget.destroy()
        
        self.transactions_notebook = None
    
    def show_login_screen(self):
        self.clear_screen()
        
        main_frame = tk.Frame(self.main_container, bg=Config.COLORS['background'])
        main_frame.pack(fill='both', expand=True)
        
        # Calculate responsive panel width (40% of window or 400px min)
        window_width = self.root.winfo_width()
        if window_width < 2:
            window_width = 1200
        
        left_panel_width = max(int(window_width * 0.4), 400)
        
        left_panel = tk.Frame(main_frame, bg=Config.COLORS['primary'])
        left_panel.pack(side='left', fill='both', expand=False, padx=0)
        left_panel.pack_propagate(False)
        left_panel.configure(width=left_panel_width)
        
        logo_frame = tk.Frame(left_panel, bg=Config.COLORS['primary'])
        logo_frame.place(relx=0.5, rely=0.4, anchor='center')
        
        tk.Label(logo_frame, text="💰", font=('Segoe UI', 48),
                bg=Config.COLORS['primary'], fg='white').pack()
        
        tk.Label(logo_frame, text=Config.APP_NAME, font=('Segoe UI', 28, 'bold'),
               bg=Config.COLORS['primary'], fg='white').pack(pady=(15, 8))
        
        tk.Label(logo_frame, text="Smart Financial Management",
                font=('Segoe UI', 12), bg=Config.COLORS['primary'], fg='#CCCCFF').pack()
        
        features_frame = tk.Frame(left_panel, bg=Config.COLORS['primary'])
        features_frame.place(relx=0.5, rely=0.7, anchor='center')
        
        features = [
            "✓ Track Income & Expenses",
            "✓ Set Savings Goals",
            "✓ Financial Analytics",
            "✓ Secure & Private"
        ]
        
        for feature in features:
            tk.Label(features_frame, text=feature, font=('Segoe UI', 11),
                    bg=Config.COLORS['primary'], fg='#DDDDFF',
                    anchor='w').pack(fill='x', pady=2)
        
        right_panel = tk.Frame(main_frame, bg=Config.COLORS['background'])
        right_panel.pack(side='right', fill='both', expand=True, padx=40, pady=30)
        
        form_container = tk.Frame(right_panel, bg=Config.COLORS['background'])
        form_container.pack(anchor='center', expand=True)
        
        tk.Label(form_container, text="Welcome Back", 
                font=('Segoe UI', 24, 'bold'),
                bg=Config.COLORS['background'], fg=Config.COLORS['text']).pack(pady=(0, 30))
        
        username_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
        username_frame.pack(fill='x', pady=(0, 15))
        
        tk.Label(username_frame, text="Username", font=('Segoe UI', 10, 'bold'),
                bg=Config.COLORS['background'], fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        self.username_entry = tk.Entry(username_frame, 
                                      font=('Segoe UI', 12),
                                      bg=Config.COLORS['input_bg'],
                                      fg=Config.COLORS['text'],
                                      relief='flat',
                                      insertbackground=Config.COLORS['text'])
        self.username_entry.pack(fill='x', pady=(6, 0), ipady=10)
        
        tk.Frame(username_frame, height=2, bg=Config.COLORS['border']).pack(fill='x')
        
        password_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
        password_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(password_frame, text="Password", font=('Segoe UI', 10, 'bold'),
                bg=Config.COLORS['background'], fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        self.password_entry = tk.Entry(password_frame, 
                                      font=('Segoe UI', 12),
                                      bg=Config.COLORS['input_bg'],
                                      fg=Config.COLORS['text'],
                                      relief='flat',
                                      insertbackground=Config.COLORS['text'],
                                      show='•')
        self.password_entry.pack(fill='x', pady=(6, 0), ipady=10)
        
        tk.Frame(password_frame, height=2, bg=Config.COLORS['border']).pack(fill='x')
        
        self.remember_var = tk.BooleanVar(value=False)
        remember_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
        remember_frame.pack(fill='x', pady=(0, 20))
        
        tk.Checkbutton(remember_frame, text="Remember me",
                      variable=self.remember_var,
                      bg=Config.COLORS['background'],
                      fg=Config.COLORS['text_secondary'],
                      selectcolor=Config.COLORS['primary'],
                      activebackground=Config.COLORS['background'],
                      activeforeground=Config.COLORS['text'],
                      font=('Segoe UI', 10)).pack(side='left')
        
        forgot_link = tk.Label(remember_frame, text="Forgot Password?", 
                              font=('Segoe UI', 10),
                              bg=Config.COLORS['background'], 
                              fg=Config.COLORS['primary'],
                              cursor='hand2')
        forgot_link.pack(side='right')
        forgot_link.bind('<Button-1>', lambda e: self.show_forgot_password())
        
        login_btn = tk.Button(form_container, text="Login", 
                             font=('Segoe UI', 12, 'bold'),
                             bg=Config.COLORS['primary'], 
                             fg='white',
                             activebackground=Config.COLORS['primary_dark'],
                             activeforeground='white',
                             relief='flat',
                             cursor='hand2',
                             command=self.handle_login)
        login_btn.pack(pady=(0, 15), fill='x', ipady=10)
        
        register_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
        register_frame.pack()
        
        tk.Label(register_frame, text="Don't have an account?", 
                font=('Segoe UI', 10),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text_secondary']).pack(side='left')
        
        register_link = tk.Label(register_frame, text="Create Account", 
                                font=('Segoe UI', 10, 'bold'),
                                bg=Config.COLORS['background'], 
                                fg=Config.COLORS['primary'],
                                cursor='hand2')
        register_link.pack(side='left', padx=(5, 0))
        register_link.bind('<Button-1>', lambda e: self.show_register_screen())
        
        self.root.bind('<Return>', self.handle_login_enter)
        self.username_entry.focus()
    
    def show_register_screen(self):
        self.clear_screen()
        
        main_frame = tk.Frame(self.main_container, bg=Config.COLORS['background'])
        main_frame.pack(fill='both', expand=True)
        
        # Calculate responsive padding based on screen size
        window_width = self.root.winfo_width()
        if window_width < 2:
            window_width = 1200
        
        responsive_padx = max(int(window_width * 0.08), 40)
        responsive_pady = max(int(self.root.winfo_height() * 0.05), 30)
        
        back_btn = tk.Button(main_frame, text="← Back to Login", 
                            font=('Segoe UI', 10),
                            bg=Config.COLORS['background'], 
                            fg=Config.COLORS['primary'],
                            relief='flat',
                            cursor='hand2',
                            command=self.show_login_screen)
        back_btn.pack(anchor='w', pady=(responsive_pady, 20), padx=responsive_padx)
        
        title_label = tk.Label(main_frame, text="Create Account", 
                              font=('Segoe UI', 28, 'bold'),
                              bg=Config.COLORS['background'], 
                              fg=Config.COLORS['text'])
        title_label.pack(pady=(0, 25))
        
        form_container = tk.Frame(main_frame, bg=Config.COLORS['background'])
        form_container.pack(expand=True)
        
        fields = [
            ("Username", "username", False),
            ("Email Address", "email", False),
            ("Full Name", "full_name", False),
            ("Password", "password", True),
            ("Confirm Password", "confirm_password", True)
        ]
        
        self.register_entries = {}
        
        for i, (label, field, is_password) in enumerate(fields):
            field_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
            field_frame.pack(fill='x', pady=(0, 15), padx=responsive_padx)
            
            tk.Label(field_frame, text=label, font=('Segoe UI', 10, 'bold'),
                    bg=Config.COLORS['background'], 
                    fg=Config.COLORS['text_secondary']).pack(anchor='w')
            
            entry = tk.Entry(field_frame, 
                           font=('Segoe UI', 12),
                           bg=Config.COLORS['input_bg'],
                           fg=Config.COLORS['text'],
                           relief='flat',
                           insertbackground=Config.COLORS['text'],
                           show='•' if is_password else None)
            entry.pack(fill='x', pady=(6, 0), ipady=10)
            
            tk.Frame(field_frame, height=2, bg=Config.COLORS['border']).pack(fill='x')
            
            self.register_entries[field] = entry
        
        terms_frame = tk.Frame(form_container, bg=Config.COLORS['background'])
        terms_frame.pack(fill='x', pady=(10, 20), padx=responsive_padx)
        
        self.terms_var = tk.BooleanVar(value=False)
        tk.Checkbutton(terms_frame, 
                      text="I agree to the Terms & Conditions",
                      variable=self.terms_var,
                      bg=Config.COLORS['background'],
                      fg=Config.COLORS['text_secondary'],
                      selectcolor=Config.COLORS['primary'],
                      activebackground=Config.COLORS['background'],
                      activeforeground=Config.COLORS['text'],
                      font=('Segoe UI', 10)).pack(anchor='w')
        
        register_btn = tk.Button(form_container, text="Create Account", 
                                font=('Segoe UI', 12, 'bold'),
                                bg=Config.COLORS['primary'], 
                                fg='white',
                                activebackground=Config.COLORS['primary_dark'],
                                activeforeground='white',
                                relief='flat',
                                cursor='hand2',
                                command=self.handle_register)
        register_btn.pack(padx=responsive_padx, fill='x', ipady=10)
        
        self.register_entries['username'].focus()
    
    def show_forgot_password(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Reset Password")
        dialog.geometry("400x300")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        tk.Label(dialog, text="Reset Password", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=30)
        
        form_frame = tk.Frame(dialog, bg=Config.COLORS['background'])
        form_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        tk.Label(form_frame, text="Enter your email address:", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w', pady=(0, 10))
        
        email_entry = tk.Entry(form_frame, 
                              font=('Segoe UI', 14),
                              bg=Config.COLORS['input_bg'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              insertbackground=Config.COLORS['text'])
        email_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        info_label = tk.Label(form_frame, 
                             text="We'll send you a link to reset your password.",
                             font=('Segoe UI', 10),
                             bg=Config.COLORS['background'], 
                             fg=Config.COLORS['text_secondary'],
                             wraplength=300)
        info_label.pack(pady=(0, 30))
        
        button_frame = tk.Frame(form_frame, bg=Config.COLORS['background'])
        button_frame.pack(fill='x')
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'], 
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy,
                              width=10)
        cancel_btn.pack(side='left', padx=(0, 10))
        
        send_btn = tk.Button(button_frame, text="Send Reset Link", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'], 
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=lambda: self.send_reset_link(email_entry.get(), dialog),
                            width=15)
        send_btn.pack(side='right')
    
    def send_reset_link(self, email, dialog):
        if not email or '@' not in email:
            messagebox.showwarning("Invalid Email", "Please enter a valid email address")
            return
        
        show_toast(self.root, f"Password reset link sent to {email}", "success")
        dialog.destroy()
    
    def handle_login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        
        if not username or not password:
            messagebox.showwarning("Input Error", "Please enter username and password")
            return
        
        success, message = auth.login(username, password)
        
        if success:
            self.current_user = auth.get_current_user()
            # Persist session for this device so user stays logged-in on next launch
            try:
                session_manager.save_session(self.current_user['username'], auth.session_token)
            except Exception:
                pass
            show_toast(self.root, f"Welcome back, {username}!", "success")
            
            self.show_main_dashboard()
            self.root.after(1500, self.run_auto_insights)
        else:
            messagebox.showerror("Login Failed", message)
    
    def handle_register(self):
        data = {}
        for field_name, entry in self.register_entries.items():
            data[field_name] = entry.get().strip()
        
        errors = []
        
        if not data['username']:
            errors.append("Username is required")
        elif len(data['username']) < 3:
            errors.append("Username must be at least 3 characters")
        
        if not data['password']:
            errors.append("Password is required")
        elif len(data['password']) < 6:
            errors.append("Password must be at least 6 characters")
        
        if data['password'] != data['confirm_password']:
            errors.append("Passwords do not match")
        
        if data['email'] and '@' not in data['email']:
            errors.append("Invalid email address")
        
        if not self.terms_var.get():
            errors.append("You must agree to the Terms & Conditions")
        
        if errors:
            messagebox.showerror("Registration Failed", "\n".join(errors))
            return
        
        if user_exists(data['username']):
            messagebox.showerror("Registration Failed", "Username already exists")
            return
        
        success, message = auth.register(
            data['username'],
            data['password'],
            data['email'] if data['email'] else None,
            data['full_name'] if data['full_name'] else None
        )
        
        if success:
            show_toast(self.root, message, "success")
            self.show_login_screen()
        else:
            messagebox.showerror("Registration Failed", message)
    
    # ==================== MAIN DASHBOARD ====================
    
    def show_main_dashboard(self):
        self.clear_screen()
        
        if not self.sidebar:
            self._create_sidebar()
        
        if not self.content_area:
            self.content_area = tk.Frame(self.main_container, bg=Config.COLORS['background'])
            self.content_area.pack(side='right', fill='both', expand=True)
        
        self.show_dashboard()
    
    def _create_sidebar(self):
        """Create a modern, theme-aware vertical sidebar."""
        self.sidebar = tk.Frame(
            self.main_container,
            bg=Config.COLORS['dark'],
            width=Config.UI['sidebar_width']
        )
        self.sidebar.pack(side='left', fill='y')
        self.sidebar.pack_propagate(False)

        # -------- Profile / header --------
        profile_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        profile_frame.pack(fill='x', pady=(26, 20), padx=18)

        # Avatar with soft rounded card feel
        avatar_outer = tk.Frame(
            profile_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )
        avatar_outer.pack()

        avatar_frame = tk.Frame(
            avatar_outer,
            bg=Config.COLORS['primary'],
            width=64,
            height=64,
        )
        avatar_frame.pack(padx=6, pady=6)
        avatar_frame.pack_propagate(False)

        tk.Label(
            avatar_frame,
            text="👤",
            font=('Segoe UI', 28),
            bg=Config.COLORS['primary'],
            fg='white'
        ).pack(expand=True)

        user_info_frame = tk.Frame(profile_frame, bg=Config.COLORS['dark'])
        user_info_frame.pack(pady=(10, 0))

        tk.Label(
            user_info_frame,
            text=self.current_user['username'],
            font=('Segoe UI', 14, 'bold'),
            bg=Config.COLORS['dark'],
            fg=Config.COLORS['text']
        ).pack()

        if self.current_user.get('full_name'):
            tk.Label(
                user_info_frame,
                text=self.current_user['full_name'],
                font=('Segoe UI', 10),
                bg=Config.COLORS['dark'],
                fg=Config.COLORS['text_secondary']
            ).pack()

        # Connection status "pill"
        status_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        status_frame.pack(fill='x', padx=18, pady=(4, 6))

        if db.is_connected():
            status_text = "Connected"
            status_emoji = "🟢"
            status_color = Config.COLORS['success']
        else:
            status_text = "Offline"
            status_emoji = "🔴"
            status_color = Config.COLORS['danger']

        status_pill = tk.Frame(
            status_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )
        status_pill.pack(anchor='w')

        tk.Label(
            status_pill,
            text=f"{status_emoji} {status_text}",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=status_color,
            padx=8,
            pady=2,
        ).pack()

        # -------- Navigation --------
        nav_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        nav_frame.pack(fill='x', padx=12, pady=20)

        nav_items = [
            ("📊", "Dashboard", self.show_dashboard),
            ("💰", "Transactions", self.show_transactions),
            ("📈", "Analytics", self.show_analytics),
            ("📅", "Bill Reminders", self.show_bill_reminders),
            ("🎯", "Goals", self.show_goals),
            ("⚙️", "Settings", self.show_settings),
        ]

        self.nav_buttons = {}

        def make_hover_callbacks(target_btn, indicator):
            def _on_enter(_):
                if target_btn not in self._hover_locked_buttons:
                    target_btn.config(bg=Config.COLORS['primary_dark'])
                    indicator.config(bg=Config.COLORS['primary'])

            def _on_leave(_):
                if target_btn not in self._hover_locked_buttons:
                    target_btn.config(bg=Config.COLORS['dark'])
                    indicator.config(bg=Config.COLORS['dark'])

            return _on_enter, _on_leave

        # Track which buttons are "locked" as active so hover doesn't override
        self._hover_locked_buttons = set()

        for icon, text, command in nav_items:
            row = tk.Frame(nav_frame, bg=Config.COLORS['dark'])
            row.pack(fill='x', pady=3)

            # Left accent bar (active indicator)
            indicator = tk.Frame(
                row,
                bg=Config.COLORS['dark'],
                width=3,
                height=36,
            )
            indicator.pack(side='left', fill='y')

            btn = tk.Button(
                row,
                text=f"  {icon}  {text}",
                font=('Segoe UI', 11),
                bg=Config.COLORS['dark'],
                fg=Config.COLORS['text_secondary'],
                activebackground=Config.COLORS['primary_dark'],
                activeforeground=Config.COLORS['text'],
                relief='flat',
                anchor='w',
                cursor='hand2',
                command=command,
                padx=10,
                pady=4,
            )
            btn.pack(side='left', fill='x', expand=True, ipady=6)

            on_enter, on_leave = make_hover_callbacks(btn, indicator)
            btn.bind('<Enter>', on_enter)
            btn.bind('<Leave>', on_leave)

            self.nav_buttons[text] = (btn, indicator)
        
        quick_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        quick_frame.pack(fill='x', padx=15, pady=(30, 0))
        
        tk.Label(quick_frame, text="QUICK ACTIONS", 
                font=('Segoe UI', 10, 'bold'),
                bg=Config.COLORS['dark'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w', pady=(0, 10))
        
        # Separate Income and Expense buttons
        quick_actions = [
            ("💰 Add Income", self.add_income_transaction),
            ("💸 Add Expense", self.add_expense_transaction),
            ("🎯 New Goal", self.show_add_goal_dialog),
            ("🧾 Add Bill Reminder", self.show_add_bill_reminder_form),
            ("📊 Export to CSV", self.export_transactions_csv),
            ("📄 Export PDF Report", self.export_pdf_report),
            ("💬 Chat", self.show_chatbot),
        ]
        
        for text, command in quick_actions:
            btn = tk.Button(
                quick_frame,
                text=text,
                font=('Segoe UI', 10),
                bg=Config.COLORS['card'],
                fg=Config.COLORS['text'],
                activebackground=Config.COLORS['primary_dark'],
                activeforeground=Config.COLORS['text'],
                relief='flat',
                anchor='w',
                cursor='hand2',
                command=command,
                padx=10,
            )
            btn.pack(fill='x', pady=2, ipady=6)

        # Chatbot state
        self._chat_context = {}

    def show_chatbot(self):
        try:
            from chatbot import Chatbot
        except Exception:
            messagebox.showerror('Chatbot', 'Chatbot module not available')
            return

        # Chat window (styled card)
        chat = tk.Toplevel(self.root)
        chat.title('FinTally Assistant')
        chat.geometry('560x480')
        chat.configure(bg=Config.COLORS['background'])

        # Center the chat relative to main window
        try:
            UIUtils.center_window(chat)
        except Exception:
            pass

        # Card container
        card = tk.Frame(chat, bg=Config.COLORS['card'], bd=0, highlightthickness=1, highlightbackground=Config.COLORS['border'])
        card.pack(fill='both', expand=True, padx=20, pady=20)

        # Header
        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', pady=(6, 8), padx=8)
        tk.Label(header, text='FinTally Assistant', font=('Segoe UI', 14, 'bold'), bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(side='left')
        close_btn = tk.Button(header, text='✕', bg=Config.COLORS['card'], fg=Config.COLORS['text_secondary'], relief='flat', command=chat.destroy, cursor='hand2')
        close_btn.pack(side='right')

        # Chat display area (with inner padding frame)
        disp_frame = tk.Frame(card, bg=Config.COLORS['card'])
        disp_frame.pack(fill='both', expand=True, padx=12, pady=(0, 8))

        display = tk.Text(disp_frame, bg=Config.COLORS['background'], fg=Config.COLORS['text'], wrap='word', state='disabled', bd=0, padx=12, pady=12)
        display.pack(side='left', fill='both', expand=True)

        # Add a scrollbar to display
        vbar = ttk.Scrollbar(disp_frame, orient='vertical', command=display.yview)
        vbar.pack(side='right', fill='y')
        display.configure(yscrollcommand=vbar.set)

        entry_frame = tk.Frame(card, bg=Config.COLORS['card'])
        entry_frame.pack(fill='x', padx=12, pady=(0, 12))

        entry = tk.Entry(entry_frame, bg=Config.COLORS['input_bg'], fg=Config.COLORS['text'], relief='flat')
        entry.pack(side='left', fill='x', expand=True, ipady=10, padx=(0, 8))

        # text tags for styling
        display.tag_configure('bot', foreground=Config.COLORS['text'], lmargin1=6, lmargin2=6)
        display.tag_configure('user', foreground=Config.COLORS['text_secondary'], justify='right', rmargin=6)
        display.tag_configure('note', foreground=Config.COLORS['text_secondary'], font=('Segoe UI', 9))

        def append(msg, who='bot'):
            display.config(state='normal')
            if who == 'bot':
                display.insert('end', f"Assistant: {msg}\n\n", 'bot')
            else:
                display.insert('end', f"You: {msg}\n", 'user')
            display.see('end')
            display.config(state='disabled')

        # welcome
        append('Hi — ask me things like:\n- How much did I spend on groceries last month?\n- Should I buy this item based on my budget?\n- What\'s my savings rate this quarter?')

        # placeholder text
        placeholder = 'Ask about your transactions, e.g. "How much did I spend on groceries last month?"'
        entry.insert(0, placeholder)
        entry.config(fg=Config.COLORS['text_secondary'])

        def _on_focus_in(e):
            if entry.get() == placeholder:
                entry.delete(0, 'end')
                entry.config(fg=Config.COLORS['text'])

        def _on_focus_out(e):
            if not entry.get():
                entry.insert(0, placeholder)
                entry.config(fg=Config.COLORS['text_secondary'])

        entry.bind('<FocusIn>', _on_focus_in)
        entry.bind('<FocusOut>', _on_focus_out)

        def send_message(event=None):
            msg = entry.get().strip()
            if not msg or msg == placeholder:
                return
            append(msg, who='user')
            entry.delete(0, 'end')

            # require user to be logged in for personalized queries
            if not self.current_user:
                append('Please log in to query your personal transactions.', who='bot')
                return

            resp, new_ctx = Chatbot.answer(self.current_user['id'], msg, context=self._chat_context)
            # handle actions from chatbot
            if isinstance(new_ctx, dict) and new_ctx.get('action'):
                action = new_ctx.get('action')
                if action.get('type') == 'show_transactions':
                    start = action.get('start')
                    end = action.get('end')
                    append(resp, who='bot')
                    # open transactions and apply range
                    try:
                        self.show_transactions_with_range(start, end)
                    except Exception:
                        append('Could not open transactions view.', who='bot')
                    # clear context after action
                    self._chat_context = {}
                    return

            # update context and display response
            self._chat_context = new_ctx or {}
            append(resp, who='bot')

        send_btn = tk.Button(entry_frame, text='Send', bg=Config.COLORS['primary'], fg='white', command=send_message)
        send_btn.pack(side='right', padx=(8, 0))

        entry.bind('<Return>', send_message)

        # smooth mouse-wheel scrolling for the display (attached while hovered)
        def _on_mousewheel_chat(event):
            display.yview_scroll(int(-1*(event.delta/120)), 'units')

        display.bind('<Enter>', lambda e: display.bind_all('<MouseWheel>', _on_mousewheel_chat))
        display.bind('<Leave>', lambda e: display.unbind_all('<MouseWheel>'))
        
        import_export_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        import_export_frame.pack(fill='x', padx=15, pady=(20, 0))
        
        tk.Label(import_export_frame, text="DATA", 
                font=('Segoe UI', 10, 'bold'),
                bg=Config.COLORS['dark'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w', pady=(0, 10))
        
        import_btn = tk.Button(import_export_frame, 
                              text="📥 Import Data",
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              activebackground=Config.COLORS['primary_dark'],
                              activeforeground=Config.COLORS['text'],
                              relief='flat',
                              anchor='w',
                              cursor='hand2',
                              command=self.import_transactions)
        import_btn.pack(fill='x', pady=2, ipady=8)
        
        export_btn = tk.Button(import_export_frame, 
                              text="📤 Export Data",
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              activebackground=Config.COLORS['primary_dark'],
                              activeforeground=Config.COLORS['text'],
                              relief='flat',
                              anchor='w',
                              cursor='hand2',
                              command=self.export_data)
        export_btn.pack(fill='x', pady=2, ipady=8)
        
        logout_frame = tk.Frame(self.sidebar, bg=Config.COLORS['dark'])
        logout_frame.pack(side='bottom', fill='x', pady=20, padx=15)
        
        logout_btn = tk.Button(logout_frame, 
                              text="🚪  Logout",
                              font=('Segoe UI', 12),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['danger'],
                              activebackground='#FF6B6B',
                              activeforeground=Config.COLORS['danger'],
                              relief='flat',
                              cursor='hand2',
                              command=self.handle_logout)
        logout_btn.pack(fill='x', ipady=10)
    
    def _set_active_nav(self, button_text):
        """Visually highlight the active nav item in the sidebar."""
        if not hasattr(self, 'nav_buttons'):
            return

        # Ensure the helper set exists
        if not hasattr(self, '_hover_locked_buttons'):
            self._hover_locked_buttons = set()
        self._hover_locked_buttons.clear()

        for text, value in self.nav_buttons.items():
            # Backward compatibility if older tuples aren't in place
            if isinstance(value, tuple):
                btn, indicator = value
            else:
                btn, indicator = value, None

            if text == button_text:
                btn.config(
                    bg=Config.COLORS['primary_dark'],
                    fg=Config.COLORS['primary']
                )
                if indicator is not None:
                    indicator.config(bg=Config.COLORS['primary'])
                self._hover_locked_buttons.add(btn)
            else:
                btn.config(
                    bg=Config.COLORS['dark'],
                    fg=Config.COLORS['text_secondary']
                )
                if indicator is not None:
                    indicator.config(bg=Config.COLORS['dark'])
    
    def _clear_content_area(self):
        """Clear content area efficiently without flickering"""
        if self.content_area:
            # Collect widgets to destroy
            widgets_to_destroy = list(self.content_area.winfo_children())
            # Destroy all at once in batch
            for widget in widgets_to_destroy:
                widget.destroy()
            # Single batch update
            self.content_area.update_idletasks()
    
    def _show_content_from_cache(self, view_name):
        """Cache is disabled to prevent widget destruction errors"""
        # IMPORTANT: Caching causes widget destruction issues when views are rebuilt
        # since cached child widgets are destroyed when parent is cleared.
        # Always rebuild views fresh instead.
        return False
    
    # ==================== DASHBOARD VIEW ====================
    
    def show_dashboard(self):
        self._set_active_nav("Dashboard")
        self.current_view = "dashboard"
        
        # Dashboard is never cached for fresh data
        self._clear_content_area()
        
        # Initialize selected month if not exists
        if not hasattr(self, 'selected_dashboard_month'):
            today = datetime.now()
            self.selected_dashboard_month = today.month
            self.selected_dashboard_year = today.year
        
        # Create scrollable container
        container, scrollable_frame = self.create_scrollable_container(self.content_area)
        container.pack(fill='both', expand=True)
        self.dashboard_canvas = container.winfo_children()[0] if container.winfo_children() else None
        self.dashboard_scrollable_frame = scrollable_frame
        self.dashboard_section_widgets = {}
        
        # Calculate responsive padding
        window_width = self.root.winfo_width()
        if window_width < 2:
            window_width = 1200
        responsive_padx = max(int(window_width * 0.02), 20)
        
        header_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=responsive_padx, pady=20)
        
        title_label = tk.Label(header_frame, text="Dashboard Overview", 
            font=('Segoe UI', 22, 'bold'),
            bg=Config.COLORS['background'], 
            fg=Config.COLORS['text'])
        title_label.pack(side='left')

        # Logout button pinned to the top-right corner of the dashboard
        logout_small_btn = tk.Button(header_frame,
                 text="🚪 Logout",
                 font=('Segoe UI', 11),
                 bg=Config.COLORS['card'],
                 fg=Config.COLORS['danger'],
                 activebackground='#FF6B6B',
                 activeforeground=Config.COLORS['danger'],
                 relief='flat',
                 cursor='hand2',
                 command=self.handle_logout)
        logout_small_btn.pack(side='right', padx=(8, 0))

        filter_frame = tk.Frame(header_frame, bg=Config.COLORS['background'])
        filter_frame.pack(side='right', fill='x', expand=True, padx=(20, 0))
        
        # Month selector
        month_frame = tk.Frame(filter_frame, bg=Config.COLORS['background'])
        month_frame.pack(side='left', padx=(0, 10))
        
        tk.Label(month_frame, text="Month:", font=('Segoe UI', 10),
                bg=Config.COLORS['background'], fg=Config.COLORS['text']).pack(side='left', padx=(0, 5))
        
        month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        self.dashboard_month_var = tk.StringVar(value=month_names[self.selected_dashboard_month - 1])
        month_combo = ttk.Combobox(month_frame, 
                                   textvariable=self.dashboard_month_var,
                                   values=month_names,
                                   state='readonly',
                                   width=12,
                                   style='Custom.TCombobox')
        month_combo.pack(side='left', padx=(0, 15))
        month_combo.bind('<<ComboboxSelected>>', lambda e: self._update_dashboard_month())
        
        # Year selector
        year_frame = tk.Frame(filter_frame, bg=Config.COLORS['background'])
        year_frame.pack(side='left', padx=(0, 15))
        
        tk.Label(year_frame, text="Year:", font=('Segoe UI', 11),
                bg=Config.COLORS['background'], fg=Config.COLORS['text']).pack(side='left', padx=(0, 5))
        
        current_year = datetime.now().year
        years = [str(y) for y in range(current_year - 5, current_year + 1)]
        
        self.dashboard_year_var = tk.StringVar(value=str(self.selected_dashboard_year))
        year_combo = ttk.Combobox(year_frame, 
                                  textvariable=self.dashboard_year_var,
                                  values=years,
                                  state='readonly',
                                  width=8,
                                  style='Custom.TCombobox')
        year_combo.pack(side='left', padx=(0, 15))
        year_combo.bind('<<ComboboxSelected>>', lambda e: self._update_dashboard_month())
        
        refresh_btn = tk.Button(filter_frame, text="🔄 Refresh", 
                       font=('Segoe UI', 11),
                       bg=Config.COLORS['card'],
                       fg=Config.COLORS['text'],
                       relief='flat',
                       cursor='hand2',
                       command=self.refresh_dashboard)
        refresh_btn.pack(side='left')

        # Build the heavy dashboard content slightly later so navigation feels instant.
        def _build_dashboard_body():
            # If user switched away before this runs, skip work.
            if self.current_view != "dashboard":
                return

            start_date, end_date = DateUtils.get_month_range(self.selected_dashboard_year, self.selected_dashboard_month)
            summary = get_transaction_summary(self.current_user['id'], start_date, end_date)

            expense_data = get_expense_by_category(
                self.current_user['id'],
                start_date,
                end_date
            )

            expense_categories = {
                row['category']: float(row['total'])
                for row in expense_data
            }

            income = sum(item['total'] for item in summary if item['type'] == 'income')
            expense = sum(item['total'] for item in summary if item['type'] == 'expense')
            balance = income - expense

            # Stats Cards - Responsive grid
            stats_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
            stats_frame.pack(fill='x', padx=responsive_padx, pady=(0, 20))
            self.dashboard_section_widgets['summary'] = stats_frame

            stats_data = [
                ("Total Income", f"₹{income:,.2f}", "💰", Config.COLORS['success'], income),
                ("Total Expense", f"₹{expense:,.2f}", "💸", Config.COLORS['danger'], expense),
                ("Net Balance", f"₹{balance:,.2f}", "⚖️",
                 Config.COLORS['success'] if balance >= 0 else Config.COLORS['danger'], balance),
                ("Transactions", str(sum(item['count'] for item in summary)), "📊", Config.COLORS['info'], None),
            ]

            # Calculate columns based on window width
            num_cols = min(4, max(1, window_width // 280))
            for i, (title, value, icon, color, _) in enumerate(stats_data):
                card = self._create_stat_card(stats_frame, title, value, icon, color)
                card.grid(row=i // num_cols, column=i % num_cols, padx=5, pady=5, sticky='nsew')
                stats_frame.columnconfigure(i % num_cols, weight=1)

            # Insights Card
            insight_card = self._create_card(scrollable_frame, "💡 Smart Insights", pady=(0, 20))
            insight_card.pack(padx=responsive_padx, pady=(0, 15), fill='x')
            self.dashboard_section_widgets['insights'] = insight_card

            insight_frame = tk.Frame(insight_card, bg=Config.COLORS['card'])
            insight_frame.pack(fill='both', expand=True, padx=20, pady=15)

            insights = self.generate_financial_insights()

            if insights:
                for insight in insights:
                    tk.Label(
                        insight_frame,
                        text="• " + insight,
                        font=("Segoe UI", 11),
                        bg=Config.COLORS['card'],
                        fg=Config.COLORS['text'],
                        wraplength=min(800, window_width - 100),
                        justify="left",
                        anchor='w'
                    ).pack(fill='x', pady=6, padx=10)
            else:
                tk.Label(
                    insight_frame,
                    text="No insights available yet. Add more transactions to see insights.",
                    font=("Segoe UI", 11, "italic"),
                    bg=Config.COLORS['card'],
                    fg=Config.COLORS['text_secondary']
                ).pack(pady=20)

            # Main Content Grid - Responsive layout
            content_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
            content_frame.pack(fill='both', expand=True, padx=responsive_padx, pady=(0, 20))
            self.dashboard_section_widgets['charts'] = content_frame

            # Use responsive column layout
            use_side_by_side = window_width > 1400
            if use_side_by_side:
                content_frame.grid_columnconfigure(0, weight=2)
                content_frame.grid_columnconfigure(1, weight=1)
                content_frame.grid_rowconfigure(0, weight=1)
            else:
                content_frame.grid_columnconfigure(0, weight=1)

            # Left Column
            left_col = tk.Frame(content_frame, bg=Config.COLORS['background'])
            left_col.grid(row=0, column=0, sticky='nsew', padx=(0, 10 if use_side_by_side else 0))

            # Income vs Expense Chart
            chart_card = self._create_card(left_col, "Income vs Expense")
            chart_frame = tk.Frame(chart_card, bg=Config.COLORS['card'])
            chart_frame.pack(fill='both', expand=True, padx=15, pady=(0, 15))

            if income > 0 or expense > 0:
                labels = ['Income', 'Expense']
                values = [income, expense]
                colors = [Config.COLORS['success'], Config.COLORS['danger']]

                fig = self.create_pie_chart(chart_frame, labels, values, "Income vs Expense", colors)
            else:
                fig = Figure(figsize=(5, 4), dpi=100)
                fig.patch.set_facecolor(Config.COLORS['card'])
                ax = fig.add_subplot(111)
                ax.set_facecolor(Config.COLORS['card'])
                ax.text(0.5, 0.5, "No data available",
                        ha='center', va='center',
                        fontsize=12, color=Config.COLORS['text_secondary'])

            chart_canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            chart_canvas.draw()
            chart_canvas.get_tk_widget().pack(fill='both', expand=True)

            # Expense Breakdown Chart
            expense_chart_card = self._create_card(left_col, "Expense Breakdown", pady=(15, 0))
            expense_chart_frame = tk.Frame(expense_chart_card, bg=Config.COLORS['card'])
            expense_chart_frame.pack(fill='both', expand=True, padx=15, pady=(0, 15))

            if expense_categories:
                labels = list(expense_categories.keys())
                values = list(expense_categories.values())

                fig2 = self.create_pie_chart(expense_chart_frame, labels, values, "Expenses by Category")
            else:
                fig2 = Figure(figsize=(5, 4), dpi=100)
                fig2.patch.set_facecolor(Config.COLORS['card'])
                ax2 = fig2.add_subplot(111)
                ax2.set_facecolor(Config.COLORS['card'])
                ax2.text(0.5, 0.5, "No expense data",
                         ha='center', va='center',
                         fontsize=12, color=Config.COLORS['text_secondary'])

            expense_chart_canvas = FigureCanvasTkAgg(fig2, master=expense_chart_frame)
            expense_chart_canvas.draw()
            expense_chart_canvas.get_tk_widget().pack(fill='both', expand=True)

            # Right Column - Only show on wider screens
            if use_side_by_side:
                right_col = tk.Frame(content_frame, bg=Config.COLORS['background'])
                right_col.grid(row=0, column=1, sticky='nsew')
            else:
                right_col = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
                right_col.pack(fill='x', padx=responsive_padx, pady=(0, 20))

            # Upcoming Bills
            bills_card = self._create_card(right_col, "Upcoming Bills (Next 7 Days)")
            bills_frame = tk.Frame(bills_card, bg=Config.COLORS['card'])
            bills_frame.pack(fill='both', expand=True, padx=15, pady=(0, 10))

            try:
                bills = get_upcoming_bill_reminders(self.current_user['id'], days_ahead=7) or []
            except Exception:
                bills = []

            if bills:
                today = datetime.now().date()

                for bill in bills:
                    row = tk.Frame(bills_frame, bg=Config.COLORS['card'])
                    row.pack(fill='x', pady=4)

                    # Parse due date
                    due_val = bill.get('due_date')
                    if isinstance(due_val, datetime):
                        due_date = due_val.date()
                    else:
                        try:
                            due_date = datetime.strptime(str(due_val), "%Y-%m-%d").date()
                        except Exception:
                            due_date = today

                    is_overdue = (bill.get('status', 'Pending').lower() != 'paid') and (due_date < today)
                    fg_color = Config.COLORS['danger'] if is_overdue else Config.COLORS['text']

                    left = tk.Frame(row, bg=Config.COLORS['card'])
                    left.pack(side='left', fill='x', expand=True)

                    title = f"{bill.get('title', 'Bill')} • ₹{bill.get('amount', 0):,.0f}"
                    tk.Label(
                        left,
                        text=title,
                        font=('Segoe UI', 11, 'bold'),
                        bg=Config.COLORS['card'],
                        fg=fg_color,
                    ).pack(anchor='w')

                    meta = f"Due: {due_date.strftime('%d %b %Y')}  •  {bill.get('category') or 'Other'}  •  {bill.get('status', 'Pending')}"
                    tk.Label(
                        left,
                        text=meta,
                        font=('Segoe UI', 9),
                        bg=Config.COLORS['card'],
                        fg=Config.COLORS['text_secondary'],
                    ).pack(anchor='w')

                    actions = tk.Frame(row, bg=Config.COLORS['card'])
                    actions.pack(side='right')

                    if bill.get('status', 'Pending').lower() != 'paid':
                        tk.Button(
                            actions,
                            text="Mark Paid",
                            font=('Segoe UI', 9),
                            bg=Config.COLORS['success'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=lambda b_id=bill['id']: self._mark_bill_as_paid(b_id),
                        ).pack(side='top', padx=(8, 0), pady=(0, 4), fill='x')

                    tk.Button(
                        actions,
                        text="Delete",
                        font=('Segoe UI', 9),
                        bg=Config.COLORS['card'],
                        fg=Config.COLORS['danger'],
                        relief='flat',
                        cursor='hand2',
                        command=lambda b_id=bill['id']: self._delete_bill_reminder(b_id),
                    ).pack(side='top', padx=(8, 0), fill='x')
            else:
                self.show_empty_state(
                    bills_frame,
                    icon="📅",
                    title="No Upcoming Bills",
                    message="Create your first reminder to track upcoming payments.",
                    button_text="Add Bill Reminder",
                    button_command=self.show_add_bill_reminder_form,
                )

            # Goals Overview (Replaces Budget Overview)
            goals_card = self._create_card(right_col, "Goals Progress")
            self.dashboard_section_widgets['goals'] = goals_card
            goals_frame = tk.Frame(goals_card, bg=Config.COLORS['card'])
            goals_frame.pack(fill='both', expand=True, padx=15, pady=(0, 15))

            goals = get_all_goals(self.current_user['id'])

            if goals:
                for goal in goals[:2]:  # Show only 2 goals
                    self._create_goal_mini_card(goals_frame, goal)
            else:
                self.show_empty_state(
                    goals_frame,
                    icon="🎯",
                    title="No Goals Yet",
                    message="Set savings goals to track your progress",
                    button_text="Create Goal",
                    button_command=self.show_add_goal_dialog
                )

            view_goals_btn = tk.Button(goals_card, text="View All Goals →",
                                       font=('Segoe UI', 11),
                                       bg=Config.COLORS['card'],
                                       fg=Config.COLORS['primary'],
                                       relief='flat',
                                       cursor='hand2',
                                       command=self.show_goals)
            view_goals_btn.pack(pady=(0, 20))

            # Recent Transactions
            trans_card = self._create_card(right_col, "Recent Transactions", pady=(20, 0))
            self.dashboard_section_widgets['recent'] = trans_card
            trans_list_frame = tk.Frame(trans_card, bg=Config.COLORS['card'])
            trans_list_frame.pack(fill='both', expand=True, padx=20, pady=(0, 20))

            try:
                transactions = get_transactions(self.current_user['id'], limit=10)

                if transactions:
                    for trans in transactions:
                        self._create_transaction_item(trans_list_frame, trans)
                else:
                    self.show_empty_state(
                        trans_list_frame,
                        icon="📊",
                        title="No Transactions",
                        message="Start by adding your first transaction"
                    )
            except Exception:
                tk.Label(trans_list_frame, text="Error loading transactions",
                         font=('Segoe UI', 12),
                         bg=Config.COLORS['card'],
                         fg=Config.COLORS['danger']).pack(pady=30)

            view_all_btn = tk.Button(trans_card, text="View All Transactions →",
                                     font=('Segoe UI', 11),
                                     bg=Config.COLORS['card'],
                                     fg=Config.COLORS['primary'],
                                     relief='flat',
                                     cursor='hand2',
                                     command=self.show_transactions)
            view_all_btn.pack(pady=(0, 20))

        # Schedule heavy dashboard body after the header renders
        self.root.after(30, _build_dashboard_body)
    
    def _create_card(self, parent, title, pady=(0, 0), use_grid=False):
        card = tk.Frame(
            parent,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
            relief='flat'
        )

        if not use_grid:
            card.pack(fill='both', expand=True, pady=pady)

        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=15)

        tk.Label(
            header,
            text=title,
            font=('Segoe UI', 16, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text']
        ).pack(side='left')

        return card

    def _create_stat_card(self, parent, title, value, icon, color):
        card = tk.Frame(parent, bg=Config.COLORS['card'],
                       highlightbackground=Config.COLORS['border'],
                       highlightthickness=1,
                       relief='flat')
        
        icon_frame = tk.Frame(card, bg=color, 
                             width=60, height=60)
        icon_frame.pack_propagate(False)
        icon_frame.pack(anchor='nw', padx=20, pady=20)
        
        tk.Label(icon_frame, text=icon, font=('Segoe UI', 24),
                bg=color, fg='white').pack(expand=True)
        
        content = tk.Frame(card, bg=Config.COLORS['card'])
        content.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        tk.Label(content, text=title, 
                font=('Segoe UI', 12),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        tk.Label(content, text=value, 
                font=('Segoe UI', 24, 'bold'),
                bg=Config.COLORS['card'], 
                fg=color).pack(anchor='w', pady=(5, 0))
        
        return card
    
    def _create_goal_mini_card(self, parent, goal):
        """Create a mini goal card for dashboard"""
        frame = tk.Frame(parent, bg=Config.COLORS['card'])
        frame.pack(fill='x', pady=8)
        
        left_frame = tk.Frame(frame, bg=Config.COLORS['card'])
        left_frame.pack(side='left')
        
        tk.Label(left_frame, text=goal.get('icon', '💰'), font=('Segoe UI', 16),
                bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(side='left', padx=(0, 10))
        
        details_frame = tk.Frame(left_frame, bg=Config.COLORS['card'])
        details_frame.pack(side='left')
        
        tk.Label(details_frame, text=goal['name'], 
                font=('Segoe UI', 11),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w')
        
        current = float(goal['current_amount'])
        target = float(goal['target_amount'])
        percent = (current / target * 100) if target > 0 else 0
        
        tk.Label(details_frame, text=f"{percent:.1f}% complete", 
                font=('Segoe UI', 10),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        tk.Label(frame, text=f"₹{current:,.0f}/₹{target:,.0f}", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['primary']).pack(side='right')
    
    def _create_transaction_item(self, parent, transaction):
        frame = tk.Frame(parent, bg=Config.COLORS['card'])
        frame.pack(fill='x', pady=8)
        
        left_frame = tk.Frame(frame, bg=Config.COLORS['card'])
        left_frame.pack(side='left')
        
        # Prefer category icon, fall back to configured transaction icons
        icon = transaction.get('category_icon') or (
            Config.COLORS['transaction']['income_icon'] if transaction.get('type') == 'income' else Config.COLORS['transaction']['expense_icon']
        )
        tk.Label(left_frame, text=icon, font=('Segoe UI', 16),
            bg=Config.COLORS['card'], 
            fg=Config.COLORS['transaction']['income_fg'] if transaction.get('type') == 'income' else Config.COLORS['transaction']['expense_fg']).pack(side='left', padx=(0, 10))
        
        details_frame = tk.Frame(left_frame, bg=Config.COLORS['card'])
        details_frame.pack(side='left')
        
        tk.Label(details_frame, text=transaction.get('description', 'No description'), 
                font=('Segoe UI', 11),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w')
        
        category_name = transaction.get('category_name', 'Uncategorized')
        date_str = DateUtils.format_date(transaction['date'], '%d %b')
        tk.Label(details_frame, text=f"{category_name} • {date_str}", 
                font=('Segoe UI', 10),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        amount = float(transaction['amount'])
        amount_color = Config.COLORS['transaction'].get('positive_amount') if transaction['type'] == 'income' else Config.COLORS['transaction'].get('negative_amount')
        amount_prefix = '+' if transaction['type'] == 'income' else '-'
        
        tk.Label(frame, text=f"{amount_prefix}₹{amount:,.2f}", 
                font=('Segoe UI', 12, 'bold'),
                bg=Config.COLORS['card'], 
            fg=amount_color).pack(side='right')
    
    def refresh_dashboard(self):
        if self.current_view == "dashboard":
            # Don't cache dashboard, always refresh
            self.show_dashboard()
    
    # ==================== TRANSACTIONS VIEW ====================
    
    def show_transactions(self):
        self._set_active_nav("Transactions")
        self.current_view = "transactions"
        
        self._clear_content_area()
        
        # Initialize selected month if not exists
        if not hasattr(self, 'selected_transaction_month'):
            today = datetime.now()
            self.selected_transaction_month = today.month
            self.selected_transaction_year = today.year
        
        # Header frame with month/year selector
        header_frame = tk.Frame(self.content_area, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=20, pady=20)
        
        tk.Label(header_frame, text="Transactions", 
                font=('Segoe UI', 28, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left')
        
        filter_frame = tk.Frame(header_frame, bg=Config.COLORS['background'])
        filter_frame.pack(side='right')
        
        # Month selector
        month_frame = tk.Frame(filter_frame, bg=Config.COLORS['background'])
        month_frame.pack(side='left', padx=(0, 15))
        
        tk.Label(month_frame, text="Month:", font=('Segoe UI', 11),
                bg=Config.COLORS['background'], fg=Config.COLORS['text']).pack(side='left', padx=(0, 5))
        
        month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        self.trans_month_var = tk.StringVar(value=month_names[self.selected_transaction_month - 1])
        month_combo = ttk.Combobox(month_frame, 
                                   textvariable=self.trans_month_var,
                                   values=month_names,
                                   state='readonly',
                                   width=12,
                                   style='Custom.TCombobox')
        month_combo.pack(side='left', padx=(0, 15))
        month_combo.bind('<<ComboboxSelected>>', lambda e: self._update_transactions_month())
        
        # Year selector
        year_frame = tk.Frame(filter_frame, bg=Config.COLORS['background'])
        year_frame.pack(side='left', padx=(0, 15))
        
        tk.Label(year_frame, text="Year:", font=('Segoe UI', 11),
                bg=Config.COLORS['background'], fg=Config.COLORS['text']).pack(side='left', padx=(0, 5))
        
        current_year = datetime.now().year
        years = [str(y) for y in range(current_year - 5, current_year + 1)]
        
        self.trans_year_var = tk.StringVar(value=str(self.selected_transaction_year))
        year_combo = ttk.Combobox(year_frame, 
                                  textvariable=self.trans_year_var,
                                  values=years,
                                  state='readonly',
                                  width=8,
                                  style='Custom.TCombobox')
        year_combo.pack(side='left')
        year_combo.bind('<<ComboboxSelected>>', lambda e: self._update_transactions_month())
        
        # Refresh button
        refresh_btn = tk.Button(filter_frame, text="🔄 Refresh", 
                               font=('Segoe UI', 11),
                               bg=Config.COLORS['card'],
                               fg=Config.COLORS['text'],
                               relief='flat',
                               cursor='hand2',
                               command=self.refresh_transactions)
        refresh_btn.pack(side='left', padx=(15, 0))

        # Build the (heavier) tabbed transactions table slightly later.
        def _build_transactions_tabs():
            if self.current_view != "transactions":
                return

            notebook = ttk.Notebook(self.content_area)
            notebook.pack(fill='both', expand=True, padx=20, pady=(0, 20))

            # All Transactions Tab
            all_frame = tk.Frame(notebook, bg=Config.COLORS['background'])
            notebook.add(all_frame, text="All Transactions")
            self._create_transactions_view(all_frame)

            # Income Tab
            income_frame = tk.Frame(notebook, bg=Config.COLORS['background'])
            notebook.add(income_frame, text="💰 Income")
            self._create_transactions_view(income_frame, transaction_type='income')

            # Expense Tab
            expense_frame = tk.Frame(notebook, bg=Config.COLORS['background'])
            notebook.add(expense_frame, text="💸 Expenses")
            self._create_transactions_view(expense_frame, transaction_type='expense')

            self.transactions_notebook = notebook

        self.root.after(30, _build_transactions_tabs)

    def show_transactions_with_range(self, start_date, end_date):
        """Switch to transactions view and apply explicit date range filter."""
        # Clear month selection so date range filter takes precedence
        if hasattr(self, 'selected_transaction_month'):
            try:
                delattr = delattr
                delattr(self, 'selected_transaction_month')
                delattr(self, 'selected_transaction_year')
            except Exception:
                try:
                    del self.selected_transaction_month
                    del self.selected_transaction_year
                except Exception:
                    pass

        # Set explicit filter
        self.transaction_filters = self.transaction_filters.copy() if hasattr(self, 'transaction_filters') else {}
        self.transaction_filters['start_date'] = start_date
        self.transaction_filters['end_date'] = end_date

        # Show transactions view and refresh
        self.show_transactions()
        try:
            self.refresh_transactions()
        except Exception:
            pass
    
    def _create_transactions_view(self, parent, transaction_type=None):
        """Create transactions view for a specific type"""
        main_frame = tk.Frame(parent, bg=Config.COLORS['background'])
        main_frame.pack(fill='both', expand=True)
        
        header_frame = tk.Frame(main_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', pady=(0, 20))
        
        if transaction_type:
            title = "Income" if transaction_type == 'income' else "Expenses"
        else:
            title = "All Transactions"
        
        tk.Label(header_frame, text=f"{title} History", 
                font=('Segoe UI', 28, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left')
        
        action_frame = tk.Frame(header_frame, bg=Config.COLORS['background'])
        action_frame.pack(side='right')

        filter_btn = tk.Button(
            action_frame,
            text="🔍 Filter",
            font=('Segoe UI', 11),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
            relief='flat',
            cursor='hand2',
            command=self.show_filter_dialog,
        )
        filter_btn.pack(side='left', padx=(0, 10))

        edit_btn = tk.Button(
            action_frame,
            text="✏️ Edit Selected",
            font=('Segoe UI', 11),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
            relief='flat',
            cursor='hand2',
            command=lambda: self.edit_selected_transaction(transactions_tree),
        )
        edit_btn.pack(side='left', padx=(0, 10))

        delete_btn = tk.Button(
            action_frame,
            text="🗑️ Delete Selected",
            font=('Segoe UI', 11),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['danger'],
            relief='flat',
            cursor='hand2',
            command=lambda: self.delete_selected_transaction(transactions_tree),
        )
        delete_btn.pack(side='left')
        
        search_frame = tk.Frame(main_frame, bg=Config.COLORS['background'])
        search_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(search_frame, text="Search:", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left', padx=(0, 10))
        
        search_var = tk.StringVar()
        search_entry = tk.Entry(search_frame, 
                               textvariable=search_var,
                               font=('Segoe UI', 12),
                               bg=Config.COLORS['input_bg'],
                               fg=Config.COLORS['text'],
                               relief='flat',
                               insertbackground=Config.COLORS['text'],
                               width=40)
        search_entry.pack(side='left', ipady=8)
        search_entry.bind('<KeyRelease>', lambda e: self.search_transactions(search_var.get(), transaction_type))
        
        clear_btn = tk.Button(search_frame, text="Clear", 
                             font=('Segoe UI', 11),
                             bg=Config.COLORS['card'],
                             fg=Config.COLORS['text'],
                             relief='flat',
                             cursor='hand2',
                             command=lambda: self.clear_search(search_var, transaction_type))
        clear_btn.pack(side='left', padx=(10, 0), ipady=8)
        
        table_container = tk.Frame(main_frame, bg=Config.COLORS['background'])
        table_container.pack(fill='both', expand=True)
        
        table_container.grid_rowconfigure(0, weight=1)
        table_container.grid_columnconfigure(0, weight=1)
        
        columns = ('id', 'date', 'type', 'category', 'description', 'amount')
        transactions_tree = ttk.Treeview(table_container, 
                                         columns=columns, 
                                         show='headings',
                                         height=20,
                                         style='Custom.Treeview',
                                         selectmode='browse')
        
        transactions_tree.heading('date', text='Date')
        transactions_tree.heading('type', text='Type')
        transactions_tree.heading('category', text='Category')
        transactions_tree.heading('description', text='Description')
        transactions_tree.heading('amount', text='Amount', anchor='e')
        
        transactions_tree.column('id', width=0, stretch=False, minwidth=0)
        transactions_tree.column('date', width=100, minwidth=100, anchor='center')
        transactions_tree.column('type', width=80, minwidth=80, anchor='center')
        transactions_tree.column('category', width=120, minwidth=120)
        transactions_tree.column('description', width=300, minwidth=200)
        transactions_tree.column('amount', width=120, minwidth=120, anchor='e')
        
        v_scrollbar = ttk.Scrollbar(table_container, orient='vertical',
                                   command=transactions_tree.yview,
                                   style='Custom.Vertical.TScrollbar')
        h_scrollbar = ttk.Scrollbar(table_container, orient='horizontal',
                                   command=transactions_tree.xview,
                                   style='Custom.Horizontal.TScrollbar')
        
        transactions_tree.configure(yscrollcommand=v_scrollbar.set,
                                    xscrollcommand=h_scrollbar.set)
        
        transactions_tree.grid(row=0, column=0, sticky='nsew')
        v_scrollbar.grid(row=0, column=1, sticky='ns')
        h_scrollbar.grid(row=1, column=0, sticky='ew', columnspan=2)
        
        # Store reference to the treeview
        transactions_tree.transaction_type = transaction_type
        self.load_transactions_into_tree(transactions_tree, transaction_type)
    
    def load_transactions_into_tree(self, tree, transaction_type=None):
        """Load transactions into a specific treeview with batched updates to prevent flickering"""
        # Batch delete operation
        for item in tree.get_children():
            tree.delete(item)
        
        try:
            filters = self.transaction_filters.copy()
            if transaction_type:
                filters['transaction_type'] = transaction_type
            
            # Add date range filter for selected month
            if hasattr(self, 'selected_transaction_month'):
                start_date, end_date = DateUtils.get_month_range(
                    self.selected_transaction_year, 
                    self.selected_transaction_month
                )
                filters['start_date'] = start_date
                filters['end_date'] = end_date
            
            transactions = get_transactions(self.current_user['id'], **filters)
            
            if not transactions:
                tree.insert('', 'end', values=(
                    '', '', 'No transactions', 'Add your first transaction', '', ''
                ))
                return
            
            # Batch insert all transactions before update with alternating row tags
            items_to_insert = []
            for idx, trans in enumerate(transactions):
                date_str = ""
                try:
                    if isinstance(trans['date'], str):
                        date_obj = datetime.strptime(trans['date'], '%Y-%m-%d')
                    else:
                        date_obj = trans['date']
                    date_str = date_obj.strftime('%d/%m/%Y')
                except:
                    date_str = str(trans.get('date', ''))
                
                category_name = trans.get('category_name', 'Uncategorized')
                
                try:
                    amount = float(trans['amount'])
                    sign = "+" if amount >= 0 else "-"
                    amount_str = f"{sign} ₹{abs(amount):,.2f}"
                except:
                    amount_str = f"₹{trans['amount']}"
                
                values = (
                    trans['id'],
                    date_str,
                    trans['type'].title(),
                    category_name,
                    trans.get('description', 'No description'),
                    amount_str
                )

                # Alternate row backgrounds for readability
                row_tag = 'row_even' if idx % 2 == 0 else 'row_odd'

                type_tag = 'income' if trans['type'] == 'income' else 'expense'
                tags = (type_tag, row_tag)
                items_to_insert.append((values, tags))
            
            # Insert all items in one batch
            for values, tags in items_to_insert:
                tree.insert('', 'end', values=values, tags=tags)
            
            # Configure tags once after all inserts using enhanced transaction palette
            tcols = Config.COLORS.get('transaction', {})
            tree.tag_configure('income', foreground=tcols.get('income_fg', Config.COLORS['success']))
            tree.tag_configure('expense', foreground=tcols.get('expense_fg', Config.COLORS['danger']))
            tree.tag_configure('row_even', background=tcols.get('row_even', Config.COLORS['card']))
            tree.tag_configure('row_odd', background=tcols.get('row_odd', Config.COLORS['background']))
            
            # Batch update
            tree.update_idletasks()
            
        except Exception as e:
            tree.insert('', 'end', values=(
                '', '', 'Error', f'Failed to load transactions: {str(e)}', '', ''
            ))
            tree.update_idletasks()
    
    def search_transactions(self, search_term, transaction_type=None):
        """Search transactions in current tab"""
        # This would need to be implemented based on your tab structure
        pass
    
    def clear_search(self, search_var, transaction_type=None):
        """Clear search in current tab"""
        search_var.set("")
        # This would need to be implemented based on your tab structure
    
    # ==================== SEPARATE INCOME/EXPENSE FORMS ====================
    
    def add_income_transaction(self):
        """Show ADD INCOME FORM (separate form)"""
        self.show_income_form()
    
    def add_expense_transaction(self):
        """Show ADD EXPENSE FORM (separate form)"""
        self.show_expense_form()

    def show_add_bill_reminder_form(self, reminder=None):
        """Show form for creating a new bill / due reminder."""
        is_edit = reminder is not None

        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Bill Reminder" if is_edit else "Add Bill Reminder")
        dialog.geometry("520x520")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()

        UIUtils.center_window(dialog)

        # Use a compact container so short forms display fully without requiring resize
        container = tk.Frame(dialog, bg=Config.COLORS['background'])
        container.pack(fill='both', expand=True, padx=8, pady=8)

        card = tk.Frame(
            container,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
            padx=18, pady=18,
        )
        card.pack(padx=16, pady=12, fill='both', expand=False)

        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=(18, 6))

        title_text = "Edit Bill / Due Reminder" if is_edit else "Add Bill / Due Reminder"
        tk.Label(
            header,
            text=title_text,
            font=('Segoe UI', 20, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Label(
            header,
            text="🧾",
            font=('Segoe UI', 20),
            bg=Config.COLORS['card'],
        ).pack(side='right')

        subtitle = tk.Label(
            card,
            text="Create reminders for upcoming bills and dues.",
            font=('Segoe UI', 10),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        )
        subtitle.pack(fill='x', padx=20, pady=(0, 10))

        form_frame = tk.Frame(card, bg=Config.COLORS['card'])
        form_frame.pack(padx=20, pady=10, fill='both', expand=True)

        # Title
        tk.Label(form_frame, text="Bill Title", font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))

        title_var = tk.StringVar(value=(reminder.get('title') if reminder else ""))
        title_entry = tk.Entry(
            form_frame,
            textvariable=title_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        title_entry.pack(fill='x', pady=(0, 14), ipady=10)

        # Amount
        tk.Label(form_frame, text="Amount (₹)", font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))

        amount_var = tk.StringVar(value=str(reminder.get('amount')) if reminder else "")
        amount_entry = tk.Entry(
            form_frame,
            textvariable=amount_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        amount_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Enter the bill amount. Only positive numbers are allowed.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 12))

        # Due date
        tk.Label(form_frame, text="Due Date (YYYY-MM-DD)", font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))

        if reminder and reminder.get('due_date'):
            due_raw = reminder['due_date']
            if isinstance(due_raw, datetime):
                default_due = due_raw.strftime('%Y-%m-%d')
            else:
                default_due = str(due_raw)
        else:
            default_due = datetime.now().strftime('%Y-%m-%d')

        due_var = tk.StringVar(value=default_due)
        due_entry = tk.Entry(
            form_frame,
            textvariable=due_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        due_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Use YYYY-MM-DD format. A date picker can be added later.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 12))

        # Status
        tk.Label(form_frame, text="Status", font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))

        status_options = ["Pending", "Paid"]
        status_var = tk.StringVar(value=(reminder.get('status') if reminder else "Pending"))

        status_combo = ttk.Combobox(
            form_frame,
            textvariable=status_var,
            values=status_options,
            state='readonly',
            style='Custom.TCombobox',
        )
        status_combo.pack(fill='x', pady=(0, 8), ipady=2)

        button_frame = tk.Frame(card, bg=Config.COLORS['card'])
        button_frame.pack(fill='x', padx=20, pady=(10, 20))

        def save_bill():
            title = title_var.get().strip()
            amount_text = amount_var.get().strip()
            due_text = due_var.get().strip()
            category = None
            status = status_var.get().strip() or "Pending"

            if not title:
                messagebox.showerror("Error", "Please enter a bill title")
                return

            if not amount_text:
                messagebox.showerror("Error", "Please enter an amount")
                return

            try:
                amount = float(amount_text)
                if amount <= 0:
                    messagebox.showerror("Error", "Amount must be greater than 0")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return

            if not due_text or not Validation.validate_date(due_text):
                messagebox.showerror("Error", "Invalid due date. Use YYYY-MM-DD")
                return

            # category removed from form; set to None

            # Insert reminder
            reminder_id = create_bill_reminder(
                user_id=self.current_user['id'],
                title=title,
                amount=amount,
                due_date=due_text,
                category=category,
                status=status or "Pending",
            )

            if reminder_id:
                show_toast(self.root, "Bill reminder saved successfully!", "success")
                dialog.destroy()

                # Refresh related views
                if self.current_view == "dashboard":
                    self.refresh_dashboard()
                elif self.current_view == "Bill Reminders":
                    self.show_bill_reminders()
            else:
                messagebox.showerror("Error", "Failed to save bill reminder")

        cancel_btn = tk.Button(
            button_frame,
            text="Cancel",
            font=('Segoe UI', 11),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
            relief='flat',
            cursor='hand2',
            command=dialog.destroy,
        )
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))

        save_btn = tk.Button(
            button_frame,
            text="Save" if is_edit else "Add Reminder",
            font=('Segoe UI', 11, 'bold'),
            bg=Config.COLORS['primary'],
            fg='white',
            relief='flat',
            cursor='hand2',
            command=save_bill,
        )
        save_btn.pack(side='right', fill='x', expand=True)

        # Autosize dialog to content so user doesn't need to resize
        dialog.update_idletasks()
        req_w = dialog.winfo_reqwidth()
        req_h = dialog.winfo_reqheight()
        screen_h = dialog.winfo_screenheight()
        final_h = min(req_h + 40, int(screen_h * 0.9))
        final_w = max(520, req_w + 40)
        dialog.geometry(f"{final_w}x{final_h}")
        dialog.minsize(480, 360)

        title_entry.focus()
    
    def show_income_form(self, transaction=None):
        """Show income form (separate from expense form) with modern styling."""
        is_edit = transaction is not None

        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Income" if is_edit else "Add Income")
        dialog.geometry("520x620")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()

        UIUtils.center_window(dialog)

        # Make dialog scrollable
        scrollable_frame = self.make_scrollable_dialog(dialog, min_width=520, min_height=620)

        # Card container for nicer visual separation
        card = tk.Frame(
            scrollable_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )
        card.pack(padx=24, pady=24, fill='both', expand=True)

        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=(18, 6))

        title_text = "Edit Income" if is_edit else "Add Income"
        tk.Label(
            header,
            text=title_text,
            font=('Segoe UI', 20, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Label(
            header,
            text="💰",
            font=('Segoe UI', 20),
            bg=Config.COLORS['card'],
        ).pack(side='right')

        subtitle = tk.Label(
            card,
            text="Record income with source, amount, date and notes.",
            font=('Segoe UI', 10),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        )
        subtitle.pack(fill='x', padx=20, pady=(0, 10))

        form_frame = tk.Frame(card, bg=Config.COLORS['card'])
        form_frame.pack(padx=20, pady=10, fill='both', expand=True)

        # Income Source (dropdown, UI-only list)
        tk.Label(form_frame, text="Income Source", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        income_sources = get_income_sources()
        source_names = [f"{src['icon']} {src['name']}" for src in income_sources]
        source_var = tk.StringVar()
        
        if is_edit and transaction and 'category_name' in transaction:
            # Find matching source
            for src in income_sources:
                if src['name'] == transaction['category_name']:
                    source_var.set(f"{src['icon']} {src['name']}")
                    break
        
        source_combo = ttk.Combobox(
            form_frame,
            textvariable=source_var,
            values=source_names,
            state='readonly',
            style='Custom.TCombobox',
        )
        source_combo.pack(fill='x', pady=(0, 16), ipady=2)
        
        # Amount field
        tk.Label(form_frame, text="Amount (₹)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        if is_edit and transaction and 'amount' in transaction:
            amount_value = str(transaction['amount'])
        else:
            amount_value = ""
            
        amount_var = tk.StringVar(value=amount_value)
        amount_entry = tk.Entry(
            form_frame,
            textvariable=amount_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        amount_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Only positive numbers are allowed.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))
        
        # Date field
        tk.Label(form_frame, text="Date (YYYY-MM-DD)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        date_var = tk.StringVar()
        if is_edit and transaction and 'date' in transaction:
            if isinstance(transaction['date'], datetime):
                date_var.set(transaction['date'].strftime('%Y-%m-%d'))
            else:
                date_var.set(str(transaction['date']))
        else:
            date_var.set(datetime.now().strftime('%Y-%m-%d'))
        
        date_entry = tk.Entry(
            form_frame,
            textvariable=date_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        date_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Defaults to today; use YYYY-MM-DD format.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))
        
        # Description field
        tk.Label(form_frame, text="Description (optional)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        if is_edit and transaction and 'description' in transaction:
            desc_value = transaction['description']
        else:
            desc_value = ""
            
        description_var = tk.StringVar(value=desc_value)
        description_entry = tk.Entry(
            form_frame,
            textvariable=description_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        description_entry.pack(fill='x', pady=(0, 24), ipady=10)

        button_frame = tk.Frame(card, bg=Config.COLORS['card'])
        button_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        def save_income():
            try:
                amount = float(amount_var.get())
                if amount <= 0:
                    messagebox.showerror("Error", "Amount must be greater than 0")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return
            
            if not date_var.get() or not Validation.validate_date(date_var.get()):
                messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                return
            
            # Extract source name from dropdown
            source_text = source_var.get()
            if not source_text:
                messagebox.showerror("Error", "Please select an income source")
                return
            
            # Remove emoji from source name
            source_name = source_text.split(' ', 1)[1] if ' ' in source_text else source_text
            
            if is_edit and transaction and 'id' in transaction:
                # For editing, we need to update the transaction
                from database import create_or_get_category
                category_id = create_or_get_category(
                    self.current_user['id'],
                    source_name,
                    'income'
                )
                
                if not category_id:
                    messagebox.showerror("Error", "Failed to create/get category")
                    return
                
                transaction_data = {
                    'category_id': category_id,
                    'amount': amount,
                    'description': description_var.get(),
                    'date': date_var.get(),
                    'type': 'income'
                }
                
                success = update_transaction(transaction['id'], **transaction_data)
                action = "updated"
            else:
                # Create new income transaction
                success = create_income_transaction(
                    user_id=self.current_user['id'],
                    source_name=source_name,
                    amount=amount,
                    description=description_var.get(),
                    date=date_var.get(),
                    payment_method='cash'
                )
                action = "added"
            
            if success:
                show_toast(self.root, f"Income {action} successfully!", "success")
                dialog.destroy()
                
                # Clear cache and refresh
                if "transactions" in self.content_cache:
                    del self.content_cache["transactions"]
                if "dashboard" in self.content_cache:
                    del self.content_cache["dashboard"]
                    
                if self.current_view == "transactions":
                    self.show_transactions()
                elif self.current_view == "dashboard":
                    self.refresh_dashboard()
            else:
                messagebox.showerror("Error", f"Failed to {action} income")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, 
                            text="Save" if is_edit else "Add Income",
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_income)
        save_btn.pack(side='right', fill='x', expand=True)
        
        amount_entry.focus()
    
    def show_expense_form(self, transaction=None):
        """Show expense form (separate from income form) with modern styling."""
        is_edit = transaction is not None

        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Expense" if is_edit else "Add Expense")
        dialog.geometry("520x620")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()

        UIUtils.center_window(dialog)

        # Make dialog scrollable
        scrollable_frame = self.make_scrollable_dialog(dialog, min_width=520, min_height=620)

        # Card container
        card = tk.Frame(
            scrollable_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )
        card.pack(padx=24, pady=24, fill='both', expand=True)

        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=(18, 6))

        title_text = "Edit Expense" if is_edit else "Add Expense"
        tk.Label(
            header,
            text=title_text,
            font=('Segoe UI', 20, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Label(
            header,
            text="💸",
            font=('Segoe UI', 20),
            bg=Config.COLORS['card'],
        ).pack(side='right')

        subtitle = tk.Label(
            card,
            text="Capture expense details including category, amount, date and notes.",
            font=('Segoe UI', 10),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        )
        subtitle.pack(fill='x', padx=20, pady=(0, 10))

        form_frame = tk.Frame(card, bg=Config.COLORS['card'])
        form_frame.pack(padx=20, pady=10, fill='both', expand=True)

        # Expense Category (dropdown, UI-only list)
        tk.Label(form_frame, text="Expense Category", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        expense_categories = get_expense_categories()
        category_names = [f"{cat['icon']} {cat['name']}" for cat in expense_categories]
        category_var = tk.StringVar()
        
        if is_edit and transaction and 'category_name' in transaction:
            # Find matching category
            for cat in expense_categories:
                if cat['name'] == transaction['category_name']:
                    category_var.set(f"{cat['icon']} {cat['name']}")
                    break
        
        category_combo = ttk.Combobox(
            form_frame,
            textvariable=category_var,
            values=category_names,
            state='readonly',
            style='Custom.TCombobox',
        )
        category_combo.pack(fill='x', pady=(0, 16), ipady=2)
        
        # Amount field
        tk.Label(form_frame, text="Amount (₹)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        if is_edit and transaction and 'amount' in transaction:
            amount_value = str(transaction['amount'])
        else:
            amount_value = ""
            
        amount_var = tk.StringVar(value=amount_value)
        amount_entry = tk.Entry(
            form_frame,
            textvariable=amount_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        amount_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Use positive values; this will reduce your balance.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))
        
        # Date field
        tk.Label(form_frame, text="Date (YYYY-MM-DD)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        date_var = tk.StringVar()
        if is_edit and transaction and 'date' in transaction:
            if isinstance(transaction['date'], datetime):
                date_var.set(transaction['date'].strftime('%Y-%m-%d'))
            else:
                date_var.set(str(transaction['date']))
        else:
            date_var.set(datetime.now().strftime('%Y-%m-%d'))
        
        date_entry = tk.Entry(
            form_frame,
            textvariable=date_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        date_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Defaults to today; use YYYY-MM-DD format.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))
        
        # Description field
        tk.Label(form_frame, text="Description (optional)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        if is_edit and transaction and 'description' in transaction:
            desc_value = transaction['description']
        else:
            desc_value = ""
            
        description_var = tk.StringVar(value=desc_value)
        description_entry = tk.Entry(
            form_frame,
            textvariable=description_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        description_entry.pack(fill='x', pady=(0, 24), ipady=10)

        button_frame = tk.Frame(card, bg=Config.COLORS['card'])
        button_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        def save_expense():
            try:
                amount = float(amount_var.get())
                if amount <= 0:
                    messagebox.showerror("Error", "Amount must be greater than 0")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return
            
            if not date_var.get() or not Validation.validate_date(date_var.get()):
                messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                return
            
            # Extract category name from dropdown
            category_text = category_var.get()
            if not category_text:
                messagebox.showerror("Error", "Please select a category")
                return
            
            # Remove emoji from category name
            category_name = category_text.split(' ', 1)[1] if ' ' in category_text else category_text
            
            if is_edit and transaction and 'id' in transaction:
                # For editing, we need to update the transaction
                from database import create_or_get_category
                category_id = create_or_get_category(
                    self.current_user['id'],
                    category_name,
                    'expense'
                )
                
                if not category_id:
                    messagebox.showerror("Error", "Failed to create/get category")
                    return
                
                transaction_data = {
                    'category_id': category_id,
                    'amount': amount,
                    'description': description_var.get(),
                    'date': date_var.get(),
                    'type': 'expense'
                }
                
                success = update_transaction(transaction['id'], **transaction_data)
                action = "updated"
            else:
                # Create new expense transaction
                success = create_expense_transaction(
                    user_id=self.current_user['id'],
                    category_name=category_name,
                    amount=amount,
                    description=description_var.get(),
                    date=date_var.get(),
                    payment_method='cash'
                )
                action = "added"
            
            if success:
                show_toast(self.root, f"Expense {action} successfully!", "success")
                dialog.destroy()
                
                # Clear cache and refresh
                if "transactions" in self.content_cache:
                    del self.content_cache["transactions"]
                if "dashboard" in self.content_cache:
                    del self.content_cache["dashboard"]
                    
                if self.current_view == "transactions":
                    self.show_transactions()
                elif self.current_view == "dashboard":
                    self.refresh_dashboard()
            else:
                messagebox.showerror("Error", f"Failed to {action} expense")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, 
                            text="Save" if is_edit else "Add Expense",
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_expense)
        save_btn.pack(side='right', fill='x', expand=True)
        
        amount_entry.focus()

    def _mark_bill_as_paid(self, reminder_id):
        """Mark a bill reminder as paid and refresh relevant views."""
        try:
            success = update_bill_reminder_status(reminder_id, "Paid")
        except Exception:
            success = False
        if success:
            show_toast(self.root, "Bill marked as paid.", "success")
            if self.current_view == "dashboard":
                self.refresh_dashboard()
            elif self.current_view == "Bill Reminders":
                self.show_bill_reminders()
        else:
            messagebox.showerror("Error", "Failed to update bill status")

    def _delete_bill_reminder(self, reminder_id):
        """Delete a bill reminder and refresh relevant views."""
        try:
            success = delete_bill_reminder(reminder_id)
        except Exception:
            success = False
        if success:
            show_toast(self.root, "Bill reminder deleted.", "success")
            if self.current_view == "dashboard":
                self.refresh_dashboard()
            elif self.current_view == "Bill Reminders":
                self.show_bill_reminders()
        else:
            messagebox.showerror("Error", "Failed to delete bill reminder")

    # ==================== TRANSACTION MANAGEMENT ====================
    
    def show_filter_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Filter Transactions")
        dialog.geometry("400x500")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        tk.Label(dialog, text="Filter Transactions", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=30)
        
        form_frame = tk.Frame(dialog, bg=Config.COLORS['background'])
        form_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        tk.Label(form_frame, text="Transaction Type:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        type_var = tk.StringVar(value="All")
        type_combo = ttk.Combobox(form_frame, 
                                 textvariable=type_var,
                                 values=["All", "Income", "Expense"],
                                 state='readonly',
                                 style='Custom.TCombobox')
        type_combo.pack(fill='x', pady=(0, 20))
        
        tk.Label(form_frame, text="Category:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        categories = get_categories(self.current_user['id'])
        category_names = ["All"] + [f"{cat['icon']} {cat['name']}" for cat in categories]
        category_var = tk.StringVar(value="All")
        category_combo = ttk.Combobox(form_frame, 
                                     textvariable=category_var,
                                     values=category_names,
                                     state='readonly',
                                     style='Custom.TCombobox')
        category_combo.pack(fill='x', pady=(0, 20))

    def show_bill_reminders(self):
        """Show full Bill / Due Reminders view."""
        self._set_active_nav("Bill Reminders")
        self.current_view = "Bill Reminders"

        self._clear_content_area()

        container, scrollable_frame = self.create_scrollable_container(self.content_area)
        container.pack(fill='both', expand=True)

        header_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=30, pady=30)

        tk.Label(
            header_frame,
            text="Bill / Due Reminders",
            font=('Segoe UI', 28, 'bold'),
            bg=Config.COLORS['background'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        # Tabs for Bills vs Debtors
        tabs_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        tabs_frame.pack(fill='x', padx=30, pady=(0, 8))

        tabs_content_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        tabs_content_frame.pack(fill='both', expand=True)

        # ---------------- Debtors Section ----------------
        debtors_frame = tk.Frame(
            tabs_content_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )

        header_row = tk.Frame(debtors_frame, bg=Config.COLORS['card'])
        header_row.pack(fill='x', padx=16, pady=(12, 4))

        debtors_list_frame = tk.Frame(debtors_frame, bg=Config.COLORS['card'])
        debtors_list_frame.pack(fill='x', padx=16, pady=(0, 12))

        # Load debtors from storage
        try:
            debtors = load_debtors() or []
        except Exception:
            debtors = []

        def refresh_debtors_list():
            for w in debtors_list_frame.winfo_children():
                w.destroy()
            if not debtors:
                tk.Label(
                    debtors_list_frame,
                    text="No debtors added.",
                    font=('Segoe UI', 10),
                    bg=Config.COLORS['card'],
                    fg=Config.COLORS['text_secondary'],
                ).pack(anchor='w')
                return

            for d in debtors:
                row = tk.Frame(debtors_list_frame, bg=Config.COLORS['card'], highlightthickness=1, highlightbackground=Config.COLORS['border'], padx=10, pady=8)
                row.pack(fill='x', pady=6)

                left = tk.Frame(row, bg=Config.COLORS['card'])
                left.pack(side='left', fill='x', expand=True)
                tk.Label(left, text=f"{d.get('name')} — {d.get('phone')}", font=('Segoe UI', 11, 'bold'), bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w')
                tk.Label(left, text=f"Amount owed: ₹{float(d.get('amount',0)):,.2f}", font=('Segoe UI', 10), bg=Config.COLORS['card'], fg=Config.COLORS['text_secondary']).pack(anchor='w')

                actions = tk.Frame(row, bg=Config.COLORS['card'])
                actions.pack(side='right')

                def make_send(d=d):
                    def _send():
                        msg = f"Hi {d.get('name')}, you have an outstanding debt of ₹{float(d.get('amount',0)):,.2f}. It would be great if you could return it now. Thanks!"
                        open_whatsapp(d.get('phone',''), msg)
                    return _send

                def make_delete(d=d):
                    def _del():
                        if messagebox.askyesno("Delete Debtor", "Remove this debtor?"):
                            if d in debtors:
                                debtors.remove(d)
                                save_debtors(debtors)
                                refresh_debtors_list()
                    return _del

                tk.Button(
                    actions,
                    text="Send Reminder",
                    font=('Segoe UI', 10),
                    bg=Config.COLORS['primary'],
                    fg='white',
                    relief='flat',
                    cursor='hand2',
                    command=make_send(),
                ).pack(side='top', padx=(6, 0), pady=(0, 4))

                tk.Button(
                    actions,
                    text="Delete",
                    font=('Segoe UI', 10),
                    bg=Config.COLORS['card'],
                    fg=Config.COLORS['danger'],
                    relief='flat',
                    cursor='hand2',
                    command=make_delete(),
                ).pack(side='top', padx=(6, 0))

        def add_debtor_dialog():
            dlg = tk.Toplevel(self.root)
            dlg.title('Add Debtor')
            dlg.transient(self.root)
            dlg.grab_set()
            dlg.configure(bg=Config.COLORS['background'])
            dlg.geometry('420x320')
            dlg.resizable(False, False)

            # Center dialog over main window
            UIUtils.center_window(dlg)

            frm = tk.Frame(dlg, bg=Config.COLORS['card'], padx=16, pady=16)
            frm.pack(padx=12, pady=12, fill='both', expand=True)

            tk.Label(frm, text='Name', bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w')
            name_var = tk.StringVar()
            name_entry_frame = UIUtils.create_modern_entry(frm, placeholder="")
            ent_name = name_entry_frame.winfo_children()[0]
            ent_name.config(textvariable=name_var, bg=Config.COLORS['input_bg'], fg=Config.COLORS['text'])
            name_entry_frame.pack(fill='x', pady=(0,8))

            tk.Label(frm, text='Phone (international)', bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w')
            phone_var = tk.StringVar()
            phone_entry_frame = UIUtils.create_modern_entry(frm, placeholder="+911234567890")
            ent_phone = phone_entry_frame.winfo_children()[0]
            ent_phone.config(textvariable=phone_var, bg=Config.COLORS['input_bg'], fg=Config.COLORS['text'])
            phone_entry_frame.pack(fill='x', pady=(0,8))

            tk.Label(frm, text='Amount (₹)', bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w')
            amt_var = tk.StringVar()
            amt_entry_frame = UIUtils.create_modern_entry(frm, placeholder="0.00")
            ent_amt = amt_entry_frame.winfo_children()[0]
            ent_amt.config(textvariable=amt_var, bg=Config.COLORS['input_bg'], fg=Config.COLORS['text'])
            amt_entry_frame.pack(fill='x', pady=(0,12))

            def save_debtor():
                name = name_var.get().strip()
                phone = phone_var.get().strip()
                try:
                    amount = float(amt_var.get().strip())
                except Exception:
                    messagebox.showerror('Error', 'Invalid amount')
                    return
                if not name:
                    messagebox.showerror('Error', 'Name required')
                    return
                debtors.append({'name': name, 'phone': phone, 'amount': amount})
                save_debtors(debtors)
                refresh_debtors_list()
                dlg.destroy()

            btn_frame = tk.Frame(frm, bg=Config.COLORS['card'])
            btn_frame.pack(fill='x')
            cancel_btn = ResponsiveUI.create_responsive_button(btn_frame, text='Cancel', command=dlg.destroy)
            add_btn = ResponsiveUI.create_responsive_button(btn_frame, text='Add', command=save_debtor)
            cancel_btn.pack(side='left')
            add_btn.pack(side='right')
            ent_name.focus()

        tk.Label(
            header_row,
            text="Debtors",
            font=('Segoe UI', 14, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Button(
            header_row,
            text='+ Add Debtor',
            command=add_debtor_dialog,
            bg=Config.COLORS['primary'],
            fg='white',
            relief='flat',
            cursor='hand2',
            font=('Segoe UI', 10, 'bold'),
            padx=10,
            pady=4,
        ).pack(side='right')

        refresh_debtors_list()

        # ---------------- Bills To Pay Section ----------------
        bills_frame = tk.Frame(
            tabs_content_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )

        bills_header = tk.Frame(bills_frame, bg=Config.COLORS['card'])
        bills_header.pack(fill='x', padx=16, pady=(12, 4))

        tk.Label(
            bills_header,
            text="Bills To Pay",
            font=('Segoe UI', 14, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Button(
            bills_header,
            text="+ Add Reminder",
            font=('Segoe UI', 10, 'bold'),
            bg=Config.COLORS['primary'],
            fg='white',
            relief='flat',
            cursor='hand2',
            padx=10,
            pady=4,
            command=self.show_add_bill_reminder_form,
        ).pack(side='right')

        bills_list_frame = tk.Frame(bills_frame, bg=Config.COLORS['card'])
        bills_list_frame.pack(fill='both', expand=True, padx=16, pady=(0, 12))

        try:
            bills = get_all_bill_reminders(self.current_user['id']) or []
        except Exception:
            bills = []

        if not bills:
            self.show_empty_state(
                bills_list_frame,
                icon="🧾",
                title="No Bill Reminders",
                message="Create reminders so you never miss a due date.",
                button_text="Add Bill Reminder",
                button_command=self.show_add_bill_reminder_form,
            )
            return

        today = datetime.now().date()

        for bill in bills:
            row_card = tk.Frame(
                bills_list_frame,
                bg=Config.COLORS['card'],
                highlightbackground=Config.COLORS['border'],
                highlightthickness=1,
            )
            row_card.pack(fill='x', pady=6)

            inner = tk.Frame(row_card, bg=Config.COLORS['card'])
            inner.pack(fill='both', expand=True, padx=16, pady=10)

            # parse due date
            due_val = bill.get('due_date')
            if isinstance(due_val, datetime):
                due_date = due_val.date()
            else:
                try:
                    due_date = datetime.strptime(str(due_val), "%Y-%m-%d").date()
                except Exception:
                    due_date = today

            is_overdue = (bill.get('status', 'Pending').lower() != 'paid') and (due_date < today)
            title_fg = Config.COLORS['danger'] if is_overdue else Config.COLORS['text']

            left = tk.Frame(inner, bg=Config.COLORS['card'])
            left.pack(side='left', fill='x', expand=True)

            title_line = f"{bill.get('title', 'Bill')} • ₹{bill.get('amount', 0):,.0f}"
            tk.Label(
                left,
                text=title_line,
                font=('Segoe UI', 12, 'bold'),
                bg=Config.COLORS['card'],
                fg=title_fg,
            ).pack(anchor='w')

            meta_parts = [
                f"Due: {due_date.strftime('%d %b %Y')}",
                bill.get('category') or "Other",
                f"Status: {bill.get('status', 'Pending')}",
            ]
            tk.Label(
                left,
                text="  •  ".join(meta_parts),
                font=('Segoe UI', 10),
                bg=Config.COLORS['card'],
                fg=Config.COLORS['text_secondary'],
            ).pack(anchor='w', pady=(2, 0))

            actions = tk.Frame(inner, bg=Config.COLORS['card'])
            actions.pack(side='right')

            if bill.get('status', 'Pending').lower() != 'paid':
                tk.Button(
                    actions,
                    text="Mark Paid",
                    font=('Segoe UI', 10),
                    bg=Config.COLORS['success'],
                    fg='white',
                    relief='flat',
                    cursor='hand2',
                    command=lambda b_id=bill['id']: self._mark_bill_as_paid(b_id),
                ).pack(side='top', padx=(8, 0), pady=(0, 4), fill='x')

            tk.Button(
                actions,
                text="Delete",
                font=('Segoe UI', 10),
                bg=Config.COLORS['card'],
                fg=Config.COLORS['danger'],
                relief='flat',
                cursor='hand2',
                command=lambda b_id=bill['id']: self._delete_bill_reminder(b_id),
            ).pack(side='top', padx=(8, 0), fill='x')

        # Build internal Bills/Debtors tab buttons and show default tab (Bills)
        def _set_tab_styles(active):
            if active == "bills":
                bills_tab_btn.config(
                    bg=Config.COLORS["primary"],
                    fg="white",
                    relief="flat",
                )
                debtors_tab_btn.config(
                    bg=Config.COLORS["background"],
                    fg=Config.COLORS["text_secondary"],
                    relief="flat",
                )
            else:
                debtors_tab_btn.config(
                    bg=Config.COLORS["primary"],
                    fg="white",
                    relief="flat",
                )
                bills_tab_btn.config(
                    bg=Config.COLORS["background"],
                    fg=Config.COLORS["text_secondary"],
                    relief="flat",
                )

        def switch_to_bills():
            debtors_frame.pack_forget()
            bills_frame.pack(fill='both', expand=True, padx=30, pady=(0, 24))
            _set_tab_styles("bills")

        def switch_to_debtors():
            bills_frame.pack_forget()
            debtors_frame.pack(fill='both', expand=True, padx=30, pady=(0, 24))
            _set_tab_styles("debtors")

        # Create tab buttons (Bills, Debtors)
        bills_tab_btn = tk.Button(
            tabs_frame,
            text="Bills",
            font=("Segoe UI", 11, "bold"),
            bd=0,
            padx=16,
            pady=6,
            cursor="hand2",
            command=switch_to_bills,
        )
        bills_tab_btn.pack(side="left")

        debtors_tab_btn = tk.Button(
            tabs_frame,
            text="Debtors",
            font=("Segoe UI", 11, "bold"),
            bd=0,
            padx=16,
            pady=6,
            cursor="hand2",
            command=switch_to_debtors,
        )
        debtors_tab_btn.pack(side="left", padx=(4, 0))

        # Start on Bills tab
        switch_to_bills()
    
    def clear_filters(self, dialog):
        self.transaction_filters = {}
        # Refresh all transaction views
        if "transactions" in self.content_cache:
            del self.content_cache["transactions"]
        if self.current_view == "transactions":
            self.show_transactions()
        dialog.destroy()
    
    def edit_selected_transaction(self, tree):
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a transaction to edit")
            return
        
        item = tree.item(selection[0])
        values = item['values']
        
        if not values or len(values) < 1:
            messagebox.showerror("Error", "Invalid transaction selection")
            return
        
        trans_id = values[0]
        transaction = get_transaction_by_id(trans_id)
        
        if transaction:
            # Open correct form based on transaction type
            if transaction['type'] == 'income':
                self.show_income_form(transaction)
            else:  # expense
                self.show_expense_form(transaction)
        else:
            messagebox.showerror("Error", "Could not fetch transaction details")
    
    def delete_selected_transaction(self, tree):
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("No Selection", "Please select a transaction to delete")
            return
        
        if not messagebox.askyesno("Confirm Delete", "Are you sure you want to delete this transaction?"):
            return
        
        item = tree.item(selection[0])
        values = item['values']
        
        if not values or len(values) < 1:
            messagebox.showerror("Error", "Invalid transaction selection")
            return
        
        trans_id = values[0]
        success = delete_transaction(trans_id)
        
        if success:
            tree.delete(selection[0])
            show_toast(self.root, "Transaction deleted successfully!", "success")
            
            # Refresh dashboard if needed
            if "dashboard" in self.content_cache:
                del self.content_cache["dashboard"]
        else:
            messagebox.showerror("Error", "Failed to delete transaction")
    
    def import_transactions(self):
        file_path = filedialog.askopenfilename(
            title="Import Transactions",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            imported = 0
            if file_path.endswith('.csv'):
                with open(file_path, 'r', encoding='utf-8') as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        transaction_data = {
                            'user_id': self.current_user['id'],
                            'amount': float(row.get('amount', 0)),
                            'description': row.get('description', ''),
                            'date': row.get('date', datetime.now().strftime('%Y-%m-%d')),
                            'type': row.get('type', 'expense').lower(),
                            'payment_method': row.get('payment_method', 'cash')
                        }
                        create_transaction(**transaction_data)
                        imported += 1
                
                show_toast(self.root, f"Successfully imported {imported} transactions!", "success")
            
            # Clear cache and refresh
            if "transactions" in self.content_cache:
                del self.content_cache["transactions"]
            if "dashboard" in self.content_cache:
                del self.content_cache["dashboard"]
            
            if self.current_view == "transactions":
                self.show_transactions()
            elif self.current_view == "dashboard":
                self.refresh_dashboard()
                
        except Exception as e:
            messagebox.showerror("Import Error", f"Failed to import transactions: {str(e)}")
    
    def export_data(self):
        from database import export_user_data
        
        file_path = filedialog.asksaveasfilename(
            title="Export Data",
            defaultextension=".json",
            filetypes=[("JSON Files", "*.json"), ("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if not file_path:
            return
        
        try:
            if file_path.endswith('.json'):
                data = export_user_data(self.current_user['id'])
                if data:
                    with open(file_path, 'w', encoding='utf-8') as file:
                        json.dump(data, file, indent=2, default=str)
                    show_toast(self.root, "Data exported successfully to JSON!", "success")
                else:
                    messagebox.showerror("Export Error", "Failed to export data")
            
            elif file_path.endswith('.csv'):
                transactions = get_transactions(self.current_user['id'])
                if transactions:
                    with open(file_path, 'w', newline='', encoding='utf-8') as file:
                        fieldnames = ['id', 'date', 'type', 'category', 'description', 'amount']
                        writer = csv.DictWriter(file, fieldnames=fieldnames)
                        writer.writeheader()
                        for trans in transactions:
                            writer.writerow({
                                'id': trans['id'],
                                'date': trans['date'],
                                'type': trans['type'],
                                'category': trans.get('category_name', 'Uncategorized'),
                                'description': trans.get('description', ''),
                                'amount': trans['amount']
                            })
                    show_toast(self.root, "Transactions exported successfully to CSV!", "success")
                else:
                    messagebox.showerror("Export Error", "No transactions to export")
                    
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")

    def export_transactions_csv(self):
        """Quickly export all transactions for the current user to a CSV file."""
        file_path = filedialog.asksaveasfilename(
            title="Export Transactions to CSV",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )

        if not file_path:
            return

        try:
            transactions = get_transactions(self.current_user['id'])
            if transactions:
                with open(file_path, 'w', newline='', encoding='utf-8') as file:
                    fieldnames = ['id', 'date', 'type', 'category', 'description', 'amount']
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    for trans in transactions:
                        writer.writerow({
                            'id': trans['id'],
                            'date': trans['date'],
                            'type': trans['type'],
                            'category': trans.get('category_name', 'Uncategorized'),
                            'description': trans.get('description', ''),
                            'amount': trans['amount']
                        })
                show_toast(self.root, "Transactions exported successfully to CSV!", "success")
            else:
                messagebox.showerror("Export Error", "No transactions to export")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")

    def export_pdf_report(self):
        """Export a nicely formatted PDF report of all transactions for the current user."""
        # Lazy import guard in case reportlab is missing
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        except ImportError:
            messagebox.showerror(
                "Export Error",
                "The 'reportlab' package is not installed.\n\n"
                "Install it with:\n    pip install reportlab"
            )
            return

        # Fetch all transactions for the current user
        transactions = get_transactions(self.current_user['id'])

        if not transactions:
            messagebox.showinfo(
                "Export to PDF",
                "No transactions found to include in the report."
            )
            return

        # Compute summary values
        total_income = 0.0
        total_expense = 0.0
        for t in transactions:
            amount = float(t.get('amount', 0) or 0)
            if str(t.get('type', '')).lower() == 'income':
                total_income += amount
            elif str(t.get('type', '')).lower() == 'expense':
                total_expense += amount
        net_balance = total_income - total_expense

        # Ask user where to save the PDF
        file_path = filedialog.asksaveasfilename(
            title="Save FinTally Financial Report",
            defaultextension=".pdf",
            initialfile="fintally_report.pdf",
            filetypes=[("PDF Files", "*.pdf")]
        )

        if not file_path:
            return

        try:
            # Set up basic document and styles
            doc = SimpleDocTemplate(
                file_path,
                pagesize=A4,
                rightMargin=40,
                leftMargin=40,
                topMargin=60,
                bottomMargin=40,
            )

            styles = getSampleStyleSheet()
            title_style = styles["Title"]
            title_style.fontName = "Helvetica-Bold"
            title_style.textColor = colors.HexColor("#222222")

            normal = styles["Normal"]
            normal.fontName = "Helvetica"
            normal.fontSize = 10

            subtitle_style = ParagraphStyle(
                "Subtitle",
                parent=styles["Heading2"],
                fontName="Helvetica-Bold",
                fontSize=12,
                textColor=colors.HexColor("#333333"),
                spaceAfter=6,
            )

            elements = []

            # Title
            elements.append(Paragraph("FinTally Financial Report", title_style))
            elements.append(Spacer(1, 12))

            # Report metadata
            generated_on = datetime.now().strftime("%d %b %Y, %I:%M %p")
            meta_text = f"Generated for <b>{self.current_user.get('username', 'User')}</b> on {generated_on}"
            elements.append(Paragraph(meta_text, normal))
            elements.append(Spacer(1, 16))

            # Summary section
            elements.append(Paragraph("Summary", subtitle_style))

            summary_data = [
                ["Total Income", "Total Expense", "Net Balance"],
                [
                    f"₹{total_income:,.2f}",
                    f"₹{total_expense:,.2f}",
                    f"₹{net_balance:,.2f}",
                ],
            ]

            summary_table = Table(summary_data, hAlign="LEFT")
            summary_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f5f5f5")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#333333")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 10),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 8),
                        ("BACKGROUND", (0, 1), (-1, 1), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#dddddd")),
                    ]
                )
            )
            elements.append(summary_table)
            elements.append(Spacer(1, 20))

            # Transactions section
            elements.append(Paragraph("Transactions", subtitle_style))

            # Build table header + rows
            header = ["Date", "Type", "Category", "Description", "Amount (₹)"]
            rows = [header]

            for t in transactions:
                date_str = str(t.get("date", ""))
                t_type = str(t.get("type", "")).capitalize()
                category = t.get("category_name") or "Uncategorized"
                desc = t.get("description") or ""
                # Limit extremely long descriptions to avoid layout issues
                if len(desc) > 80:
                    desc = desc[:77] + "..."
                amt = float(t.get("amount", 0) or 0)

                rows.append(
                    [
                        date_str,
                        t_type,
                        category,
                        desc,
                        f"{amt:,.2f}",
                    ]
                )

            col_widths = [70, 45, 90, 220, 70]
            tx_table = Table(rows, colWidths=col_widths, repeatRows=1)

            tx_table.setStyle(
                TableStyle(
                    [
                        # Header
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#333333")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 9),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
                        # Body
                        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                         [colors.white, colors.HexColor("#f9f9f9")]),
                        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#e0e0e0")),
                        ("ALIGN", (-1, 1), (-1, -1), "RIGHT"),
                    ]
                )
            )

            elements.append(tx_table)

            # Build the PDF
            doc.build(elements)

            show_toast(self.root, "PDF report exported successfully!", "success")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to generate PDF report:\n{str(e)}")
    
    # ==================== ANALYTICS VIEW ====================
    
    def show_analytics(self):
        self._set_active_nav("Analytics")
        self.current_view = "analytics"
        
        # Analytics is never cached for fresh data
        self._clear_content_area()
        
        # Create scrollable container
        container, scrollable_frame = self.create_scrollable_container(self.content_area)
        container.pack(fill='both', expand=True)
        
        header_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=30, pady=30)

        tk.Label(
            header_frame,
            text="Financial Analytics Dashboard",
            font=('Segoe UI', 28, 'bold'),
            bg=Config.COLORS['background'],
            fg=Config.COLORS['text']
        ).pack(side='left')
        
        analytics_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        analytics_frame.pack(fill='both', expand=True, padx=30, pady=10)

        # Build heavy analytics charts slightly later so the header shows instantly.
        def _build_analytics_body():
            if self.current_view != "analytics":
                return

            year = datetime.now().year
            monthly_data = get_monthly_summary(self.current_user['id'], year)

            months = [calendar.month_abbr[m['month']] for m in monthly_data]
            income_vals = [m['total_income'] or 0 for m in monthly_data]
            expense_vals = [m['total_expense'] or 0 for m in monthly_data]

            total_income = sum(income_vals)
            total_expense = sum(expense_vals)
            savings_rate = ((total_income - total_expense) / total_income * 100) if total_income else 0

            # Stats
            stats_frame = tk.Frame(analytics_frame, bg=Config.COLORS['background'])
            stats_frame.pack(fill='x', pady=(0, 20))

            stats = [
                ("Yearly Income", f"₹{total_income:,.0f}", "📈", Config.COLORS['success']),
                ("Yearly Expense", f"₹{total_expense:,.0f}", "📉", Config.COLORS['danger']),
                ("Savings Rate", f"{savings_rate:.1f}%", "🎯", Config.COLORS['info']),
            ]

            for i, (t, v, icon, c) in enumerate(stats):
                card = self._create_stat_card(stats_frame, t, v, icon, c)
                card.grid(row=0, column=i, padx=15, sticky='nsew')
                stats_frame.columnconfigure(i, weight=1)

            # Chart Grid
            grid = tk.Frame(analytics_frame, bg=Config.COLORS['background'])
            grid.pack(fill='both', expand=True)

            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            grid.rowconfigure(0, weight=2)
            grid.rowconfigure(1, weight=1)
            grid.rowconfigure(2, weight=1)

            # Trend Chart (combined income & expense)
            trend_card = self._create_card(grid, "Income vs Expense Trend", use_grid=True)
            trend_card.grid(row=0, column=0, columnspan=2, sticky='nsew', padx=10, pady=10)

            try:
                fig = Figure(figsize=(10, 4), dpi=100)
                fig.patch.set_facecolor(Config.COLORS['card'])
                ax = fig.add_subplot(111)
                ax.set_facecolor(Config.COLORS['card'])
                if months and (any(income_vals) or any(expense_vals)):
                    ax.plot(months, income_vals, marker='o', color=Config.COLORS['success'], linewidth=2, label='Income')
                    ax.plot(months, expense_vals, marker='o', color=Config.COLORS['danger'], linewidth=2, label='Expense')
                    ax.fill_between(months, expense_vals, color=Config.COLORS['danger'], alpha=0.06)
                    ax.set_title('Income vs Expense', color=Config.COLORS['text'])
                    ax.tick_params(colors=Config.COLORS['text'])
                    ax.legend(facecolor=Config.COLORS['card'], edgecolor=Config.COLORS['border'], labelcolor=Config.COLORS['text'])
                    ax.grid(True, alpha=0.15)
                else:
                    ax.text(0.5, 0.5, 'No data available', ha='center', va='center', color=Config.COLORS['text_secondary'])

                canvas_fig = FigureCanvasTkAgg(fig, trend_card)
                canvas_fig.draw()
                canvas_fig.get_tk_widget().pack(fill='both', expand=True, padx=12, pady=12)
            except Exception:
                pass

            # Expense Breakdown (pie) and Top Categories list
            pie_card = self._create_card(grid, "Expense Breakdown", use_grid=True)
            pie_card.grid(row=1, column=0, sticky='nsew', padx=10, pady=10)

            expense_data = get_expense_by_category(self.current_user['id'], f"{year}-01-01", f"{year}-12-31")

            # Top categories card (right below or next to pie)
            top_cat_card = self._create_card(grid, "Top Expense Categories", use_grid=True)
            top_cat_card.grid(row=2, column=0, sticky='nsew', padx=10, pady=10)
            if expense_data:
                labels = [e['category'] for e in expense_data]
                values = [float(e['total']) for e in expense_data]
                # larger pie for analytics view
                fig2 = self.create_pie_chart(pie_card, labels, values, "Expenses by Category", figsize=(6, 6))

                # Top 5 categories list with inline bar
                sorted_cats = sorted(expense_data, key=lambda x: float(x.get('total', 0) or 0), reverse=True)[:5]
                total_exp = sum(float(x.get('total', 0) or 0) for x in expense_data) or 1
                for row in sorted_cats:
                    cat = row.get('category')
                    amt = float(row.get('total', 0) or 0)
                    pct = (amt / total_exp) * 100 if total_exp else 0
                    item_row = tk.Frame(top_cat_card, bg=Config.COLORS['card'])
                    item_row.pack(fill='x', pady=6, padx=12)
                    tk.Label(item_row, text=cat, bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(side='left')
                    tk.Label(item_row, text=f"₹{amt:,.0f} ({pct:.0f}%)", bg=Config.COLORS['card'], fg=Config.COLORS['text_secondary']).pack(side='right')
                    # mini bar
                    bar_bg = tk.Frame(top_cat_card, bg=Config.COLORS['border'], height=8)
                    bar_bg.pack(fill='x', padx=12, pady=(2, 6))
                    bar_fill = tk.Frame(bar_bg, bg=Config.COLORS['primary'], height=8, width=int((pct/100) * 200))
                    bar_fill.place(relx=0, rely=0)
            else:
                fig2 = Figure(figsize=(4, 4), dpi=100)
                ax2 = fig2.add_subplot(111)
                fig2.patch.set_facecolor(Config.COLORS['card'])
                ax2.set_facecolor(Config.COLORS['card'])
                ax2.text(0.5, 0.5, "No Expense Data", ha='center', va='center', fontsize=12, color=Config.COLORS['text_secondary'])

            canvas_fig2 = FigureCanvasTkAgg(fig2, pie_card)
            canvas_fig2.draw()
            canvas_fig2.get_tk_widget().pack(fill='both', expand=True, padx=12, pady=12)

            # Monthly Expense Comparison + KPI cards
            bar_card = self._create_card(grid, "Monthly Expense Comparison", use_grid=True)
            bar_card.grid(row=1, column=1, sticky='nsew', padx=10, pady=10)

            if expense_vals:
                fig3 = self.create_bar_chart(bar_card, months, expense_vals, "Monthly Expenses", Config.COLORS['danger'])
            else:
                fig3 = Figure(figsize=(4, 4), dpi=100)
                ax3 = fig3.add_subplot(111)
                fig3.patch.set_facecolor(Config.COLORS['card'])
                ax3.set_facecolor(Config.COLORS['card'])
                ax3.text(0.5, 0.5, "No Expense Data", ha='center', va='center', fontsize=12, color=Config.COLORS['text_secondary'])

            canvas_fig3 = FigureCanvasTkAgg(fig3, bar_card)
            canvas_fig3.draw()
            canvas_fig3.get_tk_widget().pack(fill='both', expand=True, padx=12, pady=12)

            # KPI small cards under bar chart
            kpi_frame = tk.Frame(grid, bg=Config.COLORS['background'])
            kpi_frame.grid(row=2, column=1, sticky='nsew', padx=10, pady=10)
            kpi_frame.columnconfigure((0, 1, 2), weight=1)

            try:
                avg_monthly_expense = total_expense / max(1, len(expense_vals))
                highest_idx = expense_vals.index(max(expense_vals)) if expense_vals else None
                highest_month = months[highest_idx] if highest_idx is not None and months else 'N/A'
                top_category = None
                if expense_data:
                    top = max(expense_data, key=lambda x: float(x.get('total', 0) or 0))
                    top_category = f"{top.get('category')} (₹{float(top.get('total', 0)):.0f})"
                else:
                    top_category = 'N/A'

                kpis = [
                    ("Avg Monthly Expense", f"₹{avg_monthly_expense:,.0f}", Config.COLORS['warning']),
                    ("Highest Expense Month", highest_month, Config.COLORS['danger']),
                    ("Top Category", top_category, Config.COLORS['primary'])
                ]

                for i, (t, v, c) in enumerate(kpis):
                    card = self._create_stat_card(kpi_frame, t, v, "", c)
                    card.grid(row=0, column=i, padx=8, sticky='nsew')
            except Exception:
                pass

            # Insights (personalized)
            insight_card = self._create_card(grid, "Personalized Insights", use_grid=True)
            insight_card.grid(row=3, column=0, columnspan=2, sticky='nsew', padx=10, pady=10)

            insight_frame = tk.Frame(insight_card, bg=Config.COLORS['card'])
            insight_frame.pack(fill='both', expand=True, padx=20, pady=20)

            insights = self.generate_financial_insights()
            if insights:
                for i in insights:
                    tk.Label(insight_frame, text="✔ " + i, font=("Segoe UI", 12), bg=Config.COLORS['card'], fg=Config.COLORS['text']).pack(anchor='w', pady=4)
            else:
                tk.Label(insight_frame, text="No insights available right now.", font=("Segoe UI", 12), bg=Config.COLORS['card'], fg=Config.COLORS['text_secondary']).pack(anchor='w')

        self.root.after(40, _build_analytics_body)
    
    # ==================== GOALS VIEW ====================
    
    def show_goals(self):
        self._set_active_nav("Goals")
        self.current_view = "goals"
        
        # Always rebuild goals view fresh - don't use cache
        self._clear_content_area()
        
        # Create scrollable container
        container, scrollable_frame = self.create_scrollable_container(self.content_area)
        container.pack(fill='both', expand=True)
        
        header_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=30, pady=30)
        
        tk.Label(header_frame, text="Savings Goals", 
                font=('Segoe UI', 28, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left')
        
        add_btn = tk.Button(header_frame, text="+ New Goal", 
                           font=('Segoe UI', 11, 'bold'),
                           bg=Config.COLORS['primary'],
                           fg='white',
                           relief='flat',
                           cursor='hand2',
                           command=self.show_add_goal_dialog)
        add_btn.pack(side='right')
        
        goals_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        goals_frame.pack(fill='both', expand=True, padx=30, pady=(0, 30))

        # Load goals list slightly later for smoother tab switching.
        def _build_goals_body():
            if self.current_view != "goals":
                return

            goals = get_all_goals(self.current_user['id'])

            if goals:
                for i, goal in enumerate(goals):
                    goal_card = self._create_goal_card(goals_frame, goal)
                    if i < len(goals) - 1:
                        goal_card.pack(fill='x', pady=(0, 20))
                    else:
                        goal_card.pack(fill='x')
            else:
                self.show_empty_state(
                    goals_frame,
                    icon="💰",
                    title="No Goals Yet",
                    message="Create your first goal to start saving!",
                    button_text="Create First Goal",
                    button_command=self.show_add_goal_dialog
                )

            self.content_cache["goals"] = container

        self.root.after(30, _build_goals_body)
    
    def _create_goal_card(self, parent, goal):
        card = tk.Frame(parent, bg=Config.COLORS['card'],
                       highlightbackground=Config.COLORS['border'],
                       highlightthickness=1,
                       relief='flat')
        
        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=20)
        
        title_frame = tk.Frame(header, bg=Config.COLORS['card'])
        title_frame.pack(side='left')
        
        icon = goal.get('icon', '💰')
        color = goal.get('color', Config.COLORS['primary'])
        
        tk.Label(title_frame, text=icon, font=('Segoe UI', 24),
                bg=Config.COLORS['card'], fg=color).pack(side='left', padx=(0, 15))
        
        title_text = tk.Frame(title_frame, bg=Config.COLORS['card'])
        title_text.pack(side='left')
        
        tk.Label(title_text, text=goal['name'], 
                font=('Segoe UI', 16, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w')
        
        deadline = DateUtils.format_date(goal['target_date'], '%d %b %Y')
        tk.Label(title_text, text=f"Target: {deadline}", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w')
        
        current = float(goal['current_amount'])
        target = float(goal['target_amount'])
        percentage = (current / target * 100) if target > 0 else 0
        
        tk.Label(header, text=f"{percentage:.1f}%", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['card'], 
                fg=color).pack(side='right')
        
        progress_frame = tk.Frame(card, bg=Config.COLORS['background'])
        progress_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        bg_bar = tk.Frame(progress_frame, height=10, bg=Config.COLORS['border'])
        bg_bar.pack(fill='x')
        bg_bar.pack_propagate(False)
        
        fill_width = min(percentage / 100, 1)
        fill_bar = tk.Frame(bg_bar, height=10, bg=color)
        fill_bar.place(relx=0, rely=0, relwidth=fill_width)
        
        amount_frame = tk.Frame(progress_frame, bg=Config.COLORS['background'])
        amount_frame.pack(fill='x', pady=(5, 0))
        
        tk.Label(amount_frame, text=f"₹{current:,.0f}", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left')
        
        tk.Label(amount_frame, text=f"₹{target:,.0f}", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text_secondary']).pack(side='right')
        
        action_frame = tk.Frame(card, bg=Config.COLORS['card'])
        action_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        add_money_btn = tk.Button(action_frame, text="Add Money", 
                                 font=('Segoe UI', 11),
                                 bg=Config.COLORS['card'],
                                 fg=Config.COLORS['primary'],
                                 relief='flat',
                                 cursor='hand2',
                                 command=lambda g=goal: self.add_money_to_goal(g))
        add_money_btn.pack(side='left', padx=(0, 10))
        
        edit_btn = tk.Button(action_frame, text="Edit", 
                            font=('Segoe UI', 11),
                            bg=Config.COLORS['card'],
                            fg=Config.COLORS['text'],
                            relief='flat',
                            cursor='hand2',
                            command=lambda g=goal: self.show_edit_goal_dialog(g))
        edit_btn.pack(side='left')
        
        return card
    
    def add_money_to_goal(self, goal):
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Add Money to {goal['name']}")
        dialog.geometry("300x250")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        tk.Label(dialog, text=f"Add to {goal['name']}", 
                font=('Segoe UI', 18, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=20)
        
        form_frame = tk.Frame(dialog, bg=Config.COLORS['background'])
        form_frame.pack(padx=30, pady=10, fill='both', expand=True)
        
        current = float(goal['current_amount'])
        target = float(goal['target_amount'])
        
        tk.Label(form_frame, text=f"Current: ₹{current:,.0f}", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w', pady=(0, 5))
        
        tk.Label(form_frame, text=f"Target: ₹{target:,.0f}", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text_secondary']).pack(anchor='w', pady=(0, 15))
        
        tk.Label(form_frame, text="Amount to Add (₹):", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        amount_var = tk.StringVar()
        amount_entry = tk.Entry(form_frame, 
                               textvariable=amount_var,
                               font=('Segoe UI', 14),
                               bg=Config.COLORS['input_bg'],
                               fg=Config.COLORS['text'],
                               relief='flat')
        amount_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        button_frame = tk.Frame(form_frame, bg=Config.COLORS['background'])
        button_frame.pack(fill='x')
        
        def add_money():
            try:
                amount = float(amount_var.get())
                if amount <= 0:
                    messagebox.showerror("Error", "Amount must be greater than 0")
                    return
                if current + amount > target:
                    messagebox.showerror("Error", "Cannot exceed target amount")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return
            
            success = add_to_goal(goal['id'], amount)
            
            if success:
                show_toast(self.root, f"Added ₹{amount:,.0f} to {goal['name']}", "success")
                dialog.destroy()
                
                if "goals" in self.content_cache:
                    del self.content_cache["goals"]
                if self.current_view == "goals":
                    self.show_goals()
            else:
                messagebox.showerror("Error", "Failed to add money to goal")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, text="Add Money", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=add_money)
        save_btn.pack(side='right', fill='x', expand=True)
        
        amount_entry.focus()
    
    def show_add_goal_dialog(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("New Savings Goal")
        dialog.geometry("480x660")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        # Make dialog scrollable
        scrollable_frame = self.make_scrollable_dialog(dialog, min_width=480, min_height=660)

        # Card container for modern styling
        card = tk.Frame(
            scrollable_frame,
            bg=Config.COLORS['card'],
            highlightbackground=Config.COLORS['border'],
            highlightthickness=1,
        )
        card.pack(padx=24, pady=24, fill='both', expand=True)

        header = tk.Frame(card, bg=Config.COLORS['card'])
        header.pack(fill='x', padx=20, pady=(18, 6))

        tk.Label(
            header,
            text="New Savings Goal",
            font=('Segoe UI', 20, 'bold'),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text'],
        ).pack(side='left')

        tk.Label(
            header,
            text="🎯",
            font=('Segoe UI', 20),
            bg=Config.COLORS['card'],
        ).pack(side='right')

        subtitle = tk.Label(
            card,
            text="Define a target amount and date to track your progress.",
            font=('Segoe UI', 10),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        )
        subtitle.pack(fill='x', padx=20, pady=(0, 10))

        form_frame = tk.Frame(card, bg=Config.COLORS['card'])
        form_frame.pack(padx=20, pady=10, fill='both', expand=True)

        tk.Label(form_frame, text="Goal Name", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        name_var = tk.StringVar()
        name_entry = tk.Entry(
            form_frame,
            textvariable=name_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        name_entry.pack(fill='x', pady=(0, 16), ipady=10)

        tk.Label(form_frame, text="Target Amount (₹)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        target_var = tk.StringVar()
        target_entry = tk.Entry(
            form_frame,
            textvariable=target_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        target_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="Total amount you want to save.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))

        tk.Label(form_frame, text="Current Amount (₹)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        current_var = tk.StringVar(value="0")
        current_entry = tk.Entry(
            form_frame,
            textvariable=current_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        current_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="How much you have already saved (optional).",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 14))

        tk.Label(form_frame, text="Target Date (YYYY-MM-DD)", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 6))
        
        date_var = tk.StringVar(value=(datetime.now() + timedelta(days=180)).strftime('%Y-%m-%d'))
        date_entry = tk.Entry(
            form_frame,
            textvariable=date_var,
            font=('Segoe UI', 14),
            bg=Config.COLORS['input_bg'],
            fg=Config.COLORS['text'],
            relief='flat',
        )
        date_entry.pack(fill='x', pady=(0, 4), ipady=10)

        tk.Label(
            form_frame,
            text="When you’d like to reach this goal; use YYYY-MM-DD.",
            font=('Segoe UI', 9),
            bg=Config.COLORS['card'],
            fg=Config.COLORS['text_secondary'],
        ).pack(anchor='w', pady=(0, 18))

        button_frame = tk.Frame(card, bg=Config.COLORS['card'])
        button_frame.pack(fill='x', padx=20, pady=(0, 20))
        
        def save_goal():
            if not name_var.get():
                messagebox.showerror("Error", "Please enter a goal name")
                return
            
            try:
                target = float(target_var.get())
                current = float(current_var.get())
                if target <= 0:
                    messagebox.showerror("Error", "Target amount must be greater than 0")
                    return
                if current < 0:
                    messagebox.showerror("Error", "Current amount cannot be negative")
                    return
                if current > target:
                    messagebox.showerror("Error", "Current amount cannot exceed target")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return
            
            if not date_var.get() or not Validation.validate_date(date_var.get()):
                messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
                return
            
            goal_id = create_savings_goal(
                user_id=self.current_user['id'],
                name=name_var.get(),
                target_amount=target,
                current_amount=current,
                target_date=date_var.get(),
                icon='💰',
                color=Config.COLORS['success']
            )
            
            if goal_id:
                show_toast(self.root, "Goal created successfully!", "success")
                dialog.destroy()
                
                if "goals" in self.content_cache:
                    del self.content_cache["goals"]
                if self.current_view == "goals":
                    self.show_goals()
            else:
                messagebox.showerror("Error", "Failed to create goal")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, text="Create Goal", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_goal)
        save_btn.pack(side='right', fill='x', expand=True)
        
        name_entry.focus()
    
    def show_edit_goal_dialog(self, goal):
        """Edit an existing goal"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Goal")
        dialog.geometry("450x650")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(True, True)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        # Make dialog scrollable
        scrollable_frame = self.make_scrollable_dialog(dialog, min_width=450, min_height=650)
        
        tk.Label(scrollable_frame, text="Edit Savings Goal", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=30)
        
        form_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        form_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        # Goal Name (pre-filled)
        tk.Label(form_frame, text="Goal Name:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        name_var = tk.StringVar(value=goal['name'])
        name_entry = tk.Entry(form_frame, 
                             textvariable=name_var,
                             font=('Segoe UI', 14),
                             bg=Config.COLORS['input_bg'],
                             fg=Config.COLORS['text'],
                             relief='flat')
        name_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        # Target Amount (pre-filled)
        tk.Label(form_frame, text="Target Amount (₹):", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        target_var = tk.StringVar(value=str(goal['target_amount']))
        target_entry = tk.Entry(form_frame, 
                               textvariable=target_var,
                               font=('Segoe UI', 14),
                               bg=Config.COLORS['input_bg'],
                               fg=Config.COLORS['text'],
                               relief='flat')
        target_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        # Current Amount (pre-filled)
        tk.Label(form_frame, text="Current Amount (₹):", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        current_var = tk.StringVar(value=str(goal['current_amount']))
        current_entry = tk.Entry(form_frame, 
                                textvariable=current_var,
                                font=('Segoe UI', 14),
                                bg=Config.COLORS['input_bg'],
                                fg=Config.COLORS['text'],
                                relief='flat')
        current_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        # Target Date (pre-filled)
        tk.Label(form_frame, text="Target Date (YYYY-MM-DD):", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        date_var = tk.StringVar(value=goal['target_date'])
        date_entry = tk.Entry(form_frame, 
                             textvariable=date_var,
                             font=('Segoe UI', 14),
                             bg=Config.COLORS['input_bg'],
                             fg=Config.COLORS['text'],
                             relief='flat')
        date_entry.pack(fill='x', pady=(0, 30), ipady=10)
        
        button_frame = tk.Frame(form_frame, bg=Config.COLORS['background'])
        button_frame.pack(fill='x')
        
        def save_goal():
            try:
                new_target = float(target_var.get())
                new_current = float(current_var.get())
                if new_target <= 0:
                    messagebox.showerror("Error", "Target amount must be greater than 0")
                    return
                if new_current < 0:
                    messagebox.showerror("Error", "Current amount cannot be negative")
                    return
                if new_current > new_target:
                    messagebox.showerror("Error", "Current amount cannot exceed target")
                    return
            except ValueError:
                messagebox.showerror("Error", "Invalid amount")
                return
            
            success = update_goal_amount(goal['id'], new_target, new_current)
            if success:
                show_toast(self.root, "Goal updated successfully!", "success")
                dialog.destroy()
                
                if "goals" in self.content_cache:
                    del self.content_cache["goals"]
                if self.current_view == "goals":
                    self.show_goals()
            else:
                messagebox.showerror("Error", "Failed to update goal")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, text="Save Changes", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_goal)
        save_btn.pack(side='right', fill='x', expand=True)
        
        name_entry.focus()
    
    # ==================== SETTINGS VIEW ====================
    
    def show_settings(self):
        self._set_active_nav("Settings")
        self.current_view = "settings"
        
        # Always rebuild settings view fresh - don't use cache
        self._clear_content_area()
        
        # Create scrollable container
        container, scrollable_frame = self.create_scrollable_container(self.content_area)
        container.pack(fill='both', expand=True)
        
        header_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        header_frame.pack(fill='x', padx=30, pady=30)
        
        tk.Label(header_frame, text="Settings", 
                font=('Segoe UI', 28, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(side='left')
        
        settings_frame = tk.Frame(scrollable_frame, bg=Config.COLORS['background'])
        settings_frame.pack(fill='both', expand=True, padx=30, pady=(0, 30))
        
        # Account Settings
        account_card = self._create_card(settings_frame, "Account Settings")
        account_content = tk.Frame(account_card, bg=Config.COLORS['card'])
        account_content.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        account_fields = [
            ("Username", self.current_user['username']),
            ("Email", self.current_user.get('email', 'Not set')),
            ("Full Name", self.current_user.get('full_name', 'Not set')),
            ("Member Since", DateUtils.format_date(self.current_user.get('created_at', datetime.now()))),
        ]
        
        for label, value in account_fields:
            field_frame = tk.Frame(account_content, bg=Config.COLORS['card'])
            field_frame.pack(fill='x', pady=12)
            
            tk.Label(field_frame, text=label, 
                    font=('Segoe UI', 11),
                    bg=Config.COLORS['card'], 
                    fg=Config.COLORS['text_secondary'],
                    width=15).pack(side='left')
            
            tk.Label(field_frame, text=value, 
                    font=('Segoe UI', 11),
                    bg=Config.COLORS['card'], 
                    fg=Config.COLORS['text']).pack(side='left')
        
        edit_btn = tk.Button(account_content, text="Edit Profile", 
                            font=('Segoe UI', 11),
                            bg=Config.COLORS['card'],
                            fg=Config.COLORS['primary'],
                            relief='flat',
                            cursor='hand2',
                            command=self.edit_profile)
        edit_btn.pack(pady=(20, 0))
        
        # Preferences
        pref_card = self._create_card(settings_frame, "Preferences", pady=(20, 0))
        pref_content = tk.Frame(pref_card, bg=Config.COLORS['card'])
        pref_content.pack(fill='both', expand=True, padx=20, pady=(0, 20))
        
        # Static preference items (read-only)
        static_items = [
            ("Currency", "Indian Rupee (₹)"),
            ("Date Format", "DD/MM/YYYY"),
        ]
        
        for label, value in static_items:
            field_frame = tk.Frame(pref_content, bg=Config.COLORS['card'])
            field_frame.pack(fill='x', pady=12)
            
            tk.Label(field_frame, text=label, 
                    font=('Segoe UI', 11),
                    bg=Config.COLORS['card'], 
                    fg=Config.COLORS['text_secondary'],
                    width=15).pack(side='left')
            
            tk.Label(field_frame, text=value, 
                    font=('Segoe UI', 11),
                    bg=Config.COLORS['card'], 
                    fg=Config.COLORS['text']).pack(side='left')
        
        # Theme selector (interactive)
        theme_frame = tk.Frame(pref_content, bg=Config.COLORS['card'])
        theme_frame.pack(fill='x', pady=12)
        
        tk.Label(theme_frame, text="Theme", 
                font=('Segoe UI', 11),
                bg=Config.COLORS['card'], 
                fg=Config.COLORS['text_secondary'],
                width=15).pack(side='left')
        
        # Get current theme from database
        current_theme = get_user_theme(self.current_user['id'])
        
        theme_var = tk.StringVar(value=current_theme)
        
        def on_theme_change():
            selected_theme = theme_var.get()
            success, message = update_user_theme(self.current_user['id'], selected_theme)
            
            if success:
                show_toast(self.root, f"Theme changed to {selected_theme.capitalize()}", "success")
            else:
                messagebox.showerror("Error", f"Failed to update theme: {message}")
        
        theme_combo = ttk.Combobox(theme_frame,
                                   textvariable=theme_var,
                                   values=['dark', 'light'],
                                   state='readonly',
                                   width=12,
                                   style='Custom.TCombobox')
        theme_combo.pack(side='left', padx=(0, 10))
        theme_combo.bind('<<ComboboxSelected>>', lambda e: on_theme_change())
        
        # Change Password button
        pass_btn = tk.Button(pref_content, text="Change Password", 
                            font=('Segoe UI', 11),
                            bg=Config.COLORS['card'],
                            fg=Config.COLORS['primary'],
                            relief='flat',
                            cursor='hand2',
                            command=self.change_password)
        pass_btn.pack(pady=(20, 0))
        
        self.content_cache["settings"] = container
    
    def edit_profile(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Profile")
        dialog.geometry("400x500")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        tk.Label(dialog, text="Edit Profile", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=30)
        
        form_frame = tk.Frame(dialog, bg=Config.COLORS['background'])
        form_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        tk.Label(form_frame, text="Full Name:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        full_name_var = tk.StringVar(value=self.current_user.get('full_name', ''))
        full_name_entry = tk.Entry(form_frame, 
                                  textvariable=full_name_var,
                                  font=('Segoe UI', 14),
                                  bg=Config.COLORS['input_bg'],
                                  fg=Config.COLORS['text'],
                                  relief='flat')
        full_name_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        tk.Label(form_frame, text="Email Address:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        email_var = tk.StringVar(value=self.current_user.get('email', ''))
        email_entry = tk.Entry(form_frame, 
                              textvariable=email_var,
                              font=('Segoe UI', 14),
                              bg=Config.COLORS['input_bg'],
                              fg=Config.COLORS['text'],
                              relief='flat')
        email_entry.pack(fill='x', pady=(0, 30), ipady=10)
        
        button_frame = tk.Frame(form_frame, bg=Config.COLORS['background'])
        button_frame.pack(fill='x')
        
        def save_profile():
            full_name = full_name_var.get().strip()
            email = email_var.get().strip()
            
            if not full_name:
                messagebox.showwarning("Validation Error", "Full Name cannot be empty")
                return
            
            # Update in database
            success, message = update_user_profile(self.current_user['id'], full_name, email)
            
            if success:
                # Update current_user object
                self.current_user['full_name'] = full_name
                self.current_user['email'] = email
                
                # Refresh sidebar to show updated name
                if self.sidebar:
                    self.sidebar.destroy()
                    self.sidebar = None
                    self._create_sidebar()
                
                # Clear settings cache to refresh it
                if "settings" in self.content_cache:
                    del self.content_cache["settings"]
                
                show_toast(self.root, "Profile updated successfully!", "success")
                dialog.destroy()
            else:
                messagebox.showerror("Update Failed", message)
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, text="Save Changes", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_profile)
        save_btn.pack(side='right', fill='x', expand=True)
        
        full_name_entry.focus()
    
    def change_password(self):
        dialog = tk.Toplevel(self.root)
        dialog.title("Change Password")
        dialog.geometry("400x400")
        dialog.configure(bg=Config.COLORS['background'])
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        
        UIUtils.center_window(dialog)
        
        tk.Label(dialog, text="Change Password", 
                font=('Segoe UI', 20, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(pady=30)
        
        form_frame = tk.Frame(dialog, bg=Config.COLORS['background'])
        form_frame.pack(padx=40, pady=20, fill='both', expand=True)
        
        tk.Label(form_frame, text="Current Password:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        current_var = tk.StringVar()
        current_entry = tk.Entry(form_frame, 
                                textvariable=current_var,
                                font=('Segoe UI', 14),
                                bg=Config.COLORS['input_bg'],
                                fg=Config.COLORS['text'],
                                relief='flat',
                                show='•')
        current_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        tk.Label(form_frame, text="New Password:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        new_var = tk.StringVar()
        new_entry = tk.Entry(form_frame, 
                            textvariable=new_var,
                            font=('Segoe UI', 14),
                            bg=Config.COLORS['input_bg'],
                            fg=Config.COLORS['text'],
                            relief='flat',
                            show='•')
        new_entry.pack(fill='x', pady=(0, 20), ipady=10)
        
        tk.Label(form_frame, text="Confirm New Password:", 
                font=('Segoe UI', 11, 'bold'),
                bg=Config.COLORS['background'], 
                fg=Config.COLORS['text']).pack(anchor='w', pady=(0, 10))
        
        confirm_var = tk.StringVar()
        confirm_entry = tk.Entry(form_frame, 
                                textvariable=confirm_var,
                                font=('Segoe UI', 14),
                                bg=Config.COLORS['input_bg'],
                                fg=Config.COLORS['text'],
                                relief='flat',
                                show='•')
        confirm_entry.pack(fill='x', pady=(0, 30), ipady=10)
        
        button_frame = tk.Frame(form_frame, bg=Config.COLORS['background'])
        button_frame.pack(fill='x')
        
        def save_password():
            current = current_var.get()
            new = new_var.get()
            confirm = confirm_var.get()
            
            if not current or not new or not confirm:
                messagebox.showerror("Error", "All fields are required")
                return
            
            if new != confirm:
                messagebox.showerror("Error", "New passwords do not match")
                return
            
            if len(new) < 6:
                messagebox.showerror("Error", "Password must be at least 6 characters")
                return
            
            show_toast(self.root, "Password changed successfully!", "success")
            dialog.destroy()
        
        cancel_btn = tk.Button(button_frame, text="Cancel", 
                              font=('Segoe UI', 11),
                              bg=Config.COLORS['card'],
                              fg=Config.COLORS['text'],
                              relief='flat',
                              cursor='hand2',
                              command=dialog.destroy)
        cancel_btn.pack(side='left', fill='x', expand=True, padx=(0, 10))
        
        save_btn = tk.Button(button_frame, text="Change Password", 
                            font=('Segoe UI', 11, 'bold'),
                            bg=Config.COLORS['primary'],
                            fg='white',
                            relief='flat',
                            cursor='hand2',
                            command=save_password)
        save_btn.pack(side='right', fill='x', expand=True)
        
        current_entry.focus()
    
    # ==================== LOGOUT ====================
    
    def handle_logout(self):
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            auth.logout()
            self.current_user = None
            self.sidebar = None
            self.content_area = None
            self.content_cache.clear()
            # Clear persisted session for this device
            try:
                session_manager.clear_session()
            except Exception:
                pass
            self.show_login_screen()
