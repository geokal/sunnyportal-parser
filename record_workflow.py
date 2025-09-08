#!/usr/bin/env python3
"""
Manual Workflow Recording Script for Sunny Portal

This script records your manual workflow for accessing the YearComparison page
in Sunny Portal. It will launch a browser and monitor your actions.

Usage:
1. Run this script: python record_workflow.py
2. Follow the instructions in the terminal
3. Perform your normal workflow in the browser
4. Press Ctrl+C when finished to save the recording

The script will automatically save page content when it detects the YearComparison page.
"""

import sys
import os

# Add the sunnyportal_parser package to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sunnyportal_parser.api import SunnyPortalAPI

def main():
    print("🎬 Sunny Portal Manual Workflow Recorder")
    print("=" * 50)

    # Initialize API (credentials not needed for recording)
    api = SunnyPortalAPI(username="", password="")

    try:
        # Start the recording
        api.record_manual_workflow()

    except KeyboardInterrupt:
        print("\n🛑 Recording stopped by user")
        print("📁 Check the generated HTML files for analysis:")
        print("   - year_comparison_manual_recording.html")
        print("   - year_comparison_final_recording.html")

    except Exception as e:
        print(f"❌ Error during recording: {str(e)}")
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
