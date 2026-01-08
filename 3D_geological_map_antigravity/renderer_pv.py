try:
    import pyvista as pv
    PYVISTA_AVAILABLE = True
except ImportError:
    PYVISTA_AVAILABLE = False
import numpy as np
from config import *
import tkinter as tk
from tkinter import simpledialog, colorchooser

# Initialize hidden Tkinter root for popups
try:
    root = tk.Tk()
    root.withdraw()
    root.wm_attributes("-topmost", 1)
except:
    pass

class ColorAlphaDialog(simpledialog.Dialog):
    def __init__(self, parent, title=None, initial_color="#FF0000", initial_alpha=1.0):
        self.color_hex = initial_color
        self.alpha = initial_alpha
        super().__init__(parent, title)

    def body(self, master):
        tk.Button(master, text="색상 선택", command=self._choose_color).pack(pady=5)
        self.color_preview = tk.Label(master, text="      ", bg=self.color_hex, width=20)
        self.color_preview.pack(pady=5)
        
        tk.Label(master, text="투명도 (0.0~1.0)").pack()
        self.alpha_scale = tk.Scale(master, from_=0.0, to=1.0, resolution=0.05, orient=tk.HORIZONTAL, length=200)
        self.alpha_scale.set(self.alpha)
        self.alpha_scale.pack(pady=5)
        return self.alpha_scale

    def _choose_color(self):
        color = colorchooser.askcolor(initialcolor=self.color_hex, title="색상 선택")
        if color[1]:
            self.color_hex = color[1]
            self.color_preview.config(bg=self.color_hex)

    def apply(self):
        self.result = (self.color_hex, self.alpha_scale.get())

class PyVistaRenderer:
    def __init__(self, title="3D Geological Map (PyVista)"):
        self.plotter = pv.Plotter(title=title)
        self.plotter.set_background("white")
        self.layers = {}
        self.actors_by_group = {} # {group_name: [actors]}
        self.axes_actor = None
        self.grid_actor = None
        self.right_controls = {} # {label: {widget, actor, callback, value, slot}}
        
        # Monitor resize to keep right controls at the edge
        self.plotter.render_window.AddObserver('ModifiedEvent', self._on_window_modified)

    def clear_group(self, group_name):
        """Remove all actors in a specific group"""
        if group_name in self.actors_by_group:
            for actor in self.actors_by_group[group_name]:
                self.plotter.remove_actor(actor)
            self.actors_by_group[group_name] = []

    def add_boreholes(self, borehole_data, diameter=BOREHOLE_DIAMETER, outline_only=False):
        """
        borehole_data: list of dicts {id, x, y, top, bottom, color}
        """
        actors = []
        for bh in borehole_data:
            center = [bh['x'], bh['y'], (bh['top'] + bh['bottom']) / 2.0]
            height = abs(bh['top'] - bh['bottom'])
            cylinder = pv.Cylinder(center=center, 
                                   direction=(0, 0, 1), 
                                   radius=diameter/2.0, 
                                   height=height, 
                                   resolution=BOREHOLE_RESOLUTION)
            
            # Switch to transparent surface for premium look
            actor = self.plotter.add_mesh(cylinder, color=bh.get('color', BOREHOLE_COLOR), 
                                         opacity=0.4, name=f"borehole_{bh['id']}",
                                         smooth_shading=True,
                                         label="Boreholes")
            actors.append(actor)
            
            # Borehole top markers (Sphere) removed by user request
            
            if BOREHOLE_SHOW_LABEL:
                top_pt = [bh['x'], bh['y'], bh['top']]
                # ABSOLUTE safety: wrap in list to ensure 2D (1, 3) array shape for PyVista
                label = self.plotter.add_point_labels([top_pt], [str(bh['id'])], 
                                                      font_size=BOREHOLE_LABEL_FONTSIZE, 
                                                      text_color=BOREHOLE_LABEL_COLOR,
                                                      name=f"label_{bh['id']}",
                                                      font_file=r"C:\Windows\Fonts\malgun.ttf",
                                                      show_points=False)
                actors.append(label)
        self.actors_by_group['boreholes'] = actors
        return actors

    def toggle_contours(self, state):
        """Toggle visibility of all contour lines and labels"""
        for name, actors in self.actors_by_group.items():
            if 'contour' in name:
                for a in actors:
                    a.SetVisibility(state)
        # Also handle any labels explicitly if needed
        for layer_name in self.layers:
            if 'contour' in layer_name:
                targets = self.layers[layer_name]
                if isinstance(targets, list):
                    for a in targets:
                        a.SetVisibility(state)

    def toggle_borehole_labels(self, state):
        """Toggle visibility of borehole labels specifically"""
        if 'boreholes' in self.actors_by_group:
            for a in self.actors_by_group['boreholes']:
                # PyVista label actors have a name starting with 'label_'
                if hasattr(a, 'name') and a.name and a.name.startswith('label_'):
                    a.SetVisibility(state)
        self.plotter.render()

    def add_faults(self, fault_data, diameter=FAULT_DIAMETER):
        """
        fault_data: list of dicts {id, x, y, top, bottom, color}
        """
        actors = []
        for f in fault_data:
            center = [f['x'], f['y'], (f['top'] + f['bottom']) / 2.0]
            height = abs(f['top'] - f['bottom'])
            cylinder = pv.Cylinder(center=center, 
                                   direction=(0, 0, 1), 
                                   radius=diameter/2.0, 
                                   height=height, 
                                   resolution=BOREHOLE_RESOLUTION)
            actor = self.plotter.add_mesh(cylinder, color=f.get('color', FAULT_COLOR), 
                                         opacity=FAULT_ALPHA, label="Faults")
            actors.append(actor)
        self.actors_by_group['faults'] = actors
        return actors

    def add_fault_zones(self, zone_name, vertices, faces, color, alpha=FAULT_ZONE_ALPHA):
        """
        vertices: (N, 3) array
        faces: list of vertex indices for each face
        """
        vtk_faces = []
        for face in faces:
            vtk_faces.append(len(face))
            vtk_faces.extend(face)
        
        mesh = pv.PolyData(vertices, vtk_faces)
        actor = self.plotter.add_mesh(mesh, color=color, opacity=alpha, name=zone_name, label="Fault Zones")
        return [actor]

    def add_strata_surface(self, X, Y, Z, name, color, alpha=STRATA_ALPHA, show_contour=True):
        """
        X, Y, Z: 2D arrays for grid
        """
        try:
            # Absolute safety: convert to standard numpy double arrays
            nx = np.asarray(X, dtype=np.float64)
            ny = np.asarray(Y, dtype=np.float64)
            nz = np.asarray(Z, dtype=np.float64)
            grid = pv.StructuredGrid(nx, ny, nz)
            actors = []
            
            # Base surface
            mesh = self.plotter.add_mesh(grid, color=color, opacity=alpha, name=name, 
                                         smooth_shading=True, label="Strata")
            actors.append(mesh)
            
            # Initialize contours list in actors_by_group if not exists
            if 'contours' not in self.actors_by_group:
                self.actors_by_group['contours'] = []

            # Add contours
            if show_contour:
                grid.point_data['elevation'] = nz.flatten(order='F')
                contours = grid.contour(scalars='elevation')
                if contours.n_points > 0:
                    contour_name = f"{name}_contour"
                    contour_actor = self.plotter.add_mesh(contours, color="black", line_width=1, 
                                                         name=contour_name)
                    actors.append(contour_actor)
                    self.actors_by_group['contours'].append(contour_actor)
                    
                    # Add Z-labels using absolute primary indexing
                    try:
                        vx_np = np.asarray(X)
                        vy_np = np.asarray(Y)
                        vz_np = np.asarray(Z)
                        r, c = vx_np.shape
                        if r > 0 and c > 0:
                            i_list = [0, int(r//2), int(r-1)]
                            j_list = [0, int(c-1)]
                            label_pts = []
                            labels = []
                            for i in i_list:
                                for j in j_list:
                                    pz = float(vz_np[i, j])
                                    label_pts.append([float(vx_np[i, j]), float(vy_np[i, j]), pz])
                                    labels.append(f"{pz:.1f}")
                            if label_pts:
                                l_actor = self.plotter.add_point_labels(np.array(label_pts), labels, 
                                                                       font_size=6, text_color="black",
                                                                       font_file=r"C:\Windows\Fonts\malgun.ttf",
                                                                       name=f"{name}_contour_labels",
                                                                       show_points=False)
                                actors.append(l_actor)
                                self.actors_by_group['contours'].append(l_actor)
                    except:
                        pass
            
            return actors
        except Exception:
            # Silent fallback
            return []

    def add_tunnel(self, start_section, end_section, color=TUNNEL_COLOR, alpha=TUNNEL_ALPHA, outline_only=False):
        """
        start_section, end_section: (N, 3) arrays
        """
        # Ensure points are numpy arrays
        start_points = np.asarray(start_section)
        end_points = np.asarray(end_section)
        
        vertices = []
        faces = []
        n_pts = len(start_points)
        
        for i in range(n_pts):
            vertices.append(start_points[i])
            vertices.append(end_points[i])
            
            # Create faces
            next_i = (i + 1) % n_pts
            faces.append([4, 2*i, 2*next_i, 2*next_i+1, 2*i+1])
            
        mesh = pv.PolyData(np.array(vertices), np.array(faces).flatten())
        
        # Transparent surface for tunnels
        actor = self.plotter.add_mesh(mesh, color=color, opacity=0.5, label="Tunnel", 
                                     name="tunnel_mesh", smooth_shading=True)
        self.actors_by_group['tunnel'] = [actor]
        return [actor]

    def _add_right_popup_control(self, label, callback, initial_value, param_type='float'):
        """Internal helper to add a responsive checkbox-triggered popup control on the right"""
        slot = len(self.right_controls)
        # We will position these in _on_window_modified or initial placement
        width, height = self.plotter.window_size
        
        # Position calculation
        size = 15
        x_pos = width - 150 # Absolute pixels from left
        y_pos = 10 + slot * (size + 5)
        
        def _trigger(state):
            # We don't care about state
            if param_type == 'trigger':
                callback(None)
                self.plotter.render()
                return

            new_val = None
            try:
                if param_type == 'float':
                    new_val = simpledialog.askfloat("입력", f"{label} 입력:", initialvalue=float(initial_value), minvalue=0.01)
                elif param_type == 'color':
                    init_col = str(initial_value) if str(initial_value).startswith('#') else '#FF0000'
                    d = ColorAlphaDialog(root, title=f"{label} 설정", initial_color=init_col)
                    new_val = getattr(d, 'result', None)
                else:
                    new_val = simpledialog.askstring("입력", f"{label} 입력:", initialvalue=str(initial_value))
            except:
                pass
            
            if new_val is not None:
                callback(new_val)
            
            # Reset checkbox to off (visual only)
            # widget.SetState(0) - This is tricky inside the callback
            # But usually for a trigger, we just show white/gray
            self.plotter.render()

        widget = self.plotter.add_checkbox_button_widget(
            _trigger,
            value=False,
            position=(x_pos, y_pos),
            size=size,
            border_size=1,
            color_on='white',
            color_off='white',
            background_color='white'
        )
        
        font_path = r"C:\Windows\Fonts\malgun.ttf"
        actor = self.plotter.add_text(
            label,
            position=(x_pos + 20, y_pos + 2),
            font_size=6,
            color='black',
            font_file=font_path
        )
        
        self.right_controls[label] = {
            'widget': widget,
            'actor': actor,
            'callback': callback,
            'value': initial_value,
            'slot': slot
        }

    def _on_window_modified(self, obj, event):
        """Handle window resize to reposition right-side controls"""
        width, height = self.plotter.window_size
        size = 15
        for label, ctrl in self.right_controls.items():
            x_pos = width - 150
            y_pos = 10 + ctrl['slot'] * (size + 5)
            # Update widget position
            if hasattr(ctrl['widget'], 'GetRepresentation'):
                bounds = [x_pos, x_pos + size, y_pos, y_pos + size, 0, 0]
                ctrl['widget'].GetRepresentation().PlaceWidget(bounds)
            # Update text position
            ctrl['actor'].SetPosition(x_pos + 20, y_pos + 2)

    def add_layer_checkbox(self, name, target, initial_state=True, position_offset=0):
        """Add a checkbox to toggle visibility of actors or a group name"""
        def toggle_visibility(state):
            if callable(target):
                target(state)
            elif isinstance(target, str):
                if target in self.actors_by_group:
                    for a in self.actors_by_group[target]:
                        a.SetVisibility(state)
            elif isinstance(target, list):
                for a in target:
                    a.SetVisibility(state)
            else:
                target.SetVisibility(state)

        slot = len(self.layers) + position_offset
        # Two-column layout
        column = slot // 20
        row = slot % 20
        
        x_pos = 5 + column * 95 
        size = 15 # Increased for better clickability
        self.plotter.add_checkbox_button_widget(
            toggle_visibility,
            value=initial_state,
            position=(x_pos, 5 + row * (size + 2)),
            size=size,
            border_size=1,
            color_on='green',
            color_off='red',
            background_color='white'
        )
        # Use Malgun Gothic for Korean text
        font_path = r"C:\Windows\Fonts\malgun.ttf"
        self.plotter.add_text(name, position=(x_pos + 20, 7 + row * (size + 2)), 
                              font_size=6, color='black', font_file=font_path)
        self.layers[name] = target

    def add_axis_toggle(self, initial_state=True):
        """Add a checkbox to toggle axes and grid"""
        # Initialize axes if not already done
        self.axes_actor = self.plotter.add_axes()
        self.grid_actor = self.plotter.show_grid(font_size=8)
        
        def toggle_axes(state):
            if state:
                self.plotter.show_axes()
                if not hasattr(self, '_grid_hidden') or self._grid_hidden:
                    self.grid_actor = self.plotter.show_grid(font_size=8)
                    self._grid_hidden = False
            else:
                self.plotter.hide_axes()
                self.plotter.remove_bounds_axes()
                self._grid_hidden = True

        slot = len(self.layers)
        column = slot // 20
        row = slot % 20
        x_pos = 5 + column * 95
        size = 15
        self.plotter.add_checkbox_button_widget(
            toggle_axes,
            value=initial_state,
            position=(x_pos, 5 + row * (size + 2)),
            size=size,
            border_size=1,
            color_on='green',
            color_off='red',
            background_color='white'
        )
        font_path = r"C:\Windows\Fonts\malgun.ttf"
        self.plotter.add_text("축 및 그리드", position=(x_pos + 20, 7 + row * (size + 2)), 
                              font_size=6, color='black', font_file=font_path)
        self.layers["AxesGrid"] = True

    def add_borehole_label_toggle(self, initial_state=True):
        """Add a checkbox to toggle borehole labels specifically"""
        self.add_layer_checkbox("시추공 라벨", self.toggle_borehole_labels, initial_state=initial_state)

    def add_diameter_slider(self, callback, initial_value=BOREHOLE_DIAMETER):
        """Add popup control for diameter"""
        self._add_right_popup_control("시추공 직경(m)", callback, initial_value, param_type='float')

    def add_axis_slider(self, axis, callback, initial_value=1.0):
        """Add popup control for axis scale"""
        self._add_right_popup_control(f"{axis.upper()}배율", callback, initial_value, param_type='float')

    def add_color_slider(self, name, target, color_map, initial_color_name='빨강'):
        """Add popup control for color"""
        k_name = name
        if "Borehole" in name: k_name = "시추공"
        elif "Tunnel" in name: k_name = "터널"

        def _wrapper(val_tuple):
            if not val_tuple or not isinstance(val_tuple, tuple):
                return
            
            color_hex, alpha = val_tuple
            
            try:
                rgb = pv.Color(color_hex).float_rgb
                if isinstance(target, str):
                    if target in self.actors_by_group:
                        for a in self.actors_by_group[target]:
                            if hasattr(a, 'GetProperty'):
                                # Only change mesh property, not labels if they share the group
                                if not (hasattr(a, 'name') and a.name and a.name.startswith('label_')):
                                    a.GetProperty().SetColor(*rgb)
                                    a.GetProperty().SetOpacity(alpha)
                elif isinstance(target, list):
                    for a in target:
                        if hasattr(a, 'GetProperty'):
                            a.GetProperty().SetColor(*rgb)
                            a.GetProperty().SetOpacity(alpha)
                else:
                    if hasattr(target, 'GetProperty'):
                        target.GetProperty().SetColor(*rgb)
                        target.GetProperty().SetOpacity(alpha)
            except: pass

        init_hex = color_map.get(initial_color_name, '#FF0000')
        self._add_right_popup_control(f"{k_name} 설정", _wrapper, init_hex, param_type='color')
        self.layers[f"{name}Color"] = True

    def add_view_preset_controls(self):
        """Add the 4 view preset buttons to the right panel"""
        self._add_right_popup_control("기본 뷰", lambda _: self.plotter.view_isometric(), None, param_type='trigger')
        self._add_right_popup_control("x-y 뷰 (Top)", lambda _: self.plotter.view_xy(), None, param_type='trigger')
        self._add_right_popup_control("x-z 뷰 (Front)", lambda _: self.plotter.view_xz(), None, param_type='trigger')
        self._add_right_popup_control("y-z 뷰 (Side)", lambda _: self.plotter.view_yz(), None, param_type='trigger')

    def show(self, interactive=True, screenshot=None):
        if interactive:
            self.plotter.show(screenshot=screenshot)
        elif screenshot:
            self.plotter.screenshot(screenshot)
            self.plotter.close()
