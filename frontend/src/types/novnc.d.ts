declare module '@novnc/novnc/lib/rfb.js' {
  export default class RFB {
    constructor(target: HTMLElement, url: string, options?: any);
    disconnect(): void;
    addEventListener(type: string, listener: (event: any) => void): void;
    scaleViewport: boolean;
    resizeSession: boolean;
  }
}