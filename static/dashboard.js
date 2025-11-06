// dashboard.js — Professional Legal Dashboard (Final)

document.addEventListener('DOMContentLoaded', () => {
  // ======================
  // Expand/Collapse Deadline Details
  // ======================
  document.querySelectorAll('.deadline-actions .btn.icon').forEach(button => {
    button.addEventListener('click', function() {
      const item = this.closest('.deadline-item');
      const details = item.querySelector('.deadline-details');
      
      if (details.hidden) {
        // Expand
        details.hidden = false;
        this.textContent = '✕'; // Change icon to close
        // Optional: animate height (CSS handles it smoothly)
      } else {
        // Collapse
        details.hidden = true;
        this.textContent = '⋯'; // Reset to expand icon
      }
    });
  });

  // ======================
  // Action Buttons (Mock Behavior)
  // ======================
  // Snooze
  document.querySelectorAll('.btn.outline').forEach(btn => {
    if (btn.textContent.trim() === 'Snooze') {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        const title = this.closest('.deadline-item').querySelector('.deadline-title').textContent;
        showNotification(`⏰ "${title}" snoozed for 24 hours.`);
      });
    }
  });

  // Complete
  document.querySelectorAll('.btn.primary').forEach(btn => {
    if (btn.textContent.trim() === 'Complete') {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        const item = this.closest('.deadline-item');
        item.style.opacity = '0.7';
        item.style.pointerEvents = 'none';
        showNotification('✅ Deadline marked as complete.');
        // In production: POST to /api/v1/deadlines/{id}/complete
      });
    }
  });

  // Edit
  document.querySelectorAll('.btn.outline').forEach(btn => {
    if (btn.textContent.trim() === 'Edit') {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        showNotification('✏️ Opening editor... (Not implemented in demo)');
      });
    }
  });

  // ======================
  // Quick Actions
  // ======================
  document.querySelector('.btn.primary')?.addEventListener('click', () => {
    showNotification('✅ Opening "New Deadline" form...');
  });

  document.querySelector('.btn.secondary')?.addEventListener('click', () => {
    showNotification('📄 Generating deadline compliance report (PDF/CSV)...');
  });

  // ======================
  // Helper: Non-intrusive Notification
  // ======================
  function showNotification(message) {
    // Create or reuse a toast element
    let toast = document.getElementById('toast');
    if (!toast) {
      toast = document.createElement('div');
      toast.id = 'toast';
      toast.style.cssText = `
        position: fixed;
        bottom: 20px;
        right: 20px;
        background: #2C3E50;
        color: white;
        padding: 12px 20px;
        border-radius: 6px;
        font-size: 14px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 1000;
        opacity: 0;
        transform: translateY(20px);
        transition: opacity 0.3s, transform 0.3s;
      `;
      document.body.appendChild(toast);
    }
    
    toast.textContent = message;
    toast.style.opacity = '1';
    toast.style.transform = 'translateY(0)';
    
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(20px)';
    }, 2500);
  }
});