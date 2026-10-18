#!/usr/bin/env python3
"""
Script to cleanup duplicate files in the media library.

IMPORTANT: Projects embed images directly in their .genie3d files.
They do NOT reference media library files by path. Therefore, we can safely
remove duplicates from the media library without breaking any projects.

The media library is just a convenience collection of source images for reuse.

Usage:
    python scripts/cleanup_media_library.py --dry-run
    python scripts/cleanup_media_library.py --execute
"""

import os
import sys
import json
import zipfile
import hashlib
from pathlib import Path
from collections import defaultdict
import argparse

# Configuration
MEDIA_LIBRARY_DIR = Path(__file__).resolve().parents[1] / "output" / "media_library"

SUPPORTED_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")


def get_file_hash(filepath: Path) -> str:
    """Compute SHA256 hash of a file."""
    try:
        content = filepath.read_bytes()
        return hashlib.sha256(content).hexdigest()[:16]
    except Exception as e:
        print(f"Warning: Could not hash {filepath}: {e}")
        return ""


def find_duplicates(media_dir: Path) -> dict:
    """
    Find all duplicate files in the media library.
    
    Returns:
        dict: {hash: [list of paths with this hash]}
    """
    hash_to_files = defaultdict(list)
    
    if not media_dir.exists():
        return hash_to_files
    
    print("Scanning media library for duplicates...")
    all_files = []
    for ext in SUPPORTED_EXTENSIONS:
        all_files.extend(media_dir.glob(f"*{ext}"))
    
    total_files = len(all_files)
    print(f"Found {total_files} image files")
    
    for i, filepath in enumerate(all_files):
        if filepath.is_file():
            file_hash = get_file_hash(filepath)
            if file_hash:
                hash_to_files[file_hash].append(filepath)
        
        # Progress indicator
        if (i + 1) % 10 == 0:
            print(f"  Processed {i + 1}/{total_files} files...", end='\r')
    
    print(f"  Processed {total_files}/{total_files} files")
    
    # Filter to only duplicates (more than one file with same hash)
    duplicates = {h: files for h, files in hash_to_files.items() if len(files) > 1}
    
    print(f"\nFound {len(duplicates)} duplicate groups")
    
    # Sort by size (descending) to show largest duplicates first
    duplicates = dict(sorted(duplicates.items(), 
                           key=lambda x: x[1][0].stat().st_size, 
                           reverse=True))
    
    return duplicates


def identify_original_file(files: list) -> Path:
    """
    Identify which file should be kept as the original.
    
    Strategy (in order of priority):
    1. Prefer files with shorter names
    2. Prefer files without underscores
    3. Prefer files without project-like prefixes (e.g., "IMG_0654_(2)_0_")
    4. Prefer files that don't end with _source.png or _concept_XX.png
    5. If all else equal, pick the first one
    """
    def score_file(filepath):
        name = filepath.name
        score = 0
        
        # Prefer shorter names
        score += len(name) * 2
        
        # Penalize underscores
        score += name.count('_') * 10
        
        # Penalize common extracted patterns
        if name.endswith('_source.png') or name.endswith('_source.jpg'):
            score += 50
        if '_concept_' in name:
            score += 50
        if name.startswith(('0_', '1_', '2_', '3_', '4_', '5_', '6_', '7_', '8_', '9_')):
            score += 30
        if '_(' in name or ')_' in name:
            score += 40
        
        return score
    
    # Sort by score and pick the first (lowest score = most original)
    sorted_files = sorted(files, key=score_file)
    return sorted_files[0]


def cleanup_duplicates(dry_run: bool = True):
    """
    Main function to find and remove duplicates.
    """
    print("=" * 80)
    print("Media Library Duplicate Cleanup")
    print("=" * 80)
    print()
    print("IMPORTANT: Projects embed images directly, so they don't depend on")
    print("          media library files. We can safely remove all duplicates.")
    print()
    
    # Step 1: Find duplicates
    duplicates = find_duplicates(MEDIA_LIBRARY_DIR)
    
    if not duplicates:
        print("No duplicates found!")
        return
    
    print()
    print("=" * 80)
    print("Duplicate Analysis")
    print("=" * 80)
    print()
    
    # Step 2: For each duplicate group, identify which to keep and which to remove
    files_to_keep = []
    files_to_remove = []
    total_removed_size = 0
    
    for file_hash, files in duplicates.items():
        original = identify_original_file(files)
        duplicates_list = [f for f in files if f != original]
        
        print(f"Group: {files[0].stat().st_size:,} bytes ({len(files)} duplicates)")
        print(f"  KEEP:  {original.name}")
        
        for dup in duplicates_list:
            print(f"  REMOVE: {dup.name}")
            files_to_remove.append(dup)
            total_removed_size += dup.stat().st_size
        
        print()
    
    # Step 3: Report or execute
    print("=" * 80)
    print(f"Summary")
    print("=" * 80)
    print(f"Files to keep:      {len(files_to_keep) + len(duplicates)} (originals + unique files)")
    print(f"Files to remove:    {len(files_to_remove)}")
    print(f"Space to reclaim:   {total_removed_size:,} bytes = {total_removed_size / (1024*1024):.2f} MB")
    print("=" * 80)
    print()
    
    if dry_run:
        print("DRY RUN - No changes will be made.")
        print("Use --execute to actually remove the duplicate files.")
        print()
        return
    
    print("EXECUTING - Removing duplicate files...")
    print()
    
    # Perform removal
    removed_count = 0
    removed_size = 0
    failed = []
    
    for f in sorted(files_to_remove, key=lambda x: x.stat().st_size, reverse=True):
        try:
            size = f.stat().st_size
            f.unlink()
            print(f"  [OK] Removed: {f.name:50s} ({size:>10,} bytes)")
            removed_count += 1
            removed_size += size
        except Exception as e:
            print(f"  [FAIL] {f.name:50s} - {e}")
            failed.append(f.name)
    
    print()
    print("=" * 80)
    print(f"Results")
    print("=" * 80)
    print(f"Successfully removed: {removed_count} files")
    print(f"Space reclaimed:     {removed_size:,} bytes = {removed_size / (1024*1024):.2f} MB")
    
    if failed:
        print(f"Failed to remove:     {len(failed)} files")
        print("Failed files:")
        for name in failed:
            print(f"  - {name}")
    
    print("=" * 80)
    
    if failed:
        print("\nWARNING: Some files could not be removed. Check permissions.")
    
    print("\nDone!")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Cleanup duplicate files in media library',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cleanup_media_library.py --dry-run
  python cleanup_media_library.py --execute
        """
    )
    parser.add_argument('--dry-run', action='store_true', default=True, 
                        help='Show what would be done without making changes (default)')
    parser.add_argument('--execute', action='store_true', default=False,
                        help='Actually remove the duplicate files')
    parser.add_argument('--media-dir', type=str, default=None,
                        help='Custom media library directory')
    
    args = parser.parse_args()
    
    if args.media_dir:
        MEDIA_LIBRARY_DIR = Path(args.media_dir)
    
    cleanup_duplicates(dry_run=not args.execute)
