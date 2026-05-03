// script.js - Frontend logic for file uploads and processing

(function () {
  'use strict';

  const ALLOWED_EXTENSIONS = ['png', 'jpg', 'jpeg', 'pdf'];
  const CATEGORIES = ['food', 'hotel', 'flight', 'cabs'];

  // Per-category file store: { food: File[], hotel: File[], ... }
  const fileStore = {};
  CATEGORIES.forEach(function (cat) { fileStore[cat] = []; });

  // Holds the last successful response data for download
  let downloadData = null;

  // DOM references
  const submitBtn = document.getElementById('submit-btn');
  const downloadBtn = document.getElementById('download-btn');
  const statusEl = document.getElementById('status');

  // --- Task 2.2 & 2.3: File selection handling with validation ---

  CATEGORIES.forEach(function (category) {
    const input = document.getElementById(category + '-upload');
    const fileList = document.getElementById(category + '-files');

    input.addEventListener('change', function () {
      const files = Array.from(input.files);

      files.forEach(function (file) {
        var ext = file.name.split('.').pop().toLowerCase();

        if (ALLOWED_EXTENSIONS.indexOf(ext) === -1) {
          showStatus('File "' + file.name + '" rejected. Accepted formats: PNG, JPG, JPEG, PDF.', 'error');
          return;
        }

        fileStore[category].push(file);
      });

      renderFileList(category, fileList);
      // Reset input so the same file can be re-selected if needed
      input.value = '';
    });
  });

  function renderFileList(category, listEl) {
    listEl.innerHTML = '';
    fileStore[category].forEach(function (file) {
      var li = document.createElement('li');
      li.textContent = file.name;
      listEl.appendChild(li);
    });
  }

  // --- Task 2.4: Submit button ---

  submitBtn.addEventListener('click', function () {
    // Collect total file count
    var totalFiles = 0;
    CATEGORIES.forEach(function (cat) { totalFiles += fileStore[cat].length; });

    if (totalFiles === 0) {
      showStatus('Please upload at least one bill before submitting.', 'error');
      return;
    }

    // Build FormData with category tags
    var formData = new FormData();
    CATEGORIES.forEach(function (category) {
      fileStore[category].forEach(function (file) {
        formData.append('files', file);
        formData.append('categories', category);
      });
    });

    // --- Task 2.5: Processing status UI ---
    submitBtn.disabled = true;
    downloadBtn.style.display = 'none';
    downloadData = null;
    showStatus('Processing bills… please wait.', 'loading');

    fetch('/process', {
      method: 'POST',
      body: formData
    })
      .then(function (response) {
        var contentType = response.headers.get('Content-Type') || '';

        // Full success: direct file download
        if (contentType.indexOf('application/vnd.openxmlformats') !== -1) {
          return response.blob().then(function (blob) {
            return { type: 'blob', blob: blob };
          });
        }

        // JSON response (partial failure or full failure)
        return response.json().then(function (data) {
          return { type: 'json', data: data };
        });
      })
      .then(function (result) {
        if (result.type === 'blob') {
          // Full success
          downloadData = { blob: result.blob };
          showStatus('Processing complete! Your Excel file is ready.', 'success');
          downloadBtn.style.display = '';
        } else {
          var data = result.data;

          if (data.file) {
            // Partial failure: some bills failed but we still have a file
            downloadData = { base64: data.file };
            var warnings = (data.errors || []).map(function (e) {
              return e.filename + ': ' + e.reason;
            }).join('; ');
            showStatus('Partial success. Some bills failed: ' + warnings, 'warning');
            downloadBtn.style.display = '';
          } else {
            // Full failure
            var reasons = (data.errors || []).map(function (e) {
              return e.filename + ': ' + e.reason;
            }).join('; ');
            showStatus('Processing failed. ' + (reasons || (data.error || 'Unknown error')), 'error');
          }
        }
      })
      .catch(function (err) {
        showStatus('Network error: ' + err.message, 'error');
      })
      .finally(function () {
        submitBtn.disabled = false;
      });
  });

  // --- Task 2.6: Download button ---

  downloadBtn.addEventListener('click', function () {
    if (!downloadData) return;

    var blob;
    if (downloadData.blob) {
      blob = downloadData.blob;
    } else if (downloadData.base64) {
      var byteChars = atob(downloadData.base64);
      var byteNumbers = new Array(byteChars.length);
      for (var i = 0; i < byteChars.length; i++) {
        byteNumbers[i] = byteChars.charCodeAt(i);
      }
      blob = new Blob(
        [new Uint8Array(byteNumbers)],
        { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }
      );
    } else {
      return;
    }

    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = 'reimbursement.xlsx';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  });

  // --- Helpers ---

  function showStatus(message, type) {
    statusEl.textContent = message;
    statusEl.className = type || '';
  }
})();
