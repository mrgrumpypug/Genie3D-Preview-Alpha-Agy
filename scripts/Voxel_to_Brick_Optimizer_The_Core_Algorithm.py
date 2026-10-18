import numpy as np
from typing import List, Dict, Tuple

def fill_with_lego_bricks(voxel_grid: np.ndarray) -> List[Dict[str, Tuple[int, int, int]]]:
    """
    Fills a 3D voxel grid of 1s (solid) and 0s (empty) with standard LEGO bricks.
    Prioritizes larger bricks to minimize part count. Alternates brick orientation
    preferences on alternating layers to naturally encourage interlocking and
    structural stability.

    Args:
        voxel_grid (np.ndarray): A 3D numpy array of shape (X, Y, Z) containing 1s and 0s.

    Returns:
        List[Dict[str, Tuple[int, int, int]]]: A list of placed bricks. Each dictionary contains:
            - 'position': (x, y, z) starting coordinate
            - 'size': (dx, dy, dz) dimensions of the placed brick
    """
    # Create a working copy of the grid to track remaining unfilled voxels
    grid = np.copy(voxel_grid)
    X, Y, Z = grid.shape
    
    placed_bricks = []
    
    # Brick sizes based on standard LEGO dimensions (dx, dy)
    # They are sorted by volume (area footprint) descending to minimize part count.
    # We define two prioritized sets to alternate orientation per layer (Z-axis).
    # This prevents seams from aligning vertically, thereby increasing structural stability.
    
    # Priority for even layers (prefers longer along X axis)
    even_layer_priority = [
        (4, 2), (2, 4),  # 2x4 variants
        (2, 2),          # 2x2
        (4, 1), (1, 4),  # 1x4 variants
        (2, 1), (1, 2),  # 1x2 variants
        (1, 1)           # 1x1
    ]
    
    # Priority for odd layers (prefers longer along Y axis)
    odd_layer_priority = [
        (2, 4), (4, 2),  # 2x4 variants
        (2, 2),          # 2x2
        (1, 4), (4, 1),  # 1x4 variants
        (1, 2), (2, 1),  # 1x2 variants
        (1, 1)           # 1x1
    ]

    for z in range(Z):
        # Select priority based on the current layer index to encourage interlocking
        current_priority = even_layer_priority if z % 2 == 0 else odd_layer_priority
        
        # Greedy placement: Attempt to place the largest possible brick first
        for dx, dy in current_priority:
            # Raster scan through the layer
            for y in range(Y):
                for x in range(X):
                    # Check if the proposed brick stays within the grid boundaries
                    if x + dx <= X and y + dy <= Y:
                        
                        # Extract the target region for the current brick size
                        region = grid[x:x+dx, y:y+dy, z]
                        
                        # If the entire region is solid (all 1s), the brick can be placed
                        if np.all(region == 1):
                            
                            # Record the placement
                            placed_bricks.append({
                                'position': (x, y, z),
                                'size': (dx, dy, 1)
                            })
                            
                            # Mark the region as filled (set to 0) so it's not reused
                            grid[x:x+dx, y:y+dy, z] = 0

    return placed_bricks


if __name__ == "__main__":
    # Example usage / Test case
    
    # Create a 6x6x2 block with a 2x2 hollow core
    test_grid = np.ones((6, 6, 2), dtype=int)
    test_grid[2:4, 2:4, :] = 0
    
    bricks = fill_with_lego_bricks(test_grid)
    
    print(f"Total bricks used: {len(bricks)}")
    for i, brick in enumerate(bricks):
        print(f"Brick {i+1:02d}: Pos {brick['position']} | Size {brick['size']}")