"""
Configuration file for 3D Geological Visualization
"""
import numpy as np

# View point settings
VIEW_ELEVATION = 30  # Elevation angle in degrees
VIEW_AZIMUTH = 45    # Azimuth angle in degrees
ZOOM_LEVEL = 1.0     # Zoom factor

# Axis scale settings
AXIS_SCALE_X = 1.0   # X-axis scale factor (default 1:1)
AXIS_SCALE_Y = 1.0   # Y-axis scale factor (default 1:1)
AXIS_SCALE_Z = 1.0   # Z-axis scale factor (default 1:1)

# Borehole settings
BOREHOLE_SHOW = True  # Show/hide borehole layer
BOREHOLE_DIAMETER = 0.5  # Diameter of borehole cylinders
BOREHOLE_COLOR = 'gray'  # Color for borehole outline
BOREHOLE_ALPHA = 0.3     # Transparency of borehole outline (0-1)
BOREHOLE_LINE_WIDTH = 0.5  # Line width for borehole outline
BOREHOLE_RESOLUTION = 6    # Number of segments for cylinder (lower = less dense)
BOREHOLE_SHOW_LABEL = True  # Show borehole ID label
BOREHOLE_LABEL_FONTSIZE = 8  # Font size for borehole ID label
BOREHOLE_LABEL_COLOR = 'black'  # Color for borehole ID label
BOREHOLE_LABEL_BG_ALPHA = 0.7  # Background alpha for label box

# Fault settings
FAULT_SHOW = True  # Show/hide fault layer
FAULT_DIAMETER = 0.5      # Same as borehole diameter
FAULT_COLOR = '#8B0000'   # Dark red color
FAULT_ALPHA = 1.0         # Opaque

# Fault zone settings
FAULT_ZONE_SHOW = True  # Show/hide fault zone layer
FAULT_ZONE_ALPHA = 0.3  # Transparency for fault zone faces (except center face)
FAULT_ZONE_CENTER_ALPHA = 1.0  # Transparency for center face (solid line)
FAULT_ZONE_CENTER_LINEWIDTH = 2.0  # Line width for center face
FAULT_ZONE_COLORS = [
    '#FF0000',  # Red
    '#00FF00',  # Green
    '#0000FF',  # Blue
    '#FFFF00',  # Yellow
    '#FF00FF',  # Magenta
    '#00FFFF',  # Cyan
    '#FFA500',  # Orange
    '#800080',  # Purple
]  # Different colors for each fault zone

# Strata settings
STRATA_SHOW = True  # Show/hide strata layer
STRATA_ALPHA = 0.4        # Transparency for strata surfaces
STRATA_SHOW_CONTOUR = True  # Show contour lines on strata surfaces
STRATA_SHOW_LABEL = True  # Show strata name labels on contours
STRATA_CONTOUR_LEVELS = 5  # Number of contour levels
STRATA_LABEL_FONTSIZE = 8  # Font size for strata labels
STRATA_COLORS = [
    '#FF6B6B',  # Red
    '#4ECDC4',  # Teal
    '#45B7D1',  # Blue
    '#FFA07A',  # Light Salmon
    '#98D8C8',  # Mint
    '#F7DC6F',  # Yellow
    '#BB8FCE',  # Purple
    '#85C1E2',  # Sky Blue
]

# Kriging settings
KRIGING_VARIANCE_MODEL = 'spherical'  # 'spherical', 'exponential', 'gaussian'
KRIGING_NLAGS = 6
KRIGING_RANGE = None  # Auto-detect if None

# Tunnel settings
TUNNEL_SHOW = True
TUNNEL_LINE_WIDTH = 2.0
TUNNEL_COLOR = '#333333'
TUNNEL_ALPHA = 0.8
TUNNEL_RESOLUTION = 50  # Number of points along tunnel axis

# DXF processing settings
DXF_SAMPLING_POINTS = 50  # Number of sampling points for DXF curves
DXF_SPLINE_PRECISION = 0.01  # Spline precision
DXF_BULGE_TOLERANCE = 0.001  # Bulge tolerance for arc approximation
DXF_FLIP_Y = True  # Flip Y coordinate if DXF section is inverted

# Output settings
OUTPUT_DPI = 300
OUTPUT_FORMAT = 'png'  # 'png', 'jpg', 'pdf', 'svg'
