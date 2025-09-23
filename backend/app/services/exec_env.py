import subprocess, json, time, socket, requests
from dataclasses import dataclass
from typing import Optional

@dataclass
class EnvInfo:
    container_id: str
    address: str
    vnc_port: int
    mcp_bridge_port: int

def _find_free_port():
    s = socket.socket(); s.bind(("",0)); p = s.getsockname()[1]; s.close(); return p

def provision_exec_env(image:str="exec-env:local", network:str="automation_network") -> EnvInfo:
    """Provision a containerized execution environment with MCP bridge"""
    vnc_host = _find_free_port(); mcp_host = _find_free_port()
    
    cmd = [
        "docker","run","-d",
        "--network", network,
        "-p", f"{vnc_host}:5900", 
        "-p", f"{mcp_host}:7000",
        "--name", f"exec-env-{int(time.time())}",
        image
    ]
    
    try:
        cid = subprocess.check_output(cmd, text=True).strip()
        
        # Wait for container to be ready
        max_retries = 30
        for _ in range(max_retries):
            try:
                # Check if MCP bridge is responding on health endpoint
                health_response = requests.get(f"http://localhost:{mcp_host}/health", timeout=2)
                if health_response.status_code == 200:
                    break
            except requests.RequestException:
                pass
            time.sleep(1)
        else:
            raise Exception("Container failed to start within timeout")
            
        return EnvInfo(
            container_id=cid, 
            address="localhost",
            vnc_port=vnc_host, 
            mcp_bridge_port=mcp_host
        )
    except subprocess.CalledProcessError as e:
        raise Exception(f"Failed to provision exec environment: {e}")

def terminate_exec_env(container_id: str):
    """Terminate and remove the execution environment container"""
    try:
        subprocess.call(["docker","rm","-f",container_id])
    except Exception as e:
        print(f"Warning: Failed to terminate container {container_id}: {e}")

def get_exec_env_logs(container_id: str, service: Optional[str] = None) -> str:
    """Get logs from the execution environment container"""
    try:
        if service:
            # Get specific service logs (e.g., 'pw_mcp', 'appium', 'vnc')
            cmd = ["docker", "exec", container_id, "cat", f"/tmp/{service}.log"]
        else:
            # Get container logs
            cmd = ["docker", "logs", container_id]
        
        return subprocess.check_output(cmd, text=True, stderr=subprocess.STDOUT)
    except subprocess.CalledProcessError as e:
        return f"Error getting logs: {e}"