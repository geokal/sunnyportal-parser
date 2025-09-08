#!/usr/bin/env python3
"""
SunnyPortal Parser Cleanup Script
Safely removes debug files and temporary content
"""

import os
import glob
import shutil
from pathlib import Path

class ProjectCleaner:
    def __init__(self, project_root):
        self.project_root = Path(project_root)
        self.removed_count = 0
        self.removed_size = 0

    def should_remove_file(self, filename):
        """Determine if a file should be removed based on patterns"""

        # Always keep these essential files
        essential_files = {
            'main.py',
            'README.md',
            'requirements.txt',
            'pyproject.toml',
            'uv.lock',
            '.gitignore',
            '.python-version'
        }

        # Always keep these directories
        essential_dirs = {
            'sunnyportal_parser',
            '.git',
            '.venv',
            'exports'  # This contains extracted data
        }

        # Files that are safe to delete (debug, temporary files)
        debug_patterns = [
            # API Demo files
            'api_demo_*',

            # Browser debug files
            'browser_year_comparison_*',

            # Year comparison debug files
            'year_comparison_debug_*',
            'year_comparison_content_*',
            'year_comparison_failed_*',
            'year_comparison_page_debug*',
            'year_comparison_preview_*',
            'year_comparison_raw_*',
            'year_comparison_success*',

            # Authentication temp files
            'cookies_auth.json',
            'auth_page.html',

            # Various HTML debug files
            'Plants.html',
            'plants_simple.html',
            'Start.aspx',

            # Other debug files
            'request_info_.txt',
            'curl_request.txt',
            'year_comparison_manual_recording.html',
            'year_comparison_final_recording.html',
            'www.sunnyportal.com.har',
            'record_workflow.py',
            'extract_and_navigate_plants.py',

            # Screenshots and minified files
            'Screenshot*.png',
            'sma.sp.min.js',

            # Content files that look temporary
            'YearComparison.aspx'  # This seems to be a debug copy
        ]

        # Check if it's in essential lists
        if filename in essential_files:
            return False

        # Check if it matches any debug patterns
        for pattern in debug_patterns:
            if pattern.endswith('*'):
                if filename.startswith(pattern[:-1]):
                    return True
            elif filename.endswith(pattern.lstrip('*')):
                return True
            elif pattern in filename:
                return True

        return False

    def clean_file(self, filepath):
        """Remove a single file safely"""
        try:
            size = filepath.stat().st_size
            filepath.unlink()
            self.removed_count += 1
            self.removed_size += size
            print(f"🗑️  Removed: {filepath.name} ({size} bytes)")
            return True
        except Exception as e:
            print(f"⚠️  Failed to remove {filepath.name}: {e}")
            return False

    def clean_directory(self):
        """Clean all files that should be removed"""

        print("🧹 SunnyPortal Parser - Cleanup Script")
        print("=" * 50)

        # Get all files in project root (but not in subdirectories)
        all_files = []
        for item in self.project_root.iterdir():
            if item.is_file():
                all_files.append(item)

        # Files to remove
        files_to_remove = []
        for filepath in all_files:
            filename = filepath.name
            if self.should_remove_file(filename):
                files_to_remove.append(filepath)

        print(f"Found {len(files_to_remove)} files to remove...")

        # Remove files
        for filepath in files_to_remove:
            self.clean_file(filepath)

        # Print summary
        print("\n✅ Cleanup Complete!")
        print("="*30)
        print(f"Files removed: {self.removed_count}")
        print(f"Space saved: {self.removed_size / 1024:.1f} KB")
        # List remaining files
        remaining_files = []
        for item in self.project_root.iterdir():
            if item.is_file():
                remaining_files.append(item.name)

        remaining_files.sort()

        if remaining_files:
            print(f"\n📁 Remaining files: {len(remaining_files)}")
            print("-" * 20)
            for file in remaining_files:
                print(f"  {file}")
        else:
            print("\n📁 No files remaining in root directory")

def main():
    # Get the directory where this script is located
    script_dir = Path(__file__).parent

    cleaner = ProjectCleaner(script_dir)
    cleaner.clean_directory()

    print("\n🎯 Recommended next steps:")
    print("1. Check exports/ directory for your extracted data")
    print("2. Review remaining files above")
    print("3. Your core code (main.py, sunnyportal_parser/) is intact")

if __name__ == "__main__":
    main()
