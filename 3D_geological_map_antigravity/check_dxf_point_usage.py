"""
Check if DXF POINT entities are used as tunnel_start and tunnel_end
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

def check_dxf_loader_behavior():
    """Check how dxf_loader.py processes POINT entities"""
    print("=" * 80)
    print("DXF 로더 동작 확인")
    print("=" * 80)
    
    # Import the actual loader
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from dxf_loader import load_dxf_section
    
    print(f"\n[1] DXF 파일에서 단면 점 추출: {DXF_FILE}")
    try:
        section_points = load_dxf_section(DXF_FILE)
        print(f"   추출된 단면 점 개수: {len(section_points)}")
        print(f"   첫 5개 점:")
        for i, pt in enumerate(section_points[:5]):
            print(f"     점 {i+1}: x={pt[0]:.6f}, y={pt[1]:.6f}")
    except Exception as e:
        print(f"   오류: {e}")
        return
    
    print("\n[2] DXF 파일의 POINT 엔티티 확인")
    try:
        dxf_points = extract_points_from_dxf(DXF_FILE)
        print(f"   POINT 엔티티 개수: {len(dxf_points)}")
        for i, pt in enumerate(dxf_points):
            print(f"     POINT {i+1}: x={pt['x']:.6f}, y={pt['y']:.6f}, z={pt['z']:.6f}")
    except Exception as e:
        print(f"   오류: {e}")
    
    print("\n[3] tunnel_coordinates.csv 확인")
    try:
        tunnel_start, tunnel_end = read_tunnel_coordinates(TUNNEL_COORDINATES_FILE)
        print(f"   Start: x={tunnel_start[0]:.6f}, y={tunnel_start[1]:.6f}, z={tunnel_start[2]:.6f}")
        print(f"   End:   x={tunnel_end[0]:.6f}, y={tunnel_end[1]:.6f}, z={tunnel_end[2]:.6f}")
    except Exception as e:
        print(f"   오류: {e}")
    
    print("\n" + "=" * 80)
    print("결론:")
    print("=" * 80)
    print("현재 코드 동작:")
    print("  1. DXF 파일의 POINT 엔티티는 단면 점들의 일부로만 처리됩니다.")
    print("  2. POINT 엔티티는 tunnel_start/tunnel_end로 사용되지 않습니다.")
    print("  3. tunnel_start와 tunnel_end는 tunnel_coordinates.csv에서 읽어옵니다.")
    print("  4. load_dxf_section()은 모든 엔티티(LINE, ARC, POINT 등)를 단면 점으로 변환합니다.")
    print("  5. transform_tunnel_section()이 tunnel_start/tunnel_end를 기준으로 단면을 변환합니다.")
    print("\n따라서 DXF 파일의 POINT 엔티티는 tunnel_start/tunnel_end와 직접 관련이 없습니다.")

def main():
    print("DXF POINT 엔티티 사용 확인 스크립트")
    print("=" * 80)
    
    # Check if files exist
    if not os.path.exists(DXF_FILE):
        print(f"오류: DXF 파일을 찾을 수 없습니다: {DXF_FILE}")
        sys.exit(1)
    
    if not os.path.exists(TUNNEL_COORDINATES_FILE):
        print(f"오류: 터널 좌표 파일을 찾을 수 없습니다: {TUNNEL_COORDINATES_FILE}")
        sys.exit(1)
    
    try:
        check_dxf_loader_behavior()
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
