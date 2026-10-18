#!/usr/bin/env python3
"""
Script to retroactively prune duplicate files in the media library.

This script will:
1. Find all duplicate files (same content, different names)
2. Identify which files are referenced by projects
3. Update projects to reference the original files
4. Remove the duplicates

Usage:
    python scripts/prune_media_library_duplicates.py --dry-run
    python scripts/prune_media_library_duplicates.py --execute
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
# Try multiple possible projects directory locations
PROJECTS_DIR_CANDIDATES = [
    Path.home() / "Documents" / "Genie 3D" / "Projects",
    Path("C:/Users/filip/Documents/Genie 3D/Projects"),
    Path("C:\\Users\\filip\\Documents\\Genie 3D\\Projects"),
]


def find_projects_dir():
    """Find the actual projects directory."""
    for candidate in PROJECTS_DIR_CANDIDATES:
        if candidate.exists() and candidate.is_dir():
            # Check if it has any .genie3d files
            if list(candidate.glob("*.genie3d")):
                return candidate
    # Default fallback
    return PROJECTS_DIR_CANDIDATES[0]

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
    for ext in SUPPORTED_EXTENSIONS:
        for filepath in media_dir.glob(f"*{ext}"):
            if filepath.is_file():
                file_hash = get_file_hash(filepath)
                if file_hash:
                    hash_to_files[file_hash].append(filepath)
    
    # Filter to only duplicates (more than one file with same hash)
    duplicates = {h: files for h, files in hash_to_files.items() if len(files) > 1}
    
    print(f"Found {len(duplicates)} duplicate groups")
    for h, files in sorted(duplicates.items()):
        print(f"  Hash {h[:8]}...: {len(files)} files")
        for f in files:
            print(f"    - {f.name} ({f.stat().st_size} bytes)")
    
    return duplicates


def identify_original_file(files: list) -> Path:
    """
    Identify which file should be kept as the original.
    
    Strategy:
    1. Prefer files without underscores (more likely to be original)
    2. Prefer files without project-specific prefixes like "ProjectName_", "X_", etc.
    3. Prefer shorter filenames
    4. If all else equal, pick the first one
    """
    # Score files by how "original" they look
    def score_file(filepath):
        name = filepath.name
        # Lower score is better
        score = 0
        
        # Penalize files with many underscores
        score += name.count('_') * 10
        
        # Penalize files with project-like prefixes
        if '_' in name:
            parts = name.split('_')
            # Check if first part looks like a project name
            if parts[0] and not parts[0].isdigit() and len(parts[0]) > 2:
                # Might be a project name
                if any(part in ['source', 'concept', 'original'] for part in parts):
                    score += 20
        
        # Penalize long names
        score += len(name)
        
        # Prefer files without suffixes like _source, _concept_01, etc.
        if name.endswith('_source.png') or name.endswith('_source.jpg'):
            score += 15
        if '_concept_' in name:
            score += 15
        
        return score
    
    # Sort by score and pick the first
    sorted_files = sorted(files, key=score_file)
    return sorted_files[0]


def find_projects_referencing_file(filename: str, projects_dir: Path) -> list:
    """
    Find all projects that reference a specific file from the media library.
    
    Projects can reference media library files in their project.json:
    - source.original: "source/original.png" (embedded in project)
    - concepts[].path: "concepts/concept_01/image.png" (embedded)
    - multi_sources[].path: "multi/filename.png" (embedded)
    
    However, the media library files are separate. We need to check if the
    project's embedded images match the media library file content.
    """
    references = []
    
    if not projects_dir.exists():
        return references
    
    # Get the hash of the file we're looking for
    media_file = Path(MEDIA_LIBRARY_DIR) / filename
    if not media_file.exists():
        return references
    
    target_hash = get_file_hash(media_file)
    if not target_hash:
        return references
    
    for project_file in projects_dir.glob("*.genie3d"):
        try:
            with zipfile.ZipFile(project_file) as archive:
                # Check if the file is referenced in project.json
                if 'project.json' in archive.namelist():
                    project_json = json.loads(archive.read('project.json'))
                    
                    # Check all embedded images in the project
                    def check_embedded_image(path_in_archive):
                        try:
                            embedded_content = archive.read(path_in_archive)
                            embedded_hash = hashlib.sha256(embedded_content).hexdigest()[:16]
                            if embedded_hash == target_hash:
                                return True
                        except Exception:
                            pass
                        return False
                    
                    # Check source
                    source = project_json.get('source', {})
                    if source.get('original') and check_embedded_image(source['original']):
                        references.append(project_file)
                    
                    # Check concepts
                    for concept in project_json.get('concepts', []):
                        if concept.get('path') and check_embedded_image(concept['path']):
                            references.append(project_file)
                    
                    # Check multi_sources
                    for ms in project_json.get('multi_sources', []):
                        if ms.get('path') and check_embedded_image(ms['path']):
                            references.append(project_file)
                    
                    # Also check all files in the archive
                    for name in archive.namelist():
                        if name.startswith(('source/', 'concepts/', 'multi/')):
                            if check_embedded_image(name):
                                references.append(project_file)
                                break
        except Exception as e:
            print(f"Warning: Could not scan {project_file}: {e}")
    
    return references


def update_project_reference(project_file: Path, old_content_hash: str, new_content_hash: str, 
                              old_filename: str, new_filename: str) -> bool:
    """
    Update a project to replace references from one file to another.
    
    This is tricky because projects embed the actual image content, not just references.
    We need to replace the embedded content if it matches old_content_hash with the content
    from new_filename.
    """
    # This is complex - we'd need to:
    # 1. Read the project
    # 2. Find all embedded images with content matching old_content_hash
    # 3. Replace them with content from new_filename
    # 4. Update the project.json paths if needed
    # 5. Re-save the project
    
    # For now, we'll just note that this needs to be done manually or with a more
    # sophisticated approach
    print(f"  Project {project_file.name} needs update: {old_filename} -> {new_filename}")
    return False


def prune_duplicates(dry_run: bool = True):
    """
    Main function to find and prune duplicates.
    """
    print("=" * 70)
    print("Media Library Duplicate Pruning")
    print("=" * 70)
    print()
    
    # Step 1: Find duplicates and projects directory
    duplicates = find_duplicates(MEDIA_LIBRARY_DIR)
    projects_dir = find_projects_dir()
    print(f"Projects directory: {projects_dir}")
    print()
    
    if not duplicates:
        print("No duplicates found!")
        return
    
    print()
    print("=" * 70)
    print("Analyzing duplicates...")
    print("=" * 70)
    print()
    
    # Step 2: For each duplicate group, identify original and duplicates
    actions = []
    
    for file_hash, files in sorted(duplicates.items()):
        print(f"Group {file_hash[:8]}... ({len(files)} files, {files[0].stat().st_size} bytes):")
        
        # Sort files: original first, then duplicates
        original = identify_original_file(files)
        duplicates_list = [f for f in files if f != original]
        
        print(f"  Keep: {original.name}")
        for dup in duplicates_list:
            print(f"  Remove: {dup.name}")
        
        # Check if any projects reference the duplicates
        referenced_duplicates = []
        for dup in duplicates_list:
            refs = find_projects_referencing_file(dup.name, projects_dir)
            if refs:
                referenced_duplicates.append((dup, refs))
                print(f"  WARNING: {dup.name} is referenced by {len(refs)} project(s)")
        
        # Check if original is referenced
        orig_refs = find_projects_referencing_file(original.name, projects_dir)
        
        if referenced_duplicates:
            print(f"  Original {original.name} is referenced by {len(orig_refs)} project(s)")
            
            # For each referenced duplicate, we need to update projects
            for dup, refs in referenced_duplicates:
                print(f"  -> Need to update {len(refs)} projects to use {original.name} instead of {dup.name}")
                for project in refs:
                    actions.append({
                        'action': 'update_project',
                        'project': project,
                        'from_file': dup.name,
                        'to_file': original.name,
                        'from_hash': file_hash,
                        'to_hash': file_hash
                    })
        
        # Queue duplicates for removal
        for dup in duplicates_list:
            actions.append({
                'action': 'remove_file',
                'file': dup
            })
        
        print()
    
    # Step 3: Report or execute actions
    print("=" * 70)
    print(f"Summary: {len(actions)} actions to perform")
    print("=" * 70)
    print()
    
    if dry_run:
        print("DRY RUN - No changes will be made. Use --execute to perform actions.")
        print()
        print("Actions that would be performed:")
        for action in actions:
            if action['action'] == 'remove_file':
                print(f"  REMOVE: {action['file']}")
            elif action['action'] == 'update_project':
                print(f"  UPDATE: {action['project'].name} - {action['from_file']} -> {action['to_file']}")
        return
    
    print("EXECUTING - Performing actions...")
    print()
    
    # Perform actions
    for action in actions:
        if action['action'] == 'remove_file':
            try:
                action['file'].unlink()
                print(f"  ✓ Removed: {action['file'].name}")
            except Exception as e:
                print(f"  ✗ Failed to remove {action['file'].name}: {e}")
        elif action['action'] == 'update_project':
            try:
                # This would need actual implementation
                print(f"  ⚠ Update needed: {action['project'].name} - {action['from_file']} -> {action['to_file']}")
                print(f"    (Manual update required)")
            except Exception as e:
                print(f"  ✗ Failed to update {action['project'].name}: {e}")
    
    print()
    print("Done!")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Prune duplicate files in media library')
    parser.add_argument('--dry-run', action='store_true', default=True, 
                        help='Show what would be done without making changes')
    parser.add_argument('--execute', action='store_true', default=False,
                        help='Actually perform the pruning actions')
    parser.add_argument('--media-dir', type=str, default=None,
                        help='Custom media library directory')
    parser.add_argument('--projects-dir', type=str, default=None,
                        help='Custom projects directory')
    
    args = parser.parse_args()
    
    if args.media_dir:
        MEDIA_LIBRARY_DIR = Path(args.media_dir)
    if args.projects_dir:
        PROJECTS_DIR = Path(args.projects_dir)
    
    prune_duplicates(dry_run=not args.execute)
