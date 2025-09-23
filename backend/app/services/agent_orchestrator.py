import json
from typing import Any, Dict, List, Optional
from app.services.llm_client import GroqClient
from app.services.mcp_client import get_mcp_client_for_service, SuperGatewayClient


import json
from typing import Any, Dict, List, Optional
from app.services.llm_client import GroqClient
from app.services.mcp_client import get_mcp_client_for_service, SuperGatewayClient


def build_tool_reference(tools: List[Dict[str, Any]]) -> str:
    """Build a comprehensive tool reference dynamically from actual MCP tools"""
    
    if not tools:
        return "No tools available."
    
    tool_refs = []
    for tool in tools:
        name = tool.get("name", "unknown")
        description = tool.get("description", "No description available")
        
        # Extract input schema if available
        input_schema = tool.get("inputSchema", {})
        properties = input_schema.get("properties", {})
        required = input_schema.get("required", [])
        
        tool_ref = f"**{name}**: {description}"
        
        if properties:
            param_details = []
            for param_name, param_info in properties.items():
                param_type = param_info.get("type", "unknown")
                param_desc = param_info.get("description", "")
                is_required = param_name in required
                
                param_detail = f"  - {param_name} ({param_type})" + ("*" if is_required else "")
                if param_desc:
                    param_detail += f": {param_desc}"
                param_details.append(param_detail)
            
            if param_details:
                tool_ref += "\n" + "\n".join(param_details)
        
        tool_refs.append(tool_ref)
    
    return f"""
AVAILABLE TOOLS ({len(tools)} total):

{chr(10).join(tool_refs)}

INSTRUCTIONS:
- Use browser_snapshot first to see page elements with [ref=eXX] references  
- For clicks/types, use the exact ref from the snapshot (e.g., "ref": "e42")
- Return JSON with "service": "playwright" and "steps": [array of actions]
- Each step: {{"action": "tool_name", "params": {{...}}}}

EXAMPLE:
{{"service": "playwright", "steps": [{{"action": "browser_snapshot", "params": {{}}}}, {{"action": "browser_click", "params": {{"ref": "e42"}}}}]}}
"""


SYSTEM_PROMPT = (
    "You are an expert automation planner for Playwright MCP tools. Your job is to convert user instructions "
    "into precise, executable tool calls.\n\n"
    
    "🎯 CORE STRATEGY:\n"
    "1. For navigation: Use browser_navigate with url parameter\n"
    "2. For interactions: ALWAYS start with browser_snapshot to get element references\n"
    "3. Use the [ref=eXX] values from snapshot results in subsequent actions\n"
    "4. For typing: Use browser_type with element, ref, and text parameters\n"
    "5. For clicking: Use browser_click with element and ref parameters\n"
    "6. Include ALL required parameters as specified in tool descriptions\n\n"
    
    "🔍 CRITICAL PARAMETER REQUIREMENTS:\n"
    "- browser_type: MUST include 'text' parameter with the actual text to type\n"
    "  Example: {\"action\": \"browser_type\", \"params\": {\"element\": \"search box\", \"ref\": \"eXX\", \"text\": \"hello world\"}}\n"
    "- browser_click: MUST include 'element' and 'ref' parameters\n"
    "- browser_navigate: MUST include 'url' parameter with full URL\n"
    "- All actions requiring elements: MUST include 'element' (description) and 'ref' (placeholder)\n\n"
    
    "📋 RESPONSE FORMAT (strict JSON):\n"
    "{\n"
    "  \"service\": \"playwright\",\n"
    "  \"steps\": [\n"
    "    {\"action\": \"<tool_name>\", \"params\": {/* ALL required parameters */}}\n"
    "  ]\n"
    "}\n\n"
    
    "⚠️ CRITICAL: \n"
    "- NEVER omit the 'text' parameter in browser_type actions\n"
    "- Extract the exact text to type from the user instruction\n"
    "- Use 'ref': 'eXX' as placeholder for element references\n\n"
)


async def plan_with_llm(goal: str, available_tools: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Enhanced planning with intelligent tool parameter understanding"""
    
    # Debug: Show actual tools available
    print(f"🔧 Available MCP tools: {len(available_tools)}")
    for tool in available_tools:
        print(f"  - {tool.get('name', 'unknown')}: {tool.get('description', 'no description')}")
    
    # Build comprehensive tool reference
    tool_reference = build_tool_reference(available_tools)
    
    # Extract tool names for context
    tool_names = ", ".join(sorted(t.get("name", "") for t in available_tools))
    
    user_prompt = (
        f"{tool_reference}\n"
        f"USER GOAL: {goal}\n\n"
        f"Available tools: {tool_names}\n\n"
        f"Plan the exact steps needed, following the rules above. "
        f"Remember: for click/type operations, start with browser_snapshot to get element references."
    )
    
    client = GroqClient()
    try:
        content = await client.chat([
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ], temperature=0.1, max_tokens=2000)
        
        # Parse JSON; if fenced, strip code fences and extract only JSON
        text = content.strip()
        print(f"🧠 LLM Raw response: {text}")
        
        # Handle Qwen model's <think> tags
        if "<think>" in text and "</think>" in text:
            # Extract everything after </think>
            think_end = text.find("</think>")
            text = text[think_end + 8:].strip()
            print(f"🧠 After removing think tags: {text}")
        
        if "```json" in text or "```" in text:
            # Extract JSON from code blocks
            lines = text.splitlines()
            json_lines = []
            in_json_block = False
            
            for line in lines:
                if line.strip().startswith("```json") or (line.strip() == "```" and not in_json_block):
                    in_json_block = True
                    continue
                elif line.strip() == "```" and in_json_block:
                    break
                elif in_json_block:
                    json_lines.append(line)
            
            text = "\n".join(json_lines).strip()
        
        # Extract just the JSON object if there's extra text
        if "{" in text and "}" in text:
            start = text.find("{")
            end = text.rfind("}") + 1
            text = text[start:end]
            print(f"🧠 After extracting JSON: {repr(text[:200])}...")  # Debug output
        
        # Try to parse JSON immediately after extraction, before character cleaning
        try:
            plan = json.loads(text)
            print("✅ JSON parsed successfully after extraction!")
            # If successful, skip all the character cleaning and return
            if not isinstance(plan, dict) or "steps" not in plan:
                raise ValueError("Invalid plan format from LLM")
            
            # Debug logging
            print(f"🧠 LLM Goal: {goal}")
            print(f"🧠 LLM Plan: {json.dumps(plan, indent=2)}")
            
            return plan
        except json.JSONDecodeError as e:
            print(f"❌ JSON decode error before cleaning: {e}")
            # Continue with character cleaning as fallback
        
        # First, remove all control characters (except newlines and tabs initially)
        # Control characters are ASCII 0-31 except \t (9), \n (10), \r (13)
        import re
        
        # Step 1: Remove newlines that appear inside JSON string values (common LLM issue)
        # More aggressive approach: find all quoted strings and remove newlines within them
        def fix_newlines_in_strings(match):
            content = match.group(1)
            # Remove all newlines within the quoted string
            return '"' + content.replace('\n', '').replace('\r', '') + '"'
        
        text = re.sub(r'"([^"]*?[\n\r][^"]*?)"', fix_newlines_in_strings, text)
        
        # Step 2: Remove ALL control characters except basic whitespace
        # This is more aggressive - only keep printable ASCII + basic whitespace
        def is_safe_char(char):
            code = ord(char)
            # Keep: space (32), printable ASCII (33-126), tab (9), newline (10), carriage return (13)
            return code >= 32 or char in '\t\n\r'
        
        text = ''.join(char if is_safe_char(char) else ' ' for char in text)
        
        # Step 3: Remove any remaining problematic characters that might cause JSON issues
        # Remove null bytes, form feeds, vertical tabs, etc.
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', ' ', text)
        
        # Remove any JSON comments (// comments) AND fix line breaks in strings
        lines = text.splitlines()
        clean_lines = []
        in_string = False
        quote_char = None
        
        for line in lines:
            # Remove any remaining control characters from each line
            line = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', line)
            # Remove // comments but preserve the line structure
            if "//" in line and not in_string:
                line = line[:line.index("//")].rstrip()
            
            # Handle line breaks inside JSON strings (common LLM issue)
            # This is a simple heuristic - could be improved
            if line.strip() and not line.strip().endswith(',') and not line.strip().endswith('{') and not line.strip().endswith('['):
                # If line doesn't end with proper JSON punctuation, might be broken string
                if not any(c in line for c in '{}[]'):
                    # Likely a continuation line - merge with previous
                    if clean_lines:
                        clean_lines[-1] = clean_lines[-1].rstrip() + line.strip()
                        continue
            
            clean_lines.append(line)
        
        text = "\n".join(clean_lines)
        
        try:
            plan = json.loads(text)
            print("✅ JSON parsed successfully on first attempt!")
        except json.JSONDecodeError as e:
            print(f"❌ JSON decode error: {e}")
            print(f"❌ Problem text length: {len(text)}")
            print(f"❌ Problem text repr: {repr(text[:500])}...")  # Limit to first 500 chars
            
            # Show character codes around the error position if available
            try:
                error_pos = getattr(e, 'pos', None)
                if error_pos and error_pos < len(text):
                    start = max(0, error_pos - 20)
                    end = min(len(text), error_pos + 20)
                    context = text[start:end]
                    print(f"❌ Error context: {repr(context)}")
                    print(f"❌ Character codes around error: {[ord(c) for c in context]}")
                    
                    # Check for any remaining control characters
                    control_chars = [c for c in context if ord(c) < 32 and c not in '\t\n\r']
                    if control_chars:
                        print(f"❌ Found control characters: {[ord(c) for c in control_chars]}")
            except Exception as debug_error:
                print(f"❌ Debug error: {debug_error}")
                pass
            
            # Try to fix common JSON formatting issues
            print("⚠️ Attempting to fix JSON formatting...")
            
            # Remove all extra whitespace and newlines, fix common issues
            import re
            
            # First pass: Remove any remaining control characters aggressively
            fixed_text = ''.join(char if ord(char) >= 32 or char in ' \t\n\r' else ' ' for char in text)
            
            # Second pass: Remove any Unicode control characters (U+0080 to U+009F)
            fixed_text = re.sub(r'[\u0080-\u009f]', ' ', fixed_text)
            
            # Third pass: Compress whitespace but preserve structure carefully
            # Don't just compress all whitespace - preserve JSON structure
            lines = fixed_text.split('\n')
            cleaned_lines = []
            for line in lines:
                # Clean each line but preserve basic structure
                line = line.strip()
                if line:
                    cleaned_lines.append(line)
            
            # Rejoin and then do selective compression
            fixed_text = ' '.join(cleaned_lines)
            
            # Only compress excessive spaces, not structural ones
            fixed_text = re.sub(r' {2,}', ' ', fixed_text)  # Replace multiple spaces with single space
            fixed_text = fixed_text.replace('{ ', '{').replace(' }', '}')
            fixed_text = fixed_text.replace('[ ', '[').replace(' ]', ']')
            fixed_text = fixed_text.replace(', }', '}').replace(',}', '}')
            
            # Fourth pass: Remove any non-printable characters except basic whitespace
            fixed_text = re.sub(r'[^\x20-\x7E\s]', '', fixed_text)
            
            # Fifth pass: Fix common JSON structure issues
            # Fix truncated URLs - but try to preserve the original intent if possible
            # Store the original goal to use as fallback
            fallback_url = "https://example.com"  # Default safe URL
            
            # Extract domain from goal using more comprehensive matching
            import re as re_module
            domain_patterns = [
                r'(?:navigate to|go to|visit|open)\s+(?:https?://)?(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'(?:https?://)?(?:www\.)?([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
                r'([a-zA-Z0-9.-]+\.(?:com|org|net|edu|gov|io|co\.uk|de|fr|jp|cn))'
            ]
            
            extracted_domain = None
            goal_lower = goal.lower()
            
            for pattern in domain_patterns:
                match = re_module.search(pattern, goal_lower)
                if match:
                    extracted_domain = match.group(1)
                    break
            
            if extracted_domain:
                # Clean up the domain and create proper URL
                domain = extracted_domain.strip()
                if not domain.startswith('http'):
                    fallback_url = f"https://{domain}"
                else:
                    fallback_url = domain
            elif "google.com" in goal_lower or "google" in goal_lower:
                fallback_url = "https://google.com"
            elif "github.com" in goal_lower or "github" in goal_lower:
                fallback_url = "https://github.com"
            
            # Fix malformed URLs in JSON - be more aggressive with repair
            fixed_text = re.sub(r'"url":\s*"https?:[^"]*"[^}]*', f'"url": "{fallback_url}"', fixed_text)
            fixed_text = re.sub(r'"https?:\s*\}\}', f'"{fallback_url}"{{}}', fixed_text)
            fixed_text = re.sub(r'"https?:\s*\}', f'"{fallback_url}"}}', fixed_text)
            fixed_text = re.sub(r'"http:\s*\}\}', f'"{fallback_url}"{{}}', fixed_text)
            fixed_text = re.sub(r'"http:\s*\}', f'"{fallback_url}"}}', fixed_text)
            
            # Fix any remaining malformed JSON patterns
            fixed_text = re.sub(r'\}\}\s*,', '},', fixed_text)  # Fix double braces followed by comma
            fixed_text = re.sub(r'\}\}(?!\s*[,\]\}])', '}', fixed_text)  # Fix double closing braces not followed by valid JSON
            
            # Fix missing closing braces in nested objects
            # Pattern: "params": {, -> "params": {}}, 
            fixed_text = re.sub(r'"params":\s*\{\s*,', '"params": {},', fixed_text)
            fixed_text = re.sub(r'\}\s*,\s*\{', '}, {', fixed_text)  # Fix missing braces between objects
            
            # Fix extra trailing braces in params objects
            fixed_text = re.sub(r',\s*\}\s*\}\s*\]', '}}]', fixed_text)
            fixed_text = re.sub(r',\s*\}\s*\}\s*\}', '}}', fixed_text)
            
            # Final cleanup - ensure proper JSON structure
            fixed_text = re.sub(r'\{\s*\}', '{}', fixed_text)  # Clean empty objects
            fixed_text = re.sub(r'\[\s*\]', '[]', fixed_text)  # Clean empty arrays
            
            try:
                plan = json.loads(fixed_text)
                print("✅ JSON fixed successfully!")
            except json.JSONDecodeError as e2:
                print(f"❌ Still failed after fixing: {e2}")
                print(f"❌ Fixed text: {fixed_text}")
                
                # Last resort: Use LLM JSON Repair Agent
                print("🤖 Calling JSON Repair Agent...")
                try:
                    repaired_json = await repair_json_with_llm(fixed_text)
                    plan = json.loads(repaired_json)
                    print("✅ JSON repaired successfully by LLM agent!")
                except Exception as repair_error:
                    print(f"❌ JSON Repair Agent also failed: {repair_error}")
                    raise ValueError(f"Invalid JSON from LLM: {e}")
            
        if not isinstance(plan, dict) or "steps" not in plan:
            raise ValueError("Invalid plan format from LLM")
        
        # Debug logging
        print(f"🧠 LLM Goal: {goal}")
        print(f"🧠 LLM Plan: {json.dumps(plan, indent=2)}")
        
        return plan
    finally:
        await client.aclose()


async def repair_json_with_llm(broken_json: str) -> str:
    """Use a dedicated LLM agent to repair broken JSON"""
    
    prompt = f"""You are a JSON repair specialist. Your only job is to fix broken JSON and return valid JSON.

BROKEN JSON:
{broken_json}

RULES:
1. Return ONLY valid JSON - no explanations, no markdown, no extra text
2. Preserve the original structure and meaning
3. Fix syntax errors like missing braces, commas, quotes
4. Ensure all strings are properly quoted
5. Fix malformed URLs by preserving the user's intent from the original goal
6. Remove any control characters or invalid characters
7. The JSON must be parseable by Python's json.loads()

REQUIRED FORMAT:
The response must be a valid JSON object with "service" and "steps" properties.

FIXED JSON:"""

    client = GroqClient()
    try:
        messages = [
            {
                "role": "user",
                "content": prompt
            }
        ]
        response = await client.chat(messages=messages, max_tokens=1000)
        
        # Extract just the JSON from the response
        response = response.strip()
        
        # Remove markdown code blocks if present
        if "```" in response:
            lines = response.split('\n')
            json_lines = []
            in_code_block = False
            
            for line in lines:
                if line.strip().startswith('```'):
                    in_code_block = not in_code_block
                    continue
                elif in_code_block:
                    json_lines.append(line)
            
            response = '\n'.join(json_lines).strip()
        
        # Extract JSON object if there's extra text
        if "{" in response and "}" in response:
            start = response.find("{")
            end = response.rfind("}") + 1
            response = response[start:end]
        
        return response
        
    finally:
        await client.aclose()


def extract_element_refs(snapshot_result: Dict[str, Any]) -> Dict[str, str]:
    """Extract element references from browser_snapshot result"""
    refs = {}
    
    try:
        content = snapshot_result.get("content", [])
        if content and len(content) > 0:
            text_content = content[0].get("text", "")
            
            # Extract [ref=eXX] patterns and associated descriptions
            import re
            lines = text_content.split('\n')
            
            print(f"🔍 Processing {len(lines)} lines for element references...")
            
            for line in lines:
                # Look for patterns like: - button "Search" [ref=e42] [cursor=pointer]:
                ref_match = re.search(r'\[ref=([^]]+)\]', line)
                if ref_match:
                    ref = ref_match.group(1)
                    
                    # Extract element description (text between quotes)
                    if '"' in line:
                        desc_match = re.search(r'"([^"]+)"', line)
                        if desc_match:
                            description = desc_match.group(1).lower()
                            refs[description] = ref
                            print(f"📋 Found element: '{description}' -> {ref}")
                            
                            # Also store by keywords from description
                            keywords = description.split()
                            for keyword in keywords:
                                if len(keyword) > 2:  # Avoid short words
                                    refs[keyword] = ref
                                    print(f"🔑 Added keyword: '{keyword}' -> {ref}")
                    
                    # Extract by element type patterns
                    element_patterns = [
                        (r'button\s+"([^"]*)"', 'button'),
                        (r'link\s+"([^"]*)"', 'link'), 
                        (r'combobox\s+"([^"]*)"', 'combobox'),
                        (r'combobox\s+"([^"]*)"', 'search'),
                        (r'textbox\s+"([^"]*)"', 'input'),
                        (r'input\s+"([^"]*)"', 'input')
                    ]
                    
                    for pattern, elem_type in element_patterns:
                        match = re.search(pattern, line, re.IGNORECASE)
                        if match:
                            refs[elem_type] = ref
                            print(f"🎯 Added element type: '{elem_type}' -> {ref}")
                            # Also store specific element names
                            element_name = match.group(1).lower()
                            if element_name:
                                refs[element_name] = ref
                                print(f"📌 Added element name: '{element_name}' -> {ref}")
            
            print(f"✅ Total element references extracted: {len(refs)}")
            print(f"📊 Reference map: {refs}")
                            
    except Exception as e:
        print(f"Error extracting refs: {e}")
    
    return refs


def smart_ref_substitution(steps: List[Dict[str, Any]], snapshot_refs: Dict[str, str]) -> List[Dict[str, Any]]:
    """Intelligently substitute element references in steps based on snapshot"""
    
    enhanced_steps = []
    print(f"🔧 Smart reference substitution with {len(snapshot_refs)} refs available")
    
    for step in steps:
        action = step.get("action")
        params = step.get("params", {}).copy()
        
        # For actions that need element references
        if action in ["browser_click", "browser_type", "browser_hover", "browser_select_option"]:
            element_desc = params.get("element", "").lower()
            print(f"🎯 Processing {action} for element: '{element_desc}'")
            
            # Priority-based matching for different element types
            best_ref = None
            
            # For typing operations, prioritize input-like elements
            if action == "browser_type":
                priority_order = [
                    "search", "combobox", "input", "textbox", "textarea"
                ]
                for priority_elem in priority_order:
                    if priority_elem in snapshot_refs:
                        best_ref = snapshot_refs[priority_elem]
                        print(f"✅ Type match found: '{priority_elem}' -> {best_ref}")
                        break
            
            # For clicking operations, try to match by description first
            elif action == "browser_click":
                print(f"🎯 Processing browser_click for element: '{element_desc}'")
                
                # First try exact phrase match
                if element_desc in snapshot_refs:
                    best_ref = snapshot_refs[element_desc]
                    print(f"✅ Exact phrase match found: '{element_desc}' -> {best_ref}")
                
                # Then try specific phrase combinations (prioritize exact text matches)
                if not best_ref:
                    element_lower = element_desc.lower()
                    # For "log in link", try "log in" first since "link" is too generic
                    if "log in" in element_lower and "log in" in snapshot_refs:
                        best_ref = snapshot_refs["log in"]
                        print(f"✅ Priority phrase match found: 'log in' from '{element_desc}' -> {best_ref}")
                    # For other specific combinations, add similar logic
                    elif "sign up" in element_lower and "sign up" in snapshot_refs:
                        best_ref = snapshot_refs["sign up"] 
                        print(f"✅ Priority phrase match found: 'sign up' from '{element_desc}' -> {best_ref}")
                    elif "contact sales" in element_lower and "contact sales" in snapshot_refs:
                        best_ref = snapshot_refs["contact sales"]
                        print(f"✅ Priority phrase match found: 'contact sales' from '{element_desc}' -> {best_ref}")
                    elif "get started" in element_lower and "get started" in snapshot_refs:
                        best_ref = snapshot_refs["get started"]
                        print(f"✅ Priority phrase match found: 'get started' from '{element_desc}' -> {best_ref}")
                
                # Then try exact substring matching (find keys that contain the entire description)
                if not best_ref:
                    for desc, ref in snapshot_refs.items():
                        # Only match if the description is meaningful (longer than generic terms)
                        if len(desc) > 4 and (element_desc.lower() in desc.lower() or desc.lower() in element_desc.lower()):
                            best_ref = ref
                            print(f"✅ Substring match found: '{desc}' contains/matches '{element_desc}' -> {best_ref}")
                            break
                
                # Then try exact word matches from element description (longer words first)
                if not best_ref:
                    words = sorted(element_desc.split(), key=len, reverse=True)  # Longest words first
                    for word in words:
                        if word in snapshot_refs and len(word) > 4:  # Avoid short words like "in", "on", "link"
                            best_ref = snapshot_refs[word]
                            print(f"✅ Click word match found: '{word}' -> {best_ref}")
                            break
                
                # If no word match, try element type matching
                if not best_ref:
                    if "button" in element_desc:
                        for desc, ref in snapshot_refs.items():
                            if "button" in desc or desc == "button":
                                best_ref = ref
                                print(f"✅ Button type match found: '{desc}' -> {best_ref}")
                                break
                    elif "link" in element_desc:
                        for desc, ref in snapshot_refs.items():
                            if "link" in desc or desc == "link":
                                best_ref = ref
                                print(f"✅ Link type match found: '{desc}' -> {best_ref}")
                                break
            
            # General fallback: try partial text matching
            if not best_ref:
                print(f"🔍 Trying partial text matching for: '{element_desc}'")
                for desc, ref in snapshot_refs.items():
                    # Look for overlapping words
                    desc_words = set(desc.split())
                    element_words = set(element_desc.split())
                    overlap = desc_words.intersection(element_words)
                    if overlap:
                        best_ref = ref
                        print(f"✅ Partial match found: overlap={overlap}, '{desc}' -> {best_ref}")
                        break
            
            # Update ref if found, otherwise remove placeholder
            if best_ref:
                params["ref"] = best_ref
                print(f"🎉 Final ref assignment: {action} -> {best_ref}")
            elif params.get("ref") == "eXX":
                # Remove placeholder if no match found
                del params["ref"]
                print(f"❌ No ref match found for '{element_desc}', removed placeholder")
        
        enhanced_steps.append({"action": action, "params": params})
    
    return enhanced_steps


async def execute_plan(plan: Dict[str, Any]) -> Dict[str, Any]:
    """Execute plan with intelligent element reference handling"""
    service = plan.get("service", "playwright")
    steps: List[Dict[str, Any]] = plan.get("steps", [])
    client: SuperGatewayClient = get_mcp_client_for_service(service)
    run_events: List[Dict[str, Any]] = []
    snapshot_refs: Dict[str, str] = {}
    
    try:
        # init and validate tools
        await client.initialize()
        await client.list_tools()
        
        for idx, step in enumerate(steps, 1):
            action = step.get("action")
            params = step.get("params", {})
            
            ev = {"ordinal": idx, "action": action, "params": params, "status": "RUNNING"}
            run_events.append(ev)
            
            try:
                result = await client.call_tool(action, params)
                
                # Extract element references from snapshot results
                if action == "browser_snapshot":
                    snapshot_refs.update(extract_element_refs(result))
                
                # Enhance remaining steps with extracted refs
                if snapshot_refs and idx < len(steps):
                    remaining_steps = steps[idx:]
                    enhanced_remaining = smart_ref_substitution(remaining_steps, snapshot_refs)
                    # Update the original steps list
                    steps[idx:] = enhanced_remaining
                
                ev.update({"status": "PASSED", "result": result})
                
            except Exception as e:
                ev.update({"status": "FAILED", "error": str(e)})
                return {"status": "FAILED", "events": run_events}
                
        return {"status": "PASSED", "events": run_events}
    finally:
        await client.close()


async def run_instruction(goal: str) -> Dict[str, Any]:
    client = get_mcp_client_for_service("playwright")
    try:
        await client.initialize()
        tools = await client.list_tools()
    finally:
        await client.close()
    plan = await plan_with_llm(goal, tools)
    result = await execute_plan(plan)
    return {"plan": plan, "result": result}
