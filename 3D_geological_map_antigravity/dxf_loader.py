"""
DXF file loader and tunnel section processor
"""
import numpy as np
import ezdxf
from ezdxf.math import Vec3
from scipy.interpolate import splprep, splev
import warnings


def load_dxf_section(dxf_path, sampling_points=100, spline_precision=0.01, bulge_tolerance=0.001):
    """
    Load DXF file and extract tunnel section points
    
    Parameters:
    -----------
    dxf_path : str
        Path to DXF file
    sampling_points : int
        Number of sampling points for curves
    spline_precision : float
        Precision for spline interpolation
    bulge_tolerance : float
        Tolerance for bulge (arc) approximation
        
    Returns:
    --------
    points : numpy.ndarray
        Array of (x, y) points representing the tunnel section
    reference_point : numpy.ndarray or None
        First POINT entity coordinates [x, y] if found, None otherwise
    """
    try:
        doc = ezdxf.readfile(dxf_path)
    except Exception as e:
        raise ValueError(f"Failed to read DXF file: {e}")
    
    msp = doc.modelspace()
    all_points = []
    reference_point = None  # First POINT entity coordinates
    
    # First pass: Extract POINT entities for reference
    for entity in msp:
        if entity.dxftype() == 'POINT':
            point = entity.dxf.location
            if reference_point is None:
                reference_point = np.array([point.x, point.y])
            break  # Use first POINT as reference
    
    # Second pass: Process all entities in the DXF file
    for entity in msp:
        entity_type = entity.dxftype()
        
        try:
            if entity_type == 'LINE':
                start = entity.dxf.start
                end = entity.dxf.end
                all_points.append([start.x, start.y])
                all_points.append([end.x, end.y])
                
            elif entity_type == 'ARC':
                center = entity.dxf.center
                radius = entity.dxf.radius
                start_angle = np.radians(entity.dxf.start_angle)
                end_angle = np.radians(entity.dxf.end_angle)
                
                # Generate points along the arc
                if end_angle < start_angle:
                    end_angle += 2 * np.pi
                angles = np.linspace(start_angle, end_angle, sampling_points)
                for angle in angles:
                    x = center.x + radius * np.cos(angle)
                    y = center.y + radius * np.sin(angle)
                    all_points.append([x, y])
                    
            elif entity_type == 'CIRCLE':
                center = entity.dxf.center
                radius = entity.dxf.radius
                angles = np.linspace(0, 2 * np.pi, sampling_points)
                for angle in angles:
                    x = center.x + radius * np.cos(angle)
                    y = center.y + radius * np.sin(angle)
                    all_points.append([x, y])
                    
            elif entity_type == 'POLYLINE' or entity_type == 'LWPOLYLINE':
                # Handle both POLYLINE and LWPOLYLINE
                points_list = []
                bulge_list = []
                
                try:
                    if entity_type == 'POLYLINE':
                        # For POLYLINE - iterate through vertices
                        for vertex in entity.vertices:
                            if hasattr(vertex, 'dxf') and hasattr(vertex.dxf, 'location'):
                                points_list.append([vertex.dxf.location.x, vertex.dxf.location.y])
                                if hasattr(vertex.dxf, 'bulge'):
                                    bulge_list.append(vertex.dxf.bulge)
                                else:
                                    bulge_list.append(0.0)
                            elif isinstance(vertex, (tuple, list)) and len(vertex) >= 2:
                                points_list.append([vertex[0], vertex[1]])
                                bulge_list.append(0.0)
                    else:
                        # For LWPOLYLINE - use get_points() or vertices() method
                        try:
                            # Method 1: Try get_points() if available
                            if hasattr(entity, 'get_points'):
                                points_with_bulge = entity.get_points('xyb')
                                for point in points_with_bulge:
                                    if len(point) >= 2:
                                        points_list.append([point[0], point[1]])
                                        bulge_list.append(point[2] if len(point) > 2 else 0.0)
                            # Method 2: Try vertices() method
                            elif hasattr(entity, 'vertices'):
                                for vertex in entity.vertices:
                                    if isinstance(vertex, (tuple, list)) and len(vertex) >= 2:
                                        points_list.append([vertex[0], vertex[1]])
                                        bulge_list.append(vertex[2] if len(vertex) > 2 else 0.0)
                            # Method 3: Direct access to points
                            elif hasattr(entity, 'dxf') and hasattr(entity.dxf, 'points'):
                                for point in entity.dxf.points:
                                    if isinstance(point, (tuple, list)) and len(point) >= 2:
                                        points_list.append([point[0], point[1]])
                                        bulge_list.append(point[2] if len(point) > 2 else 0.0)
                            else:
                                # Fallback: try to get coordinates directly
                                if hasattr(entity, 'with_points'):
                                    # with_points() returns a generator, not iterable directly
                                    try:
                                        points_iter = entity.with_points()
                                        if hasattr(points_iter, '__iter__'):
                                            for point in points_iter:
                                                if isinstance(point, (tuple, list)) and len(point) >= 2:
                                                    points_list.append([point[0], point[1]])
                                                    bulge_list.append(point[2] if len(point) > 2 else 0.0)
                                    except (TypeError, AttributeError):
                                        pass
                        except Exception as e:
                            warnings.warn(f"Failed to process {entity_type} points: {e}")
                            continue
                except Exception as e:
                    warnings.warn(f"Failed to process {entity_type}: {e}")
                    continue
                
                # Process bulge if present
                if len(points_list) > 1:
                    # Use bulge_list if available, otherwise check entity
                    if len(bulge_list) == len(points_list):
                        # Process arcs using bulge values
                        processed_points = []
                        for i in range(len(points_list)):
                            if i < len(points_list) - 1:
                                p1 = np.array(points_list[i])
                                p2 = np.array(points_list[i + 1])
                                bulge = bulge_list[i] if i < len(bulge_list) else 0.0
                            else:
                                # Last point
                                processed_points.append(points_list[i])
                                break
                            
                            try:
                                if abs(bulge) > bulge_tolerance:
                                    # Convert bulge to arc using ezdxf math if available
                                    try:
                                        from ezdxf.math import bulge_to_arc
                                        start_point = p1
                                        end_point = p2
                                        center, start_angle, end_angle, radius = bulge_to_arc(start_point, end_point, bulge)
                                        
                                        # Generate arc points
                                        if end_angle < start_angle:
                                            end_angle += 2 * np.pi
                                        n_arc_points = max(10, int(sampling_points / len(points_list)))
                                        angles = np.linspace(start_angle, end_angle, n_arc_points)
                                        for angle in angles:
                                            x = center.x + radius * np.cos(angle)
                                            y = center.y + radius * np.sin(angle)
                                            processed_points.append([x, y])
                                    except (ImportError, AttributeError):
                                        # Fallback: manual bulge calculation
                                        mid = (p1 + p2) / 2
                                        dist = np.linalg.norm(p2 - p1)
                                        sagitta = bulge * dist / 2
                                        perp = np.array([-(p2[1] - p1[1]), p2[0] - p1[0]])
                                        if np.linalg.norm(perp) > 1e-10:
                                            perp = perp / np.linalg.norm(perp)
                                        center = mid + sagitta * perp
                                        radius = abs(dist / (2 * bulge)) if abs(bulge) > 1e-10 else dist / 2
                                        
                                        # Generate arc points
                                        angle1 = np.arctan2(p1[1] - center[1], p1[0] - center[0])
                                        angle2 = np.arctan2(p2[1] - center[1], p2[0] - center[0])
                                        if angle2 < angle1:
                                            angle2 += 2 * np.pi
                                        n_arc_points = max(10, int(sampling_points / len(points_list)))
                                        angles = np.linspace(angle1, angle2, n_arc_points)
                                        for angle in angles:
                                            x = center[0] + radius * np.cos(angle)
                                            y = center[1] + radius * np.sin(angle)
                                            processed_points.append([x, y])
                                else:
                                    if i == 0:
                                        processed_points.append(p1.tolist())
                                    # Don't add p2 here, it will be added in next iteration
                            except Exception as e:
                                warnings.warn(f"Failed to process bulge at point {i}: {e}")
                                if i == 0:
                                    processed_points.append(p1.tolist())
                        
                        # Add last point if not closed
                        if len(processed_points) > 0 and not np.allclose(processed_points[0], processed_points[-1]):
                            processed_points.append(points_list[-1])
                        
                        if processed_points:
                            points_list = processed_points
                    
                    all_points.extend(points_list)
                    
            elif entity_type == 'SPLINE':
                # Handle SPLINE entities
                try:
                    if hasattr(entity, 'control_points'):
                        control_points = entity.control_points
                        points_array = np.array([[p.x, p.y] for p in control_points])
                    elif hasattr(entity, 'fit_points'):
                        control_points = entity.fit_points
                        points_array = np.array([[p.x, p.y] for p in control_points])
                    else:
                        continue
                    
                    if len(points_array) >= 2:
                        # Use spline interpolation
                        tck, u = splprep([points_array[:, 0], points_array[:, 1]], 
                                       s=spline_precision, k=min(3, len(points_array)-1))
                        u_new = np.linspace(0, 1, sampling_points)
                        spline_points = splev(u_new, tck)
                        for x, y in zip(spline_points[0], spline_points[1]):
                            all_points.append([x, y])
                except Exception as e:
                    warnings.warn(f"Failed to process SPLINE: {e}")
                    continue
                    
            elif entity_type == 'POINT':
                # POINT entities are used as reference, not added to section points
                # (already extracted in first pass)
                pass
                
        except Exception as e:
            warnings.warn(f"Failed to process entity {entity_type}: {e}")
            continue
    
    if not all_points:
        raise ValueError("No points found in DXF file")
    
    # Convert to numpy array and remove duplicates
    points = np.array(all_points)
    
    # Remove duplicate points
    if len(points) > 0:
        # Use a simple distance-based deduplication
        unique_points = [points[0]]
        for point in points[1:]:
            if np.min([np.linalg.norm(point - up) for up in unique_points]) > 1e-6:
                unique_points.append(point)
        points = np.array(unique_points)
    
    return points, reference_point


def transform_tunnel_section(section_points, start_point, end_point, reference_point=None, flip_y=True):
    """
    Transform tunnel section to align with start and end points
    
    Parameters:
    -----------
    section_points : numpy.ndarray
        (N, 2) array of section points in local coordinates
    start_point : numpy.ndarray
        (3,) array of start point coordinates [x, y, z]
    end_point : numpy.ndarray
        (3,) array of end point coordinates [x, y, z]
    reference_point : numpy.ndarray or None
        (2,) array of reference point from DXF POINT entity [x, y]. 
        If provided, section points are offset relative to this point.
    flip_y : bool
        If True, flip Y coordinate to correct inverted DXF sections
        
    Returns:
    --------
    transformed_sections : list
        List of (N, 3) arrays for start and end sections
    """
    # Calculate tunnel direction vector
    tunnel_dir = end_point - start_point
    tunnel_length = np.linalg.norm(tunnel_dir)
    
    if tunnel_length < 1e-6:
        raise ValueError("Start and end points are too close")
    
    tunnel_dir = tunnel_dir / tunnel_length
    
    # Find perpendicular vectors to tunnel direction
    # Use cross product with a reference vector
    ref_vec = np.array([0, 0, 1]) if abs(tunnel_dir[2]) < 0.9 else np.array([1, 0, 0])
    perp1 = np.cross(tunnel_dir, ref_vec)
    perp1 = perp1 / np.linalg.norm(perp1)
    perp2 = np.cross(tunnel_dir, perp1)
    perp2 = perp2 / np.linalg.norm(perp2)
    
    # Offset section points relative to reference point (DXF POINT entity)
    if reference_point is not None:
        # Use DXF POINT as reference (origin)
        offset_section = section_points - reference_point
    else:
        # Center the section points (original behavior)
        section_center = np.mean(section_points, axis=0)
        offset_section = section_points - section_center
    
    # Flip Y coordinate if DXF is inverted (reverse the section orientation)
    # This corrects for DXF files that are flipped
    if flip_y:
        offset_section = np.column_stack([offset_section[:, 0], -offset_section[:, 1]])
    
    # Transform section points to 3D
    start_section = []
    end_section = []
    
    for point_2d in offset_section:
        # Map 2D section point to 3D using perpendicular vectors
        point_3d = start_point + point_2d[0] * perp1 + point_2d[1] * perp2
        start_section.append(point_3d)
        
        point_3d = end_point + point_2d[0] * perp1 + point_2d[1] * perp2
        end_section.append(point_3d)
    
    return [np.array(start_section), np.array(end_section)]
