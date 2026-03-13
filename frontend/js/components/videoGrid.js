/**
 * Video grid component
 */

class VideoGrid {
  constructor() {
    this.container = DOM.get('#video-grid');
    this.loadMoreContainer = DOM.get('#load-more-container');
    this.loadMoreBtn = DOM.get('#load-more-btn');
    this.emptyState = DOM.get('#empty-state');
    this.loadingState = DOM.get('#loading-state');
    
    this.currentPage = 1;
    this.hasMore = false;
    this.isLoading = false;
    this.currentFilters = {};
    
    this.initializeEvents();
  }
  
  initializeEvents() {
    // Load more button
    DOM.on(this.loadMoreBtn, 'click', () => this.loadMore());
    
    // Empty state refresh button
    DOM.on(DOM.get('#empty-refresh-btn'), 'click', () => this.refresh());
    
    // Infinite scroll (optional)
    // DOM.on(window, 'scroll', this.debounce(() => this.checkInfiniteScroll(), 200));
  }
  
  async loadVideos(filters = {}, append = false) {
    if (this.isLoading) return;
    
    this.isLoading = true;
    
    if (!append) {
      this.currentPage = 1;
      this.currentFilters = { ...filters };
      this.showLoading();
    } else {
      this.currentPage++;
    }
    
    try {
      const params = {
        ...filters,
        page: this.currentPage,
        per_page: 30
      };
      
      const response = await API.getVideos(params);
      
      if (!append) {
        this.clearGrid();
      }
      
      if (response.videos.length === 0 && !append) {
        this.showEmptyState();
      } else {
        this.hideStates();
        this.renderVideos(response.videos);
        this.hasMore = response.has_more;
        this.updateLoadMoreButton();
      }
      
    } catch (error) {
      console.error('Failed to load videos:', error);
      if (!append) {
        this.showEmptyState();
      }
      // Could show error toast here
    } finally {
      this.isLoading = false;
    }
  }
  
  async loadMore() {
    if (this.hasMore && !this.isLoading) {
      DOM.setLoading(this.loadMoreBtn);
      await this.loadVideos(this.currentFilters, true);
      DOM.setLoading(this.loadMoreBtn, false);
    }
  }
  
  async refresh() {
    await this.loadVideos(this.currentFilters);
  }
  
  renderVideos(videos) {
    videos.forEach(video => {
      const videoCard = new VideoCard(video);
      this.container.appendChild(videoCard.element);
    });
  }
  
  clearGrid() {
    DOM.empty(this.container);
  }
  
  showLoading() {
    DOM.show(this.loadingState);
    DOM.hide(this.emptyState);
    DOM.hide(this.loadMoreContainer);
  }
  
  showEmptyState() {
    DOM.hide(this.loadingState);
    DOM.show(this.emptyState);
    DOM.hide(this.loadMoreContainer);
  }
  
  hideStates() {
    DOM.hide(this.loadingState);
    DOM.hide(this.emptyState);
  }
  
  updateLoadMoreButton() {
    if (this.hasMore) {
      DOM.show(this.loadMoreContainer);
    } else {
      DOM.hide(this.loadMoreContainer);
    }
  }
  
  // Filter methods
  applyFilters(filters) {
    this.loadVideos(filters);
  }
  
  // Bulk operations
  async markAllWatched() {
    const videoCards = this.container.querySelectorAll('.video-card:not(.watched)');
    const videoIds = Array.from(videoCards).map(card => card.dataset.videoId);
    
    if (videoIds.length === 0) {
      return;
    }
    
    try {
      await API.bulkMarkWatched(videoIds);
      
      // Update UI
      videoCards.forEach(card => {
        const videoCard = card._videoCard; // If we store reference
        if (videoCard) {
          videoCard.video.watched = true;
          videoCard.updateWatchStatus();
        } else {
          // Fallback: manually update classes
          DOM.addClass(card, 'watched');
          const indicator = card.querySelector('.video-watched-indicator');
          DOM.show(indicator);
        }
      });
      
      // Update counter
      if (window.App && window.App.updateVideoCounter) {
        window.App.updateVideoCounter();
      }
    } catch (error) {
      console.error('Failed to mark all as watched:', error);
    }
  }
  
  // Utility methods
  debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }
  
  checkInfiniteScroll() {
    if (!this.hasMore || this.isLoading) return;
    
    const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
    const windowHeight = window.innerHeight;
    const documentHeight = document.documentElement.scrollHeight;
    
    // Load more when near bottom
    if (scrollTop + windowHeight >= documentHeight - 1000) {
      this.loadMore();
    }
  }
  
  // Get current state for other components
  getCurrentFilters() {
    return { ...this.currentFilters };
  }
  
  getVideoCount() {
    return this.container.querySelectorAll('.video-card').length;
  }
  
  getUnwatchedCount() {
    return this.container.querySelectorAll('.video-card:not(.watched)').length;
  }
}

// Export VideoGrid
window.VideoGrid = VideoGrid;