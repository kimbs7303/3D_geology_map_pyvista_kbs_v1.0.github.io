"""
3D Geological Map Visualization
Main visualization script
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import matplotlib.patches as mpatches
from matplotlib.widgets import Slider, CheckButtons, RadioButtons, TextBox, Button
import matplotlib.font_manager as fm
import platform
import warnings

from renderer_pv import PyVistaRenderer, PYVISTA_AVAILABLE
from config import *
from dxf_loader import load_dxf_section, transform_tunnel_section
from kriging_interpolation import kriging_interpolate

# Set Korean font for matplotlib
def set_korean_font():
    """Set Korean font for matplotlib"""
    system = platform.system()
    if system == 'Windows':
        # Windows: Try Malgun Gothic, NanumGothic, etc.
        korean_fonts = ['Malgun Gothic', 'NanumGothic', 'NanumBarunGothic', 'Gulim', 'Batang']
    elif system == 'Darwin':  # macOS
        korean_fonts = ['AppleGothic', 'NanumGothic', 'NanumBarunGothic']
    else:  # Linux
        korean_fonts = ['NanumGothic', 'NanumBarunGothic', 'DejaVu Sans']
    
    # Try to find and set Korean font
    for font_name in korean_fonts:
        try:
            plt.rcParams['font.family'] = font_name
            plt.rcParams['axes.unicode_minus'] = False  # Fix minus sign display
            # Test if font works
            test_font = fm.findfont(fm.FontProperties(family=font_name))
            if test_font:
                break
        except:
            continue
    
    # If no Korean font found, use default and warn
    if 'font.family' not in plt.rcParams or plt.rcParams['font.family'] == 'DejaVu Sans':
        print("Warning: Korean font not found. Korean text may not display correctly.")
        print("Please install a Korean font (e.g., NanumGothic) or set font manually.")

# Initialize Korean font
set_korean_font()


class Geological3DVisualizer:
    def __init__(self, config=None):
        """Initialize the 3D geological visualizer"""
        self.config = config if config else type('Config', (), {
            'view_elevation': VIEW_ELEVATION,
            'view_azimuth': VIEW_AZIMUTH,
            'zoom_level': ZOOM_LEVEL,
            'borehole_show': BOREHOLE_SHOW,
            'borehole_diameter': BOREHOLE_DIAMETER,
            'borehole_color': BOREHOLE_COLOR,
            'borehole_alpha': BOREHOLE_ALPHA,
            'borehole_line_width': BOREHOLE_LINE_WIDTH,
            'borehole_resolution': BOREHOLE_RESOLUTION,
            'borehole_show_label': BOREHOLE_SHOW_LABEL,
            'borehole_label_fontsize': BOREHOLE_LABEL_FONTSIZE,
            'borehole_label_color': BOREHOLE_LABEL_COLOR,
            'borehole_label_bg_alpha': BOREHOLE_LABEL_BG_ALPHA,
            'fault_show': FAULT_SHOW,
            'fault_diameter': FAULT_DIAMETER,
            'fault_color': FAULT_COLOR,
            'fault_alpha': FAULT_ALPHA,
            'fault_zone_show': FAULT_ZONE_SHOW,
            'fault_zone_alpha': FAULT_ZONE_ALPHA,
            'fault_zone_center_alpha': FAULT_ZONE_CENTER_ALPHA,
            'fault_zone_center_linewidth': FAULT_ZONE_CENTER_LINEWIDTH,
            'fault_zone_colors': FAULT_ZONE_COLORS,
            'strata_show': STRATA_SHOW,
            'strata_alpha': STRATA_ALPHA,
            'strata_colors': STRATA_COLORS,
            'strata_show_contour': STRATA_SHOW_CONTOUR,
            'strata_show_label': STRATA_SHOW_LABEL,
            'strata_contour_levels': STRATA_CONTOUR_LEVELS,
            'strata_label_fontsize': STRATA_LABEL_FONTSIZE,
            'kriging_variance_model': KRIGING_VARIANCE_MODEL,
            'kriging_nlags': KRIGING_NLAGS,
            'kriging_range': KRIGING_RANGE,
            'tunnel_show': TUNNEL_SHOW,
            'tunnel_line_width': TUNNEL_LINE_WIDTH,
            'tunnel_color': TUNNEL_COLOR,
            'tunnel_alpha': TUNNEL_ALPHA,
            'tunnel_resolution': TUNNEL_RESOLUTION,
            'dxf_sampling_points': DXF_SAMPLING_POINTS,
            'dxf_spline_precision': DXF_SPLINE_PRECISION,
            'dxf_bulge_tolerance': DXF_BULGE_TOLERANCE,
            'dxf_flip_y': DXF_FLIP_Y,
            'axis_scale_x': AXIS_SCALE_X,
            'axis_scale_y': AXIS_SCALE_Y,
            'axis_scale_z': AXIS_SCALE_Z,
        })
        
        self.fig = None
        self.ax = None
        self.borehole_data = None
        self.strata_data = None
        self.fault_data = None
        self.fault_zone_data = None
        self.tunnel_data = None
        
        # Store plot objects for layer toggling
        self.strata_plots = {}  # Dictionary: {strata_name: [plot_objects]}
        self.strata_labels_dict = {}  # Dictionary: {strata_name: [label_objects]}
        self.borehole_plots = []
        self.borehole_labels = []  # List of borehole label objects
        self.fault_plots = []
        self.fault_zone_plots = {}  # Dictionary: {fault_zone_name: [plot_objects]}
        self.tunnel_plots = []
        
    def _read_csv_with_encoding(self, filepath):
        """Read CSV file with automatic encoding detection"""
        encodings = ['utf-8', 'cp949', 'euc-kr', 'latin-1']
        for encoding in encodings:
            try:
                return pd.read_csv(filepath, encoding=encoding)
            except (UnicodeDecodeError, UnicodeError):
                continue
        # If all encodings fail, try with errors='ignore'
        try:
            return pd.read_csv(filepath, encoding='utf-8', errors='ignore')
        except Exception as e:
            raise ValueError(f"Failed to read CSV file {filepath}: {e}. Please check file encoding.")
    
    def load_borehole_coordinates(self, filepath):
        """Load borehole coordinates from CSV file"""
        df = self._read_csv_with_encoding(filepath)
        required_cols = ['borehole_id', 'x', 'y', 'z']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"CSV file must contain columns: {required_cols}")
        # Store as DataFrame to keep borehole_id mapping
        self.borehole_data = df[required_cols].copy()
        return self.borehole_data
    
    def load_strata_depths(self, filepath):
        """Load strata depth ranges from CSV file"""
        df = self._read_csv_with_encoding(filepath)
        required_cols = ['borehole_id', 'strata_name', 'top_depth', 'bottom_depth']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"CSV file must contain columns: {required_cols}")
        self.strata_data = df
        return self.strata_data
    
    def load_fault_depths(self, filepath):
        """Load fault depth ranges from CSV file"""
        df = self._read_csv_with_encoding(filepath)
        required_cols = ['borehole_id', 'top_depth', 'bottom_depth']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"CSV file must contain columns: {required_cols}")
        self.fault_data = df
        return self.fault_data
    
    def load_fault_zones(self, filepath):
        """Load fault zone data from CSV file
        
        New flexible CSV format (row-wise, arbitrary number of points):
        
        fault_zone_name,side,point_index,x,y,z,width
        F1,upper,1,189340.14,534931.87,132.42,5.0
        F1,upper,2,189353.08,534912.64,133.48,5.0
        F1,upper,3,189366.01,534893.41,134.53,5.0
        F1,lower,1,189340.14,534931.87,127.42,5.0
        F1,lower,2,189353.08,534912.64,128.48,5.0
        F1,lower,3,189366.01,534893.41,129.53,5.0
        
        Parameters:
        -----------
        fault_zone_name : string
            Name/ID of the fault zone
        side : string
            'upper' or 'lower' (case-insensitive)
        point_index : int
            Order of points along the fault trace (1 = start, N = end)
        x, y, z : float
            Coordinates of each point (meters)
        width : float
            Total width of the fault zone (meters)
        """
        df = self._read_csv_with_encoding(filepath)
        required_cols = ['fault_zone_name', 'side', 'point_index', 'x', 'y', 'z', 'width']
        if not all(col in df.columns for col in required_cols):
            raise ValueError(f"CSV file must contain columns: {required_cols}")
        
        # Normalize side and ensure point_index is integer
        df['side'] = df['side'].astype(str).str.lower().str.strip()
        df['point_index'] = df['point_index'].astype(int)
        
        self.fault_zone_data = df
        return self.fault_zone_data
    
    def load_tunnel_coordinates(self, filepath):
        """Load tunnel start and end coordinates from CSV file
        
        CSV format options:
        1. With point_type column:
           point_type,x,y,z
           start,534785.74,189392.316,112.258
           end,534847.1961,189419.0117,112.754
        
        2. Without point_type (first row = start, second row = end):
           x,y,z
           534785.74,189392.316,112.258
           534847.1961,189419.0117,112.754
        """
        df = self._read_csv_with_encoding(filepath)
        
        # Check if point_type column exists
        if 'point_type' in df.columns:
            required_cols = ['point_type', 'x', 'y', 'z']
            if not all(col in df.columns for col in required_cols):
                raise ValueError(f"CSV file must contain columns: {required_cols}")
            
            start_row = df[df['point_type'].str.lower() == 'start']
            end_row = df[df['point_type'].str.lower() == 'end']
            
            if len(start_row) == 0:
                raise ValueError("CSV file must contain a row with point_type='start'")
            if len(end_row) == 0:
                raise ValueError("CSV file must contain a row with point_type='end'")
            
            start_point = [start_row.iloc[0]['x'], start_row.iloc[0]['y'], start_row.iloc[0]['z']]
            end_point = [end_row.iloc[0]['x'], end_row.iloc[0]['y'], end_row.iloc[0]['z']]
        else:
            # Without point_type: first row = start, second row = end
            required_cols = ['x', 'y', 'z']
            if not all(col in df.columns for col in required_cols):
                raise ValueError(f"CSV file must contain columns: {required_cols}")
            
            if len(df) < 2:
                raise ValueError("CSV file must contain at least 2 rows (start and end points)")
            
            start_point = [df.iloc[0]['x'], df.iloc[0]['y'], df.iloc[0]['z']]
            end_point = [df.iloc[1]['x'], df.iloc[1]['y'], df.iloc[1]['z']]
        
        return start_point, end_point
    
    def load_tunnel_data(self, dxf_path, start_point, end_point):
        """Load tunnel section from DXF file"""
        section_points, reference_point = load_dxf_section(
            dxf_path,
            sampling_points=self.config.dxf_sampling_points,
            spline_precision=self.config.dxf_spline_precision,
            bulge_tolerance=self.config.dxf_bulge_tolerance
        )
        
        start_pt = np.array(start_point)
        end_pt = np.array(end_point)
        
        sections = transform_tunnel_section(section_points, start_pt, end_pt, 
                                            reference_point=reference_point,
                                            flip_y=self.config.dxf_flip_y)
        self.tunnel_data = {
            'start_section': sections[0],
            'end_section': sections[1],
            'start_point': start_pt,
            'end_point': end_pt
        }
        return self.tunnel_data
    
    def create_borehole_cylinder(self, x, y, z_top, z_bottom, diameter, resolution):
        """Create a cylinder for borehole visualization"""
        radius = diameter / 2
        theta = np.linspace(0, 2 * np.pi, resolution)
        
        # Create cylinder surface
        z_vals = np.linspace(z_bottom, z_top, 2)
        cylinder_points = []
        
        for z in z_vals:
            for t in theta:
                cylinder_points.append([x + radius * np.cos(t), y + radius * np.sin(t), z])
        
        # Create faces for the cylinder
        faces = []
        n_theta = len(theta)
        
        for i in range(n_theta):
            i_next = (i + 1) % n_theta
            # Side faces
            faces.append([
                [x + radius * np.cos(theta[i]), y + radius * np.sin(theta[i]), z_bottom],
                [x + radius * np.cos(theta[i_next]), y + radius * np.sin(theta[i_next]), z_bottom],
                [x + radius * np.cos(theta[i_next]), y + radius * np.sin(theta[i_next]), z_top],
                [x + radius * np.cos(theta[i]), y + radius * np.sin(theta[i]), z_top]
            ])
        
        return faces
    
    def plot_boreholes(self):
        """Plot boreholes as cylinders"""
        if self.borehole_data is None:
            return
        
        # Clear existing labels before plotting (to avoid duplicates)
        # Remove old labels if they exist
        for label_obj in self.borehole_labels:
            try:
                if hasattr(label_obj, 'remove'):
                    label_obj.remove()
            except:
                pass
        self.borehole_labels = []
        
        for idx, row in self.borehole_data.iterrows():
            borehole_id = str(row['borehole_id'])
            x = row['x']
            y = row['y']
            z = row['z']  # z is elevation (ground surface elevation)
            
            # Find min and max depth for this borehole
            # z_min and z_max are calculated from elevation (z)
            z_min = z  # Start from elevation
            z_max = z  # Start from elevation
            
            if self.strata_data is not None:
                borehole_strata = self.strata_data[self.strata_data['borehole_id'] == borehole_id]
                if len(borehole_strata) > 0:
                    # top_depth and bottom_depth are already elevation values
                    z_min = min(z_min, borehole_strata['bottom_depth'].min())
                    z_max = max(z_max, borehole_strata['top_depth'].max())
            
            if self.fault_data is not None:
                borehole_faults = self.fault_data[self.fault_data['borehole_id'] == borehole_id]
                if len(borehole_faults) > 0:
                    # top_depth and bottom_depth are already elevation values
                    z_min = min(z_min, borehole_faults['bottom_depth'].min())
                    z_max = max(z_max, borehole_faults['top_depth'].max())
            
            # Create cylinder
            faces = self.create_borehole_cylinder(
                x, y, z_max, z_min,
                self.config.borehole_diameter,
                self.config.borehole_resolution
            )
            
            # Plot cylinder outline only
            for face in faces:
                face_array = np.array(face)
                plot_obj = self.ax.plot3D(
                    face_array[:, 0], face_array[:, 1], face_array[:, 2],
                    color=self.config.borehole_color, alpha=self.config.borehole_alpha,
                    linewidth=self.config.borehole_line_width
                )
                self.borehole_plots.extend(plot_obj)
            
            # Add borehole ID label at the top of the borehole
            # Always create label, but control visibility
            label_obj = self.ax.text(x, y, z_max, borehole_id, 
                        fontsize=self.config.borehole_label_fontsize, 
                        color=self.config.borehole_label_color, 
                        bbox=dict(boxstyle='round,pad=0.3', 
                                 facecolor='white', 
                                 alpha=self.config.borehole_label_bg_alpha, 
                                 edgecolor='gray'),
                        visible=self.config.borehole_show_label)
            self.borehole_labels.append(label_obj)
    
    def plot_faults(self):
        """Plot faults as filled cylinders"""
        if not self.config.fault_show or self.fault_data is None or self.borehole_data is None:
            return
        
        for idx, row in self.fault_data.iterrows():
            borehole_id = str(row['borehole_id'])
            # Find borehole by borehole_id
            borehole_row = self.borehole_data[self.borehole_data['borehole_id'] == borehole_id]
            if len(borehole_row) == 0:
                continue
            
            x = borehole_row.iloc[0]['x']
            y = borehole_row.iloc[0]['y']
            top_depth = row['top_depth']  # Already elevation value
            bottom_depth = row['bottom_depth']  # Already elevation value
            
            # top_depth and bottom_depth are already elevation values
            z_top = top_depth
            z_bottom = bottom_depth
            
            # Create filled cylinder for fault
            faces = self.create_borehole_cylinder(
                x, y, z_top, z_bottom,
                self.config.fault_diameter,
                self.config.borehole_resolution
            )
            
            # Plot as filled surface
            poly = Poly3DCollection(faces, alpha=self.config.fault_alpha, 
                                   facecolor=self.config.fault_color, 
                                   edgecolor='none')
            collection = self.ax.add_collection3d(poly)
            self.fault_plots.append(collection)
    
    def create_fault_zone_box(self, upper_points, lower_points, width):
        """Create a fault zone volume by offsetting the center surface by width/2
        
        Parameters:
        -----------
        upper_points : numpy.ndarray
            (N, 3) array of upper line points (ordered from start to end)
        lower_points : numpy.ndarray
            (N, 3) array of lower line points (ordered from start to end)
        width : float
            Total width of the fault zone (m); half applied to each side of center surface
            
        Returns:
        --------
        vertices : numpy.ndarray
            Array of box vertices
        faces : list
            List of face vertex indices
        center_face : list
            Center polygon (for solid line drawing)
        """
        # Ensure same number of points on upper and lower
        n_pts = min(len(upper_points), len(lower_points))
        if n_pts < 2:
            raise ValueError("Fault zone must have at least 2 points on each side")
        
        upper = upper_points[:n_pts]
        lower = lower_points[:n_pts]
        
        # Center surface polygon (ordered): upper (start->end), then lower (end->start)
        center_points = np.vstack([upper, lower[::-1]])
        
        # Compute a stable normal for the center surface
        def _surface_normal(pts):
            # Use two non-collinear edges to derive normal
            v1 = pts[1] - pts[0]
            v2 = pts[-1] - pts[0]
            normal = np.cross(v1, v2)
            if np.linalg.norm(normal) < 1e-8 and len(pts) > 2:
                # Fallback: try another pair
                v1 = pts[2] - pts[0]
                normal = np.cross(v1, v2)
            if np.linalg.norm(normal) < 1e-8:
                # Final fallback to vertical
                normal = np.array([0.0, 0.0, 1.0])
            return normal / np.linalg.norm(normal)
        
        normal = _surface_normal(center_points)
        offset_vec = normal * (width / 2.0)
        
        # Offset polygons (positive and negative side)
        pos_face = center_points + offset_vec
        neg_face = center_points - offset_vec
        
        # Vertices array: pos then neg
        vertices = np.vstack([pos_face, neg_face])
        
        # Faces: top (pos), bottom (neg), and side quads connecting corresponding edges
        faces = []
        n = len(center_points)
        # Top and bottom
        faces.append(list(range(0, n)))          # Positive offset face
        faces.append(list(range(n, 2 * n)))      # Negative offset face
        # Sides
        for i in range(n):
            j = (i + 1) % n
            faces.append([i, j, n + j, n + i])
        
        # Center face (original surface) for solid line
        center_face = center_points.tolist()
        
        return vertices, faces, center_face
    
    def plot_fault_zones(self, fault_zone_names=None):
        """Plot fault zones as rectangular boxes
        
        Parameters:
        -----------
        fault_zone_names : list or None
            List of fault zone names to plot. If None, plot all fault zones.
        """
        if not self.config.fault_zone_show or self.fault_zone_data is None:
            return
        
        # Filter by fault zone names if provided
        if fault_zone_names is not None:
            data_to_plot = self.fault_zone_data[self.fault_zone_data['fault_zone_name'].isin(fault_zone_names)]
        else:
            data_to_plot = self.fault_zone_data
        
        # Get unique fault zone names for color assignment
        unique_names = data_to_plot['fault_zone_name'].unique()
        name_to_color = {name: self.config.fault_zone_colors[i % len(self.config.fault_zone_colors)] 
                        for i, name in enumerate(unique_names)}
        
        # Group by fault_zone_name to handle arbitrary number of points
        for fault_zone_name, group in data_to_plot.groupby('fault_zone_name'):
            color = name_to_color[fault_zone_name]
            
            # Split upper/lower and sort by point_index
            upper_df = group[group['side'].isin(['upper', 'top'])].sort_values('point_index')
            lower_df = group[group['side'].isin(['lower', 'bottom'])].sort_values('point_index')
            
            if len(upper_df) < 2 or len(lower_df) < 2:
                warnings.warn(f"Fault zone '{fault_zone_name}' must have at least 2 upper and 2 lower points. Skipping.")
                continue
            
            # Ensure same number of points on each side
            n_pts = min(len(upper_df), len(lower_df))
            upper_points = upper_df[['x', 'y', 'z']].values[:n_pts]
            lower_points = lower_df[['x', 'y', 'z']].values[:n_pts]
            
            # Use the first width value (assumed constant within a zone)
            width = float(group['width'].iloc[0])
            
            try:
                vertices, faces, center_face = self.create_fault_zone_box(
                    upper_points, lower_points, width
                )
                
                # Initialize list for this fault zone if not exists
                if fault_zone_name not in self.fault_zone_plots:
                    self.fault_zone_plots[fault_zone_name] = []
                
                # Create faces for plotting (excluding center face)
                face_vertices = []
                for face in faces:
                    face_vertices.append([vertices[i] for i in face])
                
                # Plot box faces with transparency
                poly = Poly3DCollection(face_vertices, alpha=self.config.fault_zone_alpha,
                                       facecolor=color,
                                       edgecolor='none', linewidths=0)
                collection = self.ax.add_collection3d(poly)
                self.fault_zone_plots[fault_zone_name].append(collection)
                
                # Plot center face as solid line
                center_face_array = np.array(center_face)
                # Close the polygon
                center_face_closed = np.vstack([center_face_array, center_face_array[0]])
                center_plot = self.ax.plot3D(
                    center_face_closed[:, 0], 
                    center_face_closed[:, 1], 
                    center_face_closed[:, 2],
                    color=color,
                    linewidth=self.config.fault_zone_center_linewidth,
                    alpha=self.config.fault_zone_center_alpha
                )
                self.fault_zone_plots[fault_zone_name].extend(center_plot)
                
            except Exception as e:
                warnings.warn(f"Failed to plot fault zone '{fault_zone_name}': {e}")
                continue
    
    def create_strata_surface(self, strata_name, grid_resolution=20):
        """Create a 3D surface for a specific stratum using kriging"""
        if self.strata_data is None or self.borehole_data is None:
            return None
        
        # Get data points for this stratum
        stratum_data = self.strata_data[self.strata_data['strata_name'] == strata_name]
        if len(stratum_data) == 0:
            return None
        
        # Prepare data for kriging
        x_data = []
        y_data = []
        z_data = []
        depth_data = []
        
        for idx, row in stratum_data.iterrows():
            borehole_id = str(row['borehole_id'])
            # Find borehole by borehole_id
            borehole_row = self.borehole_data[self.borehole_data['borehole_id'] == borehole_id]
            if len(borehole_row) == 0:
                continue
            
            x = borehole_row.iloc[0]['x']
            y = borehole_row.iloc[0]['y']
            # top_depth and bottom_depth are already elevation values
            # Use middle elevation of the stratum
            z_stratum = (row['top_depth'] + row['bottom_depth']) / 2
            
            x_data.append(x)
            y_data.append(y)
            z_data.append(z_stratum)
            depth_data.append(z_stratum)  # Use z_stratum instead of middle_depth
        
        if len(x_data) < 3:
            return None
        
        # Create interpolation grid
        x_min, x_max = self.borehole_data['x'].min(), self.borehole_data['x'].max()
        y_min, y_max = self.borehole_data['y'].min(), self.borehole_data['y'].max()
        z_min, z_max = np.array(z_data).min(), np.array(z_data).max()
        
        # Expand grid by 0.5m only
        x_min -= 0.5
        x_max += 0.5
        y_min -= 0.5
        y_max += 0.5
        
        x_grid = np.linspace(x_min, x_max, grid_resolution)
        y_grid = np.linspace(y_min, y_max, grid_resolution)
        X, Y = np.meshgrid(x_grid, y_grid)
        
        # Interpolate Z values using kriging
        # Convert to numpy arrays
        x_data = np.array(x_data)
        y_data = np.array(y_data)
        z_data = np.array(z_data)
        
        # Flatten grid for batch prediction
        x_pred = X.flatten()
        y_pred = Y.flatten()
        
        # Estimate Z coordinate for prediction points (use average Z)
        z_avg = np.mean(z_data)
        z_pred_coords = np.full_like(x_pred, z_avg)
        
        # Perform kriging interpolation for all points at once
        z_pred_values = kriging_interpolate(
            x_pred, y_pred, z_pred_coords,  # Prediction coordinates
            x_data, y_data, z_data,  # Data coordinates
            z_data,  # Values to interpolate (Z coordinates of stratum)
            model=self.config.kriging_variance_model,
            nlags=self.config.kriging_nlags,
            range_param=self.config.kriging_range
        )
        
        # Reshape back to grid
        Z = z_pred_values.reshape(X.shape)
        
        return X, Y, Z
    
    def plot_strata(self):
        """Plot strata surfaces"""
        if not self.config.strata_show or self.strata_data is None:
            return
        
        unique_strata = self.strata_data['strata_name'].unique()
        n_strata = len(unique_strata)
        
        for i, strata_name in enumerate(unique_strata):
            surface = self.create_strata_surface(strata_name)
            if surface is None:
                continue
            
            X, Y, Z = surface
            color = self.config.strata_colors[i % len(self.config.strata_colors)]
            
            # Initialize lists for this stratum
            self.strata_plots[strata_name] = []
            self.strata_labels_dict[strata_name] = []
            
            # Plot surface
            surface_plot = self.ax.plot_surface(X, Y, Z, alpha=self.config.strata_alpha,
                               color=color, shade=True, linewidth=0)
            self.strata_plots[strata_name].append(surface_plot)
            
            # Plot contour lines and labels
            if self.config.strata_show_contour:
                # Calculate contour levels
                z_min = np.nanmin(Z)
                z_max = np.nanmax(Z)
                if z_max > z_min:
                    contour_levels = np.linspace(z_min, z_max, self.config.strata_contour_levels)
                    
                    # Plot contour lines
                    contour = self.ax.contour(X, Y, Z, levels=contour_levels, 
                                             colors='black', alpha=0.3, linewidths=0.5)
                    self.strata_plots[strata_name].append(contour)
                    
                    # Add labels to contour
                    if self.config.strata_show_label:
                        # Find the middle contour level for label placement
                        mid_level = contour_levels[len(contour_levels) // 2]
                        
                        # Find a good position for the label (center of the surface)
                        x_center = np.nanmean(X)
                        y_center = np.nanmean(Y)
                        z_center = np.nanmean(Z)
                        
                        # Add label at the center of the surface
                        label_obj = self.ax.text(x_center, y_center, z_center, strata_name,
                                    fontsize=self.config.strata_label_fontsize,
                                    color='black',
                                    bbox=dict(boxstyle='round,pad=0.3', 
                                             facecolor='white', 
                                             alpha=0.8, 
                                             edgecolor=color, linewidth=1.5),
                                    ha='center', va='center')
                        self.strata_labels_dict[strata_name].append(label_obj)
    
    def plot_tunnel(self):
        """Plot tunnel sections"""
        if not self.config.tunnel_show or self.tunnel_data is None:
            return
        
        start_section = self.tunnel_data['start_section']
        end_section = self.tunnel_data['end_section']
        start_point = self.tunnel_data['start_point']
        end_point = self.tunnel_data['end_point']
        
        # Plot start section
        section_closed = np.vstack([start_section, start_section[0]])
        plot_obj = self.ax.plot3D(section_closed[:, 0], section_closed[:, 1], section_closed[:, 2],
                      color=self.config.tunnel_color, linewidth=self.config.tunnel_line_width,
                      alpha=self.config.tunnel_alpha)
        self.tunnel_plots.extend(plot_obj)
        
        # Plot end section
        section_closed = np.vstack([end_section, end_section[0]])
        plot_obj = self.ax.plot3D(section_closed[:, 0], section_closed[:, 1], section_closed[:, 2],
                      color=self.config.tunnel_color, linewidth=self.config.tunnel_line_width,
                      alpha=self.config.tunnel_alpha)
        self.tunnel_plots.extend(plot_obj)
        
        # Connect corresponding points between sections
        n_points = min(len(start_section), len(end_section))
        for i in range(0, n_points, max(1, n_points // self.config.tunnel_resolution)):
            plot_obj = self.ax.plot3D([start_section[i, 0], end_section[i, 0]],
                          [start_section[i, 1], end_section[i, 1]],
                          [start_section[i, 2], end_section[i, 2]],
                          color=self.config.tunnel_color, linewidth=self.config.tunnel_line_width * 0.5,
                          alpha=self.config.tunnel_alpha)
            self.tunnel_plots.extend(plot_obj)
    
    def visualize(self, interactive=True, save_path=None, engine='pyvista'):
        """Create the 3D visualization using either PyVista or Matplotlib"""
        if engine == 'pyvista' and not PYVISTA_AVAILABLE:
            print("Warning: PyVista or VTK not found. Falling back to Matplotlib engine.")
            engine = 'matplotlib'

        if engine == 'pyvista':
            self.renderer = PyVistaRenderer(title="3D Geological Map (PyVista)")
            
            # Plot all components and store actors for UI
            # 1. Plot individual strata
            strata_names = self.strata_data['strata_name'].unique() if self.strata_data is not None else []
            all_strata_actors = []
            strata_layer_info = {} # {name: actors}
            
            for i, name in enumerate(strata_names):
                surface = self.create_strata_surface(name)
                if surface:
                    x, y, z = surface
                    color = self.config.strata_colors[i % len(self.config.strata_colors)]
                    actors = self.renderer.add_strata_surface(x, y, z, name, color, show_contour=self.config.strata_show_contour)
                    strata_layer_info[name] = actors
                    all_strata_actors.extend(actors)

            # 2. Plot individual fault zones
            fault_zone_info = {} # {name: actors}
            if self.fault_zone_data is not None:
                zone_names = self.fault_zone_data['fault_zone_name'].unique()
                for name in zone_names:
                    zone_data = self.fault_zone_data[self.fault_zone_data['fault_zone_name'] == name]
                    all_zone_actors = []
                    for width in zone_data['width'].unique():
                        width_data = zone_data[zone_data['width'] == width]
                        upper_pts = width_data[width_data['side'] == 'upper'][['x', 'y', 'z']].values
                        lower_pts = width_data[width_data['side'] == 'lower'][['x', 'y', 'z']].values
                        if len(upper_pts) > 1 and len(lower_pts) > 1:
                            vertices, faces, _ = self.create_fault_zone_box(upper_pts, lower_pts, width)
                            color_idx = abs(hash(name)) % len(self.config.fault_zone_colors)
                            color = self.config.fault_zone_colors[color_idx]
                            actors = self.renderer.add_fault_zones(name, vertices, faces, color)
                            all_zone_actors.extend(actors)
                    fault_zone_info[name] = all_zone_actors

            # 3. Boreholes and Faults
            borehole_actors = self._render_pyvista_boreholes()
            fault_actors = self._render_pyvista_faults()
            tunnel_actors = self._render_pyvista_tunnel()
            
            if interactive:
                # Add Axes Toggle first
                self.renderer.add_axis_toggle(initial_state=True)

                # Add Individual Strata Checkboxes
                for name, actors in strata_layer_info.items():
                    self.renderer.add_layer_checkbox(f"지층-{name}", actors)
                
                # Add Group toggles
                if borehole_actors: self.renderer.add_layer_checkbox("시추공", "boreholes")
                if fault_actors: self.renderer.add_layer_checkbox("단층", "faults")
                
                # Add Individual Fault Zone Checkboxes
                for name, actors in fault_zone_info.items():
                    self.renderer.add_layer_checkbox(f"단층대-{name}", actors)
                
                if tunnel_actors: self.renderer.add_layer_checkbox("터널", "tunnel")
                
                # Add Borehole Label Toggle
                self.renderer.add_borehole_label_toggle(initial_state=BOREHOLE_SHOW_LABEL)
                
                # Add Global Contour Toggle
                self.renderer.add_layer_checkbox("지층 등고선", self.renderer.toggle_contours, initial_state=True)

                # Add Parameter Sliders
                def update_diameter(val):
                    self.config.borehole_diameter = val
                    self.config.fault_diameter = val
                    self._replot_pyvista_boreholes()
                    self._replot_pyvista_faults()
                
                self.renderer.add_diameter_slider(update_diameter, initial_value=self.config.borehole_diameter)
                
                # Colors
                color_map = {
                    '빨강': '#FF0000', '주황': '#FF8800', '노랑': '#FFFF00',
                    '초록': '#00FF00', '파랑': '#0000FF', '남색': '#000080', '보라': '#800080'
                }
                
                self.renderer.add_color_slider("Borehole", "boreholes", color_map)
                self.renderer.add_color_slider("Tunnel", "tunnel", color_map)
                
                # Fault Zone Color Sliders
                for name, actors in fault_zone_info.items():
                    self.renderer.add_color_slider(f"단층대-{name}", actors, color_map)
                
                # Axis Scales
                def _u_x(v): self.renderer.plotter.set_scale(xscale=v)
                def _u_y(v): self.renderer.plotter.set_scale(yscale=v)
                def _u_z(v): self.renderer.plotter.set_scale(zscale=v)
                
                self.renderer.add_axis_slider("x", _u_x, initial_value=1.0)
                self.renderer.add_axis_slider("y", _u_y, initial_value=1.0)
                self.renderer.add_axis_slider("z", _u_z, initial_value=1.0)
                
                # Add View Presets
                self.renderer.add_view_preset_controls()
            
            self.renderer.show(interactive=interactive, screenshot=save_path)
            return

        # Fallback to Matplotlib (Existing logic)
        self.fig = plt.figure(figsize=(14, 10))
        self.ax = self.fig.add_subplot(111, projection='3d')
        
        # Initialize plot object lists
        self.strata_plots = {}
        self.strata_labels_dict = {}
        self.borehole_plots = []
        self.borehole_labels = []
        self.fault_plots = []
        self.fault_zone_plots = {}
        self.tunnel_plots = []
        
        # Plot all components
        self.plot_strata()
        self.plot_boreholes()
        self.plot_faults()
        self.plot_fault_zones()
        self.plot_tunnel()
        
        # Set view
        self.ax.view_init(elev=self.config.view_elevation, azim=self.config.view_azimuth)
        
        # Set labels
        self.ax.set_xlabel('X (m)')
        self.ax.set_ylabel('Y (m)')
        self.ax.set_zlabel('Z (m)')
        self.ax.set_title('3D Geological Map')
        
        # Calculate center and range for zoom (data range + 0.5m)
        if self.borehole_data is not None:
            # Calculate data bounds
            x_min_data = self.borehole_data['x'].min()
            x_max_data = self.borehole_data['x'].max()
            y_min_data = self.borehole_data['y'].min()
            y_max_data = self.borehole_data['y'].max()
            z_min_data = self.borehole_data['z'].min()
            z_max_data = self.borehole_data['z'].max()
            
            # Calculate Z range including strata and faults
            z_min_plot = z_min_data
            z_max_plot = z_max_data
            
            # Check strata depths (top_depth and bottom_depth are already elevation values)
            if self.strata_data is not None:
                for idx, row in self.strata_data.iterrows():
                    # top_depth and bottom_depth are already elevation values
                    z_min_plot = min(z_min_plot, row['bottom_depth'])
                    z_max_plot = max(z_max_plot, row['top_depth'])
            
            # Check fault depths (top_depth and bottom_depth are already elevation values)
            if self.fault_data is not None:
                for idx, row in self.fault_data.iterrows():
                    # top_depth and bottom_depth are already elevation values
                    z_min_plot = min(z_min_plot, row['bottom_depth'])
                    z_max_plot = max(z_max_plot, row['top_depth'])
            
            # Add 0.5m margin
            margin = 0.5
            x_min_plot = x_min_data - margin
            x_max_plot = x_max_data + margin
            y_min_plot = y_min_data - margin
            y_max_plot = y_max_data + margin
            z_min_plot = z_min_plot - margin
            z_max_plot = z_max_plot + margin
            
            # Calculate center
            mid_x = (x_max_data + x_min_data) / 2
            mid_y = (y_max_data + y_min_data) / 2
            mid_z = (z_max_plot + z_min_plot) / 2
            
            # Calculate ranges
            x_range = x_max_plot - x_min_plot
            y_range = y_max_plot - y_min_plot
            z_range = z_max_plot - z_min_plot
            max_range = max(x_range, y_range, z_range)
            
            # Store for zoom functionality
            self.plot_center = np.array([mid_x, mid_y, mid_z])
            self.base_range = max_range
            self.base_ranges = np.array([x_range, y_range, z_range])  # Store individual ranges
            
            # Set axis limits with zoom level and scale factors
            self._update_axis_limits()
        else:
            self.plot_center = np.array([0, 0, 0])
            self.base_range = 100
            self.base_ranges = np.array([100, 100, 100])
        
        # Set 1:1:1 aspect ratio by default
        try:
            # Use set_box_aspect for equal scaling (matplotlib 3.3+)
            if hasattr(self.ax, 'set_box_aspect'):
                # Calculate aspect ratio based on data ranges
                if hasattr(self, 'base_ranges'):
                    aspect = self.base_ranges / np.max(self.base_ranges)
                    self.ax.set_box_aspect(aspect)
                else:
                    self.ax.set_box_aspect([1, 1, 1])
        except (AttributeError, TypeError):
            # Fallback for older matplotlib versions
            pass
        
        # Enable mouse interactions for zoom
        # matplotlib 3D plots support zoom by default with mouse wheel
        # For explicit control, try to set mouse button behavior
        try:
            # Newer matplotlib versions
            if hasattr(self.ax, 'mouse_init'):
                self.ax.mouse_init(rotate_btn=1, zoom_btn=3)  # Left: rotate, Right: zoom
        except (AttributeError, TypeError):
            # For older matplotlib versions or if method doesn't exist
            # Zoom should work by default with mouse wheel
            pass
        
        # Ensure zoom is enabled by setting proper interaction mode
        try:
            # Enable all mouse interactions
            self.ax.mouse_init()
        except (AttributeError, TypeError):
            pass
        
        # Add layer toggle buttons
        if interactive:
            # Create checkbuttons for layer control
            # Calculate height based on number of layers
            # Add 1 for "All Strata" button if there are any strata
            num_layers = len(self.strata_plots) + (1 if len(self.strata_plots) > 0 else 0) + \
                        (1 if len(self.borehole_plots) > 0 else 0) + \
                        (1 if len(self.fault_plots) > 0 else 0) + \
                        len(self.fault_zone_plots) + \
                        (1 if len(self.tunnel_plots) > 0 else 0)
            button_height = min(0.25, max(0.05, 0.02 * num_layers))
            ax_check = plt.axes([0.02, 0.02, 0.15, button_height])
            ax_check.set_facecolor('white')
            ax_check.axis('off')
            
            # Prepare labels and initial states
            layer_labels = []
            layer_states = []
            
            # Add "All Strata" button first, then individual strata buttons
            if len(self.strata_plots) > 0:
                layer_labels.append('지층 전체 (All Strata)')
                layer_states.append(self.config.strata_show)
                for strata_name in sorted(self.strata_plots.keys()):
                    layer_labels.append(f'지층: {strata_name}')
                    layer_states.append(self.config.strata_show)
            
            if len(self.borehole_plots) > 0:
                layer_labels.append('시추공 (Borehole)')
                layer_states.append(self.config.borehole_show)
            if len(self.fault_plots) > 0:
                layer_labels.append('단층 (Fault)')
                layer_states.append(self.config.fault_show)
            if len(self.fault_zone_plots) > 0:
                # Add individual fault zone buttons
                for fault_zone_name in sorted(self.fault_zone_plots.keys()):
                    layer_labels.append(f'단층대: {fault_zone_name}')
                    layer_states.append(self.config.fault_zone_show)
            if len(self.tunnel_plots) > 0:
                layer_labels.append('터널 (Tunnel)')
                layer_states.append(self.config.tunnel_show)
            
            if len(layer_labels) > 0:
                check = CheckButtons(ax_check, layer_labels, layer_states)
                
                # Flag to prevent recursive calls
                updating_buttons = False
                
                def toggle_layer(label):
                    """Toggle layer visibility"""
                    nonlocal updating_buttons
                    
                    # Prevent recursive calls
                    if updating_buttons:
                        return
                    
                    idx = layer_labels.index(label)
                    visible = check.get_status()[idx]
                    
                    if label == '지층 전체 (All Strata)':
                        # Toggle all strata at once
                        for strata_name in self.strata_plots.keys():
                            for plot in self.strata_plots[strata_name]:
                                try:
                                    if hasattr(plot, 'set_visible'):
                                        plot.set_visible(visible)
                                    elif hasattr(plot, 'set_alpha'):
                                        plot.set_alpha(self.config.strata_alpha if visible else 0)
                                    elif hasattr(plot, 'collections'):
                                        # For contour collections
                                        for coll in plot.collections:
                                            coll.set_visible(visible)
                                except:
                                    pass
                            # Toggle labels for this stratum
                            if strata_name in self.strata_labels_dict:
                                for label_obj in self.strata_labels_dict[strata_name]:
                                    try:
                                        if hasattr(label_obj, 'set_visible'):
                                            label_obj.set_visible(visible)
                                    except:
                                        pass
                        # Update individual strata button states (without triggering events)
                        updating_buttons = True
                        try:
                            for i, lbl in enumerate(layer_labels):
                                if lbl.startswith('지층: '):
                                    check.set_active(i, visible)
                        finally:
                            updating_buttons = False
                        self.config.strata_show = visible
                    elif label.startswith('지층: '):
                        # Individual stratum toggle
                        strata_name = label.replace('지층: ', '')
                        if strata_name in self.strata_plots:
                            for plot in self.strata_plots[strata_name]:
                                try:
                                    if hasattr(plot, 'set_visible'):
                                        plot.set_visible(visible)
                                    elif hasattr(plot, 'set_alpha'):
                                        plot.set_alpha(self.config.strata_alpha if visible else 0)
                                    elif hasattr(plot, 'collections'):
                                        # For contour collections
                                        for coll in plot.collections:
                                            coll.set_visible(visible)
                                except:
                                    pass
                            # Toggle labels for this stratum
                            if strata_name in self.strata_labels_dict:
                                for label_obj in self.strata_labels_dict[strata_name]:
                                    try:
                                        if hasattr(label_obj, 'set_visible'):
                                            label_obj.set_visible(visible)
                                    except:
                                        pass
                        # Check if all strata are on/off and update "All Strata" button
                        all_strata_idx = layer_labels.index('지층 전체 (All Strata)') if '지층 전체 (All Strata)' in layer_labels else -1
                        if all_strata_idx >= 0:
                            # Get status of all individual strata buttons
                            strata_indices = [i for i, lbl in enumerate(layer_labels) if lbl.startswith('지층: ')]
                            if len(strata_indices) > 0:
                                all_visible = all(check.get_status()[i] for i in strata_indices)
                                all_invisible = all(not check.get_status()[i] for i in strata_indices)
                                # Update "All Strata" button state (without triggering events)
                                updating_buttons = True
                                try:
                                    if all_visible:
                                        check.set_active(all_strata_idx, True)
                                    elif all_invisible:
                                        check.set_active(all_strata_idx, False)
                                finally:
                                    updating_buttons = False
                    elif label == '시추공 (Borehole)':
                        for plot in self.borehole_plots:
                            try:
                                if hasattr(plot, 'set_visible'):
                                    plot.set_visible(visible)
                                elif hasattr(plot, 'set_alpha'):
                                    plot.set_alpha(self.config.borehole_alpha if visible else 0)
                            except:
                                pass
                        self.config.borehole_show = visible
                    elif label == '단층 (Fault)':
                        for plot in self.fault_plots:
                            try:
                                if hasattr(plot, 'set_visible'):
                                    plot.set_visible(visible)
                                elif hasattr(plot, 'set_alpha'):
                                    plot.set_alpha(self.config.fault_alpha if visible else 0)
                            except:
                                pass
                        self.config.fault_show = visible
                    elif label.startswith('단층대: '):
                        # Individual fault zone toggle
                        fault_zone_name = label.replace('단층대: ', '')
                        if fault_zone_name in self.fault_zone_plots:
                            for plot in self.fault_zone_plots[fault_zone_name]:
                                try:
                                    # Check if plot is a list (from plot3D)
                                    if isinstance(plot, list) and len(plot) > 0:
                                        # For plot3D lines (center face)
                                        for line in plot:
                                            if hasattr(line, 'set_visible'):
                                                line.set_visible(visible)
                                            elif hasattr(line, 'set_alpha'):
                                                line.set_alpha(self.config.fault_zone_center_alpha if visible else 0)
                                    elif hasattr(plot, 'set_visible'):
                                        # For Poly3DCollection
                                        plot.set_visible(visible)
                                    elif hasattr(plot, 'set_alpha'):
                                        # For Poly3DCollection
                                        plot.set_alpha(self.config.fault_zone_alpha if visible else 0)
                                except Exception as e:
                                    # Silently ignore errors
                                    pass
                    elif label == '터널 (Tunnel)':
                        for plot in self.tunnel_plots:
                            try:
                                if hasattr(plot, 'set_visible'):
                                    plot.set_visible(visible)
                                elif hasattr(plot, 'set_alpha'):
                                    plot.set_alpha(self.config.tunnel_alpha if visible else 0)
                            except:
                                pass
                        self.config.tunnel_show = visible
                    
                    # Force redraw to avoid stale state after zoom/pan
                    try:
                        self.fig.canvas.draw()
                    except Exception:
                        self.fig.canvas.draw_idle()
                
                check.on_clicked(toggle_layer)
            
            # Add axis scale control text boxes
            if hasattr(self, 'base_ranges') and len(self.base_ranges) == 3:
                # Create text boxes for axis scale adjustment
                textbox_width = 0.08
                textbox_height = 0.04
                textbox_x = 0.88
                textbox_y_start = 0.85
                textbox_spacing = 0.05
                
                # X-axis scale text box
                ax_textbox_x = plt.axes([textbox_x, textbox_y_start, textbox_width, textbox_height])
                ax_textbox_x.set_facecolor('white')
                textbox_x_scale = TextBox(ax_textbox_x, 'X Scale: ', 
                                         initial=str(self.config.axis_scale_x))
                ax_textbox_x.text(0.5, -0.15, 'X', ha='center', va='top', transform=ax_textbox_x.transAxes, fontsize=10)
                
                # Y-axis scale text box
                ax_textbox_y = plt.axes([textbox_x, textbox_y_start - textbox_spacing, textbox_width, textbox_height])
                ax_textbox_y.set_facecolor('white')
                textbox_y_scale = TextBox(ax_textbox_y, 'Y Scale: ', 
                                         initial=str(self.config.axis_scale_y))
                ax_textbox_y.text(0.5, -0.15, 'Y', ha='center', va='top', transform=ax_textbox_y.transAxes, fontsize=10)
                
                # Z-axis scale text box
                ax_textbox_z = plt.axes([textbox_x, textbox_y_start - 2 * textbox_spacing, textbox_width, textbox_height])
                ax_textbox_z.set_facecolor('white')
                textbox_z_scale = TextBox(ax_textbox_z, 'Z Scale: ', 
                                         initial=str(self.config.axis_scale_z))
                ax_textbox_z.text(0.5, -0.15, 'Z', ha='center', va='top', transform=ax_textbox_z.transAxes, fontsize=10)
                
                def update_axis_scale_x(text):
                    """Update X-axis scale based on text input"""
                    try:
                        value = float(text)
                        if 0.1 <= value <= 5.0:
                            self.config.axis_scale_x = value
                            self._update_axis_limits()
                            self.fig.canvas.draw_idle()
                        else:
                            # Reset to current value if out of range
                            textbox_x_scale.set_val(str(self.config.axis_scale_x))
                    except ValueError:
                        # Reset to current value if invalid
                        textbox_x_scale.set_val(str(self.config.axis_scale_x))
                
                def update_axis_scale_y(text):
                    """Update Y-axis scale based on text input"""
                    try:
                        value = float(text)
                        if 0.1 <= value <= 5.0:
                            self.config.axis_scale_y = value
                            self._update_axis_limits()
                            self.fig.canvas.draw_idle()
                        else:
                            # Reset to current value if out of range
                            textbox_y_scale.set_val(str(self.config.axis_scale_y))
                    except ValueError:
                        # Reset to current value if invalid
                        textbox_y_scale.set_val(str(self.config.axis_scale_y))
                
                def update_axis_scale_z(text):
                    """Update Z-axis scale based on text input"""
                    try:
                        value = float(text)
                        if 0.1 <= value <= 5.0:
                            self.config.axis_scale_z = value
                            self._update_axis_limits()
                            self.fig.canvas.draw_idle()
                        else:
                            # Reset to current value if out of range
                            textbox_z_scale.set_val(str(self.config.axis_scale_z))
                    except ValueError:
                        # Reset to current value if invalid
                        textbox_z_scale.set_val(str(self.config.axis_scale_z))
                
                textbox_x_scale.on_submit(update_axis_scale_x)
                textbox_y_scale.on_submit(update_axis_scale_y)
                textbox_z_scale.on_submit(update_axis_scale_z)
                
                # Store text boxes for later access
                self.axis_textboxes = {
                    'x': textbox_x_scale,
                    'y': textbox_y_scale,
                    'z': textbox_z_scale
                }
            
            # Add borehole diameter control text box
            if len(self.borehole_plots) > 0:
                textbox_width = 0.08
                textbox_height = 0.04
                textbox_x = 0.88
                textbox_y_diameter = 0.65
                
                # Borehole diameter text box
                ax_textbox_diameter = plt.axes([textbox_x, textbox_y_diameter, textbox_width, textbox_height])
                ax_textbox_diameter.set_facecolor('white')
                textbox_diameter = TextBox(ax_textbox_diameter, 'Borehole Diameter: ', 
                                          initial=str(self.config.borehole_diameter))
                ax_textbox_diameter.text(0.5, -0.15, 'Diameter (m)', ha='center', va='top', 
                                       transform=ax_textbox_diameter.transAxes, fontsize=9)
                
                def update_borehole_diameter(text):
                    """Update borehole diameter and redraw boreholes and faults"""
                    try:
                        value = float(text)
                        if 0.01 <= value <= 10.0:
                            # Remove existing borehole plots
                            for plot in self.borehole_plots:
                                try:
                                    if hasattr(plot, 'remove'):
                                        plot.remove()
                                    elif hasattr(plot, 'set_visible'):
                                        plot.set_visible(False)
                                except:
                                    pass
                            
                            # Remove existing fault plots
                            for plot in self.fault_plots:
                                try:
                                    if hasattr(plot, 'remove'):
                                        plot.remove()
                                    elif hasattr(plot, 'set_visible'):
                                        plot.set_visible(False)
                                except:
                                    pass
                            
                            # Clear plots lists
                            self.borehole_plots = []
                            self.borehole_labels = []
                            self.fault_plots = []
                            
                            # Update diameters (both borehole and fault use the same diameter)
                            self.config.borehole_diameter = value
                            self.config.fault_diameter = value
                            
                            # Redraw boreholes and faults with new diameter
                            self.plot_boreholes()
                            self.plot_faults()
                            
                            # Update label checkbox if it exists
                            if hasattr(self, 'borehole_label_checkbox'):
                                self.borehole_label_checkbox.set_active(0, self.config.borehole_show_label)
                            
                            self.fig.canvas.draw_idle()
                        else:
                            # Reset to current value if out of range
                            textbox_diameter.set_val(str(self.config.borehole_diameter))
                    except ValueError:
                        # Reset to current value if invalid
                        textbox_diameter.set_val(str(self.config.borehole_diameter))
                
                textbox_diameter.on_submit(update_borehole_diameter)
                
                # Store text box for later access
                self.borehole_diameter_textbox = textbox_diameter
            
            # Add color selection dropdowns (RadioButtons) at top left
            # Define 7 colors: 빨강, 주황, 노랑, 초록, 파랑, 남색, 보라
            color_options = {
                '빨강': '#FF0000',
                '주황': '#FF8800',
                '노랑': '#FFFF00',
                '초록': '#00FF00',
                '파랑': '#0000FF',
                '남색': '#000080',
                '보라': '#800080'
            }
            
            # Find current color index for borehole
            borehole_current_color = self.config.borehole_color
            borehole_color_index = 0
            for i, (name, hex_color) in enumerate(color_options.items()):
                if hex_color.upper() == borehole_current_color.upper() or \
                   (borehole_current_color.lower() == 'gray' and i == 0):  # Default gray -> red
                    borehole_color_index = i
                    break
            
            # Find current color index for tunnel
            tunnel_current_color = self.config.tunnel_color
            tunnel_color_index = 0
            for i, (name, hex_color) in enumerate(color_options.items()):
                if hex_color.upper() == tunnel_current_color.upper():
                    tunnel_color_index = i
                    break
            
            # Borehole color dropdown (left top)
            if len(self.borehole_plots) > 0:
                radio_width = 0.12
                radio_height = 0.20  # Increased height for 7 options
                radio_x = 0.02
                radio_y = 0.78
                
                ax_radio_borehole = plt.axes([radio_x, radio_y, radio_width, radio_height])
                ax_radio_borehole.set_facecolor('white')
                ax_radio_borehole.set_title('시추공 색상', fontsize=10, pad=5)
                
                radio_borehole = RadioButtons(ax_radio_borehole, list(color_options.keys()), 
                                             active=borehole_color_index)
                
                def update_borehole_color(label):
                    """Update borehole color and redraw boreholes"""
                    color_hex = color_options[label]
                    # Remove existing borehole plots
                    for plot in self.borehole_plots:
                        try:
                            if hasattr(plot, 'remove'):
                                plot.remove()
                            elif hasattr(plot, 'set_visible'):
                                plot.set_visible(False)
                        except:
                            pass
                    
                    # Clear plots list
                    self.borehole_plots = []
                    self.borehole_labels = []
                    
                    # Update color
                    self.config.borehole_color = color_hex
                    
                    # Redraw boreholes with new color
                    self.plot_boreholes()
                    
                    # Update label checkbox if it exists
                    if hasattr(self, 'borehole_label_checkbox'):
                        self.borehole_label_checkbox.set_active(0, self.config.borehole_show_label)
                    
                    self.fig.canvas.draw_idle()
                
                radio_borehole.on_clicked(update_borehole_color)
                self.borehole_color_radio = radio_borehole
            
            # Tunnel color dropdown (left top, below borehole)
            if len(self.tunnel_plots) > 0:
                radio_width = 0.12
                radio_height = 0.20  # Increased height for 7 options
                radio_x = 0.02
                radio_y = 0.56
                
                ax_radio_tunnel = plt.axes([radio_x, radio_y, radio_width, radio_height])
                ax_radio_tunnel.set_facecolor('white')
                ax_radio_tunnel.set_title('터널 색상', fontsize=10, pad=5)
                
                radio_tunnel = RadioButtons(ax_radio_tunnel, list(color_options.keys()), 
                                           active=tunnel_color_index)
                
                def update_tunnel_color(label):
                    """Update tunnel color and redraw tunnel"""
                    color_hex = color_options[label]
                    # Remove existing tunnel plots
                    for plot in self.tunnel_plots:
                        try:
                            if hasattr(plot, 'remove'):
                                plot.remove()
                            elif hasattr(plot, 'set_visible'):
                                plot.set_visible(False)
                        except:
                            pass
                    
                    # Clear plots list
                    self.tunnel_plots = []
                    
                    # Update color
                    self.config.tunnel_color = color_hex
                    
                    # Redraw tunnel with new color
                    self.plot_tunnel()
                    
                    self.fig.canvas.draw_idle()
                
                radio_tunnel.on_clicked(update_tunnel_color)
                self.tunnel_color_radio = radio_tunnel
            
            # Add borehole label on/off checkbox at center bottom
            if len(self.borehole_labels) > 0:
                checkbox_width = 0.15
                checkbox_height = 0.05
                checkbox_x = 0.425  # Center: (1 - width) / 2 = (1 - 0.15) / 2 = 0.425
                checkbox_y = 0.02
                
                ax_checkbox_label = plt.axes([checkbox_x, checkbox_y, checkbox_width, checkbox_height])
                ax_checkbox_label.set_facecolor('white')
                ax_checkbox_label.axis('off')
                
                checkbox_label = CheckButtons(ax_checkbox_label, ['시추공 라벨 표시'], 
                                             [self.config.borehole_show_label])
                
                def toggle_borehole_label(label):
                    """Toggle borehole label visibility"""
                    visible = checkbox_label.get_status()[0]
                    
                    # Update config
                    self.config.borehole_show_label = visible
                    
                    # If labels already exist, just toggle visibility
                    if len(self.borehole_labels) > 0:
                        for label_obj in self.borehole_labels:
                            try:
                                if hasattr(label_obj, 'set_visible'):
                                    label_obj.set_visible(visible)
                            except Exception:
                                pass
                    else:
                        # Recreate labels if they were lost
                        if visible:
                            for idx_row, row in self.borehole_data.iterrows():
                                borehole_id = str(row['borehole_id'])
                                x = row['x']
                                y = row['y']
                                z = row['z']
                                
                                # Compute z_max using strata/faults data if available
                                z_max = z
                                if self.strata_data is not None:
                                    borehole_strata = self.strata_data[self.strata_data['borehole_id'] == borehole_id]
                                    if len(borehole_strata) > 0:
                                        z_max = max(z_max, borehole_strata['top_depth'].max())
                                if self.fault_data is not None:
                                    borehole_faults = self.fault_data[self.fault_data['borehole_id'] == borehole_id]
                                    if len(borehole_faults) > 0:
                                        z_max = max(z_max, borehole_faults['top_depth'].max())
                                
                                label_obj = self.ax.text(
                                    x, y, z_max, borehole_id,
                                    fontsize=self.config.borehole_label_fontsize,
                                    color=self.config.borehole_label_color,
                                    bbox=dict(boxstyle='round,pad=0.3',
                                              facecolor='white',
                                              alpha=self.config.borehole_label_bg_alpha,
                                              edgecolor='gray'),
                                    visible=visible
                                )
                                self.borehole_labels.append(label_obj)
                    
                    self.fig.canvas.draw_idle()
                
                checkbox_label.on_clicked(toggle_borehole_label)
                self.borehole_label_checkbox = checkbox_label
        
        # Add keyboard shortcuts for zoom
        if interactive:
            def on_key(event):
                """Handle keyboard events for zoom"""
                if event.key == '+' or event.key == '=':
                    # Zoom in
                    self.config.zoom_level *= 0.9
                    self._update_zoom()
                    self.fig.canvas.draw()
                elif event.key == '-' or event.key == '_':
                    # Zoom out
                    self.config.zoom_level *= 1.1
                    self._update_zoom()
                    self.fig.canvas.draw()
                elif event.key == '0':
                    # Reset zoom
                    self.config.zoom_level = 1.0
                    self._update_zoom()
                    self.fig.canvas.draw()
            
            self.fig.canvas.mpl_connect('key_press_event', on_key)
        
        if save_path:
            plt.savefig(save_path, dpi=OUTPUT_DPI, format=OUTPUT_FORMAT)
            print(f"Figure saved to {save_path}")
        
    def _render_pyvista_boreholes(self):
        """Render boreholes using PyVista"""
        if self.borehole_data is None:
            return []
        
        boreholes = []
        for idx, row in self.borehole_data.iterrows():
            borehole_id = str(row['borehole_id'])
            x, y, z = row['x'], row['y'], row['z']
            
            z_min, z_max = z, z
            if self.strata_data is not None:
                bh_strata = self.strata_data[self.strata_data['borehole_id'] == borehole_id]
                if len(bh_strata) > 0:
                    z_min = min(z_min, bh_strata['bottom_depth'].min())
                    z_max = max(z_max, bh_strata['top_depth'].max())
            
            boreholes.append({
                'id': borehole_id, 
                'x': x, 'y': y, 
                'top': z_max, 'bottom': z_min,
                'color': self.config.borehole_color
            })
        
        return self.renderer.add_boreholes(boreholes, diameter=self.config.borehole_diameter)

    def _render_pyvista_strata(self):
        """Render strata using PyVista"""
        if not self.config.strata_show or self.strata_data is None:
            return []
        
        all_actors = []
        unique_strata = self.strata_data['strata_name'].unique()
        for i, name in enumerate(unique_strata):
            surface = self.create_strata_surface(name)
            if surface:
                X, Y, Z = surface
                color = self.config.strata_colors[i % len(self.config.strata_colors)]
                actors = self.renderer.add_strata_surface(X[:, 0], Y[0, :], Z, name, color)
                all_actors.extend(actors)
        return all_actors

    def _render_pyvista_faults(self):
        """Render faults using PyVista"""
        if not self.config.fault_show or self.fault_data is None or self.borehole_data is None:
            return []
        
        faults = []
        for idx, row in self.fault_data.iterrows():
            borehole_id = str(row['borehole_id'])
            bh_row = self.borehole_data[self.borehole_data['borehole_id'] == borehole_id]
            if len(bh_row) == 0: continue
            
            faults.append({
                'id': borehole_id,
                'x': bh_row.iloc[0]['x'],
                'y': bh_row.iloc[0]['y'],
                'top': row['top_depth'],
                'bottom': row['bottom_depth']
            })
        return self.renderer.add_faults(faults, diameter=self.config.fault_diameter)

    def _render_pyvista_fault_zones(self):
        """Render fault zones using PyVista"""
        if not self.config.fault_zone_show or self.fault_zone_data is None:
            return []
        
        all_actors = []
        unique_names = self.fault_zone_data['fault_zone_name'].unique()
        colors = self.config.fault_zone_colors
        
        for i, name in enumerate(unique_names):
            group = self.fault_zone_data[self.fault_zone_data['fault_zone_name'] == name]
            upper_df = group[group['side'].isin(['upper', 'top'])].sort_values('point_index')
            lower_df = group[group['side'].isin(['lower', 'bottom'])].sort_values('point_index')
            
            if len(upper_df) < 2 or len(lower_df) < 2: continue
            
            n_pts = min(len(upper_df), len(lower_df))
            upper_points = upper_df[['x', 'y', 'z']].values[:n_pts]
            lower_points = lower_df[['x', 'y', 'z']].values[:n_pts]
            width = float(group['width'].iloc[0])
            
            try:
                vertices, faces, _ = self.create_fault_zone_box(upper_points, lower_points, width)
                actors = self.renderer.add_fault_zones(name, vertices, faces, colors[i % len(colors)])
                all_actors.extend(actors)
            except:
                continue
        return all_actors

    def _render_pyvista_tunnel(self):
        """Render tunnel using PyVista"""
        if not self.config.tunnel_show or self.tunnel_data is None:
            return []
        return self.renderer.add_tunnel(self.tunnel_data['start_section'], self.tunnel_data['end_section'], 
                                        color=self.config.tunnel_color, alpha=self.config.tunnel_alpha)

    def _replot_pyvista_boreholes(self):
        """Clear and replot boreholes with updated settings"""
        self.renderer.clear_group('boreholes')
        self._render_pyvista_boreholes()

    def _replot_pyvista_faults(self):
        """Clear and replot faults with updated settings"""
        self.renderer.clear_group('faults')
        self._render_pyvista_faults()

    def _replot_pyvista_tunnel(self):
        """Clear and replot tunnel with updated settings"""
        self.renderer.clear_group('tunnel')
        self._render_pyvista_tunnel()
    
    def _update_axis_limits(self):
        """Update axis limits based on zoom level and scale factors"""
        if hasattr(self, 'plot_center') and hasattr(self, 'base_ranges'):
            mid_x, mid_y, mid_z = self.plot_center
            x_range, y_range, z_range = self.base_ranges
            
            # Apply scale factors
            x_range_scaled = x_range * self.config.axis_scale_x
            y_range_scaled = y_range * self.config.axis_scale_y
            z_range_scaled = z_range * self.config.axis_scale_z
            
            # Apply zoom level
            self.ax.set_xlim(mid_x - x_range_scaled/2 * self.config.zoom_level, 
                           mid_x + x_range_scaled/2 * self.config.zoom_level)
            self.ax.set_ylim(mid_y - y_range_scaled/2 * self.config.zoom_level, 
                           mid_y + y_range_scaled/2 * self.config.zoom_level)
            self.ax.set_zlim(mid_z - z_range_scaled/2 * self.config.zoom_level, 
                           mid_z + z_range_scaled/2 * self.config.zoom_level)
            
            # Update box aspect ratio
            try:
                if hasattr(self.ax, 'set_box_aspect'):
                    aspect = np.array([x_range_scaled, y_range_scaled, z_range_scaled])
                    aspect = aspect / np.max(aspect)
                    self.ax.set_box_aspect(aspect)
            except (AttributeError, TypeError):
                pass
    
    def _update_zoom(self):
        """Update plot limits based on zoom level"""
        self._update_axis_limits()


def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description='3D Geological Map Visualization')
    parser.add_argument('--boreholes', type=str, default='sample_data/borehole_coordinates.csv',
                       help='Path to borehole coordinates CSV file')
    parser.add_argument('--strata', type=str, default='sample_data/strata_depths.csv',
                       help='Path to strata depths CSV file')
    parser.add_argument('--faults', type=str, default='sample_data/fault_depths.csv',
                       help='Path to fault depths CSV file')
    parser.add_argument('--tunnel-dxf', type=str, default='sample_data/tunnel_section.dxf',
                       help='Path to tunnel section DXF file')
    parser.add_argument('--tunnel-coordinates', type=str, default='sample_data/tunnel_coordinates.csv',
                       help='Path to tunnel coordinates CSV file')
    parser.add_argument('--tunnel-start', type=float, nargs=3, metavar=('X', 'Y', 'Z'),
                       help='Tunnel start point coordinates (x y z)')
    parser.add_argument('--tunnel-end', type=float, nargs=3, metavar=('X', 'Y', 'Z'),
                       help='Tunnel end point coordinates (x y z)')
    parser.add_argument('--output', type=str, default=None,
                       help='Output file path for saving figure')
    parser.add_argument('--no-interactive', action='store_true',
                       help='Do not show interactive plot')
    
    args = parser.parse_args()
    
    # Create visualizer
    viz = Geological3DVisualizer()
    
    # Load data
    print("Loading borehole coordinates...")
    viz.load_borehole_coordinates(args.boreholes)
    
    print("Loading strata depths...")
    viz.load_strata_depths(args.strata)
    
    print("Loading fault depths...")
    viz.load_fault_depths(args.faults)
    
    # Load tunnel data
    if args.tunnel_dxf:
        import os
        tunnel_start = None
        tunnel_end = None
        
        # Try to load from CSV file first
        if os.path.exists(args.tunnel_coordinates):
            try:
                print("Loading tunnel coordinates from CSV...")
                tunnel_start, tunnel_end = viz.load_tunnel_coordinates(args.tunnel_coordinates)
                print(f"Tunnel coordinates loaded: start={tunnel_start}, end={tunnel_end}")
            except Exception as e:
                print(f"Warning: Failed to load tunnel coordinates from CSV: {e}")
        
        # If CSV failed or not provided, try command line arguments
        if tunnel_start is None or tunnel_end is None:
            if args.tunnel_start and args.tunnel_end:
                tunnel_start = args.tunnel_start
                tunnel_end = args.tunnel_end
            else:
                print("Warning: Tunnel coordinates not provided. Skipping tunnel visualization.")
                tunnel_start = None
                tunnel_end = None
        
        if tunnel_start and tunnel_end:
            print("Loading tunnel data...")
            viz.load_tunnel_data(args.tunnel_dxf, tunnel_start, tunnel_end)
    
    # Visualize
    print("Creating visualization...")
    viz.visualize(interactive=not args.no_interactive, save_path=args.output)
    
    print("Done!")


if __name__ == '__main__':
    main()
