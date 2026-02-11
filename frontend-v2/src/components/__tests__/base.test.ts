import { describe, it, expect, beforeEach, vi } from 'vitest';
import { AlpComponent, defineComponent } from '@components/base';

// Mock custom element for testing
class TestComponent extends AlpComponent {
  protected initialize(): void {
    this.setProps({ testProp: 'initial' });
  }

  protected render(): void {
    const testProp = this.getProp<string>('testProp', '');
    this.shadow.innerHTML = `
      <style>
        :host { display: block; }
      </style>
      <div class="test">${testProp}</div>
    `;
  }

  protected attachEventListeners(): void {
    const div = this.shadow.querySelector('.test');
    div?.addEventListener('click', () => {
      this.emit('test-click', { clicked: true });
    });
  }
}

describe('AlpComponent', () => {
  beforeEach(() => {
    // Define test component if not already defined
    if (!customElements.get('test-component')) {
      defineComponent('test-component', TestComponent);
    }
  });

  describe('lifecycle', () => {
    it('should initialize with props', () => {
      const component = document.createElement('test-component') as TestComponent;
      expect(component.getProp('testProp')).toBe('initial');
    });

    it('should update props', () => {
      const component = document.createElement('test-component') as TestComponent;
      component.setProp('testProp', 'updated');
      expect(component.getProp('testProp')).toBe('updated');
    });

    it('should set multiple props', () => {
      const component = document.createElement('test-component') as TestComponent;
      component.setProps({ testProp: 'multi', another: 'value' });
      expect(component.getProp('testProp')).toBe('multi');
      expect(component.getProp('another')).toBe('value');
    });
  });

  describe('events', () => {
    it('should emit custom events', () => {
      const component = document.createElement('test-component') as TestComponent;
      const handler = vi.fn();

      component.addEventListener('test-click', handler);
      (component as any).emit('test-click', { data: 'test' });

      expect(handler).toHaveBeenCalledTimes(1);
      expect(handler.mock.calls[0]?.[0]?.detail).toEqual({ data: 'test' });
    });
  });

  describe('dom helpers', () => {
    it('should query shadow DOM', () => {
      const component = document.createElement('test-component') as TestComponent;
      document.body.appendChild(component);

      const div = (component as any).$('.test');
      expect(div).not.toBeNull();
      expect(div?.textContent).toBe('initial');

      document.body.removeChild(component);
    });

    it('should query all elements', () => {
      const component = document.createElement('test-component') as TestComponent;
      document.body.appendChild(component);

      const elements = (component as any).$$('div');
      expect(elements.length).toBeGreaterThan(0);

      document.body.removeChild(component);
    });
  });
});

describe('defineComponent', () => {
  it('should register custom element', () => {
    class AnotherTest extends AlpComponent {
      protected initialize(): void {}
      protected render(): void {
        this.shadow.innerHTML = '<div>test</div>';
      }
    }
    
    defineComponent('another-test', AnotherTest);
    
    expect(customElements.get('another-test')).toBe(AnotherTest);
  });

  it('should not throw if already registered', () => {
    class DuplicateTest extends AlpComponent {
      protected initialize(): void {}
      protected render(): void {
        this.shadow.innerHTML = '<div>test</div>';
      }
    }
    
    defineComponent('duplicate-test', DuplicateTest);
    
    // Should not throw
    expect(() => defineComponent('duplicate-test', DuplicateTest)).not.toThrow();
  });
});
