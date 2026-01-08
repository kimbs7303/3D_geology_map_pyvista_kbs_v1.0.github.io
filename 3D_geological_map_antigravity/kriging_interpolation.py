"""
Kriging interpolation for geological strata
"""
import numpy as np
from scipy.spatial.distance import cdist
from scipy.optimize import minimize
import warnings


def spherical_variogram(h, nugget, sill, range_param):
    """Spherical variogram model"""
    h = np.abs(h)
    result = np.zeros_like(h)
    mask = h > 0
    result[~mask] = nugget
    mask_range = mask & (h <= range_param)
    result[mask_range] = nugget + (sill - nugget) * (1.5 * h[mask_range] / range_param - 0.5 * (h[mask_range] / range_param) ** 3)
    result[h > range_param] = sill
    return result


def exponential_variogram(h, nugget, sill, range_param):
    """Exponential variogram model"""
    h = np.abs(h)
    result = nugget + (sill - nugget) * (1 - np.exp(-3 * h / range_param))
    return result


def gaussian_variogram(h, nugget, sill, range_param):
    """Gaussian variogram model"""
    h = np.abs(h)
    result = nugget + (sill - nugget) * (1 - np.exp(-3 * (h / range_param) ** 2))
    return result


def fit_variogram(x, y, z, values, model='spherical', nlags=6, range_guess=None):
    """
    Fit variogram model to data
    
    Parameters:
    -----------
    x, y, z : array-like
        Coordinates of data points
    values : array-like
        Values at data points
    model : str
        Variogram model type ('spherical', 'exponential', 'gaussian')
    nlags : int
        Number of lags for empirical variogram
    range_guess : float
        Initial guess for range parameter
        
    Returns:
    --------
    nugget : float
        Nugget effect
    sill : float
        Sill value
    range_param : float
        Range parameter
    """
    coords = np.column_stack([x, y, z])
    n = len(coords)
    
    # Calculate distances
    distances = cdist(coords, coords)
    values_diff = np.subtract.outer(values, values) ** 2
    
    # Calculate empirical variogram
    max_dist = np.max(distances)
    if range_guess is None:
        range_guess = max_dist / 3
    
    lag_distances = np.linspace(0, max_dist, nlags + 1)
    empirical_variogram = []
    lag_centers = []
    
    for i in range(nlags):
        lag_min = lag_distances[i]
        lag_max = lag_distances[i + 1]
        mask = (distances > lag_min) & (distances <= lag_max)
        if np.sum(mask) > 0:
            empirical_variogram.append(np.mean(values_diff[mask]) / 2)
            lag_centers.append((lag_min + lag_max) / 2)
    
    if len(empirical_variogram) < 2:
        # Fallback to simple parameters
        nugget = np.var(values) * 0.1
        sill = np.var(values)
        range_param = range_guess
        return nugget, sill, range_param
    
    empirical_variogram = np.array(empirical_variogram)
    lag_centers = np.array(lag_centers)
    
    # Fit variogram model
    def objective(params):
        nugget, sill, range_param = params
        if nugget < 0 or sill < nugget or range_param < 0:
            return 1e10
        
        if model == 'spherical':
            predicted = spherical_variogram(lag_centers, nugget, sill, range_param)
        elif model == 'exponential':
            predicted = exponential_variogram(lag_centers, nugget, sill, range_param)
        elif model == 'gaussian':
            predicted = gaussian_variogram(lag_centers, nugget, sill, range_param)
        else:
            predicted = spherical_variogram(lag_centers, nugget, sill, range_param)
        
        return np.sum((empirical_variogram - predicted) ** 2)
    
    # Initial parameters
    initial_nugget = empirical_variogram[0] if len(empirical_variogram) > 0 else np.var(values) * 0.1
    initial_sill = np.max(empirical_variogram) if len(empirical_variogram) > 0 else np.var(values)
    initial_range = range_guess
    
    result = minimize(objective, [initial_nugget, initial_sill, initial_range],
                     method='L-BFGS-B', bounds=[(0, None), (initial_nugget, None), (0.1, max_dist)])
    
    nugget, sill, range_param = result.x
    
    return nugget, sill, range_param


def kriging_interpolate(x_pred, y_pred, z_pred, x_data, y_data, z_data, values_data,
                       model='spherical', nlags=6, range_param=None):
    """
    Perform kriging interpolation
    
    Parameters:
    -----------
    x_pred, y_pred, z_pred : array-like
        Coordinates where to predict
    x_data, y_data, z_data : array-like
        Coordinates of known data points
    values_data : array-like
        Values at known data points
    model : str
        Variogram model type
    nlags : int
        Number of lags for variogram fitting
    range_param : float
        Range parameter (if None, will be fitted)
        
    Returns:
    --------
    predicted : numpy.ndarray
        Predicted values at prediction points
    """
    coords_data = np.column_stack([x_data, y_data, z_data])
    coords_pred = np.column_stack([x_pred, y_pred, z_pred])
    
    n_data = len(coords_data)
    n_pred = len(coords_pred)
    
    # Fit variogram if range is not provided
    if range_param is None:
        nugget, sill, range_param = fit_variogram(x_data, y_data, z_data, values_data, model, nlags)
    else:
        # Use provided range and estimate nugget/sill
        nugget = np.var(values_data) * 0.1
        sill = np.var(values_data)
    
    # Select variogram function
    if model == 'spherical':
        variogram_func = spherical_variogram
    elif model == 'exponential':
        variogram_func = exponential_variogram
    elif model == 'gaussian':
        variogram_func = gaussian_variogram
    else:
        variogram_func = spherical_variogram
    
    # Calculate variogram matrix for data points
    dist_data = cdist(coords_data, coords_data)
    gamma_data = variogram_func(dist_data, nugget, sill, range_param)
    
    # Add small value to diagonal for numerical stability
    gamma_data += np.eye(n_data) * 1e-10
    
    # Solve kriging system for each prediction point
    predicted = np.zeros(n_pred)
    
    for i in range(n_pred):
        # Calculate variogram between prediction point and data points
        dist_pred = cdist([coords_pred[i]], coords_data)[0]
        gamma_pred = variogram_func(dist_pred, nugget, sill, range_param)
        
        # Solve kriging system: gamma_data * weights = gamma_pred
        try:
            weights = np.linalg.solve(gamma_data, gamma_pred)
            predicted[i] = np.sum(weights * values_data)
        except np.linalg.LinAlgError:
            # Fallback to inverse distance weighting
            dist_pred[dist_pred < 1e-10] = 1e-10
            weights = 1.0 / dist_pred
            weights = weights / np.sum(weights)
            predicted[i] = np.sum(weights * values_data)
    
    return predicted
