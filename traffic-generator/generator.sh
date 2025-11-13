#!/bin/bash

# Traffic Generator Script
# Generates HTTP traffic and logs to simulate nginx access.log

LOG_FILE="/var/log/nginx/access.log"
TARGETS=("http://example.com" "http://httpbin.org/status/200" "http://httpbin.org/delay/1" "http://httpbin.org/status/404" "http://httpbin.org/status/500")

echo "========================================="
echo "Starting Virtual Lab Traffic Generator"
echo "========================================="
echo "Logging to: $LOG_FILE"
echo "Targets: ${TARGETS[@]}"

# Initialize log file
touch $LOG_FILE

# Function to generate random IP
generate_ip() {
    # Mix of internal and external IPs
    local ip_types=("192.168" "10.0" "172.16" "203.0" "8.8")
    local type="${ip_types[$((RANDOM % ${#ip_types[@]}))]}"
    echo "${type}.$((RANDOM % 256)).$((RANDOM % 256))"
}

# Function to generate user agent
generate_user_agent() {
    local agents=(
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        "curl/7.68.0"
        "wget/1.20.3"
        "python-requests/2.25.1"
    )
    echo "${agents[$((RANDOM % ${#agents[@]}))]}"
}

# Function to generate request path
generate_path() {
    local normal_paths=("/" "/index.html" "/about" "/api/status" "/health" "/login" "/dashboard" "/static/css/style.css")
    local suspicious_paths=("/admin" "/wp-admin" "/phpmyadmin" "/.env" "/config.php" "/api/v1/exploit" "/../../../etc/passwd")
    
    # 70% normal, 30% suspicious
    if [ $((RANDOM % 100)) -lt 70 ]; then
        echo "${normal_paths[$((RANDOM % ${#normal_paths[@]}))]}"
    else
        echo "${suspicious_paths[$((RANDOM % ${#suspicious_paths[@]}))]}"
    fi
}

# Function to generate log entry
generate_log() {
    local ip=$(generate_ip)
    local timestamp=$(date '+%d/%b/%Y:%H:%M:%S %z')
    local method_choices=("GET" "POST" "PUT" "DELETE")
    local method="${method_choices[$((RANDOM % ${#method_choices[@]}))]}"
    local path=$(generate_path)
    local protocol="HTTP/1.1"
    
    # Status codes based on path
    local status
    if [[ $path == *"admin"* ]] || [[ $path == *"wp-"* ]] || [[ $path == *"php"* ]]; then
        local suspicious_status=(404 403 500)
        status="${suspicious_status[$((RANDOM % ${#suspicious_status[@]}))]}"
    else
        local normal_status=(200 200 200 200 304 301)
        status="${normal_status[$((RANDOM % ${#normal_status[@]}))]}"
    fi
    
    local bytes=$((RANDOM % 5000 + 100))
    local response_time="0.$((RANDOM % 999))"
    local user_agent=$(generate_user_agent)
    local referrer="-"
    
    # Add some referrers occasionally
    if [ $((RANDOM % 10)) -eq 0 ]; then
        referrer="https://google.com/search?q=test"
    fi
    
    # CLF format log entry
    echo "$ip - - [$timestamp] \"$method $path $protocol\" $status $bytes \"$referrer\" \"$user_agent\" rt=$response_time" >> $LOG_FILE
}

# Main loop - generate traffic every 0.5s
counter=0
while true; do
    generate_log
    counter=$((counter + 1))
    
    # Log stats every 100 requests
    if [ $((counter % 100)) -eq 0 ]; then
        echo "Generated $counter log entries..."
    fi
    
    sleep 0.5
done
