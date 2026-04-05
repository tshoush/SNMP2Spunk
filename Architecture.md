# System Architecture: Infoblox-to-Splunk SNMP Bridge

## Overview
This project architecture is decoupled from native Infoblox tools (like the Splunk Infoblox Add-On or the Infoblox Data Connector) to handle explicit Custom SNMP Enterprise OID scraping securely. It utilizes native OS capabilities on Edge nodes to bridge the pipeline without causing Python environment collisions on Splunk Universal Forwarders.

## Core Flow Architecture

### 1. Extraction (Edge Node Execution)
Unlike standard WAPI scraping which can miss highly specific cache/hit granular hardware metrics, SNMP natively provides `ibBindStat` and `ibSystem` queries natively built into the Infoblox core.
The `infoblox_metrics.py` (cli version) executes securely using the edge-node's OS tools (via `/usr/bin/snmpget`), making it completely agnostic of Python package dependencies like `pysnmp`.

Calculations like `dns_qps_estimated` and `dns_qps_peak` are handled via simple filesystem `state` mechanics maintained in `/tmp`.

### 2. Payload Structuring
The scripts output strict `_json` format natively accepted by Splunk. Inside the payload it statically embeds necessary mapping parameters like `sourcetype: "infoblox:snmp"`.

### 3. Splunk Ingestion (Forwarding)
Because Edge Nodes don't always run Splunk Server internally, the JSON streams to an intermediary `.log` file on disk. A local Splunk Universal Forwarder `[monitor://]` stanza consumes this JSON stream and relays it synchronously to the primary indexing tier in Splunk Cloud/Enterprise.
