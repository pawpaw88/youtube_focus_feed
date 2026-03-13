/**
 * Filter bar component
 */

class FilterBar {
  constructor(videoGrid) {
    this.videoGrid = videoGrid;
    this.filterBar = DOM.get('#filter-bar');
    this.currentFilters = {
      duration: 'all',
      tags: '',
      channel_id: '',
      watched: 'all'
    };
    
    this.availableTags = [];
    this.channels = [];
    
    this.initializeElements();
    this.initializeEvents();
    this.loadFilterData();
  }
  
  initializeElements() {
    // Duration filter buttons
    this.durationBtns = DOM.getAll('[data-duration]');
    
    // Tag filter container
    this.tagFiltersContainer = DOM.get('#tag-filters');
    
    // Channel filter select
    this.channelSelect = DOM.get('#channel-filter');
    
    // Watched filter select
    this.watchedSelect = DOM.get('#watched-filter');
  }
  
  initializeEvents() {
    // Duration filter buttons
    this.durationBtns.forEach(btn => {
      DOM.on(btn, 'click', () => {
        this.setDurationFilter(btn.dataset.duration);
      });
    });
    
    // Channel filter select
    DOM.on(this.channelSelect, 'change', () => {
      this.setChannelFilter(this.channelSelect.value);
    });
    
    // Watched filter select
    DOM.on(this.watchedSelect, 'change', () => {
      this.setWatchedFilter(this.watchedSelect.value);
    });
    
    // Tag filter buttons (delegated)
    DOM.delegate(this.tagFiltersContainer, '[data-tag]', 'click', (e) => {
      this.toggleTagFilter(e.target.dataset.tag);
    });
  }
  
  async loadFilterData() {
    try {
      // Load available tags
      const tags = await API.getTags();
      this.availableTags = tags.sort((a, b) => a.name.localeCompare(b.name));
      
      // Load channels
      const channels = await API.getChannels();
      this.channels = channels.sort((a, b) => a.name.localeCompare(b.name));
      
      this.renderTagFilters();
      this.renderChannelOptions();
    } catch (error) {
      console.error('Failed to load filter data:', error);
    }
  }
  
  renderTagFilters() {
    const container = this.tagFiltersContainer;
    
    // Clear existing (except "All" button)
    const existingButtons = container.querySelectorAll('[data-tag]:not([data-tag=""])');
    existingButtons.forEach(btn => btn.remove());
    
    // Add tag buttons
    this.availableTags.forEach(tag => {
      const btn = DOM.create('button', {
        className: 'filter-btn',
        'data-tag': tag.name
      }, tag.name);
      
      // Set color if available
      if (tag.color && tag.color !== '#6B7280') {
        btn.style.borderColor = tag.color;
        btn.style.color = tag.color;
      }
      
      container.appendChild(btn);
    });
  }
  
  renderChannelOptions() {
    // Clear existing options (except "All Channels")
    const existingOptions = this.channelSelect.querySelectorAll('option[value]:not([value=""])');
    existingOptions.forEach(option => option.remove());
    
    // Add channel options
    this.channels.forEach(channel => {
      const option = DOM.create('option', {
        value: channel.id
      }, channel.name);
      
      this.channelSelect.appendChild(option);
    });
  }
  
  setDurationFilter(duration) {
    // Update button states
    this.durationBtns.forEach(btn => {
      DOM.toggleClass(btn, 'active', btn.dataset.duration === duration);
    });
    
    this.currentFilters.duration = duration;
    this.applyFilters();
  }
  
  toggleTagFilter(tagName) {
    const btn = DOM.get(`[data-tag="${tagName}"]`);
    
    if (tagName === '') {
      // "All" button - clear other tag filters
      this.clearTagFilters();
      DOM.addClass(btn, 'active');
      this.currentFilters.tags = '';
    } else {
      // Specific tag - toggle it
      const isActive = DOM.hasClass(btn, 'active');
      
      if (isActive) {
        // Remove this tag
        DOM.removeClass(btn, 'active');
        this.removeTagFromFilter(tagName);
      } else {
        // Add this tag
        DOM.addClass(btn, 'active');
        this.addTagToFilter(tagName);
        
        // Deactivate "All" button
        const allBtn = DOM.get('[data-tag=""]');
        DOM.removeClass(allBtn, 'active');
      }
    }
    
    this.applyFilters();
  }
  
  clearTagFilters() {
    const tagButtons = this.tagFiltersContainer.querySelectorAll('[data-tag]:not([data-tag=""])');
    tagButtons.forEach(btn => DOM.removeClass(btn, 'active'));
  }
  
  addTagToFilter(tagName) {
    const currentTags = this.currentFilters.tags ? this.currentFilters.tags.split(',') : [];
    if (!currentTags.includes(tagName)) {
      currentTags.push(tagName);
      this.currentFilters.tags = currentTags.join(',');
    }
  }
  
  removeTagFromFilter(tagName) {
    const currentTags = this.currentFilters.tags ? this.currentFilters.tags.split(',') : [];
    const filtered = currentTags.filter(tag => tag !== tagName);
    this.currentFilters.tags = filtered.join(',');
    
    // If no tags selected, activate "All" button
    if (filtered.length === 0) {
      const allBtn = DOM.get('[data-tag=""]');
      DOM.addClass(allBtn, 'active');
    }
  }
  
  setChannelFilter(channelId) {
    this.currentFilters.channel_id = channelId;
    this.applyFilters();
  }
  
  setWatchedFilter(watched) {
    this.currentFilters.watched = watched;
    this.applyFilters();
  }
  
  applyFilters() {
    // Build filter object for API
    const filters = {};
    
    if (this.currentFilters.duration && this.currentFilters.duration !== 'all') {
      filters.duration = this.currentFilters.duration;
    }
    
    if (this.currentFilters.tags) {
      filters.tags = this.currentFilters.tags;
    }
    
    if (this.currentFilters.channel_id) {
      filters.channel_id = this.currentFilters.channel_id;
    }
    
    if (this.currentFilters.watched && this.currentFilters.watched !== 'all') {
      filters.watched = this.currentFilters.watched;
    }
    
    // Apply filters to video grid
    this.videoGrid.applyFilters(filters);
  }
  
  // Reset all filters to default
  resetFilters() {
    // Reset duration to "All"
    this.setDurationFilter('all');
    
    // Reset tags to "All"
    this.clearTagFilters();
    DOM.addClass(DOM.get('[data-tag=""]'), 'active');
    this.currentFilters.tags = '';
    
    // Reset channel to "All Channels"
    this.channelSelect.value = '';
    this.currentFilters.channel_id = '';
    
    // Reset watched to "Show All"
    this.watchedSelect.value = 'all';
    this.currentFilters.watched = 'all';
    
    this.applyFilters();
  }
  
  // Update filters when data changes (e.g., new tags created)
  async refreshFilterData() {
    await this.loadFilterData();
  }
  
  // Get active filter summary for display
  getActiveFilterSummary() {
    const active = [];
    
    if (this.currentFilters.duration !== 'all') {
      active.push(`Duration: ${this.currentFilters.duration}`);
    }
    
    if (this.currentFilters.tags) {
      const tags = this.currentFilters.tags.split(',');
      active.push(`Tags: ${tags.join(', ')}`);
    }
    
    if (this.currentFilters.channel_id) {
      const channel = this.channels.find(c => c.id === this.currentFilters.channel_id);
      active.push(`Channel: ${channel ? channel.name : 'Unknown'}`);
    }
    
    if (this.currentFilters.watched !== 'all') {
      const watchedLabel = this.currentFilters.watched === 'true' ? 'Watched only' : 'Unwatched only';
      active.push(watchedLabel);
    }
    
    return active;
  }
  
  // Apply filters from URL parameters or saved state
  applyFiltersFromState(filterState) {
    if (filterState.duration) {
      this.setDurationFilter(filterState.duration);
    }
    
    if (filterState.tags) {
      // Set tag filters
      const tags = filterState.tags.split(',');
      tags.forEach(tag => {
        const btn = DOM.get(`[data-tag="${tag}"]`);
        if (btn) {
          DOM.addClass(btn, 'active');
        }
      });
      DOM.removeClass(DOM.get('[data-tag=""]'), 'active');
      this.currentFilters.tags = filterState.tags;
    }
    
    if (filterState.channel_id) {
      this.channelSelect.value = filterState.channel_id;
      this.currentFilters.channel_id = filterState.channel_id;
    }
    
    if (filterState.watched) {
      this.watchedSelect.value = filterState.watched;
      this.currentFilters.watched = filterState.watched;
    }
  }
}

// Create global FilterBar instance
window.FilterBar = new FilterBar();