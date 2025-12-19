from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import mysql.connector
from datetime import datetime
import os
import numpy as np
import logging
import json

# Set up logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Database configuration
db_config = {
    'host': 'localhost',
    'user': 'root',
    'password': 'scamuser',
    'database': 'scamdb'
}

def get_db_connection():
    try:
        conn = mysql.connector.connect(**db_config)
        return conn
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return None

# Tamil Nadu districts with coordinates
tamil_nadu_districts = {
    "Ariyalur": [11.1375, 79.0750],
    "Chennai": [13.0827, 80.2707],
    "Coimbatore": [11.0168, 76.9558],
    "Cuddalore": [11.7447, 79.7680],
    "Dharmapuri": [12.1211, 78.1582],
    "Dindigul": [10.3624, 77.9695],
    "Erode": [11.3410, 77.7172],
    "Kallakurichi": [11.7400, 78.9600],
    "Kanchipuram": [12.8352, 79.7001],
    "Kanyakumari": [8.0883, 77.5385],
    "Karur": [10.9574, 78.0769],
    "Krishnagiri": [12.5186, 78.2137],
    "Madurai": [9.9252, 78.1198],
    "Mayiladuthurai": [11.1035, 79.6550],
    "Nagapattinam": [10.7667, 79.8417],
    "Nagercoil": [8.1833, 77.4119],
    "Namakkal": [11.2220, 78.1672],
    "Nilgiris": [11.4600, 76.6400],
    "Perambalur": [11.2340, 78.8820],
    "Pudukkottai": [10.3800, 78.8200],
    "Ramanathapuram": [9.3800, 78.8200],
    "Ranipet": [12.9270, 79.3200],
    "Salem": [11.6643, 78.1460],
    "Sivaganga": [9.8430, 78.4800],
    "Tenkasi": [8.9600, 77.3000],
    "Thanjavur": [10.7869, 79.1378],
    "Theni": [10.0100, 77.4800],
    "Thoothukudi": [8.7642, 78.1348],
    "Tiruchirappalli": [10.7905, 78.7047],
    "Tirunelveli": [8.7139, 77.7567],
    "Tirupathur": [12.4900, 78.5600],
    "Tiruppur": [11.1085, 77.3411],
    "Tiruvallur": [13.1500, 79.9167],
    "Tiruvannamalai": [12.2300, 79.0700],
    "Tiruvarur": [10.7727, 79.6368],
    "Vellore": [12.9165, 79.1325],
    "Viluppuram": [11.9428, 79.4973],
    "Virudhunagar": [9.5800, 77.9600]
}

# Initialize database and add sample data if empty
def init_db():
    try:
        conn = get_db_connection()
        if conn is None:
            print("Failed to connect to database")
            return
            
        cursor = conn.cursor()
        
        # Create database if not exists
        cursor.execute("CREATE DATABASE IF NOT EXISTS scamdb")
        cursor.execute("USE scamdb")
        
        # Create table if not exists
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scams (
                id INT AUTO_INCREMENT PRIMARY KEY,
                city VARCHAR(100) NOT NULL,
                district VARCHAR(100) NOT NULL,
                state VARCHAR(100) NOT NULL,
                pincode VARCHAR(10) NOT NULL,
                description TEXT NOT NULL,
                latitude DECIMAL(10, 8),
                longitude DECIMAL(11, 8),
                scam_year INT,
                scam_month INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Check if we have any data
        cursor.execute("SELECT COUNT(*) as count FROM scams")
        count_result = cursor.fetchone()
        scam_count = count_result[0] if count_result else 0
        
        print(f"Current scam records in database: {scam_count}")
        
        
        if scam_count == 0:
            print("Adding sample data for clustering demonstration...")
            sample_scams = [
                # Chennai scams
                ('T. Nagar', 'Chennai', 'Tamil Nadu', '600017', 
                 'Online shopping fraud - fake e-commerce website', 13.0418, 80.2341, 2024, 3),
                ('Anna Nagar', 'Chennai', 'Tamil Nadu', '600040', 
                 'Fake job offer asking for processing fee', 13.0850, 80.2101, 2024, 2),
                ('Adyar', 'Chennai', 'Tamil Nadu', '600020', 
                 'Investment scam promising high returns', 13.0067, 80.2206, 2024, 1),
                
                # Coimbatore scams
                ('Gandhipuram', 'Coimbatore', 'Tamil Nadu', '641012', 
                 'Tech support scam targeting computer users', 11.0168, 76.9558, 2024, 3),
                ('RS Puram', 'Coimbatore', 'Tamil Nadu', '641002', 
                 'Fake loan approval with advance payment', 11.0100, 76.9600, 2024, 2),
                ('Peelamedu', 'Coimbatore', 'Tamil Nadu', '641004', 
                 'Online shopping fraud with fake products', 11.0300, 76.9700, 2024, 1),
                
                # Madurai scams
                ('Anna Nagar', 'Madurai', 'Tamil Nadu', '625020', 
                 'Fake bank representative asking for OTP', 9.9252, 78.1198, 2024, 3),
                ('K.K. Nagar', 'Madurai', 'Tamil Nadu', '625020', 
                 'Lottery scam with fake winning notifications', 9.9300, 78.1100, 2024, 2),
                
                # Other districts
                ('Trichy Road', 'Coimbatore', 'Tamil Nadu', '641018', 
                 'Romance scam through social media', 11.0050, 76.9650, 2024, 1),
                ('Gandhi Nagar', 'Salem', 'Tamil Nadu', '636001', 
                 'Fake scholarship offers for students', 11.6643, 78.1460, 2024, 2),
                ('New Bus Stand', 'Erode', 'Tamil Nadu', '638001', 
                 'Real estate fraud with fake documents', 11.3410, 77.7172, 2024, 1),
                ('Collectorate', 'Tirunelveli', 'Tamil Nadu', '627001', 
                 'Fake cryptocurrency investment scheme', 8.7139, 77.7567, 2024, 3),
                ('Fort Station', 'Trichy', 'Tamil Nadu', '620001', 
                 'Online trading scam with fake platforms', 10.7905, 78.7047, 2024, 2),
                ('Medical College', 'Thanjavur', 'Tamil Nadu', '613001', 
                 'Fake health insurance policy scam', 10.7869, 79.1378, 2024, 1),
                ('Central Bus Stand', 'Vellore', 'Tamil Nadu', '632001', 
                 'Fake travel agency with advance payments', 12.9165, 79.1325, 2024, 3),
            ]
            
            cursor.executemany(
                "INSERT INTO scams (city, district, state, pincode, description, latitude, longitude, scam_year, scam_month) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
                sample_scams
            )
            print(f"Added {len(sample_scams)} sample scam records")
        
        conn.commit()
        cursor.close()
        conn.close()
        print("Database initialized successfully")
    except Exception as e:
        print(f"Error initializing database: {e}")

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/districts', methods=['GET'])
def get_districts():
    try:
        return jsonify(list(tamil_nadu_districts.keys()))
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scams', methods=['GET'])
def get_scams():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM scams ORDER BY created_at DESC")
        scams = cursor.fetchall()
        
        # Convert decimal to float for JSON serialization
        for scam in scams:
            if scam['latitude']:
                scam['latitude'] = float(scam['latitude'])
            if scam['longitude']:
                scam['longitude'] = float(scam['longitude'])
                
        cursor.close()
        conn.close()
        return jsonify(scams)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scams', methods=['POST'])
def add_scam():
    try:
        data = request.get_json()
        city = data.get('city')
        district = data.get('district')
        state = data.get('state')
        pincode = data.get('pincode')
        description = data.get('description')
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        scam_year = data.get('scam_year')
        scam_month = data.get('scam_month')
        
        if not all([city, district, state, pincode, description]):
            return jsonify({'error': 'All fields are required'}), 400
        
        # If coordinates not provided, use district coordinates
        if not latitude or not longitude:
            if district in tamil_nadu_districts:
                latitude, longitude = tamil_nadu_districts[district]
        
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO scams (city, district, state, pincode, description, latitude, longitude, scam_year, scam_month) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (city, district, state, pincode, description, latitude, longitude, scam_year, scam_month)
        )
        conn.commit()
        scam_id = cursor.lastrowid
        cursor.close()
        conn.close()
        
        return jsonify({'message': 'Scam report added successfully', 'id': scam_id}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scams/<int:scam_id>', methods=['DELETE'])
def delete_scam(scam_id):
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM scams WHERE id = %s", (scam_id,))
        conn.commit()
        affected_rows = cursor.rowcount
        cursor.close()
        conn.close()
        
        if affected_rows == 0:
            return jsonify({'error': 'Scam report not found'}), 404
            
        return jsonify({'message': 'Scam report deleted successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Simple clustering implementation
def simple_dbscan_clustering(coords, eps=0.5, min_samples=2):
    """Simple DBSCAN implementation"""
    n = len(coords)
    clusters = [-1] * n  # -1 means noise
    cluster_id = 0
    visited = [False] * n
    
    def region_query(point_idx):
        neighbors = []
        for i in range(n):
            if i != point_idx:
                # Calculate Euclidean distance
                dist = np.sqrt((coords[point_idx][0] - coords[i][0])**2 + 
                              (coords[point_idx][1] - coords[i][1])**2)
                if dist <= eps:
                    neighbors.append(i)
        return neighbors
    
    def expand_cluster(point_idx, neighbors, cluster_id):
        clusters[point_idx] = cluster_id
        i = 0
        while i < len(neighbors):
            neighbor_idx = neighbors[i]
            if not visited[neighbor_idx]:
                visited[neighbor_idx] = True
                neighbor_neighbors = region_query(neighbor_idx)
                if len(neighbor_neighbors) >= min_samples:
                    neighbors.extend(neighbor_neighbors)
            if clusters[neighbor_idx] == -1:
                clusters[neighbor_idx] = cluster_id
            i += 1
    
    for i in range(n):
        if not visited[i]:
            visited[i] = True
            neighbors = region_query(i)
            if len(neighbors) < min_samples:
                clusters[i] = -1  # Mark as noise
            else:
                cluster_id += 1
                expand_cluster(i, neighbors, cluster_id)
    
    return np.array(clusters)

def simple_kmeans_clustering(coords, k=3, max_iters=100):
    """Simple K-Means implementation"""
    n = len(coords)
    if n == 0:
        return np.array([]), np.array([]), 0.0
    
    # Initialize centroids randomly from existing points
    indices = np.random.choice(n, min(k, n), replace=False)
    centroids = coords[indices].copy()
    
    # If we need more centroids than points, duplicate some
    while len(centroids) < k:
        centroids = np.vstack([centroids, centroids[0]])
    
    for iteration in range(max_iters):
        # Assign points to nearest centroid
        clusters = []
        for point in coords:
            distances = [np.sqrt((point[0]-cent[0])**2 + (point[1]-cent[1])**2) for cent in centroids]
            clusters.append(np.argmin(distances))
        clusters = np.array(clusters)
        
        # Update centroids
        new_centroids = []
        for i in range(k):
            cluster_points = coords[clusters == i]
            if len(cluster_points) > 0:
                new_centroid = np.mean(cluster_points, axis=0)
                new_centroids.append(new_centroid)
            else:
                # If no points in cluster, keep old centroid
                new_centroids.append(centroids[i])
        
        new_centroids = np.array(new_centroids)
        
        # Check for convergence
        if np.allclose(centroids, new_centroids):
            break
            
        centroids = new_centroids
    
    # Calculate inertia (within-cluster sum of squares)
    inertia = 0.0
    for i, point in enumerate(coords):
        centroid = centroids[clusters[i]]
        inertia += (point[0]-centroid[0])**2 + (point[1]-centroid[1])**2
    
    return clusters, centroids, inertia

# Custom JSON encoder to handle numpy types and booleans
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, (bool, np.bool_)):
            return bool(obj)
        return super().default(obj)

app.json_encoder = CustomJSONEncoder

# Clustering endpoints
@app.route('/api/clusters/dbscan', methods=['GET'])
def get_dbscan_clusters():
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get scams with valid coordinates
        cursor.execute("""
            SELECT id, city, district, state, pincode, description, 
                   latitude, longitude, scam_year, scam_month, created_at 
            FROM scams 
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        scams = cursor.fetchall()
        cursor.close()
        conn.close()
        
        print(f"Found {len(scams)} scams with valid coordinates")
        
        if len(scams) < 2:
            return jsonify({
                'clusters': [],
                'message': f'Need at least 2 data points with coordinates for DBSCAN. Found {len(scams)}.',
                'total_points': len(scams)
            })
        
        # Prepare data for clustering
        coords = []
        valid_scams = []
        for scam in scams:
            try:
                lat = float(scam['latitude'])
                lon = float(scam['longitude'])
                if not np.isnan(lat) and not np.isnan(lon):
                    coords.append([lat, lon])
                    valid_scams.append(scam)
            except (TypeError, ValueError) as e:
                print(f"Invalid coordinates for scam {scam['id']}: {e}")
                continue
        
        print(f"Valid coordinates for clustering: {len(coords)}")
        
        if len(coords) < 2:
            return jsonify({
                'clusters': [],
                'message': f'Not enough valid coordinates for DBSCAN. Need at least 2, found {len(coords)}.',
                'total_points': len(coords)
            })
        
        coords = np.array(coords)
        
        # Apply DBSCAN with adjusted parameters for geographic coordinates
        clusters = simple_dbscan_clustering(coords, eps=0.3, min_samples=2)
        
        # Calculate cluster statistics
        unique_clusters = set(clusters)
        n_clusters = len([c for c in unique_clusters if c != -1])
        n_noise = int(np.sum(clusters == -1))
        
        print(f"DBSCAN results: {n_clusters} clusters, {n_noise} noise points")
        
        # Prepare response - ensure all values are JSON serializable
        result = []
        for i, scam in enumerate(valid_scams):
            result.append({
                'id': int(scam['id']),
                'city': str(scam['city']),
                'district': str(scam['district']),
                'state': str(scam['state']),
                'description': str(scam['description']),
                'latitude': float(scam['latitude']),
                'longitude': float(scam['longitude']),
                'scam_year': int(scam['scam_year']) if scam['scam_year'] else None,
                'scam_month': int(scam['scam_month']) if scam['scam_month'] else None,
                'cluster': int(clusters[i]),
                'is_noise': bool(clusters[i] == -1)  # Convert numpy bool to Python bool
            })
        
        response_data = {
            'clusters': result,
            'n_clusters': int(n_clusters),
            'n_noise': int(n_noise),
            'total_points': int(len(valid_scams)),
            'message': f'DBSCAN clustering completed with {n_clusters} clusters and {n_noise} noise points'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"DBSCAN Error: {e}")
        return jsonify({'error': f'DBSCAN clustering failed: {str(e)}'}), 500

@app.route('/api/clusters/kmeans', methods=['GET'])
def get_kmeans_clusters():
    try:
        k = request.args.get('k', default=3, type=int)
        
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get scams with valid coordinates
        cursor.execute("""
            SELECT id, city, district, state, pincode, description, 
                   latitude, longitude, scam_year, scam_month, created_at 
            FROM scams 
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
        """)
        scams = cursor.fetchall()
        cursor.close()
        conn.close()
        
        print(f"Found {len(scams)} scams with valid coordinates for K-Means")
        
        if len(scams) < k:
            return jsonify({
                'clusters': [],
                'message': f'Need at least {k} data points with coordinates for K-Means. Found {len(scams)}.',
                'total_points': len(scams)
            })
        
        # Prepare data
        coords = []
        valid_scams = []
        for scam in scams:
            try:
                lat = float(scam['latitude'])
                lon = float(scam['longitude'])
                if not np.isnan(lat) and not np.isnan(lon):
                    coords.append([lat, lon])
                    valid_scams.append(scam)
            except (TypeError, ValueError) as e:
                print(f"Invalid coordinates for scam {scam['id']}: {e}")
                continue
        
        print(f"Valid coordinates for K-Means: {len(coords)}")
        
        if len(coords) < k:
            return jsonify({
                'clusters': [],
                'message': f'Not enough valid coordinates for {k} clusters. Need at least {k}, found {len(coords)}.',
                'total_points': len(coords)
            })
        
        coords = np.array(coords)
        
        # Apply K-Means
        actual_k = min(k, len(coords))
        clusters, centers, inertia = simple_kmeans_clustering(coords, k=actual_k)
        
        print(f"K-Means results: {actual_k} clusters, inertia: {inertia}")
        
        result = []
        for i, scam in enumerate(valid_scams):
            distance = 0.0
            if centers is not None and len(centers) > 0 and len(clusters) > i:
                distance = float(np.sqrt((coords[i][0]-centers[clusters[i]][0])**2 + 
                                        (coords[i][1]-centers[clusters[i]][1])**2))
            
            result.append({
                'id': int(scam['id']),
                'city': str(scam['city']),
                'district': str(scam['district']),
                'state': str(scam['state']),
                'description': str(scam['description']),
                'latitude': float(scam['latitude']),
                'longitude': float(scam['longitude']),
                'scam_year': int(scam['scam_year']) if scam['scam_year'] else None,
                'scam_month': int(scam['scam_month']) if scam['scam_month'] else None,
                'cluster': int(clusters[i]),
                'distance_from_center': float(distance)
            })
        
        centers_list = centers.tolist() if centers is not None else []
        
        response_data = {
            'clusters': result,
            'centers': centers_list,
            'inertia': float(inertia),
            'n_clusters': int(actual_k),
            'total_points': int(len(valid_scams)),
            'message': f'K-Means clustering completed with {actual_k} clusters'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"K-Means Error: {e}")
        return jsonify({'error': f'K-Means clustering failed: {str(e)}'}), 500

@app.route('/api/analytics/hotspots', methods=['GET'])
def get_scam_hotspots():
    """Identify high-density scam areas"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Get district-wise scam counts and average coordinates
        cursor.execute("""
            SELECT district, COUNT(*) as scam_count, 
                   AVG(latitude) as avg_lat, AVG(longitude) as avg_lng
            FROM scams 
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            GROUP BY district
            HAVING COUNT(*) > 0
            ORDER BY scam_count DESC
        """)
        district_data = cursor.fetchall()
        cursor.close()
        conn.close()
        
        print(f"Hotspot analysis for {len(district_data)} districts")
        
        if len(district_data) < 2:
            return jsonify({
                'hotspots': [],
                'message': 'Need data from at least 2 districts for hotspot analysis',
                'total_districts': len(district_data)
            })
        
        # Simple hotspot detection based on scam count
        scam_counts = [d['scam_count'] for d in district_data]
        avg_count = np.mean(scam_counts)
        std_count = np.std(scam_counts) if len(scam_counts) > 1 else 0
        
        # A district is a hotspot if it has more scams than average + 0.5 standard deviations
        threshold = avg_count + (0.5 * std_count) if std_count > 0 else avg_count
        
        hotspots = []
        for district in district_data:
            is_hotspot = bool(district['scam_count'] > threshold)  # Ensure boolean
            
            # Use district coordinates if average coordinates are not available
            lat = float(district['avg_lat']) if district['avg_lat'] is not None else tamil_nadu_districts.get(district['district'], [10.0, 78.0])[0]
            lng = float(district['avg_lng']) if district['avg_lng'] is not None else tamil_nadu_districts.get(district['district'], [10.0, 78.0])[1]
            
            hotspots.append({
                'district': str(district['district']),
                'scam_count': int(district['scam_count']),
                'latitude': float(lat),
                'longitude': float(lng),
                'hotspot_cluster': int(1 if is_hotspot else 0),
                'is_hotspot': bool(is_hotspot)  # Ensure boolean
            })
        
        hotspot_count = len([h for h in hotspots if h['is_hotspot']])
        
        response_data = {
            'hotspots': hotspots,
            'hotspot_count': int(hotspot_count),
            'total_districts': int(len(hotspots)),
            'message': f'Hotspot analysis completed. Found {hotspot_count} hotspot districts.'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Hotspot Error: {e}")
        return jsonify({'error': f'Hotspot analysis failed: {str(e)}'}), 500

@app.route('/api/analytics/summary', methods=['GET'])
def get_analytics_summary():
    """Get overall analytics summary"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Total scams
        cursor.execute("SELECT COUNT(*) as total_scams FROM scams")
        total_scams = cursor.fetchone()['total_scams']
        
        # Scams by district
        cursor.execute("SELECT district, COUNT(*) as count FROM scams GROUP BY district ORDER BY count DESC LIMIT 5")
        top_districts = cursor.fetchall()
        
        # Recent scams (last 30 days)
        cursor.execute("SELECT COUNT(*) as recent_scams FROM scams WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)")
        recent_scams = cursor.fetchone()['recent_scams']
        
        # Districts with coordinates
        cursor.execute("SELECT COUNT(DISTINCT district) as districts_with_data FROM scams WHERE latitude IS NOT NULL")
        districts_with_data = cursor.fetchone()['districts_with_data']
        
        cursor.close()
        conn.close()
        
        # Convert all values to JSON serializable types
        serializable_top_districts = []
        for district in top_districts:
            serializable_top_districts.append({
                'district': str(district['district']),
                'count': int(district['count'])
            })
        
        response_data = {
            'total_scams': int(total_scams),
            'recent_scams': int(recent_scams),
            'top_districts': serializable_top_districts,
            'districts_with_data': int(districts_with_data),
            'message': 'Analytics summary loaded successfully'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/debug/data', methods=['GET'])
def debug_data():
    """Debug endpoint to check data"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        
        # Total count
        cursor.execute("SELECT COUNT(*) as total FROM scams")
        total = cursor.fetchone()['total']
        
        # Count with coordinates
        cursor.execute("SELECT COUNT(*) as with_coords FROM scams WHERE latitude IS NOT NULL AND longitude IS NOT NULL")
        with_coords = cursor.fetchone()['with_coords']
        
        # Sample data
        cursor.execute("SELECT id, district, city, latitude, longitude FROM scams WHERE latitude IS NOT NULL LIMIT 5")
        sample_data = cursor.fetchall()
        
        # Districts count
        cursor.execute("SELECT COUNT(DISTINCT district) as district_count FROM scams")
        district_count = cursor.fetchone()['district_count']
        
        cursor.close()
        conn.close()
        
        # Convert sample data to serializable format
        serializable_sample_data = []
        for item in sample_data:
            serializable_sample_data.append({
                'id': int(item['id']),
                'district': str(item['district']),
                'city': str(item['city']),
                'latitude': float(item['latitude']) if item['latitude'] else None,
                'longitude': float(item['longitude']) if item['longitude'] else None
            })
        
        response_data = {
            'total_records': int(total),
            'records_with_coordinates': int(with_coords),
            'district_count': int(district_count),
            'sample_data': serializable_sample_data,
            'message': f'Database has {total} total records, {with_coords} with coordinates across {district_count} districts'
        }
        
        return jsonify(response_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    print("Initializing Scam Report System...")
    init_db()
    print("System ready! Access the application at: http://localhost:5000")
    print("Available clustering endpoints:")
    print("  - /api/clusters/dbscan")
    print("  - /api/clusters/kmeans?k=3")
    print("  - /api/analytics/hotspots")
    print("  - /api/debug/data (for troubleshooting)")
    app.run(debug=True, port=5000, host='0.0.0.0')