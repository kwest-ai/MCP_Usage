/**
 * Intelligent instruction parser that converts natural language to Playwright MCP actions
 * This simulates what an LLM agent would do - convert human instructions to proper API calls
 */

export interface ParsedAction {
  action: string;
  params: Record<string, unknown>;
  description: string;
}

export class InstructionParser {
  /**
   * Parse natural language instruction into Playwright MCP action
   */
  static parseInstruction(instruction: string): ParsedAction {
    const text = instruction.trim().toLowerCase();
    
    // Navigation patterns
    if (this.isNavigationInstruction(text)) {
      return this.parseNavigation(instruction);
    }
    
    // Typing patterns
    if (this.isTypingInstruction(text)) {
      return this.parseTyping(instruction);
    }
    
    // Clicking patterns
    if (this.isClickingInstruction(text)) {
      return this.parseClicking(instruction);
    }
    
    // Key press patterns
    if (this.isKeyPressInstruction(text)) {
      return this.parseKeyPress(instruction);
    }
    
    // Wait patterns
    if (this.isWaitInstruction(text)) {
      return this.parseWait(instruction);
    }
    
    // Default: treat as navigation/search
    return this.parseAsSearch(instruction);
  }
  
  private static isNavigationInstruction(text: string): boolean {
    return /^(go to|navigate to|visit|open|load)\s+/i.test(text) || 
           /https?:\/\//.test(text);
  }
  
  private static parseNavigation(instruction: string): ParsedAction {
    const url = instruction.replace(/^(go to|navigate to|visit|open|load)\s+/i, '').trim();
    const finalUrl = url.startsWith('http') ? url : 
                     url.includes('.') ? `https://${url}` : 
                     `https://www.google.com/search?q=${encodeURIComponent(url)}`;
    
    return {
      action: 'browser_navigate',
      params: { url: finalUrl },
      description: `Navigate to ${finalUrl}`
    };
  }
  
  private static isTypingInstruction(text: string): boolean {
    return /^(type|enter|input|write|fill|search for)\s+/i.test(text);
  }
  
  private static parseTyping(instruction: string): ParsedAction {
    const textToType = instruction.replace(/^(type|enter|input|write|fill|search for)\s+/i, '').trim();
    
    // Remove quotes if present
    const cleanText = textToType.replace(/^["']|["']$/g, '');
    
    return {
      action: 'browser_type',
      params: { 
        element: 'Search input field', // Human-readable description
        text: cleanText 
        // Note: ref will be injected by backend from page snapshot
      },
      description: `Type "${cleanText}" in search input field`
    };
  }
  
  private static isClickingInstruction(text: string): boolean {
    return /^(click|press|tap|select)\s+/i.test(text);
  }
  
  private static parseClicking(instruction: string): ParsedAction {
    const target = instruction.replace(/^(click|press|tap|select)\s+/i, '').trim();
    
    // Generate human-readable element description
    let elementDesc = target;
    
    // Handle common patterns for better descriptions
    if (target.toLowerCase().includes('button')) {
      elementDesc = target;
    } else if (target.toLowerCase().includes('link')) {
      elementDesc = target;
    } else if (target.toLowerCase().includes('search')) {
      elementDesc = 'Search button';
    } else {
      elementDesc = `${target} button`; // Default to button
    }
    
    return {
      action: 'browser_click',
      params: { 
        element: elementDesc 
        // Note: ref will be injected by backend from page snapshot
      },
      description: `Click ${target}`
    };
  }
  
  private static isKeyPressInstruction(text: string): boolean {
    return /^(press|hit)\s+(enter|return|tab|space|escape|backspace)/i.test(text);
  }
  
  private static parseKeyPress(instruction: string): ParsedAction {
    const keyMatch = instruction.match(/(enter|return|tab|space|escape|backspace)/i);
    const key = keyMatch ? keyMatch[1] : 'Enter';
    const normalizedKey = key.charAt(0).toUpperCase() + key.slice(1);
    
    return {
      action: 'browser_key',
      params: { 
        key: normalizedKey 
      },
      description: `Press ${normalizedKey} key`
    };
  }
  
  private static isWaitInstruction(text: string): boolean {
    return /^(wait|pause|sleep)\s+/i.test(text);
  }
  
  private static parseWait(instruction: string): ParsedAction {
    const timeMatch = instruction.match(/(\d+)\s*(second|sec|ms|millisecond)/i);
    const time = timeMatch ? parseInt(timeMatch[1]) : 2;
    const unit = timeMatch && timeMatch[2].startsWith('m') ? 'ms' : 's';
    
    return {
      action: 'browser_wait',
      params: { 
        timeout: unit === 'ms' ? time : time * 1000
      },
      description: `Wait ${time}${unit}`
    };
  }
  
  private static parseAsSearch(instruction: string): ParsedAction {
    // If it looks like a URL, navigate to it
    if (instruction.includes('.') && !instruction.includes(' ')) {
      const url = instruction.startsWith('http') ? instruction : `https://${instruction}`;
      return {
        action: 'browser_navigate',
        params: { url },
        description: `Navigate to ${url}`
      };
    }
    
    // Otherwise, search for it
    const searchUrl = `https://www.google.com/search?q=${encodeURIComponent(instruction)}`;
    return {
      action: 'browser_navigate',
      params: { url: searchUrl },
      description: `Search for "${instruction}"`
    };
  }
  
  /**
   * Get suggested instructions for auto-complete
   */
  static getSuggestions(): string[] {
    return [
      'Go to google.com',
      'Type "hello world" in search box',
      'Click search button',
      'Press Enter',
      'Navigate to example.com',
      'Search for cats',
      'Wait 2 seconds',
      'Click sign in button',
      'Fill email field with test@example.com'
    ];
  }
}