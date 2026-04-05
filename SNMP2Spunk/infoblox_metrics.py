#!/usr/bin/env python3
import subprocess
import json
import time
import sys
import os
import argparse

# MIB Dictionary: specific to UCD-SNMP (Hardware) and Infoblox Enterprise MIB 7779 (DNS)
METRICS = {
    "cpu_user_percent": ".1.3.6.1.4.1.2021.11.9.0",
    "cpu_system_percent": ".1.3.6.1.4.1.2021.11.10.0",
    "cpu_idle_percent": ".1.3.6.1.4.1.2021.11.11.0",
    "mem_total_real_kb": ".1.3.6.1.4.1.2021.4.5.0",
    "mem_avail_real_kb": ".1.3.6.1.4.1.2021.4.6.0",
    
    # 7779 = Infoblox Enterprise OID
    "dns_success": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.1.0",
    "dns_referral": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.2.0",
    "dns_nxrrset": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.3.0",
    "dns_nxdomain": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.4.0",
    "dns_recursion": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.5.0",
    "dns_failure": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.6.0",
}

def get_snmp_value(target, community, version, oid):
    """Executes OS native snmpget and cleanly extracts the returned numeric value."""
    try:
        cmd = ["snmpget", "-v", version, "-c", community, "-Oqv", "-t", "2", "-r", "1", target, oid]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if result.returncode == 0:
            val = result.stdout.strip().strip('"')
            if 'No Such Instance' in val or 'No Such Object' in val:
                return 0
            try:
                if '.' in val:
                    return float(val)
                return int(val)
            except ValueError:
                return 0
        return 0
    except FileNotFoundError:
        print(json.dumps({"error": "snmpget executable not found. Please run 'sudo apt-get install snmp' or equivalent."}), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        return 0

def load_state(state_file):
    """Load the previous run's counters for delta math."""
    if os.path.exists(state_file):
        try:
            with open(state_file, 'r') as f:
                return json.load(f)
        except Exception:
            return None
    return None

def save_state(state_file, state_data):
    """Save the current counters to disk for the next polling interval."""
    try:
        with open(state_file, 'w') as f:
            json.dump(state_data, f)
    except Exception as e:
        pass

def collect(target, community, version):
    """Gathers data, computes QPS, and emits JSON stdout."""
    current_time = time.time()
    state_file = f"/tmp/infoblox_snmp_state_{target}.json"
    
    payload = {
        "timestamp": int(current_time),
        "host": target,
        "sourcetype": "infoblox:snmp",
        "metrics": {}
    }
    
    # 1. Fetch raw SNMP counters
    for metric_name, oid in METRICS.items():
        val = get_snmp_value(target, community, version, oid)
        payload["metrics"][metric_name] = val
             
    # 2. Compute QPS and Peak QPS using local State File
    current_total_queries = (
        payload["metrics"].get("dns_success", 0) + 
        payload["metrics"].get("dns_referral", 0) + 
        payload["metrics"].get("dns_nxrrset", 0) + 
        payload["metrics"].get("dns_nxdomain", 0) +
        payload["metrics"].get("dns_failure", 0)
    )
    
    state = load_state(state_file)
    current_qps = 0.0
    peak_qps = 0.0
    
    if state and state.get("last_total_queries") is not None and state.get("last_timestamp"):
        delta_time = current_time - state["last_timestamp"]
        delta_queries = current_total_queries - state["last_total_queries"]
        
        # If counters reset, we skip this interval's math
        if delta_queries >= 0 and delta_time > 0:
            current_qps = round(delta_queries / delta_time, 2)
            
        peak_qps = state.get("peak_qps", 0.0)
        if current_qps > peak_qps:
            peak_qps = current_qps
            
    payload["metrics"]["dns_qps_estimated"] = current_qps
    payload["metrics"]["dns_qps_peak"] = peak_qps
    
    new_state = {
        "last_timestamp": current_time,
        "last_total_queries": current_total_queries,
        "peak_qps": peak_qps
    }
    save_state(state_file, new_state)

    # 3. Emit final structured JSON strictly to stdout
    print(json.dumps(payload))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gather Infoblox SNMP Metrics for Splunk (JSON format)")
    parser.add_argument("-t", "--target", type=str, required=True, help="Infoblox Appliance IP (e.g. 192.168.1.224)")
    parser.add_argument("-c", "--community", type=str, required=True, help="SNMP Community String (e.g. Public)")
    parser.add_argument("-v", "--snmp-version", type=str, default="2c", help="SNMP Version (Default: 2c)")
    
    args = parser.parse_args()
    collect(args.target, args.community, args.snmp_version)
