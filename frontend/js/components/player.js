/**
 * Video player component
 */

class VideoPlayer {
  constructor() {
    this.playerContainer = DOM.get('#video-player-container');
    this.videoPlayer = DOM.get('#video-player');
    this.videoTitle = DOM.get('#video-title');
    this.videoMeta = DOM.get('#video-meta');
    this.videoTags = DOM.get('#video-tags');
    this.videoDescription = DOM.get('#video-description');
    
    this.currentVideo = null;
    this.watchMarkingTimer = null;
    
    this.initializeEvents();
    this.initializeYouTubeAPI();
  }
  
  initializeEvents() {
    // Description toggle
    const descToggle = this.videoDescription.querySelector('.description-toggle');
    const descContent = this.videoDescription.querySelector('.description-content');
    
    DOM.on(descToggle, 'click', () => {
      const isVisible = descContent.style.display !== 'none';
      DOM.toggle(descContent, !isVisible);
      descToggle.textContent = isVisible ? 'Description ▼' : 'Description ▲';
    });
    
    // Tag interactions (delegated)
    DOM.delegate(this.videoTags, '.tag-pill', 'click', (e) => {
      if (e.target.classList.contains('add-tag')) {
        this.showTagModal();
      }
    });
  }
  
  initializeYouTubeAPI() {
    // Load YouTube IFrame API
    if (!window.YT) {
      const tag = document.createElement('script');
      tag.src = "https://www.youtube.com/iframe_api";
      const firstScriptTag = document.getElementsByTagName('script')[0];
      firstScriptTag.parentNode.insertBefore(tag, firstScriptTag);
      
      // Set up API ready callback
      window.onYouTubeIframeAPIReady = () => {
        console.log('YouTube iframe API ready');
        this.ytApiReady = true;
      };
      
      // Timeout fallback in case API fails to load
      setTimeout(() => {
        if (!this.ytApiReady) {
          console.warn('YouTube API took too long to load, using fallback iframe method');
        }
      }, 10000);
    } else if (window.YT.loaded) {
      this.ytApiReady = true;
    } else {
      // API script loaded but not ready yet
      this.waitForYTAPI(() => {
        this.ytApiReady = true;
      });
    }
  }
  
  async playVideo(video) {
    this.currentVideo = video;
    
    // Update UI
    this.updateVideoInfo();
    this.showPlayer();
    
    // Load video in iframe
    this.loadVideoInIframe(video.id);
    
    // Set up auto-mark as watched
    this.setupAutoMarkWatched();
  }
  
  updateVideoInfo() {
    const video = this.currentVideo;
    
    // Update title
    this.videoTitle.textContent = video.title;
    
    // Update meta info
    this.videoMeta.textContent = `${video.channel_name} · ${Time.formatAbsolute(video.published_at)} · ${Time.formatDuration(video.duration_seconds)}`;
    
    // Update tags
    this.updateTagsDisplay();
    
    // Update description
    const descContent = this.videoDescription.querySelector('.description-content');
    descContent.textContent = video.description || 'No description available.';
  }
  
  updateTagsDisplay() {
    const video = this.currentVideo;
    const confirmedTags = video.user_tags || [];
    const suggestedTags = (video.auto_tags || []).filter(tag => !confirmedTags.includes(tag));
    
    let tagsHtml = '';
    
    // Confirmed tags
    confirmedTags.forEach(tag => {
      tagsHtml += `<span class="tag-pill confirmed" data-tag="${tag}">${this.escapeHtml(tag)}</span>`;
    });
    
    // Suggested tags
    suggestedTags.forEach(tag => {
      tagsHtml += `<span class="tag-pill suggested" data-tag="${tag}" title="Click to confirm">${this.escapeHtml(tag)}</span>`;
    });
    
    // Add tag button
    tagsHtml += `<span class="tag-pill add-tag" title="Edit tags">+ add tag</span>`;
    
    this.videoTags.innerHTML = tagsHtml;
    
    // Re-bind tag events
    this.bindTagEvents();
  }
  
  bindTagEvents() {
    DOM.delegate(this.videoTags, '.tag-pill.suggested', 'click', (e) => {
      this.confirmTag(e.target.dataset.tag);
    });
    
    DOM.delegate(this.videoTags, '.tag-pill.add-tag', 'click', () => {
      this.showTagModal();
    });
    
    DOM.delegate(this.videoTags, '.tag-pill.confirmed', 'click', () => {
      this.showTagModal();
    });
  }
  
  async confirmTag(tagName) {
    try {
      const userTags = this.currentVideo.user_tags || [];
      if (!userTags.includes(tagName)) {
        userTags.push(tagName);
        
        await API.updateVideoTags(this.currentVideo.id, userTags);
        this.currentVideo.user_tags = userTags;
        
        this.updateTagsDisplay();
      }
    } catch (error) {
      console.error('Failed to confirm tag:', error);
    }
  }
  
  showTagModal() {
    if (window.VideoTagModal) {
      window.VideoTagModal.show(this.currentVideo, (updatedTags) => {
        this.currentVideo.user_tags = updatedTags;
        this.updateTagsDisplay();
      });
    }
  }
  
  loadVideoInIframe(videoId) {
    // Remove autoplay to avoid browser blocking, add error handling
    const embedUrl = `https://www.youtube.com/embed/${videoId}?rel=0&modestbranding=1&controls=1&enablejsapi=1&origin=${window.location.origin}`;
    this.videoPlayer.src = embedUrl;
    
    // Add error handling for iframe loading
    this.videoPlayer.onerror = () => {
      this.showVideoError('Video failed to load. It may be unavailable or restricted.');
    };
    
    // If YouTube API is ready, create player instance for better control
    if (this.ytApiReady) {
      this.createYTPlayer(videoId);
    } else {
      // Fallback: wait for API to load
      this.waitForYTAPI(() => this.createYTPlayer(videoId));
    }
  }
  
  createYTPlayer(videoId) {
    // Destroy existing player if any
    if (this.ytPlayer) {
      this.ytPlayer.destroy();
    }
    
    try {
      this.ytPlayer = new YT.Player(this.videoPlayer, {
        videoId: videoId,
        playerVars: {
          'autoplay': 0,  // Remove autoplay for better browser compatibility
          'rel': 0,
          'modestbranding': 1,
          'controls': 1,
          'showinfo': 0,
          'enablejsapi': 1,
          'origin': window.location.origin
        },
        events: {
          'onReady': (event) => this.onPlayerReady(event),
          'onStateChange': (event) => this.onPlayerStateChange(event),
          'onError': (event) => this.onPlayerError(event)
        }
      });
    } catch (error) {
      console.error('Failed to create YouTube player:', error);
      this.showVideoError('Failed to create video player.');
    }
  }
  
  onPlayerReady(event) {
    // Player is ready, could auto-play here if desired
    console.log('YouTube player ready');
  }
  
  onPlayerError(event) {
    const errorMessages = {
      2: 'Invalid video ID',
      5: 'HTML5 player error', 
      100: 'Video not found',
      101: 'Video unavailable or private',
      150: 'Video unavailable or private'
    };
    
    const message = errorMessages[event.data] || 'Unknown video error';
    this.showVideoError(message);
  }
  
  waitForYTAPI(callback, maxAttempts = 50) {
    if (window.YT && window.YT.Player) {
      this.ytApiReady = true;
      callback();
    } else if (maxAttempts > 0) {
      setTimeout(() => this.waitForYTAPI(callback, maxAttempts - 1), 100);
    } else {
      console.error('YouTube API failed to load');
      this.showVideoError('YouTube player failed to initialize.');
    }
  }
  
  showVideoError(message) {
    // Create error message in player area
    const errorHtml = `
      <div class="video-error">
        <div class="video-error-icon">⚠️</div>
        <div class="video-error-message">${message}</div>
        <div class="video-error-actions">
          <button onclick="window.open('https://youtube.com/watch?v=${this.currentVideo ? this.currentVideo.id : ''}', '_blank')" class="btn btn-secondary">
            Watch on YouTube
          </button>
        </div>
      </div>
    `;
    
    // Insert error message after video player
    const errorContainer = document.createElement('div');
    errorContainer.innerHTML = errorHtml;
    this.videoPlayer.parentNode.insertBefore(errorContainer.firstElementChild, this.videoPlayer.nextSibling);
    
    // Hide the iframe
    this.videoPlayer.style.display = 'none';
  }
  
  onPlayerStateChange(event) {
    // YouTube player state constants
    const states = {
      UNSTARTED: -1,
      ENDED: 0,
      PLAYING: 1,
      PAUSED: 2,
      BUFFERING: 3,
      CUED: 5
    };
    
    if (event.data === states.PLAYING) {
      this.setupAutoMarkWatched();
    }
  }
  
  setupAutoMarkWatched() {
    // Clear existing timer
    if (this.watchMarkingTimer) {
      clearTimeout(this.watchMarkingTimer);
    }
    
    // Don't mark if already watched
    if (this.currentVideo.watched) {
      return;
    }
    
    // Set timer to mark as watched after delay
    const delay = 5000; // 5 seconds
    this.watchMarkingTimer = setTimeout(() => {
      this.markAsWatched();
    }, delay);
  }
  
  async markAsWatched() {
    if (!this.currentVideo || this.currentVideo.watched) {
      return;
    }
    
    try {
      await API.markVideoWatched(this.currentVideo.id);
      this.currentVideo.watched = true;
      this.currentVideo.watched_at = Time.now();
      
      // Update video counter
      if (window.App && window.App.updateVideoCounter) {
        window.App.updateVideoCounter();
      }
      
      // Update video grid if visible
      const videoCard = DOM.get(`[data-video-id="${this.currentVideo.id}"]`);
      if (videoCard) {
        DOM.addClass(videoCard, 'watched');
        const indicator = videoCard.querySelector('.video-watched-indicator');
        if (indicator) {
          DOM.show(indicator);
        }
      }
    } catch (error) {
      console.error('Failed to mark video as watched:', error);
    }
  }
  
  showPlayer() {
    DOM.show(this.playerContainer);
    DOM.hide(DOM.get('#video-grid-container'));
    DOM.show(DOM.get('#back-btn'));
  }
  
  hidePlayer() {
    DOM.hide(this.playerContainer);
    DOM.show(DOM.get('#video-grid-container'));
    DOM.hide(DOM.get('#back-btn'));
    
    // Clear video source to stop playback
    this.videoPlayer.src = '';
    
    // Show the iframe again (in case it was hidden due to error)
    this.videoPlayer.style.display = '';
    
    // Remove any error messages
    const errorElement = this.playerContainer.querySelector('.video-error');
    if (errorElement) {
      errorElement.remove();
    }
    
    // Destroy YouTube player if exists
    if (this.ytPlayer) {
      this.ytPlayer.destroy();
      this.ytPlayer = null;
    }
    
    // Clear auto-mark timer
    if (this.watchMarkingTimer) {
      clearTimeout(this.watchMarkingTimer);
      this.watchMarkingTimer = null;
    }
    
    this.currentVideo = null;
  }
  
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Video Tag Modal Component
class VideoTagModal {
  constructor() {
    this.modal = DOM.get('#video-tag-modal');
    this.tagList = DOM.get('#video-tag-list');
    this.saveBtn = DOM.get('#save-video-tags-btn');
    
    this.currentVideo = null;
    this.onSave = null;
    this.availableTags = [];
    
    this.initializeEvents();
  }
  
  initializeEvents() {
    // Close modal
    DOM.delegate(this.modal, '.modal-close', 'click', () => this.hide());
    
    // Click outside to close
    DOM.on(this.modal, 'click', (e) => {
      if (e.target === this.modal) {
        this.hide();
      }
    });
    
    // Save tags
    DOM.on(this.saveBtn, 'click', () => this.saveTags());
    
    // ESC key to close
    DOM.on(document, 'keydown', (e) => {
      if (e.key === 'Escape' && this.modal.style.display !== 'none') {
        this.hide();
      }
    });
  }
  
  async show(video, onSave) {
    this.currentVideo = video;
    this.onSave = onSave;
    
    // Load available tags
    try {
      this.availableTags = await API.getTags();
      this.renderTagList();
      DOM.show(this.modal);
    } catch (error) {
      console.error('Failed to load tags:', error);
    }
  }
  
  hide() {
    DOM.hide(this.modal);
    this.currentVideo = null;
    this.onSave = null;
  }
  
  renderTagList() {
    const userTags = this.currentVideo.user_tags || [];
    
    let html = '';
    this.availableTags.forEach(tag => {
      const isChecked = userTags.includes(tag.name);
      html += `
        <div class="tag-checkbox-item">
          <input type="checkbox" id="tag-${tag.id}" value="${tag.name}" ${isChecked ? 'checked' : ''}>
          <label for="tag-${tag.id}">${this.escapeHtml(tag.name)}</label>
        </div>
      `;
    });
    
    this.tagList.innerHTML = html;
  }
  
  async saveTags() {
    const checkboxes = this.tagList.querySelectorAll('input[type="checkbox"]:checked');
    const selectedTags = Array.from(checkboxes).map(cb => cb.value);
    
    try {
      DOM.setLoading(this.saveBtn);
      
      await API.updateVideoTags(this.currentVideo.id, selectedTags);
      
      if (this.onSave) {
        this.onSave(selectedTags);
      }
      
      this.hide();
    } catch (error) {
      console.error('Failed to save tags:', error);
      alert('Failed to save tags: ' + error.message);
    } finally {
      DOM.setLoading(this.saveBtn, false);
    }
  }
  
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Create global instances
window.VideoPlayer = new VideoPlayer();
window.VideoTagModal = new VideoTagModal();