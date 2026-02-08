"""
Display Utilities Module for ALP

Provides banner and display functions.
"""


def display_banner() -> None:
    """
    Show the ALP welcome screen when the program starts.

    Displays an ASCII art banner with program name and version.
    """
    banner = """
    =================================================================
       AUTONOMOUS LEARNING PARTNER (ALP)
           Your Personal Second Brain
                  Version 1.0
    =================================================================
    """
    print(banner)
