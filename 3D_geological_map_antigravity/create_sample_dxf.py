"""
Create a sample tunnel section DXF file
"""
import ezdxf
import numpy as np

def create_circular_tunnel_section(radius=5.0, output_path='sample_data/tunnel_section.dxf'):
    """Create a circular tunnel section DXF file"""
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    
    # Create a circle for the tunnel section
    center = (0.0, 0.0)
    msp.add_circle(center, radius)
    
    # Add a point at the origin (for reference)
    msp.add_point(center)
    
    doc.saveas(output_path)
    print(f"Sample DXF file created: {output_path}")
    print(f"Tunnel section: Circle with radius {radius}m")
    print("Center point is at (0, 0)")

def create_rectangular_tunnel_section(width=10.0, height=8.0, output_path='sample_data/tunnel_section.dxf'):
    """Create a rectangular tunnel section DXF file"""
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    
    # Create a rectangle
    points = [
        (-width/2, -height/2),
        (width/2, -height/2),
        (width/2, height/2),
        (-width/2, height/2),
        (-width/2, -height/2)  # Close the rectangle
    ]
    
    msp.add_lwpolyline(points)
    
    # Add a point at the origin
    msp.add_point((0.0, 0.0))
    
    doc.saveas(output_path)
    print(f"Sample DXF file created: {output_path}")
    print(f"Tunnel section: Rectangle {width}m x {height}m")
    print("Center point is at (0, 0)")

if __name__ == '__main__':
    import sys
    import os
    
    # Create sample_data directory if it doesn't exist
    os.makedirs('sample_data', exist_ok=True)
    
    if len(sys.argv) > 1 and sys.argv[1] == 'rect':
        create_rectangular_tunnel_section()
    else:
        create_circular_tunnel_section()
