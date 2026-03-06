<script>
    document.addEventListener('DOMContentLoaded', function() {
        const fileInput = document.getElementById('document');
        const btnQueryOnly = document.getElementById('btn-query-only');
        const btnQueryDoc = document.getElementById('btn-query-doc');

        function toggleButtons() {
            if (fileInput.files.length > 0) {
                // File selected: Show BOTH buttons
                btnQueryDoc.style.display = 'block';
                // Optional: Change styling or text of 'Query Only' to emphasize it ignores the file
                btnQueryOnly.classList.remove('btn-primary');
                btnQueryOnly.classList.add('btn-outline-primary');
            } else {
                // No file: Show ONLY 'Query Only'
                btnQueryDoc.style.display = 'none';
                btnQueryOnly.classList.add('btn-primary');
                btnQueryOnly.classList.remove('btn-outline-primary');
            }
        }

        // Listen for changes
        fileInput.addEventListener('change', toggleButtons);
        
        // Initial check (in case browser caches file selection on reload)
        toggleButtons();
    });
</script>
