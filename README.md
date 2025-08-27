# Ontario LiDAR Elevation Retriever

This script, `compute_elevation_from_lidar_tiff.py`, retrieves the ground elevation for a given GPS coordinate using LiDAR Digital Terrain Model (DTM) data from the Government of Ontario.

## How it Works

The script takes a latitude and longitude as input and performs the following steps:

1.  **Coordinate Transformation:** Converts the input GPS coordinates (WGS84) into UTM (Universal Transverse Mercator) coordinates, which are used by the LiDAR data files.
2.  **File Identification:** Determines the correct 1km x 1km LiDAR data tile (`.tif` file) that corresponds to the calculated UTM coordinates. It does this by parsing the file names, which contain the UTM zone and coordinate information.
3.  **Pixel Location:** Once the correct tile is identified, the script calculates the specific pixel coordinates (row and column) within the `.tif` file that correspond to the input GPS location.
4.  **Elevation Retrieval:** Reads the value of that pixel, which represents the ground elevation in meters above sea level.

The script includes functionality to automatically find the correct `.tif` file from a directory and can process GPS coordinates in batches.

## How to Use

### Prerequisites

1.  **Python:** Ensure you have Python installed.
2.  **Libraries:** Install the required Python libraries:
    ```bash
    pip install rasterio pyproj
    ```
3.  **LiDAR Data:** Download the required LiDAR `.tif` data files. A link to the data can be found in the `OntarioDTM_LidarDerived_DataPackageLinks.docx` document. Place the `.tif` files in the same directory as the script, or specify the path to the directory.

### Single GPS Coordinate

To find the elevation for a single GPS coordinate, modify the `latitude` and `longitude` variables in the `if __name__ == "__main__":` block at the bottom of `compute_elevation_from_lidar_tiff.py` and run the script:

```python
if __name__ == "__main__":
    # Set the directory containing your TIFF files
    tiff_directory = "."  # Or "/path/to/your/tiff/files"

    # <<< REPLACE WITH YOUR COORDINATES >>>
    latitude = 43.808472
    longitude = -79.058938

    result = gps_to_pixel(latitude, longitude, tiff_directory=tiff_directory)

    if result:
        row, col, filepath = result
        # The script will print the elevation (pixel value) to the console
        print(f"\nFinal result: GPS ({latitude}, {longitude}) -> Pixel (row={row}, col={col})")
```

### Batch Processing

The script also provides a function `batch_gps_to_pixel` to process a list of coordinates. You can use the `example_batch_processing` function as a template:

```python
def example_batch_processing():
    coordinates = [
        (43.8563, -79.3370),
        (43.8600, -79.3400),
        (43.808683, -79.062578),
    ]
    results = batch_gps_to_pixel(coordinates, tiff_directory=".")
    # ... results are printed to the console ...

# Uncomment to run:
# example_batch_processing()
```

## Data Accuracy

The accuracy of the elevation data is based on the source LiDAR survey (GTA 2023).

*   **Vertical Accuracy:**
    *   **Non-vegetated:** 12.48 cm
    *   **Vegetated:** 5.68 cm
*   **Horizontal Accuracy:** 15 cm
*   **Spatial Resolution:** 0.5 m

*Source: Ontario-DTM-Lidar-Derived-User-Guide.docx*

## Potential Use Cases

This script is useful for any application that requires precise ground elevation data in the covered region of Ontario.

*   **Archaeology:** Identifying subtle changes in terrain that might indicate historical features, earthworks, or settlement patterns.
*   **Hydrology:** Modeling water flow, watershed analysis, and flood risk assessment.
*   **Civil Engineering & Urban Planning:** Site selection, infrastructure planning, and construction.
*   **Environmental Science:** Analyzing ecosystems, soil erosion, and the impact of land use changes.
*   **GPS & Drone Navigation:** Correcting GPS altitude readings to reflect true ground level for more accurate flight and data collection.
