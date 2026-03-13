/**
 * Settings modal component
 */

class SettingsModal {
  constructor() {
    this.modal = DOM.get('#settings-modal');
    this.tagManagement = DOM.get('#tag-management');
    this.addTagBtn = DOM.get('#add-tag-btn');
    this.saveSettingsBtn = DOM.get('#save-settings-btn');
    
    // Form elements
    this.refreshInterval = DOM.get('#refresh-interval');
    this.durationThreshold = DOM.get('#duration-threshold');
    this.videosPerPage = DOM.get('#videos-per-page');
    this.darkMode = DOM.get('#dark-mode');
    
    // Buttons
    this.syncSubscriptionsBtn = DOM.get('#sync-subscriptions-btn');
    this.retagVideosBtn = DOM.get('#retag-videos-btn');
    
    this.availableTags = [];
    
    this.initializeEvents();
  }
  
  initializeEvents() {
    // Open settings modal
    DOM.on(DOM.get('#settings-btn'), 'click', () => this.show());
    
    // Close modal
    DOM.delegate(this.modal, '.modal-close', 'click', () => this.hide());
    
    // Click outside to close
    DOM.on(this.modal, 'click', (e) => {
      if (e.target === this.modal) {
        this.hide();
      }
    });
    
    // Save settings
    DOM.on(this.saveSettingsBtn, 'click', () => this.saveSettings());
    
    // Add new tag
    DOM.on(this.addTagBtn, 'click', () => this.showAddTagModal());
    
    // Sync subscriptions
    DOM.on(this.syncSubscriptionsBtn, 'click', () => this.syncSubscriptions());
    
    // Retag videos
    DOM.on(this.retagVideosBtn, 'click', () => this.retagAllVideos());
    
    // Dark mode toggle
    DOM.on(this.darkMode, 'change', () => this.toggleDarkMode());
    
    // ESC key to close
    DOM.on(document, 'keydown', (e) => {
      if (e.key === 'Escape' && this.modal.style.display !== 'none') {
        this.hide();
      }
    });
  }
  
  async show() {
    try {
      await this.loadCurrentSettings();
      await this.loadTags();
      this.renderTagManagement();
      DOM.show(this.modal);
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  }
  
  hide() {
    DOM.hide(this.modal);
  }
  
  async loadCurrentSettings() {
    try {
      const settings = await API.getSettings();
      
      this.refreshInterval.value = settings.refresh_interval_minutes;
      this.durationThreshold.value = settings.duration_threshold_minutes;
      this.videosPerPage.value = settings.videos_per_page;
      this.darkMode.checked = settings.dark_mode;
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  }
  
  async loadTags() {
    try {
      this.availableTags = await API.getTags();
    } catch (error) {
      console.error('Failed to load tags:', error);
      this.availableTags = [];
    }
  }
  
  renderTagManagement() {
    let html = '';
    
    this.availableTags.forEach(tag => {
      html += `
        <div class="tag-item" data-tag-id="${tag.id}">
          <div class="tag-item-info">
            <div class="tag-color-preview" style="background-color: ${tag.color}"></div>
            <strong>${this.escapeHtml(tag.name)}</strong>
            <span>(${tag.keywords.length} keywords)</span>
          </div>
          <div class="tag-item-actions">
            <button class="btn btn-small btn-secondary edit-tag-btn" data-tag-id="${tag.id}">Edit</button>
            <button class="btn btn-small btn-danger delete-tag-btn" data-tag-id="${tag.id}">Delete</button>
          </div>
        </div>
      `;
    });
    
    if (html === '') {
      html = '<p>No tags defined. Create your first tag below.</p>';
    }
    
    this.tagManagement.innerHTML = html;
    
    // Bind tag management events
    DOM.delegate(this.tagManagement, '.edit-tag-btn', 'click', (e) => {
      const tagId = parseInt(e.target.dataset.tagId);
      this.editTag(tagId);
    });
    
    DOM.delegate(this.tagManagement, '.delete-tag-btn', 'click', (e) => {
      const tagId = parseInt(e.target.dataset.tagId);
      this.deleteTag(tagId);
    });
  }
  
  async saveSettings() {
    try {
      DOM.setLoading(this.saveSettingsBtn);
      
      const settings = {
        refresh_interval_minutes: parseInt(this.refreshInterval.value),
        duration_threshold_minutes: parseInt(this.durationThreshold.value),
        videos_per_page: parseInt(this.videosPerPage.value),
        dark_mode: this.darkMode.checked
      };
      
      await API.updateSettings(settings);
      
      // Apply dark mode immediately
      this.applyDarkMode(settings.dark_mode);
      
      this.hide();
      
      // Refresh filter bar to update threshold
      if (window.FilterBar) {
        window.FilterBar.refreshFilterData();
      }
    } catch (error) {
      console.error('Failed to save settings:', error);
      alert('Failed to save settings: ' + error.message);
    } finally {
      DOM.setLoading(this.saveSettingsBtn, false);
    }
  }
  
  toggleDarkMode() {
    this.applyDarkMode(this.darkMode.checked);
  }
  
  applyDarkMode(enabled) {
    if (enabled) {
      DOM.addClass(document.body, 'dark-mode');
    } else {
      DOM.removeClass(document.body, 'dark-mode');
    }
  }
  
  async syncSubscriptions() {
    try {
      DOM.setLoading(this.syncSubscriptionsBtn);
      
      const result = await API.syncSubscriptions();
      alert(`Sync complete! Updated ${result.updated_count} subscriptions.`);
      
      // Refresh filter bar to show new channels
      if (window.FilterBar) {
        window.FilterBar.refreshFilterData();
      }
    } catch (error) {
      console.error('Failed to sync subscriptions:', error);
      alert('Failed to sync subscriptions: ' + error.message);
    } finally {
      DOM.setLoading(this.syncSubscriptionsBtn, false);
    }
  }
  
  async retagAllVideos() {
    if (!confirm('This will re-run auto-tagging on all videos. This may take a while. Continue?')) {
      return;
    }
    
    try {
      DOM.setLoading(this.retagVideosBtn);
      
      const result = await API.retagAllVideos();
      alert(`Re-tagging complete! Updated ${result.updated_count} videos.`);
    } catch (error) {
      console.error('Failed to retag videos:', error);
      alert('Failed to retag videos: ' + error.message);
    } finally {
      DOM.setLoading(this.retagVideosBtn, false);
    }
  }
  
  showAddTagModal() {
    if (window.AddTagModal) {
      window.AddTagModal.show((newTag) => {
        this.availableTags.push(newTag);
        this.renderTagManagement();
      });
    }
  }
  
  editTag(tagId) {
    const tag = this.availableTags.find(t => t.id === tagId);
    if (tag && window.AddTagModal) {
      window.AddTagModal.show(null, tag);
    }
  }
  
  async deleteTag(tagId) {
    const tag = this.availableTags.find(t => t.id === tagId);
    if (!tag) return;
    
    if (!confirm(`Delete tag "${tag.name}"? This cannot be undone.`)) {
      return;
    }
    
    try {
      await API.deleteTag(tagId);
      this.availableTags = this.availableTags.filter(t => t.id !== tagId);
      this.renderTagManagement();
      
      // Refresh filter bar
      if (window.FilterBar) {
        window.FilterBar.refreshFilterData();
      }
    } catch (error) {
      console.error('Failed to delete tag:', error);
      alert('Failed to delete tag: ' + error.message);
    }
  }
  
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

// Add Tag Modal Component
class AddTagModal {
  constructor() {
    this.modal = DOM.get('#add-tag-modal');
    this.nameInput = DOM.get('#new-tag-name');
    this.keywordsInput = DOM.get('#new-tag-keywords');
    this.colorInput = DOM.get('#new-tag-color');
    this.createBtn = DOM.get('#create-tag-btn');
    
    this.onSave = null;
    this.editingTag = null;
    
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
    
    // Create/save tag
    DOM.on(this.createBtn, 'click', () => this.saveTag());
    
    // Enter key in name field
    DOM.on(this.nameInput, 'keydown', (e) => {
      if (e.key === 'Enter') {
        this.keywordsInput.focus();
      }
    });
    
    // ESC key to close
    DOM.on(document, 'keydown', (e) => {
      if (e.key === 'Escape' && this.modal.style.display !== 'none') {
        this.hide();
      }
    });
  }
  
  show(onSave, editingTag = null) {
    this.onSave = onSave;
    this.editingTag = editingTag;
    
    if (editingTag) {
      // Edit mode
      this.nameInput.value = editingTag.name;
      this.keywordsInput.value = editingTag.keywords.join('\n');
      this.colorInput.value = editingTag.color;
      this.createBtn.textContent = 'Update Tag';
      DOM.get('#add-tag-modal .modal-header h2').textContent = 'Edit Tag';
    } else {
      // Create mode
      this.nameInput.value = '';
      this.keywordsInput.value = '';
      this.colorInput.value = '#6B7280';
      this.createBtn.textContent = 'Create Tag';
      DOM.get('#add-tag-modal .modal-header h2').textContent = 'Add New Tag';
    }
    
    DOM.show(this.modal);
    this.nameInput.focus();
  }
  
  hide() {
    DOM.hide(this.modal);
    this.onSave = null;
    this.editingTag = null;
  }
  
  async saveTag() {
    const name = this.nameInput.value.trim();
    const keywordsText = this.keywordsInput.value.trim();
    const color = this.colorInput.value;
    
    if (!name) {
      alert('Please enter a tag name');
      this.nameInput.focus();
      return;
    }
    
    if (!keywordsText) {
      alert('Please enter at least one keyword');
      this.keywordsInput.focus();
      return;
    }
    
    const keywords = keywordsText.split('\n')
      .map(k => k.trim())
      .filter(k => k.length > 0);
    
    if (keywords.length === 0) {
      alert('Please enter at least one keyword');
      this.keywordsInput.focus();
      return;
    }
    
    try {
      DOM.setLoading(this.createBtn);
      
      let result;
      if (this.editingTag) {
        result = await API.updateTag(this.editingTag.id, name, keywords, color);
      } else {
        result = await API.createTag(name, keywords, color);
      }
      
      if (this.onSave) {
        this.onSave(result);
      }
      
      this.hide();
      
      // Refresh filter bar
      if (window.FilterBar) {
        window.FilterBar.refreshFilterData();
      }
    } catch (error) {
      console.error('Failed to save tag:', error);
      alert('Failed to save tag: ' + error.message);
    } finally {
      DOM.setLoading(this.createBtn, false);
    }
  }
}

// Create global instances
window.SettingsModal = new SettingsModal();
window.AddTagModal = new AddTagModal();