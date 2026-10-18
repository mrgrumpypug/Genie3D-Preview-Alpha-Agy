import sys
import os
import traceback

# Load trellis_version from config.json if available to set the correct sys.path at startup
import json
trellis_version = "TRELLIS_V1"
config_path = os.path.join(os.path.dirname(__file__), "config.json")
if os.path.isfile(config_path):
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            trellis_version = json.load(f).get("trellis_version", "TRELLIS_V1")
    except Exception:
        pass

# Add the manually cloned TRELLIS repository and o-voxel to Python's path based on version
trellis_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'TRELLIS'))
if trellis_path not in sys.path:
    sys.path.insert(0, trellis_path)
ovoxel_path = os.path.abspath(os.path.join(trellis_path, 'o-voxel'))
if ovoxel_path not in sys.path:
    sys.path.insert(0, ovoxel_path)

if trellis_version == "TRELLIS_V2":
    v2_path = os.path.abspath(os.path.join(trellis_path, 'v2'))
    if v2_path not in sys.path:
        sys.path.insert(0, v2_path)
else:
    v1_path = os.path.abspath(os.path.join(trellis_path, 'v1'))
    if v1_path not in sys.path:
        sys.path.insert(0, v1_path)

# Automatic TripoSR dependency check and install on startup via git clone
triposr_path = r"C:\BrickGenius\TripoSR"
if not os.path.exists(triposr_path):
    print("[BrickGenius Startup] TripoSR folder missing. Cloning VAST-AI-Research TripoSR repository...")
    import subprocess
    try:
        subprocess.run(["git", "clone", "https://github.com/VAST-AI-Research/TripoSR.git", "C:\\BrickGenius\\TripoSR"])
        print("[BrickGenius Startup] TripoSR successfully cloned!")
    except Exception as e:
        print(f"[BrickGenius Startup] [Warning] Failed to clone TripoSR: {e}")

# Append TripoSR path to sys.path so its internal module "tsr" imports succeed
if triposr_path not in sys.path:
    sys.path.insert(0, triposr_path)

import json
import zipfile
import importlib.util
import threading
import time
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
import numpy as np
from PIL import Image, ImageTk
from tkinterdnd2 import DND_FILES, TkinterDnD
import glob
import re
import platform
from datetime import datetime

# Automatically calculate the next revision number for global performance log
logs_dir = "C:/BrickGenius/logs/runtime_sessions"
os.makedirs(logs_dir, exist_ok=True)
# Scan both the old directory and the new directory to ensure revision numbering continues seamlessly
existing_runs = glob.glob(os.path.join("C:/BrickGenius/logs", "run_rev*.md")) + glob.glob(os.path.join(logs_dir, "run_rev*.md"))
rev_num = 1
for f_run in existing_runs:
    match_run = re.search(r"run_rev(\d+)", os.path.basename(f_run))
    if match_run:
        rev_num = max(rev_num, int(match_run.group(1)) + 1)

current_time_log = datetime.now().strftime("%Y%m%d_%H%M")
log_path = os.path.join(logs_dir, f"run_rev{rev_num:03d}_{current_time_log}.md")

class TerminalLogger:
    def __init__(self, filepath):
        self.terminal = sys.stdout
        self.error_terminal = sys.stderr
        self.log_file = open(filepath, "a", encoding="utf-8")
        
        # Write Hardware and Startup details
        cpu_name = platform.processor() or platform.machine() or "Unknown CPU"
        gpu_name = "N/A (CPU Mode)"
        try:
            import torch
            if torch.cuda.is_available():
                gpu_name = torch.cuda.get_device_name(0)
        except Exception:
            pass
            
        self.log_file.write(f"# Performance Run Log: Revision {rev_num:03d}\n\n")
        self.log_file.write(f"* **Date/Time:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        self.log_file.write(f"* **CPU:** {cpu_name}\n")
        self.log_file.write(f"* **GPU:** {gpu_name}\n\n")
        self.log_file.write("## Live Execution Terminal Output\n\n```text\n")
        self.log_file.flush()

    def write(self, message):
        self.terminal.write(message)
        self.log_file.write(message)
        self.log_file.flush()

    def flush(self):
        self.terminal.flush()
        self.log_file.flush()

# Redirect all print statements and errors to both terminal and file
sys.stdout = TerminalLogger(log_path)
sys.stderr = sys.stdout


# Custom modal for project save choice on application exit
class ExitSaveDialog(ctk.CTkToplevel):
    def __init__(self, parent, save_callback, exit_callback):
        super().__init__(parent)
        self.title("Exit BrickGenius")
        self.geometry("380x180")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        # Center on parent window
        x = parent.winfo_x() + (parent.winfo_width() - 380) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 180) // 2
        self.geometry(f"+{x}+{y}")
        
        lbl_msg = ctk.CTkLabel(
            self,
            text="Save this as a project before exiting?",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            pady=25
        )
        lbl_msg.pack()
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=10)
        
        btn_save = ctk.CTkButton(
            btn_frame,
            text="Save & Exit",
            fg_color="#27AE60",
            hover_color="#219653",
            width=100,
            command=lambda: [self.destroy(), save_callback()]
        )
        btn_save.pack(side="left", padx=5, expand=True)
        
        btn_nosave = ctk.CTkButton(
            btn_frame,
            text="Exit Without Saving",
            fg_color="#C0392B",
            hover_color="#962D22",
            width=120,
            command=lambda: [self.destroy(), exit_callback()]
        )
        btn_nosave.pack(side="left", padx=5, expand=True)
        
        btn_cancel = ctk.CTkButton(
            btn_frame,
            text="Cancel",
            fg_color="#34495E",
            hover_color="#2C3E50",
            width=80,
            command=self.destroy
        )
        btn_cancel.pack(side="left", padx=5, expand=True)


# Custom widget to embed PyVista/VTK into Tkinter without using vtkTkRenderWindowInteractor
class PyVistaTkWidget(tk.Label):
    def __init__(self, parent, plotter, width=800, height=600, **kwargs):
        self.plotter = plotter
        # Configure the plotter for off-screen rendering
        self.plotter.off_screen = True
        self.plotter.window_size = [width, height]
        
        super().__init__(parent, bg="#1a1a1a", **kwargs)
        
        self.last_x = 0
        self.last_y = 0
        self.tk_img = None
        
        # Bind mouse/keyboard events for interactive 3D navigation
        self.bind("<Button-1>", self._on_button_press)
        self.bind("<B1-Motion>", self._on_mouse_drag)
        self.bind("<Button-2>", self._on_button_press)
        self.bind("<B2-Motion>", self._on_mouse_drag_right)
        self.bind("<Button-3>", self._on_button_press)
        self.bind("<B3-Motion>", self._on_mouse_drag_right)
        self.bind("<MouseWheel>", self._on_mouse_wheel)
        self.bind("<Configure>", self._on_resize)
        
        # Hook into plotter's render method to auto-update this widget
        self.original_render = self.plotter.render
        def custom_render(*args, **kwargs):
            self.original_render(*args, **kwargs)
            self.render()
        self.plotter.render = custom_render

    def _on_button_press(self, event):
        self.last_x = event.x
        self.last_y = event.y

    def _orbit(self, dx, dy):
        # Orbit camera: rotate azimuth (horizontal) and elevation (vertical)
        self.plotter.camera.azimuth -= dx * 0.4
        self.plotter.camera.elevation += dy * 0.4

    def _pan(self, dx, dy):
        # Pan camera in screen space
        pos = np.array(self.plotter.camera.position)
        fp = np.array(self.plotter.camera.focal_point)
        up = np.array(self.plotter.camera.up)
        
        # View direction vector
        direction = fp - pos
        distance = np.linalg.norm(direction)
        if distance == 0:
            return
        direction = direction / distance
        
        # Right vector (direction x up)
        right = np.cross(direction, up)
        right_len = np.linalg.norm(right)
        if right_len == 0:
            return
        right = right / right_len
        
        # Recomputed orthogonal up vector
        orthogonal_up = np.cross(right, direction)
        orthogonal_up_len = np.linalg.norm(orthogonal_up)
        if orthogonal_up_len == 0:
            return
        orthogonal_up = orthogonal_up / orthogonal_up_len
        
        # Adjust scale based on camera distance
        scale = 0.0015 * distance
        shift = -dx * scale * right + dy * scale * orthogonal_up
        
        self.plotter.camera.position = tuple(pos + shift)
        self.plotter.camera.focal_point = tuple(fp + shift)

    def _on_mouse_drag(self, event):
        dx = event.x - self.last_x
        dy = event.y - self.last_y
        
        # Check if Shift is pressed for panning
        is_shift = bool(event.state & 0x0001)
        if is_shift:
            self._pan(dx, dy)
        else:
            self._orbit(dx, dy)
            
        self.last_x = event.x
        self.last_y = event.y
        self.plotter.render()

    def _on_mouse_drag_right(self, event):
        dx = event.x - self.last_x
        dy = event.y - self.last_y
        self._pan(dx, dy)
        self.last_x = event.x
        self.last_y = event.y
        self.plotter.render()

    def _on_mouse_wheel(self, event):
        # Zoom camera (event.delta is typically +120 or -120)
        factor = 1.15 if event.delta < 0 else 0.85
        self.plotter.camera.zoom(factor)
        self.plotter.render()

    def _on_resize(self, event):
        w = event.width
        h = event.height
        if w > 10 and h > 10:
            self.plotter.window_size = [w, h]
            self.plotter.render()

    def render(self):
        try:
            # Capture the off-screen screenshot
            img = self.plotter.screenshot(None, return_img=True)
            if img is not None:
                pil_img = Image.fromarray(img)
                self.tk_img = ImageTk.PhotoImage(image=pil_img)
                self.configure(image=self.tk_img)
        except Exception as e:
            # Prevent crashes if render is called during initialization or shutdown
            pass

    # Compatibility interface methods
    def Initialize(self):
        self.plotter.render()

    def SetInteractorStyle(self, style):
        pass

# Ensure the app runs with a polished dark theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

def get_ldraw_part_name(size):
    dx, dy, dz = size
    if (dx == 4 and dy == 2) or (dx == 2 and dy == 4):
        return "3001.dat"
    elif dx == 2 and dy == 2:
        return "3003.dat"
    elif (dx == 4 and dy == 1) or (dx == 1 and dy == 4):
        return "3010.dat"
    elif (dx == 2 and dy == 1) or (dx == 1 and dy == 2):
        return "3004.dat"
    elif dx == 1 and dy == 1:
        return "3005.dat"
    else:
        return "3005.dat"

def generate_pyramid_model() -> list:
    from scripts.Voxel_to_Brick_Optimizer_The_Core_Algorithm import fill_with_lego_bricks
    shape = (10, 10, 5)
    orange_grid = np.zeros(shape, dtype=np.int8)
    for z in range(5):
        size = 10 - 2 * z
        start = z
        orange_grid[start:start+size, start:start+size, z] = 1
        
    optimized_bricks = fill_with_lego_bricks(orange_grid)
    parts = []
    for b in optimized_bricks:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#e67e22',
            'color_code': 25,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
    return parts

def generate_car_model() -> list:
    from scripts.Voxel_to_Brick_Optimizer_The_Core_Algorithm import fill_with_lego_bricks
    shape = (16, 6, 5)
    blue_grid = np.zeros(shape, dtype=np.int8)
    
    # Body
    blue_grid[2:14, 1:5, 1] = 1 # base
    blue_grid[1:15, 1:5, 2] = 1 # lower body
    blue_grid[5:11, 1:5, 3] = 1 # cabin
    blue_grid[6:10, 1:5, 4] = 1 # roof
    
    optimized_body = fill_with_lego_bricks(blue_grid)
    
    parts = []
    for b in optimized_body:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#3498db',
            'color_code': 1,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    wheel_positions = [
        (3, 0, 0),
        (11, 0, 0),
        (3, 4, 0),
        (11, 4, 0)
    ]
    for pos in wheel_positions:
        parts.append({
            'position': pos,
            'size': (2, 2, 1),
            'color': '#111111',
            'color_code': 0,
            'part_type': 'wheel',
            'part_name': '30285.dat'
        })
        
    return parts

def generate_tram_model() -> list:
    from scripts.Voxel_to_Brick_Optimizer_The_Core_Algorithm import fill_with_lego_bricks
    parts = []
    
    # 1. Wheels (Z=0, color black, code 0)
    wheel_positions = [
        (4, 0, 0), (6, 0, 0), (4, 4, 0), (6, 4, 0),
        (16, 0, 0), (18, 0, 0), (16, 4, 0), (18, 4, 0)
    ]
    for pos in wheel_positions:
        parts.append({
            'position': pos,
            'size': (2, 2, 1),
            'color': '#111111',
            'color_code': 0,
            'part_type': 'wheel',
            'part_name': '30285.dat'
        })
        
    # 2. Lower body (Red, color #e74c3c, code 4) at Z=1, 2
    red_grid = np.zeros((24, 6, 8), dtype=np.int8)
    for z in [1, 2]:
        for x in range(1, 23):
            for y in range(0, 6):
                if x == 1 or x == 22:
                    if y in [1, 2, 3, 4]:
                        red_grid[x, y, z] = 1
                else:
                    red_grid[x, y, z] = 1
    
    optimized_red = fill_with_lego_bricks(red_grid)
    for b in optimized_red:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#e74c3c',
            'color_code': 4,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    # 3. Passenger Cabin (Z=3, 4)
    # White pillars (color #ffffff, code 15)
    white_grid = np.zeros((24, 6, 8), dtype=np.int8)
    for z in [3, 4]:
        for y in [0, 5]:
            for x in [2, 5, 8, 11, 14, 17, 20, 21]:
                white_grid[x, y, z] = 1
                
    optimized_white_pillars = fill_with_lego_bricks(white_grid)
    for b in optimized_white_pillars:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#ffffff',
            'color_code': 15,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    # Transparent Windows (color #ffffff (translucent), code 47)
    window_grid = np.zeros((24, 6, 8), dtype=np.int8)
    for z in [3, 4]:
        for y in [0, 5]:
            for x in range(3, 21):
                if x not in [5, 8, 11, 14, 17, 20]:
                    window_grid[x, y, z] = 1
        window_grid[1, 1:5, z] = 1
        window_grid[22, 1:5, z] = 1
        
    optimized_windows = fill_with_lego_bricks(window_grid)
    for b in optimized_windows:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#85C1E9',
            'color_code': 47,
            'part_type': 'window',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    # 4. Roof (White, color #ffffff, code 15) at Z=5
    roof_grid = np.zeros((24, 6, 8), dtype=np.int8)
    for x in range(1, 23):
        for y in range(0, 6):
            if x == 1 or x == 22:
                if y in [1, 2, 3, 4]:
                    roof_grid[x, y, 5] = 1
            else:
                roof_grid[x, y, 5] = 1
                
    optimized_roof = fill_with_lego_bricks(roof_grid)
    for b in optimized_roof:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#ffffff',
            'color_code': 15,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    # 5. Pantograph (Gray, color #555555, code 8) at Z=6, 7
    pant_grid = np.zeros((24, 6, 8), dtype=np.int8)
    pant_grid[6:9, 2:4, 6] = 1
    pant_grid[7, 2:4, 7] = 1
    
    optimized_pant = fill_with_lego_bricks(pant_grid)
    for b in optimized_pant:
        parts.append({
            'position': b['position'],
            'size': b['size'],
            'color': '#555555',
            'color_code': 8,
            'part_type': 'brick',
            'part_name': get_ldraw_part_name(b['size'])
        })
        
    return parts

class BrickGeniusApp(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        
        self.title("BrickGenius")
        self.geometry("1100x750")
        self.minsize(800, 500)
        
        self.grid_rowconfigure(0, weight=0) # custom top navbar
        self.grid_rowconfigure(1, weight=1) # viewer frame
        self.grid_rowconfigure(2, weight=0) # bottom control bar
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0) # sidebar frame
        
        self.is_processing = False
        self.selected_filepath = ""
        self.logical_bricks = []
        self.logs = []
        
        # New attributes for 3D model and resolution configuration
        self.selected_model = "trellis"
        self.resolution = 20
        self.real_world_size_cm = 20  # Default 20cm bounding box
        self.mesh_actor = None
        self.mesh_generated = False
        
        self._load_settings()
        
        # Animation state for the 3D playback
        self.bricks = []
        self.current_layer = 0
        self.is_playing = False
        
        self._build_ui()
        # Defer viewport initialization to avoid startup blocking
        self.after(100, self._init_3d_viewport)
        
        # Handle clean shutdown of VTK to prevent segfaults on exit
        self.protocol("WM_DELETE_WINDOW", self._on_closing)

    def log_message(self, message):
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.logs.append(log_entry)
        print(log_entry)
        
        if hasattr(self, 'lbl_progress'):
            self.after(0, lambda: self.lbl_progress.configure(text=message))

    def _show_log_popup(self):
        popup = ctk.CTkToplevel(self)
        popup.title("BrickGenius Internal Logs")
        popup.geometry("650x450")
        popup.minsize(500, 350)
        # Prevent icon bitmap error in Toplevel window
        popup.after(200, lambda: popup.iconbitmap(None) if hasattr(popup, 'iconbitmap') else None)
        
        popup.grid_rowconfigure(1, weight=1)
        popup.grid_columnconfigure(0, weight=1)
        
        lbl_title = ctk.CTkLabel(
            popup,
            text="Internal Execution Logs",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        )
        lbl_title.grid(row=0, column=0, pady=10, sticky="w", padx=15)
        
        tb_logs = ctk.CTkTextbox(popup, font=ctk.CTkFont(family="Consolas", size=11))
        tb_logs.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")
        
        logs_text = "\n".join(self.logs)
        tb_logs.insert("0.0", logs_text)
        tb_logs.configure(state="disabled")
        tb_logs.see("end")
        
        btn_frame = ctk.CTkFrame(popup, fg_color="transparent")
        btn_frame.grid(row=2, column=0, pady=15, sticky="ew", padx=15)
        btn_frame.grid_columnconfigure((0, 1), weight=1)
        
        def save_log():
            filepath = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
                title="Save Logs to File"
            )
            if filepath:
                try:
                    with open(filepath, 'w', encoding='utf-8') as f:
                        f.write("\n".join(self.logs))
                    self.log_message(f"Logs saved to {os.path.basename(filepath)}")
                except Exception as e:
                    self.log_message(f"Failed to save logs: {str(e)}")
                    
        btn_save = ctk.CTkButton(
            btn_frame,
            text="Save Log to File",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#27AE60",
            hover_color="#219653",
            command=save_log
        )
        btn_save.grid(row=0, column=0, padx=10, sticky="ew")
        
        btn_close = ctk.CTkButton(
            btn_frame,
            text="Close",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            fg_color="#C0392B",
            hover_color="#A93226",
            command=popup.destroy
        )
        btn_close.grid(row=0, column=1, padx=10, sticky="ew")

    def _load_settings(self):
        self.api_key = ""
        self.engine_mode = "procedural"  # Default fallback mode
        self.trellis_version = "TRELLIS_V1"
        self.enable_perf_logging = True
        config_path = os.path.join("c:\\BrickGenius", "config.json")
        if os.path.isfile(config_path):
            try:
                with open(config_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.api_key = data.get("api_key", "")
                    self.engine_mode = data.get("engine_mode", "procedural")
                    self.selected_model = data.get("selected_model", "trellis")
                    self.resolution = int(data.get("resolution", 20))
                    self.trellis_version = data.get("trellis_version", "TRELLIS_V1")
                    self.enable_perf_logging = data.get("enable_perf_logging", True)
            except Exception:
                pass

    def _save_settings(self, api_key, engine_mode):
        self.api_key = api_key
        self.engine_mode = engine_mode
        config_path = os.path.join("c:\\BrickGenius", "config.json")
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "api_key": api_key, 
                    "engine_mode": engine_mode,
                    "selected_model": self.selected_model,
                    "resolution": self.resolution,
                    "trellis_version": getattr(self, 'trellis_version', 'TRELLIS_V1'),
                    "enable_perf_logging": getattr(self, 'enable_perf_logging', True)
                }, f, indent=4)
            self.log_message(f"Settings saved: Engine={engine_mode.upper()}")
        except Exception as e:
            self.log_message(f"Failed to save settings: {str(e)}")

    def _save_settings_silently(self, api_key, engine_mode):
        self.api_key = api_key
        self.engine_mode = engine_mode
        config_path = os.path.join("c:\\BrickGenius", "config.json")
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump({
                    "api_key": api_key, 
                    "engine_mode": engine_mode,
                    "selected_model": self.selected_model,
                    "resolution": self.resolution,
                    "trellis_version": getattr(self, 'trellis_version', 'TRELLIS_V1'),
                    "enable_perf_logging": getattr(self, 'enable_perf_logging', True)
                }, f, indent=4)
        except Exception:
            pass

    def _toggle_perf_logging(self):
        self.enable_perf_logging = self.perf_logging_var.get()
        self.log_message(f"Performance logging toggled to: {self.enable_perf_logging}")
        self._save_settings_silently(self.api_key, self.engine_mode)

    def _write_performance_log(self, perf_data):
        try:
            print("\n```\n")
            print("## Memory Metrics Over Time\n")
            print("| Timestamp | System RAM (Used/Total GB) | GPU VRAM (Active/Total GB) |")
            print("|---|---|---|")
            for entry in perf_data:
                t_str, ram_used, ram_tot, vram_used, vram_tot = entry
                ram_pct = (ram_used / ram_tot) * 100.0 if ram_tot > 0 else 0.0
                vram_pct = (vram_used / vram_tot) * 100.0 if vram_tot > 0 else 0.0
                
                ram_metric = f"{ram_used:.2f} / {ram_tot:.2f} GB ({ram_pct:.1f}%)"
                vram_metric = f"{vram_used:.2f} / {vram_tot:.2f} GB ({vram_pct:.1f}%)" if vram_tot > 0 else "N/A"
                print(f"| {t_str} | {ram_metric} | {vram_metric} |")
            print("")
        except Exception as e:
            print(f"[Warning] Failed to write performance run log: {str(e)}")

    def _show_api_settings(self):
        popup = ctk.CTkToplevel(self)
        popup.title("API & Engine Configuration")
        popup.geometry("500x300")
        popup.resizable(False, False)
        popup.after(200, lambda: popup.iconbitmap(None) if hasattr(popup, 'iconbitmap') else None)
        
        popup.grid_columnconfigure(0, weight=1)
        popup.grid_rowconfigure((0, 1, 2, 3, 4), weight=1)
        
        lbl_title = ctk.CTkLabel(
            popup,
            text="AI Engine Settings",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold")
        )
        lbl_title.grid(row=0, column=0, pady=10)
        
        # Engine selector
        frame_engine = ctk.CTkFrame(popup, fg_color="transparent")
        frame_engine.grid(row=1, column=0, pady=5)
        
        lbl_engine = ctk.CTkLabel(frame_engine, text="Generation Engine:", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"))
        lbl_engine.pack(side="left", padx=10)
        
        engine_var = tk.StringVar(value=self.engine_mode)
        combo_engine = ctk.CTkComboBox(
            frame_engine,
            values=["procedural", "gemini", "local"],
            variable=engine_var,
            width=180
        )
        combo_engine.pack(side="left", padx=10)
        
        # API Key entry
        frame_key = ctk.CTkFrame(popup, fg_color="transparent")
        frame_key.grid(row=2, column=0, pady=5)
        
        lbl_key = ctk.CTkLabel(frame_key, text="Gemini API Key:", font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"))
        lbl_key.pack(side="left", padx=10)
        
        entry_key = ctk.CTkEntry(
            frame_key,
            placeholder_text="Enter Gemini API key for Cloud conversion",
            width=250,
            show="*"
        )
        entry_key.pack(side="left", padx=10)
        if self.api_key:
            entry_key.insert(0, self.api_key)
            
        # Info label
        lbl_info = ctk.CTkLabel(
            popup,
            text="Local AI requires torch, torchvision, and tsr libraries.\nCloud AI requires internet connection and a valid Gemini API Key.",
            font=ctk.CTkFont(family="Segoe UI", size=10, slant="italic"),
            text_color="#888888"
        )
        lbl_info.grid(row=3, column=0, pady=5)
        
        def save():
            self._save_settings(entry_key.get().strip(), engine_var.get())
            popup.destroy()
            
        btn_save = ctk.CTkButton(
            popup,
            text="Save Settings",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#27AE60",
            hover_color="#219653",
            command=save
        )
        btn_save.grid(row=4, column=0, pady=15)

    def _show_compute_monitor(self):
        # Create a new top-level window
        monitor = ctk.CTkToplevel(self)
        monitor.title("Compute Performance Monitor")
        monitor.geometry("380x320")
        monitor.resizable(False, False)
        monitor.attributes("-topmost", True)
        
        # Heading
        lbl_title = ctk.CTkLabel(
            monitor,
            text="COMPUTE MONITOR",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color="#e67e22"
        )
        lbl_title.pack(pady=(20, 10))
        
        # Frame for stats
        stats_frame = ctk.CTkFrame(monitor, fg_color="#1a1a1a", border_width=1, border_color="#333333")
        stats_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        
        # RAM Stats
        lbl_ram = ctk.CTkLabel(
            stats_frame,
            text="System RAM: Loading...",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            anchor="w"
        )
        lbl_ram.pack(fill="x", padx=15, pady=(15, 2))
        
        ram_bar = ctk.CTkProgressBar(stats_frame, height=10, progress_color="#e67e22", fg_color="#333333")
        ram_bar.pack(fill="x", padx=15, pady=(0, 10))
        ram_bar.set(0)
        
        # GPU Name
        lbl_gpu_name = ctk.CTkLabel(
            stats_frame,
            text="GPU: Loading...",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888",
            anchor="w"
        )
        lbl_gpu_name.pack(fill="x", padx=15, pady=(5, 2))

        # VRAM Stats
        lbl_vram = ctk.CTkLabel(
            stats_frame,
            text="Active VRAM: Loading...",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            anchor="w"
        )
        lbl_vram.pack(fill="x", padx=15, pady=(0, 2))

        vram_bar = ctk.CTkProgressBar(stats_frame, height=10, progress_color="#27AE60", fg_color="#333333")
        vram_bar.pack(fill="x", padx=15, pady=(0, 15))
        vram_bar.set(0)
        
        # Function to update stats recursively
        def update_stats():
            if not monitor.winfo_exists():
                return
            
            # RAM using psutil
            try:
                import psutil
                ram = psutil.virtual_memory()
                ram_str = f"RAM: {ram.used / (1024**3):.2f} / {ram.total / (1024**3):.2f} GB ({ram.percent}%)"
                ram_percent = ram.percent / 100.0
            except Exception:
                ram_str = "RAM: N/A"
                ram_percent = 0.0
                
            # GPU VRAM using torch
            import torch
            if torch.cuda.is_available():
                try:
                    prop = torch.cuda.get_device_properties(0)
                    gpu_name = f"GPU: {prop.name}"
                    allocated = torch.cuda.memory_allocated(0)
                    reserved = torch.cuda.memory_reserved(0)
                    active = max(allocated, reserved)
                    total = prop.total_memory
                    vram_percent = active / total
                    vram_str = f"VRAM: {active / (1024**3):.2f} / {total / (1024**3):.2f} GB ({vram_percent * 100:.1f}%)"
                except Exception as e:
                    gpu_name = "GPU: Error reading device"
                    vram_str = "VRAM: Error"
                    vram_percent = 0.0
            else:
                gpu_name = "GPU: None (CPU Mode)"
                vram_str = "VRAM: N/A"
                vram_percent = 0.0
                
            lbl_ram.configure(text=ram_str)
            ram_bar.set(ram_percent)
            lbl_gpu_name.configure(text=gpu_name)
            lbl_vram.configure(text=vram_str)
            vram_bar.set(vram_percent)
            
            # Update every 1000ms
            monitor.after(1000, update_stats)
            
        update_stats()

    def _menu_new_project(self):
        if self.selected_filepath:
            import subprocess
            try:
                python_exe = sys.executable
                script_path = os.path.abspath(__file__)
                subprocess.Popen([python_exe, script_path])
                self.log_message("Opened a new project window.")
            except Exception as e:
                self.log_message(f"Failed to open new window: {str(e)}")
        else:
            self._pause_anim()
            # Reset model actors
            if hasattr(self, 'bricks') and self.bricks:
                for layer in self.bricks:
                    for actor in layer:
                        self.plotter.remove_actor(actor)
            self.bricks = []
            self.logical_bricks = []
            
            # Reset mesh actor
            if hasattr(self, 'mesh_actor') and self.mesh_actor:
                try:
                    self.plotter.remove_actor(self.mesh_actor)
                except Exception:
                    pass
                self.mesh_actor = None
                
            self.selected_filepath = ""
            self.mesh_generated = False
            
            # Reset UI back to drop frame
            self.tk_frame.grid_forget()
            self.drop_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
            
            # Update labels
            self.drop_title.configure(text="Drag & Drop Image File Here")
            self.img_preview_label.configure(image=None, text="No Image Selected")
            self.btn_convert.configure(state="disabled", text="Generate 3D Model", fg_color="#4F5D53", command=self._start_3d_generation)
            self.btn_sidebar_convert.configure(state="disabled", fg_color="#4F5D53")
            self.btn_sidebar_regenerate.configure(state="disabled", fg_color="#4F5D53")
            self.btn_export_mesh.configure(state="disabled")
            self.progress_bar.set(0.0)
            self.lbl_progress.configure(text="Ready")
            
            # Disable bottom playback and export controls
            for btn in [self.btn_play, self.btn_pause, self.btn_stop, self.btn_rewind, self.btn_export]:
                btn.configure(state="disabled")
            
            self.plotter.render()
            self.log_message("New project created. Ready for image drag-and-drop.")

    def _menu_save_project(self):
        if not self.logical_bricks:
            self.log_message("No model to save. Please convert an image first.")
            return
        filepath = filedialog.asksaveasfilename(
            defaultextension=".bgp",
            filetypes=[("BrickGenius Project", "*.bgp"), ("All Files", "*.*")],
            title="Save BrickGenius Project"
        )
        if filepath:
            try:
                project_data = {
                    'image_file': self.selected_filepath,
                    'engine_mode': self.engine_mode,
                    'parts': self.logical_bricks
                }
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(project_data, f, indent=4)
                self.log_message(f"Project saved successfully: {os.path.basename(filepath)}")
            except Exception as e:
                self.log_message(f"Failed to save project: {str(e)}")

    def _build_ui(self):
        # ==========================================
        # Custom Dark-Themed Top Navbar / Menu Bar
        # ==========================================
        self.custom_menu_bar = ctk.CTkFrame(self, height=40, corner_radius=0, fg_color="#1e1e1e", border_width=1, border_color="#2b2b2b")
        self.custom_menu_bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.custom_menu_bar.grid_rowconfigure(0, weight=1)
        
        # App logo / name on left
        lbl_logo = ctk.CTkLabel(
            self.custom_menu_bar, 
            text="BrickGenius", 
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"),
            text_color="#e67e22"
        )
        lbl_logo.pack(side="left", padx=(15, 20), pady=5)
        
        button_style = {
            "fg_color": "transparent",
            "hover_color": "#2a2a2a",
            "text_color": "#ffffff",
            "font": ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            "width": 60,
            "height": 30,
            "corner_radius": 6
        }
        
        # Styling parameters for the menus
        menu_kwargs = {
            "tearoff": 0,
            "bg": "#1e1e1e",
            "fg": "#ffffff",
            "activebackground": "#2c3e50",
            "activeforeground": "#ffffff",
            "selectcolor": "#2c3e50",
            "font": ("Segoe UI", 11),
            "relief": "flat",
            "borderwidth": 0,
            "activeborderwidth": 0
        }
        
        # Dropdown Menus
        self.file_menu = tk.Menu(self, **menu_kwargs)
        self.file_menu.add_command(label="New Project", command=self._menu_new_project)
        self.file_menu.add_command(label="Save Project...", command=self._menu_save_project)
        self.file_menu.add_separator()
        
        self.export_menu = tk.Menu(self.file_menu, **menu_kwargs)
        self.file_menu.add_cascade(label="Export As", menu=self.export_menu)
        self.export_menu.add_command(label="LDraw (.ldr)...", command=self._handle_export)
        self.export_menu.add_command(label="Stud.io (.io)...", command=self._handle_export_io)
        
        self.file_menu.add_separator()
        self.file_menu.add_command(label="Exit", command=self._on_closing)
        
        self.settings_menu = tk.Menu(self, **menu_kwargs)
        self.settings_menu.add_command(label="API & Engine Settings...", command=self._show_api_settings)
        self.settings_menu.add_command(label="Compute Monitor...", command=self._show_compute_monitor)
        self.perf_logging_var = tk.BooleanVar(value=self.enable_perf_logging)
        self.settings_menu.add_checkbutton(label="Performance Log", variable=self.perf_logging_var, command=self._toggle_perf_logging)
        
        self.view_menu = tk.Menu(self, **menu_kwargs)
        self.view_menu.add_command(label="View Log", command=self._show_log_popup)
        
        def show_dropdown_menu(btn, menu):
            self.update_idletasks()
            x = btn.winfo_rootx()
            y = btn.winfo_rooty() + btn.winfo_height()
            menu.post(x, y)
            
        btn_file = ctk.CTkButton(self.custom_menu_bar, text="File", **button_style)
        btn_file.configure(command=lambda: show_dropdown_menu(btn_file, self.file_menu))
        btn_file.pack(side="left", padx=5, pady=5)
        
        btn_settings = ctk.CTkButton(self.custom_menu_bar, text="Settings", **button_style)
        btn_settings.configure(command=lambda: show_dropdown_menu(btn_settings, self.settings_menu))
        btn_settings.pack(side="left", padx=5, pady=5)
        
        btn_view = ctk.CTkButton(self.custom_menu_bar, text="View", **button_style)
        btn_view.configure(command=lambda: show_dropdown_menu(btn_view, self.view_menu))
        btn_view.pack(side="left", padx=5, pady=5)

        # ==========================================
        # 3D Viewer Container 
        # ==========================================
        self.viewer_frame = ctk.CTkFrame(
            self, 
            corner_radius=15, 
            fg_color="#1a1a1a", 
            border_width=2,
            border_color="#333333"
        )
        self.viewer_frame.grid(row=1, column=0, padx=(20, 10), pady=(10, 10), sticky="nsew")
        self.viewer_frame.grid_rowconfigure(0, weight=1)
        self.viewer_frame.grid_columnconfigure(0, weight=1)
        
        # 1. Step 1: Drag & Drop Area (drop_frame)
        self.drop_frame = ctk.CTkFrame(
            self.viewer_frame,
            corner_radius=12,
            fg_color="#1e1e1e"
        )
        self.drop_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.drop_frame.grid_rowconfigure((0, 1, 2, 3), weight=1)
        self.drop_frame.grid_columnconfigure(0, weight=1)
        
        self.drop_title = ctk.CTkLabel(
            self.drop_frame,
            text="Drag & Drop Image File Here",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color="#cccccc"
        )
        self.drop_title.grid(row=0, column=0, pady=(40, 10))
        
        self.img_preview_label = ctk.CTkLabel(
            self.drop_frame,
            text="No Image Selected",
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="normal"),
            text_color="#666666"
        )
        self.img_preview_label.grid(row=1, column=0, pady=10)
        
        self.btn_browse = ctk.CTkButton(
            self.drop_frame,
            text="Browse Image File",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#34495E",
            hover_color="#2C3E50",
            width=150,
            height=36,
            command=self._handle_browse
        )
        self.btn_browse.grid(row=2, column=0, pady=10)
        
        self.btn_convert = ctk.CTkButton(
            self.drop_frame,
            text="Generate 3D Model",
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            fg_color="#4F5D53",  # disabled/muted green initially
            hover_color="#219653",
            state="disabled",
            width=200,
            height=45,
            command=self._start_3d_generation
        )
        self.btn_convert.grid(row=3, column=0, pady=(10, 40))
        
        # 2. Step 2: 3D Viewport Frame (tk_frame) - initially not gridded
        self.tk_frame = tk.Frame(self.viewer_frame, bg="#1e1e1e")
        
        # Zoom Control UI Container - Packed directly below PyVista viewer to avoid VTK occlusion
        self.zoom_frame = ctk.CTkFrame(
            self.tk_frame,
            height=40,
            fg_color="#1e1e1e",
            border_width=0,
            corner_radius=0
        )
        self.zoom_frame.pack(side="bottom", fill="x")
        self.zoom_frame.pack_propagate(False)
        
        self.btn_zoom_in = ctk.CTkButton(
            self.zoom_frame,
            text="+",
            width=30,
            height=30,
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            fg_color="transparent",
            hover_color="#404040",
            command=lambda: self._step_zoom(1)
        )
        self.btn_zoom_in.pack(side="right", padx=(0, 15), pady=5)
        
        self.zoom_combobox = ctk.CTkComboBox(
            self.zoom_frame,
            values=["Zoom to fit", "25%", "50%", "75%", "100%", "150%", "200%"],
            command=self.update_camera_zoom,
            width=110,
            height=30,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="#2b2b2b",
            border_width=0,
            button_color="#2b2b2b",
            button_hover_color="#404040"
        )
        self.zoom_combobox.set("Zoom to fit")
        self.zoom_combobox.pack(side="right", padx=5, pady=5)
        
        self.btn_zoom_out = ctk.CTkButton(
            self.zoom_frame,
            text="-",
            width=30,
            height=30,
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            fg_color="transparent",
            hover_color="#404040",
            command=lambda: self._step_zoom(-1)
        )
        self.btn_zoom_out.pack(side="right", padx=0, pady=5)
        
        # Sub-frame for Azimuth/Elevation camera controls (packed to the left)
        self.camera_control_frame = ctk.CTkFrame(
            self.zoom_frame,
            fg_color="transparent",
            height=30
        )
        self.camera_control_frame.pack(side="left", padx=15, pady=5)
        
        # Azimuth cluster
        lbl_azimuth = ctk.CTkLabel(
            self.camera_control_frame,
            text="Azimuth:",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_azimuth.pack(side="left", padx=(5, 5))
        
        self.azimuth_slider = ctk.CTkSlider(
            self.camera_control_frame,
            from_=0,
            to=360,
            number_of_steps=360,
            width=100,
            command=self._on_azimuth_slider_change
        )
        self.azimuth_slider.set(45)
        self.azimuth_slider.pack(side="left", padx=5)
        
        self.azimuth_entry = ctk.CTkEntry(
            self.camera_control_frame,
            width=40,
            height=25,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="#2b2b2b",
            border_width=0
        )
        self.azimuth_entry.insert(0, "45")
        self.azimuth_entry.pack(side="left", padx=(0, 15))
        self.azimuth_entry.bind("<Return>", self._on_azimuth_entry_return)
        
        # Elevation cluster
        lbl_elevation = ctk.CTkLabel(
            self.camera_control_frame,
            text="Elev:",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_elevation.pack(side="left", padx=(5, 5))
        
        self.elevation_slider = ctk.CTkSlider(
            self.camera_control_frame,
            from_=-90,
            to=90,
            number_of_steps=180,
            width=100,
            command=self._on_elevation_slider_change
        )
        self.elevation_slider.set(25)
        self.elevation_slider.pack(side="left", padx=5)
        
        self.elevation_entry = ctk.CTkEntry(
            self.camera_control_frame,
            width=40,
            height=25,
            font=ctk.CTkFont(family="Segoe UI", size=11),
            fg_color="#2b2b2b",
            border_width=0
        )
        self.elevation_entry.insert(0, "25")
        self.elevation_entry.pack(side="left", padx=0)
        self.elevation_entry.bind("<Return>", self._on_elevation_entry_return)
        
        # Register Drag and Drop events (bound to main window for maximum coverage)
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self._on_file_drop)
        
        # ==========================================
        # Right Control Sidebar Frame
        # ==========================================
        self.sidebar_frame = ctk.CTkScrollableFrame(
            self, 
            width=240, 
            corner_radius=15, 
            fg_color="#1a1a1a", 
            border_width=2,
            border_color="#333333"
        )
        self.sidebar_frame.grid(row=1, column=1, padx=(10, 20), pady=(10, 10), sticky="nsew")
        
        # Sidebar Title
        lbl_sidebar_title = ctk.CTkLabel(
            self.sidebar_frame,
            text="Generation Settings",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color="#e67e22"
        )
        lbl_sidebar_title.pack(anchor="w", padx=20, pady=(20, 15))
        
        # Divider line
        div1 = ctk.CTkFrame(self.sidebar_frame, height=2, fg_color="#2b2b2b")
        div1.pack(fill="x", padx=15, pady=(0, 15))
        
        # 1. 3D Model Selection
        lbl_model_sel = ctk.CTkLabel(
            self.sidebar_frame,
            text="3D GENERATIVE MODEL",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_model_sel.pack(anchor="w", padx=20, pady=(0, 5))
        
        initial_model = "Hunyuan3D" if self.selected_model.lower() == "hunyuan3d" else self.selected_model.capitalize()
        self.model_var = tk.StringVar(value=initial_model)
        
        def on_model_changed(value):
            self.selected_model = value.lower()
            self.log_message(f"Selected model: {self.selected_model.upper()}")
            self._save_settings_silently(self.api_key, self.engine_mode)
            if hasattr(self, 'trellis_ver_frame'):
                if self.selected_model in ['tripo', 'hunyuan3d']:
                    self.trellis_ver_frame.pack_forget()
                else:
                    self.trellis_ver_frame.pack(fill="x", padx=0, pady=0, after=self.engine_combo)
            
        self.segmented_model = ctk.CTkSegmentedButton(
            self.sidebar_frame,
            values=["Trellis", "Tripo", "Hunyuan3D"],
            variable=self.model_var,
            command=on_model_changed,
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold")
        )
        self.segmented_model.pack(fill="x", padx=20, pady=(0, 20))
        
        # 2. Engine Mode Selection
        lbl_engine_sel = ctk.CTkLabel(
            self.sidebar_frame,
            text="AI ENGINE MODE",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_engine_sel.pack(anchor="w", padx=20, pady=(0, 5))
        
        def on_engine_changed(value):
            self.engine_mode = value
            self.log_message(f"AI Engine changed to: {value.upper()}")
            self._save_settings_silently(self.api_key, self.engine_mode)
            
        self.engine_combo = ctk.CTkComboBox(
            self.sidebar_frame,
            values=["procedural", "gemini", "local"],
            command=on_engine_changed,
            font=ctk.CTkFont(family="Segoe UI", size=12)
        )
        self.engine_combo.set(self.engine_mode)
        self.engine_combo.pack(fill="x", padx=20, pady=(0, 20))

        # 2b. Trellis Version Selection Container Frame
        self.trellis_ver_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        
        lbl_trellis_ver = ctk.CTkLabel(
            self.trellis_ver_frame,
            text="TRELLIS VERSION",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_trellis_ver.pack(anchor="w", padx=20, pady=(0, 5))
        
        def on_trellis_version_changed(value):
            self.trellis_version = value
            self.log_message(f"Trellis Version changed to: {value}")
            self._save_settings_silently(self.api_key, self.engine_mode)
            
        self.trellis_version_combo = ctk.CTkComboBox(
            self.trellis_ver_frame,
            values=["TRELLIS_V1", "TRELLIS_V2"],
            command=on_trellis_version_changed,
            font=ctk.CTkFont(family="Segoe UI", size=12)
        )
        self.trellis_version_combo.set(getattr(self, 'trellis_version', 'TRELLIS_V1'))
        self.trellis_version_combo.pack(fill="x", padx=20, pady=(0, 20))

        if self.selected_model == 'trellis':
            self.trellis_ver_frame.pack(fill="x", padx=0, pady=0, after=self.engine_combo)
        
        # 3. Real-World Size Slider (visible during Step 1: Mesh Generation)
        self.size_slider_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        
        lbl_size_title = ctk.CTkLabel(
            self.size_slider_frame,
            text="REAL-WORLD SIZE (CM)",
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            text_color="#888888"
        )
        lbl_size_title.pack(anchor="w", padx=20, pady=(0, 5))
        
        self.lbl_size_value = ctk.CTkLabel(
            self.size_slider_frame,
            text=f"{self.real_world_size_cm} cm",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#ffffff"
        )
        
        def on_size_changed(val):
            self.update_mesh_scale(val)
            
        self.size_slider = ctk.CTkSlider(
            self.size_slider_frame,
            from_=5,
            to=100,
            number_of_steps=19,
            command=on_size_changed
        )
        self.size_slider.set(self.real_world_size_cm)
        self.size_slider.pack(fill="x", padx=20, pady=(0, 5))
        self.lbl_size_value.pack(anchor="w", padx=20, pady=(0, 25))
        
        # Show size slider by default (Step 1 state)
        self.size_slider_frame.pack(fill="x", padx=0, pady=0)
        
        # Divider line before action buttons
        self.div2 = ctk.CTkFrame(self.sidebar_frame, height=2, fg_color="#2b2b2b")
        self.div2.pack(fill="x", padx=15, pady=(0, 20))
        
        # 4. Action Buttons Frame
        btn_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        btn_frame.pack(fill="x", side="bottom", padx=20, pady=25)
        
        self.btn_sidebar_regenerate = ctk.CTkButton(
            btn_frame,
            text="Regenerate Model",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#34495E",
            hover_color="#2C3E50",
            state="disabled",
            height=40,
            command=self._start_3d_generation
        )
        self.btn_sidebar_regenerate.pack(fill="x", pady=(0, 10))
        
        self.btn_export_mesh = ctk.CTkButton(
            btn_frame,
            text="Export Mesh (.obj / .stl)",
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#34495E",
            hover_color="#2C3E50",
            state="disabled",
            height=40,
            command=self._export_mesh_dialog
        )
        self.btn_export_mesh.pack(fill="x", pady=(0, 10))
        
        self.btn_sidebar_convert = ctk.CTkButton(
            btn_frame,
            text="Convert to LEGO",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            fg_color="#4F5D53",  # disabled/muted green initially
            hover_color="#219653",
            state="disabled",
            height=45,
            command=self._start_lego_conversion
        )
        self.btn_sidebar_convert.pack(fill="x")

        self.btn_back_to_mesh = ctk.CTkButton(
            btn_frame,
            text="Back to Mesh Edit",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            fg_color="#D35400",  # prominent/distinct back button color
            hover_color="#A04000",
            height=45,
            command=self._back_to_mesh_edit
        )
        
        # ==========================================
        # Bottom Playback and Export Control Bar
        # ==========================================
        self.control_bar = ctk.CTkFrame(self, corner_radius=15, height=80)
        self.control_bar.grid(row=2, column=0, columnspan=2, padx=20, pady=(0, 20), sticky="ew")
        self.control_bar.grid_columnconfigure(4, weight=1)
        
        button_kwargs = {
            "width": 75, 
            "height": 36, 
            "font": ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            "corner_radius": 8,
            "state": "disabled"  # disabled until conversion starts/completes
        }
        
        # Playback Controls
        self.btn_play = ctk.CTkButton(self.control_bar, text="Play", **button_kwargs, command=self._play_anim)
        self.btn_play.grid(row=0, column=0, padx=(15, 5), pady=20)
        
        self.btn_pause = ctk.CTkButton(self.control_bar, text="Pause", **button_kwargs, command=self._pause_anim)
        self.btn_pause.grid(row=0, column=1, padx=5, pady=20)
        
        self.btn_stop = ctk.CTkButton(self.control_bar, text="Stop", **button_kwargs, command=self._stop_anim)
        self.btn_stop.grid(row=0, column=2, padx=5, pady=20)
        
        self.btn_rewind = ctk.CTkButton(self.control_bar, text="Rewind", **button_kwargs, command=self._rewind_anim)
        self.btn_rewind.grid(row=0, column=3, padx=5, pady=20)
        
        # Animation Progress Bar container
        self.progress_frame = ctk.CTkFrame(self.control_bar, fg_color="transparent")
        self.progress_frame.grid(row=0, column=4, padx=20, pady=10, sticky="ew")
        self.progress_frame.grid_columnconfigure(0, weight=1)
        
        self.lbl_progress = ctk.CTkLabel(
            self.progress_frame,
            text="Ready",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color="#aaaaaa"
        )
        self.lbl_progress.grid(row=0, column=0, sticky="w", pady=(0, 2))
        
        self.progress_bar = ctk.CTkProgressBar(self.progress_frame, height=12, corner_radius=6)
        self.progress_bar.grid(row=1, column=0, sticky="ew")
        self.progress_bar.set(0.0)
        
        # Prominent Export Button
        self.btn_export = ctk.CTkButton(
            self.control_bar, 
            text="Export LDraw", 
            width=130, 
            height=42, 
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            fg_color="#D35400",       # Distinct prominent color (burnt orange)
            hover_color="#E67E22",
            corner_radius=10,
            state="disabled",
            command=self._handle_export
        )
        self.btn_export.grid(row=0, column=5, padx=(5, 15), pady=18)

    def _step_zoom(self, direction):
        if not hasattr(self, 'zoom_combobox'): return
        current_val = self.zoom_combobox.get()
        values = ["25%", "50%", "75%", "100%", "150%", "200%"]
        
        if current_val == "Zoom to fit":
            current_idx = 3 # Default step from 100%
        else:
            try:
                # Find closest percentage
                val_float = float(current_val.replace('%', '').strip())
                closest_idx = 0
                min_diff = float('inf')
                for i, v in enumerate(values):
                    v_float = float(v.replace('%', ''))
                    if abs(v_float - val_float) < min_diff:
                        min_diff = abs(v_float - val_float)
                        closest_idx = i
                current_idx = closest_idx
            except ValueError:
                current_idx = 3
                
        next_idx = max(0, min(len(values) - 1, current_idx + direction))
        new_val = values[next_idx]
        self.zoom_combobox.set(new_val)
        self.update_camera_zoom(new_val)

    def update_camera_zoom(self, value):
        self.update_camera_from_spherical()

    def _on_azimuth_slider_change(self, value):
        val_deg = int(float(value))
        self.azimuth_entry.delete(0, tk.END)
        self.azimuth_entry.insert(0, str(val_deg))
        self.update_camera_from_spherical()

    def _on_azimuth_entry_return(self, event):
        try:
            val_deg = float(self.azimuth_entry.get())
            val_deg = max(0.0, min(360.0, val_deg))
            self.azimuth_slider.set(val_deg)
            self.azimuth_entry.delete(0, tk.END)
            self.azimuth_entry.insert(0, str(int(val_deg)))
            self.update_camera_from_spherical()
        except ValueError:
            pass

    def _on_elevation_slider_change(self, value):
        val_deg = int(float(value))
        self.elevation_entry.delete(0, tk.END)
        self.elevation_entry.insert(0, str(val_deg))
        self.update_camera_from_spherical()

    def _on_elevation_entry_return(self, event):
        try:
            val_deg = float(self.elevation_entry.get())
            val_deg = max(-90.0, min(90.0, val_deg))
            self.elevation_slider.set(val_deg)
            self.elevation_entry.delete(0, tk.END)
            self.elevation_entry.insert(0, str(int(val_deg)))
            self.update_camera_from_spherical()
        except ValueError:
            pass

    def update_camera_from_spherical(self, *args):
        if not hasattr(self, 'plotter') or not self.plotter:
            return
            
        import numpy as np
        import math
        
        try:
            # Step 1: Get Angles from sliders (in degrees) and convert to radians
            azimuth_deg = self.azimuth_slider.get() if hasattr(self, 'azimuth_slider') else 45.0
            elevation_deg = self.elevation_slider.get() if hasattr(self, 'elevation_slider') else 25.0
            
            azimuth_rad = math.radians(azimuth_deg)
            elevation_rad = math.radians(elevation_deg)
            
            # Step 2: Temporarily hide baseplate actors to isolate bounds
            grid_vis = self.grid_actor.GetVisibility() if hasattr(self, 'grid_actor') and self.grid_actor else True
            plane_vis = self.plane_actor.GetVisibility() if hasattr(self, 'plane_actor') and self.plane_actor else True
            studs_vis = self.studs_actor.GetVisibility() if hasattr(self, 'studs_actor') and self.studs_actor else True

            if hasattr(self, 'grid_actor') and self.grid_actor:
                self.grid_actor.SetVisibility(False)
            if hasattr(self, 'plane_actor') and self.plane_actor:
                self.plane_actor.SetVisibility(False)
            if hasattr(self, 'studs_actor') and self.studs_actor:
                self.studs_actor.SetVisibility(False)

            # Get visible actors bounding box
            ignored_actors = []
            if hasattr(self, 'grid_actor') and self.grid_actor:
                ignored_actors.append(self.grid_actor)
            if hasattr(self, 'plane_actor') and self.plane_actor:
                ignored_actors.append(self.plane_actor)
            if hasattr(self, 'studs_actor') and self.studs_actor:
                ignored_actors.append(self.studs_actor)
                
            bounds_list = None
            for actor in self.plotter.renderer.actors.values():
                if actor in ignored_actors:
                    continue
                if not actor.GetVisibility():
                    continue
                # Skip 2D actors or text actors
                if actor.__class__.__name__ in ['vtkTextActor', 'vtkActor2D', 'vtkScalarBarActor']:
                    continue
                if hasattr(actor, 'bounds'):
                    b = actor.bounds
                    if b and b[0] <= b[1] and b[2] <= b[3] and b[4] <= b[5]:
                        if bounds_list is None:
                            bounds_list = list(b)
                        else:
                            bounds_list[0] = min(bounds_list[0], b[0])
                            bounds_list[1] = max(bounds_list[1], b[1])
                            bounds_list[2] = min(bounds_list[2], b[2])
                            bounds_list[3] = max(bounds_list[3], b[3])
                            bounds_list[4] = min(bounds_list[4], b[4])
                            bounds_list[5] = max(bounds_list[5], b[5])
            
            if bounds_list:
                center_x = (bounds_list[0] + bounds_list[1]) / 2.0
                center_y = (bounds_list[2] + bounds_list[3]) / 2.0
                center_z = (bounds_list[4] + bounds_list[5]) / 2.0
                
                dx = bounds_list[1] - bounds_list[0]
                dy = bounds_list[3] - bounds_list[2]
                dz = bounds_list[5] - bounds_list[4]
                max_dimension = max(dx, dy, dz)
                if max_dimension == 0:
                    max_dimension = 1.0
            else:
                center_x, center_y, center_z = 0.0, 0.0, 0.0
                max_dimension = 1.0

            # Get distance multiplier based on bounding box dimension and active zoom factor
            distance_baseline = max_dimension * 2.0
            
            zoom_val = "Zoom to fit"
            if hasattr(self, 'zoom_combobox'):
                zoom_val = self.zoom_combobox.get()
                
            zoom_factor = 1.0
            if zoom_val and zoom_val != "Zoom to fit":
                try:
                    zoom_percent = float(zoom_val.replace('%', '').strip())
                    if zoom_percent > 0:
                        zoom_factor = zoom_percent / 100.0
                except ValueError:
                    pass

            distance = distance_baseline / zoom_factor

            # Step 3: Spherical to Cartesian calculation for Z-up coordinate system
            cam_x = center_x + distance * math.cos(elevation_rad) * math.sin(azimuth_rad)
            cam_y = center_y + distance * math.cos(elevation_rad) * math.cos(azimuth_rad)
            cam_z = center_z + distance * math.sin(elevation_rad)

            # Step 4: Apply camera coordinates
            self.plotter.camera.focal_point = (center_x, center_y, center_z)
            self.plotter.camera.up = (0, 0, 1)
            self.plotter.camera.position = (cam_x, cam_y, cam_z)
            self.plotter.camera.view_angle = 45

            # Step 5: Recalculate clipping planes while baseplate is hidden to fix VTK slicing
            if hasattr(self.plotter, 'reset_camera_clipping_range'):
                self.plotter.reset_camera_clipping_range()
            else:
                self.plotter.renderer.ResetCameraClippingRange()

            # Restore baseplate visibility
            if hasattr(self, 'grid_actor') and self.grid_actor:
                self.grid_actor.SetVisibility(grid_vis)
            if hasattr(self, 'plane_actor') and self.plane_actor:
                self.plane_actor.SetVisibility(plane_vis)
            if hasattr(self, 'studs_actor') and self.studs_actor:
                self.studs_actor.SetVisibility(studs_vis)

        except Exception as e:
            print(f"[Camera Spherical Error] {str(e)}")
            import traceback
            traceback.print_exc()

        self.plotter.render()
        if hasattr(self, 'vtk_widget') and self.vtk_widget:
            self.vtk_widget.render()

    def _init_3d_viewport(self):
        """Initializes PyVista integrated with Tkinter using a custom PyVistaTkWidget."""
        try:
            import vtkmodules
            os.add_dll_directory(os.path.dirname(vtkmodules.__file__))
        except Exception:
            pass
        import pyvista as pv
        
        # Fix: passing off_screen=True to constructor prevents the separate win32 window
        self.plotter = pv.Plotter(off_screen=True)
        self.plotter.set_background("#1e1e1e")
        
        # Link PyVista's render window to Tkinter's Widget
        self.vtk_widget = PyVistaTkWidget(
            self.tk_frame, 
            self.plotter, 
            width=800, height=600
        )
        self.vtk_widget.pack(side="top", fill="both", expand=True)
        
        # Draw Custom LEGO Baseplate (almost black solid plane + grid spaced at 1.6cm / 0.16 units)
        import numpy as np
        grid_spacing = 0.16
        grid_res = 624  # Massive resolution for infinite baseplate appearance
        grid_size = grid_res * grid_spacing  # ~99.84 units
        grid = pv.Plane(i_size=grid_size, j_size=grid_size, i_resolution=grid_res, j_resolution=grid_res)
        self.grid_actor = self.plotter.add_mesh(grid, style='wireframe', color='#262626', line_width=1.0)
        
        solid_plane = pv.Plane(i_size=grid_size, j_size=grid_size)
        self.plane_actor = self.plotter.add_mesh(solid_plane, color='#0f0f0f')
        
        # Add 3D LEGO studs gridded perfectly inside the cells (4 studs per 1.6cm / 0.16 unit square)
        stud_positions = []
        half_num = 30  # Covers central 60x60 cells (9.6m x 9.6m physical size!)
        for i in range(-half_num, half_num):
            for j in range(-half_num, half_num):
                # Bottom-left corner of the grid cell
                bx = i * grid_spacing
                by = j * grid_spacing
                # 4 studs per cell (centered offsets of 0.04 and 0.12 units)
                stud_positions.append([bx + 0.04, by + 0.04, 0.005])
                stud_positions.append([bx + 0.12, by + 0.04, 0.005])
                stud_positions.append([bx + 0.04, by + 0.12, 0.005])
                stud_positions.append([bx + 0.12, by + 0.12, 0.005])
                
        point_cloud = pv.PolyData(np.array(stud_positions))
        # High-resolution cylinder for studs as memory usage is optimized via glyphs
        stud_geom = pv.Cylinder(radius=0.022, height=0.01, direction=(0.0, 0.0, 1.0), resolution=24)
        glyphs = point_cloud.glyph(geom=stud_geom)
        self.studs_actor = self.plotter.add_mesh(glyphs, color='#181818', specular=0.4, specular_power=10)
        
        # Add embedded 3D instruction text
        self.status_text_actor = self.plotter.add_text(
            "Generating Model...", 
            position='upper_edge', 
            font_size=12, 
            color='#999999'
        )
        
        self.plotter.view_isometric()
        # Zoom to a tight, localized area in center of baseplate to avoid massive initial overview
        self.plotter.reset_camera(bounds=[-1.5, 1.5, -1.5, 1.5, 0, 3.0])
        self.vtk_widget.Initialize()

    def _on_file_drop(self, event):
        """Triggered when a file is dropped into the Window."""
        if self.is_processing:
            return
        
        file_path = event.data.strip("{}")
        self._load_selected_file(file_path)

    def _handle_browse(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.webp"), ("All Files", "*.*")],
            title="Select Image File"
        )
        if file_path:
            self._load_selected_file(file_path)

    def _load_selected_file(self, file_path):
        self._pause_anim()
        
        # Reset view back to drop frame if we were in 3D mode
        self.tk_frame.grid_forget()
        self.drop_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        self.selected_filepath = file_path
        filename = os.path.basename(file_path)
        
        # Disable playback buttons
        for btn in [self.btn_play, self.btn_pause, self.btn_stop, self.btn_rewind, self.btn_export]:
            btn.configure(state="disabled")
        
        # Update labels
        self.drop_title.configure(text=f"Selected: {filename}")
        
        # Load and resize image preview
        try:
            pil_img = Image.open(file_path)
            w, h = pil_img.size
            aspect = w / h
            if w > h:
                new_w = min(w, 300)
                new_h = int(new_w / aspect)
            else:
                new_h = min(h, 300)
                new_w = int(new_h * aspect)
            
            self.preview_ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(new_w, new_h))
            self.img_preview_label.configure(image=self.preview_ctk_img, text="")
        except Exception as e:
            self.img_preview_label.configure(image=None, text=f"Preview error: {str(e)}")
            
        self.btn_convert.configure(state="normal", text="Generate 3D Model", fg_color="#27AE60", command=self._start_3d_generation)
        self.btn_sidebar_convert.configure(state="disabled", fg_color="#4F5D53")
        self.btn_sidebar_regenerate.configure(state="normal", fg_color="#34495E")
        self.btn_export_mesh.configure(state="disabled")
        self.progress_bar.set(0.0)
        self.mesh_generated = False

    def _start_3d_generation(self):
        if not self.selected_filepath:
            return
            
        filename = os.path.basename(self.selected_filepath)
        
        # Swap steps
        self.drop_frame.grid_forget()
        self.tk_frame.grid(row=0, column=0, sticky="nsew", padx=3, pady=3)
        
        # Clear logs and reset progress
        self.logs = []
        self.log_message(f"Starting Phase 1: 3D Mesh Generation pipeline using {self.selected_model.upper()}...")
        
        self.status_text_actor.set_text('upper_edge', f"Generating 3D model ({self.selected_model.upper()}) for: {filename}...\nPlease wait.")
        self.plotter.render()
        
        # Start Phase 1 in background thread
        threading.Thread(target=self._generate_3d_mesh_task, args=(filename, self.selected_filepath), daemon=True).start()

    def _generate_3d_mesh_task(self, filename, filepath):
        self.is_processing = True
        self.mesh_generated = False
        self.after(0, lambda: self.progress_bar.set(0.1))
        self.log_message(f"Phase 1: Generating 3D Mesh using {self.selected_model.upper()} model ({self.engine_mode.upper()} engine)...")
        
        # Performance Logging Setup
        perf_data = []
        stop_logging = threading.Event()
        
        def log_perf_loop():
            import time
            import psutil
            import torch
            while not stop_logging.is_set():
                try:
                    # Capture System RAM
                    ram = psutil.virtual_memory()
                    ram_val = ram.used / (1024**3)
                    ram_total = ram.total / (1024**3)
                    
                    # Capture VRAM
                    if torch.cuda.is_available():
                        allocated = torch.cuda.memory_allocated(0)
                        reserved = torch.cuda.memory_reserved(0)
                        active = max(allocated, reserved) / (1024**3)
                        total = torch.cuda.get_device_properties(0).total_memory / (1024**3)
                    else:
                        active = 0.0
                        total = 0.0
                        
                    perf_data.append((time.strftime("%H:%M:%S"), ram_val, ram_total, active, total))
                except Exception:
                    pass
                time.sleep(1)
                
        if getattr(self, 'enable_perf_logging', True):
            threading.Thread(target=log_perf_loop, daemon=True).start()
        
        try:
            scratch_dir = "C:/BrickGenius/scratch"
            os.makedirs(scratch_dir, exist_ok=True)
            temp_mesh_path = "temp_actual_ai_mesh.glb"
            
            # Clear previous mesh actor or lego actors
            self.after(0, self._clear_all_viewport_actors)
            
            if self.engine_mode == "local":
                if self.selected_model == "tripo":
                    self._run_local_tripo_mesh_generation(filename, filepath, temp_mesh_path)
                elif self.selected_model == "hunyuan3d":
                    self._run_local_hunyuan_mesh_generation(filename, filepath, temp_mesh_path)
                else:
                    self._run_local_trellis_mesh_generation(filename, filepath, temp_mesh_path)
            elif self.engine_mode == "gemini":
                self._run_gemini_mesh_generation(filename, filepath, temp_mesh_path)
            else: # procedural
                if self.selected_model == "tripo":
                    self._run_procedural_tripo_mesh_generation(filename, filepath, temp_mesh_path)
                elif self.selected_model == "hunyuan3d":
                    self._run_local_hunyuan_mesh_generation(filename, filepath, temp_mesh_path)
                else:
                    self._run_procedural_trellis_mesh_generation(filename, filepath, temp_mesh_path)
            
            # Verify the mesh was saved
            if not os.path.isfile(temp_mesh_path):
                raise Exception("Mesh file was not created by the generation model.")
                
            # Logging vertex/face details to verify high resolution
            try:
                import trimesh
                t_mesh = trimesh.load(temp_mesh_path, force='mesh')
                print(f"[API Output] Saved temporary raw mesh to: {temp_mesh_path}")
                print(f"[API Output] Raw mesh details - Vertices: {len(t_mesh.vertices)}, Faces: {len(t_mesh.faces)}")
                self.log_message(f"Saved raw model to {temp_mesh_path} (Vertices: {len(t_mesh.vertices)})")
            except Exception as e:
                self.log_message(f"Logging mesh details failed: {str(e)}")
                
            self.log_message("[OK] 3D mesh reconstruction completed successfully.")
            self.after(0, lambda: self.progress_bar.set(0.8))
            
            # Render the 3D mesh directly (absolutely zero voxelization or decimation)
            self.after(0, lambda: self._load_and_display_mesh(temp_mesh_path))
            self.mesh_generated = True
            
            # Enable the "Convert to LEGO" buttons
            self.after(0, self._enable_lego_conversion_ui)
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            self.log_message(f"3D Generation failed: {str(e)}")
            print(error_details)
            self.after(0, lambda: self.progress_bar.set(0.0))
            self.after(0, lambda err=e: self.lbl_progress.configure(text=f"Error: {str(err)}"))
        finally:
            stop_logging.set()
            self.is_processing = False
            if getattr(self, 'enable_perf_logging', True) and len(perf_data) > 0:
                self._write_performance_log(perf_data)

    def _clear_all_viewport_actors(self):
        # Remove mesh actor if any
        if hasattr(self, 'mesh_actor') and self.mesh_actor:
            try:
                self.plotter.remove_actor(self.mesh_actor)
            except Exception:
                pass
            self.mesh_actor = None
            
        self.base_mesh = None
            
        # Remove lego actors if any
        if hasattr(self, 'bricks') and self.bricks:
            for layer in self.bricks:
                for actor in layer:
                    try:
                        self.plotter.remove_actor(actor)
                    except Exception:
                        pass
            self.bricks = []
            self.logical_bricks = []
        self.plotter.render()

    def _load_and_display_mesh(self, mesh_path):
        import pyvista as pv
        import trimesh
        import trimesh.transformations as tf
        import numpy as np
        try:
            # Load mesh using trimesh to parse GLB format cleanly
            tri_mesh = trimesh.load(mesh_path, force='mesh')
            
            # --- Mesh Post-Processing (CPU only, no VRAM) ---
            # 1. Rotate -90Â° on X-axis (Z-up â†’ Y-up)
            rot = tf.rotation_matrix(-np.pi / 2, [1, 0, 0])
            tri_mesh.apply_transform(rot)
            
            # Additional 180-degree rotation (pi radians) around X-axis to stand upright
            rot_flip = tf.rotation_matrix(np.pi, [1, 0, 0])
            tri_mesh.apply_transform(rot_flip)
            
            # Additional 180-degree rotation (pi radians) around Z-axis to face forward
            rot_z = tf.rotation_matrix(np.pi, [0, 0, 1])
            tri_mesh.apply_transform(rot_z)
            
            # 2. Center the mesh at the origin (X, Y)
            tri_mesh.vertices[:, 0] -= tri_mesh.centroid[0]
            tri_mesh.vertices[:, 1] -= tri_mesh.centroid[1]
            
            # 3. Scale uniformly so the base mesh max extent is 2.0 units
            max_extent = max(tri_mesh.extents)
            if max_extent > 0:
                scale = 2.0 / max_extent
                tri_mesh.apply_scale(scale)
            
            # 4. Snap the lowest vertex exactly to Z=0 (grid level)
            min_z = np.min(tri_mesh.vertices[:, 2])
            tri_mesh.vertices[:, 2] -= min_z
            
            # Cache the base mesh in CPU memory for real-time scaling updates
            self.base_mesh = tri_mesh.copy()
            self.log_message(f"[Mesh] Center snapped, rotated, and normalized (Z bounds: {np.min(tri_mesh.vertices[:,2])} to {np.max(tri_mesh.vertices[:,2])})")
            
            # Format faces array for PyVista PolyData: [3, v0, v1, v2, 3, v3, v4, v5, ...]
            faces_flat = np.column_stack((np.full(len(tri_mesh.faces), 3), tri_mesh.faces)).ravel()
            mesh = pv.PolyData(tri_mesh.vertices, faces_flat)
            
            # Set color based on model
            color = "#e67e22" if self.selected_model == "trellis" else "#3498db"
            
            # Add to plotter with light blue face color and no dark wireframe edges (100% solid)
            self.mesh_actor = self.plotter.add_mesh(
                mesh, 
                color="#5dade2",  # solid, opaque light blue face color
                show_edges=False, # disabled dark wireframe overlay to avoid blacking out high-poly model
                opacity=1.0,      # 100% solid
                smooth_shading=True,
                specular=0.0,      # Zero glossiness (matte)
                ambient=0.25,      # Ambient lighting to showcase details
                diffuse=0.75       # Directional diffuse lighting
            )
            
            self.status_text_actor.set_text(
                'upper_edge', 
                f"3D Mesh ({self.selected_model.upper()}) Generated! Review model and click 'Convert to LEGO' to generate bricks."
            )
            if hasattr(self, 'zoom_combobox'):
                self.zoom_combobox.set("Zoom to fit")
            self.update_camera_zoom("Zoom to fit")
            
            self.log_message(f"3D mesh rendered on canvas. Color: {color}.")
        except Exception as e:
            self.log_message(f"Failed to render 3D mesh: {str(e)}")

    def update_mesh_scale(self, value):
        size = int(float(value))
        self.real_world_size_cm = size
        self.lbl_size_value.configure(text=f"{size} cm")
        
        if not hasattr(self, 'base_mesh') or self.base_mesh is None:
            return
            
        import pyvista as pv
        import numpy as np
        
        try:
            # Create a copy of the base mesh to prevent compounding scale transformations
            scaled_mesh = self.base_mesh.copy()
            
            # Scale uniformly relative to the default 20 cm baseline
            scale_factor = size / 20.0
            scaled_mesh.apply_scale(scale_factor)
            
            # Re-apply translation to snap lowest point to Z=0 floor grid
            min_z = np.min(scaled_mesh.vertices[:, 2])
            scaled_mesh.vertices[:, 2] -= min_z
            
            # Remove previous mesh actor
            if hasattr(self, 'mesh_actor') and self.mesh_actor:
                try:
                    self.plotter.remove_actor(self.mesh_actor)
                except Exception:
                    pass
                
            # Render the updated mesh
            faces_flat = np.column_stack((np.full(len(scaled_mesh.faces), 3), scaled_mesh.faces)).ravel()
            mesh = pv.PolyData(scaled_mesh.vertices, faces_flat)
            
            color = "#e67e22" if self.selected_model == "trellis" else "#3498db"
            
            # Apply identical matte light blue material properties without edges
            self.mesh_actor = self.plotter.add_mesh(
                mesh, 
                color="#5dade2",  # solid, opaque light blue face color
                show_edges=False, # disabled dark wireframe overlay to avoid blacking out high-poly model
                opacity=1.0,      # 100% solid
                smooth_shading=True,
                specular=0.0,      # Zero glossiness (matte)
                ambient=0.25,      # Ambient lighting to showcase details
                diffuse=0.75       # Directional diffuse lighting
            )
            self.plotter.render()
            self.vtk_widget.render()
        except Exception as e:
            self.log_message(f"Failed to apply real-time scale update: {str(e)}")

    def _show_back_button(self):
        self.btn_sidebar_convert.pack_forget()
        self.btn_back_to_mesh.pack(fill="x")

    def _back_to_mesh_edit(self):
        self.log_message("Returning to Mesh Edit step...")
        
        # 1. Clear all LEGO brick actors from the plotter
        if hasattr(self, 'bricks') and self.bricks:
            for layer in self.bricks:
                for actor in layer:
                    try:
                        self.plotter.remove_actor(actor)
                    except Exception:
                        pass
            self.bricks = []
            self.logical_bricks = []
            
        # Disable playback and export controls while in mesh preview mode
        for btn in [self.btn_play, self.btn_pause, self.btn_stop, self.btn_rewind, self.btn_export]:
            btn.configure(state="disabled")
            
        # 2. Hide "Back to Mesh Edit" button, restore "Convert to LEGO" button
        self.btn_back_to_mesh.pack_forget()
        self.btn_sidebar_convert.pack(fill="x")
        self.btn_sidebar_convert.configure(state="normal", fg_color="#27AE60")
        self.btn_export_mesh.configure(state="normal")
        
        # 3. Restore "Real-World Size (CM)" slider
        self.size_slider_frame.pack(fill="x", padx=0, pady=0, before=self.div2)
        
        # 4. Re-apply current slider scale and display the mesh preview
        if hasattr(self, 'base_mesh') and self.base_mesh is not None:
            self.update_mesh_scale(self.real_world_size_cm)
            self.mesh_generated = True
            
        self.progress_bar.set(0.8)
        self.lbl_progress.configure(text="")
        if hasattr(self, 'zoom_combobox'):
            self.zoom_combobox.set("Zoom to fit")
        self.update_camera_zoom("Zoom to fit")

    def _enable_lego_conversion_ui(self):
        # Enable sidebar Convert to Lego button
        self.btn_sidebar_convert.configure(state="normal", fg_color="#27AE60")
        self.btn_sidebar_regenerate.configure(state="normal", fg_color="#34495E")
        self.btn_export_mesh.configure(state="normal")
        
        # Change drop_frame button to Convert to LEGO command
        self.btn_convert.configure(state="normal", text="Convert to LEGO", fg_color="#27AE60", command=self._start_lego_conversion)

    def _generate_detailed_360_mesh(self, filename, filepath, output_path, model_type):
        raise Exception("Mock procedural logic has been removed. Please use local AI models.")

    def _run_procedural_tripo_mesh_generation(self, filename, filepath, output_path):
        raise Exception("Mock procedural logic has been removed. Please use local AI models.")

    def _run_procedural_trellis_mesh_generation(self, filename, filepath, output_path):
        raise Exception("Mock procedural logic has been removed. Please use local AI models.")

    def _run_local_hunyuan_mesh_generation(self, filename, filepath, output_path):
        import gc
        import torch
        import subprocess
        import traceback
        
        # Ensure Hunyuan3D directory exists
        hunyuan_path = r"C:\BrickGenius\Hunyuan3D"
        if not os.path.exists(hunyuan_path):
            self.log_message("[Hunyuan3D] Repository folder missing. Cloning from Tencent/Hunyuan3D-2...")
            try:
                subprocess.run(["git", "clone", "https://github.com/Tencent/Hunyuan3D-2.git", hunyuan_path])
                self.log_message("[Hunyuan3D] Repository cloned successfully!")
            except Exception as e:
                self.log_message(f"[Hunyuan3D] Error cloning repository: {e}")
                
        # Append path so modules inside Hunyuan3D-2 resolve
        if hunyuan_path not in sys.path:
            sys.path.insert(0, hunyuan_path)
            
        self.log_message("[Hunyuan3D] Garbage collecting and initializing shapegen model...")
        gc.collect()
        torch.cuda.empty_cache()
        
        # Force Hunyuan3D's internal downloader to use our specific cache folder
        os.environ["HY3DGEN_MODELS"] = "C:\\BrickGenius\\Hunyuan3D-weights"

        try:
            from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline
            from PIL import Image
            
            self.log_message("[Hunyuan3D] Loading Hunyuan3D-2 shapegen pipeline (Stage 1)...")
            # Do not specify subfolder; let the pipeline resolve its own defaults
            pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained("tencent/Hunyuan3D-2")
            pipeline.to("cuda")
            
            # Load input image as PIL to avoid cv2.imread returning None on Windows paths
            self.log_message(f"[Hunyuan3D] Loading input image from: {filepath}")
            input_image = Image.open(filepath).convert("RGBA")
            self.log_message(f"[Hunyuan3D] Image loaded successfully: {input_image.size}")
            
            self.log_message("[Hunyuan3D] Running geometry flow-matching generation (30 steps)...")
            
            # Run geometry generation with PIL Image instead of filepath string
            mesh = pipeline(image=input_image, num_inference_steps=30, guidance_scale=7.5)[0]
            
            self.log_message("[Hunyuan3D] Exporting generated mesh...")
            mesh.export(output_path)
            
            self.log_message("[Hunyuan3D] Geometry reconstruction complete!")
            
        except Exception as e:
            print("Full Hunyuan3D Exception Trace:")
            print(traceback.format_exc())
            self.log_message(f"[Hunyuan3D] Shape generation failed: {str(e)}")
            raise e
        finally:
            gc.collect()
            torch.cuda.empty_cache()

    def _run_local_tripo_mesh_generation(self, filename, filepath, output_path):
        import traceback
        # Explicit check for underlying dependencies that could cause silent stall
        deps = ['omegaconf', 'einops', 'rembg', 'torchmcubes']
        for dep in deps:
            try:
                __import__(dep)
                self.log_message(f"[TripoSR Check] {dep} is installed.")
            except ImportError:
                self.log_message(f"[TripoSR Check] ERROR: {dep} is MISSING!")
                print(f"[TripoSR Check] ERROR: {dep} is MISSING!")

        try:
            try:
                import torch
                from tsr.system import TSR
                from tsr.utils import remove_background, resize_foreground, save_obj
            except ImportError as ie:
                self.log_message(f"ERROR: Local AI dependencies (PyTorch / tsr) are not installed: {ie}")
                print(traceback.format_exc())
                self.log_message("Falling back to procedural Tripo mesh generation...")
                self._run_procedural_tripo_mesh_generation(filename, filepath, output_path)
                return
                
            self.log_message("Initializing local TripoSR model...")
            device = "cuda" if torch.cuda.is_available() else "cpu"
            
            model_path = "C:/BrickGenius/models/TripoSR"
            if not os.path.isdir(model_path):
                self.log_message(f"TripoSR checkpoint not found at {model_path}. Falling back to procedural...")
                self._run_procedural_tripo_mesh_generation(filename, filepath, output_path)
                return
                
            model = TSR.from_pretrained(model_path, config_name="config.yaml", weight_name="model.ckpt")
            model.to(device)
            model.eval()
            
            from PIL import Image
            pil_img = Image.open(filepath)
            pil_img = remove_background(pil_img)
            pil_img = resize_foreground(pil_img, 0.85)
            
            with torch.no_grad():
                scene = model(pil_img, device=device)
                
            try:
                scene.export(output_path)
            except Exception:
                try:
                    temp_obj = output_path.replace(".glb", ".obj")
                    save_obj(scene, temp_obj)
                    import trimesh
                    t_mesh = trimesh.load(temp_obj, force='mesh')
                    t_mesh.export(output_path)
                except Exception as ex:
                    self.log_message(f"Local TripoSR export failed: {str(ex)}")
                
            # Ensure it stands upright
            try:
                import trimesh
                import numpy as np
                t_mesh = trimesh.load(output_path, force='mesh')
                bounds = t_mesh.bounds
                min_x, max_x, min_y, max_y, min_z, max_z = bounds
                shift_x = - (min_x + max_x) / 2.0
                shift_y = - (min_y + max_y) / 2.0
                shift_z = - min_z + 0.1
                
                matrix = np.eye(4)
                matrix[:3, 3] = [shift_x, shift_y, shift_z]
                t_mesh.apply_transform(matrix)
                t_mesh.export(output_path)
                self.log_message("[TripoSR] Oriented and translated 3D model upright on baseplate.")
            except Exception as e:
                self.log_message(f"[Warning] Failed to orient TripoSR mesh: {str(e)}")
        except Exception as e:
            print("Full TripoSR Exception Trace:")
            print(traceback.format_exc())
            self.log_message(f"TripoSR mesh generation crashed: {str(e)}")
            raise e

    def _run_local_trellis_mesh_generation(self, filename, filepath, output_path):
        self.log_message("[Trellis] Initializing local Trellis model (Structured Latent Diffusion)...")
        import traceback
        import shutil
        from PIL import Image

        try:
            # Clear previous Trellis paths and imports to allow clean switching
            trellis_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'TRELLIS'))
            v1_path = os.path.abspath(os.path.join(trellis_path, 'v1'))
            v2_path = os.path.abspath(os.path.join(trellis_path, 'v2'))
            if v1_path in sys.path:
                sys.path.remove(v1_path)
            if v2_path in sys.path:
                sys.path.remove(v2_path)
            if trellis_path not in sys.path:
                sys.path.insert(0, trellis_path)
                
            for m in list(sys.modules.keys()):
                if m == 'trellis' or m.startswith('trellis.'):
                    del sys.modules[m]

            version = getattr(self, 'trellis_version', 'TRELLIS_V1')
            if version == 'TRELLIS_V2':
                sys.path.insert(0, v2_path)
                self.log_message("[Trellis] Selected TRELLIS V2 Engine (4B Model).")
            else:
                sys.path.insert(0, v1_path)
                self.log_message("[Trellis] Selected TRELLIS V1 Engine (un-gated dinov2).")

            # Tell TRELLIS to use Windows-safe backend calculations
            os.environ['ATTN_BACKEND'] = 'xformers' 
            os.environ['SPCONV_ALGO'] = 'native'

            import torch
            import trellis.pipelines as pipelines
            import scipy.spatial as spatial
            import trimesh
            import numpy as np

            if version == 'TRELLIS_V2':
                # Point to local weights to prevent re-downloading
                model_path = r"C:\Users\filip\models\TRELLIS_2_4B"
                pipeline = pipelines.from_pretrained(model_path)
                pipeline.cuda()

                input_image = Image.open(filepath)
                outputs = pipeline.run(input_image)
                
                # Pure Python GLB Export (bypassing compiled cumesh and o_voxel texturing dependencies)
                mesh = outputs[0]
                vertices = mesh.vertices.cpu().numpy()
                faces = mesh.faces.cpu().numpy()

                colors = None
                if hasattr(mesh, 'attrs') and mesh.attrs is not None and hasattr(mesh, 'coords') and mesh.coords is not None:
                    try:
                        origin = mesh.origin.cpu().numpy() if hasattr(mesh, 'origin') else np.zeros(3)
                        voxel_size = mesh.voxel_size if hasattr(mesh, 'voxel_size') else 1.0
                        voxel_xyz = origin + mesh.coords.cpu().numpy() * voxel_size
                        
                        kdtree = spatial.KDTree(voxel_xyz)
                        distances, indices = kdtree.query(vertices)
                        
                        attrs_rgb = mesh.attrs[indices, :3].cpu().numpy()
                        colors = np.clip(attrs_rgb * 255.0, 0, 255).astype(np.uint8)
                    except Exception as ex:
                        self.log_message(f"[Warning] Failed to generate vertex colors: {str(ex)}")

                glb = trimesh.Trimesh(vertices=vertices, faces=faces, vertex_colors=colors)
                glb.export("temp_actual_ai_mesh.glb")
            else:
                # Load TRELLIS V1 pipeline from Hugging Face
                pipeline = pipelines.from_pretrained("microsoft/TRELLIS-image-large")
                pipeline.cuda()

                # Force low-resolution on the V1 mesh extractor to save VRAM
                if hasattr(pipeline, 'models') and 'slat_decoder_mesh' in pipeline.models:
                    decoder = pipeline.models['slat_decoder_mesh']
                    if hasattr(decoder, 'mesh_extractor'):
                        extractor = decoder.mesh_extractor
                        target_res = 64
                        if extractor.res != target_res:
                            self.log_message(f"[VRAM Opt] Lowering slat decoder mesh resolution from {extractor.res} to {target_res}")
                            extractor.res = target_res
                            extractor.sdf_bias = -1.0 / target_res
                            from trellis.representations.mesh.cube2mesh import construct_dense_grid
                            verts, cube = construct_dense_grid(target_res, extractor.device)
                            extractor.reg_c = cube.to(extractor.device)
                            extractor.reg_v = verts.to(extractor.device)

                input_image = Image.open(filepath)
                
                # Execute sampling phase in half precision (float16) to save VRAM
                with torch.cuda.amp.autocast(dtype=torch.float16):
                    img = pipeline.preprocess_image(input_image)
                    cond = pipeline.get_cond([img])
                    coords = pipeline.sample_sparse_structure(cond, 1, {})
                    slat = pipeline.sample_slat(cond, coords, {})

                # Empty cache aggressively before memory-intensive VAE mesh decoding
                import gc
                gc.collect()
                torch.cuda.empty_cache()

                # Execute decoding phase in half precision (float16) to save VRAM
                with torch.cuda.amp.autocast(dtype=torch.float16):
                    outputs = pipeline.decode_slat(slat, ['mesh', 'gaussian'])

                # Skip UV baking and texturing entirely during GLB generation (fast vertex coloring)
                from trellis.utils import postprocessing_utils
                glb = postprocessing_utils.to_glb(outputs['gaussian'][0], outputs['mesh'][0], skip_texturing=True)
                glb.export("temp_actual_ai_mesh.glb")

            # Ensure the output path matches if caller expected it elsewhere
            if os.path.abspath(output_path) != os.path.abspath("temp_actual_ai_mesh.glb"):
                shutil.copy("temp_actual_ai_mesh.glb", output_path)

            self.log_message("[Trellis] Inference complete. GLB exported to temp_actual_ai_mesh.glb")
        except Exception as e:
            print("Full TRELLIS execution trace:")
            print(traceback.format_exc())
            raise e

    def _run_gemini_mesh_generation(self, filename, filepath, output_path):
        self.log_message("[Gemini] Sending image to Gemini API for Lego mesh planning...")
        try:
            self._run_gemini_ai_inference_legacy(filename, filepath)
            self.log_message("[Gemini] Generating 3D mesh preview from planned Lego bricks...")
            vertices = []
            faces = []
            v_idx = 1
            for part in self.logical_bricks:
                x, y, z = part['position']
                dx, dy, dz = part['size']
                x_c, y_c, z_c = x - 15, 15 - y, z * 0.5
                w_x, w_y, w_z = dx * 0.5, dy * 0.5, dz * 0.25
                cube_verts = [
                    (x_c - w_x, y_c - w_y, z_c - w_z),
                    (x_c + w_x, y_c - w_y, z_c - w_z),
                    (x_c + w_x, y_c + w_y, z_c - w_z),
                    (x_c - w_x, y_c + w_y, z_c - w_z),
                    (x_c - w_x, y_c - w_y, z_c + w_z),
                    (x_c + w_x, y_c - w_y, z_c + w_z),
                    (x_c + w_x, y_c + w_y, z_c + w_z),
                    (x_c - w_x, y_c + w_y, z_c + w_z),
                ]
                vertices.extend(cube_verts)
                cube_faces = [
                    (v_idx, v_idx+1, v_idx+2), (v_idx, v_idx+2, v_idx+3),
                    (v_idx+4, v_idx+5, v_idx+6), (v_idx+4, v_idx+6, v_idx+7),
                    (v_idx, v_idx+1, v_idx+5), (v_idx, v_idx+5, v_idx+4),
                    (v_idx+1, v_idx+2, v_idx+6), (v_idx+1, v_idx+6, v_idx+5),
                    (v_idx+2, v_idx+3, v_idx+7), (v_idx+2, v_idx+7, v_idx+6),
                    (v_idx+3, v_idx, v_idx+4), (v_idx+3, v_idx+4, v_idx+7),
                ]
                faces.extend(cube_faces)
                v_idx += 8
                
            # Convert to trimesh and export to GLB/OBJ
            try:
                import trimesh
                faces_zero = [(f[0]-1, f[1]-1, f[2]-1) for f in faces]
                tri_mesh = trimesh.Trimesh(vertices=vertices, faces=faces_zero)
                tri_mesh.export(output_path)
            except Exception:
                with open(output_path, "w", encoding="utf-8") as f:
                    for v in vertices:
                        f.write(f"v {v[0]:.2f} {v[1]:.2f} {v[2]:.2f}\n")
                    for face in faces:
                        f.write(f"f {face[0]} {face[1]} {face[2]}\n")
        except Exception as e:
            self.log_message(f"Gemini API mesh generation failed: {str(e)}. Falling back to procedural...")
            if self.selected_model == "tripo":
                self._run_procedural_tripo_mesh_generation(filename, filepath, output_path)
            else:
                self._run_procedural_trellis_mesh_generation(filename, filepath, output_path)

    def _run_gemini_ai_inference_legacy(self, filename, filepath):
        self.log_message("Sending image to Gemini AI for 3D Lego conversion...")
        import base64
        import requests
        import json
        
        with open(filepath, 'rb') as f:
            image_data = base64.b64encode(f.read()).decode('utf-8')
            
        mime_type = "image/png"
        if filename.endswith(".jpg") or filename.endswith(".jpeg"):
            mime_type = "image/jpeg"
        elif filename.endswith(".webp"):
            mime_type = "image/webp"
        elif filename.endswith(".bmp"):
            mime_type = "image/bmp"
            
        self.log_message("15% - Image encoded. Preparing prompt context...")
        self.after(0, lambda: self.progress_bar.set(0.15))
        
        prompt = (
            "You are an expert Lego designer. Convert the object in this image into a detailed Lego set build. "
            "Analyze the shapes, colors, and layout, and generate a 3D assembly of standard Lego bricks. "
            "Your build must represent the object accurately using different brick sizes (e.g. 1x1, 1x2, 2x2, 2x4, etc.) "
            "and proper Lego colors. For vehicle bases/wheels, use specialized wheel parts (30285.dat). "
            "For transparent window panels, use clear glass blocks (color_code 47). "
            "You must output the result strictly as a JSON list of dictionaries. Each brick dictionary must contain: "
            "'position': [x, y, z] (integers on a 30x30x15 grid, centered at [15, 15, 0], Z starting from 0), "
            "'size': [dx, dy, dz] (brick dimensions in grid units, dz is typically 1), "
            "'color': '#HEX' (display color code matching the Lego brick color), "
            "'color_code': int (LDraw color code, e.g. 4 for Red, 15 for White, 1 for Blue, 14 for Yellow, 0 for Black, 8 for Gray, 47 for Clear), "
            "'part_type': 'brick' | 'wheel' | 'window', "
            "'part_name': '3005.dat' (1x1), '3004.dat' (1x2), '3003.dat' (2x2), '3001.dat' (2x4), '3010.dat' (1x4), '30285.dat' (wheel). "
            "Ensure bricks interlock and do not overlap. Do not write any explanatory text, only the raw JSON array."
        )
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inlineData": {
                                "mimeType": mime_type,
                                "data": image_data
                            }
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseMimeType": "application/json"
            }
        }
        
        self.log_message("35% - Sending request to Gemini API...")
        self.after(0, lambda: self.progress_bar.set(0.35))
        
        models_to_try = ["gemini-3.5-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]
        response = None
        last_error = ""
        headers = {"Content-Type": "application/json"}
        
        for idx, model in enumerate(models_to_try):
            self.log_message(f"Attempting model: {model} ({idx+1}/{len(models_to_try)})...")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={self.api_key}"
            try:
                res = requests.post(url, headers=headers, json=payload, timeout=30)
                if res.status_code == 200:
                    response = res
                    self.log_message(f"Success with model {model}!")
                    break
                else:
                    err_msg = f"HTTP {res.status_code}"
                    try:
                        err_json = res.json()
                        err_msg = err_json.get("error", {}).get("message", err_msg)
                    except Exception:
                        pass
                    last_error = f"{model} returned: {err_msg}"
                    self.log_message(f"Model {model} failed: {err_msg}")
            except Exception as e:
                last_error = f"{model} request error: {str(e)}"
                self.log_message(f"Model {model} request error: {str(e)}")
        
        if response is None:
            raise Exception(f"Gemini API call failed for all models. Last error: {last_error}")
            
        self.log_message("65% - Response received. Parsing JSON result...")
        self.after(0, lambda: self.progress_bar.set(0.65))
        
        resp_json = response.json()
        try:
            text_output = resp_json['candidates'][0]['content']['parts'][0]['text']
        except (KeyError, IndexError) as e:
            raise Exception(f"Unexpected response structure: {resp_json}")
            
        clean_text = text_output.strip()
        if clean_text.startswith("```json"):
            clean_text = clean_text[7:]
        elif clean_text.startswith("```"):
            clean_text = clean_text[3:]
        if clean_text.endswith("```"):
            clean_text = clean_text[:-3]
        clean_text = clean_text.strip()
        
        try:
            parts_list = json.loads(clean_text)
        except Exception as e:
            self.log_message(f"Raw response was: {text_output}")
            raise Exception(f"Failed to parse JSON response: {str(e)}")
        
        self.log_message("85% - Validating Lego assembly parts structure...")
        self.after(0, lambda: self.progress_bar.set(0.85))
        
        validated_parts = []
        for p in parts_list:
            if 'position' in p and 'size' in p and 'color' in p:
                p['position'] = tuple(p['position'])
                p['size'] = tuple(p['size'])
                p['color_code'] = p.get('color_code', 15)
                p['part_type'] = p.get('part_type', 'brick')
                p['part_name'] = p.get('part_name', get_ldraw_part_name(p['size']))
                validated_parts.append(p)
                
        if not validated_parts:
            raise Exception("No valid Lego parts found in model output.")
            
        self.log_message("95% - Lego model successfully resolved by AI model.")
        self.after(0, lambda: self.progress_bar.set(0.95))
        self.logical_bricks = validated_parts

    def _start_lego_conversion(self):
        if not self.mesh_generated:
            self.log_message("Please generate the 3D model first.")
            return
            
        filename = os.path.basename(self.selected_filepath)
        
        self.log_message("Phase 2: Converting 3D Mesh to LEGO Bricks...")
        self.status_text_actor.set_text('upper_edge', f"Voxelizing and optimizing LEGO bricks for size: {self.real_world_size_cm} cm...\nPlease wait.")
        self.plotter.render()
        
        # State switch: hide Real-World Size slider and disable Convert to LEGO button
        self.size_slider_frame.pack_forget()
        self.btn_sidebar_convert.configure(state="disabled", fg_color="#4F5D53")
        self.btn_convert.configure(state="disabled", fg_color="#4F5D53")
        self.btn_export_mesh.configure(state="disabled")
        
        threading.Thread(target=self._convert_mesh_to_lego_task, args=(filename, self.selected_filepath), daemon=True).start()

    def _convert_mesh_to_lego_task(self, filename, filepath):
        self.is_processing = True
        self.after(0, lambda: self.progress_bar.set(0.1))
        
        try:
            scratch_dir = "C:/BrickGenius/scratch"
            temp_mesh_path = "temp_actual_ai_mesh.glb"
            
            # Export the current scaled, floor-aligned mesh to temp_mesh_path on CPU before voxelizing
            if hasattr(self, 'base_mesh') and self.base_mesh is not None:
                import numpy as np
                scaled_mesh = self.base_mesh.copy()
                scale_factor = self.real_world_size_cm / 2.0
                scaled_mesh.apply_scale(scale_factor)
                
                # Snap to grid floor (Z=0)
                min_z = np.min(scaled_mesh.vertices[:, 2])
                scaled_mesh.vertices[:, 2] -= min_z
                
                # Save it back to "temp_actual_ai_mesh.glb" to ensure correct orientation & physical size
                scaled_mesh.export(temp_mesh_path)
                self.log_message(f"[Conversion] Saved final scaled mesh ({self.real_world_size_cm} cm) to {temp_mesh_path} before voxelization.")
            
            if self.engine_mode == "gemini" and self.logical_bricks:
                self.log_message("[Gemini] Using API-designed bricks...")
                centered_parts = self.logical_bricks
                self.after(0, lambda: self.progress_bar.set(0.8))
            else:
                self.log_message(f"[*] Calling mesh_processor.py to voxelize mesh at size {self.real_world_size_cm} cm...")
                import scripts.mesh_processor as mesh_processor
                voxel_grid = mesh_processor.convert_mesh_to_lego_voxels(temp_mesh_path)
                self.log_message(f"[OK] Voxelization complete. Grid shape: {voxel_grid.shape}")
                self.after(0, lambda: self.progress_bar.set(0.4))
                
                self.log_message("[*] Querying knowledge_engine.py for LEGO structural recipe...")
                filename_lower = filename.lower()
                if "car" in filename_lower:
                    category = "car"
                elif "bus" in filename_lower:
                    category = "bus"
                elif "train" in filename_lower:
                    category = "train"
                elif "pikachu" in filename_lower or "pokemon" in filename_lower:
                    category = "pikachu"
                else:
                    category = os.path.splitext(filename_lower)[0].replace("_", " ").replace("-", " ")
                    
                from knowledge_engine import BrickGeniusBrain
                brain = BrickGeniusBrain()
                recipe = brain.get_structural_recipe(category)
                self.log_message(f"[OK] Recipe retrieved for category: '{recipe.get('primary_category', 'unknown')}'")
                self.after(0, lambda: self.progress_bar.set(0.6))
                
                self.log_message("[*] Executing semantic_assembler.py assembly...")
                import scripts.semantic_assembler as semantic_assembler
                assembler = semantic_assembler.SemanticAssembler(voxel_grid, recipe, image_filepath=filepath)
                model_parts = assembler.run_assembly_pipeline()
                self.log_message(f"[OK] Semantic assembly complete: {len(model_parts)} parts generated.")
                self.after(0, lambda: self.progress_bar.set(0.8))
                
                if not model_parts:
                    raise Exception("Semantic assembly yielded 0 LEGO parts.")
                    
                grid_w, grid_h, _ = voxel_grid.shape
                offset_x = (30 - grid_w) // 2
                offset_y = (30 - grid_h) // 2
                
                centered_parts = []
                for part in model_parts:
                    bx, by, bz = part['position']
                    part_copy = part.copy()
                    part_copy['position'] = (bx + offset_x, by + offset_y, bz)
                    centered_parts.append(part_copy)
            
            # Clear raw 3D mesh actor before showing Lego bricks
            self.after(0, self._remove_mesh_actor_only)
            
            self.log_message("100% - LEGO model successfully generated!")
            self.after(0, lambda: self.progress_bar.set(1.0))
            self.after(0, lambda: self._load_custom_parts(centered_parts, filename))
            
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            self.log_message(f"Lego conversion pipeline failed: {str(e)}")
            print(error_details)
            self.after(0, lambda: self.progress_bar.set(0.0))
            self.after(0, lambda err=e: self.lbl_progress.configure(text=f"Error: {str(err)}"))
            
            self.log_message("Running fallback procedural relief...")
            try:
                self._run_procedural_fallback(filename, filepath)
            except Exception as fe:
                self.log_message(f"Fallback failed: {str(fe)}")
        finally:
            self.is_processing = False

    def _remove_mesh_actor_only(self):
        if hasattr(self, 'mesh_actor') and self.mesh_actor:
            try:
                self.plotter.remove_actor(self.mesh_actor)
            except Exception:
                pass
            self.mesh_actor = None
        self.plotter.render()

    def _run_procedural_fallback(self, filename, filepath):
        from scripts.Voxel_to_Brick_Optimizer_The_Core_Algorithm import fill_with_lego_bricks
        self.log_message("Running local procedural generator (Image-to-Voxel 3D Relief)...")
        self.log_message("15% - Loading and scaling input image...")
        self.after(0, lambda: self.progress_bar.set(0.15))
        
        try:
            img = Image.open(filepath).convert("RGB")
            w, h = img.size
            aspect = w / h
            max_size = 24
            if w > h:
                new_w = max_size
                new_h = max(1, int(max_size / aspect))
            else:
                new_h = max_size
                new_w = max(1, int(max_size * aspect))
                
            img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            img_np = np.array(img)
            
            self.log_message("50% - Segmenting colors and mapping to Lego color space...")
            self.after(0, lambda: self.progress_bar.set(0.50))
            
            lego_colors = [
                {"color": "#111111", "color_code": 0, "rgb": (17, 17, 17)},       # Black
                {"color": "#3498db", "color_code": 1, "rgb": (52, 152, 219)},     # Blue
                {"color": "#27ae60", "color_code": 2, "rgb": (39, 174, 96)},      # Green
                {"color": "#e74c3c", "color_code": 4, "rgb": (231, 76, 60)},      # Red
                {"color": "#95a5a6", "color_code": 7, "rgb": (149, 165, 166)},    # Gray
                {"color": "#f1c40f", "color_code": 14, "rgb": (241, 196, 15)},     # Yellow
                {"color": "#ffffff", "color_code": 15, "rgb": (255, 255, 255)},    # White
                {"color": "#e67e22", "color_code": 25, "rgb": (230, 126, 34)},     # Orange
            ]
            
            max_z_levels = 5
            color_grid = np.full((new_w, new_h, max_z_levels), -1, dtype=np.int16)
            
            for x in range(new_w):
                for y in range(new_h):
                    r, g, b = img_np[y, x]
                    best_lc = lego_colors[0]
                    min_dist = float('inf')
                    for lc in lego_colors:
                        dist = (r - lc["rgb"][0])**2 + (g - lc["rgb"][1])**2 + (b - lc["rgb"][2])**2
                        if dist < min_dist:
                            min_dist = dist
                            best_lc = lc
                            
                    luminance = 0.299 * r + 0.587 * g + 0.114 * b
                    z_height = int(luminance / 64) + 1
                    
                    for z in range(z_height):
                        color_grid[x, y, z] = best_lc["color_code"]
            
            self.log_message("80% - Optimizing grid into Lego bricks (layer by layer)...")
            self.after(0, lambda: self.progress_bar.set(0.80))
            
            offset_x = (30 - new_w) // 2
            offset_y = (30 - new_h) // 2
            model_parts = []
            
            for lc in lego_colors:
                cc = lc["color_code"]
                hex_color = lc["color"]
                mask = (color_grid == cc).astype(np.int8)
                if np.any(mask):
                    bricks = fill_with_lego_bricks(mask)
                    for b in bricks:
                        bx, by, bz = b['position']
                        model_parts.append({
                            'position': (bx + offset_x, by + offset_y, bz),
                            'size': b['size'],
                            'color': hex_color,
                            'color_code': cc,
                            'part_type': 'brick',
                            'part_name': get_ldraw_part_name(b['size'])
                        })
            
            self.log_message("95% - Rendering 3D representation...")
            self.after(0, lambda: self.progress_bar.set(0.95))
            
            if not model_parts:
                raise Exception("No bricks could be generated from the image.")
                
            self.log_message("100% - Procedural generation successful!")
            self.after(0, lambda: self._load_custom_parts(model_parts, filepath))
            
        except Exception as e:
            self.log_message(f"Procedural generation failed: {str(e)}")
            fallback_parts = [{
                'position': (14, 14, 0),
                'size': (2, 2, 1),
                'color': '#e74c3c',
                'color_code': 4,
                'part_type': 'brick',
                'part_name': '3003.dat'
            }]
            self.after(0, lambda: self._load_custom_parts(fallback_parts, filepath))

    def _load_custom_parts(self, model_parts, filepath_or_data):
        """Places the AI-generated parts list onto the baseplate."""
        import pyvista as pv
        # Clear previous generation
        if hasattr(self, 'bricks') and self.bricks:
            for layer in self.bricks:
                for actor in layer:
                    self.plotter.remove_actor(actor)
        
        self.bricks = []
        self.current_layer = 0
        self.is_playing = False
        self.progress_bar.set(0.0)
        
        self.logical_bricks = model_parts
        
        # Log part statistics
        total_parts = len(model_parts)
        wheel_parts = len([p for p in model_parts if p['part_type'] == 'wheel'])
        window_parts = len([p for p in model_parts if p['part_type'] == 'window'])
        brick_parts = total_parts - wheel_parts - window_parts
        
        self.log_message(f"AI Model Optimizations: {total_parts} total parts generated.")
        self.log_message(f"  - {brick_parts} standard bricks/plates")
        self.log_message(f"  - {window_parts} transparent glass windows")
        self.log_message(f"  - {wheel_parts} specialized wheels")
        
        grid_w = 30
        grid_h = 30
        
        max_z = max(p['position'][2] for p in model_parts) if model_parts else 0
        self.bricks = [[] for _ in range(max_z + 1)]
        
        self.log_message("Rendering brick meshes to PyVista canvas...")
        for part in model_parts:
            x, y, z = part['position']
            dx, dy, dz = part['size']
            color = part['color']
            part_type = part['part_type']
            
            # Sync voxel coordinates to physical grid space: 0.08 units horizontal, 0.096 units vertical height
            x_center = (x + dx / 2.0 - grid_w / 2.0) * 0.08
            y_center = (y + dy / 2.0 - grid_h / 2.0) * 0.08
            z_center = (z + 0.5) * 0.096
            
            actor = None
            if part_type == 'wheel':
                # Wheels: oriented along Y (cylinder direction=(0,1,0))
                wheel_mesh = pv.Cylinder(
                    center=((x + 1.0 - grid_w / 2.0) * 0.08, (y + 1.0 - grid_h / 2.0) * 0.08, (z + 0.5) * 0.096),
                    direction=(0.0, 1.0, 0.0),
                    radius=0.42 * 0.08,
                    height=0.8 * 0.08,
                    resolution=24
                )
                actor = self.plotter.add_mesh(wheel_mesh, color=color, show_edges=True)
            elif part_type == 'window':
                # Windows: translucent blueish/glass blocks
                body = pv.Cube(
                    center=(x_center, y_center, z_center),
                    x_length=dx * 0.08 - 0.002,
                    y_length=dy * 0.08 - 0.002,
                    z_length=0.096 - 0.002
                )
                actor = self.plotter.add_mesh(body, color=color, opacity=0.4, show_edges=True)
            else:
                # Standard Lego brick with studs
                body = pv.Cube(
                    center=(x_center, y_center, z_center),
                    x_length=dx * 0.08 - 0.002,
                    y_length=dy * 0.08 - 0.002,
                    z_length=0.096 - 0.002
                )
                
                # Create studs on top of standard bricks, scaled to the physical space
                studs = []
                for xi in range(dx):
                    for yi in range(dy):
                        stud_x = (x + xi + 0.5 - grid_w / 2.0) * 0.08
                        stud_y = (y + yi + 0.5 - grid_h / 2.0) * 0.08
                        stud_z = (z + 1) * 0.096 + 0.009
                        
                        stud = pv.Cylinder(
                            center=(stud_x, stud_y, stud_z),
                            direction=(0.0, 0.0, 1.0),
                            radius=0.022,
                            height=0.018,
                            resolution=24
                        )
                        studs.append(stud)
                
                combined = body
                for stud in studs:
                    combined = combined.merge(stud)
                    
                actor = self.plotter.add_mesh(combined, color=color, show_edges=True)
                
            if actor:
                actor.SetVisibility(False)
                self.bricks[z].append(actor)
            
        self.log_message("3D canvas updated. Setting camera viewpoint.")
        filename = os.path.basename(filepath_or_data)
        self.status_text_actor.set_text('upper_edge', f"Loaded: {filename}. Ready to play animation.")
        
        # Reset camera & render offscreen
        if hasattr(self, 'zoom_combobox'):
            self.zoom_combobox.set("Zoom to fit")
        self.update_camera_zoom("Zoom to fit")
        
        # Enable playback and export controls
        for btn in [self.btn_play, self.btn_pause, self.btn_stop, self.btn_rewind, self.btn_export]:
            btn.configure(state="normal")
            
        self.log_message("Ready. Starting step-by-step build animation...")
        # Automatically start building animation for visual wow-factor!
        self._play_anim()
        
        # Show "Back to Mesh Edit" button in the sidebar
        self._show_back_button()

    def load_3d_mesh(self, filepath_or_data):
        """Generates Lego components and places them onto the baseplate."""
        import pyvista as pv
        filename = os.path.basename(filepath_or_data).lower()
        self.log_message(f"Assembling 3D scene actors from part list for: {os.path.basename(filepath_or_data)}...")
        
        # Clear previous generation
        if hasattr(self, 'bricks') and self.bricks:
            for layer in self.bricks:
                for actor in layer:
                    self.plotter.remove_actor(actor)
        
        self.bricks = []
        self.current_layer = 0
        self.is_playing = False
        self.progress_bar.set(0.0)
        
        if "pyramid" in filename:
            model_parts = generate_pyramid_model()
        elif "car" in filename:
            model_parts = generate_car_model()
        else:
            model_parts = generate_tram_model()
            
        self.logical_bricks = model_parts
        
        # Log part statistics
        total_parts = len(model_parts)
        wheel_parts = len([p for p in model_parts if p['part_type'] == 'wheel'])
        window_parts = len([p for p in model_parts if p['part_type'] == 'window'])
        brick_parts = total_parts - wheel_parts - window_parts
        
        self.log_message(f"Lego model optimized: {total_parts} total parts.")
        self.log_message(f"  - {brick_parts} standard bricks/plates")
        self.log_message(f"  - {window_parts} transparent glass windows")
        self.log_message(f"  - {wheel_parts} specialized wheels")
        
        grid_w = 30
        grid_h = 30
        
        max_z = max(p['position'][2] for p in model_parts) if model_parts else 0
        self.bricks = [[] for _ in range(max_z + 1)]
        
        self.log_message("Rendering merged brick meshes to PyVista canvas...")
        for part in model_parts:
            x, y, z = part['position']
            dx, dy, dz = part['size']
            color = part['color']
            part_type = part['part_type']
            
            # Sync voxel coordinates to physical grid space: 0.08 units horizontal, 0.096 units vertical height
            x_center = (x + dx / 2.0 - grid_w / 2.0) * 0.08
            y_center = (y + dy / 2.0 - grid_h / 2.0) * 0.08
            z_center = (z + 0.5) * 0.096
            
            actor = None
            if part_type == 'wheel':
                # Wheels: oriented along Y (cylinder direction=(0,1,0))
                wheel_mesh = pv.Cylinder(
                    center=((x + 1.0 - grid_w / 2.0) * 0.08, (y + 1.0 - grid_h / 2.0) * 0.08, (z + 0.5) * 0.096),
                    direction=(0.0, 1.0, 0.0),
                    radius=0.42 * 0.08,
                    height=0.8 * 0.08,
                    resolution=24
                )
                actor = self.plotter.add_mesh(wheel_mesh, color=color, show_edges=True)
            elif part_type == 'window':
                # Windows: translucent blueish/glass blocks
                body = pv.Cube(
                    center=(x_center, y_center, z_center),
                    x_length=dx * 0.08 - 0.002,
                    y_length=dy * 0.08 - 0.002,
                    z_length=0.096 - 0.002
                )
                actor = self.plotter.add_mesh(body, color=color, opacity=0.4, show_edges=True)
            else:
                # Standard Lego brick with studs
                body = pv.Cube(
                    center=(x_center, y_center, z_center),
                    x_length=dx * 0.08 - 0.002,
                    y_length=dy * 0.08 - 0.002,
                    z_length=0.096 - 0.002
                )
                
                # Create studs on top of standard bricks, scaled to the physical space
                studs = []
                for xi in range(dx):
                    for yi in range(dy):
                        stud_x = (x + xi + 0.5 - grid_w / 2.0) * 0.08
                        stud_y = (y + yi + 0.5 - grid_h / 2.0) * 0.08
                        stud_z = (z + 1) * 0.096 + 0.009
                        
                        stud = pv.Cylinder(
                            center=(stud_x, stud_y, stud_z),
                            direction=(0.0, 0.0, 1.0),
                            radius=0.022,
                            height=0.018,
                            resolution=24
                        )
                        studs.append(stud)
                
                combined = body
                for stud in studs:
                    combined = combined.merge(stud)
                    
                actor = self.plotter.add_mesh(combined, color=color, show_edges=True)
                
            if actor:
                actor.SetVisibility(False)
                self.bricks[z].append(actor)
            
        self.log_message("3D canvas updated. Setting camera viewpoint.")
        filename = os.path.basename(filepath_or_data)
        self.status_text_actor.set_text('upper_edge', f"Loaded: {filename}. Ready to play animation.")
        
        # Reset camera & render offscreen
        if hasattr(self, 'zoom_combobox'):
            self.zoom_combobox.set("Zoom to fit")
        self.update_camera_zoom("Zoom to fit")
        
        # Enable playback and export controls
        for btn in [self.btn_play, self.btn_pause, self.btn_stop, self.btn_rewind, self.btn_export]:
            btn.configure(state="normal")
            
        self.log_message("Ready. Starting step-by-step build animation...")
        # Automatically start building animation for visual wow-factor!
        self._play_anim()

    def _play_anim(self):
        if not self.bricks or self.is_playing:
            return
        self.is_playing = True
        self._animate_step()

    def _pause_anim(self):
        self.is_playing = False

    def _stop_anim(self):
        self.is_playing = False
        self.current_layer = 0
        for layer in self.bricks:
            for actor in layer:
                actor.SetVisibility(False)
        self.progress_bar.set(0.0)
        self.plotter.render()

    def _rewind_anim(self):
        self._stop_anim()

    def _animate_step(self):
        """Recursively triggered method that reveals the building blocks layer by layer."""
        if not self.is_playing:
            return
            
        if self.current_layer < len(self.bricks):
            for actor in self.bricks[self.current_layer]:
                actor.SetVisibility(True)
                
            self.current_layer += 1
            progress = self.current_layer / len(self.bricks)
            self.progress_bar.set(progress)
            self.plotter.render()
            self.after(300, self._animate_step)
        else:
            self.is_playing = False

    def _handle_export(self):
        """Opens native file dialog and begins export on a separate thread."""
        if self.is_processing or not self.bricks:
            return
            
        filepath = filedialog.asksaveasfilename(
            defaultextension=".ldr",
            filetypes=[("LDraw Files", "*.ldr"), ("All Files", "*.*")],
            title="Export BrickGenius Model to LDraw"
        )
        
        if not filepath:
            return
            
        self.btn_export.configure(state="disabled", text="Exporting...")
        self.status_text_actor.set_text('upper_edge', "Exporting to LDraw...")
        self.plotter.render()
        
        threading.Thread(target=self._export_file_task, args=(filepath,), daemon=True).start()

    def _export_file_task(self, filepath):
        """Background thread task executing file export."""
        self.is_processing = True
        self.log_message(f"Starting LDraw export to: {filepath}")
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("0 BrickGenius Model\n")
                f.write(f"0 Name: {os.path.basename(filepath)}\n")
                f.write("0 Author: BrickGenius\n")
                f.write("0 // Generated by BrickGenius\n\n")
                
                # Group logical bricks by Z layer
                layers = {}
                for brick in self.logical_bricks:
                    z = brick['position'][2]
                    if z not in layers:
                        layers[z] = []
                    layers[z].append(brick)
                
                sorted_zs = sorted(layers.keys())
                total_steps = len(sorted_zs)
                
                for step_idx, z in enumerate(sorted_zs):
                    f.write(f"0 STEP\n")
                    f.write(f"0 // Layer {z}\n")
                    
                    for brick in layers[z]:
                        x, y, _ = brick['position']
                        dx, dy, _ = brick['size']
                        color_code = brick['color_code']
                        part_name = brick['part_name']
                        part_type = brick['part_type']
                        
                        rot = "1 0 0 0 1 0 0 0 1"
                        if part_type == 'wheel':
                            rot = "1 0 0 0 1 0 0 0 1"
                        else:
                            if dx < dy:
                                rot = "0 0 1 0 1 0 -1 0 0"
                                
                        grid_center_x = 15
                        grid_center_y = 15
                        x_center = x + dx / 2.0
                        y_center = y + dy / 2.0
                        
                        ldraw_x = (x_center - grid_center_x) * 20
                        ldraw_z = (y_center - grid_center_y) * 20
                        ldraw_y = -z * 24
                        
                        f.write(f"1 {color_code} {ldraw_x:.2f} {ldraw_y:.2f} {ldraw_z:.2f} {rot} {part_name}\n")
                        
                    self.log_message(f"Export progress: {int((step_idx + 1) / total_steps * 100)}% (Layer {z} written)")
                    progress = (step_idx + 1) / total_steps
                    self.after(0, lambda p=progress: self.progress_bar.set(p))
                    time.sleep(0.05)
                    
            filename = os.path.basename(filepath)
            self.log_message(f"Export Complete: {filename}")
            self.after(0, lambda: self.status_text_actor.set_text('upper_edge', f"Export Complete: {filename}"))
        except Exception as e:
            self.log_message(f"Export Failed: {str(e)}")
            self.after(0, lambda err=e: self.status_text_actor.set_text('upper_edge', f"Export Failed: {str(err)}"))
        finally:
            self.after(0, lambda: self.btn_export.configure(state="normal", text="Export LDraw"))
            self.after(0, self.plotter.render)
            self.after(0, lambda: self.progress_bar.set(0.0))
            self.is_processing = False

    def _handle_export_io(self):
        """Opens native file dialog and begins Stud.io export on a separate thread."""
        if self.is_processing or not self.bricks:
            return
            
        filepath = filedialog.asksaveasfilename(
            defaultextension=".io",
            filetypes=[("Stud.io Files", "*.io"), ("All Files", "*.*")],
            title="Export BrickGenius Model to Stud.io"
        )
        
        if not filepath:
            return
            
        self.btn_export.configure(state="disabled", text="Exporting...")
        self.status_text_actor.set_text('upper_edge', "Exporting to Stud.io...")
        self.plotter.render()
        
        threading.Thread(target=self._export_io_file_task, args=(filepath,), daemon=True).start()

    def _export_io_file_task(self, filepath):
        """Background thread task executing Stud.io zip archive generation."""
        self.is_processing = True
        self.log_message(f"Starting Stud.io export to: {filepath}")
        try:
            # Create LDraw content in memory
            ldraw_lines = []
            ldraw_lines.append("0 BrickGenius Model\n")
            ldraw_lines.append(f"0 Name: {os.path.basename(filepath)}\n")
            ldraw_lines.append("0 Author: BrickGenius\n")
            ldraw_lines.append("0 // Generated by BrickGenius\n\n")
            
            # Group logical bricks by Z layer
            layers = {}
            for brick in self.logical_bricks:
                z = brick['position'][2]
                if z not in layers:
                    layers[z] = []
                layers[z].append(brick)
            
            sorted_zs = sorted(layers.keys())
            total_steps = len(sorted_zs)
            
            for step_idx, z in enumerate(sorted_zs):
                ldraw_lines.append("0 STEP\n")
                ldraw_lines.append(f"0 // Layer {z}\n")
                
                for brick in layers[z]:
                    x, y, _ = brick['position']
                    dx, dy, _ = brick['size']
                    color_code = brick['color_code']
                    part_name = brick['part_name']
                    part_type = brick['part_type']
                    
                    rot = "1 0 0 0 1 0 0 0 1"
                    if part_type == 'wheel':
                        rot = "1 0 0 0 1 0 0 0 1"
                    else:
                        if dx < dy:
                            rot = "0 0 1 0 1 0 -1 0 0"
                            
                    grid_center_x = 15
                    grid_center_y = 15
                    x_center = x + dx / 2.0
                    y_center = y + dy / 2.0
                    
                    ldraw_x = (x_center - grid_center_x) * 20
                    ldraw_z = (y_center - grid_center_y) * 20
                    ldraw_y = -z * 24
                    
                    ldraw_lines.append(f"1 {color_code} {ldraw_x:.2f} {ldraw_y:.2f} {ldraw_z:.2f} {rot} {part_name}\n")
                
                progress = (step_idx + 1) / total_steps
                self.after(0, lambda p=progress: self.progress_bar.set(p))
                
            ldraw_content = "".join(ldraw_lines)
            
            # Write zip archive containing model.ldr and metadata .INFO
            with zipfile.ZipFile(filepath, 'w', zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("model.ldr", ldraw_content)
                zf.writestr("modelv1.ldr", ldraw_content)
                zf.writestr(".INFO", "[Studio]\nVersion=2.0\n")
                
            filename = os.path.basename(filepath)
            self.log_message(f"Stud.io Export Complete: {filename}")
            self.after(0, lambda: self.status_text_actor.set_text('upper_edge', f"Export Complete: {filename}"))
        except Exception as e:
            self.log_message(f"Stud.io Export Failed: {str(e)}")
            self.after(0, lambda err=e: self.status_text_actor.set_text('upper_edge', f"Export Failed: {str(err)}"))
        finally:
            self.after(0, lambda: self.btn_export.configure(state="normal", text="Export LDraw"))
            self.after(0, self.plotter.render)
            self.after(0, lambda: self.progress_bar.set(0.0))
            self.is_processing = False

    def _on_closing(self):
        """Clean up PyVista plot to prevent termination crashes before destroying the Tk context."""
        self.is_playing = False
        
        # If no mesh was generated and no image is uploaded, exit immediately
        if not self.mesh_generated and not self.selected_filepath:
            if hasattr(self, 'plotter'):
                self.plotter.close()
            self.destroy()
            return
            
        def save_and_exit_callback():
            self._save_project_on_exit()
            
        def exit_without_saving_callback():
            if hasattr(self, 'plotter'):
                self.plotter.close()
            self.destroy()
            
        # Spawn the custom modal popup
        dialog = ExitSaveDialog(self, save_and_exit_callback, exit_without_saving_callback)

    def _save_project_on_exit(self):
        import shutil
        import json
        import time
        import numpy as np
        
        try:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            project_dir = f"C:/BrickGenius/projects/Project_{timestamp}"
            os.makedirs(project_dir, exist_ok=True)
            
            # 1. Save original 2D image
            if self.selected_filepath and os.path.exists(self.selected_filepath):
                shutil.copy(self.selected_filepath, os.path.join(project_dir, "input_image.png"))
                
            # 2. Save physical scaled mesh file (.obj)
            if hasattr(self, 'base_mesh') and self.base_mesh is not None:
                scaled_mesh = self.base_mesh.copy()
                scale_factor = self.real_world_size_cm / 2.0
                scaled_mesh.apply_scale(scale_factor)
                min_z = np.min(scaled_mesh.vertices[:, 2])
                scaled_mesh.vertices[:, 2] -= min_z
                # Scale by 10.0 to convert centimeters to millimeters (1 unit = 1 mm for external slicers)
                scaled_mesh.apply_scale(10.0)
                scaled_mesh.export(os.path.join(project_dir, "model_mesh.obj"))
                
            # 3. Save config.json
            config_data = {
                "real_world_size_cm": self.real_world_size_cm,
                "model_selection": self.selected_model
            }
            with open(os.path.join(project_dir, "config.json"), "w", encoding="utf-8") as f:
                json.dump(config_data, f, indent=4)
                
            # Save logical bricks if generated
            if self.logical_bricks:
                with open(os.path.join(project_dir, "lego_bricks.json"), "w", encoding="utf-8") as f:
                    json.dump(self.logical_bricks, f, indent=4)
                    
            print(f"[Exit Handler] Project saved successfully to: {project_dir}")
        except Exception as e:
            print(f"[Exit Handler] Failed to save project: {e}")
        finally:
            if hasattr(self, 'plotter'):
                self.plotter.close()
            self.destroy()

    def _export_mesh_dialog(self):
        if not hasattr(self, 'base_mesh') or self.base_mesh is None:
            self.log_message("No mesh loaded to export.")
            return
            
        filepath = filedialog.asksaveasfilename(
            defaultextension=".obj",
            filetypes=[("Wavefront OBJ", "*.obj"), ("Stereolithography STL", "*.stl"), ("glTF Binary", "*.glb")],
            title="Export 3D Mesh"
        )
        if not filepath:
            return
            
        try:
            import numpy as np
            # Generate the final scaled, floor-aligned mesh matching the current slider value
            scaled_mesh = self.base_mesh.copy()
            scale_factor = self.real_world_size_cm / 2.0
            scaled_mesh.apply_scale(scale_factor)
            
            # Scale by 10.0 to convert centimeters to millimeters (1 unit = 1 mm for external slicers)
            scaled_mesh.apply_scale(10.0)
            
            # Export to the selected path
            scaled_mesh.export(filepath)
            self.log_message(f"Successfully exported physical mesh ({self.real_world_size_cm} cm / {self.real_world_size_cm * 10} mm) to: {filepath}")
        except Exception as e:
            self.log_message(f"Failed to export mesh: {str(e)}")

if __name__ == "__main__":
    app = BrickGeniusApp()
    app.mainloop()
