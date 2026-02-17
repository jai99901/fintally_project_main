# main.py
import tkinter as tk
from tkinter import messagebox
from ui import FinTallyUI
from config import Config
import sys
import os

def on_closing():
    """Handle window closing"""
    if messagebox.askokcancel("Quit", "Do you want to quit?"):
        root.quit()
        root.destroy()

def main():
    global root
    root = tk.Tk()
    
    # Get screen dimensions for responsive sizing
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    # Responsive window sizing based on screen resolution
    # Use a percentage of screen with sane min/max bounds for different resolutions
    if screen_width >= 1920:
        # Large screens (1920x1080+): Use 85% of screen
        window_width = min(int(screen_width * 0.85), screen_width - 100)
        window_height = min(int(screen_height * 0.85), screen_height - 100)
    elif screen_width >= 1440:
        # Medium-large (1440x900): Use 90% of screen  
        window_width = int(screen_width * 0.90)
        window_height = int(screen_height * 0.90)
    else:
        # Smaller screens: Use maximum available
        window_width = max(int(screen_width * 0.95), 1024)
        window_height = max(int(screen_height * 0.95), 768)
    
    # Ensure minimum window size but never exceed screen size
    window_width = max(min(window_width, screen_width), 1024)
    window_height = max(min(window_height, screen_height), 768)

    # Apply geometry and sync into Config so UI uses the actual screen-based size
    root.geometry(f"{window_width}x{window_height}")
    Config.UI['window_width'] = window_width
    Config.UI['window_height'] = window_height
    
    # Enable window to be maximizable and resizable
    root.resizable(True, True)
    
    # Create main application
    app = FinTallyUI(root)
    
    # Set close handler
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    # Start main loop
    root.mainloop()

if __name__ == "__main__":
    main()