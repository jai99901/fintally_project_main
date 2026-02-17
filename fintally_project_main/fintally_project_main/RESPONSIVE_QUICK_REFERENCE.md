# Responsive UI Quick Reference Guide

## 🚀 Quick Start

### Import Responsive Utilities
```python
from utils import ResponsiveUI
from responsive_ui import ResponsiveComponents, ResponsiveLayout
```

---

## 📐 Responsive Layout Patterns

### 1. Responsive Frame with Auto-Spacing
```python
from utils import ResponsiveUI

frame = ResponsiveUI.create_responsive_frame(
    parent, 
    bg=Config.COLORS['background'],
    padx=Config.UI['spacing']['m'],
    pady=Config.UI['spacing']['m']
)
```

### 2. Responsive Grid Layout
```python
from utils import ResponsiveUI

grid = ResponsiveUI.create_responsive_grid(parent, columns=3, gap=16)
# Add widgets with:
ResponsiveUI.add_widget_to_responsive_grid(grid, widget, row=0, column=0)
```

### 3. Two-Column Layout
```python
from responsive_ui import ResponsiveLayout

left_col, right_col = ResponsiveLayout.create_two_column_layout(
    parent, 
    left_width=0.4,  # 40% left, 60% right
    gap=16
)
```

### 4. Card Grid
```python
from responsive_ui import ResponsiveLayout, ResponsiveComponents

grid = ResponsiveLayout.create_card_grid(parent, num_columns=3, gap=16)

# Add cards
card = ResponsiveComponents.create_metric_card(
    grid,
    title="Total Income",
    value="₹50,000",
    icon="💰",
    color=Config.COLORS['success']
)
```

---

## 🎨 Responsive Components

### Metric Card
```python
from responsive_ui import ResponsiveComponents

card = ResponsiveComponents.create_metric_card(
    parent,
    title="Savings Rate",
    value="₹25,500",
    icon="💰",
    color=Config.COLORS['primary']
)
card.pack(fill='x', padx=8, pady=8)
```

### Section Header
```python
ResponsiveComponents.create_section_header(
    parent,
    title="Transactions",
    subtitle="Last 7 days"
)
```

### Responsive Button
```python
btn = ResponsiveComponents.create_responsive_button(
    parent,
    text="Add Transaction",
    command=callback_function
)
btn.pack(fill='x', padx=8, pady=8)
```

---

## 🔤 Typography

### Get Responsive Fonts
```python
from responsive_ui import ResponsiveFonts

# Header fonts
h1_font = ResponsiveFonts.get_header_font(1)  # 28px bold
h2_font = ResponsiveFonts.get_header_font(2)  # 22px bold
h3_font = ResponsiveFonts.get_header_font(3)  # 18px bold

# Body fonts
body_font = ResponsiveFonts.get_body_font()   # 12px normal
small_font = ResponsiveFonts.get_small_font() # 10px normal
```

### Create Responsive Label
```python
from utils import ResponsiveUI

label = ResponsiveUI.create_responsive_label(
    parent,
    text="Total Balance",
    size='h2',      # h1-h6, body, small
    weight='bold',  # normal, bold
    color=Config.COLORS['text']
)
```

### Create Responsive Button
```python
btn = ResponsiveUI.create_responsive_button(
    parent,
    text='Submit',
    command=on_submit,
    width=20
)
```

---

## 📊 Spacing & Sizing

### Use Config Spacing
```python
# Instead of hardcoding:
# OLD: label.pack(padx=16, pady=16)

# NEW: Use config scale
from utils import ResponsiveUI

padding = ResponsiveUI.get_responsive_padding(size='m')  # Returns 16
label.pack(padx=padding, pady=padding)
```

### Responsive Spacing Sizes
```
xs:  4px    # Extra small
s:   8px    # Small
m:   16px   # Medium (default)
l:   24px   # Large
xl:  32px   # Extra large
xxl: 48px   # 2x Extra large
```

---

## ⚡ Performance Optimizations

### Enable Smooth Scrolling
```python
from utils import ResponsiveUI

container, scrollable = self.create_scrollable_container(parent)
ResponsiveUI.enable_smooth_scrolling(canvas, container, scroll_speed=3)
```

### Lazy Load Content
```python
from responsive_ui import PerformanceOptimizer

def load_heavy_content():
    # Your expensive operation here
    return content_widget

PerformanceOptimizer.lazy_load_content(
    parent,
    load_func=load_heavy_content,
    placeholder_text="Loading data..."
)
```

### Batch UI Updates
```python
from responsive_ui import PerformanceOptimizer

def update_ui():
    # Multiple widget updates
    pass

# Batch updates to occur after 100ms delay
PerformanceOptimizer.batch_widget_updates(update_ui, delay=100)
```

---

## 🎯 Common Responsive Patterns

### Dashboard with Metric Cards
```python
from responsive_ui import ResponsiveLayout, ResponsiveComponents

# Create grid
grid = ResponsiveLayout.create_card_grid(dashboard, num_columns=3, gap=16)

# Add metrics
metrics = [
    ('Total Income', '₹100,000', '💰', Config.COLORS['success']),
    ('Total Expenses', '₹50,000', '💸', Config.COLORS['danger']),
    ('Net Savings', '₹50,000', '📈', Config.COLORS['primary']),
]

for idx, (title, value, icon, color) in enumerate(metrics):
    card = ResponsiveComponents.create_metric_card(
        grid,
        title=title,
        value=value,
        icon=icon,
        color=color
    )
    row = idx // 3
    col = idx % 3
    card.grid(row=row, column=col, sticky='nsew', padx=8, pady=8)
```

### Two-Column View (List + Detail)
```python
from responsive_ui import ResponsiveLayout

# Create layout
left, right = ResponsiveLayout.create_two_column_layout(parent, left_width=0.3)

# Left: List
list_frame = tk.Frame(left, bg=Config.COLORS['dark'])
list_frame.pack(fill='both', expand=True, padx=8)

# Right: Detail
detail_frame = tk.Frame(right, bg=Config.COLORS['background'])
detail_frame.pack(fill='both', expand=True, padx=8)
```

### Adaptive Sidebar Navigation
```python
from responsive_ui import ResponsiveLayout

container, sidebar, content = ResponsiveLayout.create_adaptive_sidebar(
    parent,
    content_frame=main_content
)

# sidebar: Navigation items
# content: Main content area
```

---

## 🎨 Color Usage

```python
# Standard colors
Config.COLORS['background']     # Dark background
Config.COLORS['card']          # Card background
Config.COLORS['text']          # Primary text
Config.COLORS['text_secondary'] # Secondary text
Config.COLORS['primary']       # Primary action color
Config.COLORS['success']       # Success/positive
Config.COLORS['danger']        # Error/negative
Config.COLORS['warning']       # Warning

# Transaction-specific colors
Config.COLORS['transaction']['income_bg']
Config.COLORS['transaction']['expense_bg']
```

---

## 🔧 Configuration

### Adjust Responsiveness
Edit `config.py` to customize:

```python
Config.UI['scroll_speed']           # 1-5 (default: 3)
Config.UI['animation_duration']     # ms (default: 200)
Config.UI['font_sizes']['body']     # px (default: 12)
Config.UI['spacing']['m']           # px (default: 16)
```

---

## 📚 Complete Example

```python
import tkinter as tk
from config import Config
from utils import ResponsiveUI
from responsive_ui import ResponsiveComponents, ResponsiveLayout

class MyDashboard:
    def __init__(self, parent):
        # Create responsive frame
        main = ResponsiveUI.create_responsive_frame(parent)
        
        # Header
        ResponsiveComponents.create_section_header(
            main,
            title="Dashboard",
            subtitle="Your financial overview"
        )
        
        # Metric grid
        grid = ResponsiveLayout.create_card_grid(main, num_columns=3)
        
        # Cards
        cards = [
            ResponsiveComponents.create_metric_card(
                grid, "Income", "₹100K", "💰", Config.COLORS['success']
            ),
            ResponsiveComponents.create_metric_card(
                grid, "Expenses", "₹50K", "💸", Config.COLORS['danger']
            ),
        ]
        
        for idx, card in enumerate(cards):
            card.grid(row=0, column=idx, sticky='nsew', padx=8, pady=8)
        
        # Button
        btn = ResponsiveComponents.create_responsive_button(
            main,
            text="Add Transaction",
            command=self.add_transaction
        )
        btn.pack(fill='x', padx=16, pady=16)
    
    def add_transaction(self):
        print("Adding transaction...")
```

---

## 📖 More Resources

- **Config Guide**: See `config.py` for all available settings
- **Full Framework**: See `responsive_ui.py` for advanced features
- **Utilities**: See `utils.py` ResponsiveUI class
- **Optimization report**: See `RESPONSIVENESS_OPTIMIZATION.md`
- **Verification**: Run `python verify_responsiveness.py`

