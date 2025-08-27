import rasterio
from rasterio.warp import transform
from pyproj import Transformer
import os

def parse_filename_info(filename):
    """
    Parse UTM zone and coordinates from filename format:
    1km<utm_zone><easting_4digits><northing_4digits>2023LGTA2023_DTM.tif
    """
    # Remove the path and extension
    basename = os.path.basename(filename)
    
    # Remove '1km' prefix and '2023LGTA2023_DTM.tif' suffix
    core_part = basename.replace('1km', '').replace('2023LGTA2023_DTM.tif', '')
    
    # Extract UTM zone (first 2 digits)
    utm_zone = int(core_part[:2])
    
    # Extract easting and northing (remaining 8 digits, 4 each)
    coords_part = core_part[2:]
    easting_4digits = int(coords_part[:4])
    northing_4digits = int(coords_part[4:])
    
    return utm_zone, easting_4digits, northing_4digits

def find_tiff_for_coordinates(lat, lon, tiff_directory=".", utm_zone=17):
    """
    Automatically find the appropriate TIFF file for given GPS coordinates.
    
    Args:
        lat (float): Latitude in decimal degrees
        lon (float): Longitude in decimal degrees
        tiff_directory (str): Directory containing the TIFF files
        utm_zone (int): UTM zone (default 17 based on your files)
    
    Returns:
        str: Path to the appropriate TIFF file, or None if not found
    """
    try:
        # Transform GPS to UTM coordinates
        transformer = Transformer.from_crs("EPSG:4326", f"EPSG:326{utm_zone}", always_xy=True)
        utm_x, utm_y = transformer.transform(lon, lat)
        
        print(f"GPS ({lat}, {lon}) -> UTM ({utm_x:.0f}, {utm_y:.0f})")
        
        # Extract first 4 digits of easting and northing
        easting_4digits = int(utm_x // 1000)  # First 4 digits of easting
        northing_4digits = int(utm_y // 1000)   # First 4 digits of northing
        
        # Construct expected filename pattern
        expected_pattern = f"1km{utm_zone}{easting_4digits:3d}0{northing_4digits:03d}02023LGTA2023_DTM.tif"
        expected_filepath = os.path.join(tiff_directory, expected_pattern)
        
        print(f"Looking for file: {expected_pattern}")
        
        # Check if exact match exists
        if os.path.exists(expected_filepath):
            print(f"Found exact match: {expected_pattern}")
            return expected_filepath
        
        # If exact match not found, search for nearby tiles
        print("Exact match not found, searching for nearby tiles...")
        
        # Search in a small radius around the calculated coordinates
        for easting_offset in [-1, 0, 1]:
            for northing_offset in [-1, 0, 1]:
                test_easting = easting_4digits + easting_offset
                test_northing = northing_4digits + northing_offset
                
                test_pattern = f"1km{utm_zone}{test_easting:3d}{test_northing:03d}2023LGTA2023_DTM.tif"
                test_filepath = os.path.join(tiff_directory, test_pattern)
                
                if os.path.exists(test_filepath):
                    print(f"Found nearby tile: {test_pattern}")
                    
                    # Verify the GPS coordinates fall within this tile's bounds
                    with rasterio.open(test_filepath) as dataset:
                        bounds = dataset.bounds
                        crs = dataset.crs
                        
                        # Transform GPS to file's CRS
                        transformer_to_file = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
                        x_in_file, y_in_file = transformer_to_file.transform(lon, lat)
                        
                        if bounds.left <= x_in_file <= bounds.right and bounds.bottom <= y_in_file <= bounds.top:
                            print(f"GPS coordinates fall within bounds of {test_pattern}")
                            return test_filepath
        
        # If still not found, list available files for debugging
        print("\nNo suitable file found. Available TIFF files in directory:")
        tiff_files = [f for f in os.listdir(tiff_directory) if f.endswith('.tif') and '2023LGTA2023_DTM' in f]
        for f in sorted(tiff_files)[:10]:  # Show first 10 files
            print(f"  {f}")
        if len(tiff_files) > 10:
            print(f"  ... and {len(tiff_files) - 10} more files")
            
        return None
        
    except Exception as e:
        print(f"Error finding TIFF file: {e}")
        return None

def gps_to_pixel(lat, lon, tif_filepath=None, tiff_directory="."):
    """
    Convert GPS coordinates (lat, lon) to pixel coordinates in a GeoTIFF file.
    
    Args:
        lat (float): Latitude in decimal degrees
        lon (float): Longitude in decimal degrees
        tif_filepath (str, optional): Path to specific TIFF file. If None, auto-detect.
        tiff_directory (str): Directory containing TIFF files (used for auto-detection)
    
    Returns:
        tuple: (row, col, filepath) pixel coordinates and used filepath, or None if failed
    """
    
    try:
        # Auto-detect TIFF file if not provided
        if tif_filepath is None:
            tif_filepath = find_tiff_for_coordinates(lat, lon, tiff_directory)
            if tif_filepath is None:
                print("Could not find appropriate TIFF file for the given coordinates")
                return None
        
        # Parse filename to get UTM zone info
        utm_zone, easting_4digits, northing_4digits = parse_filename_info(tif_filepath)
        print(f"Using file: {os.path.basename(tif_filepath)}")
        print(f"Parsed from filename - UTM Zone: {utm_zone}, Easting: {easting_4digits}xxxx, Northing: {northing_4digits}xx")
        
        # Open the GeoTIFF file
        with rasterio.open(tif_filepath) as dataset:
            # Get the coordinate reference system and transform
            crs = dataset.crs
            transform_matrix = dataset.transform
            
            print(f"File CRS: {crs}")
            print(f"Transform: {transform_matrix}")
            print(f"Image dimensions: {dataset.width} x {dataset.height}")
            
            # Method 1: Direct conversion using rasterio (if CRS matches GPS)
            if crs.to_string().startswith('EPSG:4326') or 'WGS84' in str(crs):
                # File is already in geographic coordinates
                col, row = ~transform_matrix * (lon, lat)
            else:
                # Method 2: Transform GPS to file's CRS first, then to pixels
                # Create transformer from WGS84 to the file's CRS
                transformer = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
                
                # Transform GPS coordinates to the file's coordinate system
                x_transformed, y_transformed = transformer.transform(lon, lat)
                
                print(f"GPS ({lat}, {lon}) -> File CRS ({x_transformed:.2f}, {y_transformed:.2f})")
                
                # Convert transformed coordinates to pixel indices
                col, row = ~transform_matrix * (x_transformed, y_transformed)
            
            # Convert to integers (pixel indices)
            col, row = int(col), int(row)
            
            print(f"Pixel coordinates: row={row}, col={col}")
            
            # Check if coordinates are within image bounds
            if 0 <= row < dataset.height and 0 <= col < dataset.width:
                # Optionally, get the pixel value at this location
                pixel_value = dataset.read(1)[row, col]
                print(f"Pixel value at ({row}, {col}): {pixel_value}")
                return row, col, tif_filepath
            else:
                print(f"Coordinates are outside image bounds!")
                print(f"Image bounds: 0-{dataset.height-1} (rows), 0-{dataset.width-1} (cols)")
                return None
                
    except Exception as e:
        print(f"Error: {e}")
        return None

# Example usage with auto-detection
if __name__ == "__main__":
    # Set the directory containing your TIFF files
    tiff_directory = "."  # Current directory, or specify your path like "/path/to/tiff/files"
    
    # Example GPS coordinates (replace with your actual coordinates)
    latitude = 43.808472   # Example latitude
    longitude = -79.058938  # Example longitude (Toronto area, UTM 17)
    
    print(f"Converting GPS coordinates ({latitude}, {longitude}) to pixel location...")
    print(f"Searching in directory: {tiff_directory}")
    print("=" * 60)
    
    # Method 1: Auto-detect the appropriate TIFF file
    result = gps_to_pixel(latitude, longitude, tiff_directory=tiff_directory)
    
    if result:
        row, col, filepath = result
        print(f"\nFinal result: GPS ({latitude}, {longitude}) -> Pixel (row={row}, col={col})")
        print(f"Used file: {os.path.basename(filepath)}")
    else:
        print("\nAuto-detection failed. Trying manual file specification...")
        
        # Method 2: Manual file specification (fallback)
        manual_file = "1km176550485302023LGTA2023_DTM.tif"  # Specify manually
        result = gps_to_pixel(latitude, longitude, tif_filepath=manual_file)
        
        if result:
            row, col, filepath = result
            print(f"Manual method result: GPS ({latitude}, {longitude}) -> Pixel (row={row}, col={col})")

# Batch processing function for multiple GPS coordinates
def batch_gps_to_pixel(coordinates_list, tiff_directory="."):
    """
    Process multiple GPS coordinates at once.
    
    Args:
        coordinates_list (list): List of (lat, lon) tuples
        tiff_directory (str): Directory containing TIFF files
        
    Returns:
        list: List of results for each coordinate
    """
    results = []
    
    for i, (lat, lon) in enumerate(coordinates_list):
        print(f"\n--- Processing coordinate {i+1}/{len(coordinates_list)}: ({lat}, {lon}) ---")
        result = gps_to_pixel(lat, lon, tiff_directory=tiff_directory)
        results.append({
            'input': (lat, lon),
            'result': result
        })
    
    return results

# Example batch processing
def example_batch_processing():
    """
    Example of processing multiple GPS coordinates
    """
    coordinates = [
        (43.8563, -79.3370),  # Toronto area
        (43.8600, -79.3400),  # Nearby point
        (43.808683, -79.062578),  # Another nearby point
    ]
    
    print("=== BATCH PROCESSING EXAMPLE ===")
    results = batch_gps_to_pixel(coordinates, tiff_directory=".")
    
    print("\n=== BATCH RESULTS SUMMARY ===")
    for i, item in enumerate(results):
        lat, lon = item['input']
        result = item['result']
        if result:
            row, col, filepath = result
            print(f"GPS ({lat}, {lon}) -> Pixel ({row}, {col}) in {os.path.basename(filepath)}")
        else:
            print(f"GPS ({lat}, {lon}) -> FAILED")

# Uncomment to run batch processing example
# example_batch_processing()

# Additional utility function to get image bounds in GPS coordinates
def get_image_bounds_gps(tif_filepath):
    """
    Get the GPS coordinate bounds of the image.
    """
    try:
        with rasterio.open(tif_filepath) as dataset:
            bounds = dataset.bounds
            crs = dataset.crs
            
            # If not already in geographic coordinates, transform bounds
            if not (crs.to_string().startswith('EPSG:4326') or 'WGS84' in str(crs)):
                transformer = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
                
                # Transform corner coordinates
                left_gps, bottom_gps = transformer.transform(bounds.left, bounds.bottom)
                right_gps, top_gps = transformer.transform(bounds.right, bounds.top)
                
                print(f"Image bounds in GPS coordinates:")
                print(f"  Southwest: ({bottom_gps:.6f}, {left_gps:.6f})")
                print(f"  Northeast: ({top_gps:.6f}, {right_gps:.6f})")
                
                return (bottom_gps, left_gps), (top_gps, right_gps)
            else:
                print(f"Image bounds in GPS coordinates:")
                print(f"  Southwest: ({bounds.bottom:.6f}, {bounds.left:.6f})")
                print(f"  Northeast: ({bounds.top:.6f}, {bounds.right:.6f})")
                
                return (bounds.bottom, bounds.left), (bounds.top, bounds.right)
                
    except Exception as e:
        print(f"Error getting bounds: {e}")
        return None