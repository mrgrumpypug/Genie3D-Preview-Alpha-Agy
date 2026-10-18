# scripts/brick_optimizer.py
import numpy as np
from scripts.Voxel_to_Brick_Optimizer_The_Core_Algorithm import fill_with_lego_bricks

def optimize_voxel_layer_to_bricks(voxel_grid: np.ndarray):
    """
    Optimizes a 3D voxel grid by filling it with standard LEGO bricks.
    Delegates to the core greedy optimizer algorithm.
    """
    return fill_with_lego_bricks(voxel_grid)
