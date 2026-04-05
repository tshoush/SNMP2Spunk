#!/usr/bin/env python3

import splunklib.client as client
import splunklib.results as results
import time
from datetime import datetime, timedelta
import argparse
import sys

def connect_to_splunk(host, port, username, password, scheme='https'):
    """
    Connect to Splunk instance
    """
    try:
        service = client.connect(
            host=host,
            port=port,
            username=username,
            password=password,
            scheme=scheme,
            verify=False  # Set to True in production with valid certificates
        )
        return service
    except Exception as e:
        print(f"Error connecting to Splunk: {e}")
        sys.exit(1)

def calculate_qps(service, index_name, earliest_time="-1h@h", latest_time="now"):
    """
    Calculate DNS queries per second from mi_dhcp index
    """
    # SPL query to get DNS queries per second
    query = f"""
    index="{index_name}" 
    sourcetype="mi_dhcp" 
    | timechart span=1s count as queries
    | streamstats count as total_queries
    | eval qps=queries
    """
    
    # Alternative approach for better QPS calculation
    query = f"""
    index="{index_name}" 
    sourcetype="mi_dhcp" 
    | timechart span=1s count as queries
    | where queries > 0
    | stats avg(queries) as avg_qps, max(queries) as max_qps, min(queries) as min_qps
    """
    
    try:
        # Execute search
        search_job = service.jobs.create(query, earliest_time=earliest_time, latest_time=latest_time)
        
        # Wait for job to complete
        while not search_job.is_done():
            time.sleep(1)
        
        # Get results
        result_reader = results.ResultsReader(search_job.results())
        
        qps_data = []
        for result in result_reader:
            if isinstance(result, dict):
                qps_data.append(result)
        
        return qps_data
        
    except Exception as e:
        print(f"Error executing search: {e}")
        return None

def main():
    parser = argparse.ArgumentParser(description='Calculate DNS QPS from Splunk mi_dhcp index')
    parser.add_argument('--host', required=True, help='Splunk host')
    parser.add_argument('--port', type=int, default=8089, help='Splunk port (default: 8089)')
    parser.add_argument('--username', required=True, help='Splunk username')
    parser.add_argument('--password', required=True, help='Splunk password')
    parser.add_argument('--index', default='mi_dhcp', help='Splunk index name (default: mi_dhcp)')
    parser.add_argument('--earliest', default='-1h@h', help='Earliest time for search (default: -1h@h)')
    parser.add_argument('--latest', default='now', help='Latest time for search (default: now)')
    parser.add_argument('--interval', choices=['1s', '1m', '1h'], default='1s', help='Time interval for QPS calculation')
    
    args = parser.parse_args()
    
    # Connect to Splunk
    service = connect_to_splunk(args.host, args.port, args.username, args.password)
    
    print(f"Connected to Splunk at {args.host}:{args.port}")
    
    # Calculate QPS
    print(f"Calculating QPS from index '{args.index}'...")
    qps_data = calculate_qps(service, args.index, args.earliest, args.latest)
    
    if qps_data:
        print("\nDNS Queries Per Second (QPS):")
        print("-" * 40)
        for data in qps_data:
            if 'avg_qps' in data:
                print(f"Average QPS: {data['avg_qps']}")
            if 'max_qps' in data:
                print(f"Maximum QPS: {data['max_qps']}")
            if 'min_qps' in data:
                print(f"Minimum QPS: {data['min_qps']}")
    else:
        print("No data returned from Splunk")

if __name__ == "__main__":
    main()
