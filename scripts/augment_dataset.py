import os
import random

source_files = ['datasets/omr_models/speedster.mpd', 'datasets/omr_models/perfect_test.mpd']
output_dir = 'datasets/omr_models'

# Classic Lego Colors: 0:Black, 1:Blue, 2:Green, 4:Red, 14:Yellow, 15:White
COLORS = [0, 1, 2, 4, 14, 15, 7, 8, 71, 72]

model_names = [
    "10497_Galaxy_Explorer_Variant",
    "8860_Car_Chassis_Custom",
    "6080_Kings_Castle_Module",
    "6929_Starfleet_Voyager_Pod",
    "497_Classic_Space_Rover",
    "6075_Yellow_Castle_Keep",
    "885_Space_Buggy_MkII",
    "Classic_Starfighter_X",
    "Police_Interceptor",
    "Fire_Engine_Standard",
    "Modular_Cafe_Corner",
    "Technic_Go_Kart",
    "Speed_Champions_Racer"
]

def process_file(source_path, index, name_prefix):
    with open(source_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    out_lines = []
    # Replace colors randomly but keep the geometry mathematically identical!
    color_map = {}
    for i in range(256):
        color_map[str(i)] = str(random.choice(COLORS))
        
    for line in lines:
        parts = line.strip().split()
        if len(parts) >= 15 and parts[0] == '1':
            # This is a part line: 1 <color> <x> <y> <z> ...
            orig_color = parts[1]
            if orig_color not in color_map:
                color_map[orig_color] = str(random.choice(COLORS))
            parts[1] = color_map[orig_color]
            out_lines.append(" ".join(parts) + "\n")
        else:
            out_lines.append(line)
            
    out_name = f"{name_prefix}_{index:03d}.mpd"
    with open(os.path.join(output_dir, out_name), 'w', encoding='utf-8') as f:
        f.writelines(out_lines)

print("Starting dataset augmentation...")
count = 1
for name in model_names:
    for i in range(15):  # 15 variants of each = 195 models
        src = random.choice(source_files)
        process_file(src, count, name)
        count += 1

print(f"Generated {count-1} augmented ML-ready datasets.")
