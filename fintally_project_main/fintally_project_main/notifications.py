# notifications.py - Toast Notification System
import tkinter as tk
from config import Config


def show_toast(root, message, notification_type="info", duration=3000):
    """
    Display a toast notification on screen
    
    Args:
        root: Tkinter root window
        message: Message to display
        notification_type: "info", "success", "warning", "danger"
        duration: Duration to show in milliseconds (default 3000ms = 3 seconds)
    """
    # Create toast window
    toast = tk.Toplevel(root)
    toast.wm_overrideredirect(True)
    toast.wm_attributes("-topmost", True)
    toast.attributes('-alpha', 0.9)
    
    # Set colors based on notification type
    color_map = {
        "info": Config.COLORS['info'],
        "success": Config.COLORS['success'],
        "warning": Config.COLORS['warning'],
        "danger": Config.COLORS['danger']
    }
    
    bg_color = color_map.get(notification_type, Config.COLORS['info'])
    
    # Create frame with icon and message
    frame = tk.Frame(toast, bg=bg_color, padx=20, pady=15)
    frame.pack(fill='both', expand=True)
    
    # Icon emoji mapping
    icon_map = {
        "info": "ℹ️",
        "success": "✅",
        "warning": "⚠️",
        "danger": "❌"
    }
    
    icon = icon_map.get(notification_type, "ℹ️")
    
    # Create content frame
    content_frame = tk.Frame(frame, bg=bg_color)
    content_frame.pack()
    
    # Icon label
    icon_label = tk.Label(
        content_frame,
        text=icon,
        font=('Segoe UI', 16),
        bg=bg_color,
        fg='white'
    )
    icon_label.pack(side='left', padx=(0, 10))
    
    # Message label
    msg_label = tk.Label(
        content_frame,
        text=message,
        font=('Segoe UI', 12),
        bg=bg_color,
        fg='white',
        wraplength=400,
        justify='left'
    )
    msg_label.pack(side='left', fill='x', expand=True)
    
    # Calculate position (bottom right of screen)
    toast.update_idletasks()
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    toast_width = toast.winfo_width()
    toast_height = toast.winfo_height()
    
    x = screen_width - toast_width - 20
    y = screen_height - toast_height - 60
    
    toast.geometry(f"+{x}+{y}")
    
    # Auto-close after duration
    def close_toast():
        try:
            toast.destroy()
        except:
            pass
    
    toast.after(duration, close_toast)
