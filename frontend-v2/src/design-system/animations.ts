/**
 * ALP Animation System
 * Provides smooth micro-interactions and transitions
 * @version 2.0.0
 */

// Animation system for vanilla Web Components

/**
 * Animation keyframes
 */
export const keyframes = `
  /* Fade animations */
  @keyframes fadeIn {
    from { opacity: 0; }
    to { opacity: 1; }
  }

  @keyframes fadeOut {
    from { opacity: 1; }
    to { opacity: 0; }
  }

  @keyframes fadeInUp {
    from {
      opacity: 0;
      transform: translateY(20px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  @keyframes fadeInDown {
    from {
      opacity: 0;
      transform: translateY(-20px);
    }
    to {
      opacity: 1;
      transform: translateY(0);
    }
  }

  /* Slide animations */
  @keyframes slideInLeft {
    from {
      opacity: 0;
      transform: translateX(-30px);
    }
    to {
      opacity: 1;
      transform: translateX(0);
    }
  }

  @keyframes slideInRight {
    from {
      opacity: 0;
      transform: translateX(30px);
    }
    to {
      opacity: 1;
      transform: translateX(0);
    }
  }

  /* Scale animations */
  @keyframes scaleIn {
    from {
      opacity: 0;
      transform: scale(0.9);
    }
    to {
      opacity: 1;
      transform: scale(1);
    }
  }

  @keyframes scaleOut {
    from {
      opacity: 1;
      transform: scale(1);
    }
    to {
      opacity: 0;
      transform: scale(0.9);
    }
  }

  @keyframes pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.05); }
  }

  @keyframes bounce {
    0%, 100% { transform: translateY(0); }
    50% { transform: translateY(-10px); }
  }

  /* Loading animations */
  @keyframes spin {
    from { transform: rotate(0deg); }
    to { transform: rotate(360deg); }
  }

  @keyframes shimmer {
    0% { background-position: -200% 0; }
    100% { background-position: 200% 0; }
  }

  @keyframes skeleton {
    0% { opacity: 0.4; }
    50% { opacity: 0.8; }
    100% { opacity: 0.4; }
  }

  /* Feedback animations */
  @keyframes shake {
    0%, 100% { transform: translateX(0); }
    10%, 30%, 50%, 70%, 90% { transform: translateX(-5px); }
    20%, 40%, 60%, 80% { transform: translateX(5px); }
  }

  @keyframes successPop {
    0% { transform: scale(0); opacity: 0; }
    50% { transform: scale(1.2); }
    100% { transform: scale(1); opacity: 1; }
  }

  @keyframes ripple {
    to {
      transform: scale(4);
      opacity: 0;
    }
  }

  @keyframes glow {
    0%, 100% { box-shadow: 0 0 5px rgba(37, 99, 235, 0.5); }
    50% { box-shadow: 0 0 20px rgba(37, 99, 235, 0.8); }
  }

  /* Message animations */
  @keyframes messageSlideIn {
    from {
      opacity: 0;
      transform: translateY(10px) scale(0.98);
    }
    to {
      opacity: 1;
      transform: translateY(0) scale(1);
    }
  }

  @keyframes typingBounce {
    0%, 60%, 100% { transform: translateY(0); }
    30% { transform: translateY(-5px); }
  }
`;

/**
 * Animation classes
 */
export const animationClasses = `
  .animate-fadeIn {
    animation: fadeIn 0.3s ease forwards;
  }

  .animate-fadeOut {
    animation: fadeOut 0.3s ease forwards;
  }

  .animate-fadeInUp {
    animation: fadeInUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .animate-fadeInDown {
    animation: fadeInDown 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .animate-slideInLeft {
    animation: slideInLeft 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .animate-slideInRight {
    animation: slideInRight 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .animate-scaleIn {
    animation: scaleIn 0.3s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
  }

  .animate-scaleOut {
    animation: scaleOut 0.3s ease forwards;
  }

  .animate-pulse {
    animation: pulse 2s ease-in-out infinite;
  }

  .animate-bounce {
    animation: bounce 1s ease-in-out infinite;
  }

  .animate-spin {
    animation: spin 1s linear infinite;
  }

  .animate-shake {
    animation: shake 0.5s ease-in-out;
  }

  .animate-success {
    animation: successPop 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
  }

  .animate-glow {
    animation: glow 2s ease-in-out infinite;
  }

  .animate-message-in {
    animation: messageSlideIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }
`;

/**
 * Transition utilities
 */
export const transitions = `
  /* Base transitions */
  .transition-fast {
    transition: all 0.15s ease;
  }

  .transition-base {
    transition: all 0.2s ease;
  }

  .transition-slow {
    transition: all 0.3s ease;
  }

  .transition-slower {
    transition: all 0.5s ease;
  }

  /* Specific property transitions */
  .transition-colors {
    transition: color 0.2s ease, background-color 0.2s ease, border-color 0.2s ease;
  }

  .transition-transform {
    transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
  }

  .transition-opacity {
    transition: opacity 0.2s ease;
  }

  .transition-shadow {
    transition: box-shadow 0.2s ease;
  }

  /* Easing functions */
  .ease-linear { transition-timing-function: linear; }
  .ease-in { transition-timing-function: cubic-bezier(0.4, 0, 1, 1); }
  .ease-out { transition-timing-function: cubic-bezier(0, 0, 0.2, 1); }
  .ease-in-out { transition-timing-function: cubic-bezier(0.4, 0, 0.2, 1); }
  .ease-spring { transition-timing-function: cubic-bezier(0.34, 1.56, 0.64, 1); }
  .ease-smooth { transition-timing-function: cubic-bezier(0.16, 1, 0.3, 1); }
`;

/**
 * Micro-interactions
 */
export const microInteractions = `
  /* Button press effect */
  .btn-press:active {
    transform: scale(0.95);
    transition: transform 0.1s ease;
  }

  /* Button ripple effect */
  .btn-ripple {
    position: relative;
    overflow: hidden;
  }

  .btn-ripple::after {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    width: 100px;
    height: 100px;
    background: rgba(255, 255, 255, 0.3);
    border-radius: 50%;
    transform: translate(-50%, -50%) scale(0);
    opacity: 0;
    pointer-events: none;
  }

  .btn-ripple:active::after {
    animation: ripple 0.6s ease-out;
  }

  /* Hover lift effect */
  .hover-lift {
    transition: transform 0.2s ease, box-shadow 0.2s ease;
  }

  .hover-lift:hover {
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  }

  /* Focus ring */
  .focus-ring:focus {
    outline: none;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.3);
  }

  .focus-ring:focus-visible {
    outline: none;
    box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.3);
  }

  /* Card hover effect */
  .card-hover {
    transition: transform 0.3s ease, box-shadow 0.3s ease;
  }

  .card-hover:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  }

  /* Link underline animation */
  .link-underline {
    position: relative;
    text-decoration: none;
  }

  .link-underline::after {
    content: '';
    position: absolute;
    bottom: -2px;
    left: 0;
    width: 0;
    height: 2px;
    background: currentColor;
    transition: width 0.3s ease;
  }

  .link-underline:hover::after {
    width: 100%;
  }

  /* Icon spin on hover */
  .icon-spin:hover {
    animation: spin 0.5s ease;
  }

  /* Pulse on attention */
  .attention-pulse {
    animation: pulse 2s ease-in-out infinite;
  }

  /* Skeleton loading */
  .skeleton {
    background: linear-gradient(
      90deg,
      #e2e8f0 25%,
      #f1f5f9 50%,
      #e2e8f0 75%
    );
    background-size: 200% 100%;
    animation: shimmer 1.5s infinite;
    border-radius: 4px;
  }

  .skeleton-text {
    height: 1em;
    margin-bottom: 0.5em;
  }

  .skeleton-title {
    height: 1.5em;
    width: 60%;
    margin-bottom: 0.75em;
  }

  .skeleton-circle {
    border-radius: 50%;
  }
`;

/**
 * Stagger animations for lists
 */
export const staggerAnimations = `
  .stagger-children > * {
    opacity: 0;
    animation: fadeInUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .stagger-children > *:nth-child(1) { animation-delay: 0ms; }
  .stagger-children > *:nth-child(2) { animation-delay: 50ms; }
  .stagger-children > *:nth-child(3) { animation-delay: 100ms; }
  .stagger-children > *:nth-child(4) { animation-delay: 150ms; }
  .stagger-children > *:nth-child(5) { animation-delay: 200ms; }
  .stagger-children > *:nth-child(6) { animation-delay: 250ms; }
  .stagger-children > *:nth-child(7) { animation-delay: 300ms; }
  .stagger-children > *:nth-child(8) { animation-delay: 350ms; }
  .stagger-children > *:nth-child(9) { animation-delay: 400ms; }
  .stagger-children > *:nth-child(10) { animation-delay: 450ms; }
  .stagger-children > *:nth-child(n+11) { animation-delay: 500ms; }
`;

/**
 * Performance optimized animations
 */
export const performantAnimations = `
  /* GPU accelerated animations */
  .will-change-transform {
    will-change: transform;
  }

  .will-change-opacity {
    will-change: opacity;
  }

  .gpu-accelerated {
    transform: translateZ(0);
    backface-visibility: hidden;
    perspective: 1000px;
  }

  /* Reduce motion for accessibility */
  @media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
      animation-duration: 0.01ms !important;
      animation-iteration-count: 1 !important;
      transition-duration: 0.01ms !important;
      scroll-behavior: auto !important;
    }
  }

  /* Content visibility for off-screen elements */
  .content-visibility-auto {
    content-visibility: auto;
    contain-intrinsic-size: 0 500px;
  }
`;

/**
 * Message specific animations
 */
export const messageAnimations = `
  .message-appear {
    animation: messageSlideIn 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .message-appear-user {
    animation: slideInRight 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  .message-appear-assistant {
    animation: slideInLeft 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }

  /* Typing indicator */
  .typing-indicator {
    display: flex;
    align-items: center;
    gap: 4px;
    padding: 12px 16px;
  }

  .typing-indicator span {
    width: 8px;
    height: 8px;
    background: #94a3b8;
    border-radius: 50%;
    animation: typingBounce 1.4s ease-in-out infinite both;
  }

  .typing-indicator span:nth-child(1) {
    animation-delay: -0.32s;
  }

  .typing-indicator span:nth-child(2) {
    animation-delay: -0.16s;
  }
`;

/**
 * Complete animation styles export
 */
export const allAnimations = [
  keyframes,
  animationClasses,
  transitions,
  microInteractions,
  staggerAnimations,
  performantAnimations,
  messageAnimations
];

/**
 * Utility functions for animations
 */

/**
 * Animate an element with a specific animation
 */
export function animateElement(
  element: HTMLElement,
  animationClass: string,
  duration = 300
): Promise<void> {
  return new Promise((resolve) => {
    element.classList.add(animationClass);
    
    const handler = () => {
      element.removeEventListener('animationend', handler);
      element.classList.remove(animationClass);
      resolve();
    };
    
    element.addEventListener('animationend', handler);
    
    // Fallback in case animation doesn't fire
    setTimeout(() => {
      element.removeEventListener('animationend', handler);
      element.classList.remove(animationClass);
      resolve();
    }, duration + 50);
  });
}

/**
 * Smooth scroll to element
 */
export function smoothScrollTo(
  element: HTMLElement,
  behavior: ScrollBehavior = 'smooth',
  block: ScrollLogicalPosition = 'center'
): void {
  element.scrollIntoView({ behavior, block });
}

/**
 * Add ripple effect to button
 */
export function addRippleEffect(button: HTMLElement, event: MouseEvent): void {
  const rect = button.getBoundingClientRect();
  const size = Math.max(rect.width, rect.height);
  const x = event.clientX - rect.left - size / 2;
  const y = event.clientY - rect.top - size / 2;
  
  const ripple = document.createElement('span');
  ripple.style.cssText = `
    position: absolute;
    width: ${size}px;
    height: ${size}px;
    left: ${x}px;
    top: ${y}px;
    background: rgba(255, 255, 255, 0.3);
    border-radius: 50%;
    transform: scale(0);
    animation: ripple 0.6s ease-out;
    pointer-events: none;
  `;
  
  button.style.position = 'relative';
  button.style.overflow = 'hidden';
  button.appendChild(ripple);
  
  setTimeout(() => ripple.remove(), 600);
}

/**
 * Check if user prefers reduced motion
 */
export function prefersReducedMotion(): boolean {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * Debounce function for performance
 */
export function debounce<T extends (...args: Parameters<T>) => ReturnType<T>>(
  func: T,
  wait: number
): (...args: Parameters<T>) => void {
  let timeout: ReturnType<typeof setTimeout> | null = null;
  
  return (...args: Parameters<T>) => {
    if (timeout) clearTimeout(timeout);
    timeout = setTimeout(() => func(...args), wait);
  };
}

/**
 * Throttle function for performance
 */
export function throttle<T extends (...args: Parameters<T>) => ReturnType<T>>(
  func: T,
  limit: number
): (...args: Parameters<T>) => void {
  let inThrottle = false;
  
  return (...args: Parameters<T>) => {
    if (!inThrottle) {
      func(...args);
      inThrottle = true;
      setTimeout(() => inThrottle = false, limit);
    }
  };
}

// Animation utilities exported above
