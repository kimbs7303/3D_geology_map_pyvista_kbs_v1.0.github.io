"""
Simplified run script for 3D Geological Visualization
"""
import sys
import os
from geological_3d_viz import Geological3DVisualizer
from config import *

# Default data paths
DATA_DIR = 'sample_data'
BOREHOLE_FILE = os.path.join(DATA_DIR, 'borehole_coordinates.csv')
STRATA_FILE = os.path.join(DATA_DIR, 'strata_depths.csv')
FAULT_FILE = os.path.join(DATA_DIR, 'fault_depths.csv')
FAULT_ZONE_FILE = os.path.join(DATA_DIR, 'fault_zones.csv')
TUNNEL_DXF_FILE = os.path.join(DATA_DIR, 'tunnel_section.dxf')
TUNNEL_COORDINATES_FILE = os.path.join(DATA_DIR, 'tunnel_coordinates.csv')

# Tunnel coordinates (fallback if CSV file doesn't exist)
# These will be used only if tunnel_coordinates.csv is not found
TUNNEL_START = [534785.74, 189392.316, 112.258]  # [x, y, z]
TUNNEL_END = [534847.1961, 189419.0117, 112.754]    # [x, y, z]

def main():
    print("=" * 60)
    print("3D Geological Map Visualization")
    print("=" * 60)
    
    # Check if data files exist
    if not os.path.exists(BOREHOLE_FILE):
        print(f"ERROR: Borehole file not found: {BOREHOLE_FILE}")
        print("Please create the data files according to the format guide.")
        sys.exit(1)
    
    if not os.path.exists(STRATA_FILE):
        print(f"ERROR: Strata file not found: {STRATA_FILE}")
        sys.exit(1)
    
    if not os.path.exists(FAULT_FILE):
        print(f"ERROR: Fault file not found: {FAULT_FILE}")
        sys.exit(1)
    
    # Create visualizer
    viz = Geological3DVisualizer()
    
    try:
        # Load data
        print("\n[1/4] Loading borehole coordinates...")
        viz.load_borehole_coordinates(BOREHOLE_FILE)
        print(f"   Loaded {len(viz.borehole_data)} boreholes")
        unique_ids = viz.borehole_data['borehole_id'].unique().tolist()
        # Try to sort if possible (for numeric strings), otherwise just list
        try:
            # Try natural sorting for IDs like BH-01, BH-02, etc.
            unique_ids_sorted = sorted(unique_ids, key=lambda x: (x.split('-')[0] if '-' in str(x) else x, 
                                                                  int(x.split('-')[1]) if '-' in str(x) and x.split('-')[1].isdigit() else 0))
            print(f"   Borehole IDs: {unique_ids_sorted}")
        except:
            print(f"   Borehole IDs: {unique_ids}")
        
        print("\n[2/4] Loading strata depths...")
        viz.load_strata_depths(STRATA_FILE)
        print(f"   Loaded {len(viz.strata_data)} strata records")
        
        print("\n[3/5] Loading fault depths...")
        viz.load_fault_depths(FAULT_FILE)
        print(f"   Loaded {len(viz.fault_data)} fault records")
        
        # Load fault zones if file exists
        if os.path.exists(FAULT_ZONE_FILE):
            print("\n[4/6] Loading fault zones...")
            try:
                viz.load_fault_zones(FAULT_ZONE_FILE)
                print(f"   Loaded {len(viz.fault_zone_data)} fault zones")
                zone_names = viz.fault_zone_data['fault_zone_name'].unique().tolist()
                print(f"   Fault zone names: {zone_names}")
            except Exception as e:
                print(f"   Warning: Failed to load fault zones: {e}")
        else:
            print(f"\n[4/6] Fault zone file not found: {FAULT_ZONE_FILE}")
            print("   Skipping fault zone visualization")
        
        # Load tunnel if DXF file exists
        if os.path.exists(TUNNEL_DXF_FILE):
            print("\n[5/6] Loading tunnel coordinates...")
            # Try to load from CSV file first
            if os.path.exists(TUNNEL_COORDINATES_FILE):
                try:
                    tunnel_start, tunnel_end = viz.load_tunnel_coordinates(TUNNEL_COORDINATES_FILE)
                    print(f"   Tunnel coordinates loaded from CSV")
                    print(f"   Start: {tunnel_start}")
                    print(f"   End: {tunnel_end}")
                except Exception as e:
                    print(f"   Warning: Failed to load tunnel coordinates from CSV: {e}")
                    print(f"   Using fallback coordinates from run.py")
                    tunnel_start = TUNNEL_START
                    tunnel_end = TUNNEL_END
            else:
                print(f"   Tunnel coordinates CSV not found: {TUNNEL_COORDINATES_FILE}")
                print(f"   Using fallback coordinates from run.py")
                tunnel_start = TUNNEL_START
                tunnel_end = TUNNEL_END
            
            print("\n[6/6] Loading tunnel DXF data...")
            viz.load_tunnel_data(TUNNEL_DXF_FILE, tunnel_start, tunnel_end)
            print("   Tunnel data loaded")
        else:
            print(f"\n[5/6] Tunnel DXF file not found: {TUNNEL_DXF_FILE}")
            print("   Skipping tunnel visualization")
        
        # Visualize
        print("\n" + "=" * 60)
        print("Creating 3D visualization...")
        print("=" * 60)
        print("\nYou can adjust the view by:")
        print("  - Rotating: Click and drag")
        print("  - Zooming: Scroll wheel")
        print("  - Panning: Right-click and drag")
        print("\nClose the window to exit.")
        print("=" * 60)
        
        viz.visualize(interactive=True, save_path='geological_3d_result.png')
        
        print("\nVisualization completed!")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
