/**
 * Video card component
 */

class VideoCard {
  constructor(video) {
    this.video = video;
    this.element = null;
    this.createCard();
  }
  
  createCard() {
    this.element = DOM.create('div', {
      className: `video-card ${this.video.watched ? 'watched' : ''}`,
      'data-video-id': this.video.id
    });
    
    this.element.innerHTML = `
      <div class="video-thumbnail-container">
        <img 
          class="video-thumbnail" 
          src="${this.video.thumbnail_url}"
          alt="${this.escapeHtml(this.video.title)}"
          loading="lazy"
        />
        <div class="video-duration">${Time.formatDuration(this.video.duration_seconds)}</div>
        ${this.video.watched ? 
          '<div class="video-watched-indicator" title="Mark as unwatched">✓</div>' : 
          '<div class="video-watched-indicator" title="Mark as watched" style="display: none;">✓</div>'
        }
      </div>
      
      <div class="video-content">
        <h3 class="video-title">${this.escapeHtml(this.video.title)}</h3>
        <div class="video-meta">
          ${this.escapeHtml(this.video.channel_name)} · ${Time.formatRelative(this.video.published_at)}
        </div>
        <div class="video-tags">
          ${this.renderTags()}
        </div>
      </div>
    `;
    
    this.bindEvents();
  }
  
  renderTags() {
    const confirmedTags = this.video.user_tags || [];
    const suggestedTags = (this.video.auto_tags || []).filter(tag => !confirmedTags.includes(tag));
    
    let tagsHtml = '';
    
    // Confirmed tags
    confirmedTags.forEach(tag => {
      tagsHtml += `<span class="tag-pill confirmed" data-tag="${tag}">${this.escapeHtml(tag)}</span>`;
    });
    
    // Suggested tags (max 3)
    suggestedTags.slice(0, 3).forEach(tag => {
      tagsHtml += `<span class="tag-pill suggested" data-tag="${tag}" title="Click to confirm">${this.escapeHtml(tag)}</span>`;
    });
    
    // Add tag button
    tagsHtml += `<span class="tag-pill add-tag" title="Add tags">+ add tag</span>`;
    
    return tagsHtml;
  }
  
  bindEvents() {
    // Main click to play video
    DOM.on(this.element, 'click', (e) => {
      // Don't trigger if clicking on interactive elements
      if (e.target.classList.contains('video-watched-indicator') || 
          e.target.classList.contains('tag-pill')) {
        e.stopPropagation();
        return;
      }
      
      this.playVideo();
    });
    
    // Watch status toggle
    const watchIndicator = this.element.querySelector('.video-watched-indicator');
    DOM.on(watchIndicator, 'click', (e) => {
      e.stopPropagation();
      this.toggleWatchStatus();
    });
    
    // Show watch indicator on hover for unwatched videos
    if (!this.video.watched) {
      DOM.on(this.element, 'mouseenter', () => {
        DOM.show(watchIndicator);
      });
      
      DOM.on(this.element, 'mouseleave', () => {
        if (!this.video.watched) {
          DOM.hide(watchIndicator);
        }
      });
    }
    
    // Tag interactions
    DOM.delegate(this.element, '.tag-pill.suggested', 'click', (e) => {
      e.stopPropagation();
      this.confirmTag(e.target.dataset.tag);
    });
    
    DOM.delegate(this.element, '.tag-pill.add-tag', 'click', (e) => {
      e.stopPropagation();
      this.showTagModal();
    });
    
    DOM.delegate(this.element, '.tag-pill.confirmed', 'click', (e) => {
      e.stopPropagation();
      this.showTagModal();
    });
  }
  
  playVideo() {
    if (window.VideoPlayer) {
      window.VideoPlayer.playVideo(this.video);
    }
  }
  
  async toggleWatchStatus() {
    const newWatchedState = !this.video.watched;
    
    try {
      if (newWatchedState) {
        await API.markVideoWatched(this.video.id);
      } else {
        await API.markVideoUnwatched(this.video.id);
      }
      
      // Update local state
      this.video.watched = newWatchedState;
      this.video.watched_at = newWatchedState ? Time.now() : null;
      
      // Update UI
      this.updateWatchStatus();
      
      // Update video counter if available
      if (window.App && window.App.updateVideoCounter) {
        window.App.updateVideoCounter();
      }
    } catch (error) {
      console.error('Failed to toggle watch status:', error);
      // Could show a toast notification here
    }
  }
  
  updateWatchStatus() {
    const watchIndicator = this.element.querySelector('.video-watched-indicator');
    
    if (this.video.watched) {
      DOM.addClass(this.element, 'watched');
      DOM.show(watchIndicator);
      watchIndicator.title = 'Mark as unwatched';
    } else {
      DOM.removeClass(this.element, 'watched');
      DOM.hide(watchIndicator);
      watchIndicator.title = 'Mark as watched';
    }
  }
  
  async confirmTag(tagName) {
    try {
      // Add tag to user_tags if not already there
      const userTags = this.video.user_tags || [];
      if (!userTags.includes(tagName)) {
        userTags.push(tagName);
        
        await API.updateVideoTags(this.video.id, userTags);
        this.video.user_tags = userTags;
        
        // Update tags display
        this.updateTagsDisplay();
      }
    } catch (error) {
      console.error('Failed to confirm tag:', error);
    }
  }
  
  updateTagsDisplay() {
    const tagsContainer = this.element.querySelector('.video-tags');
    tagsContainer.innerHTML = this.renderTags();
    
    // Re-bind tag events for the new elements
    this.bindTagEvents();
  }
  
  bindTagEvents() {
    // Re-bind tag-specific events after updating tags
    DOM.delegate(this.element, '.tag-pill.suggested', 'click', (e) => {
      e.stopPropagation();
      this.confirmTag(e.target.dataset.tag);
    });
    
    DOM.delegate(this.element, '.tag-pill.add-tag', 'click', (e) => {
      e.stopPropagation();
      this.showTagModal();
    });
    
    DOM.delegate(this.element, '.tag-pill.confirmed', 'click', (e) => {
      e.stopPropagation();
      this.showTagModal();
    });
  }
  
  showTagModal() {
    if (window.VideoTagModal) {
      window.VideoTagModal.show(this.video, (updatedTags) => {
        this.video.user_tags = updatedTags;
        this.updateTagsDisplay();
      });
    }
  }
  
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Export VideoCard
window.VideoCard = VideoCard;