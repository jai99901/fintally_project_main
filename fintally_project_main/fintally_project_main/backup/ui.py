"""
Main Tkinter UI for FinTally
"""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib
matplotlib.use('TkAgg')

from datetime import datetime
from config import THEME_CONFIG, CURRENCY_SYMBOL, DEFAULT_MONTH_FORMAT, APP_NAME
from auth import auth
from database import (
    get_expenses, add_expense, delete_expense, get_expenses_summary,
    get_categories, add_category, delete_category,
    set_monthly_income, get_monthly_income, get_income_history,
    get_monthly_summary, update_user_theme, update_user_salary,
    get_user_by_username
)
from utils import (
    format_currency, format_percentage, get_current_month_year,
    get_months_list, create_pie_chart, create_bar_chart,
    create_line_chart, embed_chart_in_tk, calculate_savings_rate,
    validate_amount, truncate_text, parse_date, format_date
)

class FinTallyApp:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} - Personal Finance Manager")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)
        
        # Initialize variables
        self.current_month, self.current_month_display = get_current_month_year()
        self.categories = {}
        self.expenses = []
        self.income_history = []
        
        # Load user data
        self.load_user_data()
        
        # Setup UI
        self.setup_ui()
        
    def load_user_data(self):
        """Load user data from database"""
        if auth.is_authenticated():
            user_id = auth.get_user_id()
            self.categories = get_categories(user_id)
            self.expenses = get_expenses(user_id, month=None, year=None)
            self.income_history = get_income_history(user_id)
            
            # Set theme
            self.dark_mode = auth.get_user_theme() == 'dark'
        else:
            self.dark_mode = False
            
        self.apply_theme()
    
    def apply_theme(self):
        """Apply current theme colors"""
        theme_key = 'dark' if self.dark_mode else 'light'
        self.colors = THEME_CONFIG[theme_key]
        
    def setup_ui(self):
        """Setup the main UI"""
        # Apply theme first
        self.apply_theme()
        
        # Configure root window
        self.root.configure(bg=self.colors['bg'])
        
        # Check if user is authenticated
        if not auth.is_authenticated():
            self.show_login_screen()
        else:
            self.show_main_app()
    
    def show_login_screen(self):
        """Show login/registration screen"""
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Center frame
        login_frame = tk.Frame(self.root, bg=self.colors['bg'])
        login_frame.place(relx=0.5, rely=0.5, anchor='center')
        
        # App title
        title_label = tk.Label(
            login_frame,
            text="FinTally",
            font=("Arial", 32, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['accent']
        )
        title_label.pack(pady=(0, 10))
        
        subtitle_label = tk.Label(
            login_frame,
            text="Personal Finance Manager",
            font=("Arial", 14),
            bg=self.colors['bg'],
            fg=self.colors['secondary']
        )
        subtitle_label.pack(pady=(0, 30))
        
        # Notebook for Login/Register
        notebook = ttk.Notebook(login_frame)
        notebook.pack(pady=10)
        
        # Login Tab
        login_tab = tk.Frame(notebook, bg=self.colors['bg'])
        notebook.add(login_tab, text="Login")
        
        self.setup_login_tab(login_tab)
        
        # Register Tab
        register_tab = tk.Frame(notebook, bg=self.colors['bg'])
        notebook.add(register_tab, text="Register")
        
        self.setup_register_tab(register_tab)
    
    def setup_login_tab(self, parent):
        """Setup login form"""
        # Username
        tk.Label(
            parent,
            text="Username:",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(20, 5))
        
        self.login_username = tk.Entry(parent, width=30, font=("Arial", 11))
        self.login_username.pack(pady=(0, 15))
        self.login_username.focus()
        
        # Password
        tk.Label(
            parent,
            text="Password:",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(0, 5))
        
        self.login_password = tk.Entry(parent, width=30, font=("Arial", 11), show="•")
        self.login_password.pack(pady=(0, 20))
        
        # Login button
        login_btn = tk.Button(
            parent,
            text="Login",
            bg=self.colors['accent'],
            fg="white",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            command=self.handle_login
        )
        login_btn.pack(pady=(0, 20))
        
        # Bind Enter key to login
        self.login_password.bind('<Return>', lambda e: self.handle_login())
    
    def setup_register_tab(self, parent):
        """Setup registration form"""
        # Username
        tk.Label(
            parent,
            text="Username:",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(20, 5))
        
        self.register_username = tk.Entry(parent, width=30, font=("Arial", 11))
        self.register_username.pack(pady=(0, 10))
        
        # Email (optional)
        tk.Label(
            parent,
            text="Email (optional):",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(0, 5))
        
        self.register_email = tk.Entry(parent, width=30, font=("Arial", 11))
        self.register_email.pack(pady=(0, 10))
        
        # Password
        tk.Label(
            parent,
            text="Password:",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(0, 5))
        
        self.register_password = tk.Entry(parent, width=30, font=("Arial", 11), show="•")
        self.register_password.pack(pady=(0, 10))
        
        # Confirm Password
        tk.Label(
            parent,
            text="Confirm Password:",
            font=("Arial", 11),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(pady=(0, 5))
        
        self.register_confirm = tk.Entry(parent, width=30, font=("Arial", 11), show="•")
        self.register_confirm.pack(pady=(0, 20))
        
        # Register button
        register_btn = tk.Button(
            parent,
            text="Register",
            bg=self.colors['success'],
            fg="white",
            font=("Arial", 11, "bold"),
            width=20,
            height=2,
            command=self.handle_register
        )
        register_btn.pack(pady=(0, 20))
        
        # Bind Enter key to register
        self.register_confirm.bind('<Return>', lambda e: self.handle_register())
    
    def handle_login(self):
        """Handle login attempt"""
        username = self.login_username.get().strip()
        password = self.login_password.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password")
            return
        
        success, message = auth.login(username, password)
        
        if success:
            messagebox.showinfo("Success", message)
            self.load_user_data()
            self.show_main_app()
        else:
            messagebox.showerror("Error", message)
    
    def handle_register(self):
        """Handle registration attempt"""
        username = self.register_username.get().strip()
        email = self.register_email.get().strip() or None
        password = self.register_password.get()
        confirm = self.register_confirm.get()
        
        if not username or not password:
            messagebox.showerror("Error", "Please enter username and password")
            return
        
        if password != confirm:
            messagebox.showerror("Error", "Passwords do not match")
            return
        
        success, message = auth.register(username, password, email)
        
        if success:
            messagebox.showinfo("Success", message)
            # Auto-login after registration
            auth.login(username, password)
            self.load_user_data()
            self.show_main_app()
        else:
            messagebox.showerror("Error", message)
    
    def show_main_app(self):
        """Show main application after login"""
        # Clear window
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Main container
        self.main_container = tk.Frame(self.root, bg=self.colors['bg'])
        self.main_container.pack(fill='both', expand=True)
        
        # Setup sidebar
        self.setup_sidebar()
        
        # Setup content area
        self.setup_content_area()
        
        # Load initial dashboard
        self.show_dashboard()
    
    def setup_sidebar(self):
        """Setup sidebar navigation"""
        sidebar = tk.Frame(
            self.main_container,
            bg=self.colors['sidebar_bg'],
            width=220
        )
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)
        
        # App logo/title
        title_frame = tk.Frame(sidebar, bg=self.colors['sidebar_bg'])
        title_frame.pack(pady=(20, 30))
        
        logo = tk.Label(
            title_frame,
            text="💰 FinTally",
            font=("Arial", 22, "bold"),
            bg=self.colors['sidebar_bg'],
            fg="white"
        )
        logo.pack()
        
        version = tk.Label(
            title_frame,
            text=f"v{APP_NAME.split()[-1]}",
            font=("Arial", 10),
            bg=self.colors['sidebar_bg'],
            fg=self.colors['sidebar_fg']
        )
        version.pack()
        
        # User info
        user_frame = tk.Frame(sidebar, bg=self.colors['sidebar_bg'])
        user_frame.pack(pady=(0, 20), padx=20, fill='x')
        
        user_label = tk.Label(
            user_frame,
            text=f"👤 {auth.get_username()}",
            font=("Arial", 11, "bold"),
            bg=self.colors['sidebar_bg'],
            fg="white",
            anchor='w'
        )
        user_label.pack(fill='x')
        
        # Navigation buttons
        nav_buttons = [
            ("📊 Dashboard", self.show_dashboard),
            ("💰 Income", self.show_income),
            ("💳 Expenses", self.show_expenses),
            ("📈 Analytics", self.show_analytics),
            ("🏷️ Categories", self.show_categories),
            ("📋 Reports", self.show_reports),
            ("⚙️ Settings", self.show_settings)
        ]
        
        for text, command in nav_buttons:
            btn = tk.Button(
                sidebar,
                text=text,
                font=("Arial", 11),
                bg=self.colors['sidebar_bg'],
                fg=self.colors['sidebar_fg'],
                relief='flat',
                anchor='w',
                padx=20,
                pady=12,
                command=command
            )
            btn.pack(fill='x', pady=2)
            
            # Hover effects
            btn.bind("<Enter>", 
                lambda e, b=btn: b.config(bg=self.colors['accent'], fg='white'))
            btn.bind("<Leave>", 
                lambda e, b=btn: b.config(
                    bg=self.colors['sidebar_bg'], 
                    fg=self.colors['sidebar_fg']))
        
        # Current month
        month_frame = tk.Frame(sidebar, bg=self.colors['sidebar_bg'])
        month_frame.pack(side='bottom', fill='x', pady=20)
        
        month_label = tk.Label(
            month_frame,
            text=self.current_month_display,
            font=("Arial", 12, "bold"),
            bg=self.colors['sidebar_bg'],
            fg=self.colors['accent']
        )
        month_label.pack()
        
        # Logout button
        logout_btn = tk.Button(
            sidebar,
            text="🚪 Logout",
            font=("Arial", 10),
            bg=self.colors['danger'],
            fg="white",
            relief='flat',
            padx=20,
            pady=8,
            command=self.handle_logout
        )
        logout_btn.pack(side='bottom', fill='x', pady=(0, 10), padx=20)
    
    def setup_content_area(self):
        """Setup main content area"""
        self.content_frame = tk.Frame(
            self.main_container,
            bg=self.colors['bg']
        )
        self.content_frame.pack(side='left', fill='both', expand=True, padx=20, pady=20)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.content_frame)
        self.notebook.pack(fill='both', expand=True)
        
        # Create all tabs
        self.dashboard_tab = self.create_dashboard_tab()
        self.income_tab = self.create_income_tab()
        self.expenses_tab = self.create_expenses_tab()
        self.analytics_tab = self.create_analytics_tab()
        self.categories_tab = self.create_categories_tab()
        self.reports_tab = self.create_reports_tab()
        self.settings_tab = self.create_settings_tab()
        
        # Add tabs to notebook
        self.notebook.add(self.dashboard_tab, text="Dashboard")
        self.notebook.add(self.income_tab, text="Income")
        self.notebook.add(self.expenses_tab, text="Expenses")
        self.notebook.add(self.analytics_tab, text="Analytics")
        self.notebook.add(self.categories_tab, text="Categories")
        self.notebook.add(self.reports_tab, text="Reports")
        self.notebook.add(self.settings_tab, text="Settings")
    
    def create_dashboard_tab(self):
        """Create dashboard tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 20))
        
        tk.Label(
            header,
            text="Financial Overview",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Refresh button
        refresh_btn = tk.Button(
            header,
            text="🔄 Refresh",
            bg=self.colors['accent'],
            fg="white",
            font=("Arial", 10),
            padx=10,
            command=self.refresh_dashboard
        )
        refresh_btn.pack(side='right')
        
        # Summary cards
        self.setup_summary_cards(tab)
        
        # Charts and transactions
        self.setup_dashboard_charts(tab)
        
        return tab
    
    def setup_summary_cards(self, parent):
        """Setup summary cards on dashboard"""
        cards_frame = tk.Frame(parent, bg=self.colors['bg'])
        cards_frame.pack(fill='x', pady=(0, 30))
        
        self.summary_labels = {}
        summaries = [
            ("Monthly Income", "income"),
            ("Total Expenses", "expenses"),
            ("Current Balance", "balance"),
            ("Savings Rate", "savings")
        ]
        
        for i, (title, key) in enumerate(summaries):
            card = tk.Frame(
                cards_frame,
                bg=self.colors['card_bg'],
                relief='raised',
                borderwidth=1
            )
            card.grid(row=0, column=i, padx=10, sticky='nsew')
            cards_frame.grid_columnconfigure(i, weight=1)
            
            # Title
            tk.Label(
                card,
                text=title,
                font=("Arial", 12),
                bg=self.colors['card_bg'],
                fg=self.colors['secondary']
            ).pack(pady=(15, 5))
            
            # Value
            value_label = tk.Label(
                card,
                text=f"{CURRENCY_SYMBOL}0.00",
                font=("Arial", 20, "bold"),
                bg=self.colors['card_bg'],
                fg=self.colors['fg']
            )
            value_label.pack(pady=(0, 15))
            
            self.summary_labels[key] = value_label
    
    def setup_dashboard_charts(self, parent):
        """Setup charts on dashboard"""
        # Main content frame
        content = tk.Frame(parent, bg=self.colors['bg'])
        content.pack(fill='both', expand=True)
        
        # Left - Chart
        left_frame = tk.Frame(content, bg=self.colors['bg'])
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        # Chart container
        chart_container = tk.Frame(
            left_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        chart_container.pack(fill='both', expand=True)
        
        tk.Label(
            chart_container,
            text="Expense Distribution",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        self.chart_frame = tk.Frame(chart_container, bg=self.colors['card_bg'])
        self.chart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Quick add expense
        self.setup_quick_add(chart_container)
        
        # Right - Recent transactions
        right_frame = tk.Frame(content, bg=self.colors['bg'])
        right_frame.pack(side='right', fill='both', expand=True)
        
        trans_container = tk.Frame(
            right_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        trans_container.pack(fill='both', expand=True)
        
        tk.Label(
            trans_container,
            text="Recent Transactions",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        # Transactions treeview
        columns = ("Date", "Category", "Amount", "Description")
        self.trans_tree = ttk.Treeview(
            trans_container,
            columns=columns,
            show='headings',
            height=15
        )
        
        for col in columns:
            self.trans_tree.heading(col, text=col)
            width = 100 if col == "Date" else 120 if col == "Category" else 100 if col == "Amount" else 200
            self.trans_tree.column(col, width=width)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(
            trans_container,
            orient='vertical',
            command=self.trans_tree.yview
        )
        self.trans_tree.configure(yscrollcommand=scrollbar.set)
        
        self.trans_tree.pack(side='left', fill='both', expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side='right', fill='y', pady=10)
    
    def setup_quick_add(self, parent):
        """Setup quick add expense form"""
        quick_frame = tk.Frame(parent, bg=self.colors['card_bg'])
        quick_frame.pack(fill='x', padx=20, pady=20)
        
        tk.Label(
            quick_frame,
            text="Quick Add Expense",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(anchor='w', pady=(0, 10))
        
        # Form
        form_frame = tk.Frame(quick_frame, bg=self.colors['card_bg'])
        form_frame.pack(fill='x')
        
        # Amount
        tk.Label(
            form_frame,
            text="Amount:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).grid(row=0, column=0, sticky='w', padx=(0, 10))
        
        self.quick_amount = tk.Entry(form_frame, width=15)
        self.quick_amount.grid(row=0, column=1, padx=(0, 20))
        
        # Category
        tk.Label(
            form_frame,
            text="Category:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).grid(row=0, column=2, sticky='w', padx=(0, 10))
        
        self.quick_category = ttk.Combobox(
            form_frame,
            values=list(self.categories.keys()),
            width=15,
            state='readonly'
        )
        if self.categories:
            self.quick_category.set(list(self.categories.keys())[0])
        self.quick_category.grid(row=0, column=3, padx=(0, 20))
        
        # Description
        tk.Label(
            form_frame,
            text="Description:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).grid(row=0, column=4, sticky='w', padx=(0, 10))
        
        self.quick_desc = tk.Entry(form_frame, width=20)
        self.quick_desc.grid(row=0, column=5, padx=(0, 20))
        
        # Add button
        add_btn = tk.Button(
            form_frame,
            text="Add Expense",
            bg=self.colors['accent'],
            fg="white",
            padx=20,
            command=self.add_quick_expense
        )
        add_btn.grid(row=0, column=6)
        
        # Configure grid weights
        for i in range(7):
            form_frame.grid_columnconfigure(i, weight=1)
    
    def create_income_tab(self):
        """Create income tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Income Management",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Salary setting
        salary_frame = tk.Frame(
            tab,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        salary_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(
            salary_frame,
            text="Set Monthly Salary",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        input_frame = tk.Frame(salary_frame, bg=self.colors['card_bg'])
        input_frame.pack(pady=(0, 15))
        
        tk.Label(
            input_frame,
            text=f"Monthly Salary ({CURRENCY_SYMBOL}):",
            font=("Arial", 12),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(side='left', padx=(20, 10))
        
        self.salary_entry = tk.Entry(input_frame, width=20, font=("Arial", 12))
        self.salary_entry.pack(side='left', padx=(0, 20))
        
        set_btn = tk.Button(
            input_frame,
            text="Set Salary",
            bg=self.colors['accent'],
            fg="white",
            font=("Arial", 11),
            padx=20,
            command=self.set_salary
        )
        set_btn.pack(side='left')
        
        # Income chart
        chart_frame = tk.Frame(
            tab,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        chart_frame.pack(fill='both', expand=True)
        
        tk.Label(
            chart_frame,
            text="Income History",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        self.income_chart_frame = tk.Frame(chart_frame, bg=self.colors['card_bg'])
        self.income_chart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        return tab
    
    def create_expenses_tab(self):
        """Create expenses tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Expense Tracking",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Two-column layout
        content = tk.Frame(tab, bg=self.colors['bg'])
        content.pack(fill='both', expand=True)
        
        # Left - Add expense
        left_frame = tk.Frame(content, bg=self.colors['bg'])
        left_frame.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        add_frame = tk.Frame(
            left_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        add_frame.pack(fill='both', expand=True)
        
        tk.Label(
            add_frame,
            text="Add New Expense",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 20))
        
        # Form
        form_frame = tk.Frame(add_frame, bg=self.colors['card_bg'])
        form_frame.pack(pady=(0, 20), padx=30)
        
        # Date
        tk.Label(
            form_frame,
            text="Date:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 11)
        ).grid(row=0, column=0, sticky='w', pady=10)
        
        self.expense_date = tk.Entry(form_frame, width=20)
        self.expense_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        self.expense_date.grid(row=0, column=1, padx=(10, 30), pady=10)
        
        # Amount
        tk.Label(
            form_frame,
            text=f"Amount ({CURRENCY_SYMBOL}):",
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 11)
        ).grid(row=0, column=2, sticky='w', pady=10)
        
        self.expense_amount = tk.Entry(form_frame, width=20)
        self.expense_amount.grid(row=0, column=3, padx=(10, 30), pady=10)
        
        # Category
        tk.Label(
            form_frame,
            text="Category:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 11)
        ).grid(row=1, column=0, sticky='w', pady=10)
        
        self.expense_category = ttk.Combobox(
            form_frame,
            values=list(self.categories.keys()),
            width=18,
            state='readonly'
        )
        if self.categories:
            self.expense_category.set(list(self.categories.keys())[0])
        self.expense_category.grid(row=1, column=1, padx=(10, 30), pady=10)
        
        # Description
        tk.Label(
            form_frame,
            text="Description:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 11)
        ).grid(row=1, column=2, sticky='w', pady=10)
        
        self.expense_desc = tk.Entry(form_frame, width=20)
        self.expense_desc.grid(row=1, column=3, padx=(10, 30), pady=10)
        
        # Add button
        add_btn = tk.Button(
            add_frame,
            text="Add Expense",
            bg=self.colors['accent'],
            fg="white",
            font=("Arial", 12),
            padx=30,
            pady=10,
            command=self.add_detailed_expense
        )
        add_btn.pack(pady=(0, 20))
        
        # Right - All expenses
        right_frame = tk.Frame(content, bg=self.colors['bg'])
        right_frame.pack(side='right', fill='both', expand=True)
        
        list_frame = tk.Frame(
            right_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        list_frame.pack(fill='both', expand=True)
        
        tk.Label(
            list_frame,
            text="All Expenses",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        # Treeview for expenses
        columns = ("ID", "Date", "Category", "Amount", "Description")
        self.expense_tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show='headings',
            height=15
        )
        
        for col in columns:
            self.expense_tree.heading(col, text=col)
            width = 50 if col == "ID" else 100 if col == "Date" else 120 if col == "Category" else 100 if col == "Amount" else 200
            self.expense_tree.column(col, width=width)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(
            list_frame,
            orient='vertical',
            command=self.expense_tree.yview
        )
        self.expense_tree.configure(yscrollcommand=scrollbar.set)
        
        self.expense_tree.pack(side='left', fill='both', expand=True, padx=(10, 0), pady=10)
        scrollbar.pack(side='right', fill='y', pady=10)
        
        # Delete button
        delete_btn = tk.Button(
            list_frame,
            text="Delete Selected",
            bg=self.colors['danger'],
            fg="white",
            padx=20,
            command=self.delete_selected_expense
        )
        delete_btn.pack(pady=(0, 15))
        
        return tab
    
    def create_analytics_tab(self):
        """Create analytics tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Financial Analytics",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Charts container
        charts_container = tk.Frame(tab, bg=self.colors['bg'])
        charts_container.pack(fill='both', expand=True)
        
        # Top row - two charts
        top_frame = tk.Frame(charts_container, bg=self.colors['bg'])
        top_frame.pack(fill='both', expand=True)
        
        # Left chart - Monthly trend
        left_chart = tk.Frame(
            top_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        left_chart.pack(side='left', fill='both', expand=True, padx=(0, 10))
        
        tk.Label(
            left_chart,
            text="Monthly Expense Trend",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        self.trend_chart_frame = tk.Frame(left_chart, bg=self.colors['card_bg'])
        self.trend_chart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Right chart - Category comparison
        right_chart = tk.Frame(
            top_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        right_chart.pack(side='right', fill='both', expand=True)
        
        tk.Label(
            right_chart,
            text="Category Comparison",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        self.compare_chart_frame = tk.Frame(right_chart, bg=self.colors['card_bg'])
        self.compare_chart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        # Bottom row - Savings progress
        bottom_frame = tk.Frame(charts_container, bg=self.colors['bg'])
        bottom_frame.pack(fill='both', expand=True, pady=(20, 0))
        
        savings_chart = tk.Frame(
            bottom_frame,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        savings_chart.pack(fill='both', expand=True)
        
        tk.Label(
            savings_chart,
            text="Savings Progress",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 10))
        
        self.savings_chart_frame = tk.Frame(savings_chart, bg=self.colors['card_bg'])
        self.savings_chart_frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        return tab
    
    def create_categories_tab(self):
        """Create categories tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Manage Categories",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Categories list
        list_frame = tk.Frame(
            tab,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        list_frame.pack(fill='both', expand=True, padx=10)
        
        tk.Label(
            list_frame,
            text="Expense Categories",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 20))
        
        # Categories grid
        self.category_frames = {}
        colors_frame = tk.Frame(list_frame, bg=self.colors['card_bg'])
        colors_frame.pack(pady=(0, 20))
        
        # Display categories in grid
        categories_list = list(self.categories.items())
        for i, (category, color) in enumerate(categories_list):
            row = i // 4
            col = i % 4
            
            cat_frame = tk.Frame(colors_frame, bg=self.colors['card_bg'])
            cat_frame.grid(row=row, column=col, padx=20, pady=10)
            
            # Color box
            color_box = tk.Frame(cat_frame, bg=color, width=30, height=30)
            color_box.pack()
            
            # Category name
            tk.Label(
                cat_frame,
                text=category,
                bg=self.colors['card_bg'],
                fg=self.colors['fg'],
                font=("Arial", 11)
            ).pack(pady=(5, 0))
            
            self.category_frames[category] = cat_frame
        
        # Add new category
        add_frame = tk.Frame(list_frame, bg=self.colors['card_bg'])
        add_frame.pack(pady=(20, 20))
        
        tk.Label(
            add_frame,
            text="Add New Category:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 12)
        ).pack(side='left', padx=(0, 10))
        
        self.new_cat_name = tk.Entry(add_frame, width=20)
        self.new_cat_name.pack(side='left', padx=(0, 10))
        
        add_btn = tk.Button(
            add_frame,
            text="Add Category",
            bg=self.colors['accent'],
            fg="white",
            command=self.add_new_category
        )
        add_btn.pack(side='left')
        
        return tab
    
    def create_reports_tab(self):
        """Create reports tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Financial Reports",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Report options
        options_frame = tk.Frame(
            tab,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        options_frame.pack(fill='x', pady=(0, 20))
        
        tk.Label(
            options_frame,
            text="Generate Report",
            font=("Arial", 16, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(pady=(15, 20))
        
        # Report type selection
        type_frame = tk.Frame(options_frame, bg=self.colors['card_bg'])
        type_frame.pack(pady=(0, 20))
        
        tk.Label(
            type_frame,
            text="Report Type:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(side='left', padx=(20, 10))
        
        self.report_type = tk.StringVar(value="Monthly Summary")
        report_types = ["Monthly Summary", "Category Analysis", "Income vs Expenses", "Annual Report"]
        
        for rtype in report_types:
            rb = tk.Radiobutton(
                type_frame,
                text=rtype,
                variable=self.report_type,
                value=rtype,
                bg=self.colors['card_bg'],
                fg=self.colors['fg'],
                selectcolor=self.colors['card_bg']
            )
            rb.pack(side='left', padx=10)
        
        # Month selection
        month_frame = tk.Frame(options_frame, bg=self.colors['card_bg'])
        month_frame.pack(pady=(0, 20))
        
        tk.Label(
            month_frame,
            text="Select Month:",
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(side='left', padx=(20, 10))
        
        months = get_months_list(6)
        month_values = [m['value'] for m in months]
        month_displays = [m['display'] for m in months]
        
        self.report_month = ttk.Combobox(
            month_frame,
            values=month_displays,
            width=15,
            state='readonly'
        )
        self.report_month.set(month_displays[0])
        self.report_month.pack(side='left', padx=(0, 20))
        
        # Generate button
        gen_btn = tk.Button(
            options_frame,
            text="Generate Report",
            bg=self.colors['accent'],
            fg="white",
            font=("Arial", 12),
            padx=30,
            pady=10,
            command=self.generate_report
        )
        gen_btn.pack(pady=(0, 20))
        
        # Report display
        self.report_display = tk.Text(
            tab,
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Courier", 10),
            height=20,
            wrap='word'
        )
        self.report_display.pack(fill='both', expand=True, padx=10, pady=(0, 10))
        
        # Export button
        export_btn = tk.Button(
            tab,
            text="Export Report",
            bg=self.colors['success'],
            fg="white",
            padx=20,
            command=self.export_report
        )
        export_btn.pack(pady=(0, 20))
        
        return tab
    
    def create_settings_tab(self):
        """Create settings tab"""
        tab = tk.Frame(self.notebook, bg=self.colors['bg'])
        
        # Header
        header = tk.Frame(tab, bg=self.colors['bg'])
        header.pack(fill='x', pady=(0, 30))
        
        tk.Label(
            header,
            text="Settings",
            font=("Arial", 24, "bold"),
            bg=self.colors['bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        # Settings options
        settings_frame = tk.Frame(
            tab,
            bg=self.colors['card_bg'],
            relief='raised',
            borderwidth=1
        )
        settings_frame.pack(fill='both', expand=True, padx=10)
        
        # Theme Selection
        theme_frame = tk.Frame(settings_frame, bg=self.colors['card_bg'])
        theme_frame.pack(fill='x', pady=30, padx=30)
        
        tk.Label(
            theme_frame,
            text="Theme:",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        self.theme_var = tk.StringVar(value="Dark Mode" if self.dark_mode else "Light Mode")
        
        light_rb = tk.Radiobutton(
            theme_frame,
            text="Light Mode",
            variable=self.theme_var,
            value="Light Mode",
            command=self.change_theme,
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            selectcolor=self.colors['card_bg'],
            font=("Arial", 12)
        )
        light_rb.pack(side='left', padx=30)
        
        dark_rb = tk.Radiobutton(
            theme_frame,
            text="Dark Mode",
            variable=self.theme_var,
            value="Dark Mode",
            command=self.change_theme,
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            selectcolor=self.colors['card_bg'],
            font=("Arial", 12)
        )
        dark_rb.pack(side='left', padx=30)
        
        # Data Management
        data_frame = tk.Frame(settings_frame, bg=self.colors['card_bg'])
        data_frame.pack(fill='x', pady=30, padx=30)
        
        tk.Label(
            data_frame,
            text="Data Management:",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(side='left')
        
        export_btn = tk.Button(
            data_frame,
            text="Export Data",
            bg=self.colors['success'],
            fg="white",
            padx=20,
            command=self.export_data
        )
        export_btn.pack(side='left', padx=10)
        
        reset_btn = tk.Button(
            data_frame,
            text="Reset Data",
            bg=self.colors['danger'],
            fg="white",
            padx=20,
            command=self.reset_data
        )
        reset_btn.pack(side='left', padx=10)
        
        # About Section
        about_frame = tk.Frame(settings_frame, bg=self.colors['card_bg'])
        about_frame.pack(fill='x', pady=30, padx=30)
        
        tk.Label(
            about_frame,
            text="About FinTally",
            font=("Arial", 14, "bold"),
            bg=self.colors['card_bg'],
            fg=self.colors['fg']
        ).pack(anchor='w', pady=(0, 10))
        
        about_text = f"""{APP_NAME} - Personal Finance Manager
        
A comprehensive personal finance tracking application with 
expense tracking, income management, analytics, and reporting.
        
Features:
• User authentication and data security
• Dashboard with financial overview
• Monthly salary setting and tracking
• Expense tracking with customizable categories
• Advanced analytics with interactive charts
• Financial reports generation
• Dark/Light theme support
• Data export functionality
        
Developed with Python, Tkinter, and SQLite
        """
        
        about_label = tk.Label(
            about_frame,
            text=about_text,
            bg=self.colors['card_bg'],
            fg=self.colors['fg'],
            font=("Arial", 10),
            justify='left'
        )
        about_label.pack(anchor='w')
        
        return tab
    
    # Navigation methods
    def show_dashboard(self):
        """Show dashboard tab"""
        self.notebook.select(0)
        self.refresh_dashboard()
    
    def show_income(self):
        """Show income tab"""
        self.notebook.select(1)
        self.update_income_chart()
    
    def show_expenses(self):
        """Show expenses tab"""
        self.notebook.select(2)
        self.update_expenses_list()
    
    def show_analytics(self):
        """Show analytics tab"""
        self.notebook.select(3)
        self.update_analytics_charts()
    
    def show_categories(self):
        """Show categories tab"""
        self.notebook.select(4)
    
    def show_reports(self):
        """Show reports tab"""
        self.notebook.select(5)
    
    def show_settings(self):
        """Show settings tab"""
        self.notebook.select(6)
    
    # Data methods
    def refresh_dashboard(self):
        """Refresh dashboard data"""
        if not auth.is_authenticated():
            return
        
        user_id = auth.get_user_id()
        
        # Get current month data
        current_year, current_month = datetime.now().year, datetime.now().month
        month_expenses = get_expenses(user_id, month=current_month, year=current_year)
        
        # Calculate totals
        total_expenses = sum(exp['amount'] for exp in month_expenses)
        monthly_income = get_monthly_income(user_id, self.current_month)
        
        balance = monthly_income - total_expenses
        savings_rate = calculate_savings_rate(monthly_income, total_expenses)
        
        # Update summary cards
        self.summary_labels['income'].config(text=format_currency(monthly_income))
        self.summary_labels['expenses'].config(text=format_currency(total_expenses))
        self.summary_labels['balance'].config(text=format_currency(balance))
        self.summary_labels['savings'].config(text=format_percentage(savings_rate))
        
        # Update chart
        self.update_expense_chart()
        
        # Update recent transactions
        self.update_recent_transactions()
    
    def update_expense_chart(self):
        """Update expense distribution chart"""
        if not auth.is_authenticated():
            return
        
        user_id = auth.get_user_id()
        current_year, current_month = datetime.now().year, datetime.now().month
        
        # Get expense summary by category
        summary = get_expenses_summary(user_id, month=current_month, year=current_year)
        
        if not summary:
            # Clear chart frame
            for widget in self.chart_frame.winfo_children():
                widget.destroy()
            
            # Show no data message
            tk.Label(
                self.chart_frame,
                text="No expense data available\nAdd expenses to see chart",
                font=("Arial", 12),
                bg=self.colors['card_bg'],
                fg=self.colors['secondary']
            ).pack(expand=True)
            return
        
        # Prepare data for chart
        chart_data = {}
        chart_colors = []
        
        for item in summary:
            category = item['category']
            chart_data[category] = item['total']
            chart_colors.append(self.categories.get(category, '#8A8A8A'))
        
        # Create pie chart
        fig = create_pie_chart(
            chart_data,
            colors=chart_colors,
            title="",
            theme_colors=self.colors
        )
        
        # Embed chart
        embed_chart_in_tk(self.chart_frame, fig)
    
    def update_recent_transactions(self):
        """Update recent transactions list"""
        if not auth.is_authenticated():
            return
        
        # Clear existing items
        for item in self.trans_tree.get_children():
            self.trans_tree.delete(item)
        
        # Get recent transactions
        user_id = auth.get_user_id()
        recent_expenses = get_expenses(user_id, limit=10)
        
        # Add to treeview
        for expense in recent_expenses:
            self.trans_tree.insert("", "end", values=(
                expense['date'],
                expense['category'],
                format_currency(expense['amount']),
                truncate_text(expense['description'])
            ))
    
    def update_income_chart(self):
        """Update income chart"""
        if not auth.is_authenticated():
            return
        
        user_id = auth.get_user_id()
        
        # Get income history
        history = get_income_history(user_id, limit=6)
        
        if not history:
            # Clear chart frame
            for widget in self.income_chart_frame.winfo_children():
                widget.destroy()
            
            # Show no data message
            tk.Label(
                self.income_chart_frame,
                text="No income data available\nSet monthly salary to see chart",
                font=("Arial", 12),
                bg=self.colors['card_bg'],
                fg=self.colors['secondary']
            ).pack(expand=True)
            return
        
        # Prepare data for chart
        months = [item['month_year'] for item in reversed(history)]
        amounts = [item['amount'] for item in reversed(history)]
        
        # Create bar chart
        fig = create_bar_chart(
            months,
            amounts,
            title="",
            color=self.colors['accent'],
            theme_colors=self.colors
        )
        
        # Embed chart
        embed_chart_in_tk(self.income_chart_frame, fig)
    
    def update_expenses_list(self):
        """Update expenses list"""
        if not auth.is_authenticated():
            return
        
        # Clear existing items
        for item in self.expense_tree.get_children():
            self.expense_tree.delete(item)
        
        # Get all expenses
        user_id = auth.get_user_id()
        all_expenses = get_expenses(user_id)
        
        # Add to treeview
        for i, expense in enumerate(all_expenses, 1):
            self.expense_tree.insert("", "end", values=(
                i,
                expense['date'],
                expense['category'],
                format_currency(expense['amount']),
                truncate_text(expense['description'])
            ))
    
    def update_analytics_charts(self):
        """Update analytics charts"""
        if not auth.is_authenticated():
            return
        
        user_id = auth.get_user_id()
        current_year = datetime.now().year
        
        # Get monthly summary for current year
        monthly_data = get_monthly_summary(user_id, current_year)
        
        # Chart 1: Monthly trend
        if monthly_data:
            months = [item['month'][5:] for item in monthly_data]  # Get MM from YYYY-MM
            amounts = [item['total_expenses'] for item in monthly_data]
            
            fig1 = create_line_chart(
                months,
                amounts,
                title="",
                color=self.colors['accent'],
                theme_colors=self.colors
            )
            embed_chart_in_tk(self.trend_chart_frame, fig1)
        else:
            self.clear_chart_frame(self.trend_chart_frame)
        
        # Chart 2: Category comparison
        summary = get_expenses_summary(user_id)
        if summary:
            categories = [item['category'] for item in summary[:6]]  # Top 6 categories
            amounts = [item['total'] for item in summary[:6]]
            colors = [self.categories.get(cat, '#8A8A8A') for cat in categories]
            
            fig2 = create_bar_chart(
                categories,
                amounts,
                title="",
                color=colors,
                theme_colors=self.colors
            )
            embed_chart_in_tk(self.compare_chart_frame, fig2)
        else:
            self.clear_chart_frame(self.compare_chart_frame)
        
        # Chart 3: Savings progress
        monthly_income = get_monthly_income(user_id, self.current_month)
        current_expenses = sum(exp['amount'] for exp in get_expenses(
            user_id, 
            month=datetime.now().month, 
            year=datetime.now().year
        ))
        
        if monthly_income > 0:
            savings = monthly_income - current_expenses
            savings_rate = (savings / monthly_income) * 100
            
            fig3 = create_bar_chart(
                ['Savings Rate'],
                [savings_rate],
                title=f"Target: 20% | Current: {savings_rate:.1f}%",
                color=self.colors['success'] if savings_rate >= 20 else self.colors['warning'],
                theme_colors=self.colors
            )
            embed_chart_in_tk(self.savings_chart_frame, fig3)
        else:
            self.clear_chart_frame(self.savings_chart_frame)
    
    def clear_chart_frame(self, frame):
        """Clear a chart frame"""
        for widget in frame.winfo_children():
            widget.destroy()
        
        tk.Label(
            frame,
            text="No data available",
            font=("Arial", 12),
            bg=self.colors['card_bg'],
            fg=self.colors['secondary']
        ).pack(expand=True)
    
    # Action methods
    def add_quick_expense(self):
        """Add expense from quick add form"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        # Validate amount
        amount_str = self.quick_amount.get().strip()
        is_valid, amount_or_error = validate_amount(amount_str)
        
        if not is_valid:
            messagebox.showerror("Error", amount_or_error)
            return
        
        amount = amount_or_error
        category = self.quick_category.get()
        description = self.quick_desc.get().strip() or "No description"
        
        if not category:
            messagebox.showerror("Error", "Please select a category")
            return
        
        # Add expense
        user_id = auth.get_user_id()
        expense_date = datetime.now().strftime("%Y-%m-%d")
        
        add_expense(user_id, amount, category, description, expense_date)
        
        # Clear form
        self.quick_amount.delete(0, tk.END)
        self.quick_desc.delete(0, tk.END)
        
        # Refresh data
        self.load_user_data()
        self.refresh_dashboard()
        
        messagebox.showinfo("Success", "Expense added successfully")
    
    def add_detailed_expense(self):
        """Add expense from detailed form"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        # Validate date
        date_str = self.expense_date.get().strip()
        try:
            expense_date = parse_date(date_str)
            if expense_date > datetime.now():
                messagebox.showerror("Error", "Date cannot be in the future")
                return
        except ValueError:
            messagebox.showerror("Error", "Invalid date format. Use YYYY-MM-DD")
            return
        
        # Validate amount
        amount_str = self.expense_amount.get().strip()
        is_valid, amount_or_error = validate_amount(amount_str)
        
        if not is_valid:
            messagebox.showerror("Error", amount_or_error)
            return
        
        amount = amount_or_error
        category = self.expense_category.get()
        description = self.expense_desc.get().strip() or "No description"
        
        if not category:
            messagebox.showerror("Error", "Please select a category")
            return
        
        # Add expense
        user_id = auth.get_user_id()
        
        add_expense(user_id, amount, category, description, format_date(expense_date))
        
        # Clear form
        self.expense_amount.delete(0, tk.END)
        self.expense_desc.delete(0, tk.END)
        self.expense_date.delete(0, tk.END)
        self.expense_date.insert(0, datetime.now().strftime("%Y-%m-%d"))
        
        # Refresh data
        self.load_user_data()
        self.refresh_dashboard()
        self.update_expenses_list()
        
        messagebox.showinfo("Success", "Expense added successfully")
    
    def delete_selected_expense(self):
        """Delete selected expense"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        selection = self.expense_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select an expense to delete")
            return
        
        # Get selected item
        item = self.expense_tree.item(selection[0])
        values = item['values']
        
        # Get expense ID from display (it's the first value in the tree)
        display_id = values[0]
        
        # We need to find the actual expense ID from database
        user_id = auth.get_user_id()
        all_expenses = get_expenses(user_id)
        
        if 0 <= display_id - 1 < len(all_expenses):
            expense_id = all_expenses[display_id - 1]['id']
            
            # Confirm deletion
            if messagebox.askyesno("Confirm", "Are you sure you want to delete this expense?"):
                # Delete expense
                if delete_expense(expense_id, user_id):
                    # Refresh data
                    self.load_user_data()
                    self.refresh_dashboard()
                    self.update_expenses_list()
                    
                    messagebox.showinfo("Success", "Expense deleted successfully")
                else:
                    messagebox.showerror("Error", "Failed to delete expense")
    
    def set_salary(self):
        """Set monthly salary"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        # Validate amount
        amount_str = self.salary_entry.get().strip()
        is_valid, amount_or_error = validate_amount(amount_str)
        
        if not is_valid:
            messagebox.showerror("Error", amount_or_error)
            return
        
        amount = amount_or_error
        
        # Update salary in database
        user_id = auth.get_user_id()
        
        # Update user's monthly salary
        update_user_salary(user_id, amount)
        
        # Also set income for current month
        set_monthly_income(user_id, amount, self.current_month)
        
        # Update auth cache
        user = get_user_by_username(auth.get_username())
        auth._current_user = user
        
        # Refresh dashboard
        self.refresh_dashboard()
        self.update_income_chart()
        
        messagebox.showinfo("Success", f"Monthly salary set to {format_currency(amount)}")
    
    def add_new_category(self):
        """Add new custom category"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        category_name = self.new_cat_name.get().strip()
        if not category_name:
            messagebox.showerror("Error", "Please enter a category name")
            return
        
        if category_name in self.categories:
            messagebox.showerror("Error", "Category already exists")
            return
        
        # Generate a random color (simplified - in real app, use color picker)
        import random
        color = f"#{random.randint(0, 0xFFFFFF):06x}"
        
        # Add category
        user_id = auth.get_user_id()
        if add_category(user_id, category_name, color):
            # Refresh categories
            self.categories = get_categories(user_id)
            
            # Update UI
            self.new_cat_name.delete(0, tk.END)
            
            # Recreate categories tab to show new category
            self.notebook.forget(self.categories_tab)
            self.categories_tab = self.create_categories_tab()
            self.notebook.insert(4, self.categories_tab, text="Categories")
            self.notebook.select(4)
            
            # Update dropdowns
            self.quick_category['values'] = list(self.categories.keys())
            self.expense_category['values'] = list(self.categories.keys())
            
            messagebox.showinfo("Success", f"Category '{category_name}' added")
        else:
            messagebox.showerror("Error", "Failed to add category")
    
    def generate_report(self):
        """Generate financial report"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        report_type = self.report_type.get()
        month_display = self.report_month.get()
        
        # Find month value from display
        months = get_months_list(6)
        month_value = None
        for m in months:
            if m['display'] == month_display:
                month_value = m['value']
                break
        
        if not month_value:
            messagebox.showerror("Error", "Invalid month selected")
            return
        
        user_id = auth.get_user_id()
        year, month = map(int, month_value.split('-'))
        
        # Get data for report
        monthly_income = get_monthly_income(user_id, month_value)
        monthly_expenses = get_expenses(user_id, month=month, year=year)
        total_expenses = sum(exp['amount'] for exp in monthly_expenses)
        balance = monthly_income - total_expenses
        savings_rate = calculate_savings_rate(monthly_income, total_expenses)
        
        # Get category breakdown
        category_summary = get_expenses_summary(user_id, month=month, year=year)
        
        # Generate report text
        report = f"{'='*60}\n"
        report += f"FINANCIAL REPORT - {report_type.upper()}\n"
        report += f"{'='*60}\n"
        report += f"Period: {month_display}\n"
        report += f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"{'='*60}\n\n"
        
        report += f"INCOME\n{'-'*40}\n"
        report += f"Monthly Salary: {format_currency(monthly_income):>20}\n\n"
        
        report += f"EXPENSES\n{'-'*40}\n"
        report += f"Total Expenses: {format_currency(total_expenses):>20}\n\n"
        
        report += f"SUMMARY\n{'-'*40}\n"
        report += f"Balance: {format_currency(balance):>25}\n"
        report += f"Savings Rate: {savings_rate:>22.1f}%\n\n"
        
        if category_summary:
            report += f"CATEGORY BREAKDOWN\n{'-'*40}\n"
            for item in category_summary:
                category = item['category']
                amount = item['total']
                percentage = (amount / total_expenses * 100) if total_expenses > 0 else 0
                report += f"{category:<20} {format_currency(amount):>15} ({percentage:>5.1f}%)\n"
        
        report += f"\n{'='*60}\n"
        
        # Display report
        self.report_display.delete(1.0, tk.END)
        self.report_display.insert(1.0, report)
    
    def export_report(self):
        """Export report to file"""
        report_text = self.report_display.get(1.0, tk.END).strip()
        if not report_text:
            messagebox.showwarning("Warning", "No report to export")
            return
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile=f"FinTally_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    f.write(report_text)
                messagebox.showinfo("Success", f"Report exported to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export report:\n{str(e)}")
    
    def change_theme(self):
        """Change application theme"""
        new_theme = self.theme_var.get()
        self.dark_mode = (new_theme == "Dark Mode")
        
        # Update user preference in database
        if auth.is_authenticated():
            user_id = auth.get_user_id()
            update_user_theme(user_id, 'dark' if self.dark_mode else 'light')
        
        # Reload application with new theme
        self.show_main_app()
    
    def export_data(self):
        """Export user data to JSON file"""
        if not auth.is_authenticated():
            messagebox.showerror("Error", "Please login first")
            return
        
        user_id = auth.get_user_id()
        
        # Get all user data
        expenses = get_expenses(user_id)
        categories = get_categories(user_id)
        income_history = get_income_history(user_id)
        
        data = {
            'user': auth.get_username(),
            'export_date': datetime.now().isoformat(),
            'expenses': expenses,
            'categories': categories,
            'income_history': income_history
        }
        
        import json
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            initialfile=f"FinTally_Data_{auth.get_username()}_{datetime.now().strftime('%Y%m%d')}.json"
        )
        
        if file_path:
            try:
                with open(file_path, 'w') as f:
                    json.dump(data, f, indent=2, default=str)
                messagebox.showinfo("Success", f"Data exported to:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export data:\n{str(e)}")
    
    def reset_data(self):
        """Reset user data"""
        if not auth.is_authenticated():
            return
        
        if messagebox.askyesno(
            "Confirm Reset",
            "Are you sure you want to reset all your data?\n\n"
            "This will delete all your expenses and income history.\n"
            "This action cannot be undone!"
        ):
            # This is a simplified reset - in production, you'd have proper deletion functions
            messagebox.showinfo("Info", 
                "Data reset functionality would be implemented here.\n"
                "In production, this would delete all user data from database.")
    
    def handle_logout(self):
        """Handle user logout"""
        if messagebox.askyesno("Logout", "Are you sure you want to logout?"):
            auth.logout()
            self.show_login_screen()