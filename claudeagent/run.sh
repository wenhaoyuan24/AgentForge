#!/bin/bash
# Quick start script for Claude Agent

cd "$(dirname "$0")"

# Check arguments
if [ $# -eq 0 ]; then
    echo "Usage: ./run.sh -p \"your prompt\""
    echo "       ./run.sh --web          # Start web server"
    exit 1
fi

# Check if --web flag is present
if [[ "$1" == "--web" ]] || [[ "$1" == "-w" ]]; then
    # Remove the --web flag from arguments
    shift

    # Default values
    HOST="0.0.0.0"
    PORT="9000"

    # Parse additional arguments
    while [[ $# -gt 0 ]]; do
        case $1 in
            --host)
                HOST="$2"
                shift 2
                ;;
            --port)
                PORT="$2"
                shift 2
                ;;
            *)
                shift
                ;;
        esac
    done

    # Run the web server
    echo "Starting Claude Agent Web Server..."
    echo "Server will be available at http://${HOST}:${PORT}"
    python3 webserver.py --host "$HOST" --port "$PORT"
else
    # Run the CLI
    python3 src/cli.py "$@"
fi
