#!/usr/bin/env python3
import subprocess
import json
import time
import sys
import os

# -------------------------------------------------------------
# Configuration
# -------------------------------------------------------------
# Splunk Scripted Inputs extract variables naturally from inputs.conf 'passEnv' block
# without requiring complex Python command line parsing
INFOBLOX_TARGET = os.environ.get("INFOBLOX_TARGET", "192.168.1.224")
COMMUNITY = os.environ.get("SNMP_COMMUNITY", "Public")
SNMP_VERSION = os.environ.get("SNMP_VERSION", "2c")
STATE_FILE = f"/tmp/infoblox_snmp_state_{INFOBLOX_TARGET}.json"

METRICS = {
    "cpu_user_percent": ".1.3.6.1.4.1.2021.11.9.0",
    "cpu_system_percent": ".1.3.6.1.4.1.2021.11.10.0",
    "cpu_idle_percent": ".1.3.6.1.4.1.2021.11.11.0",
    "mem_total_real_kb": ".1.3.6.1.4.1.2021.4.5.0",
    "mem_avail_real_kb": ".1.3.6.1.4.1.2021.4.6.0",
    "dns_success": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.1.0",
    "dns_referral": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.2.0",
    "dns_nxrrset": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.3.0",
    "dns_nxdomain": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.4.0",
    "dns_recursion": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.5.0",
    "dns_failure": ".1.3.6.1.4.1.7779.3.1.1.2.1.8.1.6.0",
}

def get_snmp_value(oid):
    try:
        cmd = ["snmpget", "-v", SNMP_VERSION, "-c", COMMUNITY, "-Oqv", "-t", "2", "-r", "1", INFOBLOX_TARGET, oid]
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
    except Exception:
        return 0

def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, 'r') as f:
                return json.load(f)
        except Exception:
            return None
    return None

def save_state(state_data):
    try:
        with open(STATE_FILE, 'w') as f:
            json.dump(state_data, f)
    except Exception:
        pass

def collect():
    current_time = time.time()
    payload = {
        "timestamp": int(current_time),
        "host": INFOBLOX_TARGET,
        "sourcetype": "infoblox:snmp",
        "metrics": {}
    }
    
    for metric_name, oid in METRICS.items():
        val = get_snmp_value(oid)
        payload["metrics"][metric_name] = val
             
    current_total_queries = (
        payload["metrics"].get("dns_success", 0) + 
        payload["metrics"].get("dns_referral", 0) + 
        payload["metrics"].get("dns_nxrrset", 0) + 
        payload["metrics"].get("dns_nxdomain", 0) +
        payload["metrics"].get("dns_failure", 0)
    )
    
    state = load_state()
    current_qps = 0.0
    peak_qps = 0.0
    
    if state and state.get("last_total_queries") is not None and state.get("last_timestamp"):
        delta_time = current_time - state["last_timestamp"]
        delta_queries = current_total_queries - state["last_total_queries"]
        if delta_queries >= 0 and delta_time > 0:
            current_qps = round(delta_queries / delta_time, 2)
        peak_qps = state.get("peak_qps", 0.0)
        if current_qps > peak_qps:
            peak_qps = current_qps
            
    payload["metrics"]["dns_qps_estimated"] = current_qps
    payload["metrics"]["dns_qps_peak"] = peak_qps
    
    save_state({
        "last_timestamp": current_time,
        "last_total_queries": current_total_queries,
        "peak_qps": peak_qps
    })

    print(json.dumps(payload))

if __name__ == "__main__":
    if not os.environ.get("SPLUNK_HOME") and not os.environ.get("INFOBLOX_TARGET"):
        print(json.dumps({"error": "Warning: Environment variables like INFOBLOX_TARGET not detected. Ensure inputs.conf is configured correctly."}), file=sys.stderr)
    collect()
