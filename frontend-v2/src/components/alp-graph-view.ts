import ForceGraph3D from '3d-force-graph';

export class AlpGraphView extends HTMLElement {
    private graphInstance: any = null;
    private container: HTMLDivElement;
    private resizeObserver: ResizeObserver;
    private errorState: boolean = false;

    constructor() {
        super();
        this.attachShadow({ mode: 'open' });

        // Styles
        const style = document.createElement('style');
        style.textContent = `
      :host {
        display: block;
        width: 100%;
        height: 100%;
        position: relative;
        background-color: var(--surface-drawer);
        border-radius: 8px;
        overflow: hidden;
      }
      
      .graph-container {
        width: 100%;
        height: 100%;
        position: absolute;
        top: 0;
        left: 0;
      }
      
      .graph-overlay {
        position: absolute;
        top: 1rem;
        left: 1rem;
        color: var(--text-primary);
        z-index: 10;
        pointer-events: none;
      }
      
      .title {
        font-size: 1.25rem;
        font-weight: 600;
        margin: 0;
        text-shadow: 0 2px 4px rgba(0,0,0,0.5);
      }
      
      .subtitle {
        font-size: 0.875rem;
        color: var(--text-secondary);
        margin-top: 0.25rem;
      }
      
      .loading-spinner {
        position: absolute;
        top: 50%;
        left: 50%;
        transform: translate(-50%, -50%);
        color: var(--primary-color);
        font-size: 1.125rem;
        display: none;
      }
      
      :host([loading]) .loading-spinner {
        display: block;
      }
      :host([loading]) .graph-container {
        opacity: 0.5;
      }

      .error-overlay {
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        background-color: var(--surface-drawer);
        color: var(--text-primary);
        z-index: 20;
        padding: 2rem;
        text-align: center;
      }

      .error-overlay h3 {
        color: var(--error-color, #EF4444);
        margin-bottom: 0.5rem;
      }

      .error-overlay p {
        color: var(--text-secondary);
        font-size: 0.875rem;
        max-width: 400px;
      }

      .retry-button {
        margin-top: 1rem;
        padding: 0.5rem 1.5rem;
        background-color: var(--primary-color);
        color: white;
        border: none;
        border-radius: 6px;
        cursor: pointer;
        font-size: 0.875rem;
      }

      .retry-button:hover {
        opacity: 0.9;
      }
    `;

        // Container for the 3D Canvas
        this.container = document.createElement('div');
        this.container.className = 'graph-container';

        // UI Overlay
        const overlay = document.createElement('div');
        overlay.className = 'graph-overlay';
        overlay.innerHTML = `
      <h2 class="title">Knowledge Universe</h2>
      <div class="subtitle">Exploring Domain Connections</div>
    `;

        // Loading State
        const loader = document.createElement('div');
        loader.className = 'loading-spinner';
        loader.textContent = 'Loading Knowledge Graph...';

        // Error State Overlay
        const errorOverlay = document.createElement('div');
        errorOverlay.className = 'error-overlay';
        errorOverlay.innerHTML = `
            <h3>Unable to Load Knowledge Graph</h3>
            <p>The graph visualization encountered an issue. You can still use the chat feature.</p>
            <button class="retry-button">Retry</button>
        `;
        errorOverlay.style.display = 'none';
        errorOverlay.querySelector('.retry-button')?.addEventListener('click', () => {
            this.errorState = false;
            errorOverlay.style.display = 'none';
            this.fetchData();
        });

        this.shadowRoot!.appendChild(style);
        this.shadowRoot!.appendChild(this.container);
        this.shadowRoot!.appendChild(overlay);
        this.shadowRoot!.appendChild(loader);
        this.shadowRoot!.appendChild(errorOverlay);

        // Handle Resize
        this.resizeObserver = new ResizeObserver(() => this.handleResize());
    }

    connectedCallback() {
        this.initGraph();
        this.resizeObserver.observe(this);
        this.fetchData();
    }

    disconnectedCallback() {
        this.resizeObserver.disconnect();
        if (this.graphInstance) {
            // Cleanup to prevent memory leaks with Three.js
            this.graphInstance._destructor();
            this.graphInstance = null;
        }
    }

    private handleResize() {
        if (this.graphInstance && this.clientWidth && this.clientHeight) {
            this.graphInstance.width(this.clientWidth);
            this.graphInstance.height(this.clientHeight);
        }
    }

    private initGraph() {
        try {
            // Determine colors based on design system
            const primaryColor = getComputedStyle(document.documentElement).getPropertyValue('--primary-color').trim() || '#3B82F6';
            const secondaryColor = getComputedStyle(document.documentElement).getPropertyValue('--secondary-color').trim() || '#10B981';

            this.graphInstance = ForceGraph3D()(this.container)
                .backgroundColor('rgba(0,0,0,0)') // Transparent, letting CSS surface color show
                .showNavInfo(false)
                .nodeLabel('name')
                .nodeAutoColorBy('type')
                .nodeRelSize(6)
                .nodeVal(node => Math.max(1, (node as any).val || 1)) // Scale by frequency
                .linkDirectionalParticles(2)
                .linkDirectionalParticleWidth(1.5)
                .linkDirectionalParticleSpeed(0.005)
                .linkColor(link => {
                    const type = (link as any).relationship;
                    if (type === 'VERIFIED') return primaryColor;
                    if (type === 'INFERRED') return 'rgba(156, 163, 175, 0.5)'; // Gray dashed look
                    return 'rgba(255, 255, 255, 0.2)';
                })
                .linkWidth(link => ((link as any).relationship === 'VERIFIED' ? 2 : 1))
                .onNodeClick(node => {
                    // Aim at node from outside it
                    const distance = 40;
                    const distRatio = 1 + distance / Math.hypot(node.x!, node.y!, node.z!);
                    this.graphInstance.cameraPosition(
                        { x: node.x! * distRatio, y: node.y! * distRatio, z: node.z! * distRatio }, // new position
                        node, // lookAt ({ x, y, z })
                        3000  // ms transition duration
                    );
                });
        } catch (error) {
            console.error('Error initializing graph:', error);
            this.showErrorState('Failed to initialize 3D graph. Chat is still available.');
        }
    }

    public async fetchData() {
        this.setAttribute('loading', '');
        try {
            // In a real scenario, this would include the auth token
            const response = await fetch('http://localhost:8000/api/graph/export');
            if (!response.ok) throw new Error('Failed to fetch graph data');

            const data = await response.json();

            if (data.connected && data.nodes && data.links) {
                this.updateGraphData(data);
            } else {
                console.warn('Graph endpoint returned empty or disconnected state');
            }
        } catch (error) {
            console.error('Error loading graph:', error);
        } finally {
            this.removeAttribute('loading');
        }
    }

    public updateGraphData(data: { nodes: any[], links: any[] }) {
        if (!this.graphInstance) return;

        try {
            // Validate and filter graph data - remove edges that reference non-existent nodes
            const validData = this.validateGraphData(data);
            
            if (validData.nodes.length === 0) {
                console.warn('No valid nodes in graph data');
                this.showErrorState('No knowledge graph data available. Upload some documents to see the graph.');
                return;
            }

            this.graphInstance.graphData(validData);
            this.errorState = false;
        } catch (error) {
            console.error('Error rendering graph:', error);
            this.showErrorState('Failed to render knowledge graph. Chat functionality is still available.');
        }
    }

    private validateGraphData(data: { nodes: any[], links: any[] }): { nodes: any[], links: any[] } {
        // Create a set of valid node IDs for quick lookup
        const validNodeIds = new Set(data.nodes.map((node: any) => String(node.id)));

        // Filter out links that reference non-existent nodes
        const validLinks = data.links.filter((link: any) => {
            const sourceId = String(link.source);
            const targetId = String(link.target);
            return validNodeIds.has(sourceId) && validNodeIds.has(targetId);
        });

        // Log warning about filtered edges
        const filteredCount = data.links.length - validLinks.length;
        if (filteredCount > 0) {
            console.warn(`Filtered ${filteredCount} invalid edges from graph data`);
        }

        return {
            nodes: data.nodes,
            links: validLinks
        };
    }

    private showErrorState(message: string) {
        this.errorState = true;
        const errorOverlay = this.shadowRoot?.querySelector('.error-overlay') as HTMLElement;
        if (errorOverlay) {
            const p = errorOverlay.querySelector('p');
            if (p) p.textContent = message;
            errorOverlay.style.display = 'flex';
        }
        // Clear the graph to prevent further errors
        if (this.graphInstance) {
            try {
                this.graphInstance.graphData({ nodes: [], links: [] });
            } catch (e) {
                // Ignore cleanup errors
            }
        }
    }
}

customElements.define('alp-graph-view', AlpGraphView);
