/**
 * Main application controller
 */

class App {
  constructor() {
    this.setupWizard = null;
    this.videoGrid = null;
    this.filterBar = null;
    this.videoPlayer = null;
    
    this.isInitialized = false;
    
    // Bind global event handlers
    this.initializeGlobalEvents();
  }
  
  async init() {
    console.log('Initializing YouTube Focus Feed...');
    
    try {
      // Initialize setup wizard
      this.setupWizard = new SetupWizard();
      
      // Check if setup is needed
      const needsSetup = await this.setupWizard.checkSetupStatus();
      
      if (!needsSetup) {
        // Setup is complete, initialize main app
        await this.initialize();
      }
      
      console.log('App initialization complete');
    } catch (error) {
      console.error('Failed to initialize app:', error);
      this.showError('Failed to initialize app. Please refresh the page.');
    }
  }
  
  async initialize() {
    if (this.isInitialized) return;
    
    console.log('Initializing main application components...');
    
    try {
      // Initialize video grid
      this.videoGrid = new VideoGrid();
      
      // Initialize filter bar
      this.filterBar = new FilterBar(this.videoGrid);
      
      // Video player is already initialized globally
      this.videoPlayer = window.VideoPlayer;
      
      // Load initial videos
      await this.loadInitialVideos();
      
      // Update video counter
      this.updateVideoCounter();
      
      // Mark visit timestamp
      this.markVisitTimestamp();
      
      this.isInitialized = true;
      console.log('Main app components initialized');
    } catch (error) {
      console.error('Failed to initialize main app:', error);
      this.showError('Failed to load videos. Please check your connection and refresh.');
    }
  }
  
  initializeGlobalEvents() {
    // Back button
    DOM.on(DOM.get('#back-btn'), 'click', () => {
      this.videoPlayer.hidePlayer();
    });
    
    // Refresh button
    DOM.on(DOM.get('#refresh-btn'), 'click', () => {
      this.refreshVideos();
    });
    
    // Mark visit on page unload
    window.addEventListener('beforeunload', () => {
      this.markVisitTimestamp();
    });
    
    // Handle browser back/forward navigation
    window.addEventListener('popstate', (e) => {
      if (this.videoPlayer && this.videoPlayer.currentVideo) {
        this.videoPlayer.hidePlayer();
      }
    });
    
    // Keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      this.handleKeyboardShortcuts(e);
    });
  }
  
  handleKeyboardShortcuts(e) {
    // Don't trigger shortcuts when typing in inputs
    if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') {
      return;
    }
    
    switch (e.key) {
      case 'r':
      case 'R':
        e.preventDefault();
        this.refreshVideos();
        break;
      
      case 'Escape':
        if (this.videoPlayer && this.videoPlayer.currentVideo) {
          e.preventDefault();
          this.videoPlayer.hidePlayer();
        }
        break;
      
      case 's':
      case 'S':
        e.preventDefault();
        if (window.SettingsModal) {
          window.SettingsModal.show();
        }
        break;
    }
  }
  
  async loadInitialVideos() {
    if (!this.videoGrid) return;
    
    // Load videos with default filters
    await this.videoGrid.loadVideos();
  }
  
  async refreshVideos() {
    const refreshBtn = DOM.get('#refresh-btn');
    
    try {
      DOM.setLoading(refreshBtn);
      
      // Trigger backend refresh
      const result = await API.refresh();
      
      // Reload video grid
      if (this.videoGrid) {
        await this.videoGrid.refresh();
      }
      
      // Update counter
      this.updateVideoCounter();
      
      // Show success message (could be a toast notification)
      console.log(`Refresh complete: ${result.videos_added} new videos`);
      
    } catch (error) {
      console.error('Failed to refresh videos:', error);
      this.showError('Failed to refresh videos: ' + error.message);
    } finally {
      DOM.setLoading(refreshBtn, false);
    }
  }
  
  async updateVideoCounter() {
    try {
      const status = await API.getStatus();
      
      // Update refresh button text with counter
      const refreshBtn = DOM.get('#refresh-btn');
      const btnText = refreshBtn.querySelector('.btn-text');
      
      if (btnText && status.unwatched_videos > 0) {
        btnText.textContent = `Refresh (${status.unwatched_videos} new)`;
      } else if (btnText) {
        btnText.textContent = 'Refresh';
      }
      
      // Update page title
      if (status.unwatched_videos > 0) {
        document.title = `(${status.unwatched_videos}) YouTube Focus Feed`;
      } else {
        document.title = 'YouTube Focus Feed';
      }
      
    } catch (error) {
      console.error('Failed to update video counter:', error);
    }
  }
  
  markVisitTimestamp() {
    // Mark visit timestamp for "since last visit" functionality
    API.markVisit().catch(error => {
      console.error('Failed to mark visit:', error);
    });
  }
  
  showError(message) {
    // Simple error display - could be enhanced with a toast system
    alert(message);
  }
  
  // Method to bulk mark all visible videos as watched
  async markAllWatched() {
    if (!this.videoGrid) return;
    
    const confirmed = confirm('Mark all currently visible videos as watched?');
    if (!confirmed) return;
    
    try {
      await this.videoGrid.markAllWatched();
      this.updateVideoCounter();
    } catch (error) {
      console.error('Failed to mark all as watched:', error);
      this.showError('Failed to mark videos as watched: ' + error.message);
    }
  }
  
  // Method to reset filters
  resetFilters() {
    if (this.filterBar) {
      this.filterBar.resetFilters();
    }
  }
  
  // Debug methods (can be called from browser console)
  getDebugInfo() {
    return {
      isInitialized: this.isInitialized,
      setupWizard: !!this.setupWizard,
      videoGrid: !!this.videoGrid,
      filterBar: !!this.filterBar,
      videoPlayer: !!this.videoPlayer,
      currentVideo: this.videoPlayer?.currentVideo?.id,
      videosDisplayed: this.videoGrid?.getVideoCount(),
      unwatchedVideos: this.videoGrid?.getUnwatchedCount(),
      activeFilters: this.filterBar?.getActiveFilterSummary()
    };
  }
}

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  window.App = new App();
  window.App.init();
});

// Add some global utilities accessible from console
window.YouTubeFeed = {
  refresh: () => window.App?.refreshVideos(),
  markAllWatched: () => window.App?.markAllWatched(),
  resetFilters: () => window.App?.resetFilters(),
  debug: () => window.App?.getDebugInfo(),
  
  // Direct API access
  api: window.API
};