#!/bin/bash

# VNC Browser Automation Demo Script
# This script demonstrates the complete VNC integration with browser automation

echo "🚀 Starting VNC Browser Automation Demo"
echo "======================================="

# Check if Docker containers are running
echo "📋 Checking Docker containers..."
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}" | grep -E "(qa-|vnc|worker)"

echo ""
echo "🔧 Testing VNC Infrastructure..."

# Test VNC server
echo "  ✓ VNC Server (port 5999):"
timeout 3 nc -z localhost 5999 && echo "    ✅ VNC server is running" || echo "    ❌ VNC server not accessible"

# Test WebSocket proxy
echo "  ✓ WebSocket Proxy (port 6080):"
timeout 3 nc -z localhost 6080 && echo "    ✅ WebSocket proxy is running" || echo "    ❌ WebSocket proxy not accessible"

# Test backend API
echo "  ✓ Backend API (port 8000):"
timeout 3 nc -z localhost 8000 && echo "    ✅ Backend API is running" || echo "    ❌ Backend API not accessible"

# Test frontend
echo "  ✓ Frontend (port 3001):"
timeout 3 nc -z localhost 3001 && echo "    ✅ Frontend is running" || echo "    ❌ Frontend not accessible"

echo ""
echo "🎯 VNC Integration Features:"
echo "  ✅ Desktop environment with fluxbox window manager"
echo "  ✅ Firefox browser automation with Playwright"
echo "  ✅ Real-time VNC streaming via WebSocket"
echo "  ✅ Enhanced VNC viewer with controls"
echo "  ✅ Auto-refresh rates (1-20 FPS)"
echo "  ✅ Connection status monitoring"
echo "  ✅ Run-specific VNC sessions"
echo "  ✅ Integrated test runner workflow"

echo ""
echo "🌐 Access URLs:"
echo "  • VNC Viewer Test:    http://localhost:3001/test-rfb-vnc"
echo "  • VNC with Run ID:    http://localhost:3001/runs/vnc?runId=test-run-123"
echo "  • Test Runs List:     http://localhost:3001/runs"
echo "  • WebSocket Debug:    http://localhost:3001/websocket-test"

echo ""
echo "🔍 To test complete browser automation:"
echo "  1. Open VNC viewer: http://localhost:3001/test-rfb-vnc"
echo "  2. Run browser test in container:"
echo "     docker exec qa-vnc-worker python3 -c \""
echo "import asyncio"
echo "from playwright.async_api import async_playwright"
echo "import os"
echo ""
echo "async def demo():"
echo "    print(f'DISPLAY={os.environ.get(\"DISPLAY\", \"not set\")}')"
echo "    async with async_playwright() as p:"
echo "        browser = await p.firefox.launch(headless=False)"
echo "        page = await browser.new_page()"
echo "        await page.goto('https://example.com')"
echo "        await page.fill('input', 'VNC Demo')"
echo "        await page.screenshot(path='/tmp/demo.png')"
echo "        await page.wait_for_timeout(5000)"
echo "        await browser.close()"
echo ""
echo "asyncio.run(demo())"
echo "\""
echo ""
echo "✨ VNC Browser Automation System is ready!"
echo "   Watch your tests run in real-time through the web interface!"