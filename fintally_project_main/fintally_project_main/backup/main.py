"""
Main entry point for FinTally application
"""
import tkinter as tk
from database import init_database
from ui import FinTallyApp

def main():
    """Main function to start the application"""
    # Initialize database
    print("Initializing database...")
    init_database()
    
    # Create main window
    root = tk.Tk()
    
    # Set application icon (optional)
    try:
        root.iconbitmap('icon.ico')  # Add an icon file if available
    except:
        pass
    
    # Create application
    app = FinTallyApp(root)
    
    # Start main loop
    root.mainloop()

if __name__ == "__main__":
    main()