# Quick Start: Infoblox SNMP Splunk Integration

## Prerequisites
- **snmp client** natively installed on your OS:
  - Ubuntu/Debian/WSL: `sudo apt-get install snmp`
  - RedHat/CentOS: `sudo yum install net-snmp-utils`
- **Python 3+**

## Standalone Execution (Local / Cron)
Use this method if you do **not** have direct file-level access to the Splunk infrastructure (e.g., you rely on the Infoblox Data Connector or forwarders).

```bash
cd SNMP2Spunk/
python3 infoblox_metrics.py --target 192.168.1.224 --community Public --snmp-version 2c
```

**To Deploy Automatically via CronJob:**
Route the stdout JSON payloads to a `.log` file that your Universal Forwarder is already tailing:
```bash
* * * * * /path/to/SNMP2Spunk/infoblox_metrics.py --target 192.168.1.224 --community Public >> /var/log/infoblox_snmp.log
```

## Native Splunk Deployment (Scripted Input)
Use this method if your Splunk Administrators **do** allow Scripted Inputs directly on the Forwarders/Indexers.

1. Copy `infoblox_scripted_input.py` to `$SPLUNK_HOME/etc/apps/my_app/bin/`.
2. Copy `inputs.conf` to `$SPLUNK_HOME/etc/apps/my_app/local/`.
3. Restart Splunk. 

Splunk natively pipes the variables `INFOBLOX_TARGET` and `SNMP_COMMUNITY` directly into the environment without command-line parsers!
