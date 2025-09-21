import { MCPTool } from '@/types';

export interface NLPAnalysis {
  intent: 'navigate' | 'click' | 'fill' | 'expect' | 'screenshot' | 'wait' | 'unknown';
  confidence: number;
  extractedData: {
    target?: string;
    value?: string;
    url?: string;
    role?: string;
    condition?: string;
  };
  suggestions?: string[];
}

class NaturalLanguageProcessor {
  private actionPatterns = {
    navigate: [
      /(?:go to|navigate to|visit|open)\s+(.+)/i,
      /(?:load|browse to)\s+(.+)/i,
      /(https?:\/\/[^\s]+)/i,
      /(?:www\.)?([a-zA-Z0-9-]+\.com[^\s]*)/i
    ],
    
    click: [
      /(?:click|tap|press|select)\s+(?:on\s+)?(?:the\s+)?(.+)/i,
      /(?:choose|pick)\s+(?:the\s+)?(.+)/i,
      /(?:hit|activate)\s+(?:the\s+)?(.+)/i
    ],
    
    fill: [
      /(?:fill|type|enter|input)\s+(.+?)\s+(?:with|as)\s+(.+)/i,
      /(?:set|write)\s+(.+?)\s+(?:to|as)\s+(.+)/i,
      /(?:type|enter)\s+"([^"]+)"\s+(?:in|into)\s+(.+)/i,
      /(?:put|place)\s+"([^"]+)"\s+(?:in|into)\s+(.+)/i
    ],
    
    expect: [
      /(?:expect|verify|check|ensure)\s+(?:that\s+)?(.+)/i,
      /(?:should see|should show|should contain)\s+(.+)/i,
      /(?:confirm|validate)\s+(?:that\s+)?(.+)/i,
      /(?:make sure|ensure)\s+(?:that\s+)?(.+)/i
    ],
    
    screenshot: [
      /(?:take|capture|grab)\s+(?:a\s+)?screenshot\s*(?:of\s+(.+))?/i,
      /(?:screenshot|snap|picture)\s*(?:of\s+(.+))?/i,
      /(?:save|record)\s+(?:the\s+)?(?:current\s+)?(?:screen|page)/i
    ],
    
    wait: [
      /(?:wait|pause|sleep)\s+(?:for\s+)?(.+)/i,
      /(?:delay|hold)\s+(?:for\s+)?(.+)/i
    ]
  };

  private rolePatterns = {
    button: ['button', 'btn', 'submit', 'login', 'signup', 'register', 'send', 'save', 'delete', 'cancel', 'confirm'],
    textbox: ['field', 'input', 'textbox', 'text field', 'email', 'password', 'username', 'search', 'name', 'phone', 'address'],
    link: ['link', 'anchor', 'href', 'navigate', 'redirect'],
    checkbox: ['checkbox', 'check', 'tick', 'option', 'select'],
    radio: ['radio', 'option', 'choice'],
    combobox: ['dropdown', 'select', 'combo', 'menu', 'picker'],
    heading: ['title', 'heading', 'header', 'h1', 'h2', 'h3'],
    label: ['label', 'text', 'caption'],
    image: ['image', 'img', 'picture', 'photo', 'icon'],
    tab: ['tab', 'section', 'panel'],
    dialog: ['modal', 'popup', 'dialog', 'alert'],
    table: ['table', 'grid', 'list', 'row', 'column']
  };

  public analyzeIntent(input: string): NLPAnalysis {
    const normalized = input.toLowerCase().trim();
    
    // Try to match against each intent pattern
    for (const [intent, patterns] of Object.entries(this.actionPatterns)) {
      for (const pattern of patterns) {
        const match = normalized.match(pattern);
        if (match) {
          return this.extractDataForIntent(intent as any, match, input);
        }
      }
    }

    // Fallback analysis
    return {
      intent: 'unknown',
      confidence: 0.1,
      extractedData: {},
      suggestions: [
        'Try: "Click login button"',
        'Try: "Fill email field with test@example.com"',
        'Try: "Go to https://example.com"'
      ]
    };
  }

  private extractDataForIntent(intent: string, match: RegExpMatchArray, originalInput: string): NLPAnalysis {
    const extractedData: any = {};
    let confidence = 0.8;

    switch (intent) {
      case 'navigate':
        extractedData.url = this.extractUrl(match, originalInput);
        break;
        
      case 'click':
        const target = match[1] || match[0];
        extractedData.target = target;
        extractedData.role = this.inferRole(target);
        break;
        
      case 'fill':
        if (match[2]) {
          // "fill X with Y" pattern
          extractedData.target = match[1];
          extractedData.value = match[2];
        } else if (match[1] && match[3]) {
          // "type 'X' in Y" pattern
          extractedData.target = match[3];
          extractedData.value = match[1];
        }
        extractedData.role = this.inferRole(extractedData.target || '');
        break;
        
      case 'expect':
        const expectation = match[1];
        extractedData.condition = expectation;
        
        // Check if it's a URL expectation
        if (expectation.includes('url') || expectation.includes('page') || expectation.includes('http')) {
          extractedData.url = this.extractUrl([expectation], expectation);
        } else {
          extractedData.target = expectation;
          extractedData.role = this.inferRole(expectation);
        }
        break;
        
      case 'screenshot':
        extractedData.target = match[1] || 'page';
        break;
        
      case 'wait':
        extractedData.duration = this.extractDuration(match[1]);
        break;
    }

    return {
      intent: intent as any,
      confidence,
      extractedData
    };
  }

  private extractUrl(match: RegExpMatchArray, input: string): string {
    // Look for full URLs first
    const urlMatch = input.match(/(https?:\/\/[^\s]+)/i);
    if (urlMatch) return urlMatch[1];
    
    // Look for domain patterns
    const domainMatch = input.match(/((?:www\.)?[a-zA-Z0-9-]+\.(?:com|org|net|edu|gov)[^\s]*)/i);
    if (domainMatch) {
      const domain = domainMatch[1];
      return domain.startsWith('http') ? domain : `https://${domain}`;
    }
    
    // Return the matched part
    return match[1] || match[0] || '';
  }

  private inferRole(target: string): string {
    const normalized = target.toLowerCase();
    
    for (const [role, keywords] of Object.entries(this.rolePatterns)) {
      for (const keyword of keywords) {
        if (normalized.includes(keyword)) {
          return role;
        }
      }
    }
    
    // Default inference based on common patterns
    if (normalized.includes('field') || normalized.includes('input')) return 'textbox';
    if (normalized.includes('button') || normalized.includes('btn')) return 'button';
    if (normalized.includes('link')) return 'link';
    
    return 'button'; // Default fallback
  }

  private extractDuration(durationStr: string): number {
    const match = durationStr.match(/(\d+)\s*(second|sec|s|minute|min|m)?/i);
    if (match) {
      const value = parseInt(match[1]);
      const unit = match[2]?.toLowerCase();
      
      if (unit?.startsWith('m')) return value * 60; // minutes to seconds
      return value; // assume seconds
    }
    return 2; // default 2 seconds
  }
}

export class SpurLanguageService {
  private nlp = new NaturalLanguageProcessor();

  public convertToMCPTool(input: string): MCPTool {
    const analysis = this.nlp.analyzeIntent(input);
    
    switch (analysis.intent) {
      case 'navigate':
        return {
          tool: 'navigate',
          args: { url: analysis.extractedData.url || input.trim() }
        };
        
      case 'click':
        return {
          tool: 'clickByRole',
          args: {
            role: analysis.extractedData.role || 'button',
            name: analysis.extractedData.target || input.trim()
          }
        };
        
      case 'fill':
        return {
          tool: 'fillByRole',
          args: {
            role: analysis.extractedData.role || 'textbox',
            name: analysis.extractedData.target || '',
            value: analysis.extractedData.value || ''
          }
        };
        
      case 'expect':
        if (analysis.extractedData.url) {
          return {
            tool: 'expectURL',
            args: { url: analysis.extractedData.url }
          };
        } else {
          return {
            tool: 'expectByRole',
            args: {
              role: analysis.extractedData.role || 'any',
              name: analysis.extractedData.target || analysis.extractedData.condition || ''
            }
          };
        }
        
      case 'screenshot':
        return {
          tool: 'snapshotARIA',
          args: { label: analysis.extractedData.target || input.trim() }
        };
        
      default:
        // Smart fallback based on content
        if (input.includes('http') || input.includes('.com')) {
          return { tool: 'navigate', args: { url: input.trim() } };
        } else {
          return { tool: 'clickByRole', args: { role: 'button', name: input.trim() } };
        }
    }
  }

  public getAnalysis(input: string): NLPAnalysis {
    return this.nlp.analyzeIntent(input);
  }

  public getSuggestions(input: string): string[] {
    const analysis = this.nlp.analyzeIntent(input);
    
    if (analysis.confidence < 0.5) {
      return [
        "Try: 'Click the login button'",
        "Try: 'Fill email field with user@example.com'",
        "Try: 'Go to https://example.com'",
        "Try: 'Expect to see welcome message'",
        "Try: 'Take screenshot of the page'"
      ];
    }
    
    return analysis.suggestions || [];
  }
}

// Export singleton instance
export const spurLanguageService = new SpurLanguageService();