#!/bin/bash
set -e

# Entrypoint script for QA Test Execution Service containers
# Handles API server, worker, and migration modes

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\0    echo "Starting x11vnc with noVNC-compatible configuration..."
    x11vnc -display :99 -forever -nopw -shared -rfbport 5900 \
           -o /var/log/x11vnc.log -bg;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}" >&2
}

warn() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

success() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

# Wait for database to be ready
wait_for_db() {
    log "Waiting for PostgreSQL to be ready..."
    
    max_attempts=30
    attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if python -c "
import psycopg2
from app.utils.config import get_settings
settings = get_settings()
try:
    conn = psycopg2.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        dbname=settings.pg_db,
        user=settings.pg_user,
        password=settings.pg_password
    )
    conn.close()
    print('Connected successfully')
    exit(0)
except Exception as e:
    print(f'Connection failed: {e}')
    exit(1)
" 2>/dev/null; then
            success "PostgreSQL is ready!"
            return 0
        fi
        
        log "PostgreSQL not ready (attempt $attempt/$max_attempts), waiting 2 seconds..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    error "PostgreSQL failed to become ready after $max_attempts attempts"
    exit 1
}

# Wait for Redis to be ready
wait_for_redis() {
    log "Waiting for Redis to be ready..."
    
    max_attempts=30
    attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if python -c "
import redis
from app.utils.config import get_settings
settings = get_settings()
try:
    r = redis.from_url(settings.redis_url)
    r.ping()
    print('Redis connected successfully')
    exit(0)
except Exception as e:
    print(f'Redis connection failed: {e}')
    exit(1)
" 2>/dev/null; then
            success "Redis is ready!"
            return 0
        fi
        
        log "Redis not ready (attempt $attempt/$max_attempts), waiting 2 seconds..."
        sleep 2
        attempt=$((attempt + 1))
    done
    
    error "Redis failed to become ready after $max_attempts attempts"
    exit 1
}

# Run database migrations
run_migrations() {
    log "Running database migrations..."
    
    # Handle multiple heads by upgrading to both heads
    if alembic upgrade heads; then
        success "Database migrations completed successfully"
    else
        error "Database migrations failed"
        exit 1
    fi
}

# Start API server
start_api() {
    log "Starting FastAPI server..."
    
    # Wait for dependencies
    wait_for_db
    wait_for_redis
    
    # Run migrations
    run_migrations
    
    # Set default values
    HOST=${API_HOST:-0.0.0.0}
    PORT=${API_PORT:-8000}
    WORKERS=${API_WORKERS:-1}
    
    log "Starting API server on $HOST:$PORT with $WORKERS workers"
    
    exec uvicorn app.main:app \
        --host $HOST \
        --port $PORT \
        --workers $WORKERS \
        --log-level info \
        --access-log
}

# Start RQ worker
start_worker() {
    log "Starting RQ worker..."
    
    # Cleanup function
    cleanup() {
        log "Shutting down worker..."
        [ -n "$WORKER_PID" ] && kill $WORKER_PID 2>/dev/null || true
        exit 0
    }
    
    # Set trap for cleanup
    trap cleanup SIGTERM SIGINT
    
    # Wait for dependencies
    wait_for_db
    wait_for_redis
    
    export PYTHONPATH=/app:$PYTHONPATH
    cd /app
    # Use hostname and process ID to make worker names unique
    WORKER_NAME="worker-$(hostname)-$$-$(date +%s)"
    log "Starting RQ worker '$WORKER_NAME' for queue 'default'"
    rq worker --url redis://redis:6379/0 --name "$WORKER_NAME" test_jobs default &
    WORKER_PID=$!
    log "Worker started with PID: $WORKER_PID"
    
    # Wait for the worker process
    wait
}

# Start VNC worker (worker with VNC support)
start_vnc_worker() {
    log "Starting VNC-enabled RQ worker..."
    
    # Clean up any stale X11 sockets and lock files
    log "Cleaning up stale X11 sockets and locks..."
    rm -f /tmp/.X11-unix/X99 2>/dev/null || true
    rm -f /tmp/.X99-lock 2>/dev/null || true
    
    # Kill any existing processes on display 99
    pkill -f "Xvfb :99" 2>/dev/null || true
    pkill -f "x11vnc.*:99" 2>/dev/null || true
    sleep 2
    
    # Start Xvfb for VNC
    log "Starting Xvfb virtual display..."
    Xvfb :99 -screen 0 1280x720x24 -ac +extension GLX &
    XVFB_PID=$!
    
    # Wait for Xvfb to start
    sleep 3
    
    # Verify Xvfb started successfully
    if ! ps -p $XVFB_PID > /dev/null; then
        error "Xvfb failed to start"
        return 1
    fi
    log "Xvfb started successfully with PID: $XVFB_PID"
    
    # Start x11vnc server
    log "Starting x11vnc with simplified configuration..."
    x11vnc -display :99 -forever -nopw -shared -rfbport 5900 \
           -o /var/log/x11vnc.log -bg
    VNC_PID=$!

    # Wait for VNC to start
    sleep 3

    # Verify VNC started successfully  
    if ! ps -p $VNC_PID > /dev/null; then
        error "x11vnc failed to start"
        return 1
    fi
    log "VNC server started successfully with PID: $VNC_PID"

    # Start websockify for WebSocket VNC connections
    log "Starting WebSocket proxy on port 6080..."
    # Create noVNC directory to prevent websockify error
    mkdir -p /usr/share/novnc
    websockify --daemon --web=/usr/share/novnc 6080 localhost:5900
    
    # Wait for websockify to start
    sleep 3

    # Verify websockify started successfully
    if ! pgrep -f "websockify.*6080" > /dev/null; then
        warn "websockify failed to start, VNC will only work with direct connections"
    else
        log "WebSocket proxy started successfully"
    fi

    # Set DISPLAY environment variable
    export DISPLAY=:99
    export PYTHONPATH=/app:$PYTHONPATH
    cd /app
    
    # Start Fluxbox window manager
    log "Starting Fluxbox window manager..."
    fluxbox -display :99 &
    FLUXBOX_PID=$!
    log "Fluxbox started with PID: $FLUXBOX_PID"
    
    # Wait for Fluxbox to start
    sleep 3
    
    # Start Chromium browser with debugging port
    log "Starting Chromium browser with debugging port..."
    chromium --no-sandbox --disable-gpu --disable-dev-shm-usage \
             --remote-debugging-port=9223 \
             --disable-features=VizDisplayCompositor \
             --user-data-dir=/tmp/chrome-user-data \
             --display=:99 \
             --no-first-run \
             --disable-default-apps \
             --start-fullscreen \
             --kiosk \
             --window-size=1280,720 \
             --window-position=0,0 \
             about:blank &
    CHROME_PID=$!
    log "Chromium started with PID: $CHROME_PID in fullscreen mode and debugging port 9223"
    
    # Wait for Chrome to start
    sleep 5
    
    # Start socat to proxy the debugging port to all interfaces
    log "Starting socat proxy for Chrome debugging port..."
    socat TCP-LISTEN:9222,fork,reuseaddr TCP:127.0.0.1:9223 &
    SOCAT_PID=$!
    log "Socat proxy started with PID: $SOCAT_PID (9222 -> 127.0.0.1:9223)"
    
    # Start RQ worker for VNC tasks
    log "Starting VNC worker..."
    WORKER_NAME="vnc-worker-$(hostname)-$$-$(date +%s)"
    log "Starting VNC worker '$WORKER_NAME' for queue 'vnc_jobs'"
    rq worker --url redis://redis:6379/0 --name "$WORKER_NAME" vnc_jobs default &
    VNC_WORKER_PID=$!
    log "VNC worker started with PID: $VNC_WORKER_PID"
    
    # Cleanup function
    cleanup() {
        log "Shutting down VNC services..."
        [ -n "$VNC_WORKER_PID" ] && kill $VNC_WORKER_PID 2>/dev/null || true
        [ -n "$SOCAT_PID" ] && kill $SOCAT_PID 2>/dev/null || true
        [ -n "$CHROME_PID" ] && kill $CHROME_PID 2>/dev/null || true
        [ -n "$FLUXBOX_PID" ] && kill $FLUXBOX_PID 2>/dev/null || true
        [ -n "$WEBSOCKIFY_PID" ] && kill $WEBSOCKIFY_PID 2>/dev/null || true
        [ -n "$VNC_PID" ] && kill $VNC_PID 2>/dev/null || true
        [ -n "$XVFB_PID" ] && kill $XVFB_PID 2>/dev/null || true
        exit 0
    }
    
    # Set trap for cleanup
    trap cleanup SIGTERM SIGINT
    
    # Wait for dependencies
    wait_for_db
    wait_for_redis
    
    # Wait for all background processes
    wait
}

# Start metrics collector (periodic system metrics)
start_metrics_collector() {
    log "Starting metrics collector..."
    
    # Wait for dependencies
    wait_for_db
    wait_for_redis
    
    log "Starting metrics collection loop..."
    
    # Run metrics collection every 60 seconds
    exec python -c "
import asyncio
import time
from app.core.telemetry import metrics_collector

async def collect_metrics_loop():
    while True:
        try:
            metric_ids = await metrics_collector.collect_system_metrics('system')
            print(f'Collected {len(metric_ids)} system metrics')
        except Exception as e:
            print(f'Failed to collect metrics: {e}')
        
        # Wait 60 seconds before next collection
        await asyncio.sleep(60)

if __name__ == '__main__':
    asyncio.run(collect_metrics_loop())
"
}

# Run migrations only
run_migrations_only() {
    log "Running database migrations only..."
    
    wait_for_db
    run_migrations
    
    success "Migrations completed. Container will exit."
}

# Show help
show_help() {
    echo "QA Test Execution Service Container Entrypoint"
    echo ""
    echo "Usage: $0 [COMMAND]"
    echo ""
    echo "Commands:"
    echo "  api           Start FastAPI server (default)"
    echo "  worker        Start RQ worker for background jobs"
    echo "  vnc-worker    Start RQ worker with VNC support"
    echo "  metrics-collector Start metrics collection service"
    echo "  migrate       Run database migrations only"
    echo "  help          Show this help message"
    echo ""
    echo "Environment Variables:"
    echo "  API_HOST      API server host (default: 0.0.0.0)"
    echo "  API_PORT      API server port (default: 8000)"
    echo "  API_WORKERS   Number of API workers (default: 1)"
    echo "  RQ_QUEUE_NAME RQ queue name (default: default)"
    echo "  RQ_WORKER_NAME RQ worker name (default: worker-hostname)"
    echo "  REDIS_URL     Redis connection URL"
}

# Main execution
COMMAND=${1:-api}

case $COMMAND in
    api)
        start_api
        ;;
    worker)
        start_worker
        ;;
    vnc-worker)
        start_vnc_worker
        ;;
    metrics-collector)
        start_metrics_collector
        ;;
    migrate)
        run_migrations_only
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        error "Unknown command: $COMMAND"
        show_help
        exit 1
        ;;
esac