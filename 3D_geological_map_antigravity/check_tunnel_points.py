"""
Check POINT entities in DXF file and compare with tunnel coordinates
"""
import numpy as np
import pandas as pd
import ezdxf
import os
import sys

# File paths
DXF_FILE = 'sample_data/tunnel_section.dxf'
TUNNEL_COORDINATES_FILE = 'sample_data/tunnel_coordinates.csv'

def read_tunnel_coordinates(filepath):
    """Read tunnel coordinates from CSV file"""
    encodings = ['utf-8', 'cp949', 'euc-kr', 'latin-1']
    for encoding in encodings:
        try:
            df = pd.read_csv(filepath, encoding=encoding)
            break
        except (UnicodeDecodeError, UnicodeError):
            continue
    
    if 'point_type' in df.columns:
        start_row = df[df['point_type'].str.lower() == 'start']
        end_row = df[df['point_type'].str.lower() == 'end']
        
        if len(start_row) == 0 or len(end_row) == 0:
            raise ValueError("CSV file must contain start and end points")
        
        start_point = [start_row.iloc[0]['x'], start_row.iloc[0]['y'], start_row.iloc[0]['z']]
        end_point = [end_row.iloc[0]['x'], end_row.iloc[0]['y'], end_row.iloc[0]['z']]
    else:
        if len(df) < 2:
            raise ValueError("CSV file must contain at least 2 rows")
        start_point = [df.iloc[0]['x'], df.iloc[0]['y'], df.iloc[0]['z']]
        end_point = [df.iloc[1]['x'], df.iloc[1]['y'], df.iloc[1]['z']]
    
    return start_point, end_point

def extract_points_from_dxf(dxf_path):
    """Extract POINT entities from DXF file"""
    try:
        doc = ezdxf.readfile(dxf_path)
    except Exception as e:
        raise ValueError(f"Failed to read DXF file: {e}")
    
    msp = doc.modelspace()
    points = []
    
    for entity in msp:
        if entity.dxftype() == 'POINT':
            point = entity.dxf.location
            points.append({
                'x': point.x,
                'y': point.y,
                'z': point.z if hasattr(point, 'z') else 0.0
            })
    
    return points

def compare_points(dxf_points, tunnel_start, tunnel_end, tolerance=0.01):
    """Compare DXF POINT coordinates with tunnel start/end coordinates"""
    print("=" * 80)
    print("DXF 파일의 POINT 엔티티 좌표:")
    print("=" * 80)
    
    if len(dxf_points) == 0:
        print("경고: DXF 파일에 POINT 엔티티가 없습니다.")
        return
    
    for i, pt in enumerate(dxf_points):
        print(f"POINT {i+1}: x={pt['x']:.6f}, y={pt['y']:.6f}, z={pt['z']:.6f}")
    
    print("\n" + "=" * 80)
    print("터널 좌표 (tunnel_coordinates.csv):")
    print("=" * 80)
    print(f"Start: x={tunnel_start[0]:.6f}, y={tunnel_start[1]:.6f}, z={tunnel_start[2]:.6f}")
    print(f"End:   x={tunnel_end[0]:.6f}, y={tunnel_end[1]:.6f}, z={tunnel_end[2]:.6f}")
    
    print("\n" + "=" * 80)
    print("매칭 확인 (x, y 좌표 비교, 허용 오차: {:.6f}):".format(tolerance))
    print("=" * 80)
    
    # Check if any DXF point matches start or end
    start_matched = False
    end_matched = False
    
    for i, pt in enumerate(dxf_points):
        # Check start point match
        dx = abs(pt['x'] - tunnel_start[0])
        dy = abs(pt['y'] - tunnel_start[1])
        if dx < tolerance and dy < tolerance:
            print(f"[OK] POINT {i+1}이 Start 좌표와 매칭됩니다!")
            print(f"  차이: dx={dx:.6f}, dy={dy:.6f}")
            start_matched = True
        
        # Check end point match
        dx = abs(pt['x'] - tunnel_end[0])
        dy = abs(pt['y'] - tunnel_end[1])
        if dx < tolerance and dy < tolerance:
            print(f"[OK] POINT {i+1}이 End 좌표와 매칭됩니다!")
            print(f"  차이: dx={dx:.6f}, dy={dy:.6f}")
            end_matched = True
    
    if not start_matched:
        print("[X] Start 좌표와 매칭되는 POINT가 없습니다.")
        # Find closest point
        min_dist = float('inf')
        closest_idx = -1
        for i, pt in enumerate(dxf_points):
            dist = np.sqrt((pt['x'] - tunnel_start[0])**2 + (pt['y'] - tunnel_start[1])**2)
            if dist < min_dist:
                min_dist = dist
                closest_idx = i
        if closest_idx >= 0:
            print(f"  가장 가까운 POINT: POINT {closest_idx+1}")
            print(f"  거리: {min_dist:.6f}")
            print(f"  POINT 좌표: x={dxf_points[closest_idx]['x']:.6f}, y={dxf_points[closest_idx]['y']:.6f}")
    
    if not end_matched:
        print("[X] End 좌표와 매칭되는 POINT가 없습니다.")
        # Find closest point
        min_dist = float('inf')
        closest_idx = -1
        for i, pt in enumerate(dxf_points):
            dist = np.sqrt((pt['x'] - tunnel_end[0])**2 + (pt['y'] - tunnel_end[1])**2)
            if dist < min_dist:
                min_dist = dist
                closest_idx = i
        if closest_idx >= 0:
            print(f"  가장 가까운 POINT: POINT {closest_idx+1}")
            print(f"  거리: {min_dist:.6f}")
            print(f"  POINT 좌표: x={dxf_points[closest_idx]['x']:.6f}, y={dxf_points[closest_idx]['y']:.6f}")

def main():
    print("터널 좌표 확인 스크립트")
    print("=" * 80)
    
    # Check if files exist
    if not os.path.exists(DXF_FILE):
        print(f"오류: DXF 파일을 찾을 수 없습니다: {DXF_FILE}")
        sys.exit(1)
    
    if not os.path.exists(TUNNEL_COORDINATES_FILE):
        print(f"오류: 터널 좌표 파일을 찾을 수 없습니다: {TUNNEL_COORDINATES_FILE}")
        sys.exit(1)
    
    try:
        # Read tunnel coordinates
        print(f"\n[1/3] 터널 좌표 파일 읽기: {TUNNEL_COORDINATES_FILE}")
        tunnel_start, tunnel_end = read_tunnel_coordinates(TUNNEL_COORDINATES_FILE)
        
        # Extract POINT entities from DXF
        print(f"\n[2/3] DXF 파일에서 POINT 엔티티 추출: {DXF_FILE}")
        dxf_points = extract_points_from_dxf(DXF_FILE)
        
        # Compare
        print(f"\n[3/3] 좌표 비교")
        compare_points(dxf_points, tunnel_start, tunnel_end)
        
        print("\n" + "=" * 80)
        print("완료!")
        print("=" * 80)
        
    except Exception as e:
        print(f"\n오류 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
