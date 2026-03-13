/**
 * DOM utility functions
 */

const DOM = {
  // Element selection
  get: (selector) => document.querySelector(selector),
  getAll: (selector) => document.querySelectorAll(selector),
  
  // Element creation
  create: (tag, attributes = {}, content = '') => {
    const element = document.createElement(tag);
    Object.entries(attributes).forEach(([key, value]) => {
      if (key === 'className') {
        element.className = value;
      } else if (key.startsWith('data-')) {
        element.setAttribute(key, value);
      } else {
        element[key] = value;
      }
    });
    if (content) {
      element.textContent = content;
    }
    return element;
  },
  
  // Element manipulation
  empty: (element) => {
    while (element.firstChild) {
      element.removeChild(element.firstChild);
    }
  },
  
  show: (element) => {
    element.style.display = '';
  },
  
  hide: (element) => {
    element.style.display = 'none';
  },
  
  toggle: (element, show = null) => {
    if (show === null) {
      show = element.style.display === 'none';
    }
    element.style.display = show ? '' : 'none';
  },
  
  addClass: (element, className) => {
    element.classList.add(className);
  },
  
  removeClass: (element, className) => {
    element.classList.remove(className);
  },
  
  toggleClass: (element, className, force = null) => {
    if (force !== null) {
      element.classList.toggle(className, force);
    } else {
      element.classList.toggle(className);
    }
  },
  
  hasClass: (element, className) => {
    return element.classList.contains(className);
  },
  
  // Event handling
  on: (element, event, handler, options = {}) => {
    element.addEventListener(event, handler, options);
  },
  
  off: (element, event, handler) => {
    element.removeEventListener(event, handler);
  },
  
  once: (element, event, handler) => {
    element.addEventListener(event, handler, { once: true });
  },
  
  // Delegated event handling
  delegate: (parent, selector, event, handler) => {
    parent.addEventListener(event, (e) => {
      if (e.target.matches(selector)) {
        handler(e);
      }
    });
  },
  
  // Animation utilities
  fadeIn: (element, duration = 300) => {
    element.style.opacity = '0';
    element.style.display = '';
    element.style.transition = `opacity ${duration}ms ease`;
    
    requestAnimationFrame(() => {
      element.style.opacity = '1';
    });
    
    setTimeout(() => {
      element.style.transition = '';
    }, duration);
  },
  
  fadeOut: (element, duration = 300) => {
    element.style.opacity = '1';
    element.style.transition = `opacity ${duration}ms ease`;
    element.style.opacity = '0';
    
    setTimeout(() => {
      element.style.display = 'none';
      element.style.transition = '';
    }, duration);
  },
  
  // Loading state utilities
  setLoading: (button, loading = true) => {
    const textSpan = button.querySelector('.btn-text');
    const spinner = button.querySelector('.loading-spinner');
    
    if (loading) {
      if (textSpan) DOM.hide(textSpan);
      if (spinner) DOM.show(spinner);
      button.disabled = true;
    } else {
      if (textSpan) DOM.show(textSpan);
      if (spinner) DOM.hide(spinner);
      button.disabled = false;
    }
  }
};

// Export for use in other modules
window.DOM = DOM;